"""End-to-End Full-Stack Integration Test (Executes all 32 Physics-Backed Owner Playtest Scenarios)."""

from __future__ import annotations

from pathlib import Path

from pokebot.os.owner_playtest import run_owner_playtest

REPO_ROOT = Path(__file__).resolve().parents[2]
EMB_DIR = REPO_ROOT / "embodiments" / "106_hitmonlee"


def test_full_stack_32_scenario_physics_owner_playtest_passes() -> None:
    rep = run_owner_playtest(EMB_DIR)
    failed = [s for s in rep["scenarios"] if not s["passed"]]
    assert rep["all_passed"] is True, f"Failed owner playtest scenarios: {failed}"
    assert rep["scenarios_passed"] == "32/32"
