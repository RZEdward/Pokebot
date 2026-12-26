"""500 Hz C1/C2 Minimum-Jerk Whole-Body Skill Transition Blender (`skill_blender.py`).

Smoothly blends between any two 34-DOF target poses (e.g. `stand -> guard -> crouch ->
battery_swap_park -> stand`) using a C1/C2 Hermite/quintic minimum-jerk trajectory
(preserving current velocity on mid-motion re-targets!), combined with attitude + 8-sole-FSR
CoP ZMP balance trim (purely from onboard sensors), strict mechanical soft-stop clamping
(never exceeding ±22° ankle stops!), and per-step joint-velocity slew limiting.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from pokebot.control.state_estimator import StateEstimate

# Default Hitmonlee V2 mechanical soft-stops (rad) matching `spec/motor_map.json` & MJCF
_DEFAULT_SOFT_LIMITS: dict[str, tuple[float, float]] = {
    "left_hip_yaw": (-0.436, 0.436),
    "right_hip_yaw": (-0.436, 0.436),
    "left_hip_roll": (-0.070, 0.419),
    "right_hip_roll": (-0.419, 0.070),
    "left_hip_pitch": (-1.658, 0.698),
    "right_hip_pitch": (-1.658, 0.698),
    "left_knee": (0.0, 1.920),
    "right_knee": (0.0, 1.920),
    "left_ankle_pitch": (-0.384, 0.384),
    "right_ankle_pitch": (-0.384, 0.384),
    "left_ankle_roll": (-0.244, 0.244),
    "right_ankle_roll": (-0.244, 0.244),
}


def quintic_smooth(u: float) -> float:
    x = max(0.0, min(1.0, float(u)))
    return x * x * x * (10.0 + x * (-15.0 + 6.0 * x))


def pose_library_34dof(joint_names: tuple[str, ...], neutral_q: np.ndarray) -> dict[str, np.ndarray]:
    """Canonical balance-safe 34-DOF target poses for smooth whole-body blending."""
    j = {n: i for i, n in enumerate(joint_names)}

    def _mk(overrides: dict[str, float]) -> np.ndarray:
        q = neutral_q.copy()
        for k, v in overrides.items():
            if k in j:
                q[j[k]] = float(v)
        return q

    stand = neutral_q.copy()
    guard = _mk(
        {
            "left_hip_pitch": math.radians(-26.0),
            "right_hip_pitch": math.radians(-26.0),
            "left_knee": math.radians(38.0),
            "right_knee": math.radians(38.0),
            "left_ankle_pitch": math.radians(-13.5),
            "right_ankle_pitch": math.radians(-13.5),
            "left_shoulder_pitch": math.radians(-58.0),
            "right_shoulder_pitch": math.radians(-58.0),
            "left_shoulder_roll": math.radians(14.0),
            "right_shoulder_roll": math.radians(-14.0),
            "left_elbow": math.radians(-92.0),
            "right_elbow": math.radians(-92.0),
            "left_digit1_prox": math.radians(78.0),
            "left_digit2_prox": math.radians(78.0),
            "left_digit3_prox": math.radians(78.0),
            "right_digit1_prox": math.radians(78.0),
            "right_digit2_prox": math.radians(78.0),
            "right_digit3_prox": math.radians(78.0),
        }
    )
    crouch = _mk(
        {
            "left_hip_pitch": math.radians(-46.0),
            "right_hip_pitch": math.radians(-46.0),
            "left_knee": math.radians(60.0),
            "right_knee": math.radians(60.0),
            "left_ankle_pitch": math.radians(-16.5),
            "right_ankle_pitch": math.radians(-16.5),
            "left_shoulder_pitch": math.radians(-42.0),
            "right_shoulder_pitch": math.radians(-42.0),
            "left_elbow": math.radians(-48.0),
            "right_elbow": math.radians(-48.0),
        }
    )
    battery_swap_park = _mk(
        {
            "left_hip_pitch": math.radians(-58.0),
            "right_hip_pitch": math.radians(-58.0),
            "left_knee": math.radians(76.0),
            "right_knee": math.radians(76.0),
            "left_ankle_pitch": math.radians(-18.0),
            "right_ankle_pitch": math.radians(-18.0),
            "left_shoulder_pitch": math.radians(-64.0),
            "right_shoulder_pitch": math.radians(-64.0),
            "left_elbow": math.radians(-52.0),
            "right_elbow": math.radians(-52.0),
        }
    )
    return {
        "stand": stand,
        "guard": guard,
        "crouch": crouch,
        "battery_swap_park": battery_swap_park,
    }


@dataclass
class BlendState:
    active_pose_name: str
    start_q: np.ndarray
    start_qd: np.ndarray
    target_q: np.ndarray
    elapsed_s: float
    duration_s: float
    last_cmd_q: np.ndarray
    last_cmd_qd: np.ndarray


class WholeBodySkillBlender:
    """Jerk-limited C1/C2 Hermite-quintic blender with soft-stop clamping & onboard balance trim."""

    def __init__(
        self,
        joint_names: tuple[str, ...],
        neutral_q: np.ndarray,
        *,
        max_joint_vel_rad_s: float = 2.8,
        joint_ranges: np.ndarray | None = None,
    ) -> None:
        self.joint_names = tuple(joint_names)
        self.jmap = {n: i for i, n in enumerate(self.joint_names)}
        self.neutral_q = neutral_q.copy()
        self.poses = pose_library_34dof(self.joint_names, self.neutral_q)
        self.max_joint_vel_rad_s = float(max_joint_vel_rad_s)
        if joint_ranges is not None:
            self._q_min = np.asarray(joint_ranges[:, 0], dtype=np.float64)
            self._q_max = np.asarray(joint_ranges[:, 1], dtype=np.float64)
        else:
            self._q_min = np.array([_DEFAULT_SOFT_LIMITS.get(n, (-3.14, 3.14))[0] for n in self.joint_names], dtype=np.float64)
            self._q_max = np.array([_DEFAULT_SOFT_LIMITS.get(n, (-3.14, 3.14))[1] for n in self.joint_names], dtype=np.float64)

        zeros = np.zeros_like(self.neutral_q)
        self._state = BlendState(
            active_pose_name="stand",
            start_q=self.neutral_q.copy(),
            start_qd=zeros.copy(),
            target_q=self.neutral_q.copy(),
            elapsed_s=1.0,
            duration_s=1.0,
            last_cmd_q=self.neutral_q.copy(),
            last_cmd_qd=zeros.copy(),
        )

    def start_transition(self, target_pose_name: str, *, duration_s: float = 0.85, current_q: np.ndarray | None = None) -> None:
        tgt = self.poses[target_pose_name]
        start = self._state.last_cmd_q.copy() if current_q is None else current_q.copy()
        start_qd = self._state.last_cmd_qd.copy() if current_q is None else np.zeros_like(start)
        self._state = BlendState(
            active_pose_name=target_pose_name,
            start_q=start,
            start_qd=start_qd,
            target_q=tgt.copy(),
            elapsed_s=0.0,
            duration_s=max(0.15, float(duration_s)),
            last_cmd_q=start.copy(),
            last_cmd_qd=start_qd.copy(),
        )

    def is_settled(self) -> bool:
        return self._state.elapsed_s >= self._state.duration_s

    def step(
        self,
        dt_s: float,
        *,
        est: StateEstimate | None = None,
        gyro_rad_s: tuple[float, float, float] = (0.0, 0.0, 0.0),
        left_sole_n: tuple[float, float, float, float] | None = None,
        right_sole_n: tuple[float, float, float, float] | None = None,
    ) -> np.ndarray:
        dt = max(1e-4, float(dt_s))
        self._state.elapsed_s += dt
        T = self._state.duration_s
        s = max(0.0, min(1.0, self._state.elapsed_s / T))
        # C1/C2 quintic Hermite blend honoring initial velocity `start_qd` smoothly down to 0 at s=1
        s2, s3, s4, s5 = s * s, s * s * s, s * s * s * s, s * s * s * s * s
        h_pos = 10.0 * s3 - 15.0 * s4 + 6.0 * s5
        h_vel = s - 6.0 * s3 + 8.0 * s4 - 3.0 * s5
        q_raw = self._state.start_q + h_pos * (self._state.target_q - self._state.start_q) + (h_vel * T) * self._state.start_qd

        # Attitude + 8-Sole-FSR CoP ZMP ankle/hip balance overlay purely from onboard sensors!
        cop_x = 0.0
        if left_sole_n is not None and right_sole_n is not None:
            toe = float(left_sole_n[0] + left_sole_n[1] + right_sole_n[0] + right_sole_n[1])
            heel = float(left_sole_n[2] + left_sole_n[3] + right_sole_n[2] + right_sole_n[3])
            tot = toe + heel
            if tot > 20.0:
                cop_x = (toe - heel) / tot

        if est is not None:
            dp = float(
                np.clip(
                    +0.75 * est.pitch_rad
                    + 0.14 * float(gyro_rad_s[1])
                    + 0.16 * float(est.vel_body_mps[0])
                    + 0.10 * cop_x,
                    -0.22,
                    0.22,
                )
            )
            dr = float(np.clip(-0.55 * est.roll_rad - 0.10 * float(gyro_rad_s[0]), -0.16, 0.16))
            for side in ("left", "right"):
                q_raw[self.jmap[f"{side}_ankle_pitch"]] += dp
                q_raw[self.jmap[f"{side}_hip_pitch"]] += 0.35 * dp
                q_raw[self.jmap[f"{side}_ankle_roll"]] += dr

        # Strictly clamp AFTER balance overlay so ankle pushrods never exceed ±22° mechanical stop!
        q_raw = np.clip(q_raw, self._q_min, self._q_max)

        # Jerk/velocity slew limiter to guarantee smooth torque transitions on physical RobStride drives
        max_dq = self.max_joint_vel_rad_s * dt
        q_safe = self._state.last_cmd_q + np.clip(q_raw - self._state.last_cmd_q, -max_dq, max_dq)
        q_safe = np.clip(q_safe, self._q_min, self._q_max)
        self._state.last_cmd_qd = (q_safe - self._state.last_cmd_q) / dt
        self._state.last_cmd_q = q_safe.copy()
        return q_safe
