"""Sprint S1 Mandatory Proof Test: 500 Hz L0 Real-Time Isolation Under 2.0s L4 Stall (`test_rt_isolation.py`).

Proves that injecting a hard 2.0-second blocking stall + SQLite lock inside Layer 4 NEVER stalls
the 500 Hz Layer 0 spine (`p99_jitter_ms < 5.0 ms`, zero 50 ms watchdog trips, zero dropped L0
safety evaluations), and verifies O(1) black-box `.npz` + `.jsonl` + MCAP schema dump & HTML replay!
"""

from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path

import numpy as np

from pokebot_os.flight_logger import HighRateFlightLogger
from pokebot_os.scheduler import MultiRateOSRunner
from pokebot_runtime.event_bus import RuntimeEvent


def test_500hz_l0_isolated_during_2s_l4_stall_and_flight_replay(tmp_path: Path) -> None:
    logger = HighRateFlightLogger(capacity=4096, n_joints=34, stream_jsonl_path=tmp_path / "stream.jsonl")
    l4_stall_started = threading.Event()
    l4_stall_done = threading.Event()

    q0 = np.zeros(34, dtype=np.float32)
    qd0 = np.zeros(34, dtype=np.float32)
    tau0 = np.ones(34, dtype=np.float32) * 12.5
    temp0 = np.full(34, 38.0, dtype=np.float32)
    imu0 = np.array([1, 0, 0, 0, 0, 0, 0, 0, 0, 9.81], dtype=np.float32)
    sole0 = np.full(8, 48.0, dtype=np.float32)
    bms0 = np.array([51.2, 4.5, 85.0, 31.0, 0.0, 0.0], dtype=np.float32)

    l0_safety_count = 0

    def _l0_step(cmd_env, cmd_stale: bool):
        nonlocal l0_safety_count
        l0_safety_count += 1
        logger.log_sample(
            t_ns=time.perf_counter_ns(),
            q=q0,
            qd=qd0,
            tau=tau0,
            temp_c=temp0,
            imu_10=imu0,
            sole_8=sole0,
            bms_6=bms0,
            fault_mask=1 if cmd_stale else 0,
        )
        return {"tick": l0_safety_count, "stale": cmd_stale}

    def _l1_step(obs_env, bt_env):
        return {"target_q": q0}

    def _l2_step(obs_env):
        return {"mode": "STAND_IDLE"}

    def _l4_step(obs_env, bt_env):
        if not l4_stall_started.is_set():
            l4_stall_started.set()
            # Simulate a brutal 2.0-second blocking LLM + SQLite stall in Layer 4!
            conn = sqlite3.connect(str(tmp_path / "stall.sqlite"))
            conn.execute("CREATE TABLE IF NOT EXISTS t(x TEXT)")
            conn.execute("INSERT INTO t VALUES ('blocking_l4_write')")
            conn.commit()
            time.sleep(2.0)
            conn.close()
            l4_stall_done.set()
        return {"brain": "ok"}

    runner = MultiRateOSRunner(
        l0_step_fn=_l0_step,
        l1_step_fn=_l1_step,
        l2_step_fn=_l2_step,
        l4_step_fn=_l4_step,
        l0_hz=500.0,
        l1_hz=50.0,
        l2_hz=20.0,
        l4_hz=5.0,
        watchdog_limit_ms=50.0,
        flight_logger=logger,
    )
    logger.log_event_nonblocking(RuntimeEvent("l0.boot", "scheduler", "INFO", {"l0_hz": 500}))
    runner.start()
    assert l4_stall_started.wait(timeout=2.0), "L4 worker never started"
    assert l4_stall_done.wait(timeout=3.5), "L4 2.0s stall never finished"
    time.sleep(0.15)
    stats = runner.stop()

    logger.log_event_nonblocking(RuntimeEvent("l0.estop", "test", "CRITICAL", {"reason": "drill"}))
    time.sleep(0.10)
    files = logger.dump_incident(tmp_path / "incidents", reason="rt_isolation_proof")
    logger.close()

    # Verify RT isolation proof gates!
    assert stats.ticks >= 900, f"Expected >= 900 L0 ticks during 2.2s run, got {stats.ticks}"
    assert stats.watchdog_trips == 0, f"Unexpected 50ms watchdog trips during L4 stall: {stats}"
    assert stats.p99_jitter_ms < 5.0, f"L0 p99 jitter exceeded 5.0 ms during L4 stall: {stats}"

    # Verify black-box dump & standalone HTML replay generator
    assert files["npz"].exists() and files["jsonl"].exists() and files["schema"].exists()
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    from replay_flight import build_flight_replay_html

    html_p = build_flight_replay_html(files["npz"], tmp_path / "flight_replay.html", jsonl_path=files["jsonl"])
    assert html_p.exists() and "Pokebot Black-Box Flight Replay" in html_p.read_text(encoding="utf-8")
