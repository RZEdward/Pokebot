"""Checkpoint 2 — Train, Evaluate & Render Hitmonlee V2 9-Skill Learned RL Suite.

Usage:
    conda activate pokebot
    python entrypoints/train_checkpoint2.py                  # Run all 9 skills (fast 24k PPO)
    python entrypoints/train_checkpoint2.py --mode full      # Deep PPO training (120k steps)
    python entrypoints/train_checkpoint2.py --skills walk_omni siuuu_spin dojo_combat
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def main() -> int:
    parser = argparse.ArgumentParser(description="Train & evaluate Checkpoint 2 9-skill RL suite")
    parser.add_argument("--robot", default="hitmonlee_v2")
    parser.add_argument("--mode", choices=["fast", "full"], default="fast", help="fast=24k PPO steps, full=120k PPO steps")
    parser.add_argument("--skills", nargs="*", default=None, help="Optional subset of skill IDs to run")
    parser.add_argument("--retrain", action="store_true", help="Force retraining even if saved PPO policy exists")
    args = parser.parse_args()

    from pokebot_training.checkpoint2_rl import run_checkpoint2_suite

    emb = REPO_ROOT / "embodiments" / args.robot
    steps = 120000 if args.mode == "full" else 24000
    rep = run_checkpoint2_suite(emb, skills=args.skills, ppo_timesteps=steps, force_retrain=args.retrain)
    print(f"[CP2] COMPLETE: {rep['skills_passed']} PASS (all_passed={rep['all_passed']})")
    return 0 if rep["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
