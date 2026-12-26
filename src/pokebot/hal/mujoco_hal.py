"""MuJoCo 500 Hz Digital Twin HAL Backend (`mujoco_hal.py`).

Implements the exact `RobotHAL` contract over `hitmonlee_v2_metallic_interactive.xml` with:
  - Pure L0 downward dependency boundary (ZERO upward imports into `pokebot.factory` or higher layers!)
  - True 500 Hz MuJoCo physics + 2 ms `CANLatencyBuffer` (1 substep at 500 Hz) & `ThermalI2tTracker`
  - 0.26 m pelvis-to-torso Dual-IMU lever-arm compensation (`a_comp = a_bak - alpha x r - omega x (omega x r)`)
  - Real 8x MJCF sole FSR touch sensors (`sole_{l,r}_{toe,heel}_{in,out}`)
  - Full Boot POST & strict L0 safety supervisor enforcement (0.0 Nm on E-stop & charger drive-inhibit!)
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import mujoco
import numpy as np

from pokebot.hal.sim_to_real import CANLatencyBuffer, ThermalI2tTracker

from pokebot.hal.actuator_specs import actuator_limits_for_joint
from pokebot.hal.bms_estop import BMSEstopSupervisor, SafetyAction
from pokebot.hal.interface import (
    ControlMode,
    IMUReading,
    JointCommand,
    JointState,
    POSTCheckItem,
    POSTReport,
    PowerBMSState,
    RobotObservation,
)

# Pelvis `imu_site` [0, 0, 0.02] -> Torso `imu_backup_site` [0, 0, 0.12 + 0.16] = +0.26 m vertical lever arm
_DUAL_IMU_LEVER_ARM_M = np.array([0.0, 0.0, 0.26], dtype=np.float64)


class MuJoCoRobotHAL:
    """Live MuJoCo implementation of Layer 0 `RobotHAL`."""

    backend_name = "mujoco"

    def __init__(
        self,
        mjcf_path: str | Path,
        *,
        decimation: int = 10,
        supervisor: BMSEstopSupervisor | None = None,
        external_watchdog: bool = False,
    ) -> None:
        self.mjcf_path = Path(mjcf_path).resolve()
        self.model = mujoco.MjModel.from_xml_path(str(self.mjcf_path))
        self.data = mujoco.MjData(self.model)
        self.decimation = int(decimation)
        self.substep_dt_s = float(self.model.opt.timestep)
        self.control_dt_s = self.substep_dt_s * self.decimation
        self.supervisor = supervisor or BMSEstopSupervisor(require_watchdog_kick=external_watchdog)
        self.external_watchdog = bool(external_watchdog)

        self._joint_names = tuple(
            mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_JOINT, int(self.model.actuator_trnid[i, 0]))
            for i in range(self.model.nu)
        )
        self._qpos_ids = np.array([int(self.model.jnt_qposadr[self.model.joint(n).id]) for n in self._joint_names])
        self._qvel_ids = np.array([int(self.model.jnt_dofadr[self.model.joint(n).id]) for n in self._joint_names])
        self._ranges = np.array([self.model.jnt_range[self.model.joint(n).id] for n in self._joint_names], dtype=np.float64)

        kp_l, kd_l, cont_l, peak_l = [], [], [], []
        for n in self._joint_names:
            pnm, cnm, kp, kd = actuator_limits_for_joint(n)
            kp_l.append(kp)
            kd_l.append(kd)
            cont_l.append(cnm)
            peak_l.append(pnm)
        self.kp = np.array(kp_l, dtype=np.float64)
        self.kd = np.array(kd_l, dtype=np.float64)
        self.cont_nm = np.array(cont_l, dtype=np.float64)
        self.peak_nm = np.array(peak_l, dtype=np.float64)

        self.stand_key_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_KEY, "stand")
        self.floor_gid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
        self.lfoot_bid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "left_foot")
        self.rfoot_bid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "right_foot")
        self.lfoot_gids = {g for g in range(self.model.ngeom) if int(self.model.geom_bodyid[g]) == self.lfoot_bid}
        self.rfoot_gids = {g for g in range(self.model.ngeom) if int(self.model.geom_bodyid[g]) == self.rfoot_bid}
        self._imu_pri_sid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_SITE, "imu_site")
        self._imu_bak_sid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_SITE, "imu_backup_site")

        # Resolve real MJCF sensor addresses (dual IMU + all 8 sole FSR touch sensors!)
        self._sensor_adr: dict[str, tuple[int, int]] = {}
        for sname in (
            "torso_gyro",
            "torso_accel",
            "torso_backup_gyro",
            "torso_backup_accel",
            "sole_l_toe_in",
            "sole_l_toe_out",
            "sole_l_heel_in",
            "sole_l_heel_out",
            "sole_r_toe_in",
            "sole_r_toe_out",
            "sole_r_heel_in",
            "sole_r_heel_out",
        ):
            sid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_SENSOR, sname)
            if sid >= 0:
                self._sensor_adr[sname] = (int(self.model.sensor_adr[sid]), int(self.model.sensor_dim[sid]))

        mujoco.mj_resetDataKeyframe(self.model, self.data, self.stand_key_id)
        mujoco.mj_forward(self.model, self.data)
        self._neutral_q = self.data.qpos[self._qpos_ids].copy()

        # True 2 ms CAN-FD latency = 1 substep at 500 Hz (0.002 s), NOT 20 ms!
        self.can_buf = CANLatencyBuffer(action_dim=len(self._joint_names), delay_steps=1, control_dt_s=self.substep_dt_s)
        self.thermal = ThermalI2tTracker(self.cont_nm, self.peak_nm)
        self.can_buf.reset(self._neutral_q.copy())

        # Mutable simulated electrical/fault state (for bench & playtest fault injection)
        self.bms = PowerBMSState(timestamp_s=0.0)
        self.online_mask: list[bool] = [True] * len(self._joint_names)
        self.dual_imu_disagreement_deg: float = 0.25
        self.injected_imu_age_s: float = 0.0
        self.injected_peak_temp_override_c: float | None = None
        self.last_safety_action: SafetyAction | None = None
        self._post_passed: bool = False
        self._prev_gyro = np.zeros(3, dtype=np.float64)
        self._prev_imu_t = 0.0
        self._alpha_filt = np.zeros(3, dtype=np.float64)

    @property
    def joint_names(self) -> tuple[str, ...]:
        return self._joint_names

    @property
    def neutral_q(self) -> np.ndarray:
        return self._neutral_q.copy()

    def kick_watchdog(self, now_s: float | None = None) -> None:
        self.supervisor.kick_watchdog(float(self.data.time) if now_s is None else float(now_s))

    def reset_stand(self) -> RobotObservation:
        mujoco.mj_resetDataKeyframe(self.model, self.data, self.stand_key_id)
        mujoco.mj_forward(self.model, self.data)
        self.can_buf.reset(self._neutral_q.copy())
        self.thermal.reset()
        self._prev_gyro[:] = 0.0
        self._alpha_filt[:] = 0.0
        self._prev_imu_t = float(self.data.time)
        self.supervisor.kick_watchdog(float(self.data.time))
        return self.read_observation()

    def set_bms_state(self, **kwargs) -> None:
        self.bms = replace(self.bms, **kwargs)

    def inject_offline_joint(self, joint_name: str, offline: bool = True) -> None:
        idx = self._joint_names.index(joint_name)
        self.online_mask[idx] = not offline

    def trigger_estop(self, reason: str = "manual") -> None:
        self.bms = replace(self.bms, estop_active=True)

    def clear_estop(self) -> None:
        self.bms = replace(self.bms, estop_active=False)

    def run_boot_post(self) -> POSTReport:
        """Full Day-1 Boot Power-On Self-Test before standing torque is enabled."""
        checks: list[POSTCheckItem] = []

        checks.append(
            POSTCheckItem(
                name="precharge_500ms_interlock",
                passed=bool(self.bms.precharge_ready),
                detail="Bus caps precharged (51.2 V nominal)." if self.bms.precharge_ready else "Precharge relay open!",
            )
        )
        n_online = sum(1 for ok in self.online_mask if ok)
        all_online = n_online == len(self._joint_names)
        missing = [n for n, ok in zip(self._joint_names, self.online_mask) if not ok]
        checks.append(
            POSTCheckItem(
                name="actuators_34dof_ping",
                passed=all_online,
                detail=f"{n_online}/{len(self._joint_names)} nodes online."
                if all_online
                else f"Missing nodes: {', '.join(missing)}",
            )
        )
        imu_ok = self.dual_imu_disagreement_deg < 2.5 and self.injected_imu_age_s <= 0.05
        checks.append(
            POSTCheckItem(
                name="dual_imu_agreement",
                passed=imu_ok,
                detail=f"Delta={self.dual_imu_disagreement_deg:.2f} deg, age={self.injected_imu_age_s*1000:.1f} ms.",
            )
        )
        checks.append(
            POSTCheckItem(
                name="stm32_50ms_watchdog",
                passed=bool(self.bms.watchdog_ok),
                detail="Watchdog heartbeat nominal." if self.bms.watchdog_ok else "STM32 watchdog fault!",
            )
        )
        l_sole, r_sole = self._read_sole_quadrants()
        fsr_ok = all(0.0 <= v <= 600.0 for v in (*l_sole, *r_sole))
        checks.append(
            POSTCheckItem(
                name="foot_sole_8x_fsr_check",
                passed=fsr_ok,
                detail=f"L={sum(l_sole):.1f}N R={sum(r_sole):.1f}N nominal.",
            )
        )
        checks.append(
            POSTCheckItem(
                name="estop_loop_clear",
                passed=not self.bms.estop_active,
                detail="Hardware + RF E-Stop clear." if not self.bms.estop_active else "E-STOP latched!",
            )
        )

        drive_inhibited = bool(self.bms.charger_connected)
        passed = all(c.passed for c in checks)
        self._post_passed = passed
        if passed:
            self.supervisor.kick_watchdog(float(self.data.time))
        summary = (
            "POST PASS (charger drive-inhibit active)"
            if (passed and drive_inhibited)
            else ("POST PASS — cleared for stand torque" if passed else "POST FAILED — torque locked out")
        )
        return POSTReport(passed=passed, checks=tuple(checks), drive_inhibited=drive_inhibited, summary=summary)

    def _read_sensor(self, name: str) -> np.ndarray | None:
        info = self._sensor_adr.get(name)
        if info is None:
            return None
        adr, dim = info
        return self.data.sensordata[adr : adr + dim].copy()

    def _read_sole_quadrants(self) -> tuple[tuple[float, float, float, float], tuple[float, float, float, float]]:
        l_names = ("sole_l_toe_in", "sole_l_toe_out", "sole_l_heel_in", "sole_l_heel_out")
        r_names = ("sole_r_toe_in", "sole_r_toe_out", "sole_r_heel_in", "sole_r_heel_out")
        if all(n in self._sensor_adr for n in (*l_names, *r_names)):
            lq = tuple(round(max(0.0, float(self._read_sensor(n)[0])), 2) for n in l_names)  # type: ignore[index]
            rq = tuple(round(max(0.0, float(self._read_sensor(n)[0])), 2) for n in r_names)  # type: ignore[index]
            return lq, rq  # type: ignore[return-value]

        l_fz = 0.0
        r_fz = 0.0
        cf = np.zeros(6)
        for ci in range(self.data.ncon):
            c = self.data.contact[ci]
            g1, g2 = int(c.geom1), int(c.geom2)
            b1, b2 = int(self.model.geom_bodyid[g1]), int(self.model.geom_bodyid[g2])
            other = g2 if b1 == 0 else (g1 if b2 == 0 else -1)
            if other < 0:
                continue
            mujoco.mj_contactForce(self.model, self.data, ci, cf)
            fz = abs(float(cf[0]))
            if other in self.lfoot_gids:
                l_fz += fz
            elif other in self.rfoot_gids:
                r_fz += fz
        return (round(l_fz * 0.25, 2),) * 4, (round(r_fz * 0.25, 2),) * 4

    def _update_500hz_imu_alpha(self) -> None:
        """Differentiate primary gyro cleanly at 500 Hz (2 ms) inside the physics substep loop (zero 50 Hz phase lag!)."""
        g_pri = self._read_sensor("torso_gyro")
        if g_pri is None:
            return
        t_now = float(self.data.time)
        dt = t_now - self._prev_imu_t
        if dt > 1e-5:
            raw_alpha = (g_pri - self._prev_gyro) / dt
            self._alpha_filt = 0.50 * self._alpha_filt + 0.50 * raw_alpha
            self._prev_gyro = g_pri.copy()
            self._prev_imu_t = t_now

    def _compute_dual_imu_disagreement(
        self,
        a_pri: np.ndarray | None,
        g_pri: np.ndarray | None,
        a_bak: np.ndarray | None,
        g_bak: np.ndarray | None,
        t_now: float,
    ) -> float:
        """Compute lever-arm-compensated dual-IMU disagreement (0.26 m pelvis->torso offset, zero read-mutation lag)."""
        disagree = float(self.dual_imu_disagreement_deg)
        if a_pri is None or a_bak is None or g_pri is None:
            return disagree

        if self._imu_pri_sid >= 0 and self._imu_bak_sid >= 0:
            r_pri = self.data.site_xmat[self._imu_pri_sid].reshape(3, 3)
            r_bak = self.data.site_xmat[self._imu_bak_sid].reshape(3, 3)
            r_rel = r_pri.T @ r_bak
            r_arm_pri = r_pri.T @ (self.data.site_xpos[self._imu_bak_sid] - self.data.site_xpos[self._imu_pri_sid])
            a_bak_in_pri = r_rel @ a_bak
        else:
            r_arm_pri = _DUAL_IMU_LEVER_ARM_M
            a_bak_in_pri = a_bak

        # Rigid-body lever-arm transport compensation using 500 Hz phase-matched angular acceleration
        a_transport = np.cross(self._alpha_filt, r_arm_pri) + np.cross(g_pri, np.cross(g_pri, r_arm_pri))
        a_bak_comp = a_bak_in_pri - a_transport

        if g_bak is not None:
            g_bak_in_pri = (r_rel @ g_bak) if (self._imu_pri_sid >= 0 and self._imu_bak_sid >= 0) else g_bak
            gyro_err_deg = float(np.degrees(np.linalg.norm(g_pri - g_bak_in_pri)) * 0.02)
            disagree = max(disagree, gyro_err_deg)

        # Gate accel-vector voting during high angular-jerk transients (|alpha| > 6 rad/s^2) to prevent false trips!
        alpha_norm = float(np.linalg.norm(self._alpha_filt))
        na, nb = float(np.linalg.norm(a_pri)), float(np.linalg.norm(a_bak_comp))
        if alpha_norm < 6.0 and 8.2 <= na <= 11.4 and 8.2 <= nb <= 11.4:
            cos_ab = float(np.clip(np.dot(a_pri, a_bak_comp) / (na * nb), -1.0, 1.0))
            disagree = max(disagree, float(np.degrees(np.arccos(cos_ab))))
        return disagree

    def read_observation(self) -> RobotObservation:
        t = float(self.data.time)
        temps = self.thermal.winding_temperatures_c()
        if self.injected_peak_temp_override_c is not None:
            temps = np.maximum(temps, float(self.injected_peak_temp_override_c))
        js = JointState(
            names=self._joint_names,
            q_rad=self.data.qpos[self._qpos_ids].copy(),
            qd_rad_s=self.data.qvel[self._qvel_ids].copy(),
            tau_nm=self.data.ctrl.copy(),
            temp_c=temps.copy(),
            online_mask=tuple(self.online_mask),
            timestamp_s=t,
        )
        g_pri = self._read_sensor("torso_gyro")
        a_pri = self._read_sensor("torso_accel")
        g_bak = self._read_sensor("torso_backup_gyro")
        a_bak = self._read_sensor("torso_backup_accel")
        gyro = tuple(float(x) for x in (g_pri if g_pri is not None else self.data.qvel[3:6]))
        accel = tuple(float(x) for x in (a_pri if a_pri is not None else np.array([0.0, 0.0, 9.81])))
        disagree_deg = self._compute_dual_imu_disagreement(a_pri, g_pri, a_bak, g_bak, t)

        q_wxyz = tuple(float(x) for x in self.data.qpos[3:7])
        imu = IMUReading(
            quat_wxyz=q_wxyz,  # type: ignore[arg-type]
            gyro_rad_s=gyro,  # type: ignore[arg-type]
            accel_m_s2=accel,  # type: ignore[arg-type]
            dual_imu_disagreement_deg=round(disagree_deg, 3),
            timestamp_s=t - self.injected_imu_age_s,
        )
        l_sole, r_sole = self._read_sole_quadrants()
        bms_now = replace(self.bms, timestamp_s=t)
        return RobotObservation(
            joints=js,
            imu=imu,
            bms=bms_now,
            left_sole_n=l_sole,
            right_sole_n=r_sole,
            root_pos_m=(float(self.data.qpos[0]), float(self.data.qpos[1]), float(self.data.qpos[2])),
            timestamp_s=t,
            extra={
                "backup_gyro": tuple(float(x) for x in g_bak) if g_bak is not None else gyro,
                "backup_accel": tuple(float(x) for x in a_bak) if a_bak is not None else accel,
            },
        )

    def apply_command(self, cmd: JointCommand, *, now_s: float | None = None) -> RobotObservation:
        t_now = float(self.data.time) if now_s is None else float(now_s)
        obs_pre = self.read_observation()
        peak_temp = float(np.max(obs_pre.joints.temp_c))
        offline_cnt = sum(1 for ok in self.online_mask if not ok)
        safety = self.supervisor.evaluate(
            obs_pre.bms,
            peak_motor_temp_c=peak_temp,
            now_s=t_now,
            imu_age_s=self.injected_imu_age_s,
            dual_imu_disagreement_deg=obs_pre.imu.dual_imu_disagreement_deg,
            offline_joint_count=offline_cnt,
        )
        self.last_safety_action = safety

        eff_mode = safety.forced_mode if safety.forced_mode is not None else cmd.mode
        q_target = np.clip(cmd.target_q_rad, self._ranges[:, 0], self._ranges[:, 1])
        eff_t_scale = float(cmd.torque_limit_scale) * float(safety.torque_scale)

        for _ in range(self.decimation):
            # Step 2 ms CAN-FD latency buffer at true 500 Hz (1 substep = 2 ms!)
            q_delayed = self.can_buf.push_and_pop(q_target)
            q = self.data.qpos[self._qpos_ids]
            qd = self.data.qvel[self._qvel_ids]
            if eff_mode == ControlMode.ZERO_TORQUE or eff_t_scale <= 0.0:
                tau_cmd = np.zeros_like(self.peak_nm)
            elif eff_mode == ControlMode.DAMPED_STOP:
                damp_lim = self.peak_nm * min(0.35, float(safety.torque_scale))
                tau_cmd = np.clip(-self.kd * 1.4 * qd, -damp_lim, damp_lim)
            else:
                lim = self.peak_nm * eff_t_scale
                tau_raw = (self.kp * cmd.kp_scale) * (q_delayed - q) - (self.kd * cmd.kd_scale) * qd
                tau_cmd = np.clip(tau_raw, -lim, lim)
            tau_lim = self.thermal.apply(tau_cmd, self.substep_dt_s)
            self.data.ctrl[:] = tau_lim
            mujoco.mj_step(self.model, self.data)
            self._update_500hz_imu_alpha()

        if safety.allow_torque and not self.external_watchdog:
            self.supervisor.kick_watchdog(float(self.data.time))
        return self.read_observation()

    def close(self) -> None:
        return None
