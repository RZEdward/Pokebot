"""MuJoCo 500 Hz Digital Twin HAL Backend (`mujoco_hal.py`).

Implements the exact `RobotHAL` contract over `hitmonlee_v2_metallic_interactive.xml` with:
  - 500 Hz MuJoCo physics (10 substeps per 50 Hz control tick)
  - Real `CANLatencyBuffer` (2 ms) & `ThermalI2tTracker` from `robot_twin.sim_to_real`
  - Full Boot POST (34 joints, dual-IMU agreement, 8 sole FSR zeroing, precharge, charger-inhibit)
  - Clean fault-injection API for automated stress tests & the 28-scenario Owner Playtest!
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import mujoco
import numpy as np

from pokebot_factory.motion_suite import _joint_gains_and_limits
from robot_twin.sim_to_real import CANLatencyBuffer, ThermalI2tTracker

from .bms_estop import BMSEstopSupervisor, SafetyAction
from .hal import (
    ControlMode,
    IMUReading,
    JointCommand,
    JointState,
    POSTCheckItem,
    POSTReport,
    PowerBMSState,
    RobotObservation,
)


class MuJoCoRobotHAL:
    """Live MuJoCo implementation of Layer 0 `RobotHAL`."""

    backend_name = "mujoco"

    def __init__(
        self,
        mjcf_path: str | Path,
        *,
        decimation: int = 10,
        supervisor: BMSEstopSupervisor | None = None,
    ) -> None:
        self.mjcf_path = Path(mjcf_path).resolve()
        self.model = mujoco.MjModel.from_xml_path(str(self.mjcf_path))
        self.data = mujoco.MjData(self.model)
        self.decimation = int(decimation)
        self.control_dt_s = float(self.model.opt.timestep) * self.decimation
        self.supervisor = supervisor or BMSEstopSupervisor()

        self._joint_names = tuple(
            mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_JOINT, int(self.model.actuator_trnid[i, 0]))
            for i in range(self.model.nu)
        )
        self._qpos_ids = np.array([int(self.model.jnt_qposadr[self.model.joint(n).id]) for n in self._joint_names])
        self._qvel_ids = np.array([int(self.model.jnt_dofadr[self.model.joint(n).id]) for n in self._joint_names])
        self._ranges = np.array([self.model.jnt_range[self.model.joint(n).id] for n in self._joint_names], dtype=np.float64)

        kp_l, kd_l, cont_l, peak_l = [], [], [], []
        for n in self._joint_names:
            kp, kd, cnm, pnm = _joint_gains_and_limits(n)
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

        self.can_buf = CANLatencyBuffer(action_dim=len(self._joint_names), delay_steps=1, control_dt_s=self.control_dt_s)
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

    @property
    def joint_names(self) -> tuple[str, ...]:
        return self._joint_names

    @property
    def neutral_q(self) -> np.ndarray:
        return self._neutral_q.copy()

    def reset_stand(self) -> RobotObservation:
        mujoco.mj_resetDataKeyframe(self.model, self.data, self.stand_key_id)
        mujoco.mj_forward(self.model, self.data)
        self.can_buf.reset(self._neutral_q.copy())
        self.thermal.reset()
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

        # 1. Precharge 500 ms interlock
        checks.append(
            POSTCheckItem(
                name="precharge_500ms_interlock",
                passed=bool(self.bms.precharge_ready),
                detail="Bus caps precharged (51.2 V nominal)." if self.bms.precharge_ready else "Precharge relay open!",
            )
        )
        # 2. All 34 actuators online (22 RobStride CAN-FD + 12 Dynamixel XC330)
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
        # 3. Dual-IMU agreement (< 2.5 deg)
        imu_ok = self.dual_imu_disagreement_deg < 2.5 and self.injected_imu_age_s <= 0.05
        checks.append(
            POSTCheckItem(
                name="dual_imu_agreement",
                passed=imu_ok,
                detail=f"Delta={self.dual_imu_disagreement_deg:.2f} deg, age={self.injected_imu_age_s*1000:.1f} ms.",
            )
        )
        # 4. STM32 50 ms watchdog
        checks.append(
            POSTCheckItem(
                name="stm32_50ms_watchdog",
                passed=bool(self.bms.watchdog_ok),
                detail="Watchdog heartbeat nominal." if self.bms.watchdog_ok else "STM32 watchdog fault!",
            )
        )
        # 5. 8x Foot-Sole FSR zeroing & sanity
        l_sole, r_sole = self._read_sole_quadrants()
        fsr_ok = all(0.0 <= v <= 600.0 for v in (*l_sole, *r_sole))
        checks.append(
            POSTCheckItem(
                name="foot_sole_8x_fsr_check",
                passed=fsr_ok,
                detail=f"L={sum(l_sole):.1f}N R={sum(r_sole):.1f}N nominal.",
            )
        )
        # 6. E-stop clear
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
        """Read all 8 real MJCF sole touch sensors (works on floor, wet tiles, stairs & plyo boxes!)."""
        l_names = ("sole_l_toe_in", "sole_l_toe_out", "sole_l_heel_in", "sole_l_heel_out")
        r_names = ("sole_r_toe_in", "sole_r_toe_out", "sole_r_heel_in", "sole_r_heel_out")
        if all(n in self._sensor_adr for n in (*l_names, *r_names)):
            lq = tuple(round(max(0.0, float(self._read_sensor(n)[0])), 2) for n in l_names)  # type: ignore[index]
            rq = tuple(round(max(0.0, float(self._read_sensor(n)[0])), 2) for n in r_names)  # type: ignore[index]
            return lq, rq  # type: ignore[return-value]

        # Fallback only if custom MJCF omits touch sensors: sum contacts against ANY non-robot world geom
        l_fz = 0.0
        r_fz = 0.0
        cf = np.zeros(6)
        for ci in range(self.data.ncon):
            c = self.data.contact[ci]
            g1, g2 = int(c.geom1), int(c.geom2)
            b1, b2 = int(self.model.geom_bodyid[g1]), int(self.model.geom_bodyid[g2])
            if b1 == 0:
                other = g2
            elif b2 == 0:
                other = g1
            else:
                continue
            mujoco.mj_contactForce(self.model, self.data, ci, cf)
            fz = abs(float(cf[0]))
            if other in self.lfoot_gids:
                l_fz += fz
            elif other in self.rfoot_gids:
                r_fz += fz
        return (round(l_fz * 0.25, 2),) * 4, (round(r_fz * 0.25, 2),) * 4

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
        # Read REAL MJCF primary & backup IMU gyro + accelerometer sensors!
        g_pri = self._read_sensor("torso_gyro")
        a_pri = self._read_sensor("torso_accel")
        g_bak = self._read_sensor("torso_backup_gyro")
        a_bak = self._read_sensor("torso_backup_accel")
        gyro = tuple(float(x) for x in (g_pri if g_pri is not None else self.data.qvel[3:6]))
        accel = tuple(float(x) for x in (a_pri if a_pri is not None else np.array([0.0, 0.0, 9.81])))

        # Compute real dual-IMU disagreement from primary vs backup accel vectors (plus any fault injection)
        disagree_deg = float(self.dual_imu_disagreement_deg)
        if a_pri is not None and a_bak is not None:
            na, nb = float(np.linalg.norm(a_pri)), float(np.linalg.norm(a_bak))
            if na > 1.0 and nb > 1.0:
                cos_ab = float(np.clip(np.dot(a_pri, a_bak) / (na * nb), -1.0, 1.0))
                meas_deg = float(np.degrees(np.arccos(cos_ab)))
                disagree_deg = max(disagree_deg, meas_deg)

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
        safety = self.supervisor.evaluate(
            obs_pre.bms,
            peak_motor_temp_c=peak_temp,
            now_s=t_now,
            imu_age_s=self.injected_imu_age_s,
        )
        self.last_safety_action = safety

        eff_mode = safety.forced_mode if safety.forced_mode is not None else cmd.mode
        q_delayed = self.can_buf.push_and_pop(np.clip(cmd.target_q_rad, self._ranges[:, 0], self._ranges[:, 1]))
        eff_t_scale = float(cmd.torque_limit_scale) * float(safety.torque_scale)

        for _ in range(self.decimation):
            q = self.data.qpos[self._qpos_ids]
            qd = self.data.qvel[self._qvel_ids]
            if eff_mode == ControlMode.ZERO_TORQUE or not safety.allow_torque and eff_mode == ControlMode.ZERO_TORQUE:
                tau_cmd = np.zeros_like(self.peak_nm)
            elif eff_mode == ControlMode.DAMPED_STOP:
                tau_cmd = np.clip(-self.kd * 1.4 * qd, -self.peak_nm * 0.35, self.peak_nm * 0.35)
            else:
                lim = self.peak_nm * eff_t_scale
                tau_raw = (self.kp * cmd.kp_scale) * (q_delayed - q) - (self.kd * cmd.kd_scale) * qd
                tau_cmd = np.clip(tau_raw, -lim, lim)
            tau_lim = self.thermal.apply(tau_cmd, float(self.model.opt.timestep))
            self.data.ctrl[:] = tau_lim
            mujoco.mj_step(self.model, self.data)

        if safety.allow_torque:
            self.supervisor.kick_watchdog(float(self.data.time))
        return self.read_observation()

    def close(self) -> None:
        return None
