"""Comprehensive tests for Checkpoint 1 Pillar 5: Programmed Actions, Bilingual EN/ZH Voice & Dialogue."""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from pokebot.control.programmed_actions import ActionDecision, ActionPhase, ActionRequest, DEFAULT_PROGRAMMED_ACTIONS, EnvironmentSnapshot, ProgrammedActionDispatcher, ProgrammedActionSpec, SpatialEnvelope, TriggerSource, load_programmed_actions_spec
from pokebot.hri.dialogue import DialogueEngine, LanguageMode, load_persona_profile
from pokebot.hri.lighting_controller import LightingController, LightingState
from pokebot.hri.voice_wake import SkillCommand, WakeWordRouter


def test_default_registry_and_embodiment_json_spec_loader():
    expected = {"guard", "hayyaa", "t_pose", "crouch", "dab", "wave", "uwu"}
    assert expected.issubset(set(DEFAULT_PROGRAMMED_ACTIONS.keys()))
    emb = Path("embodiments/106_hitmonlee")
    actions, btn_map, stim_map = load_programmed_actions_spec(emb)
    assert expected.issubset(set(actions.keys()))
    assert "A" in btn_map and (TriggerSource.TOUCH_STIMULUS, "head_pat") in stim_map
    # Falsy empty dicts must NOT silently fall back to Hitmonlee defaults
    empty_disp = ProgrammedActionDispatcher(actions={}, button_map={}, stimulus_map={})
    assert empty_disp.actions == {} and empty_disp.button_map == {} and empty_disp.stimulus_map == {}


def test_voice_router_bilingual_en_zh_pinyin_and_stop_precedence():
    router = WakeWordRouter(wake_word="hitmonlee")
    dispatcher = ProgrammedActionDispatcher()

    cases = [
        ("Hitmonlee, guard", SkillCommand.MARTIAL_GUARD, "guard"),
        ("Hitmonlee, Hayyaa", SkillCommand.FRONT_KICK, "hayyaa"),
        ("Hitmonlee, T-Pose", SkillCommand.T_POSE, "t_pose"),
        ("Hitmonlee, crouch", SkillCommand.CROUCH, "crouch"),
        ("Hitmonlee, dab", SkillCommand.DAB, "dab"),
        ("Hitmonlee, wave", SkillCommand.WAVE, "wave"),
        ("Hitmonlee, UwU", SkillCommand.UWU, "uwu"),
        # Mandarin Chinese (Simplified) & Pinyin variants!
        ("飞腿郎，防御", SkillCommand.MARTIAL_GUARD, "guard"),
        ("飞腿郎，哈呀", SkillCommand.FRONT_KICK, "hayyaa"),
        ("沙瓦郎，飞腿", SkillCommand.FRONT_KICK, "hayyaa"),
        ("飞腿郎，展臂", SkillCommand.T_POSE, "t_pose"),
        ("飞腿郎，深蹲", SkillCommand.CROUCH, "crouch"),
        ("飞腿郎，摆酷", SkillCommand.DAB, "dab"),
        ("飞腿郎，挥手", SkillCommand.WAVE, "wave"),
        ("飞腿郎，卖萌", SkillCommand.UWU, "uwu"),
        ("fei tui lang, mai meng", SkillCommand.UWU, "uwu"),
        # Mixed English <-> Mandarin code-switching!
        ("Hitmonlee, 卖萌", SkillCommand.UWU, "uwu"),
        ("Hitmonlee卖萌", SkillCommand.UWU, "uwu"),
        ("Hitmonlee, 哈呀", SkillCommand.FRONT_KICK, "hayyaa"),
        ("Hitmonlee, 防御", SkillCommand.MARTIAL_GUARD, "guard"),
        ("飞腿郎, dab", SkillCommand.DAB, "dab"),
        ("飞腿郎, T-Pose", SkillCommand.T_POSE, "t_pose"),
        ("沙瓦郎, crouch", SkillCommand.CROUCH, "crouch"),
    ]
    for phrase, expected_skill, expected_action in cases:
        va = router.route_text(phrase, now_s=0.0, defer_action_safety=True)
        assert va.matched and va.skill == expected_skill, f"Failed phrase: {phrase} -> {va}"
        req = dispatcher.request_from_voice(va)
        assert req is not None and req.action_id == expected_action

    # Safety-first stop precedence: "stop kick" / "don't kick" / "停" MUST resolve to SAFE_STOP!
    for stop_phrase in (
        "Hitmonlee, stop kick",
        "Hitmonlee, don't kick",
        "飞腿郎，别踢腿",
        "飞腿郎，停下",
        "stop now",
        "emergency stop",
        "停止",
    ):
        va = router.route_text(stop_phrase, now_s=0.0, defer_action_safety=True)
        assert va.matched and va.skill == SkillCommand.SAFE_STOP, f"Stop precedence failed: {stop_phrase} -> {va}"
        req = dispatcher.request_from_voice(va)
        assert req is not None and req.cancel_active


def test_fail_closed_defaults_nan_inf_and_stale_sensor_rejection():
    dispatcher = ProgrammedActionDispatcher(max_sensor_age_s=0.50)

    # 1. Default EnvironmentSnapshot is strictly FAIL-CLOSED (zero sensor data -> REJECTED!)
    o_default = dispatcher.evaluate_and_dispatch(ActionRequest("wave", timestamp_s=1.0), EnvironmentSnapshot())
    assert o_default.decision == ActionDecision.REJECTED

    # 2. NaN / Inf / negative sensor values MUST fail-closed with SENSOR_INVALID!
    for bad_env in (
        EnvironmentSnapshot.nominal_open_room(front_clearance_m=float("nan"), timestamp_s=1.0),
        EnvironmentSnapshot.nominal_open_room(motor_max_temp_c=float("inf"), timestamp_s=1.0),
        EnvironmentSnapshot.nominal_open_room(left_clearance_m=-0.5, timestamp_s=1.0),
    ):
        out = dispatcher.evaluate_and_dispatch(ActionRequest("hayyaa", timestamp_s=1.0), bad_env)
        assert out.decision == ActionDecision.REJECTED
        assert out.reason_code == "SENSOR_INVALID"

    # 3. Stale sensor timestamp (> max_sensor_age_s) MUST fail-closed with STALE_SENSOR_DATA!
    stale_env = EnvironmentSnapshot.nominal_open_room(timestamp_s=1.0)
    o_stale = dispatcher.evaluate_and_dispatch(ActionRequest("hayyaa", timestamp_s=5.0), stale_env)
    assert o_stale.decision == ActionDecision.REJECTED
    assert o_stale.reason_code == "STALE_SENSOR_DATA"

    # 4. NaN requested_hold_s MUST be rejected!
    o_nan_hold = dispatcher.evaluate_and_dispatch(
        ActionRequest("guard", requested_hold_s=float("nan"), timestamp_s=1.0),
        EnvironmentSnapshot.nominal_open_room(timestamp_s=1.0),
    )
    assert o_nan_hold.decision == ActionDecision.REJECTED
    assert o_nan_hold.reason_code == "INVALID_DURATION"


def test_stateful_lifecycle_priority_preemption_and_mid_action_abort(tmp_path: Path):
    log_p = tmp_path / "lifecycle.jsonl"
    lighting = LightingController(initial_state=LightingState.ACTIVE)
    dispatcher = ProgrammedActionDispatcher(lighting_controller=lighting, log_jsonl_path=log_p)
    env0 = EnvironmentSnapshot.nominal_open_room(timestamp_s=0.0)

    # Start voice guard (priority 50)
    o = dispatcher.evaluate_and_dispatch(ActionRequest("guard", TriggerSource.VOICE, requested_hold_s=2.0, timestamp_s=0.0), env0)
    assert o.decision == ActionDecision.EXECUTE_FULL
    assert dispatcher.active_state.phase == ActionPhase.ENTER
    assert lighting.feedback_pulse_active

    # Lower-priority free-roam idle request while voice guard is active -> rejected BUSY_HIGHER_PRIORITY
    o_busy = dispatcher.evaluate_and_dispatch(
        ActionRequest("wave", TriggerSource.FREE_ROAM_IDLE, timestamp_s=0.2),
        EnvironmentSnapshot.nominal_open_room(timestamp_s=0.2),
    )
    assert o_busy.decision == ActionDecision.REJECTED
    assert o_busy.reason_code == "BUSY_HIGHER_PRIORITY"

    # Tick into HOLD phase
    st_hold = dispatcher.tick(0.90, EnvironmentSnapshot.nominal_open_room(timestamp_s=0.90))
    assert st_hold.phase == ActionPhase.HOLD

    # Mid-action sudden obstacle enters (< 0.35 m) -> immediate ABORT_TO_NEUTRAL!
    st_abort = dispatcher.tick(
        1.10,
        EnvironmentSnapshot.nominal_open_room(front_clearance_m=0.20, timestamp_s=1.10),
    )
    assert st_abort.phase == ActionPhase.ABORT_TO_NEUTRAL
    assert st_abort.aborted and st_abort.abort_reason == "FRONT_CLEARANCE"

    # Mid-action E-stop during abort -> immediate IDLE + LightingState.FAULT_ESTOP!
    st_estop = dispatcher.tick(
        1.20,
        EnvironmentSnapshot.nominal_open_room(estop_active=True, timestamp_s=1.20),
    )
    assert st_estop.phase == ActionPhase.IDLE
    assert lighting.state == LightingState.FAULT_ESTOP


def test_environment_assessment_reduced_rejected_thermal_and_bilingual_dialogue(tmp_path: Path):
    log_p = tmp_path / "env.jsonl"
    lighting = LightingController(initial_state=LightingState.ACTIVE)
    dispatcher = ProgrammedActionDispatcher(lighting_controller=lighting, log_jsonl_path=log_p)

    # Tight corridor -> REDUCED with violation-accurate explanation + amber double-pulse
    o_red = dispatcher.evaluate_and_dispatch(
        ActionRequest("t_pose", TriggerSource.VOICE, timestamp_s=1.0),
        EnvironmentSnapshot.nominal_open_room(left_clearance_m=0.50, right_clearance_m=0.50, timestamp_s=1.0),
    )
    assert o_red.decision == ActionDecision.EXECUTE_REDUCED
    assert "left clearance" in o_red.voice_response.lower()
    assert o_red.lighting_cue.blink_count == 2
    assert lighting.feedback_pulse_active

    # Thermal limit -> REJECTED + LightingController transitions to THERMAL_WARN!
    o_hot = dispatcher.evaluate_and_dispatch(
        ActionRequest("guard", TriggerSource.VOICE, timestamp_s=2.0),
        EnvironmentSnapshot.nominal_open_room(motor_max_temp_c=84.0, timestamp_s=2.0),
    )
    assert o_hot.decision == ActionDecision.REJECTED
    assert o_hot.reason_code == "THERMAL_LIMIT"
    assert lighting.state == LightingState.THERMAL_WARN

    # Free-roam idle never fires hayyaa or t_pose
    rng = random.Random(123)
    picks = [
        dispatcher.pick_free_roam_idle_request(
            EnvironmentSnapshot.nominal_open_room(timestamp_s=float(i)), rng=rng, timestamp_s=float(i)
        )
        for i in range(30)
    ]
    picked_ids = {p.action_id for p in picks if p is not None}
    assert "hayyaa" not in picked_ids and "t_pose" not in picked_ids

    # Bilingual Mandarin practice dialogue engine
    persona = load_persona_profile(Path("embodiments/106_hitmonlee"))
    dlg = DialogueEngine(persona, language_mode=LanguageMode.BILINGUAL)
    rep = dlg.respond("你好", timestamp_s=3.0)
    assert "飞腿郎" in rep.zh and "Hitmonlee" in rep.en and rep.pinyin

    # Spec invariant check catches invalid reduced_envelope stricter than full_envelope
    with pytest.raises(ValueError):
        ProgrammedActionSpec(
            action_id="bad",
            display_name="Bad",
            description="Invalid",
            full_envelope=SpatialEnvelope(min_front_m=1.0),
            reduced_envelope=SpatialEnvelope(min_front_m=1.5),
        )


def test_multicolor_rgbw_lighting_themes_and_bilingual_voice_color_commands():
    lighting = LightingController(initial_state=LightingState.ACTIVE)
    router = WakeWordRouter(wake_word="hitmonlee")

    color_cases = [
        ("Hitmonlee, lights red", "red"),
        ("Hitmonlee, 变红色", "red"),
        ("飞腿郎，变粉色", "pink"),
        ("飞腿郎, lights blue", "blue"),
        ("Hitmonlee, battle mode", "battle"),
        ("Hitmonlee, lights gold", "gold"),
        ("飞腿郎，白色", "monochrome"),
    ]
    for phrase, expected_theme in color_cases:
        va = router.route_text(phrase, lighting_controller=lighting, now_s=1.0)
        assert va.matched and va.skill == SkillCommand.SET_LIGHT_COLOR, f"Failed: {phrase} -> {va}"
        assert va.target_light_color == expected_theme
        assert lighting.accent_theme == expected_theme

    # Verify tick() outputs actual custom RGBW color in ACTIVE mode, while E-stop STILL overrides to FAULT_RED!
    lighting.set_accent_color("pink")
    cmd_pink = lighting.tick(0.5)
    assert cmd_pink.eye_oled_rgb[0] > 0.85 and cmd_pink.shoulder_port_halos_rgb[2] > 0.50

    lighting.trigger_estop()
    cmd_estop = lighting.tick(0.1)
    assert cmd_estop.state == LightingState.FAULT_ESTOP
    assert cmd_estop.eye_oled_rgb[0] == 1.0 and cmd_estop.eye_oled_rgb[1] < 0.20
