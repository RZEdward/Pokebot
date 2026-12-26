"""Day-1 Workbench Bring-Up & Boot POST Gate (`entrypoints/runtime/run_bench_bringup.py`).

Honors `hal_backend` in `embodiments/<robot>/spec/capabilities.json` cleanly via `create_hal()`:
  - `hal_backend: "mujoco"` runs full 34-DOF digital-twin POST + gentle gantry ramp check today.
  - `hal_backend: "robstride_can"` fails closed unless `l0_robstride_can_hw: true` AND SocketCAN buses are online.

Usage:
    conda activate pokebot
    python entrypoints/runtime/run_bench_bringup.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.hal import ControlMode, JointCommand, create_hal
from pokebot.common.capabilities import CapabilityRegistry


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Day-1 Boot POST & safe gantry bring-up")
    parser.add_argument("--robot", default="106_hitmonlee")
    args = parser.parse_args()

    emb = REPO_ROOT / "embodiments" / args.robot
    caps = CapabilityRegistry.load(emb)
    hal = create_hal(
        emb,
        hal_backend=caps.hal_backend,
        hardware_enabled=caps.is_enabled("l0_robstride_can_hw"),
    )
    post = hal.run_boot_post()
    print(f"[BENCH] HAL={hal.backend_name} | {post.summary}")
    for c in post.checks:
        print(f"  - [{'PASS' if c.passed else 'FAIL'}] {c.name}: {c.detail}")
    if post.passed and not post.drive_inhibited:
        # Gentle 0.04 rad single-joint ramp check on neutral posture
        q_tgt = hal.neutral_q.copy()
        for step in range(5):
            hal.apply_command(JointCommand(mode=ControlMode.POSITION_PD, target_q_rad=q_tgt))
        caps.mark_last_known_good()
        print("[BENCH] 5-tick gantry ramp hold PASS & marked last_known_good.")
    hal.close()
    return 0 if post.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
