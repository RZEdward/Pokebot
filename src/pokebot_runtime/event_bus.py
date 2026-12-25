"""Typed Event Bus & JSONL Black-Box Flight Recorder (`event_bus.py`).

Provides decoupled pub/sub communication across L0 -> L4 plus a persistent, bounded-ring
black-box JSONL flight recorder that captures E-stops, watchdog faults, stimulus triggers,
policy switches, and owner commands for post-incident debugging and replay.
"""

from __future__ import annotations

import json
import time
from collections import deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass(frozen=True)
class RuntimeEvent:
    topic: str  # e.g. "l0.estop", "l2.stimulus", "l2.bt_decision", "l4.dialogue", "ops.connectivity"
    source: str
    severity: str = "INFO"  # DEBUG | INFO | WARN | CRITICAL
    payload: dict[str, Any] = field(default_factory=dict)
    timestamp_s: float = field(default_factory=time.time)


class FlightRecorder:
    """In-memory ring buffer + on-demand / streaming JSONL black-box flight recorder."""

    def __init__(self, log_path: str | Path | None = None, *, ring_size: int = 2000) -> None:
        self.log_path = Path(log_path).resolve() if log_path is not None else None
        self._ring: deque[RuntimeEvent] = deque(maxlen=max(32, int(ring_size)))
        if self.log_path is not None:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, event: RuntimeEvent) -> None:
        self._ring.append(event)
        if self.log_path is not None:
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(asdict(event), ensure_ascii=False) + "\n")

    def recent(self, limit: int = 50, *, topic_prefix: str | None = None) -> list[RuntimeEvent]:
        items = list(self._ring)
        if topic_prefix:
            items = [e for e in items if e.topic.startswith(topic_prefix)]
        return items[-limit:]

    def dump_incident(self, out_path: str | Path, *, reason: str = "estop_or_fault") -> Path:
        """Flush the entire recent black-box ring buffer into a timestamped incident file."""
        p = Path(out_path).resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {"meta": "pokebot_blackbox_incident", "reason": reason, "event_count": len(self._ring)},
                    ensure_ascii=False,
                )
                + "\n"
            )
            for ev in self._ring:
                fh.write(json.dumps(asdict(ev), ensure_ascii=False) + "\n")
        return p


class RuntimeEventBus:
    """Lightweight synchronous pub/sub bus wired directly into the FlightRecorder."""

    def __init__(self, recorder: FlightRecorder | None = None) -> None:
        self.recorder = recorder or FlightRecorder()
        self._subs: dict[str, list[Callable[[RuntimeEvent], None]]] = {}

    def subscribe(self, topic_prefix: str, callback: Callable[[RuntimeEvent], None]) -> None:
        self._subs.setdefault(topic_prefix, []).append(callback)

    def publish(
        self,
        topic: str,
        *,
        source: str,
        payload: dict[str, Any] | None = None,
        severity: str = "INFO",
        timestamp_s: float | None = None,
    ) -> RuntimeEvent:
        ev = RuntimeEvent(
            topic=topic,
            source=source,
            severity=severity,
            payload=dict(payload or {}),
            timestamp_s=time.time() if timestamp_s is None else float(timestamp_s),
        )
        self.recorder.record(ev)
        for prefix, callbacks in self._subs.items():
            if prefix == "*" or topic.startswith(prefix):
                for cb in callbacks:
                    cb(ev)
        return ev
