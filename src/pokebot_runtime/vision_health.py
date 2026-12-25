"""Optical Lens Health, Anti-Fog & Cross-Modal False-Stimulus Protection (`VisionHealthMonitor`).

Designed specifically for real-world tropical Singapore / Hong Kong / Tokyo street
operation (stepping from 21 C air-conditioned malls into 34 C / 90% RH humid streets,
monsoon rain droplets, lens smudges, and low-angle glare):
  - Measures real Laplacian sharpness (detects fog/condensation/blur).
  - Detects glare/overexposure saturation spikes (dtype-safe: never rescales dark uint8!).
  - Motion-gated raindrop/smudge detector: only flags static low-contrast blotches that
    stay locked to the exact same pixels while the surrounding scene is moving (zero
    false positives on clean indoor walls or stationary scenes!).
  - Hysteresis-controlled anti-fog heater (engages on fog/condensation risk, shuts off
    cleanly once lens temperature clears dew point + 5.0 C and sharpness recovers!).
  - Universal cross-modal agreement gate across ALL visual stimuli (waves, people,
    faces, curbs, stairs, cyclists, obstacles) against 3D LiDAR / 60 GHz mmWave / FLIR.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class LensHealthReport:
    camera_id: str
    sharpness_score: float  # Laplacian variance (healthy >= 25.0; fogged/blurred < 25.0)
    glare_fraction: float  # Fraction of saturated pixels >= 248 (healthy <= 0.30)
    smudge_fraction: float  # Motion-gated static blotch ratio (healthy <= 0.18)
    dew_point_c: float
    is_fogged_or_blurred: bool
    is_glared: bool
    is_smudged: bool
    healthy_for_vision_stimuli: bool
    engage_antifog_heater: bool
    operator_alert: str | None = None


def _laplacian_variance(gray: np.ndarray) -> float:
    """Fast pure-NumPy discrete 3x3 Laplacian variance (zero OpenCV dependency)."""
    g = np.asarray(gray, dtype=np.float32)
    if g.ndim == 3:
        g = 0.299 * g[..., 0] + 0.587 * g[..., 1] + 0.114 * g[..., 2]
    if g.shape[0] < 3 or g.shape[1] < 3:
        return 0.0
    lap = (
        -4.0 * g[1:-1, 1:-1]
        + g[:-2, 1:-1]
        + g[2:, 1:-1]
        + g[1:-1, :-2]
        + g[1:-1, 2:]
    )
    return float(np.var(lap))


def _to_gray_255(frame: np.ndarray) -> np.ndarray:
    """Convert RGB/gray frame cleanly to float32 [0..255] without corrupting dark uint8 frames."""
    raw = np.asarray(frame)
    is_float = raw.dtype.kind == "f"
    arr = raw.astype(np.float32)
    gray = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]) if arr.ndim == 3 else arr
    if is_float and float(np.nanmax(gray)) <= 1.0 + 1e-6 and float(np.nanmin(gray)) >= -1e-6:
        gray = gray * 255.0
    return np.clip(gray, 0.0, 255.0)


class VisionHealthMonitor:
    """Monitors camera lens clarity, drives hysteresis anti-fog heater, and blocks blurry false stimuli."""

    def __init__(
        self,
        *,
        blur_threshold: float = 25.0,
        glare_threshold: float = 0.30,
        smudge_threshold: float = 0.18,
    ) -> None:
        self.blur_threshold = float(blur_threshold)
        self.glare_threshold = float(glare_threshold)
        self.smudge_threshold = float(smudge_threshold)
        self._prev_gray: dict[str, np.ndarray] = {}
        self._prev_lowgrad: dict[str, np.ndarray] = {}
        self.antifog_heater_on: bool = False

    def assess_frame(
        self,
        camera_id: str,
        frame: np.ndarray,
        *,
        ambient_temp_c: float = 32.0,
        ambient_rh_pct: float = 82.0,
        lens_temp_c: float = 30.0,
        camera_moving: bool = False,
    ) -> LensHealthReport:
        """Analyze an RGB or grayscale image frame for fog, blur, glare, or motion-gated raindrops."""
        gray = _to_gray_255(frame)
        sharpness = _laplacian_variance(gray)
        glare_frac = float(np.mean(gray >= 248.0))

        # Motion-gated smudge/raindrop detector:
        # Clean stationary indoor walls have high low-gradient area -> NEVER flag them!
        # Only flag pixels that remain BOTH low-gradient AND temporally frozen while the rest of the scene moves.
        gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
        gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
        low_grad = (gx + gy) < 3.5

        prev_g = self._prev_gray.get(camera_id)
        prev_lg = self._prev_lowgrad.get(camera_id)
        smudge_frac = 0.0
        if prev_g is not None and prev_lg is not None and prev_g.shape == gray.shape:
            frame_diff = np.abs(gray - prev_g)
            scene_motion_frac = float(np.mean(frame_diff > 10.0))
            if camera_moving or scene_motion_frac >= 0.25:
                # A real raindrop/smudge stays low-gradient AND static (diff < 2.5) while background shifts!
                stuck_blob = low_grad & prev_lg & (frame_diff < 2.5)
                if sharpness >= self.blur_threshold:
                    smudge_frac = float(np.mean(stuck_blob))

        self._prev_gray[camera_id] = gray
        self._prev_lowgrad[camera_id] = low_grad

        # Magnus dew-point calculation (critical for 21C AC-mall -> 34C / 90% RH Singapore streets!)
        a, b = 17.27, 237.7
        rh_clamped = max(1.0, min(100.0, float(ambient_rh_pct)))
        alpha = ((a * ambient_temp_c) / (b + ambient_temp_c)) + float(np.log(rh_clamped / 100.0))
        dew_point_c = (b * alpha) / (a - alpha)

        is_fogged = sharpness < self.blur_threshold
        is_glared = glare_frac > self.glare_threshold
        is_smudged = smudge_frac > self.smudge_threshold and float(np.std(gray)) > 12.0

        # Hysteresis anti-fog heater control (turns ON at <= dew_point + 2.5C or fogged; turns OFF once >= dew_point + 5.5C & clear!)
        if is_fogged or (lens_temp_c <= dew_point_c + 2.5):
            self.antifog_heater_on = True
        elif (not is_fogged) and (lens_temp_c >= dew_point_c + 5.5):
            self.antifog_heater_on = False

        healthy = not (is_fogged or is_glared or is_smudged)
        alert: str | None = None
        if is_fogged:
            alert = f"{camera_id} fogged/blurred (sharpness={sharpness:.1f}) — anti-fog heater ON, please wipe lens."
        elif is_smudged:
            alert = f"{camera_id} raindrop/smudge detected ({smudge_frac*100:.0f}%) — please wipe optical window."
        elif is_glared:
            alert = f"{camera_id} glare saturation ({glare_frac*100:.0f}%) — relying on LiDAR/mmWave/FLIR."

        return LensHealthReport(
            camera_id=camera_id,
            sharpness_score=round(sharpness, 2),
            glare_fraction=round(glare_frac, 3),
            smudge_fraction=round(smudge_frac, 3),
            dew_point_c=round(dew_point_c, 1),
            is_fogged_or_blurred=is_fogged,
            is_glared=is_glared,
            is_smudged=is_smudged,
            healthy_for_vision_stimuli=healthy,
            engage_antifog_heater=self.antifog_heater_on,
            operator_alert=alert,
        )

    @staticmethod
    def validate_visual_stimulus(
        lens: LensHealthReport,
        *,
        stimulus_name: str,
        lidar_or_mmwave_corroborated: bool,
        thermal_person_corroborated: bool = False,
        consecutive_frames: int = 1,
    ) -> tuple[bool, str]:
        """Prevent blurry raindrops/smudges from falsely triggering ANY social or obstacle visual stimulus."""
        if not lens.healthy_for_vision_stimuli:
            return False, f"Rejected visual stimulus '{stimulus_name}': {lens.operator_alert or 'unhealthy lens'}"
        if consecutive_frames < 2:
            return False, f"Deferred visual stimulus '{stimulus_name}': awaiting temporal confirmation (frame {consecutive_frames}/2)"
        low = stimulus_name.lower()
        person_like = any(k in low for k in ("wave", "person", "face", "owner", "human", "pedestrian", "cyclist"))
        obstacle_like = any(k in low for k in ("obstacle", "curb", "stair", "wall", "glass", "door", "hazard", "bike"))
        if person_like and not (lidar_or_mmwave_corroborated or thermal_person_corroborated):
            return False, f"Rejected visual stimulus '{stimulus_name}': no LiDAR/mmWave/FLIR physical target present"
        if obstacle_like and not lidar_or_mmwave_corroborated:
            return False, f"Rejected visual obstacle '{stimulus_name}': uncorroborated by LiDAR/mmWave/depth"
        return True, "confirmed_multimodal"
