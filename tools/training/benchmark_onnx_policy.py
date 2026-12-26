"""Export & Benchmark Saved PPO Policies as Graph-Folded ONNX for Jetson Orin NX (`tools/training/benchmark_onnx_policy.py`).

Usage:
    conda activate pokebot
    python tools/training/benchmark_onnx_policy.py
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def main() -> int:
    from pokebot.control.onnx_policy import export_sb3_ppo_to_onnx, verify_onnx_parity_and_latency

    emb = REPO_ROOT / "embodiments" / "106_hitmonlee"
    results = []
    for skill in ("walk_omni", "push_balance"):
        pdir = emb / "policies" / skill
        pz, vn = pdir / "policy.zip", pdir / "vecnorm.pkl"
        if not (pz.exists() and vn.exists()):
            continue
        out_onnx = pdir / "policy_folded.onnx"
        export_sb3_ppo_to_onnx(pz, vn, out_onnx)
        bench = verify_onnx_parity_and_latency(pz, vn, out_onnx, n_parity=100, n_bench=2000)
        results.append({"skill_id": skill, **asdict(bench)})
        print(
            f"[ONNX] {skill:14s} | max_diff={bench.max_abs_diff:.2e} | "
            f"p50={bench.p50_ms:.4f} ms | p99={bench.p99_ms:.4f} ms | PASS={bench.passed}"
        )

    out_json = emb / "reports" / "onnx_deployment_benchmark.json"
    out_json.write_text(
        json.dumps({"robot_id": "106_hitmonlee", "all_passed": all(r["passed"] for r in results), "policies": results}, indent=2),
        encoding="utf-8",
    )
    return 0 if (results and all(r["passed"] for r in results)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
