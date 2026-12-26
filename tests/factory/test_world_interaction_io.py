"""End-to-end verification tests for the locked World-Interaction Hardware Stack & Pixel Displays."""

from __future__ import annotations

from pathlib import Path

import mujoco
import numpy as np

from pokebot.sim.training.world_io_audit import audit_world_interaction_io
from pokebot.autonomy.vision_health import VisionHealthMonitor
from pokebot.autonomy.world_io import MultiWaveClearance, SurfaceClass, TactileFingerSample, WorldIOHub, classify_touched_surface, compute_foot_sole_state
from pokebot.hri.lighting_controller import LightingController
from pokebot.hri.pixel_display import EyePixelMode, PixelDisplayController, RearPixelMode, render_eye_oled_bitmap, render_rear_matrix_bitmap

REPO_ROOT = Path(__file__).resolve().parents[2]
EMB_DIR = REPO_ROOT / "embodiments" / "106_hitmonlee"


def test_world_interaction_io_audit_100pct_pass_and_mujoco_parity() -> None:
    rep = audit_world_interaction_io(EMB_DIR, render_sheet=False)
    assert rep["all_pass"], f"World I/O audit failed: {rep['checks']} cams={rep['camera_self_occlusion']} cad={rep['cad_3d_packaging_fit']}"
    assert rep["coverage_360_pct"]["visible_rgb_and_nir"] == 100.0
    assert rep["coverage_360_pct"]["fused_360_spatial"] == 100.0
    assert rep["coverage_360_pct"]["mmwave_60ghz_3d_radar"] == 100.0
    assert rep["coverage_360_pct"]["audio_4mic_doa"] == 100.0
    assert rep["coverage_360_pct"]["uwb_follower"] == 100.0
    assert rep["mass_parity_error_pct"] <= 0.2
    assert rep["near_foot_blind_gap_ahead_of_claws_m"] <= 0.15
    assert rep["mujoco_counts"]["onboard_robot_cameras"] == 8
    assert rep["mujoco_counts"]["sensors"] == 24
    assert rep["checks"]["camera_zero_self_occlusion_pass"] is True
    assert rep["checks"]["torch_camera_baffle_pass"] is True
    assert rep["checks"]["live_foot_sole_grf_pass"] is True
    assert len(rep["power_rails"]) == 5
    for rail in rep["power_rails"]:
        assert rail["pass"], f"Power rail overloaded: {rail}"


def test_mujoco_8x_foot_sole_sensors_live_standing_weight() -> None:
    from pokebot.sim.training.motion_suite import HitmonleeWalkEnv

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

    # Render pixel bitmaps (native scalable + real bitmap text) + verify E-stop overrides BOTH lights & screens
    eye_bm = render_eye_oled_bitmap(EyePixelMode.UWU_HEARTS, width=240, height=128)
    rear_bm = render_rear_matrix_bitmap(RearPixelMode.STREET_PASS_LEFT, width=128, height=128)
    assert eye_bm.shape == (128, 240, 3) and int(eye_bm.sum()) > 0
    assert rear_bm.shape == (128, 128, 3) and int(rear_bm.sum()) > 0
    assert int(render_rear_matrix_bitmap(RearPixelMode.STEALTH_OFF, width=128, height=128).sum()) == 0

    snap_estop = hub.build_fused_environment_snapshot(MultiWaveClearance(), timestamp_s=1.5, estop_active=True)
    assert snap_estop.estop_active is True
    st = pixels.current_state()
    assert st.estop_override and st.eye_mode == EyePixelMode.ESTOP_CRIMSON and st.rear_mode == RearPixelMode.ESTOP_CRIMSON
    assert lighting.state.value == "FAULT_ESTOP"

    # SG/HK rain-mist condensation warning triggers sensor_health_ok=False (and recovers cleanly once dry!)
    assert hub.ingest_internal_climate(89.0, 26.0) is True
    snap_wet = hub.build_fused_environment_snapshot(MultiWaveClearance(), timestamp_s=2.0)
    assert snap_wet.sensor_health_ok is False
    assert hub.ingest_internal_climate(60.0, 28.0) is False


def test_singapore_vision_health_antifog_blur_rejection_and_living_amoled_eyes() -> None:
    mon = VisionHealthMonitor()

    # 1. Clean stationary indoor doorway (90% smooth wall + crisp door edge) must NEVER falsely trigger smudge!
    doorway = np.full((64, 64), 165, dtype=np.uint8)
    doorway[:, 22:42] = 55
    r1 = mon.assess_frame("cam_eye_left", doorway, ambient_temp_c=24.0, ambient_rh_pct=55.0, lens_temp_c=25.0)
    r2 = mon.assess_frame("cam_eye_left", doorway, ambient_temp_c=24.0, ambient_rh_pct=55.0, lens_temp_c=25.0)
    assert r1.healthy_for_vision_stimuli and r2.healthy_for_vision_stimuli and not r2.is_smudged

    # 2. Near-black night uint8 frame (values 0..1) must NEVER rescale to fake glare=1.0!
    night = np.ones((64, 64), dtype=np.uint8)
    r_night = mon.assess_frame("cam_night", night, ambient_temp_c=28.0, ambient_rh_pct=75.0, lens_temp_c=30.0)
    assert r_night.glare_fraction == 0.0 and not r_night.is_glared

    # 3. Sharp outdoor street frame + universal cross-modal check (blocks ghost wave AND ghost visual_obstacle!)
    rng = np.random.default_rng(42)
    sharp = rng.integers(30, 220, size=(64, 64), dtype=np.uint8)
    rep_ok = mon.assess_frame("cam_street", sharp, ambient_temp_c=33.0, ambient_rh_pct=82.0, lens_temp_c=36.0)
    assert rep_ok.healthy_for_vision_stimuli and not rep_ok.engage_antifog_heater
    ok_stim, _ = mon.validate_visual_stimulus(rep_ok, stimulus_name="owner_wave", lidar_or_mmwave_corroborated=True, consecutive_frames=2)
    assert ok_stim is True
    ok_ghost_wave, _ = mon.validate_visual_stimulus(rep_ok, stimulus_name="Owner_Wave", lidar_or_mmwave_corroborated=False, thermal_person_corroborated=False, consecutive_frames=2)
    ok_ghost_obs, _ = mon.validate_visual_stimulus(rep_ok, stimulus_name="visual_obstacle", lidar_or_mmwave_corroborated=False, consecutive_frames=2)
    assert ok_ghost_wave is False and ok_ghost_obs is False

    # 4. AC-mall (22C lens) -> 34C / 90% RH Singapore outdoor -> fogged + anti-fog heater ON -> shuts OFF cleanly once warmed!
    foggy = np.full((64, 64), 140, dtype=np.uint8)
    rep_fog = mon.assess_frame("cam_street", foggy, ambient_temp_c=34.0, ambient_rh_pct=90.0, lens_temp_c=22.0)
    assert rep_fog.is_fogged_or_blurred and rep_fog.engage_antifog_heater and not rep_fog.healthy_for_vision_stimuli
    assert mon.antifog_heater_on is True
    rep_warm = mon.assess_frame("cam_street", sharp, ambient_temp_c=34.0, ambient_rh_pct=90.0, lens_temp_c=39.0)
    assert rep_warm.healthy_for_vision_stimuli and not rep_warm.engage_antifog_heater and mon.antifog_heater_on is False

    # 5. Living AMOLED eye wake-up eyelid curve + DoA pupil gaze + 19-module 3D CAD fit + 8 onboard cams
    px = PixelDisplayController()
    assert px.wake_eyelid_curve(0.0) == 0.0
    assert 0.3 < px.wake_eyelid_curve(0.28) < 0.7
    assert px.wake_eyelid_curve(0.94) < 0.2
    assert px.wake_eyelid_curve(1.3) == 1.0
    gx, _ = px.set_gaze_from_doa(30.0)
    assert gx == 0.5
    bm_closed = render_eye_oled_bitmap(EyePixelMode.CANON_U_EYES, width=200, height=100, eyelid_open=0.0)
    bm_open = render_eye_oled_bitmap(EyePixelMode.CANON_U_EYES, width=200, height=100, eyelid_open=1.0, gaze_xy=(0.5, 0.0))
    assert int(bm_open.sum()) > 5 * int(bm_closed.sum())

    rep_io = audit_world_interaction_io(EMB_DIR, render_sheet=False)
    assert rep_io["checks"]["cad_3d_packaging_fit_pass"] is True
    assert rep_io["checks"]["singapore_35c_thermal_pass"] is True
    assert len(rep_io["cad_3d_packaging_fit"]) == 19
    assert rep_io["mujoco_counts"]["onboard_robot_cameras"] == 8

