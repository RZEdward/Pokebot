"""Backward-compatible alias to `pokebot sandbox` / `entrypoints/sandbox_arena.py`.

Usage:
    conda activate pokebot
    python entrypoints/voice_arena.py --arena sg_apartment
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.sim.sandbox_arena import launch_sandbox_arena


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch Pokebot 60 FPS Live 3D Voice & Sandbox Arena")
    parser.add_argument("--robot", default="hitmonlee_v2")
    parser.add_argument("--arena", default="sg_apartment")
    parser.add_argument("--lang", default="bilingual", choices=("en", "zh", "bilingual", "auto"))
    parser.add_argument("--no-mic", action="store_true")
    parser.add_argument("--no-tts", action="store_true")
    parser.add_argument("--whisper-model", default="auto")
    parser.add_argument("--full-mesh", action="store_true")
    parser.add_argument("--qwen", action="store_true")
    args = parser.parse_args()
    launch_sandbox_arena(
        REPO_ROOT / "embodiments" / args.robot,
        arena=args.arena,
        language=args.lang,
        enable_mic=not args.no_mic,
        enable_tts=not args.no_tts,
        whisper_model=args.whisper_model,
        use_lod=not args.full_mesh,
        enable_local_qwen=(True if args.qwen else None),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
