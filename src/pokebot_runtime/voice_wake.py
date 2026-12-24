"""Offline Jetson wake-word & voice command router + deterministic audio synthesis.

Zero cloud dependencies: designed for Jetson Orin NX using pluggable local
`openWakeWord` + `Whisper-tiny` backends alongside a deterministic rule/fuzzy
command parser reusable across all 151 Pokemon robots.
"""

from __future__ import annotations

import difflib
import re
import wave
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol

import numpy as np

from pokebot_runtime.lighting_controller import LightingController, LightingState

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HITMONLEE_CRY_WAV = (
    _REPO_ROOT
    / "embodiments"
    / "hitmonlee_v2"
    / "assets"
    / "audio"
    / "hitmonlee_activate_cry.wav"
)


class SkillCommand(str, Enum):
    """High-level companion skills triggered by voice commands."""

    NONE = "NONE"
    STAND_READY = "STAND_READY"
    TORCH_ON = "TORCH_ON"
    TORCH_OFF = "TORCH_OFF"
    TORCH_TOGGLE = "TORCH_TOGGLE"
    FOLLOW_UWB = "FOLLOW_UWB"
    MARTIAL_GUARD = "MARTIAL_GUARD"
    FRONT_KICK = "FRONT_KICK"
    SAFE_STOP = "SAFE_STOP"
    STANDBY = "STANDBY"


@dataclass(frozen=True)
class SafetyContext:
    """Real-time safety gates evaluated before executing dynamic skills (e.g. FRONT_KICK)."""

    front_clearance_m: float = 0.0  # Fail-closed default until LiDAR/D435i confirms clear zone
    estop_active: bool = False
    is_balanced: bool = True
    crowd_nearby: bool = False
    min_kick_clearance_m: float = 2.0

    def check_kick_safe(self) -> tuple[bool, str]:
        if self.estop_active:
            return False, "E-stop active"
        if not self.is_balanced:
            return False, "robot not balanced in ready stance"
        if self.crowd_nearby:
            return False, "pedestrian crowd detected nearby"
        if self.front_clearance_m < self.min_kick_clearance_m:
            return (
                False,
                (
                    f"insufficient front clearance ({self.front_clearance_m:.2f}m < "
                    f"{self.min_kick_clearance_m:.2f}m)"
                ),
            )
        return True, "clear"


@dataclass(frozen=True)
class VoiceAction:
    """Structured output of routing a voice command."""

    matched: bool
    wake_detected: bool
    raw_transcript: str
    normalized_command: str
    skill: SkillCommand
    target_lighting_state: LightingState | None = None
    audio_cue_path: Path | None = None
    executed: bool = False
    rejection_reason: str | None = None
    confidence: float = 0.0


class WakeWordDetector(Protocol):
    """Pluggable local wake-word detector interface (e.g. openWakeWord)."""

    def detect(self, audio_pcm: np.ndarray, sample_rate_hz: int = 16000) -> tuple[bool, float]: ...


class SpeechToTextBackend(Protocol):
    """Pluggable offline speech-to-text interface (e.g. Whisper-tiny local)."""

    def transcribe(
        self, audio_pcm: np.ndarray, sample_rate_hz: int = 16000
    ) -> tuple[str, float]: ...


class OpenWakeWordBackend:
    """Lazy-loading Jetson adapter for `openWakeWord` (offline ONNX/TFLite models)."""

    def __init__(
        self,
        model_path: str | Path,
        threshold: float = 0.55,
    ) -> None:
        self.model_path = Path(model_path)
        self.threshold = float(threshold)
        self._model: object | None = None

    def _ensure_loaded(self) -> object:
        if self._model is None:
            try:
                from openwakeword.model import Model  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError(
                    "openWakeWord is not installed. Install `openwakeword` on Jetson Orin NX "
                    "or pass a custom WakeWordDetector backend."
                ) from exc
            self._model = Model(wakeword_models=[str(self.model_path)])
        return self._model

    def detect(self, audio_pcm: np.ndarray, sample_rate_hz: int = 16000) -> tuple[bool, float]:
        if sample_rate_hz != 16000:
            raise ValueError(f"openWakeWord requires 16000 Hz PCM, got {sample_rate_hz} Hz")
        model = self._ensure_loaded()
        pcm_i16 = np.asarray(audio_pcm, dtype=np.int16).ravel()
        scores = model.predict(pcm_i16)  # type: ignore[attr-defined]
        peak = max((float(v) for v in scores.values()), default=0.0)
        return peak >= self.threshold, peak


class WhisperTinyBackend:
    """Lazy-loading Jetson adapter for offline local `Whisper-tiny` (`faster-whisper`)."""

    def __init__(
        self,
        model_size_or_path: str | Path = "tiny.en",
        device: str = "cuda",
        compute_type: str = "float16",
    ) -> None:
        self.model_size_or_path = str(model_size_or_path)
        self.device = device
        self.compute_type = compute_type
        self._model: object | None = None

    def _ensure_loaded(self) -> object:
        if self._model is None:
            try:
                from faster_whisper import WhisperModel  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError(
                    "faster-whisper is not installed. Install `faster-whisper` with local "
                    "`tiny.en` weights on Jetson Orin NX or pass a custom SpeechToTextBackend."
                ) from exc
            # Enforce strictly offline local model loading (zero cloud dependency).
            self._model = WhisperModel(
                self.model_size_or_path,
                device=self.device,
                compute_type=self.compute_type,
                local_files_only=True,
            )
        return self._model

    def transcribe(
        self, audio_pcm: np.ndarray, sample_rate_hz: int = 16000
    ) -> tuple[str, float]:
        if sample_rate_hz != 16000:
            raise ValueError(f"WhisperTinyBackend expects 16000 Hz PCM, got {sample_rate_hz} Hz")
        model = self._ensure_loaded()
        audio_f32 = np.asarray(audio_pcm, dtype=np.float32).ravel()
        if np.max(np.abs(audio_f32)) > 1.5:
            audio_f32 = audio_f32 / 32768.0
        segments, _info = model.transcribe(audio_f32, language="en", beam_size=1)  # type: ignore[attr-defined]
        parts = [seg.text.strip() for seg in segments if getattr(seg, "text", "").strip()]
        return " ".join(parts), 0.90 if parts else 0.0


def generate_hitmonlee_cry_wav(
    output_path: str | Path | None = None,
    sample_rate_hz: int = 24000,
    duration_s: float = 0.85,
) -> Path:
    """Synthesize a deterministic metallic-synth Hitmonlee activation chime/cry WAV.

    Pure Python `wave` + `numpy` with zero external downloads or randomness.
    """
    target_path = Path(output_path) if output_path is not None else DEFAULT_HITMONLEE_CRY_WAV
    target_path.parent.mkdir(parents=True, exist_ok=True)

    n_samples = max(1, round(sample_rate_hz * duration_s))
    t = np.linspace(0.0, duration_s, n_samples, endpoint=False, dtype=np.float64)

    # Phase 1 (0.00..0.18 s): Actuator bus energize swell + rising metallic FM harmonic
    p1_env = np.exp(-0.5 * ((t - 0.11) / 0.065) ** 2)
    f1_inst = 180.0 + 360.0 * np.clip(t / 0.18, 0.0, 1.0)
    phi1 = 2.0 * np.pi * np.cumsum(f1_inst) / sample_rate_hz
    mod1 = 1.6 * np.sin(2.5 * phi1)
    phase1 = 0.32 * p1_env * np.sin(phi1 + mod1)

    # Phase 2 (0.16..0.58 s): Resonant martial metallic-synth cry ("HI-YAA" formant glide)
    t2 = np.clip((t - 0.16) / 0.42, 0.0, 1.0)
    p2_mask = ((t >= 0.15) & (t <= 0.62)).astype(np.float64)
    p2_attack = np.clip((t - 0.15) / 0.035, 0.0, 1.0)
    p2_decay = np.exp(-4.2 * np.clip(t - 0.24, 0.0, None))
    p2_env = p2_mask * p2_attack * p2_decay
    # Crisp pitch rise then confident drop
    f2_inst = 520.0 + 460.0 * np.sin(np.pi * np.clip(t2 * 1.15, 0.0, 1.0)) - 140.0 * (t2**2)
    phi2 = 2.0 * np.pi * np.cumsum(f2_inst) / sample_rate_hz
    fm_index = 2.2 * np.exp(-3.0 * t2) + 0.45
    metallic_carrier = np.sin(phi2 + fm_index * np.sin(1.4142 * phi2))
    fifth_harmonic = 0.35 * np.sin(1.5 * phi2)
    phase2 = 0.58 * p2_env * (metallic_carrier + fifth_harmonic)

    # Phase 3 (0.48..0.85 s): Luxury brushed-titanium harmonic chime tail (A4 + E5 + A5)
    t3 = np.clip(t - 0.48, 0.0, None)
    p3_mask = (t >= 0.48).astype(np.float64)
    p3_attack = np.clip(t3 / 0.015, 0.0, 1.0)
    p3_env = p3_mask * p3_attack * np.exp(-7.5 * t3)
    chime = (
        0.55 * np.sin(2.0 * np.pi * 440.0 * t3)
        + 0.30 * np.sin(2.0 * np.pi * 659.25 * t3)
        + 0.18 * np.sin(2.0 * np.pi * 880.0 * t3)
        + 0.10 * np.sin(2.0 * np.pi * 1318.5 * t3)
    )
    phase3 = 0.36 * p3_env * chime

    signal = phase1 + phase2 + phase3
    # Remove any DC offset and apply smooth cosine fade-in / fade-out
    signal = signal - float(np.mean(signal))
    fade_in = min(n_samples // 10, int(0.012 * sample_rate_hz))
    fade_out = min(n_samples // 6, int(0.045 * sample_rate_hz))
    if fade_in > 1:
        signal[:fade_in] *= 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade_in)))
    if fade_out > 1:
        signal[-fade_out:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_out)))

    peak = float(np.max(np.abs(signal)))
    if peak > 1e-9:
        # Normalize cleanly to -1.5 dBFS (~0.84) to guarantee zero clipping
        signal = signal * (0.84 / peak)

    pcm_int16 = np.clip(np.round(signal * 32767.0), -32768, 32767).astype("<i2")

    with wave.open(str(target_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate_hz)
        wf.writeframes(pcm_int16.tobytes())

    return target_path


def _clean_text(text: str) -> str:
    lowered = text.lower().strip()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()


# Canonical phrase dictionary (longest/most specific phrases checked first).
_COMMAND_PHRASES: list[tuple[str, SkillCommand]] = [
    ("torch off", SkillCommand.TORCH_OFF),
    ("lights off", SkillCommand.TORCH_OFF),
    ("light off", SkillCommand.TORCH_OFF),
    ("flashlight off", SkillCommand.TORCH_OFF),
    ("beam off", SkillCommand.TORCH_OFF),
    ("lights on", SkillCommand.TORCH_ON),
    ("light on", SkillCommand.TORCH_ON),
    ("torch on", SkillCommand.TORCH_ON),
    ("flashlight on", SkillCommand.TORCH_ON),
    ("beam on", SkillCommand.TORCH_ON),
    ("torch", SkillCommand.TORCH_TOGGLE),
    ("flashlight", SkillCommand.TORCH_TOGGLE),
    ("activate", SkillCommand.STAND_READY),
    ("wake up", SkillCommand.STAND_READY),
    ("power on", SkillCommand.STAND_READY),
    ("stand ready", SkillCommand.STAND_READY),
    ("follow me", SkillCommand.FOLLOW_UWB),
    ("follow", SkillCommand.FOLLOW_UWB),
    ("walk with me", SkillCommand.FOLLOW_UWB),
    ("come with me", SkillCommand.FOLLOW_UWB),
    ("fight stance", SkillCommand.MARTIAL_GUARD),
    ("fighting stance", SkillCommand.MARTIAL_GUARD),
    ("guard stance", SkillCommand.MARTIAL_GUARD),
    ("martial guard", SkillCommand.MARTIAL_GUARD),
    ("guard", SkillCommand.MARTIAL_GUARD),
    ("front kick", SkillCommand.FRONT_KICK),
    ("high kick", SkillCommand.FRONT_KICK),
    ("kick", SkillCommand.FRONT_KICK),
    ("stand down", SkillCommand.STANDBY),
    ("sleep", SkillCommand.STANDBY),
    ("rest", SkillCommand.STANDBY),
    ("standby", SkillCommand.STANDBY),
    ("freeze", SkillCommand.SAFE_STOP),
    ("halt", SkillCommand.SAFE_STOP),
    ("stop", SkillCommand.SAFE_STOP),
]

_EMERGENCY_STOP_PHRASES = frozenset({"stop", "freeze", "halt"})


class WakeWordRouter:
    """Offline wake-word & voice command router for Jetson Orin NX.

    Works identically for all 151 Pokemon robots by parameterizing `wake_word`,
    `robot_id`, and `activate_audio_path`.
    """

    def __init__(
        self,
        wake_word: str = "hitmonlee",
        robot_id: str = "hitmonlee_v2",
        wake_aliases: tuple[str, ...] | None = None,
        activate_audio_path: Path | None = None,
        wake_detector: WakeWordDetector | None = None,
        stt_backend: SpeechToTextBackend | None = None,
        fuzzy_threshold: float = 0.78,
        allow_unaddressed_stop: bool = True,
        wake_window_s: float = 5.0,
    ) -> None:
        self.wake_word = _clean_text(wake_word)
        self.robot_id = robot_id
        self.fuzzy_threshold = float(fuzzy_threshold)
        self.allow_unaddressed_stop = allow_unaddressed_stop
        self.wake_window_s = float(wake_window_s)
        self.wake_detector = wake_detector
        self.stt_backend = stt_backend
        self.activate_audio_path = activate_audio_path or DEFAULT_HITMONLEE_CRY_WAV

        if wake_aliases is not None:
            self.wake_aliases = tuple(_clean_text(a) for a in wake_aliases if _clean_text(a))
        elif self.wake_word == "hitmonlee":
            # Common offline Whisper-tiny phonetic transcriptions of "Hitmonlee"
            self.wake_aliases = (
                "hitmonlee",
                "hit mon lee",
                "hitman lee",
                "hit monly",
                "hitmon lee",
                "it mon lee",
            )
        else:
            self.wake_aliases = (self.wake_word,)

        self._last_wake_time_s: float | None = None

    def _strip_wake_prefix(self, cleaned: str) -> tuple[bool, str, float]:
        """Detect wake phrase at the start of `cleaned` (exact or fuzzy) and return remainder."""
        if not cleaned:
            return False, "", 0.0

        # 1. Exact alias prefix match (longest first)
        for alias in sorted(self.wake_aliases, key=len, reverse=True):
            if cleaned == alias:
                return True, "", 1.0
            if cleaned.startswith(alias + " "):
                return True, cleaned[len(alias) :].strip(), 1.0

        # 2. Fuzzy match on first 1..3 tokens against wake word / aliases
        tokens = cleaned.split()
        best_score = 0.0
        best_consumed = 0
        for n_tok in (1, 2, 3):
            if len(tokens) < n_tok:
                continue
            prefix = " ".join(tokens[:n_tok])
            prefix_compact = prefix.replace(" ", "")
            for alias in self.wake_aliases:
                alias_compact = alias.replace(" ", "")
                score = max(
                    difflib.SequenceMatcher(None, prefix, alias).ratio(),
                    difflib.SequenceMatcher(None, prefix_compact, alias_compact).ratio(),
                )
                if score > best_score:
                    best_score = score
                    best_consumed = n_tok

        if best_score >= self.fuzzy_threshold:
            remainder = " ".join(tokens[best_consumed:]).strip()
            return True, remainder, best_score

        return False, cleaned, 0.0

    def _match_command(self, command_text: str) -> tuple[SkillCommand, float]:
        """Map cleaned command text to a `SkillCommand` via deterministic rule + fuzzy match."""
        if not command_text:
            return SkillCommand.NONE, 0.0

        # 1. Exact / substring phrase priority match
        for phrase, skill in _COMMAND_PHRASES:
            if command_text == phrase or re.search(rf"\b{re.escape(phrase)}\b", command_text):
                return skill, 1.0

        # 2. Deterministic fuzzy fallback for noisy offline Whisper-tiny output
        best_skill = SkillCommand.NONE
        best_score = 0.0
        for phrase, skill in _COMMAND_PHRASES:
            score = difflib.SequenceMatcher(None, command_text, phrase).ratio()
            if score > best_score:
                best_score = score
                best_skill = skill

        if best_score >= self.fuzzy_threshold:
            return best_skill, best_score

        return SkillCommand.NONE, 0.0

    def _resolve_lighting_target(
        self,
        skill: SkillCommand,
        lighting_controller: LightingController | None,
    ) -> LightingState | None:
        if skill == SkillCommand.STAND_READY:
            return LightingState.ACTIVATING
        if skill == SkillCommand.TORCH_ON:
            return LightingState.TORCH
        if skill == SkillCommand.TORCH_OFF:
            return LightingState.ACTIVE
        if skill == SkillCommand.TORCH_TOGGLE:
            if (
                lighting_controller is not None
                and lighting_controller.state == LightingState.TORCH
            ):
                return LightingState.ACTIVE
            return LightingState.TORCH
        if skill == SkillCommand.STANDBY:
            return LightingState.STANDBY
        if skill in (SkillCommand.FOLLOW_UWB, SkillCommand.MARTIAL_GUARD, SkillCommand.FRONT_KICK):
            return LightingState.ACTIVE
        return None

    def route_text(
        self,
        transcript: str,
        *,
        safety: SafetyContext | None = None,
        lighting_controller: LightingController | None = None,
        now_s: float = 0.0,
        wake_already_confirmed: bool = False,
        apply_lighting: bool = True,
    ) -> VoiceAction:
        """Route a transcribed phrase into a safety-checked `VoiceAction`."""
        cleaned = _clean_text(transcript)
        safety_ctx = safety or SafetyContext()

        wake_from_text, remainder, wake_score = self._strip_wake_prefix(cleaned)
        window_open = (
            self._last_wake_time_s is not None
            and (now_s - self._last_wake_time_s) <= self.wake_window_s
            and now_s >= self._last_wake_time_s
        )
        wake_detected = wake_already_confirmed or wake_from_text or window_open

        if wake_from_text or wake_already_confirmed:
            self._last_wake_time_s = now_s

        command_text = remainder if wake_from_text else cleaned

        # Allow unaddressed emergency stop ("stop", "freeze") for public-street safety
        if not wake_detected:
            if self.allow_unaddressed_stop and command_text in _EMERGENCY_STOP_PHRASES:
                return VoiceAction(
                    matched=True,
                    wake_detected=False,
                    raw_transcript=transcript,
                    normalized_command=command_text,
                    skill=SkillCommand.SAFE_STOP,
                    target_lighting_state=None,
                    audio_cue_path=None,
                    executed=True,
                    rejection_reason=None,
                    confidence=1.0,
                )
            return VoiceAction(
                matched=False,
                wake_detected=False,
                raw_transcript=transcript,
                normalized_command="",
                skill=SkillCommand.NONE,
                executed=False,
                confidence=0.0,
            )

        # Wake word alone opens the follow-up wake window without issuing a skill yet
        if not command_text:
            return VoiceAction(
                matched=False,
                wake_detected=True,
                raw_transcript=transcript,
                normalized_command="",
                skill=SkillCommand.NONE,
                executed=False,
                confidence=wake_score if wake_from_text else 1.0,
            )

        skill, cmd_score = self._match_command(command_text)
        if skill == SkillCommand.NONE:
            return VoiceAction(
                matched=False,
                wake_detected=True,
                raw_transcript=transcript,
                normalized_command=command_text,
                skill=SkillCommand.NONE,
                executed=False,
                rejection_reason="unrecognized command",
                confidence=0.0,
            )

        # Safety gates
        executed = True
        rejection_reason: str | None = None
        if safety_ctx.estop_active and skill not in (SkillCommand.SAFE_STOP, SkillCommand.STANDBY):
            executed = False
            rejection_reason = "E-stop active"
        elif skill == SkillCommand.FRONT_KICK:
            kick_ok, reason = safety_ctx.check_kick_safe()
            if not kick_ok:
                executed = False
                rejection_reason = reason

        target_lighting = self._resolve_lighting_target(skill, lighting_controller)
        audio_cue = self.activate_audio_path if skill == SkillCommand.STAND_READY else None

        if executed and apply_lighting and lighting_controller is not None:
            if skill == SkillCommand.STAND_READY:
                lighting_controller.trigger_activate()
            elif skill == SkillCommand.TORCH_ON:
                lighting_controller.set_torch(True)
            elif skill == SkillCommand.TORCH_OFF:
                lighting_controller.set_torch(False)
            elif skill == SkillCommand.TORCH_TOGGLE:
                lighting_controller.toggle_torch()
            elif skill == SkillCommand.STANDBY:
                lighting_controller.set_state(LightingState.STANDBY)
            elif target_lighting is not None and lighting_controller.state in (
                LightingState.STANDBY,
                LightingState.OFF,
            ):
                lighting_controller.set_state(target_lighting)

        conf = min(wake_score if wake_from_text else 1.0, cmd_score)
        return VoiceAction(
            matched=True,
            wake_detected=True,
            raw_transcript=transcript,
            normalized_command=command_text,
            skill=skill,
            target_lighting_state=target_lighting if executed else None,
            audio_cue_path=audio_cue if executed else None,
            executed=executed,
            rejection_reason=rejection_reason,
            confidence=conf,
        )

    def route_audio(
        self,
        audio_pcm: np.ndarray,
        *,
        sample_rate_hz: int = 16000,
        safety: SafetyContext | None = None,
        lighting_controller: LightingController | None = None,
        now_s: float = 0.0,
    ) -> VoiceAction:
        """Full offline Jetson audio pipeline: `openWakeWord` -> `Whisper-tiny` -> command router."""
        wake_hit = False
        if self.wake_detector is not None:
            wake_hit, _wake_conf = self.wake_detector.detect(audio_pcm, sample_rate_hz)

        window_open = (
            self._last_wake_time_s is not None
            and (now_s - self._last_wake_time_s) <= self.wake_window_s
            and now_s >= self._last_wake_time_s
        )
        if not wake_hit and not window_open and self.wake_detector is not None:
            return VoiceAction(
                matched=False,
                wake_detected=False,
                raw_transcript="",
                normalized_command="",
                skill=SkillCommand.NONE,
                executed=False,
                confidence=0.0,
            )

        if self.stt_backend is None:
            raise RuntimeError(
                "No SpeechToTextBackend configured on WakeWordRouter for route_audio()."
            )

        transcript, _stt_conf = self.stt_backend.transcribe(audio_pcm, sample_rate_hz)
        return self.route_text(
            transcript,
            safety=safety,
            lighting_controller=lighting_controller,
            now_s=now_s,
            wake_already_confirmed=wake_hit,
        )
