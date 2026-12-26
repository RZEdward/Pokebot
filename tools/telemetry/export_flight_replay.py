"""Standalone Offline Black-Box Flight Replay CLI (`tools/telemetry/export_flight_replay.py`).

Thin CLI wrapper around `pokebot.os.flight_replay.build_flight_replay_html`.

Usage:
    conda activate pokebot
    python tools/telemetry/export_flight_replay.py --npz logs/incidents/<file>.npz --out logs/incidents/flight_replay.html
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.os.flight_replay import build_flight_replay_html


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate standalone HTML flight replay from black-box .npz")
    parser.add_argument("--npz", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    p = build_flight_replay_html(args.npz, args.out)
    print(f"[REPLAY] Generated flight replay HTML -> {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
