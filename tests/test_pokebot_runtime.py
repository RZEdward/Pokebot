"""Comprehensive unit & closed-loop tests for `src/pokebot/{hri,control,autonomy}/`."""

from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np
import pytest

from pokebot.autonomy.street_follower import CompanionMode, LidarScan, LocalObstacleAvoidance, StreetCompanionController, StreetHealthTelemetry, StreetSafetyConfig, UWBTrackerFilter, simulate_street_follow_scenario
from pokebot.hri.lighting_controller import COOL_WHITE_RGB, FAULT_RED_RGB, ICE_WHITE_RGB, WARM_AMBER_RGB, LightingConfig, LightingController, LightingState, ThermalTelemetry
from pokebot.hri.voice_wake import DEFAULT_HITMONLEE_CRY_WAV, SafetyContext, SkillCommand, WakeWordRouter, generate_hitmonlee_cry_wav


def _tick_many(
    ctrl: LightingController,
    steps: int,
    dt: float = 0.05,
    telemetry: ThermalTelemetry | None = None,
):
    cmd = None
    for _ in range(steps):
        cmd = ctrl.tick(dt, telemetry)
    assert cmd is not None
    return cmd


# ---------------------------------------------------------------------------
# 1. Lighting Controller (`LGT-01`) Tests
# ---------------------------------------------------------------------------


def test_lighting_off_to_standby_warm_amber_breathing() -> None:
    ctrl = LightingController(initial_state=LightingState.OFF)
    cmd_off = _tick_many(ctrl, 20, dt=0.05)
    assert cmd_off.state == LightingState.OFF
    assert cmd_off.eye_oled_brightness == pytest.approx(0.0, abs=1e-4)
    assert cmd_off.eye_tir_torch_pwm == pytest.approx(0.0, abs=1e-4)
    assert cmd_off.shoulder_port_halos_pwm == pytest.approx(0.0, abs=1e-4)

    ctrl.set_state(LightingState.STANDBY)
    samples = [ctrl.tick(0.1) for _ in range(45)]
    shoulder_pwms = [c.shoulder_port_halos_pwm for c in samples[10:]]
    # Smooth warm-amber breathing oscillates cleanly within standby bounds
    assert max(shoulder_pwms) - min(shoulder_pwms) > 0.12
    assert samples[-1].shoulder_port_halos_rgb[0] > samples[-1].shoulder_port_halos_rgb[2]
    assert samples[-1].eye_tir_torch_pwm == pytest.approx(0.0, abs=1e-4)


def test_lighting_activating_sweep_auto_completes_to_active() -> None:
    cfg = LightingConfig(activating_duration_s=1.2)
    ctrl = LightingController(config=cfg, initial_state=LightingState.STANDBY)
    _tick_many(ctrl, 15, dt=0.05)

    ctrl.trigger_activate()
    mid = _tick_many(ctrl, 12, dt=0.05)  # 0.6 s
    assert mid.state == LightingState.ACTIVATING
    assert mid.shoulder_port_halos_pwm > 0.35

    done = _tick_many(ctrl, 25, dt=0.05)  # +1.25 s -> settled in ACTIVE
    assert done.state == LightingState.ACTIVE
    assert done.eye_oled_brightness == pytest.approx(cfg.oled_active_brightness, abs=0.03)
    assert done.shoulder_port_halos_rgb == pytest.approx(ICE_WHITE_RGB, abs=0.04)
    assert done.hip_knee_halos_pwm == pytest.approx(cfg.hip_knee_active_pwm, abs=0.03)


def test_lighting_torch_fires_tir_and_auto_dims_oled() -> None:
    cfg = LightingConfig()
    ctrl = LightingController(config=cfg, initial_state=LightingState.ACTIVE)
    active_cmd = _tick_many(ctrl, 30, dt=0.05)

    ctrl.set_torch(True)
    torch_cmd = _tick_many(ctrl, 30, dt=0.05)

    assert torch_cmd.state == LightingState.TORCH
    assert torch_cmd.eye_tir_torch_pwm > 0.80
    assert torch_cmd.eye_oled_brightness < active_cmd.eye_oled_brightness - 0.35
    assert torch_cmd.eye_oled_brightness == pytest.approx(cfg.oled_torch_dim_brightness, abs=0.03)
    assert not torch_cmd.torch_thermal_capped

    # Turning torch off restores OLED brightness and zeroes TIR beam
    ctrl.set_torch(False)
    restored = _tick_many(ctrl, 30, dt=0.05)
    assert restored.state == LightingState.ACTIVE
    assert restored.eye_tir_torch_pwm < 0.02
    assert restored.eye_oled_brightness == pytest.approx(cfg.oled_active_brightness, abs=0.03)


def test_lighting_torch_obeys_optics_thermal_and_continuous_duty_cap() -> None:
    cfg = LightingConfig(torch_max_continuous_s=5.0, torch_sustained_cap_pwm=0.45)
    ctrl = LightingController(config=cfg, initial_state=LightingState.TORCH)

    # Warm optics (69 C) triggers thermal derate below nominal 0.90
    warm_tel = ThermalTelemetry(optics_temp_c=69.0, motor_max_temp_c=45.0)
    warm_cmd = _tick_many(ctrl, 30, dt=0.05, telemetry=warm_tel)
    assert warm_cmd.torch_thermal_capped
    assert 0.25 < warm_cmd.eye_tir_torch_pwm < cfg.torch_nominal_pwm - 0.15

    # Optics over cutoff (79 C) cuts TIR beams to zero
    hot_optics = ThermalTelemetry(optics_temp_c=79.0, motor_max_temp_c=45.0)
    cut_cmd = _tick_many(ctrl, 30, dt=0.05, telemetry=hot_optics)
    assert cut_cmd.torch_thermal_capped
    assert cut_cmd.eye_tir_torch_pwm < 0.02

    # Continuous duty cap when running cool optics past `torch_max_continuous_s`
    ctrl2 = LightingController(config=cfg, initial_state=LightingState.TORCH)
    cool_tel = ThermalTelemetry(optics_temp_c=40.0, motor_max_temp_c=40.0)
    sustained = _tick_many(ctrl2, 400, dt=0.1, telemetry=cool_tel)  # 40 s > 5 s + 30 s ramp
    assert sustained.torch_thermal_capped
    assert sustained.eye_tir_torch_pwm <= cfg.torch_sustained_cap_pwm + 0.03


def test_lighting_rear_louver_tracks_motor_battery_temp_and_thermal_warn() -> None:
    ctrl = LightingController(initial_state=LightingState.ACTIVE)

    # Normal cool temp -> cool-white louver
    cool = _tick_many(ctrl, 30, dt=0.05, telemetry=ThermalTelemetry(motor_max_temp_c=42.0))
    assert cool.rear_louver_backlight_rgb == pytest.approx(COOL_WHITE_RGB, abs=0.04)

    # Warm powertrain (72 C) -> warm-amber louver
    warm = _tick_many(ctrl, 30, dt=0.05, telemetry=ThermalTelemetry(motor_max_temp_c=72.0))
    assert warm.state == LightingState.ACTIVE
    assert warm.rear_louver_backlight_rgb == pytest.approx(WARM_AMBER_RGB, abs=0.05)

    # Thermal warning (>= 80 C) -> overrides into pulsing red THERMAL_WARN
    ctrl.set_torch(True)
    warn_frames = [
        ctrl.tick(0.08, ThermalTelemetry(motor_max_temp_c=83.0)) for _ in range(25)
    ]
    assert warn_frames[-1].state == LightingState.THERMAL_WARN
    assert warn_frames[-1].eye_tir_torch_pwm < 0.02
    assert warn_frames[-1].rear_louver_backlight_rgb == pytest.approx(FAULT_RED_RGB, abs=0.05)
    pwms = [f.rear_louver_backlight_pwm for f in warn_frames[5:]]
    assert max(pwms) - min(pwms) > 0.25

    # Hysteresis: 77 C stays in THERMAL_WARN; <= 74 C recovers cleanly
    still_warn = ctrl.tick(0.05, ThermalTelemetry(motor_max_temp_c=77.0))
    assert still_warn.state == LightingState.THERMAL_WARN
    recovered = ctrl.tick(0.05, ThermalTelemetry(motor_max_temp_c=72.0))
    assert recovered.state == LightingState.TORCH


def test_lighting_estop_overrides_immediately_and_latches() -> None:
    ctrl = LightingController(initial_state=LightingState.TORCH)
    _tick_many(ctrl, 25, dt=0.05)

    estop_cmd = ctrl.trigger_estop()
    assert estop_cmd.state == LightingState.FAULT_ESTOP
    assert estop_cmd.eye_tir_torch_pwm == 0.0
    assert estop_cmd.rear_louver_backlight_rgb == FAULT_RED_RGB
    assert ctrl.estop_latched

    # Normal set_state cannot bypass latched E-stop
    assert ctrl.set_state(LightingState.ACTIVE) == LightingState.FAULT_ESTOP
    assert ctrl.set_torch(True) == LightingState.FAULT_ESTOP
    ticked = ctrl.tick(0.1)
    assert ticked.state == LightingState.FAULT_ESTOP
    assert ticked.eye_tir_torch_pwm == 0.0

    # Explicit clear returns safely to STANDBY
    ctrl.clear_estop(LightingState.STANDBY)
    assert not ctrl.estop_latched
    assert ctrl.state == LightingState.STANDBY


def test_lighting_strict_monochrome_zero_rainbow_rgb() -> None:
    ctrl = LightingController(initial_state=LightingState.STANDBY)
    states_and_tels = [
        (LightingState.STANDBY, ThermalTelemetry(motor_max_temp_c=35.0)),
        (LightingState.ACTIVATING, ThermalTelemetry(motor_max_temp_c=45.0)),
        (LightingState.ACTIVE, ThermalTelemetry(motor_max_temp_c=65.0)),
        (LightingState.TORCH, ThermalTelemetry(motor_max_temp_c=50.0)),
        (LightingState.THERMAL_WARN, ThermalTelemetry(motor_max_temp_c=84.0)),
        (LightingState.FAULT_ESTOP, ThermalTelemetry(motor_max_temp_c=40.0)),
    ]
    for state, tel in states_and_tels:
        if state == LightingState.FAULT_ESTOP:
            ctrl.trigger_estop()
        else:
            ctrl.set_state(state)
        for _ in range(10):
            cmd = ctrl.tick(0.08, tel)
            for rgb in (
                cmd.eye_oled_rgb,
                cmd.shoulder_port_halos_rgb,
                cmd.rear_louver_backlight_rgb,
            ):
                r, g, b = rgb
                assert 0.0 <= r <= 1.0 and 0.0 <= g <= 1.0 and 0.0 <= b <= 1.0
                # Zero neon green or magenta/purple rainbow hues:
                # green is never strictly dominant over both red and blue.
                assert not (g > r + 0.05 and g > b + 0.05), f"Non-monochrome green RGB: {rgb}"
                assert not (r > g + 0.25 and b > g + 0.25), f"Non-monochrome magenta RGB: {rgb}"
            pwm_dict = cmd.to_pwm_dict()
            assert pwm_dict["state"] == cmd.state.value


# ---------------------------------------------------------------------------
# 2. Voice Wake Router & Audio Cry Synthesizer Tests
# ---------------------------------------------------------------------------


def test_voice_activate_triggers_lighting_and_cry_wav() -> None:
    lighting = LightingController(initial_state=LightingState.STANDBY)
    router = WakeWordRouter()

    action = router.route_text("Hitmonlee, activate", lighting_controller=lighting, now_s=1.0)
    assert action.matched
    assert action.wake_detected
    assert action.executed
    assert action.skill == SkillCommand.STAND_READY
    assert action.target_lighting_state == LightingState.ACTIVATING
    assert lighting.state == LightingState.ACTIVATING
    assert action.audio_cue_path == DEFAULT_HITMONLEE_CRY_WAV


def test_voice_torch_toggle_and_explicit_on_off() -> None:
    lighting = LightingController(initial_state=LightingState.ACTIVE)
    router = WakeWordRouter()

    a_on = router.route_text("Hitmonlee, lights on", lighting_controller=lighting, now_s=1.0)
    assert a_on.skill == SkillCommand.TORCH_ON
    assert a_on.executed
    assert lighting.state == LightingState.TORCH

    a_off = router.route_text("Hitmonlee, torch off", lighting_controller=lighting, now_s=2.0)
    assert a_off.skill == SkillCommand.TORCH_OFF
    assert a_off.executed
    assert lighting.state == LightingState.ACTIVE

    # Toggle on -> off
    t1 = router.route_text("Hitmonlee, torch", lighting_controller=lighting, now_s=3.0)
    assert t1.skill == SkillCommand.TORCH_TOGGLE
    assert lighting.state == LightingState.TORCH
    t2 = router.route_text("Hitmonlee, torch", lighting_controller=lighting, now_s=4.0)
    assert t2.skill == SkillCommand.TORCH_TOGGLE
    assert lighting.state == LightingState.ACTIVE


def test_voice_follow_and_martial_guard_commands() -> None:
    router = WakeWordRouter()

    f1 = router.route_text("Hitmonlee, follow", now_s=1.0)
    f2 = router.route_text("Hitmonlee, follow me!", now_s=2.0)
    assert f1.skill == SkillCommand.FOLLOW_UWB and f1.executed
    assert f2.skill == SkillCommand.FOLLOW_UWB and f2.executed

    g1 = router.route_text("Hitmonlee, guard", now_s=3.0)
    g2 = router.route_text("Hitmonlee, fight stance", now_s=4.0)
    assert g1.skill == SkillCommand.MARTIAL_GUARD and g1.executed
    assert g2.skill == SkillCommand.MARTIAL_GUARD and g2.executed


def test_voice_kick_strictly_gated_by_clearance_and_safety() -> None:
    router = WakeWordRouter()

    # Fail-closed default (0.0 m clearance) blocks kick
    blocked_default = router.route_text("Hitmonlee, kick", now_s=1.0)
    assert blocked_default.matched
    assert blocked_default.skill == SkillCommand.FRONT_KICK
    assert not blocked_default.executed
    assert blocked_default.rejection_reason is not None

    # Crowd nearby blocks kick even with 3.0 m front clearance
    blocked_crowd = router.route_text(
        "Hitmonlee, kick",
        safety=SafetyContext(front_clearance_m=3.0, crowd_nearby=True, is_balanced=True),
        now_s=2.0,
    )
    assert not blocked_crowd.executed

    # Unbalanced or E-stop blocks kick
    blocked_estop = router.route_text(
        "Hitmonlee, kick",
        safety=SafetyContext(front_clearance_m=3.5, estop_active=True, is_balanced=True),
        now_s=3.0,
    )
    assert not blocked_estop.executed

    # Clear, balanced, no crowd, no E-stop -> allowed
    allowed = router.route_text(
        "Hitmonlee, kick",
        safety=SafetyContext(front_clearance_m=2.6, crowd_nearby=False, is_balanced=True),
        now_s=4.0,
    )
    assert allowed.executed
    assert allowed.skill == SkillCommand.FRONT_KICK
    assert allowed.rejection_reason is None


def test_voice_stop_freeze_sleep_stand_down_and_unaddressed_emergency() -> None:
    lighting = LightingController(initial_state=LightingState.ACTIVE)
    router = WakeWordRouter()

    s1 = router.route_text("Hitmonlee, stop", now_s=1.0)
    s2 = router.route_text("Hitmonlee, freeze", now_s=2.0)
    assert s1.skill == SkillCommand.SAFE_STOP and s1.executed
    assert s2.skill == SkillCommand.SAFE_STOP and s2.executed

    # Unaddressed street emergency stop works even without wake word
    emerg = router.route_text("freeze!", now_s=20.0)
    assert emerg.matched and emerg.executed and emerg.skill == SkillCommand.SAFE_STOP

    # Sleep / stand down transitions lighting to STANDBY
    slp = router.route_text("Hitmonlee, stand down", lighting_controller=lighting, now_s=21.0)
    assert slp.skill == SkillCommand.STANDBY and slp.executed
    assert lighting.state == LightingState.STANDBY

    slp2 = router.route_text("Hitmonlee, sleep", lighting_controller=lighting, now_s=22.0)
    assert slp2.skill == SkillCommand.STANDBY and slp2.executed


def test_voice_fuzzy_wake_offline_whisper_and_reusable_pokemon_id() -> None:
    router = WakeWordRouter()

    # Common Whisper-tiny phonetic mishearing of "Hitmonlee"
    fuzzy = router.route_text("Hit man lee, follow me", now_s=1.0)
    assert fuzzy.matched and fuzzy.wake_detected and fuzzy.skill == SkillCommand.FOLLOW_UWB

    # Unaddressed non-emergency speech is ignored
    ignored = router.route_text("hey friend follow me to lunch", now_s=15.0)
    assert not ignored.matched and not ignored.wake_detected

    # Reusable for any of the 151 Pokemon robots
    arcanine = WakeWordRouter(wake_word="arcanine", robot_id="059_arcanine")
    arc_cmd = arcanine.route_text("Arcanine, follow me", now_s=1.0)
    assert arc_cmd.matched and arc_cmd.skill == SkillCommand.FOLLOW_UWB


def test_voice_pluggable_openwakeword_and_whisper_tiny_audio_pipeline() -> None:
    class _StubWake:
        def __init__(self, hit: bool) -> None:
            self.hit = hit

        def detect(self, audio_pcm: np.ndarray, sample_rate_hz: int = 16000) -> tuple[bool, float]:
            return self.hit, 0.92 if self.hit else 0.05

    class _StubSTT:
        def __init__(self, text: str) -> None:
            self.text = text

        def transcribe(
            self, audio_pcm: np.ndarray, sample_rate_hz: int = 16000
        ) -> tuple[str, float]:
            return self.text, 0.91

    pcm = np.zeros(16000, dtype=np.int16)
    lighting = LightingController(initial_state=LightingState.STANDBY)
    router = WakeWordRouter(
        wake_detector=_StubWake(hit=True),
        stt_backend=_StubSTT("lights on"),
    )
    action = router.route_audio(pcm, sample_rate_hz=16000, lighting_controller=lighting, now_s=1.0)
    assert action.matched and action.wake_detected and action.skill == SkillCommand.TORCH_ON
    assert lighting.state == LightingState.TORCH

    # No wake hit -> STT not required to match
    silent_router = WakeWordRouter(
        wake_detector=_StubWake(hit=False),
        stt_backend=_StubSTT("lights on"),
    )
    no_hit = silent_router.route_audio(pcm, now_s=10.0)
    assert not no_hit.matched and not no_hit.wake_detected


def test_generate_hitmonlee_cry_wav_deterministic_and_valid_pcm(tmp_path: Path) -> None:
    p1 = generate_hitmonlee_cry_wav(tmp_path / "cry1.wav")
    p2 = generate_hitmonlee_cry_wav(tmp_path / "cry2.wav")

    assert p1.exists() and p2.exists()
    assert p1.read_bytes() == p2.read_bytes()  # Bit-for-bit deterministic

    with wave.open(str(p1), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 24000
        frames = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2")

    assert len(frames) == int(24000 * 0.85)
    peak = int(np.max(np.abs(frames)))
    assert 20000 < peak < 31000  # Loud & clean with headroom, zero clipping
    assert DEFAULT_HITMONLEE_CRY_WAV.exists()


# ---------------------------------------------------------------------------
# 3. Street Companion Controller, UWB, Obstacle Avoidance & Sim Verifier Tests
# ---------------------------------------------------------------------------


def test_uwb_tracker_filters_noise_trilaterates_and_enforces_timeout() -> None:
    rng = np.random.default_rng(7)
    tracker = UWBTrackerFilter(timeout_s=1.5)
    true_x, true_y = 2.0, 0.4

    # Test 3-anchor trilateration accuracy under ±5 cm noise
    anchors = np.asarray(tracker.anchor_positions_xy, dtype=np.float64)
    for k in range(40):
        t = k * 0.05
        true_ranges = np.hypot(true_x - anchors[:, 0], true_y - anchors[:, 1])
        noisy_ranges = true_ranges + rng.normal(0.0, 0.03, size=3)
        est = tracker.update_from_anchor_ranges(noisy_ranges.tolist(), t)

    assert est.valid and not est.timed_out
    assert abs(est.x_m - true_x) < 0.10
    assert abs(est.y_m - true_y) < 0.10

    # After > 1.5 s without updates, UWB tracker flags timeout fail-safe
    stale = tracker.estimate(40 * 0.05 + 1.6)
    assert not stale.valid
    assert stale.timed_out
    assert stale.age_s > 1.5


def test_uwb_tracker_handles_pi_bearing_wrap_smoothly() -> None:
    tracker = UWBTrackerFilter()
    tracker.update(2.0, math.radians(178.0), 0.0)
    est = tracker.update(2.0, math.radians(-178.0), 0.1)
    assert est.valid
    # Target is straight behind (-2, 0), not averaged to 0 deg (+2, 0)
    assert est.x_m < -1.8
    assert abs(est.y_m) < 0.2


def test_local_avoidance_personal_space_stop_and_bollard_steer() -> None:
    avoid = LocalObstacleAvoidance()

    # Inside 0.9 m hard personal-space stop -> zero forward velocity
    vx, vy, _yaw, _min_r, mode = avoid.compute_velocity(0.85, 0.0, scan=None)
    assert vx == 0.0 and vy == 0.0
    assert mode == CompanionMode.PERSONAL_SPACE_HOLD

    # Polite follow hold at 1.35 m (< 1.40 m target follow distance)
    vx_hold, vy_hold, _yaw_h, _mr, _m = avoid.compute_velocity(1.35, 0.0, scan=None)
    assert vx_hold == 0.0 and vy_hold == 0.0

    # Dead-ahead bollard at 1.0 m -> steers smoothly laterally/yaw around it
    angles = np.linspace(-math.pi, math.pi, 180, endpoint=False)
    ranges = np.full_like(angles, 8.0)
    bollard_mask = np.abs(angles) < math.radians(12.0)
    ranges[bollard_mask] = 1.0
    vx_b, vy_b, yaw_b, min_r, mode_b = avoid.compute_velocity(
        3.0, 0.0, LidarScan(angles_rad=angles, ranges_m=ranges)
    )
    assert mode_b == CompanionMode.FOLLOWING
    assert min_r == pytest.approx(1.0)
    assert abs(vy_b) > 0.02 or abs(yaw_b) > 0.15
    assert vx_b <= 0.85


def test_street_controller_enforces_crowd_speed_caps_and_health_derating() -> None:
    lighting = LightingController(initial_state=LightingState.ACTIVE)
    cfg = StreetSafetyConfig()
    ctrl = StreetCompanionController(config=cfg, lighting_controller=lighting)
    ctrl.update_uwb(distance_m=8.0, bearing_rad=0.45, timestamp_s=0.0)

    # Normal healthy run obeys strict crowd speed caps
    for i in range(40):
        t = i * 0.05
        ctrl.update_uwb(distance_m=8.0, bearing_rad=0.45, timestamp_s=t)
        cmd = ctrl.step(dt=0.05, now_s=t, scan=None, health=StreetHealthTelemetry())
        assert 0.0 <= cmd.vx_mps <= cfg.max_forward_mps + 1e-9
        assert abs(cmd.vy_mps) <= cfg.max_lateral_mps + 1e-9
        assert abs(cmd.yaw_rate_rps) <= cfg.max_yaw_rate_rps + 1e-9

    # Low battery (< 15%) gracefully derates speed cap
    low_batt = ctrl.step(
        dt=0.05,
        now_s=2.05,
        scan=None,
        health=StreetHealthTelemetry(battery_pct=12.0),
    )
    assert "LOW_BATTERY" in low_batt.alerts
    assert low_batt.mode == CompanionMode.DERATED_FOLLOW
    assert low_batt.vx_mps <= cfg.max_forward_mps * cfg.derate_speed_scale + 1e-9

    # High motor temp (> 80 C) derates speed AND shifts lighting to THERMAL_WARN
    hot = ctrl.step(
        dt=0.05,
        now_s=2.10,
        scan=None,
        health=StreetHealthTelemetry(battery_pct=80.0, motor_max_temp_c=84.0),
    )
    assert "THERMAL_DERATE" in hot.alerts
    assert hot.vx_mps <= cfg.max_forward_mps * cfg.derate_speed_scale + 1e-9
    assert lighting.state == LightingState.THERMAL_WARN


def test_street_controller_rf_estop_under_10ms_and_latches() -> None:
    lighting = LightingController(initial_state=LightingState.ACTIVE)
    ctrl = StreetCompanionController(lighting_controller=lighting)
    ctrl.update_uwb(distance_m=3.5, bearing_rad=0.0, timestamp_s=0.0)
    moving = ctrl.step(dt=0.2, now_s=0.2)
    assert moving.vx_mps > 0.1

    halted = ctrl.step(
        dt=0.05,
        now_s=0.25,
        health=StreetHealthTelemetry(rf_estop_triggered=True),
    )
    assert halted.mode == CompanionMode.ESTOP_HALT
    assert halted.damped_stop
    assert halted.vx_mps == 0.0 and halted.vy_mps == 0.0 and halted.yaw_rate_rps == 0.0
    assert halted.estop_latency_ms is not None and halted.estop_latency_ms < 10.0
    assert lighting.state == LightingState.FAULT_ESTOP


@pytest.mark.parametrize(
    "scenario",
    [
        "crowded_sidewalk",
        "corner_turn_90",
        "rf_estop_halt",
        "uwb_dropout_failsafe",
    ],
)
def test_closed_loop_street_follow_scenarios(scenario: str) -> None:
    res = simulate_street_follow_scenario(scenario)
    assert res.passed, f"Scenario '{scenario}' failed: {res.notes}"
    assert res.collision_count == 0
    assert res.max_vx_mps <= 0.85 + 1e-6
    assert res.max_vy_mps <= 0.30 + 1e-6
    assert res.max_yaw_rate_rps <= 0.75 + 1e-6

    if scenario == "rf_estop_halt":
        assert res.estop_reaction_ms is not None and res.estop_reaction_ms < 10.0
        assert res.lighting_final_state == LightingState.FAULT_ESTOP
    elif scenario == "uwb_dropout_failsafe":
        assert res.uwb_timeout_stopped
