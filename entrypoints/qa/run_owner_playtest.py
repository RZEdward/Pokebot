"""Run the 32-Scenario Physics-Backed 'Real Owner Day-in-the-Life Playtest' across Layers L0 -> L4.

Usage:
    conda activate pokebot
    python entrypoints/qa/run_owner_playtest.py
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def main() -> int:
    from pokebot.os.owner_playtest import run_owner_playtest

    emb = REPO_ROOT / "embodiments" / "106_hitmonlee"
    rep = run_owner_playtest(emb)
    print(
        f"[OWNER-PLAYTEST] {rep['scenarios_passed']} PASS "
        f"(Active Today: {rep['active_today_count']}, Armed for GPU/HW: {rep['sim_verified_armed_count']})"
    )
    return 0 if rep["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
