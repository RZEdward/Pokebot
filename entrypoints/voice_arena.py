"""Launch the live 60 FPS 3D MuJoCo Voice & Mandarin Arena (hands-free mic ON by default).

Usage:
    conda activate pokebot
    python entrypoints/voice_arena.py
    python entrypoints/voice_arena.py --robot hitmonlee_v2 --arena default --lang bilingual
    python entrypoints/voice_arena.py --no-mic
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot_training.interactive_voice_arena import launch_interactive_voice_arena


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch Pokebot 60 FPS 3D Voice & Mandarin Arena")
    parser.add_argument("--robot", default="hitmonlee_v2", help="Embodiment folder under embodiments/ (default: hitmonlee_v2)")
    parser.add_argument("--arena", default="default", help="Arena preset name (default: default)")
    parser.add_argument("--lang", default="bilingual", choices=("en", "zh", "bilingual", "auto"), help="Dialogue language mode")
    parser.add_argument("--no-mic", action="store_true", help="Disable live laptop microphone (mic is ON by default)")
    parser.add_argument("--no-tts", action="store_true", help="Disable laptop speaker voice replies")
    parser.add_argument("--whisper-model", default="auto", help="Offline Whisper model: auto, tiny, base, small")
    parser.add_argument("--full-mesh", action="store_true", help="Use raw 2.17M-tri CAD meshes instead of fast LOD meshes")
    args = parser.parse_args()

    emb_dir = REPO_ROOT / "embodiments" / args.robot
    launch_interactive_voice_arena(
        emb_dir,
        arena=args.arena,
        language=args.lang,
        enable_mic=not args.no_mic,
        enable_tts=not args.no_tts,
        whisper_model=args.whisper_model,
        use_lod=not args.full_mesh,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
