"""Checkpoint 2 — Honest Un-Cheated RL Framework Verifier & Evaluation Entrypoint.

Usage:
    conda activate pokebot
    python entrypoints/training/run_rl_framework_verify.py --verify-framework   # Fast (<25s) 9-env check, zero fake passes
    python entrypoints/training/run_rl_framework_verify.py --record-videos      # Re-record MP4s for passing saved policies

For real multi-million-step RL training on a Cloud GPU (RunPod / Lambda / Vast.ai RTX 4090 / A100):
    python tools/training/train_cp2_gpu.py --skill all --n-envs 32 --steps 2000000 --device cuda
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify & evaluate Checkpoint 2 honest 9-skill RL framework")
    parser.add_argument("--robot", default="106_hitmonlee")
    parser.add_argument("--skills", nargs="*", default=None, help="Optional subset of skill IDs to check")
    parser.add_argument(
        "--verify-framework",
        action="store_true",
        help="Fast (<25s) zero-training check of all 9 un-cheated arenas + saved PPO policies (default)",
    )
    parser.add_argument(
        "--record-videos",
        action="store_true",
        help="Re-record Tier 1A PBR MuJoCo MP4 videos for policies that pass strict criteria",
    )
    args = parser.parse_args()

    from pokebot.sim.training.checkpoint2_rl import verify_checkpoint2_framework

    emb = REPO_ROOT / "embodiments" / args.robot
    rep = verify_checkpoint2_framework(
        emb,
        skills=args.skills,
        record_passed_videos=bool(args.record_videos),
    )
    print(
        f"[CP2] FRAMEWORK READY: {rep['framework_ready_count']} | "
        f"STRICT PASS: {rep['skills_passed']} | "
        f"AWAITING GPU RL: {rep['skills_awaiting_gpu_rl']} | "
        f"({rep['elapsed_s']}s)"
    )
    return 0 if rep["framework_ready_all"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
