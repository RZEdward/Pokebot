"""Sprint S5 Tests: Graph-Folded SB3 -> ONNX Export, <1e-5 Parity, <2 ms Latency & Live MuJoCo Walk."""

from __future__ import annotations

from pathlib import Path

from pokebot.control.onnx_policy import (
    ONNXPolicyRunner,
    export_sb3_ppo_to_onnx,
    verify_onnx_parity_and_latency,
)
from pokebot.sim.training.cp2_envs import make_cp2_env

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"


def test_graph_folded_onnx_export_parity_latency_and_mujoco_walk(tmp_path: Path) -> None:
    pdir = EMB_DIR / "policies" / "walk_omni"
    pz, vn = pdir / "policy.zip", pdir / "vecnorm.pkl"
    if not (pz.exists() and vn.exists()):
        arch = EMB_DIR / "_archive" / "pre_cp1_policies"
        pz, vn = arch / "hitmonlee_v2_walk_ppo_best.zip", arch / "hitmonlee_v2_walk_vecnorm_best.pkl"

    onnx_p = tmp_path / "walk_omni_folded.onnx"
    export_sb3_ppo_to_onnx(pz, vn, onnx_p)
    assert onnx_p.exists() and onnx_p.with_suffix(".meta.json").exists()

    bench = verify_onnx_parity_and_latency(pz, vn, onnx_p, n_parity=100, n_bench=2000)
    assert bench.max_abs_diff < 1e-5, f"ONNX vs PyTorch drift too large: {bench.max_abs_diff}"
    assert bench.p99_ms < 2.0, f"ONNX p99 latency too high for Orin NX: {bench.p99_ms} ms"
    assert bench.passed is True

    # Run the standalone ONNX policy (zero PyTorch!) directly on Hitmonlee V2 in MuJoCo!
    runner = ONNXPolicyRunner(onnx_p)
    env = make_cp2_env("walk_omni", EMB_DIR, randomize=False, episode_seconds=5.0)
    obs, _ = env.reset(seed=0)
    fell = False
    for _ in range(160):  # 3.2 s (includes 0.65 s gait ramp)
        act = runner.predict(obs)
        obs, _, term, trunc, _ = env.step(act)
        if term:
            fell = True
            break
    assert not fell, "Standalone ONNX policy fell in MuJoCo!"
    assert float(env.data.qpos[0]) >= 0.85, f"ONNX policy did not walk forward cleanly: x={env.data.qpos[0]:.2f}"
