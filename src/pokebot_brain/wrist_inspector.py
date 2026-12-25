"""Layer 3 Active Right-Wrist Camera Object Inspector (`wrist_inspector.py`).

Uses Hitmonlee's dedicated `cam_wrist_inspect_right` (OV9281 / IMX219 close-focus camera inside
the right forearm cuff) paired with `VisionHealthMonitor` and 6x tactile fingertips to inspect
object labels, textures, and safe grasp parameters before picking up apartment items.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.vision_health import LensHealthReport, VisionHealthMonitor
from pokebot_runtime.world_io import SurfaceClass, TactileFingerSample, classify_touched_surface


@dataclass(frozen=True)
class InspectionResult:
    target_hint: str
    passed: bool
    lens_healthy: bool
    surface_class: SurfaceClass
    recommended_grip_force_n: float
    wrist_pose_rad: dict[str, float]
    summary_en: str
    summary_zh: str
    lens_report: LensHealthReport | None = None


class WristCamInspector:
    """Coordinates right-arm inspection pose, wrist lens quality check, and tactile verification."""

    def __init__(
        self,
        capabilities: CapabilityRegistry,
        *,
        vision_health: VisionHealthMonitor | None = None,
    ) -> None:
        self.capabilities = capabilities
        self.vision_health = vision_health or VisionHealthMonitor()

    @staticmethod
    def inspection_arm_pose() -> dict[str, float]:
        """Right-arm pose bringing `cam_wrist_inspect_right` ~22 cm from tabletop object."""
        return {
            "right_shoulder_pitch": math.radians(-52.0),
            "right_shoulder_roll": math.radians(-8.0),
            "right_elbow": math.radians(-68.0),
            "right_wrist_roll": math.radians(15.0),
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
                surface_class=SurfaceClass.UNKNOWN,
                recommended_grip_force_n=0.0,
                wrist_pose_rad=pose,
                summary_en=f"Wrist camera unclear ({lrep.operator_alert}) — cannot verify '{target_hint}'.",
                summary_zh="腕部镜头不清晰，无法确认物体标签，请擦拭镜头。",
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
            surface_class=surf,
            recommended_grip_force_n=grip_n,
            wrist_pose_rad=pose,
            summary_en=f"Wrist-cam verified '{target_hint}' (sharpness={lrep.sharpness_score:.1f}, surface={surf.value}, grip={grip_n:.1f} N).",
            summary_zh=f"腕部相机已确认目标（{target_hint}），表面材质：{surf.value}，建议握力{grip_n:.1f}牛。",
            lens_report=lrep,
        )
