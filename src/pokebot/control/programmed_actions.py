"""Trigger-agnostic, environment-aware Programmed Actions Framework (`programmed_actions.py`).

Reusable across all 151 Pokemon embodiments for Checkpoint 1 deterministic
whole-body actions (distinct from Checkpoint 2 Learned/RL Actions):

  - **Fail-closed sensor safety (C1):** `EnvironmentSnapshot` defaults are
    strictly fail-closed (0.0 m clearance, `is_balanced=False`,
    `sensor_health_ok=False`). Every numeric field is validated for
    `math.isfinite()` and physical bounds (`SENSOR_INVALID`), and sensor
    freshness is enforced via `max_sensor_age_s` (`STALE_SENSOR_DATA`).
  - **Stateful action lifecycle & mid-action safety watchdog (C2):**
    `IDLE -> ENTER -> HOLD -> RETURN -> ABORT_TO_NEUTRAL -> IDLE` with `tick()`,
    priority preemption (`SAFE_STOP > VOICE/BUTTON > STIMULUS > FREE_ROAM_IDLE`),
    explicit `cancel_active_action()`, and continuous mid-action re-checking of
    E-stop, balance, thermal, sensor validity, and hard obstacle/crowd bounds.
  - **Trigger-agnostic & decoupled bindings (M3/M4):** Voice phrases,
    controller button maps, stimulus maps, and free-roam idle weights live
    outside `ProgrammedActionSpec` and load from per-embodiment
    `embodiments/<robot_id>/spec/programmed_actions.json`.
  - **Multi-modal explainable feedback (M1/M2):** Every decision and abort
    emits a violation-accurate `voice_response`, triggers real non-blocking
    monochrome pulses / `THERMAL_WARN` / `FAULT_ESTOP` on `LightingController`,
    and appends a unified structured JSONL audit record.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from pokebot.hri.lighting_controller import (
    COOL_WHITE_RGB,
    FAULT_RED_RGB,
    ICE_WHITE_RGB,
    WARM_AMBER_RGB,
    LightingController,
    LightingState,
    RGB,
)
from pokebot.hri.voice_wake import SkillCommand, VoiceAction


class TriggerSource(str, Enum):
    """Abstract trigger channel decoupled from specific hardware/SDKs."""

    VOICE = "voice"
    CONTROLLER_BUTTON = "controller_button"
    VISUAL_STIMULUS = "visual_stimulus"
    TOUCH_STIMULUS = "touch_stimulus"
    AUDIO_STIMULUS = "audio_stimulus"
    FREE_ROAM_IDLE = "free_roam_idle"
    API = "api"


DEFAULT_SOURCE_PRIORITIES: dict[TriggerSource, int] = {
    TriggerSource.VOICE: 50,
    TriggerSource.CONTROLLER_BUTTON: 50,
    TriggerSource.API: 45,
    TriggerSource.TOUCH_STIMULUS: 30,
    TriggerSource.AUDIO_STIMULUS: 30,
    TriggerSource.VISUAL_STIMULUS: 25,
    TriggerSource.FREE_ROAM_IDLE: 10,
}


class ActionDecision(str, Enum):
    """Pre-flight environment assessment verdict."""

    EXECUTE_FULL = "EXECUTE_FULL"
    EXECUTE_REDUCED = "EXECUTE_REDUCED"
    REJECTED = "REJECTED"


class ActionPhase(str, Enum):
    """Stateful execution lifecycle phase for an active programmed action."""

    IDLE = "IDLE"
    ENTER = "ENTER"
    HOLD = "HOLD"
    RETURN = "RETURN"
    ABORT_TO_NEUTRAL = "ABORT_TO_NEUTRAL"


@dataclass(frozen=True)
class EnvironmentSnapshot:
    """Sensor-agnostic physical & safety snapshot of the robot's surroundings.

    Defaults are STRICTLY FAIL-CLOSED so missing sensor telemetry never
    authorizes motion. Use `EnvironmentSnapshot.nominal_open_room()` explicitly
    for clear-room simulation or unit tests.
    """

    front_clearance_m: float = 0.0
    left_clearance_m: float = 0.0
    right_clearance_m: float = 0.0
    rear_clearance_m: float = 0.0
    overhead_clearance_m: float = 0.0
    crowd_distance_m: float = 0.0
    floor_slope_deg: float = 0.0
    is_balanced: bool = False
    estop_active: bool = False
    motor_max_temp_c: float = 40.0
    battery_soc_pct: float = 0.0
    sensor_health_ok: bool = False
    timestamp_s: float | None = None

    @classmethod
    def nominal_open_room(cls, *, timestamp_s: float = 0.0, **overrides: Any) -> "EnvironmentSnapshot":
        """Explicit clear-room helper for tests & open-floor simulations."""
        base: dict[str, Any] = {
            "front_clearance_m": 3.5,
            "left_clearance_m": 2.2,
            "right_clearance_m": 2.2,
            "rear_clearance_m": 2.2,
            "overhead_clearance_m": 2.6,
            "crowd_distance_m": 3.5,
            "floor_slope_deg": 0.0,
            "is_balanced": True,
            "estop_active": False,
            "motor_max_temp_c": 38.0,
            "battery_soc_pct": 85.0,
            "sensor_health_ok": True,
            "timestamp_s": timestamp_s,
        }
        base.update(overrides)
        return cls(**base)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SpatialEnvelope:
    """Minimum spatial & physical requirements to safely run an action variant."""

    min_front_m: float = 0.45
    min_left_m: float = 0.35
    min_right_m: float = 0.35
    min_rear_m: float = 0.35
    min_overhead_m: float = 1.42
    min_crowd_m: float = 0.65
    max_slope_deg: float = 10.0
    max_motor_temp_c: float = 76.0
    min_battery_soc_pct: float = 15.0
    require_balanced: bool = True


@dataclass(frozen=True)
class LightingFeedback:
    """Monochrome luxury visual response explaining why an action ran, reduced, or declined."""

    pattern: str  # "steady_confirm" | "double_pulse_reduced" | "alert_reject" | "abort_neutral"
    rgb: RGB
    target_state: LightingState
    blink_count: int = 0
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "pattern": self.pattern,
            "rgb": [round(c, 3) for c in self.rgb],
            "target_state": self.target_state.value,
            "blink_count": self.blink_count,
            "description": self.description,
        }


@dataclass(frozen=True)
class ProgrammedActionSpec:
    """Hardware- and controller-agnostic specification for one Programmed Action."""

    action_id: str
    display_name: str
    description: str
    enter_s: float = 0.70
    default_hold_s: float = 2.20
    min_hold_s: float = 0.50
    max_hold_s: float = 15.00
    return_s: float = 0.75
    abort_return_s: float = 0.45
    full_envelope: SpatialEnvelope = field(default_factory=SpatialEnvelope)
    reduced_envelope: SpatialEnvelope | None = None
    reduced_scale: float = 0.52
    reduced_description: str = ""
    allow_in_free_roam_idle: bool = True
    free_roam_weight: float = 1.0
    voice_confirm_full: str = ""
    confirm_rgb: RGB = COOL_WHITE_RGB

    def __post_init__(self) -> None:
        if not self.action_id.strip():
            raise ValueError("action_id must be non-empty")
        if self.enter_s <= 0.0 or self.return_s <= 0.0 or self.abort_return_s <= 0.0:
            raise ValueError(f"{self.action_id}: enter_s, return_s, abort_return_s must be > 0")
        if not (0.0 < self.min_hold_s <= self.default_hold_s <= self.max_hold_s):
            raise ValueError(
                f"{self.action_id}: require 0 < min_hold_s ({self.min_hold_s}) <= "
                f"default_hold_s ({self.default_hold_s}) <= max_hold_s ({self.max_hold_s})"
            )
        if not (0.0 < self.reduced_scale <= 1.0):
            raise ValueError(f"{self.action_id}: reduced_scale must be in (0, 1], got {self.reduced_scale}")
        if self.reduced_envelope is not None:
            f_env, r_env = self.full_envelope, self.reduced_envelope
            if (
                r_env.min_front_m > f_env.min_front_m + 1e-6
                or r_env.min_left_m > f_env.min_left_m + 1e-6
                or r_env.min_right_m > f_env.min_right_m + 1e-6
                or r_env.min_rear_m > f_env.min_rear_m + 1e-6
                or r_env.min_overhead_m > f_env.min_overhead_m + 1e-6
                or r_env.min_crowd_m > f_env.min_crowd_m + 1e-6
            ):
                raise ValueError(f"{self.action_id}: reduced_envelope cannot be stricter than full_envelope")


@dataclass(frozen=True)
class ActionRequest:
    """Unified trigger request submitted to `ProgrammedActionDispatcher`."""

    action_id: str
    trigger_source: TriggerSource = TriggerSource.API
    requested_hold_s: float | None = None
    trigger_detail: str = ""
    timestamp_s: float = 0.0
    priority: int | None = None
    cancel_active: bool = False

    def effective_priority(self) -> int:
        if self.cancel_active:
            return 100
        if self.priority is not None:
            return int(self.priority)
        return DEFAULT_SOURCE_PRIORITIES.get(self.trigger_source, 40)


@dataclass(frozen=True)
class ActionOutcome:
    """Complete explainable result of evaluating & scheduling a programmed action."""

    decision: ActionDecision
    action_id: str
    display_name: str
    trigger_source: TriggerSource
    variant: str  # "full" | "reduced" | "none"
    scale_factor: float
    enter_s: float
    effective_hold_s: float
    return_s: float
    total_duration_s: float
    reason_code: str
    voice_response: str
    lighting_cue: LightingFeedback
    log_record: dict[str, Any]

    @property
    def accepted(self) -> bool:
        return self.decision in (ActionDecision.EXECUTE_FULL, ActionDecision.EXECUTE_REDUCED)


@dataclass(frozen=True)
class ActiveActionState:
    """Live state of the currently executing programmed action (returned by `tick()`)."""

    phase: ActionPhase
    action_id: str | None = None
    variant: str = "none"
    scale_factor: float = 0.0
    phase_elapsed_s: float = 0.0
    action_elapsed_s: float = 0.0
    enter_s: float = 0.0
    hold_s: float = 0.0
    return_s: float = 0.0
    priority: int = 0
    aborted: bool = False
    abort_reason: str | None = None
    voice_response: str | None = None
    lighting_cue: LightingFeedback | None = None


# ---------------------------------------------------------------------------
# Default Hitmonlee Checkpoint 1 Programmed Actions & Decoupled Trigger Maps
# ---------------------------------------------------------------------------

DEFAULT_PROGRAMMED_ACTIONS: dict[str, ProgrammedActionSpec] = {
    "guard": ProgrammedActionSpec(
        action_id="guard",
        display_name="Martial Guard",
        description="Boxing guard stance: fists clenched at brow height, elbows tucked, athletic knee flex.",
        enter_s=0.65,
        default_hold_s=2.40,
        min_hold_s=0.60,
        max_hold_s=18.0,
        return_s=0.65,
        full_envelope=SpatialEnvelope(
            min_front_m=0.55,
            min_left_m=0.35,
            min_right_m=0.35,
            min_rear_m=0.35,
            min_overhead_m=1.42,
            min_crowd_m=0.55,
            max_slope_deg=10.0,
        ),
        reduced_envelope=SpatialEnvelope(
            min_front_m=0.35,
            min_left_m=0.28,
            min_right_m=0.28,
            min_rear_m=0.25,
            min_overhead_m=1.38,
            min_crowd_m=0.35,
            max_slope_deg=12.0,
        ),
        reduced_scale=0.60,
        reduced_description="compact shell guard with elbows pinned close to torso",
        allow_in_free_roam_idle=True,
        free_roam_weight=1.0,
        voice_confirm_full="Guard up.",
    ),
    "hayyaa": ProgrammedActionSpec(
        action_id="hayyaa",
        display_name="Hayyaa Martial Kick",
        description="Battle guard + lateral COM transfer onto left support foot + high martial front kick.",
        enter_s=0.85,
        default_hold_s=1.00,
        min_hold_s=0.50,
        max_hold_s=2.20,
        return_s=0.80,
        full_envelope=SpatialEnvelope(
            min_front_m=2.00,
            min_left_m=0.55,
            min_right_m=0.55,
            min_rear_m=0.45,
            min_overhead_m=1.55,
            min_crowd_m=2.00,
            max_slope_deg=3.0,
            max_motor_temp_c=72.0,
            min_battery_soc_pct=20.0,
        ),
        reduced_envelope=SpatialEnvelope(
            min_front_m=0.85,
            min_left_m=0.40,
            min_right_m=0.40,
            min_rear_m=0.35,
            min_overhead_m=1.42,
            min_crowd_m=0.90,
            max_slope_deg=6.0,
            max_motor_temp_c=75.0,
            min_battery_soc_pct=16.0,
        ),
        reduced_scale=0.42,
        reduced_description="compact double-support battle-guard stance (no extended kick)",
        allow_in_free_roam_idle=False,
        free_roam_weight=0.0,
        voice_confirm_full="Hayyaa!",
        confirm_rgb=ICE_WHITE_RGB,
    ),
    "t_pose": ProgrammedActionSpec(
        action_id="t_pose",
        display_name="T-Pose",
        description="Symmetric +-90 deg horizontal arm wing raise with neutral open hands.",
        enter_s=0.75,
        default_hold_s=2.20,
        min_hold_s=0.50,
        max_hold_s=12.0,
        return_s=0.75,
        full_envelope=SpatialEnvelope(
            min_front_m=0.45,
            min_left_m=0.72,
            min_right_m=0.72,
            min_rear_m=0.35,
            min_overhead_m=1.45,
            min_crowd_m=0.85,
            max_slope_deg=9.0,
        ),
        reduced_envelope=SpatialEnvelope(
            min_front_m=0.40,
            min_left_m=0.42,
            min_right_m=0.42,
            min_rear_m=0.30,
            min_overhead_m=1.40,
            min_crowd_m=0.50,
            max_slope_deg=10.0,
        ),
        reduced_scale=0.50,
        reduced_description="compact half-wing elbow-tucked T-Pose",
        allow_in_free_roam_idle=False,
        free_roam_weight=0.0,
        voice_confirm_full="T-Pose engaged.",
    ),
    "crouch": ProgrammedActionSpec(
        action_id="crouch",
        display_name="Athletic Crouch",
        description="Deep athletic martial squat with counter-balanced arms and upright torso.",
        enter_s=0.75,
        default_hold_s=2.40,
        min_hold_s=0.60,
        max_hold_s=15.0,
        return_s=0.75,
        full_envelope=SpatialEnvelope(
            min_front_m=0.45,
            min_left_m=0.35,
            min_right_m=0.35,
            min_rear_m=0.45,
            min_overhead_m=1.35,
            min_crowd_m=0.50,
            max_slope_deg=8.0,
        ),
        reduced_envelope=SpatialEnvelope(
            min_front_m=0.35,
            min_left_m=0.30,
            min_right_m=0.30,
            min_rear_m=0.30,
            min_overhead_m=1.35,
            min_crowd_m=0.40,
            max_slope_deg=11.0,
        ),
        reduced_scale=0.55,
        reduced_description="shallow athletic knee bend",
        allow_in_free_roam_idle=True,
        free_roam_weight=0.6,
        voice_confirm_full="Crouching low.",
    ),
    "dab": ProgrammedActionSpec(
        action_id="dab",
        display_name="Dab (Athletic Snap)",
        description="Cam Newton / Migos biomechanical dab: left fly-arm locked straight on a sleek ~18-deg diagonal, right elbow sharply tucked across visor brow, expressive hip-yaw twist & grounded swagger dip.",
        enter_s=0.45,
        default_hold_s=2.00,
        min_hold_s=0.50,
        max_hold_s=8.0,
        return_s=0.60,
        full_envelope=SpatialEnvelope(
            min_front_m=0.55,
            min_left_m=0.70,
            min_right_m=0.45,
            min_rear_m=0.35,
            min_overhead_m=1.62,
            min_crowd_m=0.80,
            max_slope_deg=8.0,
        ),
        reduced_envelope=SpatialEnvelope(
            min_front_m=0.40,
            min_left_m=0.42,
            min_right_m=0.35,
            min_rear_m=0.30,
            min_overhead_m=1.45,
            min_crowd_m=0.50,
            max_slope_deg=10.0,
        ),
        reduced_scale=0.52,
        reduced_description="compact narrow-arm dab with bent trailing elbow",
        allow_in_free_roam_idle=True,
        free_roam_weight=0.5,
        voice_confirm_full="Dabbing.",
    ),
    "wave": ProgrammedActionSpec(
        action_id="wave",
        display_name="Friendly Wave",
        description="Right arm raised high with oscillatory friendly forearm/wrist greeting wave.",
        enter_s=0.65,
        default_hold_s=2.60,
        min_hold_s=0.80,
        max_hold_s=10.0,
        return_s=0.65,
        full_envelope=SpatialEnvelope(
            min_front_m=0.45,
            min_left_m=0.35,
            min_right_m=0.62,
            min_rear_m=0.35,
            min_overhead_m=1.68,
            min_crowd_m=0.55,
            max_slope_deg=10.0,
        ),
        reduced_envelope=SpatialEnvelope(
            min_front_m=0.35,
            min_left_m=0.30,
            min_right_m=0.38,
            min_rear_m=0.25,
            min_overhead_m=1.40,
            min_crowd_m=0.40,
            max_slope_deg=12.0,
        ),
        reduced_scale=0.55,
        reduced_description="chest-height compact greeting wave",
        allow_in_free_roam_idle=True,
        free_roam_weight=1.4,
        voice_confirm_full="Hello there!",
    ),
    "uwu": ProgrammedActionSpec(
        action_id="uwu",
        display_name="UwU Shy Pose",
        description="Elbows tucked in, index fingertips pointing together at chest height, pigeon-toed inward stance.",
        enter_s=0.75,
        default_hold_s=2.40,
        min_hold_s=0.60,
        max_hold_s=10.0,
        return_s=0.75,
        full_envelope=SpatialEnvelope(
            min_front_m=0.45,
            min_left_m=0.35,
            min_right_m=0.35,
            min_rear_m=0.35,
            min_overhead_m=1.42,
            min_crowd_m=0.45,
            max_slope_deg=8.0,
        ),
        reduced_envelope=SpatialEnvelope(
            min_front_m=0.35,
            min_left_m=0.30,
            min_right_m=0.30,
            min_rear_m=0.30,
            min_overhead_m=1.38,
            min_crowd_m=0.35,
            max_slope_deg=11.0,
        ),
        reduced_scale=0.60,
        reduced_description="upper-body shy pose with flat stable feet",
        allow_in_free_roam_idle=True,
        free_roam_weight=0.8,
        voice_confirm_full="UwU.",
    ),
}

# Decoupled trigger binding tables (swappable per controller/fob/robot without touching action specs!)
DEFAULT_VOICE_SKILL_MAP: dict[SkillCommand, str] = {
    SkillCommand.MARTIAL_GUARD: "guard",
    SkillCommand.FRONT_KICK: "hayyaa",
    SkillCommand.T_POSE: "t_pose",
    SkillCommand.CROUCH: "crouch",
    SkillCommand.DAB: "dab",
    SkillCommand.WAVE: "wave",
    SkillCommand.UWU: "uwu",
}

DEFAULT_CONTROLLER_BUTTON_MAP: dict[str, str] = {
    "ACTION_1": "wave",
    "ACTION_2": "crouch",
    "ACTION_3": "uwu",
    "ACTION_4": "hayyaa",
    "SHOULDER_R": "guard",
    "DPAD_UP": "t_pose",
    "DPAD_LEFT": "dab",
    # Convenient generic gamepad aliases
    "A": "wave",
    "B": "crouch",
    "X": "uwu",
    "Y": "hayyaa",
    "RB": "guard",
}

DEFAULT_STIMULUS_MAP: dict[tuple[TriggerSource, str], str] = {
    (TriggerSource.VISUAL_STIMULUS, "owner_wave"): "wave",
    (TriggerSource.VISUAL_STIMULUS, "person_greeting"): "wave",
    (TriggerSource.VISUAL_STIMULUS, "camera_pose"): "dab",
    (TriggerSource.TOUCH_STIMULUS, "head_pat"): "uwu",
    (TriggerSource.TOUCH_STIMULUS, "shoulder_tap"): "wave",
    (TriggerSource.AUDIO_STIMULUS, "startle_bang"): "guard",
    (TriggerSource.AUDIO_STIMULUS, "cheer"): "dab",
}


def load_programmed_actions_spec(
    embodiment_dir: str | Path,
) -> tuple[dict[str, ProgrammedActionSpec], dict[str, str], dict[tuple[TriggerSource, str], str]]:
    """Load per-embodiment `spec/programmed_actions.json` if present (151-robot scalable)."""
    spec_path = Path(embodiment_dir) / "spec" / "programmed_actions.json"
    if not spec_path.exists():
        return (
            dict(DEFAULT_PROGRAMMED_ACTIONS),
            dict(DEFAULT_CONTROLLER_BUTTON_MAP),
            dict(DEFAULT_STIMULUS_MAP),
        )
    raw = json.loads(spec_path.read_text(encoding="utf-8"))
    actions: dict[str, ProgrammedActionSpec] = {}
    for item in raw.get("actions", []):
        fe = SpatialEnvelope(**item["full_envelope"])
        re_raw = item.get("reduced_envelope")
        re_env = SpatialEnvelope(**re_raw) if re_raw is not None else None
        rgb_raw = item.get("confirm_rgb")
        rgb = tuple(float(c) for c in rgb_raw) if rgb_raw is not None else COOL_WHITE_RGB
        spec = ProgrammedActionSpec(
            action_id=str(item["action_id"]),
            display_name=str(item["display_name"]),
            description=str(item.get("description", "")),
            enter_s=float(item.get("enter_s", 0.70)),
            default_hold_s=float(item.get("default_hold_s", 2.20)),
            min_hold_s=float(item.get("min_hold_s", 0.50)),
            max_hold_s=float(item.get("max_hold_s", 15.0)),
            return_s=float(item.get("return_s", 0.75)),
            abort_return_s=float(item.get("abort_return_s", 0.45)),
            full_envelope=fe,
            reduced_envelope=re_env,
            reduced_scale=float(item.get("reduced_scale", 0.52)),
            reduced_description=str(item.get("reduced_description", "")),
            allow_in_free_roam_idle=bool(item.get("allow_in_free_roam_idle", True)),
            free_roam_weight=float(item.get("free_roam_weight", 1.0)),
            voice_confirm_full=str(item.get("voice_confirm_full", "")),
            confirm_rgb=rgb,  # type: ignore[arg-type]
        )
        actions[spec.action_id] = spec

    button_map = {str(k).upper(): str(v) for k, v in raw.get("button_map", DEFAULT_CONTROLLER_BUTTON_MAP).items()}
    stim_map: dict[tuple[TriggerSource, str], str] = {}
    if "stimulus_map" in raw:
        for entry in raw["stimulus_map"]:
            stim_map[(TriggerSource(entry["source"]), str(entry["tag"]).strip().lower())] = str(entry["action_id"])
    else:
        stim_map = dict(DEFAULT_STIMULUS_MAP)
    return actions, button_map, stim_map


def _validate_snapshot_sanity(
    env: EnvironmentSnapshot,
    *,
    now_s: float | None = None,
    max_sensor_age_s: float = 0.50,
) -> list[tuple[str, str]]:
    """Fail-closed sanity & freshness validation on all numeric sensor fields (blocks NaN/Inf/stale)."""
    issues: list[tuple[str, str]] = []
    if env.estop_active:
        issues.append(("ESTOP_ACTIVE", "E-stop is active"))
    if not env.sensor_health_ok:
        issues.append(("SENSOR_FAULT", "environment sensors offline"))

    numeric_bounds = [
        ("front_clearance_m", env.front_clearance_m, 0.0, 100.0),
        ("left_clearance_m", env.left_clearance_m, 0.0, 100.0),
        ("right_clearance_m", env.right_clearance_m, 0.0, 100.0),
        ("rear_clearance_m", env.rear_clearance_m, 0.0, 100.0),
        ("overhead_clearance_m", env.overhead_clearance_m, 0.0, 100.0),
        ("crowd_distance_m", env.crowd_distance_m, 0.0, 100.0),
        ("floor_slope_deg", env.floor_slope_deg, -90.0, 90.0),
        ("motor_max_temp_c", env.motor_max_temp_c, -20.0, 150.0),
        ("battery_soc_pct", env.battery_soc_pct, 0.0, 100.0),
    ]
    for fname, val, lo, hi in numeric_bounds:
        if not isinstance(val, (int, float)) or not math.isfinite(float(val)) or not (lo <= float(val) <= hi):
            issues.append(("SENSOR_INVALID", f"invalid sensor reading {fname}={val}"))

    if now_s is not None and env.timestamp_s is not None:
        if not math.isfinite(float(env.timestamp_s)) or not math.isfinite(float(now_s)):
            issues.append(("SENSOR_INVALID", "non-finite timestamp"))
        else:
            age_s = float(now_s) - float(env.timestamp_s)
            if age_s > max_sensor_age_s or age_s < -0.50:
                issues.append(("STALE_SENSOR_DATA", f"sensor telemetry stale ({age_s:.2f} s > {max_sensor_age_s:.2f} s)"))
    return issues


def _check_envelope(
    env: EnvironmentSnapshot,
    req: SpatialEnvelope,
    *,
    now_s: float | None = None,
    max_sensor_age_s: float = 0.50,
) -> list[tuple[str, str]]:
    """Return ordered list of `(reason_code, plain_english_detail)` violations for `req`."""
    issues = _validate_snapshot_sanity(env, now_s=now_s, max_sensor_age_s=max_sensor_age_s)
    # If core sensor data is invalid/corrupted, fail closed immediately without trusting raw comparisons
    if any(code in ("SENSOR_INVALID", "STALE_SENSOR_DATA") for code, _ in issues):
        return issues

    if req.require_balanced and not env.is_balanced:
        issues.append(("NOT_BALANCED", "robot is not stably balanced"))
    if env.motor_max_temp_c > req.max_motor_temp_c:
        issues.append(
            ("THERMAL_LIMIT", f"motor temp {env.motor_max_temp_c:.1f} C exceeds {req.max_motor_temp_c:.0f} C")
        )
    if env.battery_soc_pct < req.min_battery_soc_pct:
        issues.append(
            ("LOW_BATTERY", f"battery {env.battery_soc_pct:.0f}% below {req.min_battery_soc_pct:.0f}% reserve")
        )
    if abs(env.floor_slope_deg) > req.max_slope_deg:
        issues.append(
            ("SLOPE_EXCEEDED", f"floor slope {abs(env.floor_slope_deg):.1f} deg exceeds {req.max_slope_deg:.0f} deg")
        )
    if env.front_clearance_m < req.min_front_m:
        issues.append(
            ("FRONT_CLEARANCE", f"front clearance {env.front_clearance_m:.2f} m < {req.min_front_m:.2f} m")
        )
    if env.left_clearance_m < req.min_left_m:
        issues.append(
            ("LEFT_CLEARANCE", f"left clearance {env.left_clearance_m:.2f} m < {req.min_left_m:.2f} m")
        )
    if env.right_clearance_m < req.min_right_m:
        issues.append(
            ("RIGHT_CLEARANCE", f"right clearance {env.right_clearance_m:.2f} m < {req.min_right_m:.2f} m")
        )
    if env.rear_clearance_m < req.min_rear_m:
        issues.append(
            ("REAR_CLEARANCE", f"rear clearance {env.rear_clearance_m:.2f} m < {req.min_rear_m:.2f} m")
        )
    if env.overhead_clearance_m < req.min_overhead_m:
        issues.append(
            ("OVERHEAD_CLEARANCE", f"overhead clearance {env.overhead_clearance_m:.2f} m < {req.min_overhead_m:.2f} m")
        )
    if env.crowd_distance_m < req.min_crowd_m:
        issues.append(
            ("CROWD_PROXIMITY", f"bystander at {env.crowd_distance_m:.2f} m < {req.min_crowd_m:.2f} m")
        )
    return issues


def _summarize_violations(issues: list[tuple[str, str]], max_items: int = 2) -> str:
    details = [d for _, d in issues]
    if not details:
        return "environment clear"
    shown = "; ".join(details[:max_items])
    if len(details) > max_items:
        shown += f" (+{len(details) - max_items} more)"
    return shown


class ProgrammedActionDispatcher:
    """Stateful, trigger-agnostic dispatcher & safety supervisor for Programmed Actions."""

    def __init__(
        self,
        actions: dict[str, ProgrammedActionSpec] | None = None,
        *,
        robot_id: str = "106_hitmonlee",
        lighting_controller: LightingController | None = None,
        voice_skill_map: dict[SkillCommand, str] | None = None,
        button_map: dict[str, str] | None = None,
        stimulus_map: dict[tuple[TriggerSource, str], str] | None = None,
        log_jsonl_path: str | Path | None = None,
        max_sensor_age_s: float = 0.50,
    ) -> None:
        self.robot_id = robot_id
        self.actions: dict[str, ProgrammedActionSpec] = (
            dict(actions) if actions is not None else dict(DEFAULT_PROGRAMMED_ACTIONS)
        )
        self.lighting_controller = lighting_controller
        self.voice_skill_map: dict[SkillCommand, str] = (
            dict(voice_skill_map) if voice_skill_map is not None else dict(DEFAULT_VOICE_SKILL_MAP)
        )
        self.button_map: dict[str, str] = (
            {k.upper(): v for k, v in button_map.items()}
            if button_map is not None
            else dict(DEFAULT_CONTROLLER_BUTTON_MAP)
        )
        self.stimulus_map: dict[tuple[TriggerSource, str], str] = (
            dict(stimulus_map) if stimulus_map is not None else dict(DEFAULT_STIMULUS_MAP)
        )
        self.log_jsonl_path = Path(log_jsonl_path) if log_jsonl_path is not None else None
        self.max_sensor_age_s = float(max_sensor_age_s)
        self.event_log: list[dict[str, Any]] = []
        self._idle_counter: int = 0

        # Stateful lifecycle tracking (`IDLE -> ENTER -> HOLD -> RETURN / ABORT_TO_NEUTRAL -> IDLE`)
        self._active: ActiveActionState = ActiveActionState(phase=ActionPhase.IDLE)
        self._active_start_s: float = 0.0
        self._active_phase_start_s: float = 0.0

    @classmethod
    def from_embodiment(
        cls,
        embodiment_dir: str | Path,
        *,
        lighting_controller: LightingController | None = None,
        log_jsonl_path: str | Path | None = None,
    ) -> "ProgrammedActionDispatcher":
        emb = Path(embodiment_dir).resolve()
        actions, btn_map, stim_map = load_programmed_actions_spec(emb)
        return cls(
            actions=actions,
            robot_id=emb.name,
            lighting_controller=lighting_controller,
            button_map=btn_map,
            stimulus_map=stim_map,
            log_jsonl_path=log_jsonl_path,
        )

    @property
    def active_state(self) -> ActiveActionState:
        return self._active

    # --- Decoupled Trigger Adapters ---

    def request_from_voice(
        self,
        voice_action: VoiceAction,
        *,
        requested_hold_s: float | None = None,
        timestamp_s: float = 0.0,
    ) -> ActionRequest | None:
        """Convert a matched `VoiceAction` into an `ActionRequest` (respects `SAFE_STOP` & rejections)."""
        if not voice_action.matched:
            return None
        if voice_action.skill == SkillCommand.SAFE_STOP:
            return ActionRequest(
                action_id="__cancel__",
                trigger_source=TriggerSource.VOICE,
                trigger_detail=voice_action.raw_transcript,
                timestamp_s=timestamp_s,
                cancel_active=True,
            )
        if not voice_action.executed and voice_action.rejection_reason == "E-stop active":
            return None
        action_id = self.voice_skill_map.get(voice_action.skill)
        if action_id is None or action_id not in self.actions:
            return None
        return ActionRequest(
            action_id=action_id,
            trigger_source=TriggerSource.VOICE,
            requested_hold_s=requested_hold_s,
            trigger_detail=voice_action.raw_transcript,
            timestamp_s=timestamp_s,
        )

    def request_from_button(
        self,
        button_name: str,
        *,
        requested_hold_s: float | None = None,
        timestamp_s: float = 0.0,
    ) -> ActionRequest | None:
        action_id = self.button_map.get(button_name.strip().upper())
        if action_id is None or action_id not in self.actions:
            return None
        return ActionRequest(
            action_id=action_id,
            trigger_source=TriggerSource.CONTROLLER_BUTTON,
            requested_hold_s=requested_hold_s,
            trigger_detail=f"button:{button_name.strip().upper()}",
            timestamp_s=timestamp_s,
        )

    def request_from_stimulus(
        self,
        source: TriggerSource,
        stimulus_tag: str,
        *,
        requested_hold_s: float | None = None,
        timestamp_s: float = 0.0,
    ) -> ActionRequest | None:
        action_id = self.stimulus_map.get((source, stimulus_tag.strip().lower()))
        if action_id is None or action_id not in self.actions:
            return None
        return ActionRequest(
            action_id=action_id,
            trigger_source=source,
            requested_hold_s=requested_hold_s,
            trigger_detail=f"stimulus:{stimulus_tag}",
            timestamp_s=timestamp_s,
        )

    def pick_free_roam_idle_request(
        self,
        env: EnvironmentSnapshot,
        *,
        rng: random.Random | None = None,
        timestamp_s: float = 0.0,
    ) -> ActionRequest | None:
        """Select a safe, environment-compatible spontaneous action during free-roam idle."""
        candidates: list[tuple[ProgrammedActionSpec, float]] = []
        for spec in self.actions.values():
            if not spec.allow_in_free_roam_idle or spec.free_roam_weight <= 0.0:
                continue
            if not _check_envelope(env, spec.full_envelope, now_s=timestamp_s, max_sensor_age_s=self.max_sensor_age_s):
                candidates.append((spec, spec.free_roam_weight))
            elif spec.reduced_envelope is not None and not _check_envelope(
                env, spec.reduced_envelope, now_s=timestamp_s, max_sensor_age_s=self.max_sensor_age_s
            ):
                candidates.append((spec, spec.free_roam_weight * 0.5))

        if not candidates:
            return None
        self._idle_counter += 1
        picker = rng or random.Random(int(round(timestamp_s * 1000.0)) + self._idle_counter * 7919)
        specs, weights = zip(*candidates)
        chosen = picker.choices(list(specs), weights=list(weights), k=1)[0]
        lo_h = chosen.min_hold_s
        hi_h = min(chosen.default_hold_s + 0.8, chosen.max_hold_s)
        hold_s = round(picker.uniform(lo_h, max(lo_h, hi_h)), 2)
        return ActionRequest(
            action_id=chosen.action_id,
            trigger_source=TriggerSource.FREE_ROAM_IDLE,
            requested_hold_s=hold_s,
            trigger_detail="free_roam_spontaneous",
            timestamp_s=timestamp_s,
        )

    # --- Logging & Hardware Lighting Bridge ---

    def _append_log(self, record: dict[str, Any]) -> None:
        self.event_log.append(record)
        if self.log_jsonl_path is not None:
            self.log_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_jsonl_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record) + "\n")

    def _apply_lighting_feedback(self, cue: LightingFeedback, *, reason_code: str, apply_lighting: bool) -> None:
        if not apply_lighting or self.lighting_controller is None:
            return
        if reason_code == "ESTOP_ACTIVE":
            self.lighting_controller.trigger_estop()
            return
        if reason_code == "THERMAL_LIMIT":
            self.lighting_controller.set_state(LightingState.THERMAL_WARN)
            self.lighting_controller.trigger_feedback_pulse(cue.rgb, max(2, cue.blink_count))
            return
        if self.lighting_controller.state in (LightingState.STANDBY, LightingState.OFF):
            self.lighting_controller.set_state(cue.target_state)
        self.lighting_controller.trigger_feedback_pulse(cue.rgb, cue.blink_count)

    def _build_log_record(
        self,
        *,
        event_type: str,
        request: ActionRequest,
        display_name: str,
        decision: ActionDecision,
        variant: str,
        scale_factor: float,
        effective_hold_s: float,
        hold_clamped: bool,
        enter_s: float,
        return_s: float,
        reason_code: str,
        full_violations: list[str],
        reduced_violations: list[str],
        voice_response: str,
        lighting_cue: LightingFeedback,
        env: EnvironmentSnapshot,
    ) -> dict[str, Any]:
        return {
            "event_type": event_type,
            "robot_id": self.robot_id,
            "timestamp_s": request.timestamp_s,
            "action_id": request.action_id,
            "display_name": display_name,
            "trigger_source": request.trigger_source.value,
            "trigger_detail": request.trigger_detail,
            "priority": request.effective_priority(),
            "decision": decision.value,
            "variant": variant,
            "scale_factor": round(scale_factor, 3),
            "requested_hold_s": request.requested_hold_s,
            "effective_hold_s": round(effective_hold_s, 3),
            "hold_clamped": hold_clamped,
            "enter_s": round(enter_s, 3),
            "return_s": round(return_s, 3),
            "total_duration_s": round(enter_s + effective_hold_s + return_s, 3),
            "reason_code": reason_code,
            "full_envelope_violations": full_violations,
            "reduced_envelope_violations": reduced_violations,
            "voice_response": voice_response,
            "lighting_cue": lighting_cue.to_dict(),
            "environment": env.to_dict(),
        }

    # --- Stateful Cancellation & Mid-Action Safety Watchdog ---

    def cancel_active_action(
        self,
        *,
        now_s: float,
        reason_code: str = "USER_CANCEL",
        reason_detail: str = "cancel requested",
        env: EnvironmentSnapshot | None = None,
        apply_lighting: bool = True,
    ) -> ActiveActionState:
        """Immediately abort/blend any active programmed action safely back to neutral stance."""
        if self._active.phase == ActionPhase.IDLE:
            return self._active
        prev_id = self._active.action_id or "unknown"
        spec = self.actions.get(prev_id)
        abort_ret_s = spec.abort_return_s if spec is not None else 0.45
        immediate = reason_code == "ESTOP_ACTIVE"
        cue = LightingFeedback(
            pattern="abort_neutral",
            rgb=FAULT_RED_RGB if reason_code in ("ESTOP_ACTIVE", "THERMAL_LIMIT") else WARM_AMBER_RGB,
            target_state=(
                LightingState.FAULT_ESTOP
                if reason_code == "ESTOP_ACTIVE"
                else LightingState.THERMAL_WARN
                if reason_code == "THERMAL_LIMIT"
                else LightingState.ACTIVE
            ),
            blink_count=3 if reason_code in ("ESTOP_ACTIVE", "THERMAL_LIMIT") else 2,
            description=f"Abort feedback pulse ({reason_code})",
        )
        voice_msg = f"Aborting {spec.display_name if spec else prev_id} — {reason_detail}. Returning to neutral."
        self._apply_lighting_feedback(cue, reason_code=reason_code, apply_lighting=apply_lighting)
        self._append_log(
            self._build_log_record(
                event_type="abort",
                request=ActionRequest(prev_id, TriggerSource.API, timestamp_s=now_s, cancel_active=True),
                display_name=spec.display_name if spec else prev_id,
                decision=ActionDecision.REJECTED,
                variant="none",
                scale_factor=0.0,
                effective_hold_s=0.0,
                hold_clamped=False,
                enter_s=0.0,
                return_s=0.0 if immediate else abort_ret_s,
                reason_code=reason_code,
                full_violations=[reason_detail],
                reduced_violations=[reason_detail],
                voice_response=voice_msg,
                lighting_cue=cue,
                env=env or EnvironmentSnapshot(timestamp_s=now_s),
            )
        )
        if immediate:
            self._active = ActiveActionState(
                phase=ActionPhase.IDLE,
                action_id=None,
                aborted=True,
                abort_reason=reason_code,
                voice_response=voice_msg,
                lighting_cue=cue,
            )
        else:
            self._active_phase_start_s = now_s
            self._active = ActiveActionState(
                phase=ActionPhase.ABORT_TO_NEUTRAL,
                action_id=prev_id,
                variant=self._active.variant,
                scale_factor=self._active.scale_factor,
                phase_elapsed_s=0.0,
                action_elapsed_s=max(0.0, now_s - self._active_start_s),
                enter_s=self._active.enter_s,
                hold_s=self._active.hold_s,
                return_s=abort_ret_s,
                priority=100,
                aborted=True,
                abort_reason=reason_code,
                voice_response=voice_msg,
                lighting_cue=cue,
            )
        return self._active

    def tick(
        self,
        now_s: float,
        env: EnvironmentSnapshot,
        *,
        apply_lighting: bool = True,
    ) -> ActiveActionState:
        """Advance active action lifecycle (`ENTER -> HOLD -> RETURN -> IDLE`) with live safety supervision."""
        if self._active.phase == ActionPhase.IDLE:
            return self._active

        # Continuous mid-action safety watchdog (re-checks hard envelope on EVERY tick!)
        if self._active.phase in (ActionPhase.ENTER, ActionPhase.HOLD):
            spec = self.actions.get(self._active.action_id or "")
            hard_env = (
                spec.reduced_envelope if (spec is not None and spec.reduced_envelope is not None)
                else (spec.full_envelope if spec is not None else SpatialEnvelope())
            )
            mid_issues = _check_envelope(env, hard_env, now_s=now_s, max_sensor_age_s=self.max_sensor_age_s)
            if mid_issues:
                code, detail = mid_issues[0]
                return self.cancel_active_action(
                    now_s=now_s,
                    reason_code=code,
                    reason_detail=_summarize_violations(mid_issues),
                    env=env,
                    apply_lighting=apply_lighting,
                )

        # Even during RETURN/ABORT_TO_NEUTRAL, E-stop immediately halts
        if env.estop_active:
            return self.cancel_active_action(
                now_s=now_s,
                reason_code="ESTOP_ACTIVE",
                reason_detail="E-stop activated mid-motion",
                env=env,
                apply_lighting=apply_lighting,
            )

        elapsed_total = max(0.0, now_s - self._active_start_s)
        if self._active.phase == ActionPhase.ABORT_TO_NEUTRAL:
            p_el = max(0.0, now_s - self._active_phase_start_s)
            if p_el >= self._active.return_s:
                self._active = ActiveActionState(phase=ActionPhase.IDLE, aborted=True, abort_reason=self._active.abort_reason)
            else:
                self._active = ActiveActionState(
                    phase=ActionPhase.ABORT_TO_NEUTRAL,
                    action_id=self._active.action_id,
                    variant=self._active.variant,
                    scale_factor=self._active.scale_factor,
                    phase_elapsed_s=p_el,
                    action_elapsed_s=elapsed_total,
                    enter_s=self._active.enter_s,
                    hold_s=self._active.hold_s,
                    return_s=self._active.return_s,
                    priority=self._active.priority,
                    aborted=True,
                    abort_reason=self._active.abort_reason,
                )
            return self._active

        e_s, h_s, r_s = self._active.enter_s, self._active.hold_s, self._active.return_s
        if elapsed_total < e_s:
            phase, p_el = ActionPhase.ENTER, elapsed_total
        elif elapsed_total < e_s + h_s:
            phase, p_el = ActionPhase.HOLD, elapsed_total - e_s
        elif elapsed_total < e_s + h_s + r_s:
            phase, p_el = ActionPhase.RETURN, elapsed_total - (e_s + h_s)
        else:
            self._active = ActiveActionState(phase=ActionPhase.IDLE)
            return self._active

        self._active = ActiveActionState(
            phase=phase,
            action_id=self._active.action_id,
            variant=self._active.variant,
            scale_factor=self._active.scale_factor,
            phase_elapsed_s=p_el,
            action_elapsed_s=elapsed_total,
            enter_s=e_s,
            hold_s=h_s,
            return_s=r_s,
            priority=self._active.priority,
        )
        return self._active

    # --- Core Environment Assessment & Explainable Dispatch ---

    def evaluate_and_dispatch(
        self,
        request: ActionRequest,
        env: EnvironmentSnapshot,
        *,
        apply_lighting: bool = True,
    ) -> ActionOutcome:
        """Assess environment constraints, arbitrate preemption, emit voice + light + JSONL log."""
        # Handle explicit cancel/stop request cleanly
        if request.cancel_active:
            st = self.cancel_active_action(
                now_s=request.timestamp_s,
                reason_code="USER_STOP",
                reason_detail=request.trigger_detail or "stop command",
                env=env,
                apply_lighting=apply_lighting,
            )
            cue = st.lighting_cue or LightingFeedback("abort_neutral", WARM_AMBER_RGB, LightingState.ACTIVE, 1, "Neutral stop")
            msg = st.voice_response or "Holding neutral stance."
            rec = self._build_log_record(
                event_type="cancel",
                request=request,
                display_name="Safe Stop",
                decision=ActionDecision.REJECTED,
                variant="none",
                scale_factor=0.0,
                effective_hold_s=0.0,
                hold_clamped=False,
                enter_s=0.0,
                return_s=st.return_s,
                reason_code="USER_STOP",
                full_violations=[],
                reduced_violations=[],
                voice_response=msg,
                lighting_cue=cue,
                env=env,
            )
            self._append_log(rec)
            return ActionOutcome(
                decision=ActionDecision.REJECTED,
                action_id=request.action_id,
                display_name="Safe Stop",
                trigger_source=request.trigger_source,
                variant="none",
                scale_factor=0.0,
                enter_s=0.0,
                effective_hold_s=0.0,
                return_s=st.return_s,
                total_duration_s=st.return_s,
                reason_code="USER_STOP",
                voice_response=msg,
                lighting_cue=cue,
                log_record=rec,
            )

        spec = self.actions.get(request.action_id)
        if spec is None:
            cue = LightingFeedback(
                pattern="alert_reject",
                rgb=WARM_AMBER_RGB,
                target_state=LightingState.ACTIVE,
                blink_count=2,
                description="Unknown action amber double-blink",
            )
            msg = f"Unknown programmed action '{request.action_id}'."
            self._apply_lighting_feedback(cue, reason_code="UNKNOWN_ACTION", apply_lighting=apply_lighting)
            rec = self._build_log_record(
                event_type="dispatch",
                request=request,
                display_name=request.action_id,
                decision=ActionDecision.REJECTED,
                variant="none",
                scale_factor=0.0,
                effective_hold_s=0.0,
                hold_clamped=False,
                enter_s=0.0,
                return_s=0.0,
                reason_code="UNKNOWN_ACTION",
                full_violations=[msg],
                reduced_violations=[msg],
                voice_response=msg,
                lighting_cue=cue,
                env=env,
            )
            self._append_log(rec)
            return ActionOutcome(
                decision=ActionDecision.REJECTED,
                action_id=request.action_id,
                display_name=request.action_id,
                trigger_source=request.trigger_source,
                variant="none",
                scale_factor=0.0,
                enter_s=0.0,
                effective_hold_s=0.0,
                return_s=0.0,
                total_duration_s=0.0,
                reason_code="UNKNOWN_ACTION",
                voice_response=msg,
                lighting_cue=cue,
                log_record=rec,
            )

        # Priority arbitration if another action is currently executing
        req_prio = request.effective_priority()
        if self._active.phase != ActionPhase.IDLE and req_prio < self._active.priority:
            cue = LightingFeedback(
                pattern="alert_reject",
                rgb=WARM_AMBER_RGB,
                target_state=LightingState.ACTIVE,
                blink_count=1,
                description="Busy with higher-priority action",
            )
            msg = f"Cannot start {spec.display_name} — currently running {self._active.action_id}."
            rec = self._build_log_record(
                event_type="dispatch",
                request=request,
                display_name=spec.display_name,
                decision=ActionDecision.REJECTED,
                variant="none",
                scale_factor=0.0,
                effective_hold_s=0.0,
                hold_clamped=False,
                enter_s=0.0,
                return_s=0.0,
                reason_code="BUSY_HIGHER_PRIORITY",
                full_violations=[msg],
                reduced_violations=[msg],
                voice_response=msg,
                lighting_cue=cue,
                env=env,
            )
            self._append_log(rec)
            return ActionOutcome(
                decision=ActionDecision.REJECTED,
                action_id=spec.action_id,
                display_name=spec.display_name,
                trigger_source=request.trigger_source,
                variant="none",
                scale_factor=0.0,
                enter_s=0.0,
                effective_hold_s=0.0,
                return_s=0.0,
                total_duration_s=0.0,
                reason_code="BUSY_HIGHER_PRIORITY",
                voice_response=msg,
                lighting_cue=cue,
                log_record=rec,
            )

        # Validate & clamp variable hold duration (reject non-finite NaN/Inf!)
        if request.requested_hold_s is not None and not math.isfinite(float(request.requested_hold_s)):
            cue = LightingFeedback("alert_reject", WARM_AMBER_RGB, LightingState.ACTIVE, 2, "Invalid duration")
            msg = f"Cannot run {spec.display_name} — invalid hold duration ({request.requested_hold_s})."
            self._apply_lighting_feedback(cue, reason_code="INVALID_DURATION", apply_lighting=apply_lighting)
            rec = self._build_log_record(
                event_type="dispatch",
                request=request,
                display_name=spec.display_name,
                decision=ActionDecision.REJECTED,
                variant="none",
                scale_factor=0.0,
                effective_hold_s=0.0,
                hold_clamped=False,
                enter_s=0.0,
                return_s=0.0,
                reason_code="INVALID_DURATION",
                full_violations=[msg],
                reduced_violations=[msg],
                voice_response=msg,
                lighting_cue=cue,
                env=env,
            )
            self._append_log(rec)
            return ActionOutcome(
                decision=ActionDecision.REJECTED,
                action_id=spec.action_id,
                display_name=spec.display_name,
                trigger_source=request.trigger_source,
                variant="none",
                scale_factor=0.0,
                enter_s=0.0,
                effective_hold_s=0.0,
                return_s=0.0,
                total_duration_s=0.0,
                reason_code="INVALID_DURATION",
                voice_response=msg,
                lighting_cue=cue,
                log_record=rec,
            )

        raw_hold = spec.default_hold_s if request.requested_hold_s is None else float(request.requested_hold_s)
        eff_hold = max(spec.min_hold_s, min(spec.max_hold_s, raw_hold))
        hold_clamped = abs(eff_hold - raw_hold) > 1e-6

        full_issues = _check_envelope(env, spec.full_envelope, now_s=request.timestamp_s, max_sensor_age_s=self.max_sensor_age_s)
        reduced_issues: list[tuple[str, str]] = []

        if not full_issues:
            decision = ActionDecision.EXECUTE_FULL
            variant = "full"
            scale = 1.0
            reason_code = "CLEAR"
            voice_msg = spec.voice_confirm_full or f"Executing {spec.display_name}."
            if hold_clamped:
                voice_msg += f" Holding for {eff_hold:.1f} seconds."
            cue = LightingFeedback(
                pattern="steady_confirm",
                rgb=spec.confirm_rgb,
                target_state=LightingState.ACTIVE,
                blink_count=0,
                description="Crisp cool-white confirmation glow across eyes & joint halos",
            )
            enter_s, hold_s, return_s = spec.enter_s, eff_hold, spec.return_s
        else:
            reduced_issues = (
                _check_envelope(env, spec.reduced_envelope, now_s=request.timestamp_s, max_sensor_age_s=self.max_sensor_age_s)
                if spec.reduced_envelope is not None
                else [("NO_REDUCED_VARIANT", "no reduced form available")]
            )
            if spec.reduced_envelope is not None and not reduced_issues:
                decision = ActionDecision.EXECUTE_REDUCED
                variant = "reduced"
                scale = spec.reduced_scale
                primary_code = full_issues[0][0]
                reason_code = f"{primary_code}_REDUCED"
                summary_txt = _summarize_violations(full_issues, max_items=2)
                red_desc = spec.reduced_description or f"compact {spec.display_name}"
                hold_s = min(eff_hold, spec.default_hold_s)
                if abs(hold_s - raw_hold) > 1e-6:
                    hold_clamped = True
                voice_msg = f"Environment constrained ({summary_txt}) — running {red_desc}."
                if hold_clamped and request.requested_hold_s is not None:
                    voice_msg += f" Hold capped to {hold_s:.1f} s."
                cue = LightingFeedback(
                    pattern="double_pulse_reduced",
                    rgb=WARM_AMBER_RGB,
                    target_state=LightingState.ACTIVE,
                    blink_count=2,
                    description="Two warm-amber caution pulses on shoulder/hip halos before compact form",
                )
                enter_s, return_s = spec.enter_s, spec.return_s
            else:
                decision = ActionDecision.REJECTED
                variant = "none"
                scale = 0.0
                hard_issues = reduced_issues if spec.reduced_envelope is not None else full_issues
                reason_code = hard_issues[0][0]
                summary_txt = _summarize_violations(hard_issues, max_items=2)
                voice_msg = f"Cannot run {spec.display_name} — {summary_txt}. Holding neutral stance."
                target_st = (
                    LightingState.FAULT_ESTOP
                    if reason_code == "ESTOP_ACTIVE"
                    else LightingState.THERMAL_WARN
                    if reason_code == "THERMAL_LIMIT"
                    else LightingState.ACTIVE
                )
                cue = LightingFeedback(
                    pattern="alert_reject",
                    rgb=FAULT_RED_RGB if reason_code in ("ESTOP_ACTIVE", "THERMAL_LIMIT", "SENSOR_INVALID") else WARM_AMBER_RGB,
                    target_state=target_st,
                    blink_count=3,
                    description="Three amber/red refusal pulses across visor & shoulder halos",
                )
                enter_s = hold_s = return_s = 0.0

        self._apply_lighting_feedback(cue, reason_code=reason_code, apply_lighting=apply_lighting)

        # Enter active lifecycle state if accepted
        if decision in (ActionDecision.EXECUTE_FULL, ActionDecision.EXECUTE_REDUCED):
            self._active_start_s = request.timestamp_s
            self._active_phase_start_s = request.timestamp_s
            self._active = ActiveActionState(
                phase=ActionPhase.ENTER,
                action_id=spec.action_id,
                variant=variant,
                scale_factor=scale,
                phase_elapsed_s=0.0,
                action_elapsed_s=0.0,
                enter_s=enter_s,
                hold_s=hold_s,
                return_s=return_s,
                priority=req_prio,
                voice_response=voice_msg,
                lighting_cue=cue,
            )

        rec = self._build_log_record(
            event_type="dispatch",
            request=request,
            display_name=spec.display_name,
            decision=decision,
            variant=variant,
            scale_factor=scale,
            effective_hold_s=hold_s,
            hold_clamped=hold_clamped,
            enter_s=enter_s,
            return_s=return_s,
            reason_code=reason_code,
            full_violations=[d for _, d in full_issues],
            reduced_violations=[d for _, d in reduced_issues],
            voice_response=voice_msg,
            lighting_cue=cue,
            env=env,
        )
        self._append_log(rec)

        return ActionOutcome(
            decision=decision,
            action_id=spec.action_id,
            display_name=spec.display_name,
            trigger_source=request.trigger_source,
            variant=variant,
            scale_factor=scale,
            enter_s=enter_s,
            effective_hold_s=hold_s,
            return_s=return_s,
            total_duration_s=round(enter_s + hold_s + return_s, 3),
            reason_code=reason_code,
            voice_response=voice_msg,
            lighting_cue=cue,
            log_record=rec,
        )
