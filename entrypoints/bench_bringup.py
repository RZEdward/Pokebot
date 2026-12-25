"""Day-1 Workbench Bring-Up & Boot POST Diagnostic Tool (`entrypoints/bench_bringup.py`).

Usage:
    conda activate pokebot
    python entrypoints/bench_bringup.py                       # Runs Boot POST + gantry ramp check on MuJoCo HAL
    python entrypoints/bench_bringup.py --robot hitmonlee_v2 --sweep-joint left_elbow
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def main() -> int:
    parser = argparse.ArgumentParser(description="Day-1 Workbench Boot POST & Single-Joint Gantry Bring-Up")
    parser.add_argument("--robot", default="hitmonlee_v2")
    parser.add_argument("--sweep-joint", default="left_elbow", help="Single joint for gentle ±10 deg bring-up verification")
    args = parser.parse_args()

    from pokebot_hardware import ControlMode, JointCommand, MuJoCoRobotHAL
    from pokebot_runtime.capabilities import CapabilityRegistry

    emb = REPO_ROOT / "embodiments" / args.robot
    caps = CapabilityRegistry.load(emb)
    print(f"[BRING-UP] Robot={caps.robot_id} | hal_backend={caps.hal_backend}")

    if caps.hal_backend != "mujoco":
        caps.require("l0_robstride_can_hw")

    xml = emb / "build" / f"{args.robot}_metallic_interactive.xml"
    hal = MuJoCoRobotHAL(xml)
    post = hal.run_boot_post()
    print(f"[POST] {post.summary}")
    for c in post.checks:
        print(f"  - {c.name:28s}: {'PASS' if c.passed else 'FAIL'} ({c.detail})")
    if not post.passed:
        return 1

    # Gentle ±10 deg single-joint bench sweep at 35% torque scale
    if args.sweep_joint in hal.joint_names:
        jidx = hal.joint_names.index(args.sweep_joint)
        q_base = hal.neutral_q
        for step in range(40):
            q_tgt = q_base.copy()
            q_tgt[jidx] += 0.17 * np.sin(2.0 * np.pi * step / 40.0)
            obs = hal.apply_command(JointCommand(target_q_rad=q_tgt, torque_limit_scale=0.35, mode=ControlMode.POSITION_PD))
        print(
            f"[SWEEP] '{args.sweep_joint}' OK | q={obs.joints.q_rad[jidx]:+.3f} rad | "
            f"peak_temp={float(np.max(obs.joints.temp_c)):.1f} C"
        )

    out_p = emb / "reports" / "bench_bringup_post.json"
    out_p.write_text(
        json.dumps(
            {
                "robot_id": caps.robot_id,
                "hal_backend": hal.backend_name,
                "post_passed": post.passed,
                "checks": [{"name": c.name, "passed": c.passed, "detail": c.detail} for c in post.checks],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[BRING-UP] Saved POST report -> {out_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
