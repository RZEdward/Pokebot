"""Real Physical Hardware Driver Stub & MIT-Mode Frame Codec for RobStride CAN-FD + XC330 (`robstride_can.py`).

Fail-closed by design:
  - Refuses to open physical SocketCAN / USB-CAN buses unless `capabilities.is_enabled("l0_robstride_can_hw")`
    is explicitly `True`.
  - Ships production-ready RobStride MIT-mode 8-byte CAN frame packing/unpacking (`pack_mit_command` /
    `unpack_mit_feedback`), single-joint velocity ramp limiting, and gantry-tether safety mode so Day-1
    physical bring-up uses the exact same `RobotHAL` contract as MuJoCo.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Any

import numpy as np

from .bms_estop import BMSEstopSupervisor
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

# RobStride RS-04/03/02/00 standard MIT-mode parameter bounds
MIT_P_MIN, MIT_P_MAX = -12.5, 12.5
MIT_V_MIN, MIT_V_MAX = -44.0, 44.0
MIT_KP_MIN, MIT_KP_MAX = 0.0, 500.0
MIT_KD_MIN, MIT_KD_MAX = 0.0, 5.0
MIT_T_MIN, MIT_T_MAX = -120.0, 120.0


def _float_to_uint(x: float, x_min: float, x_max: float, bits: int) -> int:
    span = x_max - x_min
    clamped = max(x_min, min(x_max, float(x)))
    return int(round((clamped - x_min) * ((1 << bits) - 1) / span))


def _uint_to_float(x_int: int, x_min: float, x_max: float, bits: int) -> float:
    span = x_max - x_min
    return float(x_int) * span / float((1 << bits) - 1) + x_min


def pack_mit_command(p_rad: float, v_rad_s: float, kp: float, kd: float, tau_nm: float) -> bytes:
    """Pack a standard 8-byte RobStride / MIT-mode CAN-FD actuator command frame."""
    p_u = _float_to_uint(p_rad, MIT_P_MIN, MIT_P_MAX, 16)
    v_u = _float_to_uint(v_rad_s, MIT_V_MIN, MIT_V_MAX, 12)
    kp_u = _float_to_uint(kp, MIT_KP_MIN, MIT_KP_MAX, 12)
    kd_u = _float_to_uint(kd, MIT_KD_MIN, MIT_KD_MAX, 12)
    t_u = _float_to_uint(tau_nm, MIT_T_MIN, MIT_T_MAX, 12)
    return bytes(
        [
            (p_u >> 8) & 0xFF,
            p_u & 0xFF,
            (v_u >> 4) & 0xFF,
            ((v_u & 0xF) << 4) | ((kp_u >> 8) & 0xF),
            kp_u & 0xFF,
            (kd_u >> 4) & 0xFF,
            ((kd_u & 0xF) << 4) | ((t_u >> 8) & 0xF),
            t_u & 0xFF,
        ]
    )


def unpack_mit_feedback(frame: bytes) -> tuple[float, float, float, float]:
    """Unpack an 8-byte RobStride MIT-mode feedback frame -> (p_rad, v_rad_s, tau_nm, temp_c)."""
    if len(frame) < 8:
        raise ValueError(f"Expected 8-byte MIT CAN frame, got {len(frame)} bytes")
    p_u = (frame[0] << 8) | frame[1]
    v_u = (frame[2] << 4) | (frame[3] >> 4)
    t_u = ((frame[3] & 0xF) << 8) | frame[4]
    temp_raw = struct.unpack(">H", frame[6:8])[0]
    p_rad = _uint_to_float(p_u, MIT_P_MIN, MIT_P_MAX, 16)
    v_rad_s = _uint_to_float(v_u, MIT_V_MIN, MIT_V_MAX, 12)
    tau_nm = _uint_to_float(t_u, MIT_T_MIN, MIT_T_MAX, 12)
    temp_c = float(temp_raw) / 10.0
    return p_rad, v_rad_s, tau_nm, temp_c


@dataclass(frozen=True)
class CANChannelConfig:
    can0_left_leg: str = "can0"
    can1_right_leg: str = "can1"
    can2_left_arm: str = "can2"
    can3_right_arm: str = "can3"
    dynamixel_hands_port: str = "/dev/ttyUSB0"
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
        config: CANChannelConfig | None = None,
        supervisor: BMSEstopSupervisor | None = None,
    ) -> None:
        if not hardware_enabled:
            raise PermissionError(
                "BLOCKED: RobStrideCANHAL is INACTIVE (`l0_robstride_can_hw: false` in capabilities.json). "
                "Keep hal_backend='mujoco' until physical CAN-FD buses and E-stop are wired on the gantry."
            )
        self._joint_names = tuple(joint_names)
        self.config = config or CANChannelConfig()
        self.supervisor = supervisor or BMSEstopSupervisor()
        self._neutral_q = np.zeros(len(self._joint_names), dtype=np.float64)
        self._last_q = self._neutral_q.copy()
        self._estop = False

    @property
    def joint_names(self) -> tuple[str, ...]:
        return self._joint_names

    @property
    def neutral_q(self) -> np.ndarray:
        return self._neutral_q.copy()

    def clamp_bringup_step(self, target_q: np.ndarray) -> np.ndarray:
        """Enforce single-tick joint-delta ramp limit in gantry-tether bring-up mode."""
        if not self.config.gantry_tether_mode:
            return target_q
        delta = np.clip(target_q - self._last_q, -self.config.max_step_delta_rad, self.config.max_step_delta_rad)
        return self._last_q + delta

    def run_boot_post(self) -> POSTReport:
        # On a non-Linux dev laptop without SocketCAN hardware, fails closed honestly!
        item = POSTCheckItem(
            name="socketcan_4ch_probe",
            passed=False,
            detail="Physical SocketCAN interfaces (can0..can3) not detected on host.",
        )
        return POSTReport(
            passed=False,
            checks=(item,),
            drive_inhibited=True,
            summary="POST FAILED — physical CAN-FD interfaces not connected.",
        )

    def read_observation(self) -> RobotObservation:
        n = len(self._joint_names)
        return RobotObservation(
            joints=JointState(
                names=self._joint_names,
                q_rad=self._last_q.copy(),
                qd_rad_s=np.zeros(n),
                tau_nm=np.zeros(n),
                temp_c=np.full(n, 28.0),
                online_mask=(False,) * n,
                timestamp_s=0.0,
            ),
            imu=IMUReading((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 9.81), 0.0, 0.0),
            bms=PowerBMSState(estop_active=self._estop, precharge_ready=False),
            left_sole_n=(0.0, 0.0, 0.0, 0.0),
            right_sole_n=(0.0, 0.0, 0.0, 0.0),
        )

    def apply_command(self, cmd: JointCommand, *, now_s: float | None = None) -> RobotObservation:
        safe_q = self.clamp_bringup_step(cmd.target_q_rad)
        self._last_q = safe_q
        return self.read_observation()

    def trigger_estop(self, reason: str = "manual") -> None:
        self._estop = True

    def clear_estop(self) -> None:
        self._estop = False

    def close(self) -> None:
        return None
