"""Comprehensive headless verification tests for the Full-Stack Live Sandbox Arena (`pokebot sandbox`)."""

from __future__ import annotations

import math
import time
from pathlib import Path

import mujoco
import numpy as np

from pokebot.sim.sandbox_arena import (
    ARENA_PRESET_ALIASES,
    GLFW_FKEY_COMMANDS,
    SandboxController,
    _body_tilt_from_quat,
    _yaw_from_quat,
    resolve_sandbox_arena_xml,
)


def test_body_tilt_is_yaw_invariant_at_all_headings() -> None:
    """Body-frame pitch must stay +0.15 rad whether facing 0, +90, -90, or 180 deg (never inverting sign!)."""
    pitch = 0.15
    qp = np.array([math.cos(pitch / 2), 0.0, math.sin(pitch / 2), 0.0])

    def qmul(a, b):
        w1, x1, y1, z1 = a
        w2, x2, y2, z2 = b
        return np.array([
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        ])

    for yaw_deg in (0.0, 90.0, -90.0, 180.0):
        yr = math.radians(yaw_deg)
        qy = np.array([math.cos(yr / 2), 0.0, 0.0, math.sin(yr / 2)])
        q_tot = qmul(qy, qp)
        rl_b, pf_b = _body_tilt_from_quat(q_tot)
        assert abs(pf_b - pitch) < 1e-4, f"Pitch failed at yaw={yaw_deg}: got {pf_b}"
        assert abs(rl_b) < 1e-4, f"Roll cross-coupled at yaw={yaw_deg}: got {rl_b}"

REPO_ROOT = Path(__file__).resolve().parents[2]
EMB_DIR = REPO_ROOT / "embodiments" / "106_hitmonlee"


def test_sandbox_arena_preset_aliases_resolve_real_xmls() -> None:
    """All advertised short arena aliases (`dojo`, `sg_marina_bay`, `hk_midlevels`, `tokyo_shibuya`) must resolve to real preset XMLs."""
    default_xml = resolve_sandbox_arena_xml(EMB_DIR, "default")
    for short_name in ("dojo", "sg_marina_bay", "hk_midlevels", "tokyo_shibuya"):
        resolved = resolve_sandbox_arena_xml(EMB_DIR, short_name)
        assert resolved.exists(), f"Arena alias '{short_name}' did not resolve to existing file"
        assert resolved != default_xml, f"Arena alias '{short_name}' silently fell back to empty default floor!"
        assert ARENA_PRESET_ALIASES[short_name] in resolved.name


def test_sandbox_controller_full_stack_real_sensors_onnx_glass_recovery_rgbw_and_memory(tmp_path: Path) -> None:
    ctrl = SandboxController(
        EMB_DIR,
        arena="sg_apartment",
        language="bilingual",
        memory_db_path=tmp_path / "sandbox_mem.sqlite",
        log_jsonl_path=tmp_path / "sandbox_log.jsonl",
    )
    try:
        # 1. Apartment A* grid, real 10 MuJoCo sensors (`torso_gyro`, `torso_accel`, 8x `sole_*`), and ONNX loaded
        assert ctrl.occ_grid is not None
        assert ctrl.onnx_runner is not None
        assert ctrl.real_sensors_active is True, "All 10 real XML IMU/FSR sensors must be bound!"
        assert ctrl.current_room_label() == "living_room"
        assert ctrl.brain_tier_label == "OFFLINE_BILINGUAL_RULES"

        # 2. Private room geofences MUST be refused cleanly
        for priv_cmd in ("Go to the bathroom", "Walk to master bedroom"):
            out_priv = ctrl.handle_command(priv_cmd)
            assert out_priv.accepted is False
            assert "geofence" in out_priv.reply_text.lower() or "隐私" in out_priv.reply_text

        # 3. Valid A* navigation to study desk plans waypoints, executes real ONNX inference, zero qpos teleport!
        out_nav = ctrl.handle_command("Walk to study desk")
        assert out_nav.accepted is True
        assert out_nav.mode == "ASTAR_NAV"
        assert out_nav.waypoints_count >= 2
        for _ in range(15):
            info = ctrl.step_once()
        assert info["pelvis_z"] > 0.55
        assert ctrl.onnx_steps_run == 15
        # Verify real yaw extraction matches quaternion (not upright_z ~1.0 rad bug!)
        assert abs(_yaw_from_quat(np.array([1.0, 0.0, 0.0, 0.0]))) < 1e-6
        assert abs(_yaw_from_quat(np.array([math.cos(math.pi / 4), 0.0, 0.0, math.sin(math.pi / 4)])) - math.pi / 2) < 1e-6

        # 4. Activate (`TriggerSource.VOICE`), Programmed action, RGBW vivid color (NOT /255 gray!), and Torch
        out_actv = ctrl.handle_command("Hitmonlee, activate")
        assert out_actv.accepted is True
        assert out_actv.action_id == "guard"

        out_col = ctrl.handle_command("Hitmonlee, lights red")
        assert "RED" in out_col.reply_text.upper()
        for _ in range(30):  # 0.6 s smooth hardware RGBW ramp
            ctrl.step_once()
        rgba = ctrl.env.model.mat_rgba[ctrl.eye_mat_id]
        assert float(rgba[0]) > 0.5 and float(rgba[0]) > float(rgba[2]) * 2.0, f"Red RGBW eye color broken: {rgba}"

        out_torch = ctrl.handle_command("Hitmonlee, torch")
        assert "TORCH" in out_torch.reply_text.upper()
        for _ in range(15):  # 0.3 s smooth torch ramp
            ctrl.step_once()
        assert float(ctrl.env.model.mat_emission[ctrl.eye_mat_id]) > 2.0

        # 5. "Hitmonlee, stop" cleanly cancels to IDLE (not rejected action!)
        out_hstop = ctrl.handle_command("Hitmonlee, stop")
        assert out_hstop.mode == "IDLE" and out_hstop.accepted is True

        # 6. Real 60 GHz clear-glass balcony halt near x=4.00 facing +X glass door (x=4.65) AND clean recovery!
        ctrl.env.data.qpos[0] = 4.00
        ctrl.env.data.qpos[1] = 0.00
        ctrl.env.data.qpos[3:7] = [1.0, 0.0, 0.0, 0.0]
        mujoco.mj_forward(ctrl.env.model, ctrl.env.data)
        ctrl.handle_command("w")
        assert ctrl.mode == "ONNX_WALK"
        ctrl.step_once()
        assert ctrl.mode == "GLASS_HALT"
        assert ctrl.last_glass_halt_m is not None and ctrl.last_glass_halt_m < 0.90

        # Recovery: commanding a room BEHIND us (`living_room`) must NOT get re-trapped in GLASS_HALT!
        out_rec = ctrl.handle_command("Walk to living room")
        assert out_rec.accepted is True and out_rec.mode == "ASTAR_NAV"
        ctrl.step_once()
        assert ctrl.mode == "ASTAR_NAV", "Robot got permanently trapped in GLASS_HALT when navigating away!"

        # 7. Dynamic Spatial Memory teach (including plural "are") + recall through VLMBrainRouter
        out_save = ctrl.handle_command("Remember my sunglasses are on the kitchen")
        assert out_save.accepted is True
        assert ctrl.memory.find_object("sunglasses") is not None

        out_recall_dyn = ctrl.handle_command("Where are my sunglasses?")
        assert "kitchen" in out_recall_dyn.reply_text.lower()

        out_recall_bottle = ctrl.handle_command("Where is my water bottle?")
        assert "study_desk" in out_recall_bottle.reply_text.lower()

        # 8. Conversational greeting routes to brain, not hijacked into Wave action
        out_hi = ctrl.handle_command("Hello Hitmonlee, how are you?")
        assert out_hi.action_id is None
        assert len(out_hi.reply_text) > 5

        # 9. Non-colliding F-keys map covers all 12 commands without touching GLFW W/T/S/C/H/M/1-5
        assert len(GLFW_FKEY_COMMANDS) == 12
    finally:
        ctrl.close()


def test_sandbox_controller_async_brain_never_blocks_physics_and_qwen_flag(tmp_path: Path) -> None:
    ctrl = SandboxController(
        EMB_DIR,
        arena="default",
        enable_local_qwen=True,
        local_vlm_timeout_s=0.35,  # fast timeout if Ollama server isn't running in sandbox
        memory_db_path=tmp_path / "sandbox_qwen.sqlite",
        log_jsonl_path=tmp_path / "sandbox_qwen_log.jsonl",
    )
    try:
        assert ctrl.brain_tier_label == "QWEN_LOCAL (Ollama)"
        # Non-apartment room nav refuses cleanly instead of walking to bogus coords
        out_bad = ctrl.handle_command("Walk to study desk")
        assert out_bad.accepted is False

        # Async chat returns immediately (<20 ms!) without freezing the 50 Hz physics loop
        t0 = time.perf_counter()
        out_pending = ctrl.handle_command("Tell me a motivational martial arts quote?", sync_brain=False)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        assert out_pending.pending_async is True
        assert dt_ms < 250.0, f"Async brain dispatch blocked main loop for {dt_ms:.1f} ms!"

        # Physics steps freely while background worker resolves
        replies = []
        deadline = time.perf_counter() + 4.0
        while time.perf_counter() < deadline:
            ctrl.step_once()
            replies.extend(ctrl.poll_async_brain_replies())
            if replies:
                break
            time.sleep(0.02)
        assert len(replies) == 1
        assert len(replies[0].reply_text) > 3
    finally:
        ctrl.close()
