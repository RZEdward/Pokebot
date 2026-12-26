"""Unified World-Interaction Sensor Ingestion & Emittance Hub (`WorldIOHub`).

Aggregates all locked physical world-interaction hardware from `spec/sensors_and_io.json`:
  - 360-deg fused perception (360-deg Starlight RGB + 940nm IR + Unitree L2 LiDAR +
    2x 60 GHz mmWave glass/rain radar + FLIR Lepton 3.5 thermal + VL53L8CX bumper ToF +
    RealSense D435i downward floor depth) -> conservative safety `EnvironmentSnapshot`
  - 4-Mic XMOS XVF3800 360-deg Direction-of-Arrival (DoA) -> turn-toward-speaker angle
  - 6x 3-Axis Hall + Barometric Tactile Fingertips + 2x Palm FSRs -> real-time slip
    detection + surface material/texture classifier (skin/glass/concrete/metal/fabric)
  - 3x Invisible Internal PA12 Capacitive Touch Pads (crown pat, L/R shoulder tap) ->
    social stimulus triggers for `ProgrammedActionDispatcher`
  - 8x Foot-Sole Force/CoP Pucks (4 per foot) -> touchdown, Center-of-Pressure & wet-tile slip
  - VEML7700 Ambient Lux -> auto-dim OLEDs indoors & suggest Torch in dark alleys (<8 lux)
  - SHT40 Internal Humidity/Temp -> tropical Singapore/HK rain-mist ingress alert
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from pokebot_runtime.lighting_controller import LightingController, LightingState
from pokebot_runtime.pixel_display import EyePixelMode, PixelDisplayController, RearPixelMode
from pokebot_runtime.programmed_actions import EnvironmentSnapshot
from pokebot_runtime.vision_health import LensHealthReport, VisionHealthMonitor


class SurfaceClass(str, Enum):
    UNKNOWN = "unknown"
    HUMAN_SKIN = "human_skin"
    SOFT_FABRIC = "soft_fabric"
    SMOOTH_GLASS = "smooth_glass"
    COLD_METAL = "cold_metal"
    ROUGH_CONCRETE = "rough_concrete"


@dataclass(frozen=True)
class TactileFingerSample:
    """Single fingertip 3-axis Hall + barometric elastomer reading."""

    finger_id: str  # e.g. "left_index", "right_thumb"
    normal_force_n: float
    shear_force_n: float
    vibration_rms: float  # micro-vibration during gentle rub (0..1 normalized)
    surface_temp_c: float  # contact thermal reading
    compliance_mm_per_n: float  # indentation compliance (soft > 0.35, rigid < 0.08)


@dataclass(frozen=True)
class TactileAssessment:
    finger_id: str
    in_contact: bool
    slip_detected: bool
    slip_ratio: float
    recommended_grip_boost: float
    surface_class: SurfaceClass


@dataclass(frozen=True)
class FootSoleState:
    """Aggregated 8x foot-sole force puck reading (4 quadrants per foot)."""

    left_forces_n: tuple[float, float, float, float]  # (toe_in, toe_out, heel_in, heel_out)
    right_forces_n: tuple[float, float, float, float]
    left_in_contact: bool
    right_in_contact: bool
    total_grf_n: float
    left_cop_norm: tuple[float, float]  # (-1..+1 heel->toe, -1..+1 in->out)
    right_cop_norm: tuple[float, float]


@dataclass(frozen=True)
class MultiWaveClearance:
    """Conservative fusion across LiDAR, 60 GHz mmWave, VL53L8CX glass ToF, D435i & FLIR."""

    lidar_front_m: float = 4.0
    mmwave_front_m: float = 4.0
    glass_tof_front_m: float = 4.0
    depth_floor_obstacle_m: float = 4.0
    thermal_person_dist_m: float = 4.0
    lidar_left_m: float = 4.0
    lidar_right_m: float = 4.0
    lidar_rear_m: float = 4.0
    mmwave_rear_m: float = 4.0
    overhead_m: float = 4.0

    @property
    def fused_front_m(self) -> float:
        return min(
            self.lidar_front_m,
            self.mmwave_front_m,
            self.glass_tof_front_m,
            self.depth_floor_obstacle_m,
        )

    @property
    def fused_rear_m(self) -> float:
        return min(self.lidar_rear_m, self.mmwave_rear_m)

    @property
    def glass_hazard_detected(self) -> bool:
        """True when mmWave or ToF catches a near barrier (<1.2m) that LiDAR sees right through (>=0.45m further)."""
        near_bar = min(self.mmwave_front_m, self.glass_tof_front_m)
        return near_bar < 1.2 and (self.lidar_front_m - near_bar) >= 0.45


def classify_touched_surface(sample: TactileFingerSample) -> TactileAssessment:
    """Real-time slip detection + material/texture classification from a tactile fingertip."""
    in_contact = sample.normal_force_n >= 0.25
    if not in_contact:
        return TactileAssessment(
            finger_id=sample.finger_id,
            in_contact=False,
            slip_detected=False,
            slip_ratio=0.0,
            recommended_grip_boost=0.0,
            surface_class=SurfaceClass.UNKNOWN,
        )

    slip_ratio = float(sample.shear_force_n) / max(float(sample.normal_force_n), 0.1)
    slip_detected = slip_ratio > 0.42
    grip_boost = min(0.35, max(0.0, (slip_ratio - 0.35) * 0.9)) if slip_detected else 0.0

    # Deterministic multi-cue material classification (thermal + compliance + rub vibration)
    if 30.0 <= sample.surface_temp_c <= 37.5 and sample.compliance_mm_per_n >= 0.22:
        surf = SurfaceClass.HUMAN_SKIN
    elif sample.compliance_mm_per_n >= 0.35:
        surf = SurfaceClass.SOFT_FABRIC
    elif sample.surface_temp_c <= 21.5 and sample.compliance_mm_per_n <= 0.10 and sample.vibration_rms < 0.25:
        surf = SurfaceClass.COLD_METAL
    elif sample.vibration_rms >= 0.45 and sample.compliance_mm_per_n <= 0.12:
        surf = SurfaceClass.ROUGH_CONCRETE
    elif sample.vibration_rms < 0.15 and sample.compliance_mm_per_n <= 0.10:
        surf = SurfaceClass.SMOOTH_GLASS
    else:
        surf = SurfaceClass.UNKNOWN

    return TactileAssessment(
        finger_id=sample.finger_id,
        in_contact=True,
        slip_detected=slip_detected,
        slip_ratio=round(slip_ratio, 3),
        recommended_grip_boost=round(grip_boost, 3),
        surface_class=surf,
    )


def compute_foot_sole_state(
    left_quadrants_n: tuple[float, float, float, float],
    right_quadrants_n: tuple[float, float, float, float],
    contact_threshold_n: float = 12.0,
) -> FootSoleState:
    """Compute touchdown flags, total GRF, and normalized Center-of-Pressure from 8 sole force pucks."""

    def _cop(q: tuple[float, float, float, float]) -> tuple[float, float]:
        ti, to, hi, ho = q
        tot = ti + to + hi + ho
        if tot < 1e-3:
            return (0.0, 0.0)
        cop_x = ((ti + to) - (hi + ho)) / tot
        cop_y = ((to + ho) - (ti + hi)) / tot
        return (round(cop_x, 3), round(cop_y, 3))

    l_sum = sum(left_quadrants_n)
    r_sum = sum(right_quadrants_n)
    return FootSoleState(
        left_forces_n=left_quadrants_n,
        right_forces_n=right_quadrants_n,
        left_in_contact=l_sum >= contact_threshold_n,
        right_in_contact=r_sum >= contact_threshold_n,
        total_grf_n=round(l_sum + r_sum, 2),
        left_cop_norm=_cop(left_quadrants_n),
        right_cop_norm=_cop(right_quadrants_n),
    )


class WorldIOHub:
    """Central runtime bridge between physical world sensors and Hitmonlee's actions/emitters."""

    def __init__(
        self,
        *,
        lighting: LightingController | None = None,
        pixel_display: PixelDisplayController | None = None,
        vision_health: VisionHealthMonitor | None = None,
    ) -> None:
        self.lighting = lighting or LightingController()
        self.pixel_display = pixel_display or PixelDisplayController()
        self.vision_health = vision_health or VisionHealthMonitor()
        self.last_lux: float = 250.0
        self.suggest_torch: bool = False
        self.internal_rh_pct: float = 48.0
        self.moisture_warning: bool = False
        self.last_sound_doa_deg: float | None = None
        self.last_lens_reports: dict[str, LensHealthReport] = {}

    def ingest_ambient_lux(self, lux: float) -> tuple[float, bool]:
        """Process VEML7700 ambient light -> auto-dim OLEDs and flag dark-alley Torch suggestion."""
        self.last_lux = max(0.0, float(lux))
        scale = self.pixel_display.set_ambient_lux(self.last_lux)
        self.suggest_torch = self.last_lux < 8.0 and (self.lighting.state != LightingState.TORCH)
        return scale, self.suggest_torch

    def ingest_camera_health(
        self,
        camera_id: str,
        frame,
        *,
        ambient_temp_c: float = 32.0,
        ambient_rh_pct: float = 82.0,
        lens_temp_c: float = 30.0,
        camera_moving: bool = False,
    ) -> LensHealthReport:
        """Run `VisionHealthMonitor` on a camera frame and sync rear alert if lens needs wiping."""
        rep = self.vision_health.assess_frame(
            camera_id,
            frame,
            ambient_temp_c=ambient_temp_c,
            ambient_rh_pct=ambient_rh_pct,
            lens_temp_c=lens_temp_c,
            camera_moving=camera_moving,
        )
        self.last_lens_reports[camera_id] = rep
        if not rep.healthy_for_vision_stimuli:
            self.pixel_display.rear_mode = RearPixelMode.STATUS_HUD
            self.pixel_display.rear_label = "WIPE LENS"
        return rep

    def ingest_internal_climate(self, humidity_rh_pct: float, temp_c: float) -> bool:
        """Process SHT40 inside torso air intake -> early SG/HK rain-mist warning with clean recovery."""
        self.internal_rh_pct = float(humidity_rh_pct)
        was_warn = self.moisture_warning
        self.moisture_warning = self.internal_rh_pct >= 85.0 or (self.internal_rh_pct >= 78.0 and temp_c < 22.0)
        if self.moisture_warning:
            self.pixel_display.eye_mode = EyePixelMode.WARN_ALERT
            self.pixel_display.rear_mode = RearPixelMode.STATUS_HUD
            self.pixel_display.rear_label = f"MOISTURE {self.internal_rh_pct:.0f}%"
        elif was_warn and self.internal_rh_pct < 72.0:
            self.pixel_display.sync_for_action(None)
        return self.moisture_warning

    def ingest_sound_doa(self, azimuth_deg: float, confidence: float = 0.9) -> float | None:
        """Process XMOS XVF3800 360-deg Direction-of-Arrival -> normalized [-180, +180] turn target."""
        if confidence < 0.45:
            return None
        wrapped = ((float(azimuth_deg) + 180.0) % 360.0) - 180.0
        self.last_sound_doa_deg = round(wrapped, 1)
        return self.last_sound_doa_deg

    def map_body_touch_to_stimulus(self, pad_name: str) -> tuple[str, str]:
        """Map invisible internal PA12 capacitive touch pads & palm FSRs to social stimulus names."""
        key = pad_name.lower().strip()
        if "crown" in key or "head" in key:
            self.pixel_display.sync_for_action("uwu", mandarin_hint="摸头 卖萌")
            return ("touch_crown_pat", "uwu")
        if "left_shoulder" in key or "l_shoulder" in key:
            return ("touch_l_shoulder_tap", "wave")
        if "right_shoulder" in key or "r_shoulder" in key:
            return ("touch_r_shoulder_tap", "wave")
        if "palm" in key:
            self.pixel_display.rear_mode = RearPixelMode.HAPPY_EMOTE
            return ("touch_palm_handshake", "wave")
        return ("touch_unknown", "guard")

    def build_fused_environment_snapshot(
        self,
        clearances: MultiWaveClearance,
        *,
        timestamp_s: float,
        battery_soc_pct: float = 85.0,
        motor_max_temp_c: float = 38.0,
        is_balanced: bool = True,
        estop_active: bool = False,
    ) -> EnvironmentSnapshot:
        """Fuse multi-wave clearances (LiDAR + 60GHz mmWave + glass ToF + D435i + FLIR) fail-closed."""
        if estop_active:
            self.pixel_display.set_estop(True)
            self.lighting.trigger_estop()
        else:
            self.pixel_display.set_estop(False)
            if self.lighting.state == LightingState.FAULT_ESTOP:
                self.lighting.clear_estop()
        return EnvironmentSnapshot(
            front_clearance_m=clearances.fused_front_m,
            left_clearance_m=clearances.lidar_left_m,
            right_clearance_m=clearances.lidar_right_m,
            rear_clearance_m=clearances.fused_rear_m,
            overhead_clearance_m=clearances.overhead_m,
            crowd_distance_m=min(clearances.fused_front_m, clearances.thermal_person_dist_m),
            floor_slope_deg=0.0,
            is_balanced=is_balanced,
            estop_active=estop_active,
            motor_max_temp_c=motor_max_temp_c,
            battery_soc_pct=battery_soc_pct,
            sensor_health_ok=not self.moisture_warning,
            timestamp_s=timestamp_s,
        )
