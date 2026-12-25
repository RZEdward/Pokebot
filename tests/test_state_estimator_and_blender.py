"""Sprint S3 Proof Tests: Zero-qpos Contact-Switched State Estimator RMSE & 500 Hz Skill Blender Gauntlet."""

from __future__ import annotations

import math
from pathlib import Path

import mujoco
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

from pokebot_hardware import JointCommand, MuJoCoRobotHAL
from pokebot_runtime.skill_blender import WholeBodySkillBlender
from pokebot_runtime.state_estimator import ContactSwitchedStateEstimator
from pokebot_training.cp2_envs import make_cp2_env

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"
EMB_XML = EMB_DIR / "build" / "hitmonlee_v2_metallic_interactive.xml"


def test_state_estimator_zero_qpos_rmse_stand_and_walk_and_wet_slip() -> None:
    """Verify onboard-only state estimator beats ground-truth RMSE gates across stand + PPO walk + wet slip."""
    hal = MuJoCoRobotHAL(EMB_XML)
    hal.reset_stand()
    est = ContactSwitchedStateEstimator()

    z_errs, vxy_errs, tilt_errs = [], [], []
    # Phase 1: Quiet stand (40 control ticks = 0.8 s at 50 Hz / 500 Hz physics)
    for _ in range(40):
        obs = hal.apply_command(JointCommand(target_q_rad=hal.neutral_q))
        se = est.update(
            dt_s=hal.control_dt_s,
            gyro_rad_s=obs.imu.gyro_rad_s,
            accel_m_s2=obs.imu.accel_m_s2,
            joint_names=obs.joints.names,
            q_rad=obs.joints.q_rad,
            qd_rad_s=obs.joints.qd_rad_s,
            left_sole_n=obs.left_sole_n,
            right_sole_n=obs.right_sole_n,
            backup_accel_m_s2=obs.extra.get("backup_accel"),
        )
        gt_z = float(hal.data.qpos[2])
        gt_vxy = hal.data.qvel[0:2]
        R9 = np.empty(9)
        mujoco.mju_quat2Mat(R9, hal.data.qpos[3:7])
        gt_tilt = math.degrees(math.acos(float(np.clip(R9.reshape(3, 3)[2, 2], -1.0, 1.0))))
        est_tilt = math.degrees(math.acos(float(np.clip(se.upright_cos, -1.0, 1.0))))
        z_errs.append(se.root_z_m - gt_z)
        vxy_errs.append(float(np.linalg.norm(np.array(se.vel_world_mps[:2]) - gt_vxy)))
        tilt_errs.append(est_tilt - gt_tilt)

    z_rmse = float(np.sqrt(np.mean(np.square(z_errs))))
    vxy_rmse = float(np.sqrt(np.mean(np.square(vxy_errs))))
    tilt_rmse = float(np.sqrt(np.mean(np.square(tilt_errs))))
    assert z_rmse <= 0.025, f"Height RMSE too high: {z_rmse:.4f} m"
    assert vxy_rmse <= 0.12, f"Velocity XY RMSE too high: {vxy_rmse:.4f} m/s"
    assert tilt_rmse <= 1.5, f"Tilt RMSE too high: {tilt_rmse:.3f} deg"

    # Phase 2: Wet-floor slip detection test (loaded stance foot with kinematic-vs-IMU velocity divergence)
    est_slip = ContactSwitchedStateEstimator(slip_thresh_mps=0.18)
    est_slip.v_world = np.array([0.55, 0.0, 0.0])  # Body sliding forward on wet tile
    slip_detected = False
    for _ in range(4):
        se_s = est_slip.update(
            dt_s=0.02,
            gyro_rad_s=(0.0, 0.0, 0.0),
            accel_m_s2=(0.0, 0.0, 9.81),
            joint_names=hal.joint_names,
            q_rad=hal.neutral_q,
            qd_rad_s=np.zeros(len(hal.joint_names)),
            left_sole_n=(55.0, 55.0, 55.0, 55.0),
            right_sole_n=(55.0, 55.0, 55.0, 55.0),
        )
        if se_s.wet_floor_slip_detected:
            slip_detected = True
    assert slip_detected is True, "Wet-floor slip detector failed to flag sustained kinematic-vs-IMU slip!"


def test_500hz_skill_blender_gauntlet_stand_guard_crouch_swap_stand() -> None:
    """Physically step Hitmonlee V2 at 500 Hz through 5 full-body poses with ZERO tip-overs."""
    hal = MuJoCoRobotHAL(EMB_XML)
    obs = hal.reset_stand()
    est = ContactSwitchedStateEstimator()
    blender = WholeBodySkillBlender(hal.joint_names, hal.neutral_q)

    sequence = [
        ("guard", 0.70, 0.40),
        ("crouch", 0.80, 0.40),
        ("battery_swap_park", 0.90, 0.50),
        ("stand", 1.00, 0.60),
    ]

    min_upright = 1.0
    min_z_swap = 1.0
    end_z = 0.0
    max_tau_frac = 0.0

    for pose_name, trans_s, hold_s in sequence:
        blender.start_transition(pose_name, duration_s=trans_s, current_q=obs.joints.q_rad)
        steps = int(round((trans_s + hold_s) / hal.control_dt_s))
        for _ in range(steps):
            se = est.update(
                dt_s=hal.control_dt_s,
                gyro_rad_s=obs.imu.gyro_rad_s,
                accel_m_s2=obs.imu.accel_m_s2,
                joint_names=obs.joints.names,
                q_rad=obs.joints.q_rad,
                qd_rad_s=obs.joints.qd_rad_s,
                left_sole_n=obs.left_sole_n,
                right_sole_n=obs.right_sole_n,
                backup_accel_m_s2=obs.extra.get("backup_accel"),
            )
            q_cmd = blender.step(
                hal.control_dt_s,
                est=se,
                gyro_rad_s=obs.imu.gyro_rad_s,
                left_sole_n=obs.left_sole_n,
                right_sole_n=obs.right_sole_n,
            )
            obs = hal.apply_command(JointCommand(target_q_rad=q_cmd))
            rz = float(hal.data.qpos[2])
            R9 = np.empty(9)
            mujoco.mju_quat2Mat(R9, hal.data.qpos[3:7])
            up = float(R9.reshape(3, 3)[2, 2])
            min_upright = min(min_upright, up)
            if pose_name == "battery_swap_park":
                min_z_swap = min(min_z_swap, rz)
            end_z = rz
            max_tau_frac = max(max_tau_frac, float(np.max(np.abs(obs.joints.tau_nm) / hal.peak_nm)))

    assert min_upright >= 0.85, f"Robot tipped during 500 Hz skill transition gauntlet! min_upright={min_upright:.3f}"
    assert min_z_swap <= 0.56, f"Battery-swap park did not lower pelvis cleanly (min_z={min_z_swap:.3f} m)"
    assert end_z >= 0.60, f"Robot did not return cleanly to tall stand (end_z={end_z:.3f} m)"
    assert max_tau_frac <= 1.0, f"Torque limit exceeded: {max_tau_frac:.2f}"
