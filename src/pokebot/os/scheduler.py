"""Multi-Rate Decoupled OS Scheduler & Wait-Free AtomicSlot IPC (`scheduler.py`).

Implements Figure Helix / NVIDIA GR00T-inspired System 0 / System 1 / System 2 multi-frequency
isolation so slow Layer 3 VLA or Layer 4 VLM/SQLite/Web work can NEVER stall 500 Hz L0 control:

  - `AtomicSlot[T]`: Lock-free immutable snapshot slot with monotonic `seq` + `timestamp_ns`.
  - `MultiRateOSRunner`:
      * Loads defaults from `config/default_os_config.json`.
      * L0 Spine (500 Hz / 2.0 ms): reads latest L1 command envelope (TOCTOU-free staleness check
        + boot grace window), steps L0 callback, logs into O(1) bounded deque (zero multi-hour
        memory leak!), and invokes `l0_emergency_stop_fn` on any fatal thread fault!
      * L1 Policy/Skill Loop (50 Hz): verifies `bt_slot` freshness (`bt_max_age_ms = 250 ms`) so
        a crashed or stalled L2 thread NEVER lets L1 keep publishing stale motion commands!
      * L2 Perception/BT Loop (20 Hz): reads L0 observation -> publishes BT intent.
      * L4 Cognitive Worker (async / 2 Hz): completely decoupled from L0/L1/L2.
"""

from __future__ import annotations

import collections
import ctypes
import sys
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Generic, TypeVar

import numpy as np

from pokebot.common.config import load_os_config
from pokebot.os.flight_logger import HighRateFlightLogger

T = TypeVar("T")


@dataclass(frozen=True)
class SlotEnvelope(Generic[T]):
    value: T
    seq: int
    timestamp_ns: int


class AtomicSlot(Generic[T]):
    """Wait-free single-writer / multi-reader immutable snapshot container."""

    def __init__(self, initial: T) -> None:
        self._env: SlotEnvelope[T] = SlotEnvelope(initial, 0, time.perf_counter_ns())

    def publish(self, value: T) -> SlotEnvelope[T]:
        prev = self._env
        nxt = SlotEnvelope(value, prev.seq + 1, time.perf_counter_ns())
        self._env = nxt
        return nxt

    def read(self) -> SlotEnvelope[T]:
        return self._env

    def age_ms(self, now_ns: int | None = None) -> float:
        t = time.perf_counter_ns() if now_ns is None else now_ns
        return max(0.0, (t - self._env.timestamp_ns) / 1_000_000.0)


@dataclass(frozen=True)
class LoopJitterStats:
    name: str
    target_hz: float
    ticks: int
    mean_period_ms: float
    p95_jitter_ms: float
    p99_jitter_ms: float
    max_jitter_ms: float
    watchdog_trips: int
    fault_reason: str | None = None


def _enable_windows_1ms_timer(enable: bool) -> None:
    if sys.platform != "win32":
        return
    try:
        winmm = ctypes.WinDLL("winmm")
        if enable:
            winmm.timeBeginPeriod(1)
        else:
            winmm.timeEndPeriod(1)
    except Exception:
        pass


def _precise_wait_until_ns(target_ns: int) -> None:
    """Hybrid coarse sleep + short spin-finish for deterministic 2.0 ms (500 Hz) ticks."""
    while True:
        rem_ns = target_ns - time.perf_counter_ns()
        if rem_ns <= 0:
            return
        if rem_ns > 2_500_000:
            time.sleep((rem_ns - 2_000_000) / 1_000_000_000.0)
        elif rem_ns > 250_000:
            time.sleep(0)


class MultiRateOSRunner:
    """Runs isolated 500 Hz L0, 50 Hz L1, 20 Hz L2, and async L4 loops with fail-closed fault propagation."""

    def __init__(
        self,
        *,
        l0_step_fn: Callable[[SlotEnvelope[Any], bool], Any],
        l1_step_fn: Callable[[SlotEnvelope[Any], SlotEnvelope[Any]], Any],
        l2_step_fn: Callable[[SlotEnvelope[Any]], Any],
        l4_step_fn: Callable[[SlotEnvelope[Any], SlotEnvelope[Any]], Any] | None = None,
        l0_emergency_stop_fn: Callable[[str], None] | None = None,
        l0_hz: float | None = None,
        l1_hz: float | None = None,
        l2_hz: float | None = None,
        l4_hz: float | None = None,
        cmd_max_age_ms: float | None = None,
        bt_max_age_ms: float | None = None,
        watchdog_limit_ms: float = 50.0,
        flight_logger: HighRateFlightLogger | None = None,
    ) -> None:
        cfg = load_os_config().get("scheduler", {})
        self.l0_step_fn = l0_step_fn
        self.l1_step_fn = l1_step_fn
        self.l2_step_fn = l2_step_fn
        self.l4_step_fn = l4_step_fn
        self.l0_emergency_stop_fn = l0_emergency_stop_fn
        self.l0_hz = float(l0_hz if l0_hz is not None else cfg.get("l0_hz", 500.0))
        self.l1_hz = float(l1_hz if l1_hz is not None else cfg.get("l1_hz", 50.0))
        self.l2_hz = float(l2_hz if l2_hz is not None else cfg.get("l2_hz", 20.0))
        self.l4_hz = float(l4_hz if l4_hz is not None else cfg.get("l4_brain_hz", 2.0))
        self.cmd_max_age_ms = float(cmd_max_age_ms if cmd_max_age_ms is not None else cfg.get("l0_command_max_age_ms", 60.0))
        self.bt_max_age_ms = float(bt_max_age_ms if bt_max_age_ms is not None else cfg.get("l2_bt_max_age_ms", 250.0))
        self.watchdog_limit_ms = float(watchdog_limit_ms)
        self.flight_logger = flight_logger

        self.obs_slot: AtomicSlot[Any] = AtomicSlot(None)
        self.cmd_slot: AtomicSlot[Any] = AtomicSlot(None)
        self.bt_slot: AtomicSlot[Any] = AtomicSlot(None)
        self.l4_slot: AtomicSlot[Any] = AtomicSlot(None)

        self._stop = threading.Event()
        self._fault_lock = threading.Lock()
        self.fault_reason: str | None = None      # Critical L0/L1/L2 faults only!
        self.l4_fault_reason: str | None = None   # Isolated L4 cognitive faults (NEVER kill L0/L1/L2!)
        self._threads: list[threading.Thread] = []
        self._l0_periods_ms: collections.deque[float] = collections.deque(maxlen=4096)
        self._l0_total_ticks: int = 0
        self._l0_watchdog_trips: int = 0
        self._l1_ticks: int = 0
        self._l2_ticks: int = 0
        self._l4_ticks: int = 0
        self._start_ns: int = 0
        self._timer_enabled: bool = False

    def _record_fault(self, layer: str, exc: BaseException) -> None:
        msg = f"{layer} fault: {type(exc).__name__}: {exc}"
        if layer == "L4":
            with self._fault_lock:
                self.l4_fault_reason = msg
            return
        with self._fault_lock:
            if self.fault_reason is None:
                self.fault_reason = msg
        if self.l0_emergency_stop_fn is not None:
            try:
                self.l0_emergency_stop_fn(msg)
            except Exception:
                pass

    def _run_l0(self) -> None:
        period_ns = int(round(1_000_000_000.0 / self.l0_hz))
        boot_grace_ms = max(self.cmd_max_age_ms * 3.0, 200.0)
        prev_ns = time.perf_counter_ns()
        next_ns = prev_ns + period_ns
        try:
            while not self._stop.is_set():
                now_ns = time.perf_counter_ns()
                dt_ms = (now_ns - prev_ns) / 1_000_000.0
                if self._l0_total_ticks > 0 or dt_ms > 0.0:
                    self._l0_periods_ms.append(dt_ms)
                    self._l0_total_ticks += 1
                if dt_ms > self.watchdog_limit_ms:
                    self._l0_watchdog_trips += 1
                prev_ns = now_ns

                # TOCTOU-free staleness check directly on the read envelope + boot grace!
                cmd_env = self.cmd_slot.read()
                if cmd_env.seq > 0:
                    cmd_age_ms = max(0.0, (now_ns - cmd_env.timestamp_ns) / 1_000_000.0)
                    cmd_stale = (cmd_age_ms > self.cmd_max_age_ms) or (self.fault_reason is not None)
                else:
                    since_boot_ms = max(0.0, (now_ns - self._start_ns) / 1_000_000.0)
                    cmd_stale = (since_boot_ms > boot_grace_ms) or (self.fault_reason is not None)

                obs = self.l0_step_fn(cmd_env, cmd_stale)
                self.obs_slot.publish(obs)

                # Optionally auto-log structured telemetry dict returned by L0 into O(1) flight logger
                if self.flight_logger is not None and isinstance(obs, dict) and "q" in obs and "tau" in obs:
                    self.flight_logger.log_sample(
                        t_ns=now_ns,
                        q=obs["q"],
                        qd=obs["qd"],
                        tau=obs["tau"],
                        temp_c=obs["temp_c"],
                        imu_10=obs["imu_10"],
                        sole_8=obs["sole_8"],
                        bms_6=obs["bms_6"],
                        fault_mask=int(obs.get("fault_mask", 0)),
                    )

                next_ns += period_ns
                if next_ns < time.perf_counter_ns():
                    next_ns = time.perf_counter_ns() + period_ns
                _precise_wait_until_ns(next_ns)
        except BaseException as exc:
            self._record_fault("L0", exc)
            self._stop.set()

    def _run_l1(self) -> None:
        period_s = 1.0 / self.l1_hz
        bt_boot_grace_ms = max(self.bt_max_age_ms, 300.0)
        try:
            while not self._stop.is_set():
                t0 = time.perf_counter()
                now_ns = time.perf_counter_ns()
                bt_env = self.bt_slot.read()
                # If L2 crashed, stopped updating, OR hung at boot past boot_grace_ms, refuse to publish L1 commands!
                if bt_env.seq > 0:
                    bt_fresh = max(0.0, (now_ns - bt_env.timestamp_ns) / 1_000_000.0) <= self.bt_max_age_ms
                else:
                    bt_fresh = max(0.0, (now_ns - self._start_ns) / 1_000_000.0) <= bt_boot_grace_ms
                if self.fault_reason is None and bt_fresh:
                    cmd = self.l1_step_fn(self.obs_slot.read(), bt_env)
                    self.cmd_slot.publish(cmd)
                    self._l1_ticks += 1
                rem = period_s - (time.perf_counter() - t0)
                if rem > 0:
                    time.sleep(rem)
        except BaseException as exc:
            self._record_fault("L1", exc)

    def _run_l2(self) -> None:
        period_s = 1.0 / self.l2_hz
        try:
            while not self._stop.is_set():
                t0 = time.perf_counter()
                bt_dec = self.l2_step_fn(self.obs_slot.read())
                self.bt_slot.publish(bt_dec)
                self._l2_ticks += 1
                rem = period_s - (time.perf_counter() - t0)
                if rem > 0:
                    time.sleep(rem)
        except BaseException as exc:
            self._record_fault("L2", exc)

    def _run_l4(self) -> None:
        if self.l4_step_fn is None:
            return
        period_s = 1.0 / self.l4_hz
        try:
            while not self._stop.is_set():
                t0 = time.perf_counter()
                out = self.l4_step_fn(self.obs_slot.read(), self.bt_slot.read())
                self.l4_slot.publish(out)
                self._l4_ticks += 1
                rem = period_s - (time.perf_counter() - t0)
                if rem > 0:
                    time.sleep(rem)
        except BaseException as exc:
            # L4 crash is isolated — record reason without killing L0/L1/L2!
            self._record_fault("L4", exc)

    def start(self) -> None:
        _enable_windows_1ms_timer(True)
        self._timer_enabled = True
        self._stop.clear()
        self.fault_reason = None
        self._start_ns = time.perf_counter_ns()
        self._threads = [
            threading.Thread(target=self._run_l0, name="pokebot-L0-500Hz", daemon=True),
            threading.Thread(target=self._run_l1, name="pokebot-L1-50Hz", daemon=True),
            threading.Thread(target=self._run_l2, name="pokebot-L2-20Hz", daemon=True),
        ]
        if self.l4_step_fn is not None:
            self._threads.append(threading.Thread(target=self._run_l4, name="pokebot-L4-Brain", daemon=True))
        for th in self._threads:
            th.start()

    def stop(self) -> LoopJitterStats:
        try:
            self._stop.set()
            for th in self._threads:
                th.join(timeout=3.0)
        finally:
            if self._timer_enabled:
                _enable_windows_1ms_timer(False)
                self._timer_enabled = False

        raw = list(self._l0_periods_ms)
        periods = np.asarray(raw[2:], dtype=np.float64) if len(raw) > 2 else np.zeros(1)
        target_ms = 1000.0 / self.l0_hz
        jit = np.abs(periods - target_ms)
        return LoopJitterStats(
            name="L0_spine",
            target_hz=self.l0_hz,
            ticks=self._l0_total_ticks,
            mean_period_ms=round(float(np.mean(periods)), 3),
            p95_jitter_ms=round(float(np.percentile(jit, 95)), 3),
            p99_jitter_ms=round(float(np.percentile(jit, 99)), 3),
            max_jitter_ms=round(float(np.max(jit)), 3),
            watchdog_trips=self._l0_watchdog_trips,
            fault_reason=self.fault_reason,
        )

    def __del__(self) -> None:
        if getattr(self, "_timer_enabled", False):
            _enable_windows_1ms_timer(False)
            self._timer_enabled = False
