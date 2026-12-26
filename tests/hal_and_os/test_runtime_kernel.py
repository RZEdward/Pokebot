"""Tests for B1 Runtime Kernel: Fail-Closed Capabilities, Privacy/Quiet-Hours, Atomic Rollback & Black-Box."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from pokebot.common.capabilities import CapabilityDisabledError, CapabilityRegistry
from pokebot.common.event_bus import FlightRecorder, RuntimeEventBus

REPO_ROOT = Path(__file__).resolve().parents[2]
EMB_DIR = REPO_ROOT / "embodiments" / "106_hitmonlee"


def test_hitmonlee_capabilities_fail_closed_defaults() -> None:
    reg = CapabilityRegistry.load(EMB_DIR)
    assert reg.robot_id == "106_hitmonlee"
    assert reg.hal_backend == "mujoco"
    # Active today on laptop CPU
    assert reg.is_enabled("l0_mujoco_hal") is True
    assert reg.is_enabled("l1_programmed_actions") is True
    assert reg.is_enabled("l2_stimulus_behavior_tree") is True
    # Fail-closed inactive until GPU / local LLM / real hardware arrives
    assert reg.is_enabled("l0_robstride_can_hw") is False
    assert reg.is_enabled("l1_gpu_athletic_rl_policies") is False
    assert reg.is_enabled("l3_vla_remote_endpoint") is False
    assert reg.is_enabled("l4_local_vlm_gguf") is False
    assert reg.is_enabled("l4_autonomous_free_will") is False
    assert reg.is_enabled("nonexistent_flag") is False

    with pytest.raises(CapabilityDisabledError):
        reg.require("l0_robstride_can_hw")


def test_privacy_mode_hard_blocks_cloud_and_vla() -> None:
    reg = CapabilityRegistry.load(EMB_DIR)
    reg.set_enabled("l4_cloud_vlm_api", True)
    reg.set_enabled("l4_live_web_research", True)
    reg.set_enabled("l3_vla_remote_endpoint", True)
    assert reg.is_enabled("l4_cloud_vlm_api") is True

    reg.set_privacy_mode(True)
    assert reg.is_enabled("l4_cloud_vlm_api") is False
    assert reg.is_enabled("l4_live_web_research") is False
    assert reg.is_enabled("l3_vla_remote_endpoint") is False
    # Offline safety & local programmed actions remain enabled!
    assert reg.is_enabled("l2_stimulus_behavior_tree") is True


def test_quiet_hours_overnight_window_and_owner_auth() -> None:
    reg = CapabilityRegistry.load(EMB_DIR)
    assert reg.is_quiet_hours("23:15") is True
    assert reg.is_quiet_hours("06:45") is True
    assert reg.is_quiet_hours("14:00") is False
    assert reg.requires_owner_auth("hayyaa") is True
    assert reg.requires_owner_auth("wave") is False
    assert "bathroom" in reg.private_geofence_rooms()


def test_atomic_save_and_last_known_good_rollback(tmp_path: Path) -> None:
    src = EMB_DIR / "spec" / "capabilities.json"
    dst = tmp_path / "capabilities.json"
    shutil.copy2(src, dst)

    reg = CapabilityRegistry.load(dst)
    reg.mark_last_known_good()
    orig_rev = reg.config_revision

    reg.set_enabled("l4_autonomous_free_will", True)
    reg.save_atomic()
    reloaded = CapabilityRegistry.load(dst)
    assert reloaded.is_enabled("l4_autonomous_free_will") is True
    assert reloaded.config_revision == orig_rev + 1

    # Simulate POST failure -> automatic rollback to last_known_good
    assert reloaded.rollback_to_last_known_good() is True
    assert reloaded.is_enabled("l4_autonomous_free_will") is False
    assert reloaded.config_revision == orig_rev


def test_event_bus_and_blackbox_incident_dump(tmp_path: Path) -> None:
    log_p = tmp_path / "flight.jsonl"
    inc_p = tmp_path / "incident_estop.jsonl"
    bus = RuntimeEventBus(FlightRecorder(log_p, ring_size=64))
    seen: list[str] = []
    bus.subscribe("l0.", lambda ev: seen.append(ev.topic))

    bus.publish("l0.estop", source="bms_estop", severity="CRITICAL", payload={"latency_ms": 4.2})
    bus.publish("l2.stimulus", source="stimulus_matrix", payload={"stimulus": "glass_hazard"})

    assert seen == ["l0.estop"]
    assert len(log_p.read_text(encoding="utf-8").splitlines()) == 2
    bus.recorder.dump_incident(inc_p, reason="rf_estop_triggered")
    lines = [json.loads(x) for x in inc_p.read_text(encoding="utf-8").splitlines()]
    assert lines[0]["meta"] == "pokebot_blackbox_incident"
    assert lines[0]["event_count"] == 2
