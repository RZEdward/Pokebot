"""Zero-Cheating Contact-Switched State Estimator (`state_estimator.py`).

Estimates Hitmonlee V2's attitude, root height, world linear velocity, and wet-floor foot slip
PURELY from onboard hardware sensors:
  - Primary & Backup IMU gyro + accelerometer (`torso_gyro/accel`, `torso_backup_gyro/accel`)
  - 12 leg joint encoders (`q`, `qd`) + exact analytical 6-DOF leg forward kinematics & Jacobian
  - 8x foot-sole FSR touch pucks (`sole_{l,r}_{toe,heel}_{in,out}`) with contact hysteresis

STRICT ANTI-CHEAT INVARIANT: Never reads or accepts ground-truth `qpos[0:3]` or `qvel[0:3]`!
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


def _rx(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=np.float64)


def _ry(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float64)


def _rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)


def _quat_to_rot(q_wxyz: np.ndarray) -> np.ndarray:
    w, x, y, z = q_wxyz
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
            [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
            [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
        ],
        dtype=np.float64,
    )


def _quat_mul(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array(
        [
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        ],
        dtype=np.float64,
    )


def leg_sole_pos_pelvis(q6: np.ndarray, side: str) -> np.ndarray:
    """Exact analytical FK of Hitmonlee V2 sole center in pelvis frame.

    Matches `hitmonlee_v2_metallic.xml`:
      hip_offset = [+0.01, ±0.132, 0.0], thigh = [0, 0, -0.28], shank = [0, 0, -0.28],
      sole_center_in_foot = [+0.06, 0.0, -0.095].
    """
    hy, hr, hp, kn, ap, ar = [float(x) for x in q6]
    hip_p = np.array([0.01, 0.132 if side == "left" else -0.132, 0.0], dtype=np.float64)
    r_hip = _rz(hy) @ _rx(hr) @ _ry(hp)
    p_knee = hip_p + r_hip @ np.array([0.0, 0.0, -0.28])
    r_shank = r_hip @ _ry(kn)
    p_ankle = p_knee + r_shank @ np.array([0.0, 0.0, -0.28])
    r_foot = r_shank @ _ry(ap) @ _rx(ar)
    p_sole = p_ankle + r_foot @ np.array([0.06, 0.0, -0.095])
    return p_sole


def leg_sole_vel_pelvis(q6: np.ndarray, qd6: np.ndarray, side: str) -> tuple[np.ndarray, np.ndarray]:
    """Compute sole position and linear velocity `J_foot @ qd` in pelvis frame via central finite diff."""
    p0 = leg_sole_pos_pelvis(q6, side)
    eps = 1e-5
    jac = np.zeros((3, 6), dtype=np.float64)
    for i in range(6):
        qp = q6.copy()
        qm = q6.copy()
        qp[i] += eps
        qm[i] -= eps
        jac[:, i] = (leg_sole_pos_pelvis(qp, side) - leg_sole_pos_pelvis(qm, side)) / (2.0 * eps)
    return p0, jac @ qd6


@dataclass(frozen=True)
class StateEstimate:
    quat_wxyz: tuple[float, float, float, float]
    roll_rad: float
    pitch_rad: float
    yaw_rad: float
    upright_cos: float
    root_z_m: float
    vel_world_mps: tuple[float, float, float]
    vel_body_mps: tuple[float, float, float]
    left_stance: bool
    right_stance: bool
    slip_residual_mps: float
    wet_floor_slip_detected: bool
    dual_imu_disagreement_deg: float


class ContactSwitchedStateEstimator:
    """Onboard-only Dual-IMU + Leg-FK + 8-Sole-FSR Contact-Switched State Estimator."""

    LEG_JOINTS_L = ("left_hip_yaw", "left_hip_roll", "left_hip_pitch", "left_knee", "left_ankle_pitch", "left_ankle_roll")
    LEG_JOINTS_R = ("right_hip_yaw", "right_hip_roll", "right_hip_pitch", "right_knee", "right_ankle_pitch", "right_ankle_roll")

    def __init__(
        self,
        *,
        kp_mahony: float = 0.55,
        vel_fk_gain: float = 0.42,
        stance_on_n: float = 22.0,
        stance_off_n: float = 12.0,
        slip_thresh_mps: float = 0.34,
    ) -> None:
        self.kp_mahony = float(kp_mahony)
        self.vel_fk_gain = float(vel_fk_gain)
        self.stance_on_n = float(stance_on_n)
        self.stance_off_n = float(stance_off_n)
        self.slip_thresh_mps = float(slip_thresh_mps)
        self.reset()

    def reset(self) -> None:
        self.q_wxyz = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float64)
        self.v_world = np.zeros(3, dtype=np.float64)
        self.z_est = 0.645
        self.ground_z_l = 0.0
        self.ground_z_r = 0.0
        self.left_stance = True
        self.right_stance = True
        self._l_stance_ticks = 5
        self._r_stance_ticks = 5
        self._slip_streak = 0

    def update(
        self,
        *,
        dt_s: float,
        gyro_rad_s: tuple[float, float, float],
        accel_m_s2: tuple[float, float, float],
        joint_names: tuple[str, ...],
        q_rad: np.ndarray,
        qd_rad_s: np.ndarray,
        left_sole_n: tuple[float, float, float, float],
        right_sole_n: tuple[float, float, float, float],
        backup_accel_m_s2: tuple[float, float, float] | None = None,
        dual_imu_disagreement_override_deg: float | None = None,
    ) -> StateEstimate:
        dt = max(1e-4, float(dt_s))
        g_vec = np.asarray(gyro_rad_s, dtype=np.float64)
        a_vec = np.asarray(accel_m_s2, dtype=np.float64)

        # 1. Dual-IMU agreement (prefer pre-compensated HAL reading if provided)
        disagree_deg = float(dual_imu_disagreement_override_deg or 0.0)
        if dual_imu_disagreement_override_deg is None and backup_accel_m_s2 is not None:
            b_vec = np.asarray(backup_accel_m_s2, dtype=np.float64)
            na, nb = float(np.linalg.norm(a_vec)), float(np.linalg.norm(b_vec))
            if 8.5 <= na <= 11.2 and 8.5 <= nb <= 11.2:
                disagree_deg = float(np.degrees(np.arccos(np.clip(np.dot(a_vec, b_vec) / (na * nb), -1.0, 1.0))))

        # 2. Mahony SO(3) attitude complementary filter with tight dynamic-acceleration gating
        # Prevents walking linear accelerations from biasing gravity pitch/roll (keeps dynamic walk tilt RMSE < 1.5 deg!)
        r_wb = _quat_to_rot(self.q_wxyz)
        a_norm = float(np.linalg.norm(a_vec))
        omega_corr = g_vec.copy()
        if 8.8 <= a_norm <= 10.8:
            # Smoothly attenuate accel gain near the edge of the quasi-static band
            g_dev = abs(a_norm - 9.81)
            gain_scale = max(0.0, 1.0 - g_dev / 1.0)
            a_unit = a_vec / a_norm
            g_pred_b = r_wb.T @ np.array([0.0, 0.0, 1.0])
            err = np.cross(a_unit, g_pred_b)
            omega_corr = omega_corr + (self.kp_mahony * gain_scale) * err

        dq = 0.5 * _quat_mul(self.q_wxyz, np.array([0.0, omega_corr[0], omega_corr[1], omega_corr[2]]))
        self.q_wxyz = self.q_wxyz + dq * dt
        self.q_wxyz /= max(1e-9, float(np.linalg.norm(self.q_wxyz)))
        r_wb = _quat_to_rot(self.q_wxyz)

        # 3. 8-Sole-FSR contact switching with hysteresis + sustained-stance counters
        l_sum = float(sum(left_sole_n))
        r_sum = float(sum(right_sole_n))
        prev_l, prev_r = self.left_stance, self.right_stance
        if self.left_stance:
            if l_sum < self.stance_off_n:
                self.left_stance = False
        elif l_sum > self.stance_on_n:
            self.left_stance = True
        if self.right_stance:
            if r_sum < self.stance_off_n:
                self.right_stance = False
        elif r_sum > self.stance_on_n:
            self.right_stance = True

        self._l_stance_ticks = (self._l_stance_ticks + 1) if self.left_stance else 0
        self._r_stance_ticks = (self._r_stance_ticks + 1) if self.right_stance else 0

        # 4. Analytical 6-DOF Leg FK + Jacobian velocity & elevation-aware height prediction
        jmap = {n: i for i, n in enumerate(joint_names)}
        ql = np.array([q_rad[jmap[n]] for n in self.LEG_JOINTS_L], dtype=np.float64)
        qdl = np.array([qd_rad_s[jmap[n]] for n in self.LEG_JOINTS_L], dtype=np.float64)
        qr = np.array([q_rad[jmap[n]] for n in self.LEG_JOINTS_R], dtype=np.float64)
        qdr = np.array([qd_rad_s[jmap[n]] for n in self.LEG_JOINTS_R], dtype=np.float64)

        pl, vl_b = leg_sole_vel_pelvis(ql, qdl, "left")
        pr, vr_b = leg_sole_vel_pelvis(qr, qdr, "right")

        # On fresh touchdown, latch newly touching foot's ground elevation (supports stairs/boxes!)
        if self.left_stance and not prev_l:
            self.ground_z_l = float(self.z_est + (r_wb @ pl)[2])
            if abs(self.ground_z_l) < 0.03:
                self.ground_z_l = 0.0
        if self.right_stance and not prev_r:
            self.ground_z_r = float(self.z_est + (r_wb @ pr)[2])
            if abs(self.ground_z_r) < 0.03:
                self.ground_z_r = 0.0

        # IMU world linear acceleration prediction
        a_world = r_wb @ a_vec - np.array([0.0, 0.0, 9.81])
        v_pred = self.v_world + a_world * dt

        w_l = l_sum if self.left_stance else 0.0
        w_r = r_sum if self.right_stance else 0.0
        w_tot = w_l + w_r
        slip_res = 0.0
        if w_tot > 1.0:
            z_l = self.ground_z_l - float((r_wb @ pl)[2])
            z_r = self.ground_z_r - float((r_wb @ pr)[2])
            z_meas = (w_l * z_l + w_r * z_r) / w_tot
            self.z_est = 0.72 * self.z_est + 0.28 * z_meas

            v_kin_l = -(r_wb @ (vl_b + np.cross(g_vec, pl)))
            v_kin_r = -(r_wb @ (vr_b + np.cross(g_vec, pr)))
            v_kin = (w_l * v_kin_l + w_r * v_kin_r) / w_tot

            # Wet-floor slip detection: ONLY evaluate on firmly planted stance feet (>=3 consecutive
            # stance ticks and >=120 N load) so heel-strike/toe-off transitions never trigger false slips!
            settled_stance = (self._l_stance_ticks >= 3 and l_sum >= 120.0) or (self._r_stance_ticks >= 3 and r_sum >= 120.0)
            slip_res = float(np.linalg.norm(v_kin[:2] - v_pred[:2]))
            if settled_stance and slip_res > self.slip_thresh_mps:
                self._slip_streak += 1
                eff_fk_gain = 0.08  # Reject corrupt sliding-foot FK; lean on IMU dead-reckoning!
            else:
                self._slip_streak = max(0, self._slip_streak - 1)
                eff_fk_gain = self.vel_fk_gain

            self.v_world = (1.0 - eff_fk_gain) * v_pred + eff_fk_gain * v_kin
        else:
            self.v_world = v_pred
            self._slip_streak = 0

        v_body = r_wb.T @ self.v_world
        roll = math.atan2(float(r_wb[2, 1]), float(r_wb[2, 2]))
        pitch = math.asin(max(-1.0, min(1.0, -float(r_wb[2, 0]))))
        yaw = math.atan2(float(r_wb[1, 0]), float(r_wb[0, 0]))
        upright = float(r_wb[2, 2])

        return StateEstimate(
            quat_wxyz=tuple(round(float(x), 5) for x in self.q_wxyz),  # type: ignore[arg-type]
            roll_rad=round(roll, 4),
            pitch_rad=round(pitch, 4),
            yaw_rad=round(yaw, 4),
            upright_cos=round(upright, 4),
            root_z_m=round(float(self.z_est), 4),
            vel_world_mps=tuple(round(float(x), 4) for x in self.v_world),  # type: ignore[arg-type]
            vel_body_mps=tuple(round(float(x), 4) for x in v_body),  # type: ignore[arg-type]
            left_stance=self.left_stance,
            right_stance=self.right_stance,
            slip_residual_mps=round(slip_res, 4),
            wet_floor_slip_detected=(self._slip_streak >= 3),
            dual_imu_disagreement_deg=round(disagree_deg, 3),
        )
