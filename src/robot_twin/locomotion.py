"""Inspectable phase-based locomotion reference and embodiment-agnostic joint role lookup.

The trajectory is a research baseline, not a balance controller or a hardware gait.
Joint names and action scaling are resolved dynamically from the selected robot
embodiment configuration or MJCF actuator list (supporting 28-DOF V1, 30-DOF
Hitmonlee V2, and future Pokebot embodiments).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

# Ordered alias table mapping canonical locomotion roles to common embodiment joint names.
# Exact canonical names always take priority; aliases cover V2 (e.g., left_knee, left_elbow)
# and common URDF/MJCF naming conventions across diverse robot morphologies.
_ROLE_ALIASES: dict[str, tuple[str, ...]] = {
    "waist_yaw": ("waist_yaw", "torso_yaw", "spine_yaw", "lumbar_yaw", "abdomen_z"),
    "waist_pitch": ("waist_pitch", "torso_pitch", "spine_pitch", "lumbar_pitch", "abdomen_y"),
    **{
        f"{side}_{role}": tuple(
            alias.format(side=side, short=short)
            for alias in aliases
        )
        for side, short in (("left", "l"), ("right", "r"))
        for role, aliases in (
            ("hip_pitch", ("{side}_hip_pitch", "{short}_hip_pitch", "{side}_hip_y", "{side}_hip_flexion", "hip_pitch_{side}")),
            ("hip_roll", ("{side}_hip_roll", "{short}_hip_roll", "{side}_hip_x", "{side}_hip_abduction", "hip_roll_{side}")),
            ("hip_yaw", ("{side}_hip_yaw", "{short}_hip_yaw", "{side}_hip_z", "{side}_hip_rotation", "hip_yaw_{side}")),
            ("knee_pitch", ("{side}_knee_pitch", "{side}_knee", "{short}_knee_pitch", "{short}_knee", "{side}_knee_joint", "{side}_knee_flexion", "{side}_knee_y", "knee_{side}")),
            ("ankle_pitch", ("{side}_ankle_pitch", "{short}_ankle_pitch", "{side}_ankle_y", "{side}_ankle_flexion", "ankle_pitch_{side}")),
            ("ankle_roll", ("{side}_ankle_roll", "{short}_ankle_roll", "{side}_ankle_x", "{side}_ankle_inversion", "ankle_roll_{side}")),
            ("shoulder_pitch", ("{side}_shoulder_pitch", "{short}_shoulder_pitch", "{side}_shoulder_y", "shoulder_pitch_{side}")),
            ("shoulder_roll", ("{side}_shoulder_roll", "{short}_shoulder_roll", "{side}_shoulder_x", "shoulder_roll_{side}")),
            ("shoulder_yaw", ("{side}_shoulder_yaw", "{short}_shoulder_yaw", "{side}_shoulder_z", "shoulder_yaw_{side}")),
            ("elbow_pitch", ("{side}_elbow_pitch", "{side}_elbow", "{short}_elbow_pitch", "{short}_elbow", "{side}_elbow_joint", "{side}_elbow_flexion", "{side}_elbow_y", "elbow_{side}")),
        )
    },
}


def resolve_joint_roles(
    joint_names: Sequence[str],
    *,
    explicit_roles: Mapping[str, str] | None = None,
    config: Mapping[str, Any] | None = None,
) -> dict[str, str]:
    """Resolve canonical locomotion joint roles to actual embodiment joint names.

    Resolution priority:
      1. Explicit ``explicit_roles`` mapping (or ``config["joint_roles"]``).
      2. Exact canonical role name match in ``joint_names``.
      3. Ordered embodiment-agnostic alias lookup (case-insensitive).

    Roles absent on an embodiment (e.g., fixed-waist V2 without ``waist_yaw``,
    or extra hand/tail/wing DOFs) are safely omitted rather than raising.
    """
    available = set(joint_names)
    lower_to_actual = {name.lower(): name for name in joint_names}
    resolved: dict[str, str] = {}

    merged_explicit: dict[str, str] = {}
    if config and isinstance(config.get("joint_roles"), Mapping):
        for role, name in config["joint_roles"].items():
            if isinstance(role, str) and isinstance(name, str):
                merged_explicit[role] = name
    if explicit_roles:
        for role, name in explicit_roles.items():
            if isinstance(role, str) and isinstance(name, str):
                merged_explicit[role] = name

    for role, target in merged_explicit.items():
        if target in available:
            resolved[role] = target
        elif target.lower() in lower_to_actual:
            resolved[role] = lower_to_actual[target.lower()]

    for role, aliases in _ROLE_ALIASES.items():
        if role in resolved:
            continue
        if role in available:
            resolved[role] = role
            continue
        for alias in aliases:
            if alias in available:
                resolved[role] = alias
                break
            match = lower_to_actual.get(alias.lower())
            if match is not None:
                resolved[role] = match
                break

    return resolved


def phase_gait_action(
    env: Any,
    command: dict[str, float],
    simulation_time: float,
    settings: dict[str, Any],
    phase_offset_rad: float = 0.0,
) -> np.ndarray:
    """Map a bounded body-frame velocity command to normalized joint target offsets.

    This simple alternating-leg trajectory makes no claim of ZMP, capture-point, or
    contact-phase feedback. Evaluate it under a harness before using it as a training
    reference; residual learning can be layered over it only after the baseline moves.
    """
    vx = float(
        np.clip(command.get("vx_m_s", 0.0), -settings["max_speed_m_s"], settings["max_speed_m_s"])
    )
    vy = float(
        np.clip(command.get("vy_m_s", 0.0), -settings["max_speed_m_s"], settings["max_speed_m_s"])
    )
    yaw_rate = float(
        np.clip(
            command.get("yaw_rate_rad_s", 0.0),
            -settings["max_yaw_rate_rad_s"],
            settings["max_yaw_rate_rad_s"],
        )
    )
    frequency = float(settings["frequency_hz"])
    phase = 2.0 * np.pi * frequency * simulation_time + phase_offset_rad
    stride_length = min(
        abs(vx) / frequency,
        settings["max_stride_length_m"],
    )
    side_stride = min(abs(vy) / settings["max_speed_m_s"], 1.0)
    turn = yaw_rate / settings["max_yaw_rate_rad_s"]
    ramp = float(np.clip(simulation_time / settings["startup_ramp_s"], 0.0, 1.0))
    blend = ramp * ramp * (3.0 - 2.0 * ramp)
    joint_names = list(getattr(env, "joint_names", ()))
    n_actuators = int(getattr(getattr(env, "model", None), "nu", len(joint_names)))
    targets = np.zeros(n_actuators, dtype=np.float64)
    joint_index = {name: index for index, name in enumerate(joint_names)}
    role_map = resolve_joint_roles(
        joint_names,
        explicit_roles=settings.get("joint_roles"),
        config=getattr(env, "config", None),
    )

    def set_target(role: str, value: float) -> None:
        actual_name = role_map.get(role, role)
        index = joint_index.get(actual_name)
        if index is not None and index < n_actuators:
            targets[index] = np.clip(blend * value / max(env.action_spans[index], 1e-8), -1.0, 1.0)

    length_thigh, length_shank = settings["leg_segment_lengths_m"]
    hip_height = settings["hip_to_ground_nominal_m"]
    lift = settings["swing_clearance_m"]
    for side, label in ((1.0, "left"), (-1.0, "right")):
        leg_phase = (phase + (0.0 if side > 0 else np.pi)) % (2.0 * np.pi)
        cycle = leg_phase / (2.0 * np.pi)
        stance_fraction = settings["stance_fraction"]
        if cycle < stance_fraction:
            progress = cycle / stance_fraction
            foot_x = (0.5 - progress) * stride_length
            foot_z_down = hip_height
        else:
            progress = (cycle - stance_fraction) / (1.0 - stance_fraction)
            foot_x = (-0.5 + progress) * stride_length
            foot_z_down = hip_height - lift * np.sin(np.pi * progress)
        foot_x *= np.sign(vx)
        distance = float(np.hypot(foot_x, foot_z_down))
        distance = min(distance, length_thigh + length_shank - 1e-5)
        knee_cos = (distance**2 - length_thigh**2 - length_shank**2) / (
            2.0 * length_thigh * length_shank
        )
        knee_pitch = float(np.arccos(np.clip(knee_cos, -1.0, 1.0)))
        foot_angle = float(np.arctan2(foot_x, foot_z_down))
        leg_offset = float(
            np.arctan2(
                length_shank * np.sin(knee_pitch),
                length_thigh + length_shank * np.cos(knee_pitch),
            )
        )
        hip_pitch = -foot_angle - leg_offset
        ankle_pitch = -hip_pitch - knee_pitch
        # These lateral and turning terms only bias joint pose; they are not a
        # validated side-step or heading controller.
        hip_roll = -side * np.sign(vy) * settings["hip_roll_amplitude_rad"] * side_stride
        hip_yaw = side * turn * settings["hip_yaw_turn_amplitude_rad"]
        set_target(f"{label}_hip_pitch", hip_pitch)
        set_target(f"{label}_knee_pitch", knee_pitch)
        set_target(f"{label}_ankle_pitch", ankle_pitch)
        set_target(f"{label}_hip_roll", hip_roll)
        set_target(f"{label}_hip_yaw", hip_yaw)
        # Counter-swing arms to reduce angular-momentum demand on the trunk.
        set_target(f"{label}_shoulder_pitch", settings["arm_counter_swing"] * hip_pitch)
        swing_blend = max(0.0, np.sin(2.0 * np.pi * progress))
        set_target(
            f"{label}_elbow_pitch",
            settings["elbow_flex_amplitude_rad"] * swing_blend * side_stride,
        )

    set_target("waist_yaw", turn * settings.get("waist_yaw_turn_amplitude_rad", 0.0))
    return targets.astype(np.float32)
