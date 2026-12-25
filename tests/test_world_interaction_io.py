"""End-to-end verification tests for the locked World-Interaction Hardware Stack & Pixel Displays."""

from __future__ import annotations

from pathlib import Path

import mujoco
import numpy as np

from pokebot_factory.sensor_io_audit import audit_world_interaction_io
from pokebot_runtime import (
    EyePixelMode,
    LightingController,
    MultiWaveClearance,
    PixelDisplayController,
    RearPixelMode,
    SurfaceClass,
    TactileFingerSample,
    WorldIOHub,
    classify_touched_surface,
    compute_foot_sole_state,
    render_eye_oled_bitmap,
    render_rear_matrix_bitmap,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"


def test_world_interaction_io_audit_100pct_pass_and_mujoco_parity() -> None:
    rep = audit_world_interaction_io(EMB_DIR, render_sheet=False)
    assert rep["all_pass"], f"World I/O audit failed: {rep['checks']} missing={rep['missing_mujoco_items']}"
    assert rep["coverage_360_pct"]["visible_rgb_and_nir"] == 100.0
    assert rep["coverage_360_pct"]["lidar_905nm"] == 100.0
    assert rep["coverage_360_pct"]["mmwave_60ghz"] == 100.0
    assert rep["coverage_360_pct"]["audio_4mic_doa"] == 100.0
    assert rep["coverage_360_pct"]["uwb_follower"] == 100.0
    assert rep["mass_parity_error_pct"] <= 0.2
    assert rep["near_foot_blind_gap_ahead_of_claws_m"] <= 0.15
    assert rep["mujoco_counts"]["cameras"] >= 10
    assert rep["mujoco_counts"]["sensors"] >= 24
    for rail in rep["power_rails"]:
        assert rail["pass"], f"Power rail overloaded: {rail}"


def test_mujoco_8x_foot_sole_sensors_live_standing_weight() -> None:
    from pokebot_factory.motion_suite import HitmonleeWalkEnv

    env = HitmonleeWalkEnv(EMB_DIR / "build" / "hitmonlee_v2_metallic.xml", episode_seconds=5.0, randomize=False)
    mujoco.mj_resetDataKeyframe(env.model, env.data, env.stand_key_id)
    for _ in range(50):
        tau = np.clip(
            env.kp * (env.neutral_q - env.data.qpos[env.all_qpos_ids]) - env.kd * env.data.qvel[env.all_qvel_ids],
            -env.peak_nm,
            env.peak_nm,
        )
        env.data.ctrl[:] = tau
        mujoco.mj_step(env.model, env.data)
    l_names = ("sole_l_toe_in", "sole_l_toe_out", "sole_l_heel_in", "sole_l_heel_out")
    r_names = ("sole_r_toe_in", "sole_r_toe_out", "sole_r_heel_in", "sole_r_heel_out")
    l_q = tuple(float(env.data.sensordata[env.model.sensor_adr[mujoco.mj_name2id(env.model, mujoco.mjtObj.mjOBJ_SENSOR, n)]]) for n in l_names)
    r_q = tuple(float(env.data.sensordata[env.model.sensor_adr[mujoco.mj_name2id(env.model, mujoco.mjtObj.mjOBJ_SENSOR, n)]]) for n in r_names)
    sole = compute_foot_sole_state(l_q, r_q)
    assert sole.left_in_contact and sole.right_in_contact
    assert 300.0 <= sole.total_grf_n <= 460.0


def test_tactile_fingertip_slip_and_surface_learning_classifier() -> None:
    # Human skin handshake (warm + compliant)
    skin = classify_touched_surface(TactileFingerSample("right_index", 3.5, 0.4, 0.12, 33.8, 0.30))
    assert skin.in_contact and not skin.slip_detected and skin.surface_class == SurfaceClass.HUMAN_SKIN

    # Slipping smooth glass bottle (high shear/normal ratio -> slip_detected + grip boost!)
    glass_slip = classify_touched_surface(TactileFingerSample("left_thumb", 2.0, 1.15, 0.06, 23.0, 0.04))
    assert glass_slip.slip_detected and glass_slip.recommended_grip_boost > 0.1
    assert glass_slip.surface_class == SurfaceClass.SMOOTH_GLASS

    # Rough sidewalk concrete
    concrete = classify_touched_surface(TactileFingerSample("right_outer", 4.0, 0.5, 0.68, 28.0, 0.05))
    assert concrete.surface_class == SurfaceClass.ROUGH_CONCRETE

    # Cold anodized metal
    metal = classify_touched_surface(TactileFingerSample("left_index", 3.0, 0.3, 0.08, 19.0, 0.03))
    assert metal.surface_class == SurfaceClass.COLD_METAL


def test_glass_door_mmwave_fusion_lux_rain_touch_and_pixel_displays() -> None:
    lighting = LightingController()
    pixels = PixelDisplayController()
    hub = WorldIOHub(lighting=lighting, pixel_display=pixels)

    # Clear glass mall door invisible to LiDAR (3.5 m), caught by 60 GHz mmWave (0.48 m)!
    clr = MultiWaveClearance(lidar_front_m=3.5, mmwave_front_m=0.48, glass_tof_front_m=0.50)
    assert clr.glass_hazard_detected
    snap = hub.build_fused_environment_snapshot(clr, timestamp_s=1.0)
    assert snap.front_clearance_m == 0.48

    # Dark alley lux -> auto-dim OLEDs + suggest Torch
    scale, suggest = hub.ingest_ambient_lux(3.5)
    assert scale < 0.5 and suggest is True

    # Head-pat capacitive pad -> UwU pixel heart eyes!
    stim, act = hub.map_body_touch_to_stimulus("crown_pat")
    assert stim == "touch_crown_pat" and act == "uwu"
    assert pixels.current_state().eye_mode == EyePixelMode.UWU_HEARTS

    # 360-deg 4-mic DoA wraps cleanly to [-180, 180]
    assert hub.ingest_sound_doa(225.0, confidence=0.92) == -135.0

    # Render pixel bitmaps (non-empty RGB arrays) + verify E-stop crimson overrides both screens
    eye_bm = render_eye_oled_bitmap(EyePixelMode.UWU_HEARTS)
    rear_bm = render_rear_matrix_bitmap(RearPixelMode.STREET_PASS_LEFT)
    assert eye_bm.shape == (32, 64, 3) and int(eye_bm.sum()) > 0
    assert rear_bm.shape == (64, 128, 3) and int(rear_bm.sum()) > 0
    assert int(render_rear_matrix_bitmap(RearPixelMode.STEALTH_OFF).sum()) == 0

    pixels.set_estop(True)
    st = pixels.current_state()
    assert st.estop_override and st.eye_mode == EyePixelMode.ESTOP_CRIMSON and st.rear_mode == RearPixelMode.ESTOP_CRIMSON

    # SG/HK rain-mist condensation warning triggers sensor_health_ok=False
    assert hub.ingest_internal_climate(89.0, 26.0) is True
    snap_wet = hub.build_fused_environment_snapshot(MultiWaveClearance(), timestamp_s=2.0)
    assert snap_wet.sensor_health_ok is False
