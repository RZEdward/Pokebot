"""Launch the live 60 FPS Full-Stack 3D MuJoCo Sandbox Arena (Voice, A* Nav, ONNX Walk & Qwen Brain).

Usage:
    conda activate pokebot
    python entrypoints/runtime/launch_sandbox_arena.py
    python entrypoints/runtime/launch_sandbox_arena.py --arena sg_apartment --lang bilingual
    python entrypoints/runtime/launch_sandbox_arena.py --arena default --no-mic
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.sim.sandbox_arena import launch_sandbox_arena


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch Pokebot Full-Stack 3D MuJoCo Sandbox Arena")
    parser.add_argument("--robot", default="106_hitmonlee", help="Embodiment folder under embodiments/ (default: 106_hitmonlee)")
    parser.add_argument(
        "--arena",
        default="sg_apartment",
        help="Arena preset: sg_apartment (default), default, dojo, sg_marina_bay, hk_midlevels, tokyo_shibuya",
    )
    parser.add_argument("--lang", default="bilingual", choices=("en", "zh", "bilingual", "auto"), help="Dialogue language mode")
    parser.add_argument("--no-mic", action="store_true", help="Disable live laptop microphone (mic is ON by default)")
    parser.add_argument("--no-tts", action="store_true", help="Disable laptop speaker voice replies")
    parser.add_argument("--whisper-model", default="auto", help="Offline Whisper model: auto, tiny, base, small")
    parser.add_argument("--full-mesh", action="store_true", help="Use raw 2.17M-tri CAD meshes instead of fast LOD meshes")
    parser.add_argument("--qwen", action="store_true", help="Enable local Ollama Qwen 2.5 brain for this sandbox session")
    args = parser.parse_args()

    emb_dir = REPO_ROOT / "embodiments" / args.robot
    launch_sandbox_arena(
        emb_dir,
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
