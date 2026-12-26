"""Sprint S6 Tests: PIN Lockout, 16-Thread Concurrency, Echo-Gated Barge-In, Singlish Planner & LeRobot v2."""

from __future__ import annotations

import concurrent.futures
import json
from pathlib import Path

import numpy as np

from pokebot.cognition import (
    ActionChunkQueue,
    DemoDatasetRecorder,
    DemoFrame,
    PersistentMemoryStore,
    VLAActionChunk,
    VLMBrainRouter,
)
from pokebot.hri.audio_pipeline import AudioInputEvent, AudioInteractionFSM, AudioState, MockTTSAdapter
from pokebot.common.capabilities import CapabilityRegistry
from pokebot.interfaces.companion_web import CompanionAppState, CompanionWebServer

REPO_ROOT = Path(__file__).resolve().parents[2]
EMB_DIR = REPO_ROOT / "embodiments" / "106_hitmonlee"


def test_pin_lockout_and_16_thread_concurrent_dashboard_stress(tmp_path: Path) -> None:
    state = CompanionAppState(
        EMB_DIR,
        memory_db=tmp_path / "stress.sqlite",
        owner_pin="106106",
        audit_log_path=tmp_path / "audit.jsonl",
        local_time_hhmm="14:00",
    )
    srv = CompanionWebServer(state, port=0)
    try:
        # 5 bad PIN attempts -> 6th returns 429 lockout!
        for _ in range(5):
            c, _, _ = srv.dispatch_http("POST", "/api/auth/login", {"pin": "000000"}, client_ip="10.0.0.9")
            assert c == 401
        c_lock, _, _ = srv.dispatch_http("POST", "/api/auth/login", {"pin": "106106"}, client_ip="10.0.0.9")
        assert c_lock == 429

        # 16-thread concurrent status + chat + wave stress test (zero SQLite/lock corruption!)
        def _worker(idx: int) -> bool:
            c1, _, _ = srv.dispatch_http("GET", "/api/status")
            c2, _, _ = srv.dispatch_http("POST", "/api/chat", {"text": f"hello {idx}"})
            c3, _, _ = srv.dispatch_http("POST", "/api/action", {"skill": "wave"})
            return c1 == 200 and c2 == 200 and c3 == 200

        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
            results = list(ex.map(_worker, range(32)))
        assert all(results)
    finally:
        state.close()


def test_audio_echo_gating_30ms_barge_in_and_singlish_mission_planning(tmp_path: Path) -> None:
    tts = MockTTSAdapter()
    fsm = AudioInteractionFSM(tts=tts, echo_gate_threshold=0.65)
    fsm.start_speaking("All actuators nominal, battery eighty five percent.")

    # Self-speaker echo WITH stop-words ("E-Stop", "asphalt") during SPEAKING MUST be suppressed (NO false SAFE_STOP!)
    o_echo = fsm.ingest_transcript(AudioInputEvent("E-Stop cleared on asphalt", speaker_echo_correlation=0.88, double_talk_detected=False))
    assert o_echo.accepted is False and o_echo.barge_in_stop is False and o_echo.state == AudioState.SPEAKING

    # Urgent Mandarin/English human double-talk barge-in MUST cut TTS in < 30 ms and emit SAFE_STOP!
    o_stop = fsm.ingest_transcript(AudioInputEvent("停下！Stop!", speaker_echo_correlation=0.75, double_talk_detected=True))
    assert o_stop.accepted is True and o_stop.barge_in_stop is True
    assert o_stop.detected_intent == "SAFE_STOP" and o_stop.cut_latency_ms < 30.0
    assert tts.is_playing is False and tts.cut_count == 1

    # Singlish + Mandarin compound command -> typed ChainSteps!
    caps = CapabilityRegistry.load(EMB_DIR)
    mem = PersistentMemoryStore(tmp_path / "wal_mem.sqlite")
    mem.add_episodic_memory("secret", "Temporary guest wifi passcode")
    assert mem.forget_episodic("passcode") == 1
    brain = VLMBrainRouter(caps, memory=mem)
    steps = brain.plan_mission_steps("Go desk lah, turn on torch, check bottle and report battery")
    skills = [s.skill_or_action for s in steps]
    assert skills == ["walk_omni", "torch_on", "wrist_inspect", "report_battery"]
    assert steps[0].target_room == "study_desk"

    # Privacy mode strips live camera encoding for VLM
    frame = np.full((32, 32, 3), 120, dtype=np.uint8)
    assert brain.encode_camera_frame_for_vlm(frame) is not None
    caps.set_privacy_mode(True)
    assert brain.encode_camera_frame_for_vlm(frame) is None
    mem.close()


def test_lerobot_v2_groot_modality_and_action_chunk_queue(tmp_path: Path) -> None:
    q = ActionChunkQueue(max_chunk_age_s=0.40)
    q.push_chunk(VLAActionChunk({"right_elbow": -0.16}, 0.85, 0.9, "openpi", 12.0, horizon_steps=8), now_s=1.0)
    assert q.remaining() == 8
    step0 = q.pop_step(now_s=1.05)
    assert step0 is not None and step0[0]["right_elbow"] < 0.0
    # Expired chunk (>0.40 s) safely returns None
    assert q.pop_step(now_s=1.50) is None

    rec = DemoDatasetRecorder(tmp_path / "lerobot_ds")
    rec.start_episode("ep_000001", "Inspect and fetch water bottle")
    for i in range(4):
        rec.append_frame(
            DemoFrame(
                i * 0.05,
                np.zeros(34, dtype=np.float32),
                np.zeros(34, dtype=np.float32),
                np.zeros(16, dtype=np.float32),
                np.zeros(6, dtype=np.float32),
                wrist_cam_rgb=np.zeros((32, 32, 3), dtype=np.uint8),
            )
        )
    rec.finish_and_save()
    meta_dir = tmp_path / "lerobot_ds" / "meta"
    assert (meta_dir / "info.json").exists()
    assert (meta_dir / "episodes.jsonl").exists()
    assert (meta_dir / "tasks.jsonl").exists()
    mod = json.loads((meta_dir / "modality.json").read_text(encoding="utf-8"))
    assert mod["state"]["right_arm"]["end"] == 28 and mod["video"]["wrist_right"]["original_key"] == "observation.images.wrist_right"
