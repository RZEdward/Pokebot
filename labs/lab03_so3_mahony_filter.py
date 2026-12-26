"""Robotics 101 — Lab 03: SO(3) Quaternion Attitude Fusion & Wet-Tile FSR Slip Rejection.

Objective:
  1. Propagate a rotating rigid body on SO(3) via exact quaternion exponential integration
     (zero Euler gimbal lock).
  2. Run a Mahony-style complementary filter fusing noisy gyro + accelerometer gravity vector.
  3. Test Hitmonlee's real zero-qpos `ContactSwitchedStateEstimator` and observe wet-tile slip rejection.

Run:
    conda activate pokebot
    python labs/lab03_so3_mahony_filter.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from pokebot.control.state_estimator import ContactSwitchedStateEstimator


def quat_mul(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array([
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
    ], dtype=np.float64)


def quat_to_rotmat(q: np.ndarray) -> np.ndarray:
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)


def integrate_so3(q: np.ndarray, omega_rad_s: np.ndarray, dt: float) -> np.ndarray:
    """Exact Lie-group SO(3) exponential map update: q_{k+1} = q_k * exp(0.5 * omega * dt)."""
    theta = float(np.linalg.norm(omega_rad_s) * dt)
    if theta < 1e-12:
        dq = np.array([1.0, 0.5 * omega_rad_s[0] * dt, 0.5 * omega_rad_s[1] * dt, 0.5 * omega_rad_s[2] * dt])
    else:
        axis = omega_rad_s / np.linalg.norm(omega_rad_s)
        dq = np.array([math.cos(0.5 * theta), *(axis * math.sin(0.5 * theta))])
    qn = quat_mul(q, dq)
    return qn / np.linalg.norm(qn)


def run_lab() -> dict[str, float]:
    rng = np.random.default_rng(106)
    dt = 0.002  # 500 Hz IMU
    steps = 1500
    kp_mahony = 2.5
    ki_mahony = 0.45  # Integral bias rejection for gyro drift

    q_true = np.array([1.0, 0.0, 0.0, 0.0])
    q_est = np.array([math.cos(0.15), 0.0, math.sin(0.15), 0.0])  # Start with 17 deg pitch error!
    gyro_bias = np.array([0.02, -0.03, 0.01])
    bias_int = np.zeros(3, dtype=np.float64)

    errs_deg: list[float] = []
    for k in range(steps):
        t = k * dt
        omega_true = np.array([0.25 * math.sin(2.0 * t), 0.35 * math.cos(1.5 * t), 0.10])
        q_true = integrate_so3(q_true, omega_true, dt)

        # Simulated noisy IMU readings (no qpos oracle!)
        omega_meas = omega_true + gyro_bias + rng.normal(0.0, 0.015, size=3)
        R_true = quat_to_rotmat(q_true)
        g_body_meas = R_true.T @ np.array([0.0, 0.0, 1.0]) + rng.normal(0.0, 0.03, size=3)
        g_body_meas /= np.linalg.norm(g_body_meas)

        # Mahony PI SO(3) gravity correction: e = g_meas x g_est
        R_est = quat_to_rotmat(q_est)
        g_body_est = R_est.T @ np.array([0.0, 0.0, 1.0])
        e_rot = np.cross(g_body_meas, g_body_est)
        bias_int += ki_mahony * e_rot * dt
        q_est = integrate_so3(q_est, omega_meas + kp_mahony * e_rot + bias_int, dt)

        # Observable gravity-tilt error on SO(3) (pitch/roll angle between true & est world-Z)
        g_true_b = R_true.T @ np.array([0.0, 0.0, 1.0])
        g_est_b = quat_to_rotmat(q_est).T @ np.array([0.0, 0.0, 1.0])
        errs_deg.append(math.degrees(math.acos(float(np.clip(np.dot(g_true_b, g_est_b), -1.0, 1.0)))))

    init_err = errs_deg[0]
    final_err = float(np.mean(errs_deg[-100:]))
    print("=== LAB 03: SO(3) MAHONY ATTITUDE FUSION & WET-TILE SLIP REJECTION ===")
    print(f"  Initial Attitude Error:       {init_err:.2f} deg")
    print(f"  Converged Steady-State Error: {final_err:.2f} deg  (under gyro bias + noise)")

    # Objective 3: Test Hitmonlee's real zero-qpos ContactSwitchedStateEstimator on dry stance vs. wet-tile slip!
    est = ContactSwitchedStateEstimator()
    jnames = ContactSwitchedStateEstimator.LEG_JOINTS_L + ContactSwitchedStateEstimator.LEG_JOINTS_R
    q_stand = np.zeros(12, dtype=np.float64)
    qd_zero = np.zeros(12, dtype=np.float64)
    dry_state = est.update(
        dt_s=0.002,
        gyro_rad_s=(0.0, 0.0, 0.0),
        accel_m_s2=(0.0, 0.0, 9.81),
        joint_names=jnames,
        q_rad=q_stand,
        qd_rad_s=qd_zero,
        left_sole_n=(48.0, 48.0, 48.0, 48.0),
        right_sole_n=(48.0, 48.0, 48.0, 48.0),
    )
    # Inject wet-tile left-foot slip UNDER LOADED STANCE (140 N >= 120 N):
    # foot slides backward rapidly while still bearing weight -> FK velocity disagrees with IMU!
    qd_slip = np.zeros(12, dtype=np.float64)
    qd_slip[2] = 3.2   # left_hip_pitch sliding backward across wet tile
    qd_slip[3] = -1.2
    slip_detected = False
    max_slip_res = 0.0
    for _ in range(15):
        st = est.update(
            dt_s=0.002,
            gyro_rad_s=(0.0, 0.0, 0.0),
            accel_m_s2=(0.0, 0.0, 9.81),
            joint_names=jnames,
            q_rad=q_stand,
            qd_rad_s=qd_slip,
            left_sole_n=(35.0, 35.0, 35.0, 35.0),
            right_sole_n=(48.0, 48.0, 48.0, 48.0),
        )
        max_slip_res = max(max_slip_res, st.slip_residual_mps)
        slip_detected = slip_detected or st.wet_floor_slip_detected

    print(f"  Dry Standing Contact:         slip_detected = {dry_state.wet_floor_slip_detected} (residual = {dry_state.slip_residual_mps:.3f} m/s)")
    print(f"  Wet Bathroom Tile Slip Event: slip_detected = {slip_detected} (peak residual = {max_slip_res:.2f} m/s)")
    return {
        "init_err_deg": init_err,
        "final_err_deg": final_err,
        "wet_slip_detected": float(slip_detected),
        "max_slip_residual_mps": max_slip_res,
    }


if __name__ == "__main__":
    run_lab()
