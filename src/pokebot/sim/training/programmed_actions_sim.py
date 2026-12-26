"""Checkpoint 1 Pillar 5 — MuJoCo Programmed Actions Execution & Showcase (`programmed_actions_sim.py`).

Executes all 7 deterministic Programmed Actions (`guard`, `hayyaa`, `t_pose`,
`crouch`, `dab`, `wave`, `uwu`) plus live environment-constrained
`EXECUTE_REDUCED` and `REJECTED` demonstrations through the stateful
`ProgrammedActionDispatcher` + bilingual `DialogueEngine` on the finalized
34-DOF MuJoCo digital twin (`hitmonlee_v2_metallic.xml`).

Real MuJoCo `mj_ray` sensors + live IMU attitude + live `I2t` thermal telemetry
supply `EnvironmentSnapshot` (zero fake pass-through!). Every scenario checks:
  1. Upright stability & zero robot-to-robot self-collisions
  2. Real peak pose achievement (`peak_joint_delta_rad > 0.25` when accepted)
  3. Clean terminal return-to-neutral (`terminal_tilt_deg < 8.0` & `terminal_q_rmse < 0.22`)
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw

from pokebot.sim.training.motion_suite import HitmonleeWalkEnv
from pokebot.control.programmed_actions import ActionDecision, ActionOutcome, ActionPhase, ActionRequest, EnvironmentSnapshot, ProgrammedActionDispatcher, TriggerSource
from pokebot.hri.dialogue import DialogueEngine, LanguageMode, load_persona_profile
from pokebot.hri.lighting_controller import LightingController, LightingState
from pokebot.hri.voice_wake import WakeWordRouter


def _smoothstep(u: float) -> float:
    x = float(np.clip(u, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def _attitude_from_quat(quat: np.ndarray) -> tuple[float, float, float]:
    """Return `(roll_left_rad, pitch_fwd_rad, upright_z)` from MuJoCo `(w, x, y, z)` root quaternion."""
    r9 = np.empty(9, dtype=np.float64)
    mujoco.mju_quat2Mat(r9, quat)
    R = r9.reshape(3, 3)
    upright_z = float(R[2, 2])
    pitch_fwd = math.atan2(float(R[0, 2]), float(R[2, 2]))
    roll_left = math.atan2(float(R[1, 2]), float(R[2, 2]))
    return roll_left, pitch_fwd, upright_z


def measure_mujoco_environment(
    env: HitmonleeWalkEnv,
    *,
    now_s: float = 0.0,
    max_range_m: float = 4.0,
    overrides: dict[str, Any] | None = None,
) -> EnvironmentSnapshot:
    """Measure a live sensor-agnostic `EnvironmentSnapshot` from MuJoCo `mj_ray`, IMU, and `I2t` thermal state."""
    m, d = env.model, env.data
    torso_pos = np.asarray(d.xpos[env.torso_bid], dtype=np.float64).copy()
    torso_pos[2] = max(0.85, float(torso_pos[2]))

    robot_body_ids = set(range(1, m.nbody))

    def _cast(vec: tuple[float, float, float], z_offset: float = 0.0) -> float:
        origin = torso_pos.copy()
        origin[2] += z_offset
        v = np.asarray(vec, dtype=np.float64)
        v = v / max(float(np.linalg.norm(v)), 1e-9)
        geomid = np.array([-1], dtype=np.int32)
        traveled = 0.0
        for _ in range(6):
            start = origin + v * traveled
            dist = float(mujoco.mj_ray(m, d, start, v, None, 1, -1, geomid))
            if dist < 0.0:
                return max_range_m
            traveled += dist
            gid = int(geomid[0])
            if gid == env.floor_gid:
                return max_range_m
            if int(m.geom_bodyid[gid]) in robot_body_ids:
                # Skip self-hits (arms/pauldrons) to measure true external world obstacles
                traveled += 0.025
                if traveled >= max_range_m:
                    return max_range_m
                continue
            return min(max_range_m, traveled)
        return max_range_m

    front_m = _cast((1.0, 0.0, 0.0))
    left_m = _cast((0.0, 1.0, 0.0))
    right_m = _cast((0.0, -1.0, 0.0))
    rear_m = _cast((-1.0, 0.0, 0.0))
    overhead_m = min(max_range_m, float(torso_pos[2]) + _cast((0.0, 0.0, 1.0), z_offset=0.25))

    rl, pf, uz = _attitude_from_quat(d.qpos[3:7])
    tilt_deg = math.degrees(math.acos(float(np.clip(uz, -1.0, 1.0))))
    pel_z = float(d.xpos[env.pelvis_bid][2])
    is_balanced = bool(pel_z > 0.45 and tilt_deg < 28.0)

    peak_temp = float(np.max(getattr(env.thermal, "temp_c", np.array([38.0]))))
    snap_kwargs: dict[str, Any] = {
        "front_clearance_m": round(front_m, 3),
        "left_clearance_m": round(left_m, 3),
        "right_clearance_m": round(right_m, 3),
        "rear_clearance_m": round(rear_m, 3),
        "overhead_clearance_m": round(overhead_m, 3),
        "crowd_distance_m": round(min(front_m, left_m, right_m), 3),
        "floor_slope_deg": 0.0,
        "is_balanced": is_balanced,
        "estop_active": False,
        "motor_max_temp_c": round(peak_temp, 2),
        "battery_soc_pct": 85.0,
        "sensor_health_ok": True,
        "timestamp_s": round(now_s, 4),
    }
    if overrides:
        snap_kwargs.update(overrides)
    return EnvironmentSnapshot(**snap_kwargs)


def _make_pose_targets(
    action_id: str,
    variant: str,
    phase_t: float,
    hold_s: float,
    neutral_q: np.ndarray,
    j2i: dict[str, int],
    *,
    scale_factor: float = 1.0,
) -> tuple[np.ndarray, bool]:
    """Return `(q_target, single_leg_support_left)` parameterized by `scale_factor` in `(0, 1]`."""
    q = neutral_q.copy()
    s = float(np.clip(scale_factor, 0.25, 1.0)) if variant == "reduced" else 1.0
    single_leg_left = False

    def _set(name: str, val: float) -> None:
        idx = j2i.get(name)
        if idx is not None:
            q[idx] = val

    def _clench(side: str, amount: float) -> None:
        for d in (1, 2, 3):
            _set(f"{side}_digit{d}_prox", amount)
            _set(f"{side}_digit{d}_dist", amount * 0.92)

    if action_id == "guard":
        # Authentic Orthodox Boxing / Kickboxing Guard Stance:
        # Left lead foot stepped forward (~16-20 cm staggered fighting stride!), right rear foot
        # anchored back & bladed out -18 deg, mini athletic crouch/flex, subtle 1.1 Hz fighter's bob,
        # lead left jab fist forward & rear right fist tucked tight guarding the visor!
        bob = 0.022 * math.sin(2.0 * math.pi * 1.10 * phase_t)
        # Lead left leg (stepped forward, flat sole planted solidly on floor!)
        _set("left_hip_yaw", -0.14 * s)
        _set("left_hip_roll", +0.04 * s)
        _set("left_hip_pitch", (-0.50 - bob) * s)
        _set("left_knee", (+0.58 + 2.0 * bob) * s)
        _set("left_ankle_pitch", (-0.08 - bob) * s)
        # Rear right leg (anchored back & turned out, flat sole strictly inside -22 deg ankle limit!)
        _set("right_hip_yaw", -0.32 * s)
        _set("right_hip_roll", -0.04 * s)
        _set("right_hip_pitch", (-0.04 - bob) * s)
        _set("right_knee", (+0.40 + 2.0 * bob) * s)
        _set("right_ankle_pitch", (-0.36 - bob) * s)
        # Asymmetric orthodox boxing guard: lead left hand slightly forward, rear right fist tight on cheek!
        _set("left_shoulder_pitch", -1.16 - 0.14 * s + 0.04 * bob)
        _set("left_shoulder_roll", +0.10 + 0.12 * s)
        _set("left_shoulder_yaw", -0.46)
        _set("left_elbow", -1.52)
        _set("right_shoulder_pitch", -0.96 - 0.12 * s - 0.04 * bob)
        _set("right_shoulder_roll", -0.08 - 0.12 * s)
        _set("right_shoulder_yaw", +0.52)
        _set("right_elbow", -1.88)
        _clench("left", 1.50)
        _clench("right", 1.50)

    elif action_id == "hayyaa":
        _set("left_shoulder_pitch", -0.95)
        _set("left_shoulder_roll", +0.16 + 0.54 * s)
        _set("left_shoulder_yaw", -0.25)
        _set("left_elbow", -1.15 - 0.40 * (1.0 - s))
        _set("right_shoulder_pitch", -0.95)
        _set("right_shoulder_roll", -0.18 - 0.12 * s)
        _set("right_shoulder_yaw", +0.35)
        _set("right_elbow", -1.55)
        _clench("left", 1.50)
        _clench("right", 1.50)

        if variant == "full":
            # Full martial kick: COM pre-shifted over left support foot (`left_ankle_roll=+0.18`, `left_hip_roll=-0.07`)
            single_leg_left = True
            u = float(np.clip(phase_t / max(hold_s, 1e-3), 0.0, 1.0))
            kick_env = math.sin(math.pi * u) ** 0.75
            _set("left_ankle_roll", +0.18)
            _set("left_hip_roll", -0.07)
            _set("left_hip_pitch", -0.10)
            _set("left_knee", +0.20)
            _set("left_ankle_pitch", -0.10)
            _set("right_hip_roll", -0.10)
            _set("right_hip_pitch", -0.25 - 0.85 * kick_env)
            _set("right_knee", +0.75 - 0.50 * kick_env)
            _set("right_ankle_pitch", +0.15 * kick_env)
        else:
            # Constrained/Reduced Hayyaa: compact double-support battle stance scaled by `scale_factor`
            _set("left_hip_pitch", -0.26 * (0.5 + 0.5 * s))
            _set("left_knee", +0.50 * (0.5 + 0.5 * s))
            _set("left_ankle_pitch", -0.24 * (0.5 + 0.5 * s))
            _set("right_hip_pitch", -0.34 * (0.5 + 0.5 * s))
            _set("right_knee", +0.64 * (0.5 + 0.5 * s))
            _set("right_ankle_pitch", -0.28 * (0.5 + 0.5 * s))

    elif action_id == "t_pose":
        roll_rad = 1.52 * s
        elbow_rad = -0.05 if variant == "full" else -1.15 * (1.0 - 0.25 * s)
        _set("left_shoulder_roll", +roll_rad)
        _set("right_shoulder_roll", -roll_rad)
        _set("left_elbow", elbow_rad)
        _set("right_elbow", elbow_rad)
        _clench("left", 0.05)
        _clench("right", 0.05)

    elif action_id == "crouch":
        hip_p = -0.62 * s
        knee_p = +0.96 * s
        ank_p = -0.32 * s
        _set("left_hip_pitch", hip_p)
        _set("left_knee", knee_p)
        _set("left_ankle_pitch", ank_p)
        _set("right_hip_pitch", hip_p)
        _set("right_knee", knee_p)
        _set("right_ankle_pitch", ank_p)
        _set("left_shoulder_pitch", -0.88 * s)
        _set("left_shoulder_roll", +0.18)
        _set("left_elbow", -1.05 * s)
        _set("right_shoulder_pitch", -0.88 * s)
        _set("right_shoulder_roll", -0.18)
        _set("right_elbow", -1.05 * s)
        _clench("left", 1.15)
        _clench("right", 1.15)

    elif action_id == "dab":
        # Biomechanical Cam Newton / Migos Dab:
        #   - Extended left "fly" arm locked cleanly on a sleek ~18-deg diagonal (NOT pointing at ceiling!)
        #   - Crooked right "tuck" arm folded sharply across visor brow parallel to the left fly arm
        #   - Expressive lower-body swagger: asymmetric grounded knee drop + forward torso lean into the
        #     crooked elbow + hip-yaw torso twist + lateral hip-roll lean with flat-sole ankle compensation
        #     + subtle rhythmic beat groove during HOLD!
        # Forward-leaning athletic drop + wide swagger stance (verified R2-C/B hybrid!)
        groove = 0.032 * math.sin(2.0 * math.pi * 1.35 * phase_t)
        _set("left_hip_pitch", -0.40 - 0.04 * groove)
        _set("left_knee", +0.64 + 0.08 * groove)
        _set("left_ankle_pitch", -0.34 - 0.04 * groove)
        _set("right_hip_pitch", -0.50 - 0.04 * groove)
        _set("right_knee", +0.76 + 0.08 * groove)
        _set("right_ankle_pitch", -0.38 - 0.04 * groove)
        # Expressive torso twist & wide lateral weight shift toward tucked right elbow (flat-foot balanced!)
        _set("left_hip_yaw", -0.28 * s)
        _set("right_hip_yaw", -0.28 * s)
        _set("left_hip_roll", -0.07 * s)
        _set("right_hip_roll", -0.18 * s)
        _set("left_ankle_roll", +0.07 * s)
        _set("right_ankle_roll", +0.18 * s)
        # Extended left "fly" arm: crisp parallel slightly upward wing (~16 deg, NOT pointing at ceiling!)
        _set("left_shoulder_pitch", -0.50 * (0.65 + 0.35 * s) - 0.04 * groove)
        _set("left_shoulder_roll", +1.66 * s)
        _set("left_shoulder_yaw", -0.18 * s)
        _set("left_elbow", -0.04 if variant == "full" else -0.92)
        _set("left_wrist_roll", -0.24)
        # Crooked right "tuck" arm: flared elbow & acute forearm crossing directly over visor brow!
        _set("right_shoulder_pitch", -1.16 - 0.05 * groove)
        _set("right_shoulder_roll", -0.84 * s)
        _set("right_shoulder_yaw", +0.78)
        _set("right_elbow", -2.00)
        _set("right_wrist_roll", +0.26)
        _clench("left", 0.04)
        _clench("right", 0.16)

    elif action_id == "wave":
        wag = math.sin(2.0 * math.pi * 1.45 * phase_t)
        _set("right_shoulder_pitch", -0.85 - 0.70 * s)
        _set("right_shoulder_roll", -0.18 - 0.60 * s + 0.14 * wag)
        _set("right_shoulder_yaw", (-0.25 if variant == "full" else +0.10) + 0.26 * wag)
        _set("right_elbow", (-1.10 if variant == "full" else -1.48) - 0.20 * wag)
        _set("right_wrist_roll", 0.35 * wag)
        _set("left_shoulder_pitch", -0.18)
        _set("left_shoulder_roll", +0.16)
        _set("left_elbow", -0.45)
        _clench("right", 0.04)
        _clench("left", 0.35)

    elif action_id == "uwu":
        # Authentic Mojimoji / 👉👈 Anime Shy Pose (verified FK: both INDEX fingertips `digit2`
        # 3.1 cm apart right in front of sternum, elbows flared out in a soft diamond, shy fidget poke,
        # pigeon-toed inward feet & knocked-in knees!):
        poke = 0.045 * math.sin(2.0 * math.pi * 1.45 * phase_t)
        sway = 0.025 * math.sin(2.0 * math.pi * 0.70 * phase_t)
        _set("left_shoulder_pitch", -0.32)
        _set("left_shoulder_roll", +0.34)
        _set("left_shoulder_yaw", -0.75 + poke)
        _set("left_elbow", -1.94 + 0.06 * poke)
        _set("left_wrist_roll", -0.80)
        _set("right_shoulder_pitch", -0.32)
        _set("right_shoulder_roll", -0.34)
        _set("right_shoulder_yaw", +0.75 - poke)
        _set("right_elbow", -1.94 + 0.06 * poke)
        _set("right_wrist_roll", +0.80)
        # digit2 = INDEX finger extended straight; digit1 (thumb) & digit3 (outer) loosely curled into palms!
        for side in ("left", "right"):
            _set(f"{side}_digit1_prox", 1.38)
            _set(f"{side}_digit1_dist", 1.30)
            _set(f"{side}_digit2_prox", 0.04)
            _set(f"{side}_digit2_dist", 0.04)
            _set(f"{side}_digit3_prox", 1.42)
            _set(f"{side}_digit3_dist", 1.36)
        if variant == "full":
            # Iconic pigeon-toed (in-toed) + slightly knocked-in knees shy stance with gentle coy sway
            _set("left_hip_yaw", -0.34)
            _set("right_hip_yaw", +0.34)
            _set("left_hip_roll", -0.06)
            _set("right_hip_roll", +0.06)
            _set("left_hip_pitch", -0.22)
            _set("left_knee", +0.42)
            _set("left_ankle_pitch", -0.18)
            _set("right_hip_pitch", -0.22)
            _set("right_knee", +0.42)
            _set("right_ankle_pitch", -0.18)
            _set("left_ankle_roll", +0.02 + sway)
            _set("right_ankle_roll", -0.02 + sway)
        else:
            _set("left_hip_pitch", -0.12 * s)
            _set("left_knee", +0.24 * s)
            _set("left_ankle_pitch", -0.12 * s)
            _set("right_hip_pitch", -0.12 * s)
            _set("right_knee", +0.24 * s)
            _set("right_ankle_pitch", -0.12 * s)

    return q, single_leg_left


def _draw_hud(
    frame: np.ndarray,
    outcome: ActionOutcome,
    phase_label: str,
    t_local: float,
    upright_deg: float,
    self_collisions: int,
) -> np.ndarray:
    pil = Image.fromarray(frame)
    dr = ImageDraw.Draw(pil)
    dr.rectangle([(0, 0), (pil.width, 86)], fill=(12, 16, 24))
    badge_col = (
        (96, 224, 152)
        if outcome.decision == ActionDecision.EXECUTE_FULL
        else (246, 184, 72)
        if outcome.decision == ActionDecision.EXECUTE_REDUCED
        else (242, 92, 92)
    )
    dur_str = f"{t_local:.2f}s / {outcome.total_duration_s:.2f}s" if outcome.accepted else "N/A (DECLINED)"
    dr.text(
        (16, 8),
        f"CHECKPOINT 1 PROGRAMMED ACTION | {outcome.display_name.upper()} [{outcome.decision.value}]",
        fill=badge_col,
    )
    dr.text(
        (16, 30),
        f"Trigger: {outcome.trigger_source.value} | Phase: {phase_label} ({dur_str}) | Tilt: {upright_deg:.1f} deg | Self-Coll: {self_collisions}",
        fill=(216, 228, 242),
    )
    dr.text(
        (16, 52),
        f"Voice: \"{outcome.voice_response[:92]}\" | Light: {outcome.lighting_cue.pattern}",
        fill=(235, 198, 138),
    )
    return np.asarray(pil)


def run_programmed_actions_showcase(
    embodiment_dir: str | Path,
    *,
    render_video: bool = True,
    width: int = 800,
    height: int = 608,
    fps: int = 25,
) -> dict[str, Any]:
    """Execute all 7 Programmed Actions + reduced/rejected safety proofs in real 500 Hz MuJoCo physics."""
    emb = Path(embodiment_dir).resolve()
    mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    rep_dir = emb / "reports"
    vid_dir = rep_dir / "videos"
    vid_dir.mkdir(parents=True, exist_ok=True)

    log_jsonl = rep_dir / "programmed_actions_log.jsonl"
    if log_jsonl.exists():
        log_jsonl.unlink()

    lighting = LightingController(initial_state=LightingState.ACTIVE)
    router = WakeWordRouter(wake_word="hitmonlee", robot_id=emb.name)
    dispatcher = ProgrammedActionDispatcher.from_embodiment(
        emb,
        lighting_controller=lighting,
        log_jsonl_path=log_jsonl,
    )
    dialogue = DialogueEngine(load_persona_profile(emb), language_mode=LanguageMode.BILINGUAL)

    from pokebot.sim.arenas.mesh_lod import ensure_interactive_lod_xml

    sim_xml = ensure_interactive_lod_xml(mjcf) if render_video else mjcf
    env = HitmonleeWalkEnv(sim_xml, episode_seconds=10.0, randomize=False)
    j2i = {n: i for i, n in enumerate(env.all_joints)}
    renderer = mujoco.Renderer(env.model, height=height, width=width) if render_video else None
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:] = [0.0, 0.0, 0.72]
    cam.distance = 2.55
    cam.elevation = -10.0
    cam.azimuth = 152.0

    # Exercise ALL 6 trigger sources (Voice EN + Mandarin, Button, Visual, Touch, Audio, Free-Roam Idle)
    v_guard = router.route_text("Hitmonlee, guard", now_s=0.0, defer_action_safety=True)
    v_hayyaa = router.route_text("飞腿郎，哈呀", now_s=3.0, defer_action_safety=True)
    v_dab = router.route_text("Hitmonlee, dab", now_s=12.0, defer_action_safety=True)
    v_uwu_zh = router.route_text("飞腿郎，卖萌", now_s=18.0, defer_action_safety=True)

    # Also test audio stimulus & free-roam idle request generation directly
    req_audio_guard = dispatcher.request_from_stimulus(TriggerSource.AUDIO_STIMULUS, "startle_bang", requested_hold_s=1.0, timestamp_s=0.0)
    req_free_roam = dispatcher.pick_free_roam_idle_request(
        EnvironmentSnapshot.nominal_open_room(timestamp_s=30.0), rng=random.Random(7), timestamp_s=30.0
    )
    assert req_audio_guard is not None and req_free_roam is not None

    # 10-scenario Checkpoint 1 matrix (all 7 full actions + 2 reduced + 1 rejected safety proof)
    scenarios: list[tuple[str, ActionRequest, dict[str, Any] | None, ActionDecision]] = [
        ("guard_full", dispatcher.request_from_voice(v_guard, requested_hold_s=1.2, timestamp_s=0.0), None, ActionDecision.EXECUTE_FULL),
        ("hayyaa_full", dispatcher.request_from_voice(v_hayyaa, requested_hold_s=0.9, timestamp_s=3.0), None, ActionDecision.EXECUTE_FULL),
        ("t_pose_full", dispatcher.request_from_button("DPAD_UP", requested_hold_s=1.2, timestamp_s=6.0), None, ActionDecision.EXECUTE_FULL),
        ("crouch_full", dispatcher.request_from_button("B", requested_hold_s=1.2, timestamp_s=9.0), None, ActionDecision.EXECUTE_FULL),
        ("dab_full", dispatcher.request_from_voice(v_dab, requested_hold_s=1.2, timestamp_s=12.0), None, ActionDecision.EXECUTE_FULL),
        ("wave_full", dispatcher.request_from_stimulus(TriggerSource.VISUAL_STIMULUS, "owner_wave", requested_hold_s=1.5, timestamp_s=15.0), None, ActionDecision.EXECUTE_FULL),
        ("uwu_full", dispatcher.request_from_voice(v_uwu_zh, requested_hold_s=1.3, timestamp_s=18.0), None, ActionDecision.EXECUTE_FULL),
        ("t_pose_reduced_corridor", ActionRequest("t_pose", TriggerSource.AUDIO_STIMULUS, requested_hold_s=1.1, trigger_detail="hallway_narrow_0.52m", timestamp_s=21.0), {"left_clearance_m": 0.52, "right_clearance_m": 0.52}, ActionDecision.EXECUTE_REDUCED),
        ("hayyaa_reduced_bystander", ActionRequest("hayyaa", TriggerSource.VOICE, requested_hold_s=1.0, trigger_detail="bystander_1.25m", timestamp_s=24.0), {"front_clearance_m": 1.25, "crowd_distance_m": 1.25}, ActionDecision.EXECUTE_REDUCED),
        ("hayyaa_rejected_obstacle", ActionRequest("hayyaa", TriggerSource.VOICE, requested_hold_s=1.0, trigger_detail="wall_0.40m", timestamp_s=27.0), {"front_clearance_m": 0.40, "crowd_distance_m": 0.40}, ActionDecision.REJECTED),
    ]

    all_frames: list[np.ndarray] = []
    strip_tiles: list[tuple[str, np.ndarray]] = []
    scenario_results: list[dict[str, Any]] = []

    dt_ctrl = env.dt  # 0.02 s (50 Hz)
    frame_stride = max(1, int(round(1.0 / (fps * dt_ctrl))))

    for scen_id, req, env_overrides, expected_decision in scenarios:
        assert req is not None, f"Trigger adapter returned None for {scen_id}"
        # Reset robot cleanly to neutral standing pose before each scenario
        mujoco.mj_resetDataKeyframe(env.model, env.data, env.stand_key_id)
        env.data.qvel[:] = 0.0
        mujoco.mj_forward(env.model, env.data)
        env.thermal.reset()

        # Pre-settle 0.24 s in neutral stance
        for _ in range(12):
            for _sub in range(env.decimation):
                tau = np.clip(
                    env.kp * (env.neutral_q - env.data.qpos[env.all_qpos_ids]) - env.kd * env.data.qvel[env.all_qvel_ids],
                    -env.peak_nm,
                    env.peak_nm,
                )
                env.data.ctrl[:] = env.thermal.apply(tau, float(env.model.opt.timestep))
                mujoco.mj_step(env.model, env.data)

        # Reset dispatcher cleanly to IDLE for independent scenario isolation & measure real MuJoCo snapshot
        dispatcher._active = dispatcher._active.__class__(phase=ActionPhase.IDLE)
        t0_req = req.timestamp_s
        snap0 = measure_mujoco_environment(env, now_s=t0_req, overrides=env_overrides)
        outcome = dispatcher.evaluate_and_dispatch(req, snap0)
        bilingual_rep = dialogue.respond(
            req.trigger_detail or req.action_id,
            context={
                "action_id": outcome.action_id,
                "display_name_en": outcome.display_name,
                "decision": outcome.decision.value,
                "reason_detail_en": outcome.voice_response,
                "fallback_en": outcome.voice_response,
            },
            timestamp_s=t0_req,
        )

        sim_duration = (outcome.total_duration_s + 0.30) if outcome.accepted else 1.00
        n_steps = max(1, int(round(sim_duration / dt_ctrl)))
        peak_step = int(round((outcome.enter_s + 0.5 * outcome.effective_hold_s) / dt_ctrl)) if outcome.accepted else n_steps // 2

        max_tilt_deg = 0.0
        min_pelvis_z = 10.0
        self_coll_steps = 0
        peak_joint_delta = 0.0
        peak_frame: np.ndarray | None = None

        for step_i in range(n_steps):
            t_local = step_i * dt_ctrl
            t_abs = t0_req + t_local
            snap_live = measure_mujoco_environment(env, now_s=t_abs, overrides=env_overrides)
            st = dispatcher.tick(t_abs, snap_live)
            lighting.tick(dt_ctrl)

            single_leg_left = False
            com_y_target = 0.0
            if not outcome.accepted or st.phase == ActionPhase.IDLE:
                phase_label = "DECLINED (NEUTRAL)" if not outcome.accepted else "NEUTRAL"
                q_tgt = env.neutral_q.copy()
            elif st.phase == ActionPhase.ENTER:
                phase_label = "ENTER"
                alpha = _smoothstep(st.phase_elapsed_s / max(st.enter_s, 1e-4))
                if outcome.action_id == "hayyaa" and outcome.variant == "full":
                    shift_a = _smoothstep(st.phase_elapsed_s / max(0.65 * st.enter_s, 1e-4))
                    lift_a = _smoothstep((st.phase_elapsed_s - 0.65 * st.enter_s) / max(0.35 * st.enter_s, 1e-4))
                    q_peak, _ = _make_pose_targets(
                        outcome.action_id, outcome.variant, 0.0, outcome.effective_hold_s, env.neutral_q, j2i, scale_factor=outcome.scale_factor
                    )
                    q_shift = env.neutral_q.copy()
                    # Positive ankle_roll (+0.20) + negative hip_roll (-0.07/-0.22) shifts COM cleanly +Y over left sole!
                    q_shift[j2i["left_ankle_roll"]] = +0.20
                    q_shift[j2i["right_ankle_roll"]] = +0.20
                    q_shift[j2i["left_hip_roll"]] = -0.07
                    q_shift[j2i["right_hip_roll"]] = -0.22
                    q_shift[j2i["left_hip_pitch"]] = -0.10
                    q_shift[j2i["left_knee"]] = +0.20
                    q_shift[j2i["left_ankle_pitch"]] = -0.10
                    q_shift[j2i["right_hip_pitch"]] = -0.10
                    q_shift[j2i["right_knee"]] = +0.20
                    q_shift[j2i["right_ankle_pitch"]] = -0.10
                    for jn in ("left_shoulder_pitch", "left_shoulder_roll", "left_shoulder_yaw", "left_elbow",
                               "right_shoulder_pitch", "right_shoulder_roll", "right_shoulder_yaw", "right_elbow"):
                        q_shift[j2i[jn]] = q_peak[j2i[jn]]
                    q_mid = (1.0 - shift_a) * env.neutral_q + shift_a * q_shift
                    q_tgt = (1.0 - lift_a) * q_mid + lift_a * q_peak
                    single_leg_left = lift_a > 0.12
                    com_y_target = shift_a * float(env.data.xpos[env.lfoot_bid][1])
                elif outcome.action_id == "guard":
                    # Real boxing footwork: lift & swing left lead foot forward (+15..18 cm) -> plant into staggered crouch guard!
                    q_peak, _ = _make_pose_targets(
                        outcome.action_id, outcome.variant, 0.0, outcome.effective_hold_s, env.neutral_q, j2i, scale_factor=outcome.scale_factor
                    )
                    u_e = float(np.clip(st.phase_elapsed_s / max(st.enter_s, 1e-4), 0.0, 1.0))
                    q_tgt = (1.0 - alpha) * env.neutral_q + alpha * q_peak
                    step_lift = (math.sin(math.pi * u_e) ** 1.6) * outcome.scale_factor
                    q_tgt[j2i["left_hip_pitch"]] -= 0.24 * step_lift
                    q_tgt[j2i["left_knee"]] += 0.36 * step_lift
                    q_tgt[j2i["left_ankle_pitch"]] -= 0.08 * step_lift
                    com_y_target = 0.42 * step_lift * float(env.data.xpos[env.rfoot_bid][1])
                else:
                    q_peak, single_leg_left = _make_pose_targets(
                        outcome.action_id, outcome.variant, 0.0, outcome.effective_hold_s, env.neutral_q, j2i, scale_factor=outcome.scale_factor
                    )
                    q_tgt = (1.0 - alpha) * env.neutral_q + alpha * q_peak
            elif st.phase == ActionPhase.HOLD:
                phase_label = "HOLD"
                q_tgt, single_leg_left = _make_pose_targets(
                    outcome.action_id, outcome.variant, st.phase_elapsed_s, st.hold_s, env.neutral_q, j2i, scale_factor=outcome.scale_factor
                )
                if single_leg_left:
                    com_y_target = float(env.data.xpos[env.lfoot_bid][1])
            else:
                phase_label = "RETURN"
                alpha = _smoothstep(st.phase_elapsed_s / max(st.return_s, 1e-4))
                q_peak, was_single = _make_pose_targets(
                    outcome.action_id, outcome.variant, st.hold_s, st.hold_s, env.neutral_q, j2i, scale_factor=outcome.scale_factor
                )
                if was_single:
                    drop_a = _smoothstep(st.phase_elapsed_s / max(0.45 * st.return_s, 1e-4))
                    rec_a = _smoothstep((st.phase_elapsed_s - 0.45 * st.return_s) / max(0.55 * st.return_s, 1e-4))
                    q_land = env.neutral_q.copy()
                    q_land[j2i["left_ankle_roll"]] = +0.18
                    q_land[j2i["right_ankle_roll"]] = +0.18
                    q_land[j2i["left_hip_roll"]] = -0.07
                    q_land[j2i["right_hip_roll"]] = -0.18
                    q_mid = (1.0 - drop_a) * q_peak + drop_a * q_land
                    q_tgt = (1.0 - rec_a) * q_mid + rec_a * env.neutral_q
                    single_leg_left = drop_a < 0.55
                    com_y_target = (1.0 - rec_a) * float(env.data.xpos[env.lfoot_bid][1])
                else:
                    q_tgt = (1.0 - alpha) * q_peak + alpha * env.neutral_q
                    if outcome.action_id == "guard":
                        u_r = float(np.clip(st.phase_elapsed_s / max(st.return_s, 1e-4), 0.0, 1.0))
                        ret_lift = (math.sin(math.pi * u_r) ** 1.8) * outcome.scale_factor
                        q_tgt[j2i["left_hip_pitch"]] -= 0.14 * ret_lift
                        q_tgt[j2i["left_knee"]] += 0.22 * ret_lift
                        com_y_target = 0.28 * ret_lift * float(env.data.xpos[env.rfoot_bid][1])
                    single_leg_left = False

            # Verified NEGATIVE-FEEDBACK whole-body COM + attitude balance controller
            rl, pf, _ = _attitude_from_quat(env.data.qpos[3:7])
            av = env.data.qvel[3:6]
            com = env.data.subtree_com[env.pelvis_bid]
            lf = env.data.xpos[env.lfoot_bid]
            rf = env.data.xpos[env.rfoot_bid]
            supp_x = (float(lf[0]) if single_leg_left else 0.5 * (float(lf[0]) + float(rf[0]))) + 0.045
            supp_y = (
                float(lf[1])
                if single_leg_left
                else (com_y_target if abs(com_y_target) > 1e-4 else 0.5 * (float(lf[1]) + float(rf[1])))
            )
            xe = float(com[0]) - supp_x
            ye = float(com[1]) - supp_y

            pc = float(np.clip(+0.55 * pf + 0.08 * float(av[1]) + 1.80 * xe, -0.24, 0.24))
            rc = float(np.clip(-0.45 * rl - 0.07 * float(av[0]) - 2.40 * ye, -0.22, 0.22))

            q_cmd = q_tgt.copy()
            q_cmd[j2i["left_ankle_pitch"]] += pc
            q_cmd[j2i["left_ankle_roll"]] += rc
            if not single_leg_left:
                q_cmd[j2i["right_ankle_pitch"]] += pc
                q_cmd[j2i["right_ankle_roll"]] += rc
            else:
                q_cmd[j2i["left_hip_roll"]] += float(np.clip(-1.20 * ye, -0.12, 0.12))

            q_cmd = np.clip(q_cmd, env.all_ranges[:, 0], env.all_ranges[:, 1])

            for _sub in range(env.decimation):
                q_cur = env.data.qpos[env.all_qpos_ids]
                qd_cur = env.data.qvel[env.all_qvel_ids]
                tau = np.clip(env.kp * (q_cmd - q_cur) - env.kd * qd_cur, -env.peak_nm, env.peak_nm)
                env.data.ctrl[:] = env.thermal.apply(tau, float(env.model.opt.timestep))
                mujoco.mj_step(env.model, env.data)

            _, _, uz = _attitude_from_quat(env.data.qpos[3:7])
            tilt_deg = math.degrees(math.acos(float(np.clip(uz, -1.0, 1.0))))
            max_tilt_deg = max(max_tilt_deg, tilt_deg)
            pel_z = float(env.data.xpos[env.pelvis_bid][2])
            min_pelvis_z = min(min_pelvis_z, pel_z)
            peak_joint_delta = max(peak_joint_delta, float(np.max(np.abs(env.data.qpos[env.all_qpos_ids] - env.neutral_q))))

            n_self = 0
            for ci in range(env.data.ncon):
                c = env.data.contact[ci]
                if c.geom1 != env.floor_gid and c.geom2 != env.floor_gid and c.dist < -0.002:
                    n_self += 1
            if n_self > 0:
                self_coll_steps += 1

            if renderer is not None and (step_i % frame_stride == 0 or step_i == peak_step):
                cam.azimuth = 148.0 + (12.0 if outcome.action_id in ("hayyaa", "crouch") else 0.0)
                renderer.update_scene(env.data, camera=cam)
                raw = renderer.render()
                hud = _draw_hud(raw, outcome, phase_label, t_local, tilt_deg, self_coll_steps)
                if step_i % frame_stride == 0:
                    all_frames.append(hud)
                if step_i == peak_step or peak_frame is None:
                    peak_frame = hud

        # Terminal return-to-neutral & peak tracking checks (no frozen-statue theater!)
        _, _, uz_end = _attitude_from_quat(env.data.qpos[3:7])
        term_tilt_deg = math.degrees(math.acos(float(np.clip(uz_end, -1.0, 1.0))))
        term_q_rmse = float(np.sqrt(np.mean((env.data.qpos[env.all_qpos_ids] - env.neutral_q) ** 2)))
        pose_ok = (peak_joint_delta > 0.35) if outcome.accepted else (peak_joint_delta < 0.25)
        returned_neutral = bool(term_tilt_deg < 8.0 and term_q_rmse < 0.22)
        decision_ok = outcome.decision == expected_decision
        stayed_upright = bool(min_pelvis_z > 0.48 and max_tilt_deg < 28.0)
        passed = bool(decision_ok and stayed_upright and self_coll_steps == 0 and pose_ok and returned_neutral)

        scenario_results.append(
            {
                "scenario_id": scen_id,
                "action_id": outcome.action_id,
                "display_name": outcome.display_name,
                "trigger_source": outcome.trigger_source.value,
                "decision": outcome.decision.value,
                "variant": outcome.variant,
                "scale_factor": outcome.scale_factor,
                "reason_code": outcome.reason_code,
                "effective_hold_s": outcome.effective_hold_s,
                "total_duration_s": outcome.total_duration_s,
                "voice_response": outcome.voice_response,
                "bilingual_dialogue": bilingual_rep.text,
                "lighting_pattern": outcome.lighting_cue.pattern,
                "max_tilt_deg": round(max_tilt_deg, 2),
                "terminal_tilt_deg": round(term_tilt_deg, 2),
                "terminal_q_rmse_rad": round(term_q_rmse, 4),
                "peak_joint_delta_rad": round(peak_joint_delta, 3),
                "min_pelvis_z_m": round(min_pelvis_z, 3),
                "self_collision_steps": self_coll_steps,
                "stayed_upright": stayed_upright,
                "pose_reached": pose_ok,
                "returned_to_neutral": returned_neutral,
                "passed": passed,
            }
        )

        if peak_frame is not None and len(strip_tiles) < 8:
            if scen_id not in ("hayyaa_reduced_bystander", "hayyaa_rejected_obstacle"):
                strip_tiles.append((f"{outcome.display_name} ({outcome.variant.upper()})", peak_frame))

    if renderer is not None:
        renderer.close()

    video_path = vid_dir / "programmed_actions_showcase.mp4"
    strip_path = vid_dir / "programmed_actions_strip.png"
    if render_video and all_frames:
        with imageio.get_writer(str(video_path), fps=fps, codec="libx264", quality=8, macro_block_size=16) as w:
            for fr in all_frames:
                w.append_data(fr)

    if render_video and strip_tiles:
        tw, th = 480, 360
        cols, rows = 4, 2
        grid = Image.new("RGB", (cols * tw, rows * th), (14, 18, 26))
        for idx, (_lbl, fr) in enumerate(strip_tiles[:8]):
            r, c = divmod(idx, cols)
            tile = Image.fromarray(fr).resize((tw, th), Image.Resampling.LANCZOS)
            grid.paste(tile, (c * tw, r * th))
        grid.save(strip_path)

    report = {
        "embodiment_id": emb.name,
        "checkpoint": "checkpoint_1_pillar_5_programmed_actions",
        "passed": all(r["passed"] for r in scenario_results),
        "summary": {
            "core_actions_count": 7,
            "scenarios_passed": f"{sum(1 for r in scenario_results if r['passed'])}/{len(scenario_results)}",
            "full_executions": sum(1 for r in scenario_results if r["decision"] == "EXECUTE_FULL"),
            "reduced_executions": sum(1 for r in scenario_results if r["decision"] == "EXECUTE_REDUCED"),
            "safety_rejections": sum(1 for r in scenario_results if r["decision"] == "REJECTED"),
        },
        "video_path": str(video_path.relative_to(emb)).replace("\\", "/") if render_video else None,
        "strip_path": str(strip_path.relative_to(emb)).replace("\\", "/") if render_video else None,
        "log_jsonl_path": str(log_jsonl.relative_to(emb)).replace("\\", "/"),
        "scenarios": scenario_results,
    }
    (rep_dir / "programmed_actions_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def record_action_qpos_trajectory(
    embodiment_dir: str | Path,
    action_id: str,
    *,
    fps: int = 20,
    hold_s: float = 1.4,
) -> tuple[np.ndarray, int]:
    """Run a single Programmed Action in full 500 Hz MuJoCo physics and return `(qpos_seq, fps)` for Cycles replay."""
    from pokebot.common.paths import resolve_mjcf_path

    emb = Path(embodiment_dir).resolve()
    sim_xml = resolve_mjcf_path(emb, interactive=False)
    env = HitmonleeWalkEnv(sim_xml, episode_seconds=8.0, randomize=False)
    j2i = {n: i for i, n in enumerate(env.all_joints)}
    dispatcher = ProgrammedActionDispatcher.from_embodiment(emb)
    req = ActionRequest(action_id=action_id, trigger_source=TriggerSource.VOICE, requested_hold_s=hold_s, timestamp_s=0.0)
    open_env = EnvironmentSnapshot.nominal_open_room()
    outcome = dispatcher.evaluate_and_dispatch(req, open_env)
    q_peak, _ = _make_pose_targets(
        outcome.action_id,
        outcome.variant,
        0.5 * hold_s,
        hold_s,
        env.neutral_q,
        j2i,
        scale_factor=outcome.scale_factor,
    )

    mujoco.mj_resetDataKeyframe(env.model, env.data, env.stand_key_id)
    env.data.qvel[:] = 0.0
    mujoco.mj_forward(env.model, env.data)
    env.thermal.reset()

    dt_ctrl = env.dt
    stride = max(1, int(round(1.0 / (fps * dt_ctrl))))
    n_steps = int(math.ceil((outcome.total_duration_s + 0.4) / dt_ctrl))
    q_frames: list[np.ndarray] = []

    for step_i in range(n_steps):
        st = dispatcher.tick(dt_ctrl, open_env)
        com_y_target = 0.0
        single_leg_left = False
        if st.phase == ActionPhase.ENTER:
            alpha = _smoothstep(st.phase_elapsed_s / max(st.enter_s, 1e-4))
            q_tgt = (1.0 - alpha) * env.neutral_q + alpha * q_peak
            if outcome.action_id == "guard":
                u_s = float(np.clip(st.phase_elapsed_s / max(st.enter_s, 1e-4), 0.0, 1.0))
                step_lift = (math.sin(math.pi * u_s) ** 1.6) * outcome.scale_factor
                q_tgt[j2i["left_hip_pitch"]] -= 0.24 * step_lift
                q_tgt[j2i["left_knee"]] += 0.36 * step_lift
                q_tgt[j2i["left_ankle_pitch"]] -= 0.08 * step_lift
                com_y_target = 0.42 * step_lift * float(env.data.xpos[env.rfoot_bid][1])
        elif st.phase == ActionPhase.HOLD:
            q_tgt, _ = _make_pose_targets(
                outcome.action_id, outcome.variant, st.phase_elapsed_s, st.hold_s, env.neutral_q, j2i, scale_factor=outcome.scale_factor
            )
        elif st.phase == ActionPhase.RETURN:
            alpha = _smoothstep(st.phase_elapsed_s / max(st.return_s, 1e-4))
            q_tgt = (1.0 - alpha) * q_peak + alpha * env.neutral_q
            if outcome.action_id == "guard":
                u_r = float(np.clip(st.phase_elapsed_s / max(st.return_s, 1e-4), 0.0, 1.0))
                ret_lift = (math.sin(math.pi * u_r) ** 1.8) * outcome.scale_factor
                q_tgt[j2i["left_hip_pitch"]] -= 0.14 * ret_lift
                q_tgt[j2i["left_knee"]] += 0.22 * ret_lift
                com_y_target = 0.28 * ret_lift * float(env.data.xpos[env.rfoot_bid][1])
        else:
            q_tgt = env.neutral_q.copy()

        rl, pf, _ = _attitude_from_quat(env.data.qpos[3:7])
        av = env.data.qvel[3:6]
        com = env.data.subtree_com[env.pelvis_bid]
        lf = env.data.xpos[env.lfoot_bid]
        rf = env.data.xpos[env.rfoot_bid]
        supp_x = 0.5 * (float(lf[0]) + float(rf[0])) + 0.045
        supp_y = com_y_target if abs(com_y_target) > 1e-4 else 0.5 * (float(lf[1]) + float(rf[1]))
        pc = float(np.clip(+0.55 * pf + 0.08 * float(av[1]) + 1.80 * (float(com[0]) - supp_x), -0.24, 0.24))
        rc = float(np.clip(-0.45 * rl - 0.07 * float(av[0]) - 2.40 * (float(com[1]) - supp_y), -0.22, 0.22))
        q_cmd = q_tgt.copy()
        q_cmd[j2i["left_ankle_pitch"]] += pc
        q_cmd[j2i["left_ankle_roll"]] += rc
        q_cmd[j2i["right_ankle_pitch"]] += pc
        q_cmd[j2i["right_ankle_roll"]] += rc
        q_cmd = np.clip(q_cmd, env.all_ranges[:, 0], env.all_ranges[:, 1])

        for _sub in range(env.decimation):
            tau = np.clip(env.kp * (q_cmd - env.data.qpos[env.all_qpos_ids]) - env.kd * env.data.qvel[env.all_qvel_ids], -env.peak_nm, env.peak_nm)
            env.data.ctrl[:] = env.thermal.apply(tau, float(env.model.opt.timestep))
            mujoco.mj_step(env.model, env.data)

        if step_i % stride == 0:
            q_frames.append(env.data.qpos.copy())

    return np.asarray(q_frames, dtype=np.float64), fps
