"""Run the 10-scenario Programmed Actions physics verification & showcase MP4 render.

Usage:
    conda activate pokebot
    python entrypoints/factory/render_actions_showcase.py
    python entrypoints/factory/render_actions_showcase.py --robot 106_hitmonlee --no-video
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.interfaces.site_builder import generate_factory_hub_html, generate_training_dashboard_html
from pokebot.sim.training.programmed_actions_sim import run_programmed_actions_showcase


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Programmed Actions MuJoCo physics & showcase render")
    parser.add_argument("--robot", default="106_hitmonlee")
    parser.add_argument("--no-video", action="store_true")
    args = parser.parse_args()

    emb = REPO_ROOT / "embodiments" / args.robot
    rep = run_programmed_actions_showcase(emb, render_video=not args.no_video)
    generate_training_dashboard_html(emb, REPO_ROOT / "docs" / "training" / "training-dashboard.html")
    generate_factory_hub_html(REPO_ROOT, embodiment_id=emb.name)
    print(f"[ProgrammedActions] passed={rep['passed']} | {rep['summary']}")
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
