"""Cross-check a compiled MJCF against its robot config and CAD reference frames."""

from __future__ import annotations

from typing import Any

import mujoco
import numpy as np


def validate_model(model: mujoco.MjModel, config: dict[str, Any]) -> dict[str, Any]:
    """Fail fast on mismatched actuators, mass case, kinematic frames, or sensors."""
    expected_joints = config["joint_frames"]
    names = [row["name"] for row in expected_joints]
    grouped_names = [name for group in config["joint_groups"].values() for name in group]
    if len(names) != len(set(names)) or set(names) != set(grouped_names):
        raise ValueError("joint_frames must enumerate each configured joint exactly once")
    if model.nu != len(names):
        raise ValueError(f"MJCF has {model.nu} actuators but config has {len(names)} joints")
    torque_limits = config.get("actuator_torque_limits_nm", {})
    motor_control = config.get("torque_position_control")
    if motor_control is not None and not torque_limits:
        raise ValueError("Torque position control requires configured actuator torque limits")
    if torque_limits:
        if set(torque_limits) != set(names):
            raise ValueError(
                "actuator_torque_limits_nm must enumerate every configured joint exactly once"
            )
        torque_errors = []
        for actuator_id in range(model.nu):
            joint_id = int(model.actuator_trnid[actuator_id, 0])
            joint_name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, joint_id)
            expected_limit = float(torque_limits[joint_name])
            if not np.isfinite(expected_limit) or expected_limit <= 0:
                raise ValueError(f"Actuator {joint_name} must have a finite positive torque limit")
            if motor_control is None:
                if not model.actuator_forcelimited[actuator_id]:
                    raise ValueError(f"Actuator {joint_name} is missing a finite force limit")
                limits = model.actuator_forcerange[actuator_id]
            else:
                if (
                    model.actuator_trntype[actuator_id] != mujoco.mjtTrn.mjTRN_JOINT
                    or model.actuator_gaintype[actuator_id] != mujoco.mjtGain.mjGAIN_FIXED
                    or model.actuator_biastype[actuator_id] != mujoco.mjtBias.mjBIAS_NONE
                    or model.actuator_dyntype[actuator_id] != mujoco.mjtDyn.mjDYN_NONE
                    or not np.isclose(model.actuator_gainprm[actuator_id, 0], 1)
                    or not np.allclose(model.actuator_gear[actuator_id], [1, 0, 0, 0, 0, 0])
                    or not model.actuator_ctrllimited[actuator_id]
                ):
                    raise ValueError(
                        f"Actuator {joint_name} must be a clamped unit-gear torque motor"
                    )
                limits = model.actuator_ctrlrange[actuator_id]
                if model.actuator_forcelimited[actuator_id] and not np.allclose(
                    model.actuator_forcerange[actuator_id], limits
                ):
                    raise ValueError(f"Actuator {joint_name} force and control bounds disagree")
            torque_errors.append(float(np.max(np.abs(limits - [-expected_limit, expected_limit]))))
        if max(torque_errors) > 0.01:
            raise ValueError(f"MJCF/config actuator torque mismatch: {max(torque_errors):.4f}Nm")
    else:
        torque_errors = []
    for baseline_name, baseline in config.get("evaluation_baselines", {}).items():
        for field in ("pitch_ankle_joints", "roll_ankle_joints"):
            if not baseline.get(field) or any(joint not in names for joint in baseline[field]):
                raise ValueError(f"Baseline {baseline_name} has invalid joint mapping: {field}")
        if any(
            not np.isfinite(baseline.get(key, np.nan)) or baseline[key] < 0
            for key in ("proportional_gain", "angular_damping")
        ):
            raise ValueError(f"Baseline {baseline_name} gains must be finite and nonnegative")
        if "residual_scale" in baseline and not 0.0 <= baseline["residual_scale"] <= 1.0:
            raise ValueError(f"Baseline {baseline_name} residual_scale must be in [0, 1]")
    if not np.isclose(model.opt.timestep, config["timestep_s"], atol=1e-9):
        raise ValueError("MJCF and robot config physics timesteps differ")

    reset_key_id: int | None = None
    if motor_control is not None:
        reset_key_id = mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_KEY, motor_control["reset_keyframe"]
        )
        if reset_key_id < 0:
            raise ValueError("Torque position control requires a saved reset keyframe")
    elif isinstance(config.get("reset_keyframe"), str):
        reset_key_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_KEY, config["reset_keyframe"])
        if reset_key_id < 0:
            raise ValueError(
                f"Configured reset_keyframe is missing from MJCF: {config['reset_keyframe']}"
            )

    data = mujoco.MjData(model)
    if reset_key_id is not None:
        mujoco.mj_resetDataKeyframe(model, data, reset_key_id)
    neutral_positions = config.get("neutral_joint_positions_rad", {})
    neutral_position_errors = []
    for name, expected_position in neutral_positions.items():
        jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
        if jid < 0:
            raise ValueError(f"Neutral pose references missing joint: {name}")
        qpos_address = int(model.jnt_qposadr[jid])
        actual_position = float(expected_position)
        if not model.jnt_limited[jid] or not (
            model.jnt_range[jid, 0] <= actual_position <= model.jnt_range[jid, 1]
        ):
            raise ValueError(f"Neutral pose for {name} exceeds its MJCF joint limits")
        data.qpos[qpos_address] = actual_position
        error = abs(float(data.qpos[qpos_address]) - actual_position)
        neutral_position_errors.append({"name": name, "error_rad": error})
    mujoco.mj_forward(model, data)
    frame_errors = []
    for row in expected_joints:
        jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, row["name"])
        if jid < 0:
            raise ValueError(f"Configured joint is missing from MJCF: {row['name']}")
        anchor_error = float(
            np.linalg.norm(data.xanchor[jid] - np.asarray(row["origin_m"], dtype=float))
        )
        axis_error = float(
            np.linalg.norm(data.xaxis[jid] - np.asarray(row["axis_robot"], dtype=float))
        )
        range_error = float(
            np.max(np.abs(model.jnt_range[jid] - np.asarray(row["range_rad"], dtype=float)))
        )
        frame_errors.append(
            {
                "name": row["name"],
                "anchor_error_m": anchor_error,
                "axis_error": axis_error,
                "range_error_rad": range_error,
            }
        )
    max_anchor = max(row["anchor_error_m"] for row in frame_errors)
    max_axis = max(row["axis_error"] for row in frame_errors)
    max_range = max(row["range_error_rad"] for row in frame_errors)
    if max_anchor > 0.002 or max_axis > 1e-4 or max_range > 0.001:
        raise ValueError(
            f"MJCF/CAD joint mismatch: anchor={max_anchor:.6f}m, "
            f"axis={max_axis:.6f}, range={max_range:.6f}rad"
        )

    actual_mass = float(mujoco.mj_getTotalmass(model))
    expected_mass = float(config["nominal_mass_kg"])
    if abs(actual_mass - expected_mass) > 0.005:
        raise ValueError(
            f"Compiled model mass {actual_mass:.4f}kg != configured {expected_mass:.4f}kg"
        )
    actual_com = data.subtree_com[1].copy()
    expected_com = np.asarray(config["reference_mass_com_m"], dtype=float)
    com_error = float(np.linalg.norm(actual_com - expected_com))
    if com_error > 0.02:
        raise ValueError(
            f"Compiled neutral COM differs from placeholder ledger by {com_error:.4f}m"
        )

    camera_names = config["sensors"]["cameras"]
    for name in camera_names:
        if mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, name) < 0:
            raise ValueError(f"Configured camera is missing from MJCF: {name}")
    speaker = config["sensors"]["speaker"]
    for name in config["sensors"]["microphones"] + ([speaker] if speaker else []):
        if mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, name) < 0:
            raise ValueError(f"Configured acoustic site is missing from MJCF: {name}")

    sensor_frame_positions = config.get("sensor_frame_positions_robot_m", {})
    sensor_frame_errors = []
    data = mujoco.MjData(model)
    if reset_key_id is not None:
        mujoco.mj_resetDataKeyframe(model, data, reset_key_id)
    mujoco.mj_forward(model, data)
    for name, expected_position in sensor_frame_positions.items():
        camera_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, name)
        site_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, name)
        if camera_id >= 0:
            actual_position = data.cam_xpos[camera_id]
        elif site_id >= 0:
            actual_position = data.site_xpos[site_id]
        else:
            raise ValueError(f"Configured sensor frame is missing from MJCF: {name}")
        error = float(np.linalg.norm(actual_position - np.asarray(expected_position, dtype=float)))
        sensor_frame_errors.append({"name": name, "position_error_m": error})
    maximum_sensor_frame_error = max(
        (row["position_error_m"] for row in sensor_frame_errors), default=0.0
    )
    tolerance = float(config.get("sensor_frame_position_tolerance_m", 0.002))
    if maximum_sensor_frame_error > tolerance:
        worst = max(sensor_frame_errors, key=lambda row: row["position_error_m"])
        raise ValueError(
            f"Sensor frame {worst['name']} differs from CAD by "
            f"{worst['position_error_m'] * 1000:.2f} mm (limit {tolerance * 1000:.1f} mm)"
        )

    sensor_frame_quaternions = config.get("sensor_frame_quaternions_robot_wxyz", {})
    sensor_orientation_errors = []
    for name, expected_quaternion in sensor_frame_quaternions.items():
        camera_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, name)
        if camera_id < 0:
            raise ValueError(f"Orientation contract references missing camera: {name}")
        actual_quaternion = np.zeros(4)
        mujoco.mju_mat2Quat(actual_quaternion, data.cam_xmat[camera_id])
        expected = np.asarray(expected_quaternion, dtype=float)
        expected /= np.linalg.norm(expected)
        dot = float(np.clip(abs(np.dot(actual_quaternion, expected)), 0.0, 1.0))
        angle_error = float(2.0 * np.arccos(dot))
        sensor_orientation_errors.append({"name": name, "orientation_error_rad": angle_error})
    maximum_sensor_orientation_error = max(
        (row["orientation_error_rad"] for row in sensor_orientation_errors), default=0.0
    )
    orientation_tolerance = float(config.get("sensor_frame_orientation_tolerance_rad", 0.0174533))
    if maximum_sensor_orientation_error > orientation_tolerance:
        worst = max(sensor_orientation_errors, key=lambda row: row["orientation_error_rad"])
        raise ValueError(
            f"Sensor frame {worst['name']} orientation differs from CAD by "
            f"{np.degrees(worst['orientation_error_rad']):.2f} degrees "
            f"(limit {np.degrees(orientation_tolerance):.1f} degrees)"
        )

    return {
        "nq": int(model.nq),
        "nv": int(model.nv),
        "nu": int(model.nu),
        "body_count": int(model.nbody),
        "camera_count": int(model.ncam),
        "sensor_frame_count": len(sensor_frame_errors),
        "neutral_joint_position_errors": neutral_position_errors,
        "max_sensor_frame_position_error_m": maximum_sensor_frame_error,
        "sensor_frame_position_errors": sensor_frame_errors,
        "sensor_frame_orientation_count": len(sensor_orientation_errors),
        "max_sensor_frame_orientation_error_rad": maximum_sensor_orientation_error,
        "sensor_frame_orientation_errors": sensor_orientation_errors,
        "nominal_mass_kg": actual_mass,
        "mass_authority": config["mass_authority"],
        "neutral_com_m": actual_com.tolist(),
        "reference_com_m": expected_com.tolist(),
        "com_delta_m": com_error,
        "max_joint_anchor_error_m": max_anchor,
        "max_joint_axis_error": max_axis,
        "max_joint_range_error_rad": max_range,
        "max_actuator_torque_error_nm": max(torque_errors, default=0.0),
        "joint_frames": frame_errors,
    }
