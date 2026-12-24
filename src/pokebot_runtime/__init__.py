"""Pokebot Companion Runtime (`src/pokebot_runtime/`).

Hardware-deployable, deterministic companion runtime reusable across all 151
Pokemon embodiments on Jetson Orin NX:
- `lighting_controller`: 5-channel monochrome luxury LED & dual-mode OLED/TIR eye controller.
- `voice_wake`: Offline wake-word & command router (`openWakeWord` + `Whisper-tiny` + local parser)
  and deterministic audio cry synthesizer.
- `street_follower`: UWB pocket-tag tracker, 360-deg LiDAR obstacle/crowd avoidance,
  hard public-street safety watchdog, and closed-loop simulation verifier.
"""

from __future__ import annotations

from pokebot_runtime.lighting_controller import (
    COOL_WHITE_RGB,
    FAULT_RED_RGB,
    ICE_WHITE_RGB,
    OFF_RGB,
    WARM_AMBER_RGB,
    LightingCommand,
    LightingConfig,
    LightingController,
    LightingState,
    ThermalTelemetry,
)
from pokebot_runtime.street_follower import (
    CompanionMode,
    LidarScan,
    LocalObstacleAvoidance,
    ScenarioResult,
    StreetCompanionController,
    StreetHealthTelemetry,
    StreetSafetyConfig,
    UWBEstimate,
    UWBTrackerFilter,
    VelocityCommand,
    simulate_street_follow_scenario,
)
from pokebot_runtime.voice_wake import (
    DEFAULT_HITMONLEE_CRY_WAV,
    OpenWakeWordBackend,
    SafetyContext,
    SkillCommand,
    SpeechToTextBackend,
    VoiceAction,
    WakeWordDetector,
    WakeWordRouter,
    WhisperTinyBackend,
    generate_hitmonlee_cry_wav,
)

__all__ = [
    "COOL_WHITE_RGB",
    "DEFAULT_HITMONLEE_CRY_WAV",
    "FAULT_RED_RGB",
    "ICE_WHITE_RGB",
    "OFF_RGB",
    "WARM_AMBER_RGB",
    "CompanionMode",
    "LidarScan",
    "LightingCommand",
    "LightingConfig",
    "LightingController",
    "LightingState",
    "LocalObstacleAvoidance",
    "OpenWakeWordBackend",
    "SafetyContext",
    "ScenarioResult",
    "SkillCommand",
    "SpeechToTextBackend",
    "StreetCompanionController",
    "StreetHealthTelemetry",
    "StreetSafetyConfig",
    "ThermalTelemetry",
    "UWBEstimate",
    "UWBTrackerFilter",
    "VelocityCommand",
    "VoiceAction",
    "WakeWordDetector",
    "WakeWordRouter",
    "WhisperTinyBackend",
    "generate_hitmonlee_cry_wav",
    "simulate_street_follow_scenario",
]
