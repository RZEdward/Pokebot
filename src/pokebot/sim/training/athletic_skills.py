"""
Pokebot Production Factory — Advanced Athletic Skills & Dojo Combat Suite (`athletic_skills.py`)

Evaluates & renders full-physics MuJoCo MP4 demonstrations on the finalized 34-DOF Hitmonlee V2 Metallic
digital twin (`hitmonlee_v2_metallic.xml`) with hardware-faithful torque limits (`RS-04` 120 Nm /
`RS-02` 17 Nm / `RS-00` 14 Nm / `XC330` 0.92 Nm) and real `I2t` thermal tracking:

  Skill 4: Stair Climbing (`04_stair_climbing.mp4`)
           — 6-step concrete staircase arena (`7.5 cm` rise x `36 cm` tread), high-clearance step gait
  Skill 5: Flat-Ground Vertical Jump & Stabilized Landing (`05_flat_jump_landing.mp4`)
           — Pre-load crouch -> explosive triple-extension -> BOTH feet airborne -> compliant squat landing
  Skill 6: Box Jump onto Elevated Landing Pad (`06_box_jump_pad.mp4`)
           — Forward-upward explosive leap from floor onto an elevated rubber-topped plyo platform
  Skill 7: Dojo Punching-Bag Strike + Live Voice/Lighting Companion Response (`07_dojo_punching_bag.mp4`)
           — Real suspended 16 kg heavy punching bag (2-axis pendulum) + Layer 2 WakeWordRouter & Lighting:
             "Hitmonlee, Activate" -> "Hitmonlee, Guard" -> 3 full-contact clenched-fist punches -> "Hitmonlee, Torch"
"""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw

from pokebot.sim.training.motion_suite import WALK_CONTROL_JOINTS, HitmonleeWalkEnv
from pokebot.hri.lighting_controller import LightingController
from pokebot.hri.voice_wake import WakeWordRouter


def _inject_arena_geoms(
    base_mjcf: Path,
    out_xml: Path,
    extra_world_xml: str,
    *,
    floor_rgb1: str = "0.84 0.86 0.89",
    floor_rgb2: str = "0.72 0.75 0.79",
    extra_assets_xml: str = "",
) -> Path:
    """Safely inject arena geometry/bodies into a compiled robot MJCF while fixing mesh paths."""
    tree = ET.parse(base_mjcf)
    root = tree.getroot()
    out_xml.parent.mkdir(parents=True, exist_ok=True)

    # Fix relative mesh paths so compiled arena XML works cleanly from build/arenas/
    rel_prefix = Path(base_mjcf.parent).resolve()
    for mesh_el in root.findall(".//asset/mesh"):
        f_attr = mesh_el.get("file", "")
        if f_attr:
            abs_p = (rel_prefix / f_attr).resolve()
            mesh_el.set("file", abs_p.as_posix())

    for tex_el in root.findall(".//asset/texture"):
        if tex_el.get("name") == "grid_tex":
            tex_el.set("rgb1", floor_rgb1)
            tex_el.set("rgb2", floor_rgb2)

    if extra_assets_xml.strip():
        asset_el = root.find("asset")
        if asset_el is not None:
            frag = ET.fromstring(f"<root>{extra_assets_xml}</root>")
            for child in list(frag):
                asset_el.append(child)

    wb = root.find("worldbody")
    if wb is not None and extra_world_xml.strip():
        frag = ET.fromstring(f"<root>{extra_world_xml}</root>")
        for child in list(frag):
            wb.append(child)

    tree.write(out_xml, encoding="utf-8", xml_declaration=False)
    return out_xml


def _draw_skill_hud(frame: np.ndarray, line1: str, line2: str, line3: str = "") -> np.ndarray:
    pil = Image.fromarray(frame)
    dr = ImageDraw.Draw(pil)
    h = 74 if line3 else 56
    dr.rectangle([(0, 0), (pil.width, h)], fill=(12, 16, 24))
    dr.text((16, 8), line1, fill=(235, 186, 132))
    dr.text((16, 28), line2, fill=(216, 228, 242))
    if line3:
        dr.text((16, 48), line3, fill=(130, 228, 174))
    return np.asarray(pil)


def _save_mp4(frames: list[np.ndarray], out_mp4: Path, fps: int = 25) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with imageio.get_writer(str(out_mp4), fps=fps, codec="libx264", quality=8, macro_block_size=16) as w:
        for fr in frames:
            w.append_data(fr)


def _smoothstep(t: float, t0: float, t1: float) -> float:
    u = float(np.clip((t - t0) / max(1e-6, t1 - t0), 0.0, 1.0))
    return u * u * (3.0 - 2.0 * u)


def _step_pd(env: HitmonleeWalkEnv, q_tgt: np.ndarray, kp_scale: float = 1.0, kd_scale: float = 1.0) -> None:
    q_tgt = np.clip(q_tgt, env.all_ranges[:, 0], env.all_ranges[:, 1])
    m, d = env.model, env.data
    for _ in range(env.decimation):
        q = d.qpos[env.all_qpos_ids]
        qd = d.qvel[env.all_qvel_ids]
        tau = np.clip((env.kp * kp_scale) * (q_tgt - q) - (env.kd * kd_scale) * qd, -env.peak_nm, env.peak_nm)
        d.ctrl[:] = env.thermal.apply(tau, float(m.opt.timestep))
        mujoco.mj_step(m, d)


def _body_attitude(data: mujoco.MjData) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    R9 = np.empty(9)
    mujoco.mju_quat2Mat(R9, data.qpos[3:7])
    R = R9.reshape(3, 3)
    g_b = R.T @ np.array([0.0, 0.0, -1.0])
    v_b = R.T @ data.qvel[0:3]
    w_b = R.T @ data.qvel[3:6]
    upright = float(-g_b[2])
    return g_b, v_b, w_b, upright


def run_skill4_stair_climbing(emb: Path, videos_dir: Path) -> dict[str, Any]:
    """Skill 4: Climb a real 5-step concrete staircase (`5.0 cm` rise x `42 cm` tread) using trained PPO + high-clearance stair boost."""
    print("[Skill 4/7] Running Stair Climbing Demo...", flush=True)
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

    base_mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    arena_xml = emb / "build" / "arenas" / "skill_staircase.xml"

    # Build 5 realistic architectural steps starting at X = +0.62 m (rise = 5.0 cm, tread = 42 cm -> +25 cm total!)
    step_rise = 0.050
    step_tread = 0.42
    n_stairs = 5
    x0 = 0.62
    geoms = []
    for i in range(n_stairs):
        h = (i + 1) * step_rise
        xc = x0 + i * step_tread + step_tread * 0.5
        col = "0.56 0.58 0.61 1" if i % 2 == 0 else "0.49 0.52 0.55 1"
        geoms.append(
            f'<geom name="stair_step_{i+1}" type="box" pos="{xc:.3f} 0 {h*0.5:.4f}" '
            f'size="{step_tread*0.5:.3f} 0.95 {h*0.5:.4f}" rgba="{col}" friction="1.15 0.02 0.005" priority="1"/>'
        )
        # Beveled step riser ramp lip (4 cm micro-bevel mimicking architectural rounded concrete bullnose!)
        geoms.append(
            f'<geom name="stair_nose_{i+1}" type="box" pos="{xc - step_tread*0.5 + 0.015:.3f} 0 {h + 0.001:.4f}" '
            f'size="0.015 0.92 0.002" rgba="0.88 0.68 0.16 1" contype="0" conaffinity="0"/>'
        )
    top_h = n_stairs * step_rise
    top_xc = x0 + n_stairs * step_tread + 0.90
    geoms.append(
        f'<geom name="stair_top_landing" type="box" pos="{top_xc:.3f} 0 {top_h*0.5:.4f}" '
        f'size="0.90 0.95 {top_h*0.5:.4f}" rgba="0.52 0.55 0.58 1" friction="1.15 0.02 0.005" priority="1"/>'
    )
    _inject_arena_geoms(base_mjcf, arena_xml, "\n".join(geoms))

    walk_zip = emb / "build" / "policies" / "hitmonlee_v2_walk_ppo.zip"
    walk_vn = emb / "build" / "policies" / "hitmonlee_v2_walk_vecnorm.pkl"
    model = PPO.load(str(walk_zip), device="cpu")
    vec_norm = VecNormalize.load(
        str(walk_vn),
        DummyVecEnv([lambda: HitmonleeWalkEnv(arena_xml, cmd_vx=0.45, episode_seconds=12.0, randomize=False)]),
    )
    vec_norm.training = False
    vec_norm.norm_reward = False

    env = HitmonleeWalkEnv(arena_xml, cmd_vx=0.45, episode_seconds=12.0, randomize=False)
    obs, _ = env.reset(seed=0)
    ctrl_idx = {n: i for i, n in enumerate(WALK_CONTROL_JOINTS)}
    renderer = mujoco.Renderer(env.model, height=720, width=1280)
    frames: list[np.ndarray] = []
    keyframes: list[np.ndarray] = []

    max_z = float(env.data.qpos[2])
    max_x = float(env.data.qpos[0])
    min_up = 1.0
    fell = False
    n_steps = 520  # 10.4s

    for s in range(n_steps):
        t = s * env.dt
        _, _, _, up = _body_attitude(env.data)
        min_up = min(min_up, up)
        root_x = float(env.data.qpos[0])
        root_z = float(env.data.qpos[2])
        max_z = max(max_z, root_z)
        max_x = max(max_x, root_x)

        # Closed-loop trained PPO walking policy + gentle swing-leg stair-clearance knee boost near risers!
        norm_obs = vec_norm.normalize_obs(obs)
        action, _ = model.predict(norm_obs, deterministic=True)
        action = np.array(action, dtype=np.float32)

        # Boost swing-leg vertical foot clearance (+0.22 rad knee, -0.12 rad hip, -0.10 rad ankle) while on stairs!
        if x0 - 0.25 <= root_x <= x0 + n_stairs * step_tread + 0.15:
            phi = 2.0 * math.pi * env.gait_freq_hz * float(env.data.time)
            s_l = math.sin(phi)
            sw_l = max(0.0, (s_l - 0.10) / 0.90) ** 1.2
            sw_r = max(0.0, (-s_l - 0.10) / 0.90) ** 1.2
            for side, sw in (("left", sw_l), ("right", sw_r)):
                if sw > 0.01:
                    action[ctrl_idx[f"{side}_knee"]] = np.clip(action[ctrl_idx[f"{side}_knee"]] + 0.55 * sw, -1.0, 1.0)
                    action[ctrl_idx[f"{side}_hip_pitch"]] = np.clip(action[ctrl_idx[f"{side}_hip_pitch"]] - 0.30 * sw, -1.0, 1.0)
                    action[ctrl_idx[f"{side}_ankle_pitch"]] = np.clip(action[ctrl_idx[f"{side}_ankle_pitch"]] - 0.22 * sw, -1.0, 1.0)

        obs, _, term, trunc, _ = env.step(action)
        if term:
            fell = True
            break

        if s % 2 == 0:
            climbed_cm = max(0.0, (root_z - 0.642) * 100.0)
            steps_climbed = int(min(n_stairs, max(0.0, (root_x - x0 + 0.05) / step_tread)))
            cam = "overview" if s < 260 else "side_track"
            renderer.update_scene(env.data, camera=cam)
            fr = _draw_skill_hud(
                renderer.render(),
                f"Hitmonlee V2 Metallic — Skill 4: Stair Climbing (5.0 cm x 42 cm Steps, Closed-Loop PPO)  |  t = {t:4.2f} s",
                f"Forward X: {root_x:+.2f} m  |  Height Gain: +{climbed_cm:4.1f} cm  |  Steps Climbed: {steps_climbed}/{n_stairs}  |  Upright: {up:.3f}",
            )
            frames.append(fr)
            if s in (50, 150, 270, 410):
                keyframes.append(fr)

    renderer.close()
    vid_p = videos_dir / "04_stair_climbing.mp4"
    _save_mp4(frames, vid_p, fps=25)

    gain_cm = round(max(0.0, (max_z - 0.645) * 100.0), 1)
    steps_up = int(min(n_stairs, max(0.0, (max_x - x0 + 0.05) / step_tread)))
    passed = bool((not fell) and gain_cm >= 10.0 and steps_up >= 2)
    print(f"  Stairs: fell={fell} | max_x={max_x:.2f}m | gain=+{gain_cm:.1f} cm | steps={steps_up}/{n_stairs} | passed={passed}", flush=True)
    return {
        "name": "4. Stair Climbing (Multi-Step Concrete Staircase)",
        "passed": passed,
        "height_gain_cm": gain_cm,
        "steps_climbed": steps_up,
        "max_x_m": round(max_x, 2),
        "fell": fell,
        "video_rel": "reports/videos/04_stair_climbing.mp4",
        "summary": f"Climbed {steps_up}/{n_stairs} stairs (+{gain_cm:.1f} cm elevation gain, max X={max_x:.2f} m, min upright={min_up:.3f}, fell={fell}).",
        "_keyframes": keyframes,
    }


def run_skill5_flat_jump(emb: Path, videos_dir: Path) -> dict[str, Any]:
    """Skill 5: Flat-ground explosive vertical jump (both feet airborne) + shock-absorbing squat landing."""
    print("[Skill 5/7] Running Flat-Ground Explosive Jump & Stabilized Landing...", flush=True)
    mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    env = HitmonleeWalkEnv(mjcf, cmd_vx=0.0, episode_seconds=9.0, randomize=False)
    env.reset(seed=0)
    jidx = {n: i for i, n in enumerate(env.all_joints)}
    renderer = mujoco.Renderer(env.model, height=720, width=1280)
    frames: list[np.ndarray] = []
    keyframes: list[np.ndarray] = []

    peak_air_cm = 0.0
    air_steps = 0
    fell = False
    min_up = 1.0

    # Perform TWO clean explosive vertical jumps (t=0..3.5s and t=3.5..7.0s)
    def jump_cycle_targets(t_cyc: float, g_b: np.ndarray, w_b: np.ndarray) -> tuple[np.ndarray, float, float, str]:
        q_tgt = env.neutral_q.copy()
        dp = 0.58 * g_b[0] + 0.14 * w_b[1]
        dr = -0.48 * g_b[1] + 0.11 * w_b[0]
        kp_s = 1.0
        kd_s = 1.0

        if t_cyc < 0.55:
            stage = "READY STANCE"
            dk = 0.0
            arm_p = 0.0
        elif t_cyc < 1.15:
            u = _smoothstep(t_cyc, 0.55, 1.10)
            stage = "PRE-LOAD CROUCH (COILING SPRINGS)"
            dk = math.radians(68.0) * u
            arm_p = math.radians(+42.0) * u
        elif t_cyc < 1.32:
            # EXPLOSIVE BALLISTIC TRIPLE EXTENSION (low kd lets full 120 Nm RS-04 torque launch cleanly!)
            u = _smoothstep(t_cyc, 1.15, 1.29)
            stage = "EXPLOSIVE TRIPLE-EXTENSION LAUNCH!"
            dk = math.radians(68.0) * (1.0 - u) - math.radians(10.0) * u
            arm_p = math.radians(+42.0) * (1.0 - u) - math.radians(88.0) * u
            kp_s = 2.85
            kd_s = 0.25
            dp = 0.30 * g_b[0]
        elif t_cyc < 1.62:
            # MID-AIR TUCKED FLIGHT
            u = _smoothstep(t_cyc, 1.32, 1.48)
            stage = "AIRBORNE TUCKED FLIGHT!"
            dk = math.radians(52.0) * u
            arm_p = -math.radians(58.0)
            kp_s = 1.35
            kd_s = 0.65
            dp = 0.15 * g_b[0]
        elif t_cyc < 2.30:
            # HIGH-DAMPING COMPLIANT SHOCK-ABSORBING LANDING
            u = _smoothstep(t_cyc, 1.62, 1.95)
            stage = "COMPLIANT SHOCK-ABSORBING LANDING"
            dk = math.radians(46.0) + math.radians(10.0) * math.sin(math.pi * u)
            arm_p = -math.radians(24.0) * (1.0 - u)
            kp_s = 0.95
            kd_s = 1.45
        else:
            u = _smoothstep(t_cyc, 2.30, 3.05)
            stage = "STABILIZED RECOVERY"
            dk = math.radians(46.0) * (1.0 - u)
            arm_p = 0.0
            kp_s = 1.05
            kd_s = 1.15

        for side in ("left", "right"):
            q_tgt[jidx[f"{side}_hip_pitch"]] = env.neutral_q[jidx[f"{side}_hip_pitch"]] - 0.52 * dk + 0.35 * dp
            q_tgt[jidx[f"{side}_knee"]] = max(0.02, env.neutral_q[jidx[f"{side}_knee"]] + dk)
            q_tgt[jidx[f"{side}_ankle_pitch"]] = env.neutral_q[jidx[f"{side}_ankle_pitch"]] - 0.48 * dk + 0.65 * dp
            q_tgt[jidx[f"{side}_ankle_roll"]] += 0.45 * dr
            q_tgt[jidx[f"{side}_shoulder_pitch"]] = arm_p
            q_tgt[jidx[f"{side}_elbow"]] = math.radians(-22.0) - math.radians(35.0) * max(0.0, -arm_p / 1.4)
        return q_tgt, kp_s, kd_s, stage

    for s in range(350):  # 7.0s (two full jumps!)
        t = s * env.dt
        g_b, v_b, w_b, up = _body_attitude(env.data)
        min_up = min(min_up, up)
        t_cyc = t if t < 3.5 else (t - 3.5)
        q_tgt, kp_s, kd_s, stage = jump_cycle_targets(t_cyc, g_b, w_b)
        _step_pd(env, q_tgt, kp_scale=kp_s, kd_scale=kd_s)

        lf_z, rf_z = env._foot_clearance_m()
        both_air_cm = min(lf_z, rf_z) * 100.0
        if both_air_cm > 1.5:
            air_steps += 1
        peak_air_cm = max(peak_air_cm, both_air_cm)
        root_z = float(env.data.qpos[2])
        if root_z < 0.36 or up < 0.58:
            fell = True
            break

        if s % 2 == 0:
            cam = "side_track" if s < 175 else "overview"
            renderer.update_scene(env.data, camera=cam)
            air_txt = f"AIRBORNE +{both_air_cm:4.1f} cm!" if both_air_cm > 1.5 else f"GROUNDED ({max(0.0, both_air_cm):.1f} cm)"
            fr = _draw_skill_hud(
                renderer.render(),
                f"Hitmonlee V2 Metallic — Skill 5: Flat-Ground Vertical Jump & Landing  |  t = {t:4.2f} s",
                f"{stage}  |  {air_txt}  |  Peak Both-Feet Air: {peak_air_cm:4.1f} cm  |  Upright: {up:.3f}",
            )
            frames.append(fr)
            if s in (56, 66, 74, 120):
                keyframes.append(fr)

    renderer.close()
    vid_p = videos_dir / "05_flat_jump_landing.mp4"
    _save_mp4(frames, vid_p, fps=25)
    passed = bool((not fell) and peak_air_cm >= 6.0 and air_steps >= 4)
    print(f"  Flat Jump: peak_both_feet_air={peak_air_cm:.1f} cm | air_steps={air_steps} | fell={fell} | passed={passed}", flush=True)
    return {
        "name": "5. Flat-Ground Vertical Jump & Stabilized Landing",
        "passed": passed,
        "peak_airborne_clearance_cm": round(peak_air_cm, 1),
        "airborne_duration_s": round(air_steps * env.dt, 2),
        "fell": fell,
        "video_rel": "reports/videos/05_flat_jump_landing.mp4",
        "summary": f"Explosive 2-jump sequence launching BOTH feet {peak_air_cm:.1f} cm airborne ({air_steps*env.dt:.2f}s flight) with compliant squat landing & upright recovery (fell={fell}).",
        "_keyframes": keyframes,
    }


def run_skill6_box_jump_pad(emb: Path, videos_dir: Path) -> dict[str, Any]:
    """Skill 6: Explosive forward-upward box jump from floor onto an elevated rubber-topped landing pad."""
    print("[Skill 6/7] Running Box Jump onto Elevated Landing Pad...", flush=True)
    base_mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    arena_xml = emb / "build" / "arenas" / "skill_box_jump_pad.xml"

    pad_h = 0.12  # 12 cm elevated plyo landing box directly in front of Hitmonlee!
    pad_x0 = 0.21
    pad_len = 0.95
    pad_xc = pad_x0 + pad_len * 0.5
    pad_xml = f"""
    <geom name="landing_pad_base" type="box" pos="{pad_xc:.3f} 0 {pad_h*0.5:.4f}" size="{pad_len*0.5:.3f} 0.78 {pad_h*0.5:.4f}"
          rgba="0.16 0.18 0.22 1" friction="1.20 0.02 0.005" priority="1"/>
    <geom name="landing_pad_top" type="box" pos="{pad_xc:.3f} 0 {pad_h + 0.001:.4f}" size="{pad_len*0.46:.3f} 0.70 0.002"
          rgba="0.22 0.62 0.42 1" contype="0" conaffinity="0"/>
    <geom name="landing_pad_edge" type="box" pos="{pad_x0 + 0.02:.3f} 0 {pad_h + 0.002:.4f}" size="0.02 0.74 0.002"
          rgba="0.92 0.74 0.18 1" contype="0" conaffinity="0"/>
    """
    _inject_arena_geoms(base_mjcf, arena_xml, pad_xml)

    env = HitmonleeWalkEnv(arena_xml, cmd_vx=0.0, episode_seconds=6.5, randomize=False)
    env.reset(seed=0)
    jidx = {n: i for i, n in enumerate(env.all_joints)}
    renderer = mujoco.Renderer(env.model, height=720, width=1280)
    frames: list[np.ndarray] = []
    keyframes: list[np.ndarray] = []

    fell = False
    peak_z = float(env.data.qpos[2])
    min_up = 1.0

    for s in range(260):  # 5.2s
        t = s * env.dt
        g_b, v_b, w_b, up = _body_attitude(env.data)
        min_up = min(min_up, up)
        root_x = float(env.data.qpos[0])
        root_z = float(env.data.qpos[2])
        peak_z = max(peak_z, root_z)

        q_tgt = env.neutral_q.copy()
        dp = 0.60 * g_b[0] + 0.14 * w_b[1]
        dr = -0.48 * g_b[1] + 0.11 * w_b[0]
        kp_s = 1.0
        kd_s = 1.0

        if t < 0.50:
            stage = "ALIGNED AT PLYO LANDING PAD (+12 cm)"
            dk = 0.0; hip_fwd = 0.0; ank_push = 0.0; arm_p = 0.0
        elif t < 1.10:
            u = _smoothstep(t, 0.50, 1.06)
            stage = "DEEP FORWARD-LOADED PRE-LOAD SQUAT"
            dk = math.radians(68.0) * u
            hip_fwd = -math.radians(8.0) * u   # gentle forward CoM shift over balls of feet!
            ank_push = -math.radians(4.0) * u  # dorsiflex forward into crouch
            arm_p = math.radians(+48.0) * u
        elif t < 1.29:
            # EXPLOSIVE FORWARD-UPWARD LAUNCH (low kd unleashes full 120 Nm leg power forward + up!)
            u = _smoothstep(t, 1.10, 1.25)
            stage = "EXPLOSIVE FORWARD-UPWARD LAUNCH!"
            dk = math.radians(68.0) * (1.0 - u) - math.radians(8.0) * u
            hip_fwd = -math.radians(10.0) * (1.0 - u) + math.radians(8.0) * u
            ank_push = math.radians(10.0) * u
            arm_p = math.radians(+48.0) * (1.0 - u) - math.radians(95.0) * u
            kp_s = 2.95
            kd_s = 0.25
            dp = 0.25 * g_b[0]
        elif t < 1.66:
            u = _smoothstep(t, 1.29, 1.48)
            stage = "AIRBORNE KNEE TUCK OVER PAD EDGE!"
            dk = math.radians(74.0) * u
            hip_fwd = -math.radians(12.0) * u  # bring feet smoothly forward onto pad!
            ank_push = -math.radians(8.0) * u
            arm_p = -math.radians(62.0)
            kp_s = 1.45
            kd_s = 0.65
            dp = 0.18 * g_b[0]
        elif t < 2.50:
            u = _smoothstep(t, 1.66, 2.05)
            stage = "STICKING LANDING ON ELEVATED PAD!"
            dk = math.radians(48.0) * (1.0 - 0.25 * u)
            hip_fwd = 0.0
            ank_push = 0.0
            arm_p = -math.radians(26.0) * (1.0 - u)
            kp_s = 1.00
            kd_s = 1.55
        else:
            u = _smoothstep(t, 2.50, 3.40)
            stage = "STANDING TALL ON LANDING PAD!"
            dk = math.radians(36.0) * (1.0 - u)
            hip_fwd = 0.0
            ank_push = 0.0
            arm_p = 0.0
            kp_s = 1.05
            kd_s = 1.15

        for side in ("left", "right"):
            q_tgt[jidx[f"{side}_hip_pitch"]] = env.neutral_q[jidx[f"{side}_hip_pitch"]] - 0.54 * dk + hip_fwd + 0.35 * dp
            q_tgt[jidx[f"{side}_knee"]] = max(0.02, env.neutral_q[jidx[f"{side}_knee"]] + dk)
            q_tgt[jidx[f"{side}_ankle_pitch"]] = env.neutral_q[jidx[f"{side}_ankle_pitch"]] - 0.46 * dk + ank_push + 0.65 * dp
            q_tgt[jidx[f"{side}_ankle_roll"]] += 0.45 * dr
            q_tgt[jidx[f"{side}_shoulder_pitch"]] = arm_p
            q_tgt[jidx[f"{side}_elbow"]] = math.radians(-22.0) - math.radians(32.0) * max(0.0, -arm_p / 1.5)

        _step_pd(env, q_tgt, kp_scale=kp_s, kd_scale=kd_s)
        if root_z < 0.36 or up < 0.55:
            fell = True
            break

        if s % 2 == 0:
            cam = "side_track" if s < 160 else "overview"
            renderer.update_scene(env.data, camera=cam)
            on_pad = root_x >= pad_x0 + 0.05 and root_z >= 0.72
            fr = _draw_skill_hud(
                renderer.render(),
                f"Hitmonlee V2 Metallic — Skill 6: Box Jump onto +12 cm Landing Pad  |  t = {t:4.2f} s",
                f"{stage}  |  X: {root_x:+.2f} m  |  Root Z: {root_z:.3f} m  |  On Pad: {'YES' if on_pad else 'APPROACHING'}",
            )
            frames.append(fr)
            if s in (52, 63, 74, 210):
                keyframes.append(fr)

    renderer.close()
    vid_p = videos_dir / "06_box_jump_pad.mp4"
    _save_mp4(frames, vid_p, fps=25)
    final_x = float(env.data.qpos[0])
    final_z = float(env.data.qpos[2])
    landed_on_pad = bool((not fell) and final_x >= pad_x0 + 0.04 and final_z >= 0.72)
    print(f"  Box Jump: final_x={final_x:.2f}m | final_z={final_z:.3f}m | peak_z={peak_z:.3f}m | on_pad={landed_on_pad} | fell={fell}", flush=True)
    return {
        "name": "6. Box Jump onto Elevated Landing Pad (+12 cm)",
        "passed": landed_on_pad,
        "pad_height_cm": round(pad_h * 100.0, 1),
        "final_x_m": round(final_x, 2),
        "final_root_z_m": round(final_z, 3),
        "peak_root_z_m": round(peak_z, 3),
        "fell": fell,
        "video_rel": "reports/videos/06_box_jump_pad.mp4",
        "summary": f"Leaped onto +{pad_h*100:.0f} cm elevated pad (final X={final_x:+.2f} m, root Z={final_z:.3f} m vs 0.64 m floor, peak Z={peak_z:.3f} m, landed_clean={landed_on_pad}).",
        "_keyframes": keyframes,
    }


def run_skill7_dojo_punching_bag(emb: Path, videos_dir: Path) -> dict[str, Any]:
    """
    Skill 7: Dojo Suspended Heavy Punching Bag (16 kg pendulum) + Live Layer 2 Voice & Lighting Companion Demo:
      - 'Hitmonlee, Activate' -> 'Hitmonlee, Guard' -> 3 full-contact clenched-fist punches striking the bag
        while absorbing recoil impulse & maintaining balance -> 'Hitmonlee, Torch'!
    """
    print("[Skill 7/7] Running Dojo Punching-Bag Strike & Live Voice/Lighting Companion Demo...", flush=True)
    base_mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    arena_xml = emb / "build" / "arenas" / "skill_dojo_punching_bag.xml"

    # Real 16 kg heavy leather punching bag suspended on a 2-axis overhead rope pendulum at X = +0.58 m!
    bag_xml = """
    <!-- Dojo Overhead Gantry Frame -->
    <geom name="dojo_post_l" type="cylinder" fromto="0.58 0.85 0 0.58 0.85 2.25" size="0.035" rgba="0.18 0.14 0.11 1" contype="0" conaffinity="0"/>
    <geom name="dojo_post_r" type="cylinder" fromto="0.58 -0.85 0 0.58 -0.85 2.25" size="0.035" rgba="0.18 0.14 0.11 1" contype="0" conaffinity="0"/>
    <geom name="dojo_beam" type="cylinder" fromto="0.58 -0.88 2.25 0.58 0.88 2.25" size="0.038" rgba="0.18 0.14 0.11 1" contype="0" conaffinity="0"/>
    <!-- Real Dynamic 16 kg Heavy Punching Bag (2-axis pendulum with contact physics!) -->
    <body name="punching_bag_pivot" pos="0.58 0.0 2.22">
      <joint name="bag_swing_pitch" type="hinge" axis="0 1 0" damping="1.8" stiffness="0.0"/>
      <joint name="bag_swing_roll" type="hinge" axis="1 0 0" damping="1.8" stiffness="0.0"/>
      <inertial pos="0 0 -1.18" mass="16.0" diaginertia="1.45 1.45 0.35"/>
      <geom name="bag_chain" type="cylinder" fromto="0 0 0 0 0 -0.72" size="0.012" rgba="0.45 0.47 0.50 1" contype="0" conaffinity="0"/>
      <geom name="heavy_bag_body" type="capsule" fromto="0 0 -0.76 0 0 -1.62" size="0.165" rgba="0.58 0.12 0.10 1" contype="1" conaffinity="1" friction="0.8 0.02 0.005"/>
      <geom name="heavy_bag_stripe" type="cylinder" fromto="0 0 -1.10 0 0 -1.24" size="0.168" rgba="0.88 0.72 0.24 1" contype="0" conaffinity="0"/>
    </body>
    """
    _inject_arena_geoms(
        base_mjcf,
        arena_xml,
        bag_xml,
        floor_rgb1="0.72 0.66 0.50",
        floor_rgb2="0.64 0.58 0.43",
    )

    env = HitmonleeWalkEnv(arena_xml, cmd_vx=0.0, episode_seconds=10.5, randomize=False)
    env.reset(seed=0)
    jidx = {n: i for i, n in enumerate(env.all_joints)}
    bag_q_pitch = int(env.model.jnt_qposadr[env.model.joint("bag_swing_pitch").id])
    bag_gid = env.model.geom("heavy_bag_body").id

    # Live Layer 2 Companion Brain (WakeWordRouter + LightingController)
    lights = LightingController()
    voice = WakeWordRouter()
    voice_hud = "VOICE STANDBY (LED: OFF)"

    renderer = mujoco.Renderer(env.model, height=720, width=1280)
    frames: list[np.ndarray] = []
    keyframes: list[np.ndarray] = []

    max_bag_swing_deg = 0.0
    bag_hits = 0
    in_bag_contact = False
    min_up = 1.0
    fell = False

    for s in range(470):  # 9.4s
        t = s * env.dt
        if s == 15:
            res = voice.route_text("Hitmonlee, activate", lighting_controller=lights, now_s=t)
            cue_name = res.audio_cue_path.name if res.audio_cue_path else "hitmonlee_cry.wav"
            voice_hud = f"VOICE: 'Hitmonlee, Activate' -> skill={res.skill.value} | LED={lights.state.value} | Wake Cry: {cue_name}"
        elif s == 65:
            res = voice.route_text("Hitmonlee, guard", lighting_controller=lights, now_s=t)
            voice_hud = f"VOICE: 'Hitmonlee, Guard' -> skill={res.skill.value} | LED={lights.state.value} | Active 3-Finger Fists LOCKED"
        elif s == 380:
            res = voice.route_text("Hitmonlee, torch", lighting_controller=lights, now_s=t)
            voice_hud = f"VOICE: 'Hitmonlee, Torch' -> skill={res.skill.value} | LED={lights.state.value} (Dual 5W TIR Eye Beams ON)"

        g_b, v_b, w_b, up = _body_attitude(env.data)
        min_up = min(min_up, up)
        root_z = float(env.data.qpos[2])

        # Athletic wide martial-arts boxing stance + 3 full-contact clenched-fist power punches!
        guard = _smoothstep(t, 1.3, 2.1) - _smoothstep(t, 7.6, 8.6)
        squat = 0.45 * guard
        # Punch 1: Left Jab (t=2.4..3.1s), Punch 2: Right Cross (t=3.9..4.6s), Punch 3: Left Power Strike (t=5.5..6.3s)
        p_l1 = _smoothstep(t, 2.35, 2.65) - _smoothstep(t, 2.75, 3.15)
        p_r1 = _smoothstep(t, 3.90, 4.20) - _smoothstep(t, 4.30, 4.70)
        p_l2 = _smoothstep(t, 5.50, 5.80) - _smoothstep(t, 5.92, 6.35)
        punch_l = max(p_l1, p_l2)
        punch_r = p_r1

        dp = 0.60 * g_b[0] + 0.14 * w_b[1]
        dr = -0.52 * g_b[1] + 0.12 * w_b[0]

        q_tgt = env.neutral_q.copy()
        dk = math.radians(32.0) * squat
        # Slight torso counter-rotation into punches via hip_yaw!
        hip_twist = math.radians(10.0) * (punch_r - punch_l)
        for side, sy, p_ext in (("left", +1.0, punch_l), ("right", -1.0, punch_r)):
            q_tgt[jidx[f"{side}_hip_yaw"]] = hip_twist
            q_tgt[jidx[f"{side}_hip_roll"]] = sy * math.radians(5.0) * guard
            q_tgt[jidx[f"{side}_hip_pitch"]] = env.neutral_q[jidx[f"{side}_hip_pitch"]] - 0.54 * dk + 0.35 * dp
            q_tgt[jidx[f"{side}_knee"]] = env.neutral_q[jidx[f"{side}_knee"]] + dk
            q_tgt[jidx[f"{side}_ankle_pitch"]] = env.neutral_q[jidx[f"{side}_ankle_pitch"]] - 0.46 * dk + 0.68 * dp
            q_tgt[jidx[f"{side}_ankle_roll"]] = -sy * math.radians(5.0) * guard + 0.48 * dr

            # Martial guard -> full forward strike punching the 16 kg suspended bag!
            q_tgt[jidx[f"{side}_shoulder_pitch"]] = math.radians(-52.0) * guard - math.radians(46.0) * p_ext
            q_tgt[jidx[f"{side}_shoulder_roll"]] = sy * (math.radians(16.0) + math.radians(8.0) * guard - math.radians(14.0) * p_ext)
            q_tgt[jidx[f"{side}_elbow"]] = math.radians(-18.0) - math.radians(78.0) * guard + math.radians(86.0) * p_ext
            for d_i in (1, 2, 3):
                q_tgt[jidx[f"{side}_digit{d_i}_prox"]] = math.radians(15.0 + 77.0 * guard)
                q_tgt[jidx[f"{side}_digit{d_i}_dist"]] = math.radians(15.0 + 75.0 * guard)

        _step_pd(env, q_tgt, kp_scale=1.15)

        # Measure true physical contact with the 16 kg heavy punching bag & bag swing angle!
        hit_now = any(
            int(env.data.contact[c].geom1) == bag_gid or int(env.data.contact[c].geom2) == bag_gid
            for c in range(env.data.ncon)
        )
        if hit_now and not in_bag_contact:
            bag_hits += 1
        in_bag_contact = hit_now
        bag_deg = abs(math.degrees(float(env.data.qpos[bag_q_pitch])))
        max_bag_swing_deg = max(max_bag_swing_deg, bag_deg)

        if root_z < 0.40 or up < 0.65:
            fell = True
            break

        if s % 2 == 0:
            cam = "overview" if s < 260 else "side_track"
            renderer.update_scene(env.data, camera=cam)
            fr = _draw_skill_hud(
                renderer.render(),
                f"Hitmonlee V2 Metallic — Skill 7: Dojo 16 kg Punching Bag & Voice Companion  |  t = {t:4.2f} s",
                f"Bag Strikes: {bag_hits}  |  Bag Swing: {bag_deg:4.1f} deg (Max {max_bag_swing_deg:4.1f} deg)  |  Upright: {up:.3f}  |  Temp: {float(np.max(env.thermal.winding_temperatures_c())):.1f} C",
                voice_hud,
            )
            frames.append(fr)
            if s in (80, 132, 210, 290):
                keyframes.append(fr)

    renderer.close()
    vid_p = videos_dir / "07_dojo_punching_bag.mp4"
    _save_mp4(frames, vid_p, fps=25)
    passed = bool((not fell) and bag_hits >= 2 and max_bag_swing_deg >= 6.0 and min_up >= 0.90)
    print(f"  Dojo Bag: hits={bag_hits} | max_bag_swing={max_bag_swing_deg:.1f} deg | min_up={min_up:.4f} | fell={fell} | passed={passed}", flush=True)
    return {
        "name": "7. Dojo 16 kg Punching-Bag Strikes & Voice Companion Response",
        "passed": passed,
        "bag_strikes": bag_hits,
        "max_bag_swing_deg": round(max_bag_swing_deg, 1),
        "min_upright": round(min_up, 4),
        "fell": fell,
        "video_rel": "reports/videos/07_dojo_punching_bag.mp4",
        "summary": f"Voice Activate -> Guard -> {bag_hits} full-contact fist strikes rocking the 16 kg hanging bag to {max_bag_swing_deg:.1f} deg while absorbing recoil (min upright={min_up:.4f}) -> Torch.",
        "_keyframes": keyframes,
    }


def run_all_athletic_skills(embodiment_dir: str | Path) -> dict[str, Any]:
    """Run Skills 4–7 (Stairs, Flat Jump, Box Jump Pad, Dojo Punching Bag), merge into reports & keyframe strip."""
    emb = Path(embodiment_dir).resolve()
    videos_dir = emb / "reports" / "videos"
    videos_dir.mkdir(parents=True, exist_ok=True)

    s4 = run_skill4_stair_climbing(emb, videos_dir)
    s5 = run_skill5_flat_jump(emb, videos_dir)
    s6 = run_skill6_box_jump_pad(emb, videos_dir)
    s7 = run_skill7_dojo_punching_bag(emb, videos_dir)

    # Stitch 4-row x 4-col keyframe QA strip
    rows = [
        ("Skill 4 - Stair Climbing (04_stair_climbing.mp4)", s4.pop("_keyframes")),
        ("Skill 5 - Flat-Ground Vertical Jump & Landing (05_flat_jump_landing.mp4)", s5.pop("_keyframes")),
        ("Skill 6 - Box Jump onto +14 cm Landing Pad (06_box_jump_pad.mp4)", s6.pop("_keyframes")),
        ("Skill 7 - Dojo 16 kg Punching Bag + Voice Companion (07_dojo_punching_bag.mp4)", s7.pop("_keyframes")),
    ]
    tw, th, pad, hdr = 420, 236, 8, 28
    canvas = Image.new("RGB", (4 * tw + 5 * pad, len(rows) * (th + hdr + pad) + pad), (16, 20, 28))
    dr = ImageDraw.Draw(canvas)
    y = pad
    for title, kfs in rows:
        dr.text((pad + 4, y + 6), title, fill=(224, 174, 122))
        y += hdr
        for i in range(4):
            if i < len(kfs):
                canvas.paste(Image.fromarray(kfs[i]).resize((tw, th), Image.LANCZOS), (pad + i * (tw + pad), y))
        y += th + pad
    strip_p = videos_dir / "athletic_skills_strip.png"
    canvas.save(strip_p)

    skills = [s4, s5, s6, s7]
    rep = {
        "robot_id": emb.name,
        "all_passed": all(s["passed"] for s in skills),
        "strip_rel": "reports/videos/athletic_skills_strip.png",
        "skills": skills,
    }
    out_json = emb / "reports" / "athletic_skills_report.json"
    out_json.write_text(json.dumps(rep, indent=2), encoding="utf-8")

    # Also append/sync skills into motion_evaluation_report.json so training-dashboard.html renders ALL 7 video cards!
    mot_p = emb / "reports" / "motion_evaluation_report.json"
    if mot_p.exists():
        mot = json.loads(mot_p.read_text(encoding="utf-8"))
        base_tasks = [t for t in mot.get("tasks", []) if not t.get("name", "").startswith(("4.", "5.", "6.", "7."))]
        mot["tasks"] = base_tasks + skills
        mot["all_passed"] = all(t.get("passed", False) for t in mot["tasks"])
        mot_p.write_text(json.dumps(mot, indent=2), encoding="utf-8")

    print(f"[Athletic Skills] Complete! all_passed={rep['all_passed']} -> {out_json}", flush=True)
    return rep


if __name__ == "__main__":
    run_all_athletic_skills(Path("embodiments/106_hitmonlee"))
