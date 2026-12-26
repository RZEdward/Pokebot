"""Tests for B6 Layer 4 Companion Brain: 3-Pillar SQLite Memory, VLM Router, Web Tools & Free Will."""

from __future__ import annotations

from pathlib import Path

from pokebot_brain import (
    FreeWillDriveLoop,
    PersistentMemoryStore,
    VLMBrainRouter,
    WebToolRegistry,
)
from pokebot_hardware import MuJoCoRobotHAL
from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.dialogue import LanguageMode
from pokebot_runtime.sensor_fusion import SensorFusionEngine
from pokebot_runtime.world_io import MultiWaveClearance

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"
EMB_XML = EMB_DIR / "build" / "hitmonlee_v2_metallic_interactive.xml"


def test_three_pillar_persistent_memory(tmp_path: Path) -> None:
    mem = PersistentMemoryStore(tmp_path / "hitmonlee_memory.sqlite")
    mem.remember_object_location("water_bottle", "study_desk", (2.8, 1.5, 0.84), 0.95)
    mem.add_episodic_memory("preference", "Ross prefers bilingual Mandarin and English replies for practice.", importance=0.9)
    mem.add_episodic_memory("routine", "Morning briefing around 08:00 SGT with Singapore weather and MRT status.", importance=0.8)
    mem.remember_procedure("fetch_bottle", "Use 4.2 N smooth-glass grip on blue bottle", demo_episode_id="ep_0001", recommended_grip_n=4.2)

    obj = mem.find_object("water_bottle")
    assert obj is not None and obj.room_id == "study_desk"
    recalled = mem.recall_episodic("Mandarin practice preference", top_k=2)
    assert len(recalled) >= 1 and "Mandarin" in recalled[0].content
    proc = mem.get_procedure("fetch_bottle")
    assert proc is not None and proc.recommended_grip_n == 4.2
    assert mem.summary_counts() == {"spatial_objects": 1, "episodic_memories": 2, "procedural_skills": 1}
    mem.close()


def test_vlm_router_memory_tools_and_privacy_gate(tmp_path: Path) -> None:
    caps = CapabilityRegistry.load(EMB_DIR)
    mem = PersistentMemoryStore(tmp_path / "mem.sqlite")
    mem.remember_object_location("water_bottle", "study_desk")
    tools = WebToolRegistry(caps)
    brain = VLMBrainRouter(caps, memory=mem, tools=tools)

    # Spatial memory lookup in bilingual mode
    r_obj = brain.respond("Where is my water_bottle?", language=LanguageMode.BILINGUAL)
    assert "study_desk" in r_obj.reply.en and r_obj.tier_used == "memory_tool_offline"

    # Morning briefing weather tool fails closed when l4_live_web_research=false, succeeds with explicit sim mock!
    r_wx_closed = brain.respond("Give me the Singapore weather briefing", language=LanguageMode.BILINGUAL)
    assert r_wx_closed.tool_invoked == "weather_singapore" and "Offline" in r_wx_closed.reply.en
    r_wx = brain.respond("Give me the Singapore weather briefing", language=LanguageMode.BILINGUAL, allow_tool_sim_mock=True)
    assert r_wx.tool_invoked == "weather_singapore" and "Singapore" in r_wx.reply.en

    # Privacy mode hard-mutes web research tools!
    caps.set_privacy_mode(True)
    tr_blocked = tools.call_tool("web_search", {"query": "test"}, is_online=True)
    assert tr_blocked.ok is False and tr_blocked.data.get("blocked_by") == "privacy_mode"
    caps.set_privacy_mode(False)
    mem.close()


def test_free_will_loop_fail_closed_quiet_hours_and_safe_roam() -> None:
    caps = CapabilityRegistry.load(EMB_DIR)
    hal = MuJoCoRobotHAL(EMB_XML)
    obs = hal.reset_stand()
    fusion = SensorFusionEngine(caps)
    fw = FreeWillDriveLoop(caps)

    st_day = fusion.fuse(obs, MultiWaveClearance(), now_s=1.0, local_time_hhmm="14:00", current_room="living_room")
    # Fail-closed by default (l4_autonomous_free_will is False)
    assert fw.propose_next_action(st_day, idle_seconds=30.0) is None

    # Enable autonomous free-will explicitly -> proposes safe non-private room!
    caps.set_enabled("l4_autonomous_free_will", True)
    prop = fw.propose_next_action(st_day, idle_seconds=30.0)
    assert prop is not None
    assert prop.target_room not in caps.private_geofence_rooms()

    # Quiet hours (23:15 SGT) suppresses free-will completely even when enabled!
    st_night = fusion.fuse(obs, MultiWaveClearance(), now_s=2.0, local_time_hhmm="23:15", current_room="living_room")
    assert fw.propose_next_action(st_night, idle_seconds=60.0) is None
