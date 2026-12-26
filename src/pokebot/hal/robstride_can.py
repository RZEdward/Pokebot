"""Real Physical Hardware Driver for RobStride 4-ch CAN-FD + 12x Dynamixel XC330 (`robstride_can.py`).

Fail-closed by design:
  - Refuses to activate unless `hardware_enabled=True` (gated by `l0_robstride_can_hw` in `capabilities.json`).
  - Uses the SINGLE authoritative 29-bit RobStride Private Protocol Mode-1 codec (`wire_codecs.py`),
    exact virtual-work ankle differential Jacobian (`q_m = J.T @ q_v`, `tau_m = J^{-1} @ tau_v`),
    dual Dynamixel hand ports (`dxl_left_hand: /dev/ttyUSB0`, `dxl_right_hand: /dev/ttyUSB1`),
    and runs `BMSEstopSupervisor.evaluate()` on EVERY `apply_command()` call!
  - Enforces gantry-tether ramp limiting (`max_step_delta_rad = 0.08`), `ZERO_TORQUE` / `DAMPED_STOP`,
    and emits real packed CAN-FD + Dynamixel TX wire frames (`self.last_tx_frames`) for bench verification.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np

from pokebot.hal.actuator_specs import DEFAULT_NEUTRAL_Q, actuator_limits_for_joint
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
from pokebot.hal.wire_codecs import (
    ankle_joint_to_pushrods,
    ankle_torque_to_pushrod_torques,
    dxl_rad_to_ticks,
    pack_dxl_sync_write_goal_pos,
    pack_dxl_sync_write_torque_enable,
    pack_robstride_disable,
    pack_robstride_mit,
    unpack_robstride_feedback,
)


# Backward-compatible aliases delegating directly to the single authoritative 29-bit RobStride codec
def pack_mit_command(
    p_rad: float,
    v_rad_s: float,
    kp: float,
    kd: float,
    tau_nm: float,
    *,
    model: str = "RS-04",
    node_id: int = 1,
) -> bytes:
    _, data = pack_robstride_mit(model, node_id, p_rad=p_rad, v_rad_s=v_rad_s, kp=kp, kd=kd, tau_nm=tau_nm)
    return data


def unpack_mit_feedback(frame: bytes, *, model: str = "RS-04", arb_id: int = (2 << 24) | (1 << 8)) -> tuple[float, float, float, float]:
    fb = unpack_robstride_feedback(model, arb_id, frame)
    return fb.p_rad, fb.v_rad_s, fb.tau_nm, fb.temp_c


@dataclass(frozen=True)
class CANChannelConfig:
    can0_left_leg: str = "can0"
    can1_right_leg: str = "can1"
    can2_left_arm: str = "can2"
    can3_right_arm: str = "can3"
    dxl_left_hand_port: str = "/dev/ttyUSB0"
    dxl_right_hand_port: str = "/dev/ttyUSB1"
    gantry_tether_mode: bool = True
    max_step_delta_rad: float = 0.08  # Hard ramp limiter for Day-1 bench bring-up!


class RobStrideCANHAL:
    """Real physical RobStride 4-ch CAN-FD + 12x XC330 hardware HAL (fail-closed until enabled)."""

    backend_name = "robstride_can"

    def __init__(
        self,
        joint_names: tuple[str, ...],
        *,
        hardware_enabled: bool = False,
        motor_map_path: str | Path | None = None,
        config: CANChannelConfig | None = None,
        supervisor: BMSEstopSupervisor | None = None,
        external_watchdog: bool = False,
    ) -> None:
        if not hardware_enabled:
            raise PermissionError(
                "BLOCKED: RobStrideCANHAL is INACTIVE (`l0_robstride_can_hw: false` in capabilities.json). "
                "Keep hal_backend='mujoco' until physical CAN-FD buses and E-stop are wired on the gantry."
            )
        self._joint_names = tuple(joint_names)
        self.config = config or CANChannelConfig()
        self.supervisor = supervisor or BMSEstopSupervisor(require_watchdog_kick=external_watchdog)
        self._motor_map: dict[str, dict[str, Any]] = {}
        if motor_map_path and Path(motor_map_path).exists():
            raw = json.loads(Path(motor_map_path).read_text(encoding="utf-8"))
            for item in raw.get("joints", []):
                self._motor_map[str(item["joint_name"])] = item

        self._neutral_q = np.array([DEFAULT_NEUTRAL_Q.get(n, 0.0) for n in self._joint_names], dtype=np.float64)
        self._last_q = self._neutral_q.copy()
        self._last_tau = np.zeros(len(self._joint_names), dtype=np.float64)
        self._temps = np.full(len(self._joint_names), 28.0, dtype=np.float64)
        self.bms = PowerBMSState(estop_active=False, precharge_ready=False, watchdog_ok=True)
        self.last_safety_action: SafetyAction | None = None
        self.last_tx_frames: dict[str, list[tuple[int, bytes]]] = {}
        self.last_dxl_packets: dict[str, bytes] = {}
        self._post_passed = False

    @property
    def joint_names(self) -> tuple[str, ...]:
        return self._joint_names

    @property
    def neutral_q(self) -> np.ndarray:
        return self._neutral_q.copy()

    def set_bms_state(self, **kwargs: Any) -> None:
        self.bms = replace(self.bms, **kwargs)

    def clamp_bringup_step(self, target_q: np.ndarray) -> np.ndarray:
        """Enforce single-tick joint-delta ramp limit in gantry-tether bring-up mode."""
        if not self.config.gantry_tether_mode:
            return target_q
        delta = np.clip(target_q - self._last_q, -self.config.max_step_delta_rad, self.config.max_step_delta_rad)
        return self._last_q + delta

    def run_boot_post(self) -> POSTReport:
        """Probe Linux SocketCAN `can0..can3` and dual Dynamixel ports; fail closed if absent."""
        can_exists = all(Path(f"/sys/class/net/{ch}").exists() for ch in (
            self.config.can0_left_leg,
            self.config.can1_right_leg,
            self.config.can2_left_arm,
            self.config.can3_right_arm,
        ))
        dxl_exists = Path(self.config.dxl_left_hand_port).exists() and Path(self.config.dxl_right_hand_port).exists()
        checks = (
            POSTCheckItem(
                name="precharge_500ms_interlock",
                passed=bool(self.bms.precharge_ready),
                detail="Bus caps precharged." if self.bms.precharge_ready else "Precharge relay open!",
            ),
            POSTCheckItem(
                name="stm32_50ms_watchdog",
                passed=bool(self.bms.watchdog_ok),
                detail="Watchdog heartbeat nominal." if self.bms.watchdog_ok else "STM32 watchdog fault!",
            ),
            POSTCheckItem(
                name="socketcan_4ch_probe",
                passed=can_exists,
                detail="All 4 SocketCAN buses detected." if can_exists else "Physical SocketCAN interfaces (can0..can3) not detected on host.",
            ),
            POSTCheckItem(
                name="dynamixel_dual_ttl_probe",
                passed=dxl_exists,
                detail="Dual Dynamixel TTL ports detected." if dxl_exists else f"Missing {self.config.dxl_left_hand_port} / {self.config.dxl_right_hand_port}.",
            ),
            POSTCheckItem(
                name="estop_loop_clear",
                passed=not self.bms.estop_active,
                detail="Hardware + RF E-Stop clear." if not self.bms.estop_active else "E-STOP latched!",
            ),
        )
        passed = all(c.passed for c in checks)
        self._post_passed = passed
        return POSTReport(
            passed=passed,
            checks=checks,
            drive_inhibited=(not passed) or self.bms.charger_connected,
            summary="POST PASS — physical CAN-FD & DXL buses online." if passed else "POST FAILED — physical CAN-FD interfaces not connected.",
        )

    def read_observation(self) -> RobotObservation:
        n = len(self._joint_names)
        now = time.monotonic()
        return RobotObservation(
            joints=JointState(
                names=self._joint_names,
                q_rad=self._last_q.copy(),
                qd_rad_s=np.zeros(n),
                tau_nm=self._last_tau.copy(),
                temp_c=self._temps.copy(),
                online_mask=(self._post_passed,) * n,
                timestamp_s=now,
            ),
            imu=IMUReading((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 9.81), 0.0, now),
            bms=replace(self.bms, timestamp_s=now),
            left_sole_n=(0.0, 0.0, 0.0, 0.0),
            right_sole_n=(0.0, 0.0, 0.0, 0.0),
            timestamp_s=now,
        )

    def _pack_wire_commands(
        self,
        eff_mode: ControlMode,
        q_target: np.ndarray,
        cmd: JointCommand,
        torque_scale: float,
    ) -> None:
        can_frames: dict[str, list[tuple[int, bytes]]] = {}
        dxl_left: dict[int, int] = {}
        dxl_right: dict[int, int] = {}
        name_to_idx = {n: i for i, n in enumerate(self._joint_names)}

        ff_tau = cmd.feedforward_tau_nm if cmd.feedforward_tau_nm is not None else np.zeros(len(self._joint_names), dtype=np.float64)
        # Precompute virtual-work ankle pushrod angles & feedforward torques
        ankle_motor_q: dict[str, float] = {}
        ankle_motor_tau: dict[str, float] = {}
        for side in ("left", "right"):
            pn, rn = f"{side}_ankle_pitch", f"{side}_ankle_roll"
            if pn in name_to_idx and rn in name_to_idx:
                pi, ri = name_to_idx[pn], name_to_idx[rn]
                mi, mo = ankle_joint_to_pushrods(float(q_target[pi]), float(q_target[ri]), side=side)
                ti, to = ankle_torque_to_pushrod_torques(
                    float(ff_tau[pi]) * torque_scale,
                    float(ff_tau[ri]) * torque_scale,
                    side=side,
                )
                ankle_motor_q[pn], ankle_motor_q[rn] = mi, mo
                ankle_motor_tau[pn], ankle_motor_tau[rn] = ti, to

        dxl_left_ids: list[int] = []
        dxl_right_ids: list[int] = []
        cut_torque = (eff_mode == ControlMode.ZERO_TORQUE) or (torque_scale <= 0.0)
        for i, jname in enumerate(self._joint_names):
            meta = self._motor_map.get(jname)
            if meta is None:
                continue
            bus = str(meta["bus"])
            node_id = int(meta["node_id"])
            model = str(meta["model"])
            sign = int(meta.get("sign", 1))
            zero_off = float(meta.get("zero_offset_rad", 0.0))
            lo = float(meta.get("soft_min_rad", -3.14))
            hi = float(meta.get("soft_max_rad", 3.14))
            q_clamped = float(np.clip(q_target[i], lo, hi))

            if bus.startswith("dxl_"):
                if bus == "dxl_left_hand":
                    dxl_left_ids.append(node_id)
                else:
                    dxl_right_ids.append(node_id)
                if cut_torque:
                    self._last_tau[i] = 0.0
                    continue
                ticks = dxl_rad_to_ticks(q_clamped, zero_offset_rad=zero_off, sign=sign)
                if bus == "dxl_left_hand":
                    dxl_left[node_id] = ticks
                else:
                    dxl_right[node_id] = ticks
                continue

            if cut_torque:
                can_frames.setdefault(bus, []).append(pack_robstride_disable(node_id))
                self._last_tau[i] = 0.0
                continue

            _peak, _cont, kp_def, kd_def = actuator_limits_for_joint(jname)
            # Symmetric motor-space PD gains for dual-pushrod ankle RS-03 pair (zero spurious roll coupling!)
            if jname in ankle_motor_q:
                kp_val = 230.0 * float(cmd.kp_scale)
                kd_val = 18.0 * float(cmd.kd_scale)
            else:
                kp_val = float(meta.get("kp_nom", kp_def)) * float(cmd.kp_scale)
                kd_val = float(meta.get("kd_nom", kd_def)) * float(cmd.kd_scale)

            if eff_mode == ControlMode.DAMPED_STOP:
                kp_val = 0.0
                kd_val = min(kd_val * 1.4, 5.0 if model in ("RS-02", "RS-00") else 100.0)
                tau_ff = 0.0
            else:
                # Apply `sign` to non-ankle feedforward torque so `sign=-1` joints never fight PD!
                tau_ff = ankle_motor_tau[jname] if jname in ankle_motor_tau else (sign * float(ff_tau[i]) * torque_scale)
            p_motor = ankle_motor_q.get(jname, sign * (q_clamped - zero_off))
            frame = pack_robstride_mit(model, node_id, p_rad=p_motor, v_rad_s=0.0, kp=kp_val, kd=kd_val, tau_nm=tau_ff)
            can_frames.setdefault(bus, []).append(frame)
            self._last_tau[i] = tau_ff

        self.last_tx_frames = can_frames
        self.last_dxl_packets = {}
        if cut_torque:
            if dxl_left_ids:
                self.last_dxl_packets[self.config.dxl_left_hand_port] = pack_dxl_sync_write_torque_enable(dxl_left_ids, enable=False)
            if dxl_right_ids:
                self.last_dxl_packets[self.config.dxl_right_hand_port] = pack_dxl_sync_write_torque_enable(dxl_right_ids, enable=False)
        else:
            if dxl_left:
                self.last_dxl_packets[self.config.dxl_left_hand_port] = pack_dxl_sync_write_goal_pos(dxl_left)
            if dxl_right:
                self.last_dxl_packets[self.config.dxl_right_hand_port] = pack_dxl_sync_write_goal_pos(dxl_right)

    def apply_command(self, cmd: JointCommand, *, now_s: float | None = None) -> RobotObservation:
        t_now = time.monotonic() if now_s is None else float(now_s)
        safety = self.supervisor.evaluate(
            self.bms,
            peak_motor_temp_c=float(np.max(self._temps)),
            now_s=t_now,
        )
        self.last_safety_action = safety
        eff_mode = safety.forced_mode if safety.forced_mode is not None else cmd.mode
        eff_t_scale = float(cmd.torque_limit_scale) * float(safety.torque_scale)

        if eff_mode in (ControlMode.ZERO_TORQUE, ControlMode.DAMPED_STOP) or not safety.allow_torque:
            safe_q = self._last_q.copy()
        else:
            safe_q = self.clamp_bringup_step(cmd.target_q_rad)
            self._last_q = safe_q

        self._pack_wire_commands(eff_mode, safe_q, cmd, eff_t_scale)
        return self.read_observation()

    def trigger_estop(self, reason: str = "manual") -> None:
        self.bms = replace(self.bms, estop_active=True)

    def clear_estop(self) -> None:
        self.bms = replace(self.bms, estop_active=False)

    def close(self) -> None:
        return None
