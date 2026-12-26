"""Deterministic LED & Dual-Mode Eye lighting controller (BOM LGT-01).

Reusable across all 151 Pokemon embodiments with strict monochrome luxury
hardware aesthetics (zero rainbow RGB), smooth `dt`-tickable ramp curves,
dual 5W TIR pupil torch thermal duty capping, and fail-safe thermal/E-stop
overrides.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

RGB = tuple[float, float, float]

# Curated luxury default monochrome + multi-color RGBW hardware palette (BOM LGT-01).
OFF_RGB: RGB = (0.0, 0.0, 0.0)
COOL_WHITE_RGB: RGB = (0.88, 0.94, 1.00)  # ~6500K cool-white OLED U-eyes & normal louver
ICE_WHITE_RGB: RGB = (0.80, 0.92, 1.00)  # Crisp ice-white activation sweep
WARM_AMBER_RGB: RGB = (1.00, 0.62, 0.22)  # Subtle warm-amber standby / warm telemetry
FAULT_RED_RGB: RGB = (1.00, 0.12, 0.08)  # Safety-only crimson for thermal warn / E-stop

# Named multi-color RGBW themes: `(eye_oled_rgb, joint_halo_rgb)` — E-stop/thermal fault ALWAYS overrides!
LIGHTING_COLOR_PRESETS: dict[str, tuple[RGB, RGB]] = {
    "monochrome": (COOL_WHITE_RGB, ICE_WHITE_RGB),
    "white": (COOL_WHITE_RGB, ICE_WHITE_RGB),
    "ice_blue": ((0.72, 0.90, 1.00), (0.38, 0.76, 1.00)),
    "blue": ((0.42, 0.72, 1.00), (0.18, 0.54, 1.00)),
    "cyan": ((0.48, 0.98, 0.96), (0.14, 0.88, 0.92)),
    "red": ((1.00, 0.24, 0.18), (0.96, 0.14, 0.10)),
    "crimson": ((1.00, 0.22, 0.18), (0.92, 0.12, 0.12)),
    "battle": ((1.00, 0.36, 0.14), (0.98, 0.22, 0.08)),
    "gold": ((1.00, 0.82, 0.34), (1.00, 0.68, 0.18)),
    "amber": ((1.00, 0.74, 0.30), WARM_AMBER_RGB),
    "green": ((0.45, 0.98, 0.62), (0.18, 0.90, 0.45)),
    "emerald": ((0.45, 0.98, 0.62), (0.18, 0.90, 0.45)),
    "pink": ((1.00, 0.66, 0.84), (1.00, 0.44, 0.74)),
    "blush": ((1.00, 0.70, 0.86), (1.00, 0.48, 0.76)),
    "purple": ((0.78, 0.54, 1.00), (0.62, 0.28, 1.00)),
    "violet": ((0.78, 0.54, 1.00), (0.62, 0.28, 1.00)),
    "stealth": ((0.78, 0.60, 0.42), (0.58, 0.38, 0.20)),
}


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(value)))


def _lerp(a: float, b: float, t: float) -> float:
    t_c = _clamp(t)
    return a + (b - a) * t_c


def _lerp_rgb(a: RGB, b: RGB, t: float) -> RGB:
    t_c = _clamp(t)
    return (
        _lerp(a[0], b[0], t_c),
        _lerp(a[1], b[1], t_c),
        _lerp(a[2], b[2], t_c),
    )


def _smooth_step(current: float, target: float, dt: float, rate_per_s: float) -> float:
    if dt <= 0.0:
        return current
    alpha = 1.0 - math.exp(-dt * rate_per_s)
    return current + (target - current) * alpha


def _smooth_rgb(current: RGB, target: RGB, dt: float, rate_per_s: float) -> RGB:
    return (
        _smooth_step(current[0], target[0], dt, rate_per_s),
        _smooth_step(current[1], target[1], dt, rate_per_s),
        _smooth_step(current[2], target[2], dt, rate_per_s),
    )


class LightingState(str, Enum):
    """Deterministic hardware lighting state machine."""

    OFF = "OFF"
    STANDBY = "STANDBY"
    ACTIVATING = "ACTIVATING"
    ACTIVE = "ACTIVE"
    TORCH = "TORCH"
    THERMAL_WARN = "THERMAL_WARN"
    FAULT_ESTOP = "FAULT_ESTOP"


@dataclass(frozen=True)
class ThermalTelemetry:
    """Live thermal telemetry fed from RobStride CAN, Smart BMS, Jetson & optics NTC."""

    motor_max_temp_c: float = 35.0
    battery_max_temp_c: float = 30.0
    optics_temp_c: float = 35.0
    soc_temp_c: float = 45.0

    @property
    def peak_powertrain_temp_c(self) -> float:
        return max(self.motor_max_temp_c, self.battery_max_temp_c)

    @property
    def peak_system_temp_c(self) -> float:
        return max(self.motor_max_temp_c, self.battery_max_temp_c, self.soc_temp_c)


@dataclass(frozen=True)
class LightingConfig:
    """Hardware-calibrated parameters for BOM LGT-01 monochrome lighting pack."""

    robot_id: str = "106_hitmonlee"
    activating_duration_s: float = 1.6
    ramp_rate_per_s: float = 4.5
    standby_breath_hz: float = 0.25
    warning_pulse_hz: float = 1.25
    estop_pulse_hz: float = 2.5

    # Channel nominal levels
    oled_standby_brightness: float = 0.14
    oled_active_brightness: float = 0.86
    oled_torch_dim_brightness: float = 0.34  # Auto-dimmed when 5W TIR beams fire to avoid glare
    shoulder_standby_min_pwm: float = 0.08
    shoulder_standby_max_pwm: float = 0.34
    shoulder_active_pwm: float = 0.65
    hip_knee_standby_pwm: float = 0.04
    hip_knee_active_pwm: float = 0.55
    louver_normal_pwm: float = 0.45

    # Dual 5W TIR pupil torch thermal duty cap
    torch_nominal_pwm: float = 0.90
    torch_derate_start_c: float = 60.0
    torch_cutoff_c: float = 78.0
    torch_max_continuous_s: float = 180.0
    torch_sustained_cap_pwm: float = 0.45

    # Rear louver temperature thresholds (matching RobStride 85 C soft derate / 80 C street warn)
    louver_warm_temp_c: float = 55.0
    louver_hot_temp_c: float = 70.0
    thermal_warn_temp_c: float = 80.0
    thermal_recover_temp_c: float = 74.0


@dataclass(frozen=True)
class LightingCommand:
    """Instantaneous 5-channel hardware output frame for BOM LGT-01."""

    state: LightingState
    eye_oled_rgb: RGB
    eye_oled_brightness: float
    eye_tir_torch_pwm: float
    shoulder_port_halos_pwm: float
    shoulder_port_halos_rgb: RGB
    hip_knee_halos_pwm: float
    rear_louver_backlight_rgb: RGB
    rear_louver_backlight_pwm: float
    torch_thermal_capped: bool
    timestamp_s: float

    def to_pwm_dict(self) -> dict[str, object]:
        """Serialize for STM32 / PCA9685 / Jetson lighting bridge."""
        return {
            "state": self.state.value,
            "eye_oled_rgb": [round(c, 4) for c in self.eye_oled_rgb],
            "eye_oled_brightness": round(self.eye_oled_brightness, 4),
            "eye_tir_torch_pwm": round(self.eye_tir_torch_pwm, 4),
            "shoulder_port_halos_pwm": round(self.shoulder_port_halos_pwm, 4),
            "shoulder_port_halos_rgb": [round(c, 4) for c in self.shoulder_port_halos_rgb],
            "hip_knee_halos_pwm": round(self.hip_knee_halos_pwm, 4),
            "rear_louver_backlight_rgb": [round(c, 4) for c in self.rear_louver_backlight_rgb],
            "rear_louver_backlight_pwm": round(self.rear_louver_backlight_pwm, 4),
            "torch_thermal_capped": self.torch_thermal_capped,
            "timestamp_s": round(self.timestamp_s, 4),
        }


class LightingController:
    """Deterministic tickable state machine driving all 5 LGT-01 lighting channels."""

    def __init__(
        self,
        config: LightingConfig | None = None,
        initial_state: LightingState = LightingState.STANDBY,
    ) -> None:
        self.config = config or LightingConfig()
        self._state: LightingState = initial_state
        self._requested_state: LightingState = (
            initial_state
            if initial_state not in (LightingState.THERMAL_WARN, LightingState.FAULT_ESTOP)
            else LightingState.STANDBY
        )
        self._estop_latched: bool = initial_state == LightingState.FAULT_ESTOP
        self._thermal_warn_active: bool = initial_state == LightingState.THERMAL_WARN

        self._total_time_s: float = 0.0
        self._state_elapsed_s: float = 0.0
        self._torch_on_time_s: float = 0.0

        # Current smoothed output channels
        self._eye_oled_rgb: RGB = OFF_RGB if initial_state == LightingState.OFF else COOL_WHITE_RGB
        self._eye_oled_brightness: float = 0.0
        self._eye_tir_torch_pwm: float = 0.0
        self._shoulder_pwm: float = 0.0
        self._shoulder_rgb: RGB = WARM_AMBER_RGB
        self._hip_knee_pwm: float = 0.0
        self._louver_rgb: RGB = COOL_WHITE_RGB
        self._louver_pwm: float = 0.0
        self._torch_thermal_capped: bool = False

        # Multi-color RGBW active theme (defaults to curated monochrome luxury; E-stop/thermal ALWAYS override!)
        self._accent_theme_name: str = "monochrome"
        self._active_eye_rgb: RGB = COOL_WHITE_RGB
        self._active_halo_rgb: RGB = ICE_WHITE_RGB

        # Non-blocking transient feedback pulse overlay (Programmed Actions confirm/reduced/reject cues)
        self._pulse_rgb: RGB = COOL_WHITE_RGB
        self._pulse_blinks: int = 0
        self._pulse_duration_s: float = 0.0
        self._pulse_elapsed_s: float = 0.0
        self._pulse_active: bool = False

    @property
    def state(self) -> LightingState:
        return self._state

    @property
    def estop_latched(self) -> bool:
        return self._estop_latched

    @property
    def torch_on_time_s(self) -> float:
        return self._torch_on_time_s

    def _enter_state(self, new_state: LightingState) -> None:
        if new_state != self._state:
            self._state = new_state
            self._state_elapsed_s = 0.0

    def set_state(self, target: LightingState) -> LightingState:
        """Request a target lighting state while enforcing E-stop and thermal locks."""
        if target == LightingState.FAULT_ESTOP:
            self.trigger_estop()
            return self._state

        if self._estop_latched:
            return self._state

        if target == LightingState.THERMAL_WARN:
            self._thermal_warn_active = True
            self._enter_state(LightingState.THERMAL_WARN)
            return self._state

        self._requested_state = target
        if self._thermal_warn_active:
            return self._state

        self._enter_state(target)
        return self._state

    @property
    def accent_theme(self) -> str:
        return self._accent_theme_name

    def set_accent_color(
        self,
        color_or_theme: str | RGB,
        *,
        halo_rgb: RGB | None = None,
    ) -> tuple[RGB, RGB]:
        """Set active multi-color RGBW theme by preset name or custom `(r, g, b)` tuple."""
        if isinstance(color_or_theme, str):
            key = color_or_theme.strip().lower().replace(" ", "_")
            if key not in LIGHTING_COLOR_PRESETS:
                raise ValueError(f"Unknown lighting theme {color_or_theme!r}. Valid: {sorted(LIGHTING_COLOR_PRESETS)}")
            eye_c, halo_c = LIGHTING_COLOR_PRESETS[key]
            self._accent_theme_name = key
            self._active_eye_rgb = eye_c
            self._active_halo_rgb = halo_rgb if halo_rgb is not None else halo_c
        else:
            clamped = (_clamp(color_or_theme[0]), _clamp(color_or_theme[1]), _clamp(color_or_theme[2]))
            self._accent_theme_name = "custom"
            self._active_eye_rgb = clamped
            self._active_halo_rgb = halo_rgb if halo_rgb is not None else clamped
        # Clear any transient non-fault action feedback pulse so explicit color selection displays immediately
        self._pulse_active = False
        return self._active_eye_rgb, self._active_halo_rgb

    @property
    def feedback_pulse_active(self) -> bool:
        return self._pulse_active

    def trigger_feedback_pulse(
        self,
        rgb: RGB,
        blink_count: int = 1,
        duration_s: float = 0.85,
    ) -> None:
        """Overlay a non-blocking monochrome feedback pulse (e.g. reduced/rejected action cue)."""
        if self._estop_latched:
            return
        self._pulse_rgb = rgb
        self._pulse_blinks = max(0, int(blink_count))
        self._pulse_duration_s = max(0.15, float(duration_s))
        self._pulse_elapsed_s = 0.0
        self._pulse_active = True

    def trigger_activate(self) -> LightingState:
        """Trigger the signature wake-up sweep (`ACTIVATING -> ACTIVE`)."""
        return self.set_state(LightingState.ACTIVATING)

    def set_torch(self, enabled: bool) -> LightingState:
        """Turn the dual 5W pupil TIR flashlight beams on or off."""
        if self._estop_latched:
            return self._state
        target = LightingState.TORCH if enabled else LightingState.ACTIVE
        return self.set_state(target)

    def toggle_torch(self) -> LightingState:
        """Toggle between TORCH and ACTIVE modes."""
        currently_torch = self._state == LightingState.TORCH or (
            self._thermal_warn_active and self._requested_state == LightingState.TORCH
        )
        return self.set_torch(not currently_torch)

    def trigger_estop(self) -> LightingCommand:
        """Immediately latch hardware E-stop lighting override (zero ramp delay)."""
        self._estop_latched = True
        self._enter_state(LightingState.FAULT_ESTOP)
        self._eye_tir_torch_pwm = 0.0
        self._eye_oled_brightness = 0.12
        self._eye_oled_rgb = FAULT_RED_RGB
        self._shoulder_pwm = 0.0
        self._hip_knee_pwm = 0.0
        self._louver_rgb = FAULT_RED_RGB
        self._louver_pwm = 1.0
        self._torch_thermal_capped = False
        return self._current_command()

    def clear_estop(self, resume_state: LightingState = LightingState.STANDBY) -> LightingState:
        """Explicitly clear a latched E-stop and return to a safe state."""
        if resume_state in (LightingState.FAULT_ESTOP, LightingState.TORCH):
            resume_state = LightingState.STANDBY
        self._estop_latched = False
        self._requested_state = resume_state
        if self._thermal_warn_active:
            self._enter_state(LightingState.THERMAL_WARN)
        else:
            self._enter_state(resume_state)
        return self._state

    def _compute_louver_telemetry(self, telemetry: ThermalTelemetry) -> tuple[RGB, float]:
        """Map motor/battery temperatures to cool-white -> warm-amber rear louver lighting."""
        cfg = self.config
        peak_temp = telemetry.peak_powertrain_temp_c
        if peak_temp <= cfg.louver_warm_temp_c:
            return COOL_WHITE_RGB, cfg.louver_normal_pwm
        if peak_temp < cfg.louver_hot_temp_c:
            blend = (peak_temp - cfg.louver_warm_temp_c) / max(
                1e-6, cfg.louver_hot_temp_c - cfg.louver_warm_temp_c
            )
            return _lerp_rgb(COOL_WHITE_RGB, WARM_AMBER_RGB, blend), _lerp(
                cfg.louver_normal_pwm, 0.72, blend
            )
        return WARM_AMBER_RGB, 0.78

    def _compute_torch_pwm_limit(self, telemetry: ThermalTelemetry) -> tuple[float, bool]:
        """Enforce thermal & continuous-duty derating on the dual 5W TIR beams."""
        cfg = self.config
        nominal = cfg.torch_nominal_pwm
        capped = False

        # Optics/powertrain thermal cap
        hot_temp = max(telemetry.optics_temp_c, telemetry.peak_powertrain_temp_c)
        if hot_temp >= cfg.torch_cutoff_c:
            return 0.0, True
        if hot_temp > cfg.torch_derate_start_c:
            frac = (hot_temp - cfg.torch_derate_start_c) / max(
                1e-6, cfg.torch_cutoff_c - cfg.torch_derate_start_c
            )
            thermal_limit = _lerp(nominal, 0.20, frac)
            capped = True
        else:
            thermal_limit = nominal

        # Sustained continuous runtime duty cap
        if self._torch_on_time_s > cfg.torch_max_continuous_s:
            over_s = self._torch_on_time_s - cfg.torch_max_continuous_s
            duty_blend = _clamp(over_s / 30.0)
            duty_limit = _lerp(nominal, cfg.torch_sustained_cap_pwm, duty_blend)
            if duty_limit < thermal_limit:
                thermal_limit = duty_limit
                capped = True

        return _clamp(thermal_limit), capped

    def _current_command(self) -> LightingCommand:
        return LightingCommand(
            state=self._state,
            eye_oled_rgb=self._eye_oled_rgb,
            eye_oled_brightness=_clamp(self._eye_oled_brightness),
            eye_tir_torch_pwm=_clamp(self._eye_tir_torch_pwm),
            shoulder_port_halos_pwm=_clamp(self._shoulder_pwm),
            shoulder_port_halos_rgb=self._shoulder_rgb,
            hip_knee_halos_pwm=_clamp(self._hip_knee_pwm),
            rear_louver_backlight_rgb=self._louver_rgb,
            rear_louver_backlight_pwm=_clamp(self._louver_pwm),
            torch_thermal_capped=self._torch_thermal_capped,
            timestamp_s=self._total_time_s,
        )

    def tick(self, dt: float, telemetry: ThermalTelemetry | None = None) -> LightingCommand:
        """Advance the deterministic lighting state machine by `dt` seconds."""
        if dt < 0.0:
            raise ValueError(f"dt must be non-negative, got {dt}")

        tel = telemetry or ThermalTelemetry()
        cfg = self.config
        self._total_time_s += dt
        self._state_elapsed_s += dt

        # 1. Evaluate thermal warning state with hysteresis (unless E-stop latched)
        if not self._estop_latched:
            peak_temp = tel.peak_powertrain_temp_c
            if peak_temp >= cfg.thermal_warn_temp_c:
                self._thermal_warn_active = True
                self._enter_state(LightingState.THERMAL_WARN)
            elif self._thermal_warn_active and peak_temp <= cfg.thermal_recover_temp_c:
                self._thermal_warn_active = False
                self._enter_state(self._requested_state)

        # 2. Automatic completion of ACTIVATING sweep into ACTIVE
        if (
            self._state == LightingState.ACTIVATING
            and self._state_elapsed_s >= cfg.activating_duration_s
        ):
            self._requested_state = LightingState.ACTIVE
            self._enter_state(LightingState.ACTIVE)

        # 3. Track torch continuous thermal accumulator (heats when active, cools at 2x when off)
        if self._state == LightingState.TORCH:
            self._torch_on_time_s += dt
        else:
            self._torch_on_time_s = max(0.0, self._torch_on_time_s - 2.0 * dt)

        # 4. Determine per-channel targets for current state
        louver_rgb_tel, louver_pwm_tel = self._compute_louver_telemetry(tel)
        torch_capped = False
        instant_override = False

        if self._state == LightingState.OFF:
            target_oled_rgb = OFF_RGB
            target_oled_b = 0.0
            target_torch = 0.0
            target_shoulder_pwm = 0.0
            target_shoulder_rgb = OFF_RGB
            target_hip_knee_pwm = 0.0
            target_louver_rgb = OFF_RGB
            target_louver_pwm = 0.0

        elif self._state == LightingState.STANDBY:
            breath = 0.5 * (1.0 - math.cos(2.0 * math.pi * cfg.standby_breath_hz * self._total_time_s))
            target_oled_rgb = COOL_WHITE_RGB
            target_oled_b = cfg.oled_standby_brightness + 0.06 * breath
            target_torch = 0.0
            target_shoulder_pwm = _lerp(
                cfg.shoulder_standby_min_pwm, cfg.shoulder_standby_max_pwm, breath
            )
            target_shoulder_rgb = WARM_AMBER_RGB
            target_hip_knee_pwm = cfg.hip_knee_standby_pwm * (0.5 + 0.5 * breath)
            target_louver_rgb = louver_rgb_tel
            target_louver_pwm = min(louver_pwm_tel, 0.22 + 0.10 * breath)

        elif self._state == LightingState.ACTIVATING:
            progress = _clamp(self._state_elapsed_s / max(1e-6, cfg.activating_duration_s))
            # Sequential luxury activation sweep:
            # 0.0..0.5: shoulder halos sweep warm-amber -> ice-white crest
            # 0.3..0.85: hip/knee halos sweep up to active
            # 0.2..1.0: cool-white OLED U-eyes rise smoothly
            shoulder_p = _clamp(progress / 0.55)
            hip_p = _clamp((progress - 0.25) / 0.60)
            eye_p = _clamp((progress - 0.15) / 0.75)

            target_oled_rgb = self._active_eye_rgb
            target_oled_b = _lerp(cfg.oled_standby_brightness, cfg.oled_active_brightness, eye_p)
            target_torch = 0.0
            target_shoulder_rgb = _lerp_rgb(WARM_AMBER_RGB, self._active_halo_rgb, shoulder_p)
            # Subtle 15% crest overshoot during sweep settling to nominal
            crest = 0.15 * math.sin(math.pi * shoulder_p)
            target_shoulder_pwm = _clamp(
                _lerp(cfg.shoulder_standby_max_pwm, cfg.shoulder_active_pwm, shoulder_p) + crest
            )
            target_hip_knee_pwm = _lerp(cfg.hip_knee_standby_pwm, cfg.hip_knee_active_pwm, hip_p)
            target_louver_rgb = louver_rgb_tel
            target_louver_pwm = _lerp(0.25, louver_pwm_tel, progress)

        elif self._state == LightingState.ACTIVE:
            target_oled_rgb = self._active_eye_rgb
            target_oled_b = cfg.oled_active_brightness
            target_torch = 0.0
            target_shoulder_rgb = self._active_halo_rgb
            target_shoulder_pwm = cfg.shoulder_active_pwm
            target_hip_knee_pwm = cfg.hip_knee_active_pwm
            target_louver_rgb = louver_rgb_tel
            target_louver_pwm = louver_pwm_tel

        elif self._state == LightingState.TORCH:
            target_torch, torch_capped = self._compute_torch_pwm_limit(tel)
            target_oled_rgb = self._active_eye_rgb
            # Auto-dim OLED eyes when 5W TIR beams are active to eliminate visor glare
            target_oled_b = (
                cfg.oled_torch_dim_brightness if target_torch > 0.05 else cfg.oled_active_brightness
            )
            target_shoulder_rgb = self._active_halo_rgb
            target_shoulder_pwm = cfg.shoulder_active_pwm * 0.75
            target_hip_knee_pwm = cfg.hip_knee_active_pwm * 0.75
            target_louver_rgb = louver_rgb_tel
            target_louver_pwm = louver_pwm_tel

        elif self._state == LightingState.THERMAL_WARN:
            pulse = 0.5 * (
                1.0 + math.sin(2.0 * math.pi * cfg.warning_pulse_hz * self._state_elapsed_s)
            )
            target_oled_rgb = WARM_AMBER_RGB
            target_oled_b = 0.55
            target_torch = 0.0  # Disable 5W TIR torch immediately under thermal warning
            torch_capped = True
            target_shoulder_rgb = WARM_AMBER_RGB
            target_shoulder_pwm = 0.25 + 0.30 * pulse
            target_hip_knee_pwm = 0.20 + 0.20 * pulse
            target_louver_rgb = FAULT_RED_RGB
            target_louver_pwm = 0.35 + 0.65 * pulse

        else:  # LightingState.FAULT_ESTOP
            instant_override = True
            pulse = 0.5 * (
                1.0 + math.sin(2.0 * math.pi * cfg.estop_pulse_hz * self._state_elapsed_s)
            )
            target_oled_rgb = FAULT_RED_RGB
            target_oled_b = 0.20 + 0.25 * pulse
            target_torch = 0.0
            target_shoulder_rgb = FAULT_RED_RGB
            target_shoulder_pwm = 0.15 * pulse
            target_hip_knee_pwm = 0.0
            target_louver_rgb = FAULT_RED_RGB
            target_louver_pwm = 0.40 + 0.60 * pulse

        # 5. Apply smooth luxury ramp curves (or immediate safety snap on E-stop)
        if instant_override:
            self._eye_oled_rgb = target_oled_rgb
            self._eye_oled_brightness = target_oled_b
            self._eye_tir_torch_pwm = 0.0
            self._shoulder_rgb = target_shoulder_rgb
            self._shoulder_pwm = target_shoulder_pwm
            self._hip_knee_pwm = target_hip_knee_pwm
            self._louver_rgb = target_louver_rgb
            self._louver_pwm = target_louver_pwm
        else:
            rate = cfg.ramp_rate_per_s
            self._eye_oled_rgb = _smooth_rgb(self._eye_oled_rgb, target_oled_rgb, dt, rate)
            self._eye_oled_brightness = _smooth_step(
                self._eye_oled_brightness, target_oled_b, dt, rate
            )
            # Torch cuts off rapidly on thermal/off transitions, ramps smoothly upward
            torch_rate = rate * 3.0 if target_torch < self._eye_tir_torch_pwm else rate * 1.4
            self._eye_tir_torch_pwm = _smooth_step(
                self._eye_tir_torch_pwm, target_torch, dt, torch_rate
            )
            self._shoulder_rgb = _smooth_rgb(self._shoulder_rgb, target_shoulder_rgb, dt, rate)
            self._shoulder_pwm = _smooth_step(self._shoulder_pwm, target_shoulder_pwm, dt, rate)
            self._hip_knee_pwm = _smooth_step(self._hip_knee_pwm, target_hip_knee_pwm, dt, rate)
            self._louver_rgb = _smooth_rgb(self._louver_rgb, target_louver_rgb, dt, rate * 1.2)
            self._louver_pwm = _smooth_step(self._louver_pwm, target_louver_pwm, dt, rate * 1.2)

        # 5b. Overlay transient Programmed Action feedback pulse (non-blocking, skipped on E-stop)
        if self._pulse_active and not instant_override:
            self._pulse_elapsed_s += dt
            if self._pulse_elapsed_s >= self._pulse_duration_s:
                self._pulse_active = False
            else:
                u = self._pulse_elapsed_s / max(self._pulse_duration_s, 1e-6)
                if self._pulse_blinks <= 0:
                    # Smooth single confirmation swell
                    env_p = math.sin(math.pi * u)
                else:
                    env_p = max(0.0, math.sin(math.pi * self._pulse_blinks * u))
                self._shoulder_rgb = _lerp_rgb(self._shoulder_rgb, self._pulse_rgb, 0.85 * env_p)
                self._shoulder_pwm = _clamp(max(self._shoulder_pwm, 0.30 + 0.62 * env_p))
                self._eye_oled_rgb = _lerp_rgb(self._eye_oled_rgb, self._pulse_rgb, 0.55 * env_p)

        self._torch_thermal_capped = torch_capped
        return self._current_command()
