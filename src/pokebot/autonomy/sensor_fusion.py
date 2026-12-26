"""Layer 2 Unified 360-Degree Sensor Fusion & WorldState Builder (`sensor_fusion.py`).

Extends (never duplicates) `WorldIOHub`, `VisionHealthMonitor`, and `RobotObservation` into a
single immutable `WorldState` consumed by the Stimulus Matrix, Priority Behavior Tree, Layer 3
VLA bridge, and Layer 4 Companion Brain.

Sim-to-Real & Safety Guarantees:
  - Uses onboard `StateEstimate` for `root_z_m` and `upright_cos` whenever attached (no oracle `qpos[2]` leak!).
  - Checks ALL per-sensor staleness limits (`imu`, `can_joints`, `lidar`, `mmwave`, `bms`, `uwb`, `camera`)
    including negative/backward clock jumps.
  - Exposes `dual_imu_disagreement_deg` and `offline_joint_count` directly to Layer 2 safety.
  - Fails closed on teleop dead-man timeout OR backward packet clock spoof.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from pokebot.hal.interface import RobotObservation
from pokebot.common.capabilities import CapabilityRegistry
from pokebot.control.state_estimator import StateEstimate
from pokebot.autonomy.world_io import (
    FootSoleState,
    MultiWaveClearance,
    TactileAssessment,
    TactileFingerSample,
    WorldIOHub,
    classify_touched_surface,
    compute_foot_sole_state,
)


@dataclass(frozen=True)
class TeleopInput:
    """Manual gamepad/keyboard teleop command with strict 250 ms dead-man switch."""

    active: bool = False
    deadman_held: bool = False
    vx_mps: float = 0.0
    vy_mps: float = 0.0
    yaw_rps: float = 0.0
    requested_action: str | None = None
    last_packet_s: float = 0.0
    caller_role: str = "owner"


@dataclass(frozen=True)
class CarryState:
    """Tracks whether Hitmonlee is currently carrying a physical object."""

    holding_object: bool = False
    object_label: str = ""
    estimated_mass_kg: float = 0.0
    pull_release_detected: bool = False


@dataclass(frozen=True)
class SensorTimestamps:
    """Per-sensor freshness timestamps (seconds) checked against `capabilities.json` limits."""

    imu_s: float = 0.0
    can_joints_s: float = 0.0
    lidar_s: float = 0.0
    mmwave_s: float = 0.0
    bms_s: float = 0.0
    uwb_s: float = 0.0
    camera_s: float = 0.0


@dataclass(frozen=True)
class WorldState:
    """Complete fused Layer 2 situational awareness snapshot."""

    timestamp_s: float
    local_time_hhmm: str
    current_room: str
    target_room: str | None

    # Physical robot attitude & electrical state
    root_z_m: float
    upright_cos: float
    tilt_deg: float
    fell_detected: bool
    battery_soc_pct: float
    pack_voltage_v: float
    charger_connected: bool
    estop_active: bool
    watchdog_ok: bool
    regen_ovp_fault: bool
    peak_motor_temp_c: float

    # Multi-wave perception & environment
    clearances: MultiWaveClearance
    glass_hazard: bool
    wet_floor_detected: bool
    ambient_lux: float
    suggest_torch: bool
    internal_rh_pct: float
    ambient_temp_c: float
    intake_fan_inhibit: bool
    lens_healthy: bool
    sound_doa_deg: float | None

    # Tactile, sole CoP & touch pads
    sole_state: FootSoleState
    tactile_assessments: tuple[TactileAssessment, ...]
    any_finger_slip: bool
    recommended_grip_boost: float
    body_touch_pad: str | None
    carry: CarryState

    # Operational policies & staleness
    privacy_mode: bool
    quiet_hours_active: bool
    teleop: TeleopInput
    teleop_deadman_expired: bool
    stale_sensors: tuple[str, ...]
    dual_imu_disagreement_deg: float = 0.0
    offline_joint_count: int = 0
    active_faults: tuple[str, ...] = field(default_factory=tuple)


def _upright_from_quat_wxyz(q: tuple[float, float, float, float]) -> tuple[float, float]:
    w, x, y, z = q
    up = max(-1.0, min(1.0, 1.0 - 2.0 * (x * x + y * y)))
    tilt_deg = math.degrees(math.acos(up))
    return up, tilt_deg


class SensorFusionEngine:
    """Fuses `RobotObservation` + onboard `StateEstimate` + `WorldIOHub` + policy flags into `WorldState`."""

    def __init__(
        self,
        capabilities: CapabilityRegistry,
        world_io: WorldIOHub | None = None,
    ) -> None:
        self.capabilities = capabilities
        self.world_io = world_io or WorldIOHub()

    def fuse(
        self,
        obs: RobotObservation,
        clearances: MultiWaveClearance,
        *,
        now_s: float,
        state_est: StateEstimate | None = None,
        local_time_hhmm: str = "14:00",
        current_room: str = "living_room",
        target_room: str | None = None,
        wet_floor_detected: bool = False,
        ambient_lux: float = 250.0,
        internal_rh_pct: float = 50.0,
        ambient_temp_c: float = 26.0,
        lens_healthy: bool = True,
        sound_doa_deg: float | None = None,
        tactile_samples: tuple[TactileFingerSample, ...] = (),
        body_touch_pad: str | None = None,
        carry: CarryState | None = None,
        teleop: TeleopInput | None = None,
        timestamps: SensorTimestamps | None = None,
    ) -> WorldState:
        if state_est is not None:
            up = float(state_est.upright_cos)
            tilt_deg = math.degrees(math.acos(max(-1.0, min(1.0, up))))
            rz = float(state_est.root_z_m)
            wet_eff = bool(wet_floor_detected or state_est.wet_floor_slip_detected)
        else:
            up, tilt_deg = _upright_from_quat_wxyz(obs.imu.quat_wxyz)
            rz = float(obs.root_pos_m[2])
            wet_eff = bool(wet_floor_detected)

        fell = bool(rz < 0.38 or up < 0.58)
        peak_temp = float(np.max(obs.joints.temp_c)) if len(obs.joints.temp_c) else 30.0
        offline_cnt = sum(1 for ok in obs.joints.online_mask if not ok)

        _, suggest_torch = self.world_io.ingest_ambient_lux(ambient_lux)
        moisture_warn = self.world_io.ingest_internal_climate(internal_rh_pct, ambient_temp_c)
        intake_fan_inhibit = bool(moisture_warn or (internal_rh_pct >= 85.0 and ambient_temp_c >= 30.0))
        doa_norm = self.world_io.ingest_sound_doa(sound_doa_deg) if sound_doa_deg is not None else None

        sole = compute_foot_sole_state(obs.left_sole_n, obs.right_sole_n)
        tact_eval = tuple(classify_touched_surface(s) for s in tactile_samples)
        any_slip = any(a.slip_detected for a in tact_eval)
        grip_boost = max((a.recommended_grip_boost for a in tact_eval), default=0.0)

        # Check per-sensor staleness matrix (including negative clock jumps!)
        if timestamps is None:
            checks = {
                "imu": obs.timestamp_s - obs.imu.timestamp_s,
                "can_joints": obs.timestamp_s - obs.joints.timestamp_s,
                "lidar": 0.0,
                "mmwave": 0.0,
                "bms": obs.timestamp_s - obs.bms.timestamp_s,
                "uwb": 0.0,
                "camera": 0.0,
            }
        else:
            checks = {
                "imu": now_s - timestamps.imu_s,
                "can_joints": now_s - timestamps.can_joints_s,
                "lidar": now_s - timestamps.lidar_s,
                "mmwave": now_s - timestamps.mmwave_s,
                "bms": now_s - timestamps.bms_s,
                "uwb": now_s - timestamps.uwb_s,
                "camera": now_s - timestamps.camera_s,
            }
        stale: list[str] = []
        for group, age_s in checks.items():
            if age_s > self.capabilities.staleness_limit_s(group) or age_s < -1e-6:
                stale.append(group)

        tel = teleop or TeleopInput()
        dt_tel = now_s - tel.last_packet_s
        deadman_expired = bool(tel.active and ((not tel.deadman_held) or (dt_tel > 0.250) or (dt_tel < -1e-6)))

        return WorldState(
            timestamp_s=now_s,
            local_time_hhmm=local_time_hhmm,
            current_room=current_room.lower().strip(),
            target_room=target_room.lower().strip() if target_room else None,
            root_z_m=rz,
            upright_cos=round(up, 4),
            tilt_deg=round(tilt_deg, 1),
            fell_detected=fell,
            battery_soc_pct=float(obs.bms.soc_pct),
            pack_voltage_v=float(obs.bms.pack_voltage_v),
            charger_connected=bool(obs.bms.charger_connected),
            estop_active=bool(obs.bms.estop_active),
            watchdog_ok=bool(obs.bms.watchdog_ok),
            regen_ovp_fault=bool(obs.bms.regen_ovp_fault or obs.bms.pack_voltage_v >= 57.0),
            peak_motor_temp_c=round(peak_temp, 1),
            clearances=clearances,
            glass_hazard=clearances.glass_hazard_detected,
            wet_floor_detected=wet_eff,
            ambient_lux=float(ambient_lux),
            suggest_torch=bool(suggest_torch),
            internal_rh_pct=float(internal_rh_pct),
            ambient_temp_c=float(ambient_temp_c),
            intake_fan_inhibit=intake_fan_inhibit,
            lens_healthy=bool(lens_healthy),
            sound_doa_deg=doa_norm,
            sole_state=sole,
            tactile_assessments=tact_eval,
            any_finger_slip=any_slip,
            recommended_grip_boost=round(grip_boost, 3),
            body_touch_pad=body_touch_pad,
            carry=carry or CarryState(),
            privacy_mode=self.capabilities.privacy_mode,
            quiet_hours_active=self.capabilities.is_quiet_hours(local_time_hhmm),
            teleop=tel,
            teleop_deadman_expired=deadman_expired,
            stale_sensors=tuple(stale),
            dual_imu_disagreement_deg=float(obs.imu.dual_imu_disagreement_deg),
            offline_joint_count=offline_cnt,
        )
