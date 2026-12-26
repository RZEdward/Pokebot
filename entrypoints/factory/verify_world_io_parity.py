"""Run the World-Interaction Hardware Stack Audit (360° Sensors, Power Rails, MuJoCo Parity) & render Sheet 7.

Usage:
    conda activate pokebot
    python entrypoints/factory/verify_world_io_parity.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.sim.training.world_io_audit import audit_world_interaction_io


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit World-Interaction Hardware Stack & Render Sheet 7")
    parser.add_argument("--robot", default="106_hitmonlee")
    args = parser.parse_args()

    emb = REPO_ROOT / "embodiments" / args.robot
    rep = audit_world_interaction_io(emb, render_sheet=True)
    print(f"[WorldIOAudit] all_pass={rep['all_pass']} | mass={rep['bom_mass_kg']} vs {rep['mjcf_mass_kg']} kg ({rep['mass_parity_error_pct']}%)")
    print(f"[WorldIOAudit] 360° coverage={rep['coverage_360_pct']}")
    print(f"[WorldIOAudit] Sheet 7 -> {rep.get('sheet7_path')}")
    return 0 if rep["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
