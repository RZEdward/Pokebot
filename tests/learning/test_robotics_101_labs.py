"""Automated verification that all 6 Robotics 101 hands-on labs execute cleanly and prove their physics."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
LABS_DIR = REPO_ROOT / "labs"


def _load_lab(name: str):
    p = LABS_DIR / f"{name}.py"
    assert p.exists(), f"Missing lab script: {p}"
    spec = importlib.util.spec_from_file_location(name, p)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_lab01_ankle_pushrod_jacobian() -> None:
    res = _load_lab("lab01_ankle_pushrod_jacobian").run_lab()
    assert res["sf_yield"] >= 2.0 and res["sf_buckling"] >= 2.0 and res["max_rod_n"] > 100.0


def test_lab02_can_delay_and_thermal() -> None:
    res = _load_lab("lab02_can_delay_and_thermal").run_lab()
    assert res["peak_q_2ms"] < 1.5 and res["stable_2ms"] == 1.0
    assert res["peak_q_12ms"] > res["peak_q_2ms"] and res["stable_12ms"] == 0.0
    assert res["peak_temp_c"] > 80.0 and res["applied_nm"] < 100.0


def test_lab03_so3_mahony_filter() -> None:
    res = _load_lab("lab03_so3_mahony_filter").run_lab()
    assert res["init_err_deg"] > 10.0
    assert res["final_err_deg"] < 3.0
    assert res["wet_slip_detected"] == 1.0


def test_lab04_ppo_clip_and_onnx() -> None:
    res = _load_lab("lab04_ppo_clip_and_onnx").run_lab()
    assert abs(res["obj_wild"]) < 5.0
    assert 0.0 < res["onnx_p99_ms"] < 2.0


def test_lab05_glass_radar_astar() -> None:
    res = _load_lab("lab05_glass_radar_astar").run_lab()
    assert res["waypoints"] >= 2 and res["halt"] == 1.0


def test_lab06_flow_matching_2d() -> None:
    res = _load_lab("lab06_flow_matching_2d").run_lab()
    assert res["mse_clearance"] < 0.25
    assert res["flow_clear_pct"] >= 80.0
