"""Comprehensive unit tests for robot_twin bug fixes, sim-to-real realism, and Isaac export."""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path
from types import SimpleNamespace

import mujoco
import numpy as np
import pytest

from robot_twin.engineering.model_bundle import create_model_bundle
from robot_twin.engineering.training_gate import (
    reject_inspection_only_training as eng_reject_training,
)
from robot_twin.env import CONFIG_PATH, ROOT, HumanoidBalanceEnv, load_config
from robot_twin.isaac_export import (
    URDFValidationError,
    compute_joint_drives,
    main as isaac_export_main,
    prepare_isaac_export_bundle,
    validate_urdf,
)
from robot_twin.locomotion import phase_gait_action, resolve_joint_roles
from robot_twin.locomotion_env import CommandedLocomotionEnv
from robot_twin.model_validation import validate_model
from robot_twin.sim_to_real import (
    AsymmetricObsBuilder,
    CANLatencyBuffer,
    IMUSensorModel,
    JointImperfectionModel,
    ThermalI2tTracker,
    extract_contact_forces_from_mujoco,
)
from robot_twin.training_gate import reject_inspection_only_training


def _write_minimal_torque_humanoid(
    tmp_path: Path,
    *,
    closed_loop: bool = False,
    root_z_keyframe: float = 0.77,
    root_height_offset_m: float = 0.0,
) -> tuple[Path, Path]:
    """Build a minimal valid 2-DOF torque-controlled MJCF + config with reset_keyframe."""
    eq_block = ""
    passive_body = ""
    key_qpos = f"0 0 {root_z_keyframe} 1 0 0 0 0 0"
    if closed_loop:
        # Add a tiny passive body welded to pelvis to exercise model.neq > 0 closed-loop path.
        passive_body = (
            '<body name="passive_link" pos="0 0 0.05">'
            '<inertial pos="0 0 0" mass="0.1" diaginertia="1e-4 1e-4 1e-4"/>'
            '<joint name="passive_hinge" axis="0 1 0" range="-0.5 0.5"/>'
            '<geom type="sphere" size="0.02" contype="0" conaffinity="0"/>'
            "</body>"
        )
        eq_block = (
            "<equality>"
            '<joint joint1="passive_hinge" joint2="left_ankle_pitch" polycoef="0 1 0 0 0"/>'
            "</equality>"
        )
        key_qpos = f"0 0 {root_z_keyframe} 1 0 0 0 0 0 0"

    xml = f"""<?xml version="1.0" encoding="utf-8"?>
<mujoco model="mini_torque_biped">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" gravity="0 0 -9.81" integrator="implicitfast"/>
  <worldbody>
    <geom name="floor" type="plane" size="5 5 0.1" contype="1" conaffinity="2"/>
    <body name="pelvis" pos="0 0 0">
      <freejoint name="root_free"/>
      <inertial pos="0 0 0" mass="10.0" diaginertia="0.2 0.2 0.15"/>
      <geom name="pelvis_col" type="sphere" size="0.10" contype="2" conaffinity="1"/>
      <camera name="camera_eye_left" pos="0.20 0.05 0.30" xyaxes="0 1 0 0 0 -1"/>
      <site name="mic_front_left" pos="0.05 0.05 0.20" size="0.005"/>
      <site name="speaker_front" pos="0.10 0 0.15" size="0.01"/>
      {passive_body}
      <body name="left_foot" pos="0 0.12 -0.65">
        <inertial pos="0 0 -0.05" mass="1.0" diaginertia="0.01 0.01 0.01"/>
        <joint name="left_ankle_pitch" axis="0 1 0" range="-0.6 0.6"/>
        <geom name="left_sole" type="box" pos="0 0 -0.10" size="0.16 0.07 0.02" contype="2" conaffinity="1"/>
      </body>
      <body name="right_foot" pos="0 -0.12 -0.65">
        <inertial pos="0 0 -0.05" mass="1.0" diaginertia="0.01 0.01 0.01"/>
        <joint name="right_ankle_pitch" axis="0 1 0" range="-0.6 0.6"/>
        <geom name="right_sole" type="box" pos="0 0 -0.10" size="0.16 0.07 0.02" contype="2" conaffinity="1"/>
      </body>
    </body>
  </worldbody>
  {eq_block}
  <actuator>
    <motor name="left_ankle_pitch" joint="left_ankle_pitch" gear="1" ctrllimited="true" ctrlrange="-60 60"/>
    <motor name="right_ankle_pitch" joint="right_ankle_pitch" gear="1" ctrllimited="true" ctrlrange="-60 60"/>
  </actuator>
  <keyframe>
    <key name="standing" qpos="{key_qpos}"/>
  </keyframe>
</mujoco>
"""
    model_path = tmp_path / ("mini_closed.xml" if closed_loop else "mini_open.xml")
    model_path.write_text(xml, encoding="utf-8")

    # Compute exact reference COM and camera world position at the reset keyframe.
    m = mujoco.MjModel.from_xml_path(str(model_path))
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, m.key("standing").id)
    mujoco.mj_forward(m, d)
    com = d.subtree_com[1].tolist()
    cam_pos = d.cam_xpos[m.camera("camera_eye_left").id].tolist()
    total_mass = float(mujoco.mj_getTotalmass(m))

    config = {
        "schema_version": 1,
        "robot_id": "mini_torque_biped",
        "training_authority": False,
        "nominal_mass_kg": total_mass,
        "mass_authority": "TEST_FIXTURE",
        "model_path": model_path.name,
        "timestep_s": 0.002,
        "control_decimation": 5,
        "episode_seconds": 2.0,
        "base_height_m": root_z_keyframe + root_height_offset_m,
        "joint_groups": {"ankles": ["left_ankle_pitch", "right_ankle_pitch"]},
        "actuator_torque_limits_nm": {"left_ankle_pitch": 60.0, "right_ankle_pitch": 60.0},
        "torque_position_control": {
            "reset_keyframe": "standing",
            "root_height_offset_m": root_height_offset_m,
            "drives": {
                "left_ankle_pitch": {
                    "action_span_rad": 0.3,
                    "kp": 80.0,
                    "kd": 6.0,
                    "feedforward_nm": 0.0,
                },
                "right_ankle_pitch": {
                    "action_span_rad": 0.3,
                    "kp": 80.0,
                    "kd": 6.0,
                    "feedforward_nm": 0.0,
                },
            },
        },
        "randomization": {
            "mass_scale": [0.95, 1.05],
            "friction": [0.6, 1.0],
            "slope_deg": [-2.0, 2.0],
            "episode_mass_redistribution_scale": [0.95, 1.05],
            "compliance_m": [0.004, 0.01],
        },
        "surfaces": {
            "nominal": {"friction": 0.9, "slope_x_deg": 0, "slope_y_deg": 0, "compliance_m": 0.004}
        },
        "sensors": {
            "cameras": ["camera_eye_left"],
            "microphones": ["mic_front_left"],
            "speaker": "speaker_front",
        },
        "sensor_frame_positions_robot_m": {"camera_eye_left": cam_pos},
        "joint_frames": [
            {
                "name": "left_ankle_pitch",
                "origin_m": [0.0, 0.12, root_z_keyframe - 0.65],
                "axis_robot": [0, 1, 0],
                "range_rad": [-0.6, 0.6],
            },
            {
                "name": "right_ankle_pitch",
                "origin_m": [0.0, -0.12, root_z_keyframe - 0.65],
                "axis_robot": [0, 1, 0],
                "range_rad": [-0.6, 0.6],
            },
        ],
        "reference_mass_com_m": com,
        "locomotion_reference": {
            "frequency_hz": 0.8,
            "startup_ramp_s": 0.5,
            "max_speed_m_s": 0.3,
            "max_yaw_rate_rad_s": 0.5,
            "max_stride_length_m": 0.15,
            "stance_fraction": 0.6,
            "leg_segment_lengths_m": [0.3, 0.3],
            "hip_to_ground_nominal_m": 0.55,
            "swing_clearance_m": 0.04,
            "hip_roll_amplitude_rad": 0.1,
            "hip_yaw_turn_amplitude_rad": 0.1,
            "waist_yaw_turn_amplitude_rad": 0.1,
            "arm_counter_swing": -0.5,
            "elbow_flex_amplitude_rad": 0.2,
        },
        "locomotion_training": {
            "residual_scale": 0.5,
            "tracking_sigma_m_s": 0.1,
            "tracking_reward_weight": 6.0,
            "upright_reward_weight": 0.5,
            "height_reward_weight": 1.0,
            "action_cost_weight": 0.01,
            "smooth_cost_weight": 0.015,
            "fall_penalty": 5.0,
            "commands": [[0.2, 0.0, 0.0]],
        },
    }
    config_path = tmp_path / ("mini_closed.json" if closed_loop else "mini_open.json")
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return model_path, config_path


# ---------------------------------------------------------------------------
# Bug 1: Walk-killer horizontal distance termination removed in env.py
# ---------------------------------------------------------------------------
def test_walk_distance_does_not_terminate_episode() -> None:
    env = HumanoidBalanceEnv(randomize=False)
    try:
        env.reset(seed=0)
        # Teleport robot 3.5 m forward and -2.5 m laterally while upright at nominal height.
        env.data.qpos[0] = 3.5
        env.data.qpos[1] = -2.5
        env.data.qpos[2] = env.config["base_height_m"]
        env.data.qpos[3:7] = [1.0, 0.0, 0.0, 0.0]
        env.data.qvel[:] = 0.0
        mujoco.mj_forward(env.model, env.data)

        _, _, terminated, truncated, info = env.step(np.zeros(env.model.nu, dtype=np.float32))
        assert not terminated, "Robot walking past |x|>0.8 or |y|>0.8 must NOT terminate as fallen"
        assert not truncated
        assert info["fall"] is False
        assert info["root_position"][0] > 3.0
    finally:
        env.close()


def test_fall_termination_triggers_on_height_tilt_and_unwanted_ground_contact() -> None:
    env = HumanoidBalanceEnv(randomize=False)
    try:
        # 1) Severe tilt -> terminated
        env.reset(seed=1)
        env.data.qpos[3:7] = env._tilt_quat(1.4, 0.0)
        mujoco.mj_forward(env.model, env.data)
        _, _, terminated, _, info = env.step(np.zeros(env.model.nu, dtype=np.float32))
        assert terminated and info["fall"]

        # 2) Low height (deep collapse with bent knees so feet aren't penetrating floor) -> terminated
        env.reset(seed=1)
        env.data.qpos[2] = 0.35
        for side in ("left", "right"):
            env.data.qpos[env.model.joint(f"{side}_hip_pitch").qposadr[0]] = -1.3
            env.data.qpos[env.model.joint(f"{side}_knee_pitch").qposadr[0]] = 2.2
            env.data.qpos[env.model.joint(f"{side}_ankle_pitch").qposadr[0]] = -0.6
        mujoco.mj_forward(env.model, env.data)
        assert env._is_fallen() is True
        _, _, terminated, _, info = env.step(np.zeros(env.model.nu, dtype=np.float32))
        assert terminated and info["fall"]

        # 3) Pelvis touching floor -> unwanted ground contact -> terminated
        env.reset(seed=1)
        env.data.qpos[2] = 0.08
        mujoco.mj_forward(env.model, env.data)
        assert env._has_unwanted_ground_contact() is True
        _, _, terminated, _, info = env.step(np.zeros(env.model.nu, dtype=np.float32))
        assert terminated and info["fall"] and info["unwanted_ground_contact"]
    finally:
        env.close()


# ---------------------------------------------------------------------------
# Bug 2: Initial-state randomization works when torque_position_control is active
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("closed_loop", [False, True])
def test_torque_position_control_applies_initial_state_randomization(
    tmp_path: Path, closed_loop: bool
) -> None:
    _, cfg_path = _write_minimal_torque_humanoid(tmp_path, closed_loop=closed_loop)
    env_nom = HumanoidBalanceEnv(config_path=cfg_path, randomize=False)
    env_rand = HumanoidBalanceEnv(config_path=cfg_path, randomize=True)
    try:
        env_nom.reset(seed=10)
        nom_qpos = env_nom.data.qpos.copy()

        env_rand.reset(seed=10)
        qpos_s10 = env_rand.data.qpos.copy()
        qvel_s10 = env_rand.data.qvel.copy()

        env_rand.reset(seed=10)
        np.testing.assert_array_equal(env_rand.data.qpos, qpos_s10)
        np.testing.assert_array_equal(env_rand.data.qvel, qvel_s10)

        env_rand.reset(seed=99)
        qpos_s99 = env_rand.data.qpos.copy()
        qvel_s99 = env_rand.data.qvel.copy()

        # Root tilt, root XY, and root velocity must be randomized even under torque_position_control.
        assert not np.allclose(qpos_s10[:2], nom_qpos[:2])
        assert not np.allclose(qpos_s10[3:7], nom_qpos[3:7])
        assert not np.allclose(qpos_s10[:7], qpos_s99[:7])
        assert np.linalg.norm(qvel_s10[:6]) > 0.0
        assert not np.allclose(qvel_s10[:6], qvel_s99[:6])
        # Unit quaternion preserved.
        assert math.isclose(float(np.linalg.norm(qpos_s10[3:7])), 1.0, abs_tol=1e-6)
        if not closed_loop:
            assert not np.allclose(qpos_s10[env_rand.qpos_ids], nom_qpos[env_rand.qpos_ids])
    finally:
        env_nom.close()
        env_rand.close()


# ---------------------------------------------------------------------------
# Bug 3: locomotion_env.py uses _root_height() instead of raw qpos[2]
# ---------------------------------------------------------------------------
def test_locomotion_env_uses_root_height_with_offset(tmp_path: Path) -> None:
    _, cfg_path = _write_minimal_torque_humanoid(
        tmp_path, closed_loop=False, root_z_keyframe=0.52, root_height_offset_m=0.25
    )
    env = CommandedLocomotionEnv(config_path=cfg_path, randomize=False)
    try:
        obs, info = env.reset(seed=5)
        assert math.isclose(env.data.qpos[2], 0.52, abs_tol=1e-6)
        assert math.isclose(env._root_height(), 0.77, abs_tol=1e-6)
        assert math.isclose(info["root_height_m"], 0.77, abs_tol=1e-6)
        assert math.isclose(float(obs[0]), 0.77, abs_tol=1e-5)

        _, reward, terminated, _, step_info = env.step(np.zeros(env.model.nu, dtype=np.float32))
        assert not terminated
        assert math.isclose(step_info["root_height_m"], env._root_height(), abs_tol=1e-6)
        assert np.isfinite(reward)
    finally:
        env.close()


# ---------------------------------------------------------------------------
# Bug 4: Embodiment-agnostic joint role lookup & model_bundle loading
# ---------------------------------------------------------------------------
def test_embodiment_agnostic_joint_role_lookup_for_v2_30dof_and_custom() -> None:
    v2_joints = [
        "left_hip_yaw",
        "left_hip_roll",
        "left_hip_pitch",
        "left_knee",
        "left_ankle_pitch",
        "left_ankle_roll",
        "left_shoulder_pitch",
        "left_shoulder_roll",
        "left_shoulder_yaw",
        "left_elbow",
        "left_wrist_roll",
        "left_digit_1_spread",
        "left_digit_1_flexion",
        "left_digit_2_flexion",
        "left_digit_3_flexion",
        "right_hip_yaw",
        "right_hip_roll",
        "right_hip_pitch",
        "right_knee",
        "right_ankle_pitch",
        "right_ankle_roll",
        "right_shoulder_pitch",
        "right_shoulder_roll",
        "right_shoulder_yaw",
        "right_elbow",
        "right_wrist_roll",
        "right_digit_1_spread",
        "right_digit_1_flexion",
        "right_digit_2_flexion",
        "right_digit_3_flexion",
    ]
    assert len(v2_joints) == 30
    roles = resolve_joint_roles(v2_joints)
    assert roles["left_knee_pitch"] == "left_knee"
    assert roles["right_knee_pitch"] == "right_knee"
    assert roles["left_elbow_pitch"] == "left_elbow"
    assert roles["right_elbow_pitch"] == "right_elbow"
    assert "waist_yaw" not in roles  # fixed waist on Hitmonlee V2

    # Verify phase_gait_action produces valid 30-DOF action vector with non-zero knee & elbow drive.
    fake_env = SimpleNamespace(
        joint_names=v2_joints,
        model=SimpleNamespace(nu=len(v2_joints)),
        action_spans=np.full(len(v2_joints), 0.5, dtype=np.float64),
        config={},
    )
    settings = load_config()["locomotion_reference"]
    action = phase_gait_action(
        fake_env,
        {"vx_m_s": 0.2, "vy_m_s": 0.1, "yaw_rate_rad_s": 0.2},
        simulation_time=0.8,
        settings=settings,
    )
    assert action.shape == (30,)
    assert np.all(np.isfinite(action))
    assert abs(action[v2_joints.index("left_knee")]) > 1e-4
    assert abs(action[v2_joints.index("right_knee")]) > 1e-4
    # Hand digits are untouched (remain 0.0).
    assert action[v2_joints.index("left_digit_1_flexion")] == 0.0
    assert action[v2_joints.index("right_digit_3_flexion")] == 0.0

    # Explicit joint_roles override works for arbitrary future Pokemon robots.
    custom_roles = resolve_joint_roles(
        ["hind_l_stifle", "hind_r_stifle"],
        explicit_roles={"left_knee_pitch": "hind_l_stifle", "right_knee_pitch": "hind_r_stifle"},
    )
    assert custom_roles["left_knee_pitch"] == "hind_l_stifle"
    assert custom_roles["right_knee_pitch"] == "hind_r_stifle"


def test_envs_load_from_verified_model_bundle(tmp_path: Path) -> None:
    model_xml, cfg_path = _write_minimal_torque_humanoid(tmp_path, closed_loop=False)
    bundle_dir = tmp_path / "verified_bundle"
    create_model_bundle(
        model_xml,
        bundle_dir,
        source_root=tmp_path,
        config_files={"robot_config": cfg_path},
    )
    env = CommandedLocomotionEnv(model_bundle=bundle_dir, randomize=False)
    try:
        assert env.base.model_bundle_dir == bundle_dir.resolve()
        obs, _ = env.reset(seed=0)
        assert obs.shape == env.observation_space.shape
        obs2, _, terminated, _, _ = env.step(np.zeros(env.model.nu, dtype=np.float32))
        assert obs2.shape == env.observation_space.shape
        assert not terminated
    finally:
        env.close()


# ---------------------------------------------------------------------------
# Bug 5: training_gate.py strictly fail-closed
# ---------------------------------------------------------------------------
def test_training_gate_strictly_fail_closed() -> None:
    for fn in (reject_inspection_only_training, eng_reject_training):
        with pytest.raises(ValueError, match="no training authority"):
            fn({})
        with pytest.raises(ValueError, match="no training authority"):
            fn({"model_path": "anything.xml"})
        with pytest.raises(ValueError, match="no training authority"):
            fn({"training_authority": False})
        for invalid in (None, "true", "false", 1, 0, ["true"], {"enabled": True}):
            with pytest.raises(TypeError, match="JSON boolean"):
                fn({"training_authority": invalid})
        # Only explicit boolean True is authorized.
        fn({"training_authority": True})


# ---------------------------------------------------------------------------
# Bug 6: model_validation.py preserves reset_keyframe during sensor validation
# ---------------------------------------------------------------------------
def test_model_validation_checks_sensors_at_reset_keyframe(tmp_path: Path) -> None:
    model_path, cfg_path = _write_minimal_torque_humanoid(
        tmp_path, closed_loop=False, root_z_keyframe=0.82
    )
    model = mujoco.MjModel.from_xml_path(str(model_path))
    config = json.loads(cfg_path.read_text(encoding="utf-8"))

    # Default qpos0 has pelvis at z=0, whereas standing keyframe puts pelvis at z=0.82
    # (camera_eye_left at z=1.12). validate_model MUST apply reset_keyframe before checking sensors!
    result = validate_model(model, config)
    assert result["max_sensor_frame_position_error_m"] < 1e-6

    # Perturbing expected camera position must still fail validation.
    bad_config = json.loads(cfg_path.read_text(encoding="utf-8"))
    bad_config["sensor_frame_positions_robot_m"]["camera_eye_left"][2] -= 0.10
    with pytest.raises(ValueError, match="Sensor frame camera_eye_left differs from CAD"):
        validate_model(model, bad_config)


# ---------------------------------------------------------------------------
# Deliverable 2: sim_to_real.py realism components
# ---------------------------------------------------------------------------
def test_can_latency_buffer_fixed_and_randomized_delays() -> None:
    buf1 = CANLatencyBuffer(action_dim=3, delay_steps=1, control_dt_s=0.002)
    assert math.isclose(buf1.latency_ms, 2.0)
    a1 = np.array([1.0, 2.0, 3.0])
    a2 = np.array([4.0, 5.0, 6.0])
    np.testing.assert_array_equal(buf1.push_and_pop(a1), np.zeros(3))
    np.testing.assert_array_equal(buf1.push_and_pop(a2), a1)

    buf2 = CANLatencyBuffer(action_dim=2, delay_steps=2, control_dt_s=0.002)
    assert math.isclose(buf2.latency_ms, 4.0)
    np.testing.assert_array_equal(buf2.step(np.array([1.0, -1.0])), np.zeros(2))
    np.testing.assert_array_equal(buf2.step(np.array([2.0, -2.0])), np.zeros(2))
    np.testing.assert_array_equal(buf2.step(np.array([3.0, -3.0])), np.array([1.0, -1.0]))

    # Randomized 1-2 step delay (2-4 ms @ 500 Hz)
    buf_rand = CANLatencyBuffer(
        action_dim=2, delay_steps=1, min_delay_steps=1, max_delay_steps=2, control_dt_s=0.002
    )
    rng = np.random.default_rng(123)
    observed_delays = set()
    for _ in range(25):
        buf_rand.reset(rng=rng)
        observed_delays.add(buf_rand.active_delay_steps)
        assert buf_rand.latency_ms in (2.0, 4.0)
    assert observed_delays == {1, 2}


def test_thermal_i2t_tracker_accumulates_derates_and_cools() -> None:
    tracker = ThermalI2tTracker(
        continuous_torque_nm=[40.0, 20.0],
        peak_torque_nm=[120.0, 60.0],
        i2t_time_constant_s=10.0,
        cooling_time_constant_s=20.0,
        derate_start=0.5,
    )
    # Continuous torque never heats above 0 or triggers derating.
    for _ in range(100):
        out = tracker.apply(np.array([40.0, 20.0]), dt=0.05)
        np.testing.assert_allclose(out, [40.0, 20.0])
    np.testing.assert_allclose(tracker.thermal_state(), [0.0, 0.0])
    np.testing.assert_allclose(tracker.torque_limits_nm(), [120.0, 60.0])

    # Sustained peak torque heats actuator 0 while actuator 1 stays cold -> smooth derating toward continuous.
    applied_history = []
    for _ in range(300):
        out = tracker.apply(np.array([120.0, 10.0]), dt=0.02)
        applied_history.append(out[0])
    assert applied_history[0] == pytest.approx(120.0)
    assert applied_history[-1] < 43.0
    # Monotonically non-increasing derate curve under constant peak command.
    assert np.all(np.diff(applied_history) <= 1e-9)
    assert tracker.thermal_state()[0] > 0.85
    assert tracker.thermal_state()[1] == 0.0

    # At full thermal saturation (s >= 1.0), torque clamps strictly to continuous rating.
    tracker.reset(np.array([1.0, 0.0]))
    np.testing.assert_allclose(tracker.apply(np.array([120.0, 60.0]), dt=0.01), [40.0, 60.0])

    # Cooling down under zero torque restores headroom.
    hot_state = tracker.thermal_state()[0]
    for _ in range(200):
        tracker.apply(np.array([0.0, 0.0]), dt=0.05)
    assert tracker.thermal_state()[0] < hot_state
    assert tracker.torque_limits_nm()[0] > 40.0

    # Factory helper from Hitmonlee V2 actuators.json
    act_path = ROOT / "embodiments" / "hitmonlee_v2" / "spec" / "actuators.json"
    if act_path.is_file():
        spec = json.loads(act_path.read_text(encoding="utf-8"))
        v2_tracker = ThermalI2tTracker.from_actuators_spec(
            ["RS-04", "RS-03", "RS-02", "RS-00", "XC330-T288-T"], spec
        )
        np.testing.assert_allclose(v2_tracker.continuous_torque_nm, [40.0, 20.0, 6.0, 5.0, 0.23])
        np.testing.assert_allclose(v2_tracker.peak_torque_nm, [120.0, 60.0, 17.0, 14.0, 0.92])


def test_imu_sensor_model_noise_bias_random_walk_and_mujoco_read() -> None:
    imu = IMUSensorModel(
        gyro_noise_std_rad_s=0.02,
        accel_noise_std_m_s2=0.1,
        gyro_bias_init_std_rad_s=0.01,
        accel_bias_init_std_m_s2=0.05,
        gyro_bias_rw_std_rad_s_sqrt_hz=0.005,
        accel_bias_rw_std_m_s2_sqrt_hz=0.01,
        orientation_noise_std_rad=0.02,
        seed=42,
    )
    imu.reset()
    b0_gyro = imu.gyro_bias_rad_s.copy()
    reading1 = imu.sample([0.0, 0.0, 0.0], [0.0, 0.0, 9.81], [1.0, 0.0, 0.0, 0.0], dt=0.002)
    assert reading1.gyro_rad_s.shape == (3,)
    assert reading1.accel_m_s2.shape == (3,)
    assert math.isclose(float(np.linalg.norm(reading1.quat_wxyz)), 1.0, abs_tol=1e-6)
    assert not np.allclose(reading1.gyro_rad_s, 0.0)
    assert not np.allclose(reading1.quat_wxyz, [1.0, 0.0, 0.0, 0.0])

    for _ in range(100):
        imu.sample([0.0, 0.0, 0.0], [0.0, 0.0, 9.81], [1.0, 0.0, 0.0, 0.0], dt=0.01)
    # Random walk shifts bias away from initial value.
    assert not np.allclose(imu.gyro_bias_rad_s, b0_gyro)

    # Read from MuJoCo balance env (without explicit IMU sensors -> kinematic fallback)
    env = HumanoidBalanceEnv(randomize=False)
    try:
        env.reset(seed=0)
        mujoco.mj_forward(env.model, env.data)
        reading = imu.read_from_mujoco(env.model, env.data, dt=0.002)
        # Specific force near +9.81 m/s^2 on Z when upright at rest.
        assert 8.0 < reading.accel_m_s2[2] < 11.5
    finally:
        env.close()


def test_joint_imperfection_model_backlash_and_drag() -> None:
    jm = JointImperfectionModel(
        n_joints=3,
        backlash_rad=0.01,
        viscous_damping_nms_rad=0.2,
        viscous_perturbation_range=(0.0, 0.1),
        coulomb_friction_nm=0.5,
        coulomb_perturbation_range=(0.0, 0.2),
        seed=7,
    )
    jm.reset(randomize_drag=False)
    # Inside deadband [-0.005, +0.005] -> exact zero; outside -> linear reduced by half-backlash.
    db = jm.apply_position_deadband(np.array([0.003, -0.005, 0.025]))
    np.testing.assert_allclose(db, [0.0, 0.0, 0.020], atol=1e-12)

    # Drag strictly opposes velocity.
    vel = np.array([2.0, -2.0, 0.0])
    drag = jm.drag_torque(vel)
    assert drag[0] > 0.0 and drag[1] < 0.0 and drag[2] == 0.0

    # Applying torque first engages positive flank, then torque reversal encounters deadband attenuation.
    for _ in range(10):
        t_pos = jm.apply_torque(np.array([10.0, 10.0, 10.0]), np.zeros(3), dt=0.002)
    assert np.allclose(t_pos, 10.0)
    t_rev_first = jm.apply_torque(np.array([-10.0, -10.0, -10.0]), np.zeros(3), dt=0.002)
    assert np.all(np.abs(t_rev_first) < 10.0), "Direction reversal must experience backlash deadband"

    # Episode randomization perturbs drag parameters cleanly.
    jm.reset(rng=np.random.default_rng(11), randomize_drag=True)
    assert np.all(jm.effective_viscous_nms_rad >= 0.2)
    assert np.all(jm.effective_coulomb_nm >= 0.5)


def test_asymmetric_obs_builder_strictly_separates_actor_and_critic() -> None:
    n_dof = 30
    builder = AsymmetricObsBuilder(n_joints=n_dof, num_contact_bodies=2, include_gait_phase=True)

    # ZERO privileged oracle fields allowed in deployable actor observation.
    assert set(builder.actor_slices).isdisjoint(AsymmetricObsBuilder.PRIVILEGED_FIELDS)
    assert "root_height_m" not in builder.actor_slices
    assert "oracle_gravity" not in builder.actor_slices
    assert "true_com_m" not in builder.actor_slices
    assert "contact_forces_n" not in builder.actor_slices
    assert "thermal_state" not in builder.actor_slices

    # Critic observation must contain all privileged fields.
    for field in (
        "root_height_m",
        "true_com_m",
        "true_root_lin_vel_m_s",
        "true_root_ang_vel_rad_s",
        "contact_forces_n",
        "thermal_state",
    ):
        assert field in builder.critic_slices

    imu = IMUSensorModel(seed=1)
    imu.reset()
    reading = imu.sample([0.1, -0.1, 0.2], [0.0, 0.0, 9.81], [1.0, 0.0, 0.0, 0.0], dt=0.002)
    pair = builder.build(
        imu_reading=reading,
        joint_pos_rad=np.zeros(n_dof),
        joint_vel_rad_s=np.zeros(n_dof),
        prev_action=np.zeros(n_dof),
        velocity_command=[0.5, 0.0, 0.1],
        gait_phase=[0.0, 1.0],
        root_height_m=0.84,
        true_com_m=[0.01, 0.0, 0.78],
        true_root_lin_vel_m_s=[0.48, 0.01, -0.02],
        true_root_ang_vel_rad_s=[0.1, -0.1, 0.2],
        contact_forces_n=[0.0, 0.0, 200.0, 0.0, 0.0, 200.0],
        thermal_state=np.full(n_dof, 0.25),
    )
    assert pair in builder.observation_space
    assert pair["actor"].dtype == np.float32 and pair["critic"].dtype == np.float32
    assert pair["critic"][builder.critic_slices["root_height_m"]][0] == pytest.approx(0.84)
    np.testing.assert_allclose(pair["critic"][builder.critic_slices["true_com_m"]], [0.01, 0.0, 0.78])

    # Verify MuJoCo contact force extractor reports upward ground support forces.
    env = HumanoidBalanceEnv(randomize=False)
    try:
        env.reset(seed=0)
        for _ in range(5):
            env.step(np.zeros(env.model.nu, dtype=np.float32))
        foot_ids = [env.model.body("left_foot").id, env.model.body("right_foot").id]
        forces = extract_contact_forces_from_mujoco(env.model, env.data, foot_ids, env.floor_id)
        assert forces.shape == (6,)
        total_fz = forces[2] + forces[5]
        expected_weight = float(mujoco.mj_getTotalmass(env.model)) * 9.81
        assert total_fz > 0.5 * expected_weight
    finally:
        env.close()


# ---------------------------------------------------------------------------
# Deliverable 3: isaac_export.py URDF validation & OpenUSD handoff bundle
# ---------------------------------------------------------------------------
def _write_synthetic_urdf(tmp_path: Path, *, missing_mesh: bool = False) -> Path:
    mesh_dir = tmp_path / "meshes"
    mesh_dir.mkdir(exist_ok=True)
    for name in ("pelvis.stl", "thigh.stl", "shank.stl"):
        if missing_mesh and name == "shank.stl":
            continue
        (mesh_dir / name).write_text("solid box\nendsolid box\n", encoding="utf-8")

    urdf = """<?xml version="1.0"?>
<robot name="pokebot_test_biped">
  <link name="pelvis">
    <inertial>
      <origin xyz="0 0 0"/>
      <mass value="8.0"/>
      <inertia ixx="0.1" iyy="0.1" izz="0.08" ixy="0" ixz="0" iyz="0"/>
    </inertial>
    <visual><geometry><mesh filename="meshes/pelvis.stl"/></geometry></visual>
    <collision><geometry><mesh filename="meshes/pelvis.stl"/></geometry></collision>
  </link>
  <link name="left_thigh">
    <inertial>
      <origin xyz="0 0 -0.18"/>
      <mass value="3.5"/>
      <inertia ixx="0.03" iyy="0.03" izz="0.01" ixy="0" ixz="0" iyz="0"/>
    </inertial>
    <visual><geometry><mesh filename="meshes/thigh.stl"/></geometry></visual>
  </link>
  <joint name="left_hip_pitch" type="revolute">
    <parent link="pelvis"/><child link="left_thigh"/>
    <origin xyz="0 0.12 -0.02"/><axis xyz="0 1 0"/>
    <limit lower="-2.094" upper="0.698" effort="120" velocity="20.9"/>
  </joint>
  <link name="left_shank">
    <inertial>
      <origin xyz="0 0 -0.16"/>
      <mass value="2.5"/>
      <inertia ixx="0.02" iyy="0.02" izz="0.008" ixy="0" ixz="0" iyz="0"/>
    </inertial>
    <visual><geometry><mesh filename="meshes/shank.stl"/></geometry></visual>
  </link>
  <joint name="left_knee" type="revolute">
    <parent link="left_thigh"/><child link="left_shank"/>
    <origin xyz="0 0 -0.36"/><axis xyz="0 1 0"/>
    <limit lower="0.0" upper="2.356" effort="120" velocity="20.9"/>
  </joint>
</robot>
"""
    urdf_path = tmp_path / "pokebot_test_biped.urdf"
    urdf_path.write_text(urdf, encoding="utf-8")
    return urdf_path


def test_isaac_export_validates_urdf_and_generates_valid_handoff_bundle(tmp_path: Path) -> None:
    urdf_path = _write_synthetic_urdf(tmp_path)
    out_dir = tmp_path / "isaac_bundle"
    manifest = prepare_isaac_export_bundle(urdf_path, out_dir)

    assert manifest["robot_name"] == "pokebot_test_biped"
    assert manifest["root_link"] == "pelvis"
    assert manifest["movable_joint_count"] == 2
    assert manifest["total_mass_kg"] == pytest.approx(14.0)
    assert manifest["training_authority"] is False  # fail-closed default
    assert len(manifest["mesh_files"]) == 3

    convert_py = (out_dir / "convert_to_usd.py").read_text(encoding="utf-8")
    lab_cfg_py = (out_dir / "isaac_lab_asset_cfg.py").read_text(encoding="utf-8")
    # Generated Python scripts must be syntactically valid.
    ast.parse(convert_py)
    ast.parse(lab_cfg_py)
    assert "UsdPhysics.ArticulationRootAPI.Apply" in convert_py
    assert "UsdPhysics.DriveAPI.Apply" in convert_py
    assert "PhysxSchema.PhysxArticulationAPI.Apply" in convert_py
    assert "ImplicitActuatorCfg" in lab_cfg_py

    # Check SI -> USD degree stiffness conversion on revolute joints.
    drives = {d["joint_name"]: d for d in manifest["joint_drives"]}
    assert drives["left_hip_pitch"]["stiffness_si"] == 180.0
    assert drives["left_hip_pitch"]["usd_stiffness"] == pytest.approx(180.0 * math.pi / 180.0, rel=1e-5)

    # CLI check-only & export modes succeed.
    assert isaac_export_main([str(urdf_path), "--check-only"]) == 0
    cli_out = tmp_path / "cli_out"
    assert isaac_export_main([str(urdf_path), "--output-dir", str(cli_out)]) == 0
    assert (cli_out / "convert_to_usd.py").is_file()
    assert (cli_out / "isaac_export_manifest.json").is_file()


def test_isaac_export_rejects_broken_urdfs(tmp_path: Path) -> None:
    missing_mesh_urdf = _write_synthetic_urdf(tmp_path, missing_mesh=True)
    with pytest.raises(URDFValidationError, match="Missing mesh asset"):
        validate_urdf(missing_mesh_urdf)

    bad_limits = tmp_path / "bad_limits.urdf"
    bad_limits.write_text(
        """<?xml version="1.0"?>
<robot name="bad">
  <link name="a"><inertial><mass value="1.0"/><inertia ixx="0.1" iyy="0.1" izz="0.1" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <link name="b"><inertial><mass value="1.0"/><inertia ixx="0.1" iyy="0.1" izz="0.1" ixy="0" ixz="0" iyz="0"/></inertial></link>
  <joint name="j" type="revolute">
    <parent link="a"/><child link="b"/><axis xyz="0 1 0"/>
    <limit lower="1.0" upper="-1.0" effort="50" velocity="10"/>
  </joint>
</robot>
""",
        encoding="utf-8",
    )
    with pytest.raises(URDFValidationError, match="lower limit"):
        validate_urdf(bad_limits)


def test_isaac_export_validates_repo_hitmonlee_v2_urdf(tmp_path: Path) -> None:
    urdf_path = ROOT / "embodiments" / "hitmonlee_v2" / "build" / "hitmonlee_v2_metallic.urdf"
    assert urdf_path.is_file(), "Full-body Hitmonlee V2 URDF missing"
    report = validate_urdf(urdf_path, strict=True)
    assert report.is_valid
    assert report.root_link == "pelvis"
    drives = compute_joint_drives(report.joints)
    assert {d.joint_name for d in drives} >= {
        "left_hip_pitch", "left_knee", "left_ankle_pitch", "left_shoulder_pitch", "left_elbow",
        "right_hip_pitch", "right_knee", "right_ankle_pitch", "right_shoulder_pitch", "right_elbow",
    }
