"""Render the cinematic low-light 'Hitmonlee, Activate' Blender Cycles MP4 with wake-cry audio.

Usage:
    conda activate pokebot
    python entrypoints/factory/render_activate_video.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.factory.render.render_activate_video import render_activate_lowlight_video


def main() -> int:
    parser = argparse.ArgumentParser(description="Render low-light Activate Cycles MP4 with synchronized wake cry")
    parser.add_argument("--robot", default="106_hitmonlee")
    parser.add_argument("--fps", type=int, default=16)
    parser.add_argument("--duration", type=float, default=4.2)
    parser.add_argument("--samples", type=int, default=12)
    args = parser.parse_args()

    emb = REPO_ROOT / "embodiments" / args.robot
    mp4, strip = render_activate_lowlight_video(emb, fps=args.fps, duration_s=args.duration, samples=args.samples)
    print(f"[ActivateVideo] MP4:   {mp4}")
    print(f"[ActivateVideo] Strip: {strip}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
