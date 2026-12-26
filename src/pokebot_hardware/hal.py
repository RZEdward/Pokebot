"""Unified Layer 0 Hardware Abstraction Interface (`hal.py`).

Layers L1–L4 talk EXCLUSIVELY to `RobotHAL` so swapping `hal_backend: "mujoco"` -> `"robstride_can"`
requires ZERO code changes anywhere above Layer 0.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

import numpy as np


class ControlMode(str, Enum):
    POSITION_PD = "POSITION_PD"
    DAMPED_STOP = "DAMPED_STOP"
    ZERO_TORQUE = "ZERO_TORQUE"


@dataclass(frozen=True)
class JointState:
    names: tuple[str, ...]
    q_rad: np.ndarray
    qd_rad_s: np.ndarray
    tau_nm: np.ndarray
    temp_c: np.ndarray
    online_mask: tuple[bool, ...]
    timestamp_s: float


@dataclass(frozen=True)
class IMUReading:
    quat_wxyz: tuple[float, float, float, float]
    gyro_rad_s: tuple[float, float, float]
    accel_m_s2: tuple[float, float, float]
    dual_imu_disagreement_deg: float
    timestamp_s: float


@dataclass(frozen=True)
class PowerBMSState:
    pack_voltage_v: float = 51.2
    pack_current_a: float = 4.5
    soc_pct: float = 85.0
    max_cell_temp_c: float = 31.0
    charger_connected: bool = False
    regen_ovp_fault: bool = False
    precharge_ready: bool = True
    estop_active: bool = False
    watchdog_ok: bool = True
    timestamp_s: float = 0.0


@dataclass(frozen=True)
class JointCommand:
    target_q_rad: np.ndarray
    kp_scale: float = 1.0
    kd_scale: float = 1.0
    torque_limit_scale: float = 1.0
    mode: ControlMode = ControlMode.POSITION_PD
    feedforward_tau_nm: np.ndarray | None = None


@dataclass(frozen=True)
class POSTCheckItem:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class POSTReport:
    passed: bool
    checks: tuple[POSTCheckItem, ...]
    drive_inhibited: bool
    summary: str


@dataclass(frozen=True)
class RobotObservation:
    joints: JointState
    imu: IMUReading
    bms: PowerBMSState
    left_sole_n: tuple[float, float, float, float]
    right_sole_n: tuple[float, float, float, float]
    root_pos_m: tuple[float, float, float] = (0.0, 0.0, 0.64)
    timestamp_s: float = 0.0
    extra: dict = field(default_factory=dict)


class RobotHAL(Protocol):
    """500 Hz hardware abstraction contract shared by `MuJoCoRobotHAL` and `RobStrideCANHAL`."""

    @property
    def backend_name(self) -> str: ...

    @property
    def joint_names(self) -> tuple[str, ...]: ...

    @property
    def neutral_q(self) -> np.ndarray: ...

    def run_boot_post(self) -> POSTReport: ...

    def read_observation(self) -> RobotObservation: ...

    def apply_command(self, cmd: JointCommand, *, now_s: float | None = None) -> RobotObservation: ...

    def trigger_estop(self, reason: str = "manual") -> None: ...

    def clear_estop(self) -> None: ...

    def close(self) -> None: ...
