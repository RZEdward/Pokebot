"""Tier 1B — Render any MuJoCo Physics Rollout in Photorealistic Blender Cycles.

Usage:
    conda activate pokebot
    python entrypoints/factory/render_cycles_replay.py --bundle path/to/rollout.npz --out path/to/demo_cycles.mp4
    python entrypoints/factory/render_cycles_replay.py --demo guard --samples 20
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
    parser = argparse.ArgumentParser(description="Render a MuJoCo physics trajectory in Blender Cycles")
    parser.add_argument("--robot", default="106_hitmonlee")
    parser.add_argument("--bundle", default="", help="Path to an existing replay .npz bundle")
    parser.add_argument("--demo", choices=["", "guard", "hayyaa", "uwu"], default="", help="Quick built-in physics rollout to record & render")
    parser.add_argument("--out", default="", help="Output MP4 path")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--stride", type=int, default=1)
    args = parser.parse_args()

    from pokebot.factory.render.render_mujoco_cycles import export_mujoco_replay_bundle, render_cycles_replay_video

    emb = REPO_ROOT / "embodiments" / args.robot
    xml_p = emb / "build" / f"{args.robot}_metallic.xml"

    if args.bundle:
        bundle_p = Path(args.bundle).resolve()
        out_mp4 = Path(args.out).resolve() if args.out else bundle_p.with_suffix(".mp4")
    elif args.demo:
        import numpy as np
        from pokebot.sim.training.programmed_actions_sim import record_action_qpos_trajectory

        qpos_seq, fps = record_action_qpos_trajectory(emb, args.demo, fps=20)
        bundle_p = emb / "reports" / "videos" / f"cycles_replay_{args.demo}.npz"
        out_mp4 = Path(args.out).resolve() if args.out else emb / "reports" / "videos" / f"cycles_replay_{args.demo}.mp4"
        export_mujoco_replay_bundle(
            xml_p,
            qpos_seq,
            bundle_p,
            fps=fps,
            title=f"Hitmonlee V2 — {args.demo.upper()} (MuJoCo 500 Hz -> Cycles)",
            subtitle="Exact MuJoCo Physics FK -> 72-Part CAD Satin-Bronze Cycles Studio",
        )
    else:
        parser.print_help()
        return 1

    mp4, strip = render_cycles_replay_video(
        bundle_p,
        out_mp4,
        width=args.width,
        height=args.height,
        samples=args.samples,
        frame_stride=args.stride,
    )
    print(f"[CyclesReplay] MP4:   {mp4}")
    print(f"[CyclesReplay] Strip: {strip}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
