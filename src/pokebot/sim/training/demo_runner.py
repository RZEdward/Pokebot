"""
Out-of-Sample Fresh-Arena Demo & Evaluation Runner (`demo_runner.py`).

Loads any saved trained policy (`.zip` + `VecNormalize.pkl`) — or closed-loop baseline controller —
into a **fresh, unseen randomized MuJoCo arena** (`wet_tile_curb`, `sidewalk_obstacles`, `push_arena`),
wires live Layer 2 Companion Brain (`VoiceWakeRouter` + `LightingController` + `StreetFollowerController`
using native `mj_ray` 360° LiDAR), and produces:
  1. Headless HUD-annotated MP4 videos + synchronized 2x2 parallel out-of-sample tiled grid MP4
  2. Quantitative pass/fail `reports/oos_demo_report.json` (distance, clearance, obstacle margin, thermal °C)
  3. Optional live interactive `mujoco.viewer` window on your laptop (`launch_interactive_demo`)!
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw

from pokebot.sim.training.motion_suite import HitmonleeWalkEnv
from pokebot.autonomy.street_follower import LidarScan, StreetCompanionController, StreetHealthTelemetry
from pokebot.hri.lighting_controller import LightingController, LightingState
from pokebot.hri.voice_wake import WakeWordRouter

from pokebot.sim.arenas.base import ArenaConfig, compile_arena_xml, scan_mujoco_lidar_360
from pokebot.sim.training.telemetry import stitch_tiled_video_grid


def _load_saved_policy(models_dir: Path, mjcf_path: Path):
    """Load saved PPO walking policy + VecNormalize if present; returns `(model, vec_norm, label)`."""
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

    model_p = models_dir / "hitmonlee_v2_walk_ppo.zip"
    vn_p = models_dir / "hitmonlee_v2_walk_vecnorm.pkl"
    if not model_p.exists():
        return None, None, "Closed-Loop Attitude/Gait Baseline (no PPO .zip saved yet)"
    model = PPO.load(str(model_p), device="cpu")
    vn = None
    if vn_p.exists():
        dummy = DummyVecEnv([lambda: HitmonleeWalkEnv(mjcf_path, cmd_vx=0.45, randomize=False)])
        vn = VecNormalize.load(str(vn_p), dummy)
        vn.training = False
        vn.norm_reward = False
    return model, vn, f"Saved PPO Policy ({model_p.name})"


def _draw_hud(frame: np.ndarray, line1: str, line2: str, line3: str = "") -> np.ndarray:
    pil = Image.fromarray(frame)
    dr = ImageDraw.Draw(pil)
    bar_h = 74 if line3 else 54
    dr.rectangle([(0, 0), (pil.width, bar_h)], fill=(12, 16, 24))
    dr.text((14, 8), line1, fill=(235, 186, 132))
    dr.text((14, 28), line2, fill=(214, 226, 240))
    if line3:
        dr.text((14, 48), line3, fill=(130, 224, 172))
    return np.asarray(pil)


def run_out_of_sample_eval(
    embodiment_dir: str | Path,
    *,
    arena_types: tuple[str, ...] = ("flat_track", "wet_tile_curb", "sidewalk_obstacles", "push_arena"),
    seeds: tuple[int, ...] = (101, 202, 303, 404),
    duration_s: float = 8.0,
    render_videos: bool = True,
) -> dict[str, Any]:
    """
    Evaluate the robot's saved locomotion policy + Layer 2 Companion Brain across 4 unseen
    out-of-sample MuJoCo arenas with randomized friction, unseen obstacles, and live voice/LiDAR commands.
    """
    emb = Path(embodiment_dir).resolve()
    base_mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    arena_dir = emb / "build" / "arenas"
    models_dir = emb / "build" / "policies"
    out_vid_dir = emb / "reports" / "videos" / "oos_demos"
    out_vid_dir.mkdir(parents=True, exist_ok=True)

    model, vec_norm, policy_label = _load_saved_policy(models_dir, base_mjcf)
    scenarios_out: list[dict[str, Any]] = []
    grid_streams: list[tuple[str, list[np.ndarray]]] = []

    for arena_type, seed in zip(arena_types, seeds):
        rng = np.random.default_rng(seed)
        cfg = ArenaConfig(
            arena_type=arena_type,
            seed=seed,
            floor_friction=round(float(rng.uniform(0.78, 1.02)), 3),
            wet_tile_friction=round(float(rng.uniform(0.38, 0.48)), 3),
            n_obstacles=6,
            target_init_xy=(4.2, 0.0),
        )
        arena_xml = arena_dir / f"oos_{arena_type}_seed{seed}.xml"
        arena_meta = compile_arena_xml(base_mjcf, arena_xml, cfg)

        cmd_vx_init = 0.0 if arena_type == "push_arena" else 0.45
        env = HitmonleeWalkEnv(arena_xml, cmd_vx=cmd_vx_init, episode_seconds=duration_s, randomize=False)
        obs, _ = env.reset(seed=seed, options={"cmd_vx": cmd_vx_init})

        # Unseen physical mass perturbation (±4%) for true out-of-sample robustness
        mass_scale = float(rng.uniform(0.96, 1.04))
        env.model.body_mass[:] = env.base_mass * mass_scale
        mujoco.mj_forward(env.model, env.data)

        # Layer 2 Companion Brain live in the loop!
        lights = LightingController()
        voice = WakeWordRouter()
        follower = StreetCompanionController(lighting_controller=lights)
        active_cmd_text = "STANDBY"

        renderer = mujoco.Renderer(env.model, height=480, width=864) if render_videos else None
        frames: list[np.ndarray] = []
        min_lidar_m = 6.0
        max_clr_cm = 0.0
        n_steps = int(round(duration_s / env.dt))
        survived_steps = 0
        term = False

        mocap_beacon_id = mujoco.mj_name2id(env.model, mujoco.mjtObj.mjOBJ_BODY, "uwb_target_beacon")
        mocap_idx = int(env.model.body_mocapid[mocap_beacon_id]) if mocap_beacon_id >= 0 else -1

        for s in range(n_steps):
            t = s * env.dt
            # Scripted live Layer 2 voice & companion triggers
            if s == 10:
                res = voice.route_text("Hitmonlee, activate", lighting_controller=lights, now_s=t)
                active_cmd_text = f"VOICE: '{res.skill.value}' -> LED={lights.state.value}"
            elif s == 45 and arena_type in ("wet_tile_curb", "sidewalk_obstacles"):
                res = voice.route_text("Hitmonlee, torch", lighting_controller=lights, now_s=t)
                active_cmd_text = f"VOICE: '{res.skill.value}' -> LED={lights.state.value} (5W TIR)"
            elif s == 65 and arena_type == "sidewalk_obstacles":
                res = voice.route_text("Hitmonlee, follow", lighting_controller=lights, now_s=t)
                active_cmd_text = f"VOICE: '{res.skill.value}' -> UWB+360 LiDAR ACTIVE"

            # Native MuJoCo 360-deg LiDAR + UWB companion target update with active yaw obstacle avoidance!
            angles, ranges = scan_mujoco_lidar_360(env.model, env.data, n_rays=36, max_range_m=6.0)
            min_r = float(np.min(ranges))
            min_lidar_m = min(min_lidar_m, min_r)
            if mocap_idx >= 0:
                tx = 2.6 + 0.35 * t
                ty = 0.55 * math.sin(0.5 * t)
                env.data.mocap_pos[mocap_idx] = [tx, ty, 0.95]
                rx, ry = float(env.data.qpos[0]), float(env.data.qpos[1])
                R9 = np.empty(9)
                mujoco.mju_quat2Mat(R9, env.data.qpos[3:7])
                R_cur = R9.reshape(3, 3)
                rob_yaw = float(math.atan2(R_cur[1, 0], R_cur[0, 0]))
                dx_t, dy_t = tx - rx, ty - ry
                rel_bearing = math.atan2(dy_t, dx_t) - rob_yaw
                rel_bearing = (rel_bearing + math.pi) % (2.0 * math.pi) - math.pi
                follower.update_uwb(math.hypot(dx_t, dy_t), rel_bearing, timestamp_s=t)
                f_cmd = follower.step(
                    dt=env.dt,
                    now_s=t,
                    scan=LidarScan(angles_rad=angles, ranges_m=ranges),
                    health=StreetHealthTelemetry(battery_pct=92.0, motor_max_temp_c=float(np.max(env.thermal.winding_temperatures_c()))),
                )
                # Active LiDAR obstacle avoidance steering: slow slightly & steer cleanly into open corridor!
                fwd_mask = np.abs(angles) <= math.radians(38.0)
                min_fwd = float(np.min(ranges[fwd_mask])) if np.any(fwd_mask) else 6.0
                if min_fwd < 1.35:
                    left_clear = float(np.mean(ranges[(angles > math.radians(15.0)) & (angles < math.radians(75.0))]))
                    right_clear = float(np.mean(ranges[(angles < -math.radians(15.0)) & (angles > -math.radians(75.0))]))
                    steer_dir = +1.0 if left_clear >= right_clear else -1.0
                    env.cur_cmd_yaw = float(steer_dir * 0.55)
                    env.cur_cmd_vx = float(0.24 if min_fwd > 0.72 else 0.08)
                else:
                    env.cur_cmd_yaw = float(np.clip(f_cmd.yaw_rate_rps, -0.50, 0.50))
                    env.cur_cmd_vx = float(np.clip(f_cmd.vx_mps, 0.0, 0.48))

            # Unseen lateral + forward pushes in push_arena
            if arena_type == "push_arena":
                if 75 <= s < 83:
                    env.data.xfrc_applied[env.torso_bid, 0:2] = [60.0, 0.0]
                elif 185 <= s < 193:
                    env.data.xfrc_applied[env.torso_bid, 0:2] = [0.0, 48.0]
                else:
                    env.data.xfrc_applied[env.torso_bid, :] = 0.0

            if model is not None:
                n_obs = vec_norm.normalize_obs(obs) if vec_norm is not None else obs
                act, _ = model.predict(n_obs, deterministic=True)
            else:
                act = np.zeros(env.action_space.shape, dtype=np.float32)

            obs, _, term, trunc, info = env.step(act)
            survived_steps = s + 1
            clr_cm = max(0.0, float(info["left_clearance_m"]), float(info["right_clearance_m"])) * 100.0
            max_clr_cm = max(max_clr_cm, clr_cm)

            if renderer is not None and s % 2 == 0:
                cam = "overview" if arena_type != "sidewalk_obstacles" else "overview"
                renderer.update_scene(env.data, camera=cam)
                fr = _draw_hud(
                    renderer.render(),
                    f"OOS DEMO [{arena_type.upper()} | seed={seed} | mass={mass_scale:.2f}x | mu={cfg.floor_friction:.2f}]  t={t:4.2f}s",
                    f"Dist: {info['root_x']:+.2f}m | Vx: {info['vx_body']:+.2f}m/s | Clr: {clr_cm:4.1f}cm | LiDAR min: {min_r:.2f}m | Trq: {info['peak_torque_frac']*100:.0f}% | T: {info['max_temp_c']:.1f}C",
                    active_cmd_text,
                )
                frames.append(fr)

            if term or trunc:
                break

        if renderer is not None:
            renderer.close()

        vid_rel = None
        if render_videos and frames:
            vid_p = out_vid_dir / f"oos_{arena_type}_seed{seed}.mp4"
            with imageio.get_writer(str(vid_p), fps=25, codec="libx264", quality=8, macro_block_size=16) as w:
                for fr in frames:
                    w.append_data(fr)
            vid_rel = f"reports/videos/oos_demos/{vid_p.name}"
            grid_streams.append((f"{arena_type.upper()} (seed={seed}, dist={info['root_x']:+.2f}m)", frames))

        surv_s = round(survived_steps * env.dt, 2)
        passed = bool((not term) and surv_s >= duration_s - 0.15)
        scenarios_out.append({
            "arena_type": arena_type,
            "seed": seed,
            "mass_scale": round(mass_scale, 3),
            "floor_friction": cfg.floor_friction,
            "obstacles_count": len(arena_meta["obstacles"]),
            "passed": passed,
            "survived_s": surv_s,
            "distance_x_m": round(float(info["root_x"]), 2),
            "max_clearance_cm": round(max_clr_cm, 2),
            "min_lidar_m": round(min_lidar_m, 2),
            "peak_torque_pct": round(float(info["peak_torque_frac"]) * 100.0, 1),
            "max_temp_c": round(float(info["max_temp_c"]), 1),
            "video_rel": vid_rel,
        })

    grid_rel = None
    if render_videos and grid_streams:
        grid_p = out_vid_dir / "oos_2x2_parallel_demo_grid.mp4"
        stitch_tiled_video_grid(
            grid_streams,
            grid_p,
            cols=2,
            tile_size=(640, 360),
            fps=25,
            header_title=f"HITMONLEE V2 — OUT-OF-SAMPLE 4-ARENA PARALLEL DEMO ({policy_label})",
        )
        grid_rel = f"reports/videos/oos_demos/{grid_p.name}"

    report = {
        "robot_id": emb.name,
        "policy_source": policy_label,
        "all_passed": all(sc["passed"] for sc in scenarios_out),
        "grid_video_rel": grid_rel,
        "scenarios": scenarios_out,
    }
    out_json = emb / "reports" / "oos_demo_report.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def launch_interactive_demo(
    embodiment_dir: str | Path,
    arena_type: str = "sidewalk_obstacles",
    seed: int = 777,
) -> None:
    """Open native interactive `mujoco.viewer` on your laptop loading the saved policy into an unseen arena!"""
    import mujoco.viewer

    emb = Path(embodiment_dir).resolve()
    base_mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    arena_xml = emb / "build" / "arenas" / f"interactive_{arena_type}_seed{seed}.xml"
    compile_arena_xml(base_mjcf, arena_xml, ArenaConfig(arena_type=arena_type, seed=seed))
    model, vec_norm, policy_label = _load_saved_policy(emb / "build" / "policies", base_mjcf)
    env = HitmonleeWalkEnv(arena_xml, cmd_vx=0.40 if arena_type != "push_arena" else 0.0, episode_seconds=120.0, randomize=False)
    obs, _ = env.reset(seed=seed)

    print(f"[Interactive Demo] Loaded {policy_label} in '{arena_type}' (seed={seed}). Ctrl+Right-Drag in MuJoCo viewer to push Hitmonlee!")
    with mujoco.viewer.launch_passive(env.model, env.data) as viewer:
        while viewer.is_running():
            t0 = time.perf_counter()
            if model is not None:
                n_obs = vec_norm.normalize_obs(obs) if vec_norm is not None else obs
                act, _ = model.predict(n_obs, deterministic=True)
            else:
                act = np.zeros(env.action_space.shape, dtype=np.float32)
            obs, _, term, trunc, _ = env.step(act)
            if term or trunc:
                obs, _ = env.reset(seed=seed)
            viewer.sync()
            sleep_s = env.dt - (time.perf_counter() - t0)
            if sleep_s > 0:
                time.sleep(sleep_s)
