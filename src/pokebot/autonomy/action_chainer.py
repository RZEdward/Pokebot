"""Multi-Step Action Chainer with Live Layer 2 Safety Interruption (`action_chainer.py`).

Executes compound owner missions (e.g., "go to desk -> torch on -> wave -> report battery")
while ticking the Layer 2 `PriorityBehaviorTree` before EVERY step so mid-chain emergencies
(glass balcony hazard, private bathroom geofence, low battery auto-dock, E-stop) safely abort
or degrade the chain immediately.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from pokebot.autonomy.behavior_tree import BehaviorPriority, BTDecision, PendingCommand, PriorityBehaviorTree
from pokebot.autonomy.sensor_fusion import WorldState
from pokebot.control.skill_router import SkillDispatchResult, SkillRouter


@dataclass(frozen=True)
class ChainStep:
    step_id: str
    skill_or_action: str
    target_room: str | None = None
    vx_mps: float = 0.0
    caller_role: str = "owner"


@dataclass(frozen=True)
class ChainStepResult:
    step_id: str
    skill_or_action: str
    bt_decision: BTDecision
    dispatch_result: SkillDispatchResult | None
    completed: bool
    interrupted: bool


@dataclass(frozen=True)
class ChainExecutionReport:
    chain_id: str
    completed_all: bool
    aborted_reason: str | None
    steps_completed: int
    steps_total: int
    results: tuple[ChainStepResult, ...] = field(default_factory=tuple)


class ActionChainer:
    """Runs ordered multi-step missions under continuous Layer 2 Behavior Tree supervision."""

    def __init__(self, bt: PriorityBehaviorTree, router: SkillRouter) -> None:
        self.bt = bt
        self.router = router

    def execute_chain(
        self,
        chain_id: str,
        steps: list[ChainStep],
        state_provider: Callable[[int, ChainStep], WorldState],
    ) -> ChainExecutionReport:
        results: list[ChainStepResult] = []
        aborted_reason: str | None = None

        for idx, step in enumerate(steps):
            state = state_provider(idx, step)
            cmd = PendingCommand(
                command_id=f"{chain_id}:{step.step_id}",
                skill_or_action=step.skill_or_action,
                layer_origin="USER",
                caller_role=step.caller_role,
                target_room=step.target_room,
                vx_mps=step.vx_mps,
            )
            dec = self.bt.tick(state, user_cmd=cmd)

            # High-priority safety override or rejection interrupts/aborts the chain cleanly!
            if dec.priority <= BehaviorPriority.P2_GLASS_OR_GEOFENCE_HALT or dec.mode in ("AUTO_DOCK", "REJECTED"):
                results.append(
                    ChainStepResult(
                        step_id=step.step_id,
                        skill_or_action=step.skill_or_action,
                        bt_decision=dec,
                        dispatch_result=None,
                        completed=False,
                        interrupted=True,
                    )
                )
                aborted_reason = f"Step '{step.step_id}' blocked by L2 ({dec.mode}): {dec.reason_en}"
                break

            disp = self.router.dispatch(
                dec.selected_skill,
                battery_soc_pct=state.battery_soc_pct,
                charger_connected=state.charger_connected,
            )
            ok = disp.status in ("EXECUTED_FULL", "EXECUTED_REDUCED")
            results.append(
                ChainStepResult(
                    step_id=step.step_id,
                    skill_or_action=step.skill_or_action,
                    bt_decision=dec,
                    dispatch_result=disp,
                    completed=ok,
                    interrupted=not ok,
                )
            )
            if not ok:
                aborted_reason = f"Step '{step.step_id}' not executed ({disp.status}): {disp.detail}"
                break

        completed_n = sum(1 for r in results if r.completed)
        return ChainExecutionReport(
            chain_id=chain_id,
            completed_all=(completed_n == len(steps) and aborted_reason is None),
            aborted_reason=aborted_reason,
            steps_completed=completed_n,
            steps_total=len(steps),
            results=tuple(results),
        )
