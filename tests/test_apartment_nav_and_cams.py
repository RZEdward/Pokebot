"""Sprint S4 Proof Tests: 2D A* Apartment Navigation, Physical Raycast Glass Halt & Real Wrist-Cam Pixels."""

from __future__ import annotations

import math
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

from pokebot.cognition import WristCamInspector
from pokebot.sim.training.motion_suite import HitmonleeWalkEnv
from pokebot.hal import JointCommand, MuJoCoRobotHAL
from pokebot.autonomy.apartment_nav import (
    MuJoCoCameraRenderer,
    OccupancyGrid2D,
    raycast_multiwave_clearance,
    render_apartment_nav_overlay,
)
from pokebot.autonomy.behavior_tree import PendingCommand, PriorityBehaviorTree
from pokebot.common.capabilities import CapabilityRegistry
from pokebot.autonomy.sensor_fusion import SensorFusionEngine
from pokebot.sim.arenas.apartment import build_sg_apartment_arena_xml

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"


def test_astar_apartment_nav_geofence_and_physical_walk_and_glass_halt() -> None:
    """Physically step Hitmonlee in SG Apartment Arena along A* path + verify real raycast glass halt."""
    apt_xml = build_sg_apartment_arena_xml(EMB_DIR)
    grid = OccupancyGrid2D.from_mjcf(apt_xml, robot_radius_m=0.26)

    # 1. A* plans valid collision-free path from living_room -> study_desk doorway corridor
    path = grid.plan_astar((0.0, 0.0), (2.4, 0.9))
    assert len(path) >= 2, "A* failed to find living_room -> study_desk path!"

    # 2. A* strictly refuses geofenced private rooms (bathroom & master_bedroom)
    assert grid.plan_astar((0.0, 0.0), (-1.6, -1.8)) == []
    assert grid.plan_astar((0.0, 0.0), (0.8, 3.0)) == []

    # 3. Physically walk Hitmonlee using saved PPO policy through the SG apartment toward hallway/desk
    pol_zip = EMB_DIR / "policies" / "walk_omni" / "policy.zip"
    vn_pkl = EMB_DIR / "policies" / "walk_omni" / "vecnorm.pkl"
    if not pol_zip.exists():
        pol_zip = EMB_DIR / "_archive" / "pre_cp1_policies" / "hitmonlee_v2_walk_ppo_best.zip"
        vn_pkl = EMB_DIR / "_archive" / "pre_cp1_policies" / "hitmonlee_v2_walk_vecnorm_best.pkl"

    env = HitmonleeWalkEnv(apt_xml, cmd_vx=0.45, episode_seconds=8.0, randomize=False)
    vec = VecNormalize.load(str(vn_pkl), DummyVecEnv([lambda: HitmonleeWalkEnv(apt_xml, cmd_vx=0.45, randomize=False)]))
    vec.training = False
    vec.norm_reward = False
    model = PPO.load(str(pol_zip), device="cpu")

    obs, _ = env.reset(seed=0)
    init_hdg = math.atan2(path[1][1] - path[0][1], path[1][0] - path[0][0])
    env.data.qpos[3:7] = [math.cos(init_hdg / 2.0), 0.0, 0.0, math.sin(init_hdg / 2.0)]
    mujoco.mj_forward(env.model, env.data)
    obs = env._obs()
    traj: list[tuple[float, float]] = [(float(env.data.qpos[0]), float(env.data.qpos[1]))]
    fell = False
    wp_idx = 1
    for s in range(180):  # 3.6 s real 500 Hz physical walking!
        px, py = float(env.data.qpos[0]), float(env.data.qpos[1])
        while wp_idx < len(path) - 1 and math.hypot(path[wp_idx][0] - px, path[wp_idx][1] - py) < 0.65:
            wp_idx += 1
        target = path[wp_idx]
        R9 = np.empty(9)
        mujoco.mju_quat2Mat(R9, env.data.qpos[3:7])
        yaw = math.atan2(float(R9[3]), float(R9[0]))
        goal_yaw = math.atan2(target[1] - py, target[0] - px)
        yaw_err = math.atan2(math.sin(goal_yaw - yaw), math.cos(goal_yaw - yaw))
        env.cur_cmd_vx = 0.45
        env.cur_cmd_yaw = float(np.clip(0.55 * yaw_err, -0.35, 0.35))
        nobs = vec.normalize_obs(obs[None, :])[0]
        act, _ = model.predict(nobs, deterministic=True)
        obs, _, term, _, _ = env.step(act)
        traj.append((float(env.data.qpos[0]), float(env.data.qpos[1])))
        if term:
            fell = True
            break

    disp_m = math.hypot(traj[-1][0] - traj[0][0], traj[-1][1] - traj[0][1])
    assert not fell, "Hitmonlee fell while physically walking through SG apartment!"
    assert disp_m >= 1.1, f"Expected >= 1.1 m real apartment walk displacement, got {disp_m:.2f} m"

    # Save visual overlay proof
    out_ov = render_apartment_nav_overlay(
        grid, path, traj, EMB_DIR / "reports" / "videos" / "cp4_apartment_nav_overlay.png"
    )
    assert out_ov.exists()

    # 4. Real raycast clear-glass balcony halt check: place Hitmonlee 0.85 m before apt_balcony_glass (x=4.65)
    hal = MuJoCoRobotHAL(apt_xml)
    hal.reset_stand()
    hal.data.qpos[0] = 3.80  # 0.85 m from glass at x=4.65
    hal.data.qpos[1] = 0.0
    mujoco.mj_forward(hal.model, hal.data)
    sweep = raycast_multiwave_clearance(hal.model, hal.data)
    assert sweep.clearance.lidar_front_m > 1.8, f"LiDAR should pass through clear glass: {sweep.clearance}"
    assert sweep.clearance.mmwave_front_m < 1.1, f"60 GHz mmWave must catch clear glass: {sweep.clearance}"
    assert sweep.clearance.glass_hazard_detected is True

    caps = CapabilityRegistry.load(EMB_DIR)
    bt = PriorityBehaviorTree(caps)
    st = SensorFusionEngine(caps).fuse(hal.read_observation(), sweep.clearance, now_s=hal.data.time)
    dec = bt.tick(st, user_cmd=PendingCommand("nav_glass", "walk_omni", vx_mps=0.45))
    assert dec.mode == "GLASS_HALT"
    hal.close()


def test_real_mujoco_wrist_cam_pixels_into_wrist_inspector() -> None:
    """Physically aim Hitmonlee's right arm at apt_bottle_target, render REAL RGB pixels & inspect."""
    apt_xml = build_sg_apartment_arena_xml(EMB_DIR)
    hal = MuJoCoRobotHAL(apt_xml)
    hal.reset_stand()
    # Position Hitmonlee facing the study desk bottle (desk at x=2.95, y=1.75; bottle at 2.80, 1.52, 0.84)
    hal.data.qpos[0] = 2.56
    hal.data.qpos[1] = 0.94
    yaw_desk = math.pi / 2.0
    hal.data.qpos[3:7] = [math.cos(yaw_desk / 2.0), 0.0, 0.0, math.sin(yaw_desk / 2.0)]
    caps = CapabilityRegistry.load(EMB_DIR)
    inspector = WristCamInspector(caps)
    pose = inspector.inspection_arm_pose()
    assert "right_wrist_roll" in pose

    jmap = {n: i for i, n in enumerate(hal.joint_names)}
    q_tgt = hal.neutral_q
    for jn, val in pose.items():
        q_tgt[jmap[jn]] = val
    for idx_j, val in enumerate(q_tgt):
        hal.data.qpos[hal._qpos_ids[idx_j]] = val
    mujoco.mj_forward(hal.model, hal.data)
    for _ in range(12):
        hal.apply_command(JointCommand(target_q_rad=q_tgt))

    cam_ren = MuJoCoCameraRenderer(hal.model, width=320, height=240)
    try:
        wrist_rgb = cam_ren.render_camera(hal.data, "cam_wrist_inspect_right")
        eye_rgb = cam_ren.render_camera(hal.data, "cam_eye_left")
    finally:
        cam_ren.close()

    assert wrist_rgb.shape == (240, 320, 3) and float(np.std(wrist_rgb)) > 5.0
    assert eye_rgb.shape == (240, 320, 3) and float(np.std(eye_rgb)) > 5.0

    res = inspector.inspect_object("apt_bottle_target", wrist_rgb)
    assert res.passed is True and res.lens_healthy is True

    # Save real side-by-side live camera proof (Eye Left + Right Wrist Cam!)
    pair = Image.new("RGB", (640, 274), (10, 14, 22))
    dr = ImageDraw.Draw(pair)
    dr.text((10, 8), "cam_eye_left (Real MuJoCo RGB)", fill=(242, 196, 138))
    dr.text((330, 8), f"cam_wrist_inspect_right (sharp={res.lens_report.sharpness_score:.1f})", fill=(96, 232, 160))
    pair.paste(Image.fromarray(eye_rgb), (0, 34))
    pair.paste(Image.fromarray(wrist_rgb), (320, 34))
    out_p = EMB_DIR / "reports" / "videos" / "wrist_cam_live_inspection.png"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    pair.save(str(out_p))
    assert out_p.exists()
    hal.close()
