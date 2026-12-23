"""Simple model-based controllers used as inspectable task baselines."""

from __future__ import annotations

from typing import Any

import mujoco
import numpy as np

from robot_twin.locomotion import resolve_joint_roles


def ankle_upright_pd_target_offsets(env: Any, settings: dict[str, Any]) -> np.ndarray:
    """Return ankle target offsets in radians from body-frame tilt and angular rate.

    This is a compact reference baseline, not a hardware controller. Gains and joint
    mappings are embodiment configuration values and must be retuned after calibration.
    """
    q0 = int(getattr(env, "_root_qpos_adr", 0))
    v0 = int(getattr(env, "_root_qvel_adr", 0))
    rotation = np.empty(9)
    mujoco.mju_quat2Mat(rotation, env.data.qpos[q0 + 3 : q0 + 7])
    gravity_body = rotation.reshape(3, 3).T @ np.array([0.0, 0.0, -1.0])
    pitch_target = (
        settings["proportional_gain"] * gravity_body[0]
        - settings["angular_damping"] * env.data.qvel[v0 + 4]
    )
    roll_target = (
        settings["proportional_gain"] * gravity_body[1]
        - settings["angular_damping"] * env.data.qvel[v0 + 3]
    )
    if settings.get("gravity_slope_feedforward", False):
        gravity_world = np.asarray(env.model.opt.gravity, dtype=np.float64)
        gravity_norm = max(float(np.linalg.norm(gravity_world)), 1e-9)
        gx, gy, gz = gravity_world / gravity_norm
        # The surface curriculum represents a slope as an equivalent gravity tilt
        # while keeping the contact plane level. Add the corresponding steady ankle
        # offset so the proportional attitude term does not have to hold a permanent
        # gravity error by itself. On level ground both offsets are exactly zero.
        pitch_target += settings.get("pitch_slope_feedforward_scale", 1.0) * np.arctan2(gx, -gz)
        roll_target += settings.get("roll_slope_feedforward_scale", 1.0) * np.arctan2(-gy, -gz)
    joint_index = {name: index for index, name in enumerate(env.joint_names)}
    role_map = resolve_joint_roles(env.joint_names, config=getattr(env, "config", None))
    pitch_joints = settings.get("pitch_ankle_joints") or [
        role_map[r] for r in ("left_ankle_pitch", "right_ankle_pitch") if r in role_map
    ]
    roll_joints = settings.get("roll_ankle_joints") or [
        role_map[r] for r in ("left_ankle_roll", "right_ankle_roll") if r in role_map
    ]
    target_offsets = np.zeros(env.model.nu, dtype=np.float64)
    for name in pitch_joints:
        index = joint_index.get(name)
        if index is not None:
            target_offsets[index] = pitch_target
    for name in roll_joints:
        index = joint_index.get(name)
        if index is not None:
            target_offsets[index] = roll_target
    return target_offsets


def ankle_upright_pd_action(env: Any, settings: dict[str, Any]) -> np.ndarray:
    """Return the ankle-PD target as normalized actions for the configured span."""
    target_offsets = ankle_upright_pd_target_offsets(env, settings)
    action = target_offsets / env.action_spans
    return np.clip(action, -1.0, 1.0).astype(np.float32)
