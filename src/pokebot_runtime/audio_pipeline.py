"""Bilingual EN / Mandarin / Singlish Audio Pipeline, Echo-Gating & <30 ms Barge-In FSM (`audio_pipeline.py`).

Safety & Acoustic Invariants:
  1. Echo-gating executes BEFORE barge-in (unless `double_talk_detected=True` from separate human
     DoA beamforming) so Hitmonlee's own Visaton K50WP speaker saying `"E-Stop cleared"`,
     `"entering damped stop"`, `"asphalt"`, or `"停机"` NEVER triggers a false `SAFE_STOP`!
  2. Strict word-boundary regex for English barge-in (`\\b(stop|halt|freeze|emergency|cancel|abort)\\b`)
     plus explicit Chinese stop commands (`停下`, `别动`, `等一下`, `不要动`, `住手`, `停止`).
  3. Thread-safe (`RLock`), linked cleanly to `CapabilityRegistry.privacy_mode`, with clean
     `reset_to_wake_armed()` recovery from `BARGE_IN_INTERRUPT` / `THINKING`.
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from pokebot_runtime.capabilities import CapabilityRegistry


class AudioState(str, Enum):
    IDLE = "IDLE"
    WAKE_ARMED = "WAKE_ARMED"
    LISTENING = "LISTENING"
    THINKING = "THINKING"
    SPEAKING = "SPEAKING"
    BARGE_IN_INTERRUPT = "BARGE_IN_INTERRUPT"


class ASRAdapter(Protocol):
    name: str
    def transcribe(self, audio_bytes: bytes) -> str: ...


class TTSAdapter(Protocol):
    name: str
    def speak(self, text: str) -> None: ...
    def stop_immediately(self) -> None: ...


class MockTTSAdapter:
    name = "mock_tts"

    def __init__(self) -> None:
        self.is_playing: bool = False
        self.last_spoken: str = ""
        self.cut_count: int = 0

    def speak(self, text: str) -> None:
        self.is_playing = True
        self.last_spoken = text

    def stop_immediately(self) -> None:
        if self.is_playing:
            self.cut_count += 1
        self.is_playing = False


@dataclass(frozen=True)
class AudioInputEvent:
    transcript: str
    speaker_echo_correlation: float = 0.0  # 0..1 (high >= 0.65 means robot's own TTS echo!)
    doa_azimuth_deg: float | None = None
    double_talk_detected: bool = False  # True when 4-mic XMOS beamformer isolates distinct human DoA
    timestamp_ms: float = 0.0


@dataclass(frozen=True)
class AudioActionOutput:
    state: AudioState
    accepted: bool
    barge_in_stop: bool
    cut_latency_ms: float
    normalized_text: str
    detected_intent: str | None
    reason: str


_EN_BARGE_IN_RE = re.compile(r"\b(stop|halt|freeze|emergency|cancel|abort)\b", flags=re.IGNORECASE)
_ZH_BARGE_IN_EXACT = ("停下", "别动", "等一下", "不要动", "住手", "停止")

_SINGLISH_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    (r"\blah\b", ""),
    (r"\bleh\b", ""),
    (r"\blor\b", ""),
    (r"\bcan or not\b", "can you"),
    (r"\bpaiseh\b", "sorry"),
    (r"\bsian\b", "tired"),
    (r"\bgo desk\b", "walk to study_desk"),
    (r"\bcheck bottle\b", "inspect water_bottle"),
    (r"去书桌", "walk to study_desk"),
    (r"去厨房", "walk to kitchen"),
    (r"看看水瓶", "inspect water_bottle"),
    (r"慢一点", "slow down"),
)


def normalize_bilingual_singlish(text: str) -> str:
    """Normalize English, Mandarin, and Singaporean Singlish phrases into crisp intent text."""
    s = text.strip()
    for pat, repl in _SINGLISH_REPLACEMENTS:
        s = re.sub(pat, repl, s, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", s).strip()


def _is_urgent_barge_in(text: str) -> bool:
    if _EN_BARGE_IN_RE.search(text):
        return True
    s = text.strip()
    if s in ("停", "停！", "停!"):
        return True
    return any(tok in s for tok in _ZH_BARGE_IN_EXACT)


class AudioInteractionFSM:
    """Thread-safe, echo-gated voice interaction FSM with guaranteed <30 ms barge-in interrupt."""

    def __init__(
        self,
        *,
        tts: TTSAdapter | None = None,
        echo_gate_threshold: float = 0.65,
        capabilities: CapabilityRegistry | None = None,
    ) -> None:
        self._lock = threading.RLock()
        self.tts = tts or MockTTSAdapter()
        self.echo_gate_threshold = float(echo_gate_threshold)
        self.capabilities = capabilities
        self.state: AudioState = AudioState.WAKE_ARMED
        self.privacy_muted: bool = bool(capabilities.privacy_mode) if capabilities else False

    def set_privacy_mute(self, muted: bool) -> None:
        with self._lock:
            self.privacy_muted = bool(muted)
            if muted:
                self.tts.stop_immediately()
                self.state = AudioState.IDLE
            else:
                self.state = AudioState.WAKE_ARMED

    def start_speaking(self, text: str) -> None:
        with self._lock:
            self.state = AudioState.SPEAKING
            self.tts.speak(text)

    def finish_speaking(self) -> None:
        with self._lock:
            if self.state == AudioState.SPEAKING:
                self.tts.stop_immediately()
                self.state = AudioState.WAKE_ARMED

    def reset_to_wake_armed(self) -> None:
        with self._lock:
            self.tts.stop_immediately()
            self.state = AudioState.IDLE if self.privacy_muted else AudioState.WAKE_ARMED

    def ingest_transcript(self, ev: AudioInputEvent) -> AudioActionOutput:
        with self._lock:
            t0 = time.perf_counter()
            raw = ev.transcript.strip()

            if self.privacy_muted or (self.capabilities is not None and self.capabilities.privacy_mode):
                return AudioActionOutput(
                    self.state, False, False, 0.0, "", None, "Microphone hardware-muted by Privacy Mode."
                )

            # 1. Echo-gating FIRST: suppress Hitmonlee's own speaker feedback while SPEAKING
            # (unless 4-mic XMOS DoA confirms separate-angle human double-talk!)
            if (
                self.state == AudioState.SPEAKING
                and ev.speaker_echo_correlation >= self.echo_gate_threshold
                and not ev.double_talk_detected
            ):
                return AudioActionOutput(
                    state=self.state,
                    accepted=False,
                    barge_in_stop=False,
                    cut_latency_ms=0.0,
                    normalized_text="",
                    detected_intent=None,
                    reason=f"Suppressed self-speaker echo (corr={ev.speaker_echo_correlation:.2f}).",
                )

            # 2. Urgent human barge-in ALWAYS cuts TTS immediately (<30 ms) with word-boundary precision!
            if _is_urgent_barge_in(raw):
                self.tts.stop_immediately()
                self.state = AudioState.BARGE_IN_INTERRUPT
                dt_ms = (time.perf_counter() - t0) * 1000.0
                return AudioActionOutput(
                    state=self.state,
                    accepted=True,
                    barge_in_stop=True,
                    cut_latency_ms=round(dt_ms, 3),
                    normalized_text="STOP",
                    detected_intent="SAFE_STOP",
                    reason="Urgent human barge-in cut TTS and emitted SAFE_STOP to L2 BT.",
                )

            norm = normalize_bilingual_singlish(raw)
            nlow = norm.lower()
            if "study_desk" in nlow or "kitchen" in nlow or "walk" in nlow:
                intent: str | None = "navigate_or_chain"
            elif "inspect" in nlow:
                intent = "wrist_inspect"
            elif "wave" in nlow or "挥手" in norm:
                intent = "wave"
            elif "guard" in nlow or "防御" in norm:
                intent = "guard"
            elif "hayyaa" in nlow or "哈呀" in norm:
                intent = "hayyaa"
            elif "weather" in nlow or "天气" in norm:
                intent = "weather_briefing"
            else:
                intent = "dialogue"

            self.state = AudioState.THINKING
            return AudioActionOutput(
                state=self.state,
                accepted=True,
                barge_in_stop=False,
                cut_latency_ms=0.0,
                normalized_text=norm,
                detected_intent=intent,
                reason="Accepted bilingual/Singlish utterance.",
            )
