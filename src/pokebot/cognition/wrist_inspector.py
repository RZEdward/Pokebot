"""Layer 3 Active Right-Wrist Camera Object Inspector (`wrist_inspector.py`).

Uses Hitmonlee's dedicated `cam_wrist_inspect_right` (OV9281 / IMX219 close-focus camera inside
the right forearm cuff) paired with `VisionHealthMonitor`, REAL RGB visual target verification
(rejects blank walls / empty background instead of blindly echoing `target_hint`!), and 6x tactile
fingertips to inspect apartment items before grasping.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from pokebot.common.capabilities import CapabilityRegistry
from pokebot.autonomy.vision_health import LensHealthReport, VisionHealthMonitor
from pokebot.autonomy.world_io import SurfaceClass, TactileFingerSample, classify_touched_surface


@dataclass(frozen=True)
class InspectionResult:
    target_hint: str
    passed: bool
    lens_healthy: bool
    target_visible_pct: float
    surface_class: SurfaceClass
    recommended_grip_force_n: float
    wrist_pose_rad: dict[str, float]
    summary_en: str
    summary_zh: str
    lens_report: LensHealthReport | None = None


def _measure_target_visual_match_pct(target_hint: str, frame_rgb: np.ndarray) -> float:
    """Measure percentage of pixels matching the expected visual target foreground in RGB."""
    arr = np.asarray(frame_rgb, dtype=np.float32)
    if arr.ndim == 2:
        # Grayscale frame: check center-ROI local contrast edge density
        h, w = arr.shape
        roi = arr[h // 5 : 4 * h // 5, w // 5 : 4 * w // 5]
        return float(np.mean(np.abs(roi - float(np.mean(roi))) > 18.0) * 100.0)

    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    low = target_hint.lower()
    if any(k in low for k in ("bottle", "water", "cup", "cyan", "blue")):
        # Detect cyan/blue bottle chroma (`B` and `G` significantly stronger than `R` and not dark background)
        mask = (b > 95.0) & (g > 80.0) & ((b - r) > 22.0) & ((g - r) > 12.0)
        return float(np.mean(mask) * 100.0)

    # Generic foreground object detection: center-ROI chromatic/luminance foreground distinct from border background
    h, w, _ = arr.shape
    roi = arr[h // 6 : 5 * h // 6, w // 6 : 5 * w // 6]
    bg_med = np.median(arr[: max(2, h // 10), :, :].reshape(-1, 3), axis=0)
    dist = np.linalg.norm(roi - bg_med[None, None, :], axis=2)
    return float(np.mean(dist > 32.0) * 100.0)


class WristCamInspector:
    """Coordinates right-arm inspection pose, wrist lens quality check, visual target verification & tactile sensing."""

    def __init__(
        self,
        capabilities: CapabilityRegistry,
        *,
        vision_health: VisionHealthMonitor | None = None,
        min_target_visible_pct: float = 1.2,
    ) -> None:
        self.capabilities = capabilities
        self.vision_health = vision_health or VisionHealthMonitor()
        self.min_target_visible_pct = float(min_target_visible_pct)

    @staticmethod
    def inspection_arm_pose() -> dict[str, float]:
        """Right-arm pose bringing `cam_wrist_inspect_right` ~19 cm from tabletop object (dot=0.991 alignment)."""
        return {
            "right_shoulder_pitch": -0.75,
            "right_shoulder_roll": -0.10,
            "right_shoulder_yaw": 0.20,
            "right_elbow": -0.25,
            "right_wrist_roll": 0.0,
        }

    def inspect_object(
        self,
        target_hint: str,
        wrist_frame: np.ndarray,
        *,
        tactile_sample: TactileFingerSample | None = None,
        ambient_temp_c: float = 26.0,
        ambient_rh_pct: float = 65.0,
        lens_temp_c: float = 28.0,
    ) -> InspectionResult:
        pose = self.inspection_arm_pose()
        if not self.capabilities.is_enabled("l3_wrist_cam_inspection"):
            return InspectionResult(
                target_hint=target_hint,
                passed=False,
                lens_healthy=False,
                target_visible_pct=0.0,
                surface_class=SurfaceClass.UNKNOWN,
                recommended_grip_force_n=0.0,
                wrist_pose_rad=pose,
                summary_en="Wrist inspection capability is disabled.",
                summary_zh="腕部相机检测功能未启用。",
            )
        if self.capabilities.privacy_mode:
            return InspectionResult(
                target_hint=target_hint,
                passed=False,
                lens_healthy=False,
                target_visible_pct=0.0,
                surface_class=SurfaceClass.UNKNOWN,
                recommended_grip_force_n=0.0,
                wrist_pose_rad=pose,
                summary_en="Privacy Mode active — wrist camera inspection muted.",
                summary_zh="隐私模式开启，腕部摄像头已静音。",
            )

        lrep = self.vision_health.assess_frame(
            "cam_wrist_inspect_right",
            wrist_frame,
            ambient_temp_c=ambient_temp_c,
            ambient_rh_pct=ambient_rh_pct,
            lens_temp_c=lens_temp_c,
        )
        if not lrep.healthy_for_vision_stimuli:
            return InspectionResult(
                target_hint=target_hint,
                passed=False,
                lens_healthy=False,
                target_visible_pct=0.0,
                surface_class=SurfaceClass.UNKNOWN,
                recommended_grip_force_n=0.0,
                wrist_pose_rad=pose,
                summary_en=f"Wrist camera unclear ({lrep.operator_alert}) — cannot verify '{target_hint}'.",
                summary_zh="腕部镜头不清晰，无法确认物体标签，请擦拭镜头。",
                lens_report=lrep,
            )

        vis_pct = _measure_target_visual_match_pct(target_hint, wrist_frame)
        if vis_pct < self.min_target_visible_pct:
            return InspectionResult(
                target_hint=target_hint,
                passed=False,
                lens_healthy=True,
                target_visible_pct=round(vis_pct, 2),
                surface_class=SurfaceClass.UNKNOWN,
                recommended_grip_force_n=0.0,
                wrist_pose_rad=pose,
                summary_en=(
                    f"Target '{target_hint}' NOT detected in wrist-cam view "
                    f"(visual_match={vis_pct:.2f}% < {self.min_target_visible_pct:.1f}%)."
                ),
                summary_zh=f"腕部相机画面中未检测到目标（{target_hint}），拒绝抓取。",
                lens_report=lrep,
            )

        surf = SurfaceClass.UNKNOWN
        grip_n = 3.5
        if tactile_sample is not None:
            t_eval = classify_touched_surface(tactile_sample)
            surf = t_eval.surface_class
            if surf == SurfaceClass.SMOOTH_GLASS:
                grip_n = 4.2
            elif surf == SurfaceClass.SOFT_FABRIC:
                grip_n = 2.0
            elif surf == SurfaceClass.HUMAN_SKIN:
                grip_n = 1.2
            elif surf == SurfaceClass.COLD_METAL:
                grip_n = 4.5

        return InspectionResult(
            target_hint=target_hint,
            passed=True,
            lens_healthy=True,
            target_visible_pct=round(vis_pct, 2),
            surface_class=surf,
            recommended_grip_force_n=grip_n,
            wrist_pose_rad=pose,
            summary_en=(
                f"Wrist-cam visually verified '{target_hint}' "
                f"(match={vis_pct:.1f}%, sharpness={lrep.sharpness_score:.1f}, surface={surf.value}, grip={grip_n:.1f} N)."
            ),
            summary_zh=f"腕部相机已视觉确认目标（{target_hint}），表面材质：{surf.value}，建议握力{grip_n:.1f}牛。",
            lens_report=lrep,
        )
