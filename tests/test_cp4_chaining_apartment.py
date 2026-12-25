"""Tests for B4 Layer 1 Skill Router, Multi-Step Action Chainer, Auto-Dock & SG Apartment Arena (CP4)."""

from __future__ import annotations

from pathlib import Path

from pokebot_hardware import MuJoCoRobotHAL
from pokebot_runtime.action_chainer import ActionChainer, ChainStep
from pokebot_runtime.behavior_tree import PriorityBehaviorTree
from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.sensor_fusion import SensorFusionEngine
from pokebot_runtime.skill_router import AutoDockStateMachine, DockState, SkillRouter
from pokebot_runtime.world_io import MultiWaveClearance
from pokebot_training.apartment_arena import SG_APARTMENT_ROOMS, build_sg_apartment_arena_xml

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"


def test_skill_router_honest_gpu_gating_and_battery_swap_park() -> None:
    caps = CapabilityRegistry.load(EMB_DIR)
    router = SkillRouter(caps)

    # Programmed action & saved CPU RL pass
    assert router.dispatch("wave").status == "EXECUTED_FULL"
    assert router.dispatch("walk_omni").status == "EXECUTED_FULL"

    # GPU-only athletic skills are honestly gated while l1_gpu_athletic_rl_policies is False
    r_stairs = router.dispatch("stairs")
    assert r_stairs.status == "GATED_NEEDS_GPU_RL"

    # Kneeling battery-swap park pose gives rear -X hatch clearance
    r_swap = router.dispatch("battery_swap_park")
    assert r_swap.status == "EXECUTED_FULL"
    assert r_swap.target_joint_overrides_rad is not None
    assert "left_knee" in r_swap.target_joint_overrides_rad


def test_auto_dock_state_machine_lifecycle() -> None:
    sm = AutoDockStateMachine()
    assert sm.step(battery_soc_pct=12.0, dist_to_dock_m=2.0, charger_connected=False) == DockState.LOW_BATT_RTH
    assert sm.step(battery_soc_pct=11.0, dist_to_dock_m=0.30, charger_connected=False) == DockState.DOCK_ALIGN
    assert sm.step(battery_soc_pct=25.0, dist_to_dock_m=0.05, charger_connected=True) == DockState.CHARGING_DRIVE_INHIBIT
    assert sm.step(battery_soc_pct=95.0, dist_to_dock_m=0.05, charger_connected=True) == DockState.READY
    assert sm.step(battery_soc_pct=95.0, dist_to_dock_m=0.80, charger_connected=False) == DockState.UNDOCKED


def test_sg_apartment_arena_and_chainer_with_midchain_interrupt() -> None:
    caps = CapabilityRegistry.load(EMB_DIR)
    apt_xml = build_sg_apartment_arena_xml(EMB_DIR)
    assert apt_xml.exists()
    assert "bathroom" in SG_APARTMENT_ROOMS and SG_APARTMENT_ROOMS["bathroom"].is_private_geofence

    hal = MuJoCoRobotHAL(apt_xml)
    obs = hal.reset_stand()
    fusion = SensorFusionEngine(caps)
    chainer = ActionChainer(PriorityBehaviorTree(caps), SkillRouter(caps))

    rep_ok = chainer.execute_chain(
        "desk_chain",
        [
            ChainStep("s1", "walk_omni", target_room="study_desk", vx_mps=0.45),
            ChainStep("s2", "torch_on", target_room="study_desk"),
            ChainStep("s3", "wave", target_room="study_desk"),
            ChainStep("s4", "report_battery", target_room="study_desk"),
        ],
        lambda i, st: fusion.fuse(obs, MultiWaveClearance(), now_s=1.0 + i, target_room=st.target_room),
    )
    assert rep_ok.completed_all is True and rep_ok.steps_completed == 4

    rep_abort = chainer.execute_chain(
        "bathroom_abort",
        [
            ChainStep("s1", "walk_omni", target_room="hallway", vx_mps=0.40),
            ChainStep("s2", "walk_omni", target_room="bathroom", vx_mps=0.40),
        ],
        lambda i, st: fusion.fuse(obs, MultiWaveClearance(), now_s=5.0 + i, target_room=st.target_room),
    )
    assert rep_abort.completed_all is False and rep_abort.steps_completed == 1
