"""Robotics 101 — Lab 04: PPO Clipping, GAE(lambda) Variance & Edge ONNX Inference.

Objective:
  1. Compute GAE(lambda) returns across lambda = 0.0 (high bias, low variance) vs.
     lambda = 0.95 (PPO sweet spot) vs. lambda = 1.0 (Monte Carlo, high variance).
  2. Verify PPO clipped surrogate clamping prevents destructive policy updates.
  3. Benchmark Hitmonlee's real folded ONNX locomotion policy (`walk_omni.onnx`) on CPU.

Run:
    conda activate pokebot
    python labs/lab04_ppo_clip_and_onnx.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))


def compute_gae(rewards: np.ndarray, values: np.ndarray, gamma: float = 0.99, lam: float = 0.95) -> np.ndarray:
    n = len(rewards)
    adv = np.zeros(n, dtype=np.float64)
    last_gae = 0.0
    for t in reversed(range(n)):
        next_v = values[t + 1] if t + 1 < n else 0.0
        delta = rewards[t] + gamma * next_v - values[t]
        last_gae = delta + gamma * lam * last_gae
        adv[t] = last_gae
    return adv


def ppo_clipped_objective(ratios: np.ndarray, adv: np.ndarray, eps: float = 0.2) -> float:
    unclipped = ratios * adv
    clipped = np.clip(ratios, 1.0 - eps, 1.0 + eps) * adv
    return float(np.mean(np.minimum(unclipped, clipped)))


def run_lab() -> dict[str, float]:
    rng = np.random.default_rng(7)
    rewards = np.ones(64) * 0.5 + rng.normal(0.0, 0.25, size=64)
    values = np.linspace(12.0, 0.5, 64)

    print("=== LAB 04: GAE(λ), PPO CLIPPING & FOLDED ONNX LATENCY ===")
    for lam in (0.0, 0.95, 1.0):
        adv = compute_gae(rewards, values, lam=lam)
        print(f"  GAE(λ={lam:4.2f}) -> mean={np.mean(adv):+.3f}, std={np.std(adv):.3f}")

    adv95 = compute_gae(rewards, values, lam=0.95)
    obj_safe = ppo_clipped_objective(np.full_like(adv95, 1.08), adv95, eps=0.2)
    obj_wild_unclipped = float(np.mean(3.50 * adv95))
    obj_wild = ppo_clipped_objective(np.full_like(adv95, 3.50), adv95, eps=0.2)
    print(f"  PPO L^CLIP @ r=1.08: {obj_safe:+.4f}  |  @ wild r=3.50: {obj_wild:+.4f} (vs unclipped {obj_wild_unclipped:+.4f} — trust region capped!)")

    onnx_p = ROOT / "embodiments" / "106_hitmonlee" / "policies" / "walk_omni" / "policy_folded.onnx"
    p99_ms = 0.0
    if onnx_p.exists():
        from pokebot.control.onnx_policy import ONNXPolicyRunner

        runner = ONNXPolicyRunner(onnx_p)
        obs_dim = int(runner.session.get_inputs()[0].shape[-1])
        act_dim = int(runner.session.get_outputs()[0].shape[-1])
        obs = np.zeros(obs_dim, dtype=np.float32)
        _ = runner.predict(obs)  # warm up ORT kernel
        times_ms = []
        for _ in range(300):
            t0 = time.perf_counter()
            _ = runner.predict(obs)
            times_ms.append((time.perf_counter() - t0) * 1000.0)
        p50_ms = float(np.percentile(times_ms, 50))
        p99_ms = float(np.percentile(times_ms, 99))
        print(f"  Hitmonlee policy_folded.onnx ({obs_dim}->{act_dim}): p50 = {p50_ms:.3f} ms, p99 = {p99_ms:.3f} ms (budget: 20 ms @ 50 Hz)")
    return {"obj_safe": obj_safe, "obj_wild": obj_wild, "onnx_p99_ms": p99_ms}


if __name__ == "__main__":
    run_lab()
