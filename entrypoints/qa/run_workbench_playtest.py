"""Run the 3D Human Workbench Assembly & Field-Service Playtest.

Usage:
    conda activate pokebot
    python entrypoints/qa/run_workbench_playtest.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.factory.cli import main as factory_cli_main


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 3D Human Workbench Assembly & Field-Service Playtest")
    parser.add_argument("--robot", default="106_hitmonlee")
    args = parser.parse_args()

    emb = str(REPO_ROOT / "embodiments" / args.robot)
    return factory_cli_main(["playtest", emb])


if __name__ == "__main__":
    raise SystemExit(main())
