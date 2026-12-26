"""Authoritative L0 Actuator Specs & Neutral Posture (`src/pokebot/hal/actuator_specs.py`).

Single source of truth shared cleanly downward from L0 `pokebot.hal` (zero upward
imports into `pokebot.factory`, `pokebot.sim`, `pokebot.control`, or `pokebot.autonomy`).
Matches `embodiments/106_hitmonlee/spec/motor_map.json`, `spec/actuators.json`, and
`build/hitmonlee_v2_metallic.xml` 1:1 (including `shoulder_yaw` = RobStride RS-00
14.0 Nm peak / 5.0 Nm continuous and legal `kd <= 5.0` on RS-02/RS-00!).
"""

from __future__ import annotations

# (peak_nm, cont_nm, kp_default, kd_default) matched 1:1 to `spec/motor_map.json` & RobStride/DXL bounds
ACTUATOR_SPEC_BY_JOINT: dict[str, tuple[float, float, float, float]] = {
    "waist_yaw": (60.0, 24.0, 320.0, 24.0),
    "waist_pitch": (60.0, 24.0, 320.0, 24.0),
    "left_hip_yaw": (60.0, 24.0, 320.0, 24.0),
    "right_hip_yaw": (60.0, 24.0, 320.0, 24.0),
    "left_hip_roll": (60.0, 24.0, 320.0, 24.0),
    "right_hip_roll": (60.0, 24.0, 320.0, 24.0),
    "left_hip_pitch": (120.0, 45.0, 420.0, 32.0),
    "right_hip_pitch": (120.0, 45.0, 420.0, 32.0),
    "left_knee": (120.0, 45.0, 420.0, 32.0),
    "right_knee": (120.0, 45.0, 420.0, 32.0),
    "left_ankle_pitch": (108.0, 40.0, 260.0, 20.0),
    "right_ankle_pitch": (108.0, 40.0, 260.0, 20.0),
    "left_ankle_roll": (72.0, 28.0, 200.0, 16.0),
    "right_ankle_roll": (72.0, 28.0, 200.0, 16.0),
    "left_shoulder_pitch": (17.0, 6.5, 55.0, 4.5),
    "right_shoulder_pitch": (17.0, 6.5, 55.0, 4.5),
    "left_shoulder_roll": (17.0, 6.5, 55.0, 4.5),
    "right_shoulder_roll": (17.0, 6.5, 55.0, 4.5),
    "left_shoulder_yaw": (14.0, 5.0, 45.0, 4.5),
    "right_shoulder_yaw": (14.0, 5.0, 45.0, 4.5),
    "left_elbow": (14.0, 5.0, 38.0, 4.0),
    "right_elbow": (14.0, 5.0, 38.0, 4.0),
    "left_wrist_roll": (14.0, 5.0, 38.0, 4.0),
    "right_wrist_roll": (14.0, 5.0, 38.0, 4.0),
}

DEFAULT_NEUTRAL_Q: dict[str, float] = {
    "left_hip_pitch": -0.18,
    "right_hip_pitch": -0.18,
    "left_knee": 0.36,
    "right_knee": 0.36,
    "left_ankle_pitch": -0.18,
    "right_ankle_pitch": -0.18,
    "left_shoulder_pitch": 0.10,
    "right_shoulder_pitch": 0.10,
    "left_elbow": -0.25,
    "right_elbow": -0.25,
}


def actuator_limits_for_joint(jname: str) -> tuple[float, float, float, float]:
    """Return `(peak_nm, cont_nm, kp_default, kd_default)` for any Hitmonlee joint."""
    if jname in ACTUATOR_SPEC_BY_JOINT:
        return ACTUATOR_SPEC_BY_JOINT[jname]
    if "prox" in jname:
        return (0.92, 0.38, 3.2, 0.14)
    if "dist" in jname or "digit" in jname or "claw" in jname or "finger" in jname:
        return (0.60, 0.25, 2.4, 0.10)
    if "hip_pitch" in jname or "knee" in jname:
        return (120.0, 45.0, 420.0, 32.0)
    if "ankle_pitch" in jname:
        return (108.0, 40.0, 260.0, 20.0)
    if "ankle_roll" in jname:
        return (72.0, 28.0, 200.0, 16.0)
    if "hip" in jname or "waist" in jname:
        return (60.0, 24.0, 320.0, 24.0)
    if "shoulder_yaw" in jname or "elbow" in jname or "wrist" in jname:
        return (14.0, 5.0, 38.0, 4.0)
    if "shoulder" in jname:
        return (17.0, 6.5, 55.0, 4.5)
    return (14.0, 5.0, 38.0, 4.0)
