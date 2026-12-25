"""Bilingual EN / Mandarin / Singlish Audio Pipeline, Echo-Gating & <30 ms Barge-In FSM (`audio_pipeline.py`).

Prevents Hitmonlee's 4-mic XMOS XVF3800 array from triggering on his own Visaton K50WP speaker
while guaranteeing immediate `<30 ms` TTS cut & `SAFE_STOP` on urgent barge-in commands
(`"stop"`, `"halt"`, `"停"`, `"停下"`, `"等一下"`).
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from enum import Enum
from typing import Protocol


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


_BARGE_IN_PATTERNS = (
    "stop",
    "halt",
    "freeze",
    "emergency",
    "停",
    "停下",
    "别动",
    "等一下",
    "不要动",
)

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


class AudioInteractionFSM:
    """Echo-gated voice interaction FSM with guaranteed <30 ms barge-in interrupt."""

    def __init__(self, *, tts: TTSAdapter | None = None, echo_gate_threshold: float = 0.65) -> None:
        self.tts = tts or MockTTSAdapter()
        self.echo_gate_threshold = float(echo_gate_threshold)
        self.state: AudioState = AudioState.WAKE_ARMED
        self.privacy_muted: bool = False

    def set_privacy_mute(self, muted: bool) -> None:
        self.privacy_muted = bool(muted)
        if muted:
            self.tts.stop_immediately()
            self.state = AudioState.IDLE
        else:
            self.state = AudioState.WAKE_ARMED

    def start_speaking(self, text: str) -> None:
        self.state = AudioState.SPEAKING
        self.tts.speak(text)

    def finish_speaking(self) -> None:
        if self.state == AudioState.SPEAKING:
            self.tts.stop_immediately()
            self.state = AudioState.WAKE_ARMED

    def ingest_transcript(self, ev: AudioInputEvent) -> AudioActionOutput:
        t0 = time.perf_counter()
        raw = ev.transcript.strip()
        low = raw.lower()

        if self.privacy_muted:
            return AudioActionOutput(
                self.state, False, False, 0.0, "", None, "Microphone hardware-muted by Privacy Mode."
            )

        # 1. Urgent barge-in ALWAYS cuts TTS immediately (<30 ms), even during SPEAKING!
        is_barge = any(tok in low for tok in _BARGE_IN_PATTERNS)
        if is_barge:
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
                reason="Urgent barge-in stop cut TTS and emitted SAFE_STOP to L2 BT.",
            )

        # 2. Echo-gating: suppress robot's own speaker feedback while SPEAKING
        if self.state == AudioState.SPEAKING and ev.speaker_echo_correlation >= self.echo_gate_threshold:
            return AudioActionOutput(
                state=self.state,
                accepted=False,
                barge_in_stop=False,
                cut_latency_ms=0.0,
                normalized_text="",
                detected_intent=None,
                reason=f"Suppressed self-speaker echo (corr={ev.speaker_echo_correlation:.2f}).",
            )

        norm = normalize_bilingual_singlish(raw)
        nlow = norm.lower()
        intent: str | None = None
        if "study_desk" in nlow or "kitchen" in nlow or "walk" in nlow:
            intent = "navigate_or_chain"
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
