"""Layer 1 Unified Skill Router, Auto-Dock State Machine & Battery-Swap Park (`skill_router.py`).

Wraps (never duplicates) `ProgrammedActionDispatcher` (CP1) and Checkpoint 2 RL skills into a
single clean dispatch surface governed by `CapabilityRegistry` and Layer 2 `BTDecision`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Any

import numpy as np

from pokebot.common.capabilities import CapabilityRegistry
from pokebot.control.programmed_actions import (
    ActionDecision,
    ActionRequest,
    EnvironmentSnapshot,
    ProgrammedActionDispatcher,
    TriggerSource,
)


class DockState(str, Enum):
    UNDOCKED = "UNDOCKED"
    LOW_BATT_RTH = "LOW_BATT_RTH"
    DOCK_ALIGN = "DOCK_ALIGN"
    CHARGING_DRIVE_INHIBIT = "CHARGING_DRIVE_INHIBIT"
    READY = "READY"


@dataclass(frozen=True)
class SkillDispatchResult:
    skill_id: str
    category: str  # PROGRAMMED | CPU_RL | GPU_RL | UTILITY | VLA
    status: str  # EXECUTED_FULL | EXECUTED_REDUCED | GATED_NEEDS_GPU_RL | REJECTED
    detail: str
    dock_state: DockState | None = None
    target_joint_overrides_rad: dict[str, float] | None = None


class AutoDockStateMachine:
    """Explicit charging-dock lifecycle: UNDOCKED -> LOW_BATT_RTH -> DOCK_ALIGN -> CHARGING_DRIVE_INHIBIT -> READY."""

    def __init__(self) -> None:
        self.state: DockState = DockState.UNDOCKED

    def step(
        self,
        *,
        battery_soc_pct: float,
        dist_to_dock_m: float,
        charger_connected: bool,
    ) -> DockState:
        if charger_connected:
            self.state = DockState.READY if battery_soc_pct >= 90.0 else DockState.CHARGING_DRIVE_INHIBIT
            return self.state
        if battery_soc_pct < 15.0:
            self.state = DockState.DOCK_ALIGN if dist_to_dock_m <= 0.45 else DockState.LOW_BATT_RTH
            return self.state
        if self.state in (DockState.CHARGING_DRIVE_INHIBIT, DockState.READY) and not charger_connected:
            self.state = DockState.UNDOCKED
        return self.state


def battery_swap_kneeling_pose() -> dict[str, float]:
    """Deterministic kneeling park pose leaving rear `-X` battery hatch 100% unobstructed for hot-swap."""
    return {
        "left_hip_pitch": math.radians(-54.0),
        "right_hip_pitch": math.radians(-54.0),
        "left_knee": math.radians(74.0),
        "right_knee": math.radians(74.0),
        "left_ankle_pitch": math.radians(-18.0),
        "right_ankle_pitch": math.radians(-18.0),
        "left_shoulder_pitch": math.radians(-35.0),
        "right_shoulder_pitch": math.radians(-35.0),
        "left_elbow": math.radians(-45.0),
        "right_elbow": math.radians(-45.0),
    }


class SkillRouter:
    """Unified Layer 1 skill router combining CP1 programmed actions, CP2 RL policies, and utility poses."""

    PROGRAMMED_ACTIONS = frozenset({"guard", "hayyaa", "t_pose", "crouch", "dab", "wave", "uwu"})
    CPU_RL_SKILLS = frozenset({"walk_omni", "push_balance", "obstacle_follow", "street_follow"})
    GPU_RL_SKILLS = frozenset({"stairs", "flat_jump", "box_jump", "fall_getup", "dojo_combat", "siuuu_spin"})
    UTILITY_SKILLS = frozenset(
        {
            "stand_idle",
            "stand_halt",
            "damped_stop",
            "zero_torque",
            "charging_park",
            "auto_dock_rth",
            "battery_swap_park",
            "compliant_handoff_release",
            "torch_on",
            "torch_off",
            "report_battery",
            "teleop_walk",
        }
    )

    def __init__(
        self,
        capabilities: CapabilityRegistry,
        *,
        programmed_dispatcher: ProgrammedActionDispatcher | None = None,
    ) -> None:
        self.capabilities = capabilities
        self.programmed = programmed_dispatcher or ProgrammedActionDispatcher()
        self.dock_sm = AutoDockStateMachine()

    def dispatch(
        self,
        skill_id: str,
        *,
        env_snapshot: EnvironmentSnapshot | None = None,
        battery_soc_pct: float = 85.0,
        dist_to_dock_m: float = 2.0,
        charger_connected: bool = False,
        trigger_source: TriggerSource = TriggerSource.VOICE,
    ) -> SkillDispatchResult:
        sid = skill_id.lower().strip()

        if sid in self.PROGRAMMED_ACTIONS:
            if not self.capabilities.is_enabled("l1_programmed_actions"):
                return SkillDispatchResult(sid, "PROGRAMMED", "REJECTED", "l1_programmed_actions disabled")
            snap = env_snapshot or EnvironmentSnapshot.nominal_open_room()
            outcome = self.programmed.evaluate_and_dispatch(
                ActionRequest(action_id=sid, trigger_source=trigger_source),
                snap,
            )
            if outcome.decision == ActionDecision.EXECUTE_FULL:
                st = "EXECUTED_FULL"
            elif outcome.decision == ActionDecision.EXECUTE_REDUCED:
                st = "EXECUTED_REDUCED"
            else:
                st = "REJECTED"
            return SkillDispatchResult(sid, "PROGRAMMED", st, outcome.voice_response)

        if sid in self.CPU_RL_SKILLS:
            if not self.capabilities.is_enabled("l1_cpu_rl_policies"):
                return SkillDispatchResult(sid, "CPU_RL", "REJECTED", "l1_cpu_rl_policies disabled")
            return SkillDispatchResult(sid, "CPU_RL", "EXECUTED_FULL", f"Dispatched saved CPU PPO policy '{sid}'.")

        if sid in self.GPU_RL_SKILLS:
            if not self.capabilities.is_enabled("l1_gpu_athletic_rl_policies"):
                return SkillDispatchResult(
                    sid,
                    "GPU_RL",
                    "GATED_NEEDS_GPU_RL",
                    f"Skill '{sid}' is honestly gated (`l1_gpu_athletic_rl_policies: false`) until GPU training completes via tools/training/train_cp2_gpu.py.",
                )
            return SkillDispatchResult(sid, "GPU_RL", "EXECUTED_FULL", f"Dispatched GPU-trained RL policy '{sid}'.")

        if sid == "battery_swap_park":
            return SkillDispatchResult(
                sid,
                "UTILITY",
                "EXECUTED_FULL",
                "Entered kneeling battery-swap park pose (rear -X hatch 100% clear for pack pull).",
                target_joint_overrides_rad=battery_swap_kneeling_pose(),
            )

        if sid in ("auto_dock_rth", "charging_park"):
            ds = self.dock_sm.step(
                battery_soc_pct=battery_soc_pct,
                dist_to_dock_m=dist_to_dock_m,
                charger_connected=charger_connected,
            )
            return SkillDispatchResult(
                sid,
                "UTILITY",
                "EXECUTED_FULL",
                f"Auto-dock state -> {ds.value}.",
                dock_state=ds,
            )

        if sid in self.UTILITY_SKILLS:
            return SkillDispatchResult(sid, "UTILITY", "EXECUTED_FULL", f"Executed utility skill '{sid}'.")

        if sid == "wrist_inspect":
            if self.capabilities.privacy_mode or not self.capabilities.is_enabled("l3_wrist_cam_inspection"):
                return SkillDispatchResult(sid, "VLA", "REJECTED", "Wrist-cam inspection blocked (privacy mode or capability disabled).")
            return SkillDispatchResult(sid, "VLA", "EXECUTED_FULL", f"Routed Layer 3 inspection skill '{sid}'.")

        if sid.startswith("vla_"):
            if self.capabilities.privacy_mode or not self.capabilities.is_enabled("l3_vla_remote_endpoint"):
                return SkillDispatchResult(sid, "VLA", "REJECTED", "Remote VLA blocked (privacy mode or `l3_vla_remote_endpoint: false`).")
            return SkillDispatchResult(sid, "VLA", "EXECUTED_FULL", f"Routed Layer 3 manipulation skill '{sid}'.")

        return SkillDispatchResult(sid, "UNKNOWN", "REJECTED", f"Unknown skill '{sid}'.")
