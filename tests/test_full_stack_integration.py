"""End-to-End Full-Stack Integration Test (Executes all 28 Real Owner Day-in-the-Life Scenarios)."""

from __future__ import annotations

from pathlib import Path

from pokebot_os.owner_playtest import run_owner_playtest

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"


def test_full_stack_28_scenario_owner_playtest_passes() -> None:
    rep = run_owner_playtest(EMB_DIR)
    failed = [s for s in rep["scenarios"] if not s["passed"]]
    assert rep["all_passed"] is True, f"Failed owner playtest scenarios: {failed}"
    assert rep["scenarios_passed"] == "28/28"
