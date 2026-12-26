"""Robotics 101 — Lab 01: Closed-Chain Parallel Ankle Pushrod Jacobian (Hitmonlee V2).

Objective:
  1. Construct Hitmonlee's 2x2 parallel ankle Jacobian J_a mapping ankle [pitch, roll]
     rates to twin rear 7075-T6 pushrod displacements [dz_L, dz_R].
  2. Solve static torque-to-rod-force mapping:  tau_ankle = J_a^T * f_rods.
  3. Compute peak pushrod axial load during a 38.92 kg, 0.40 m drop landing (4g peak)
     and verify buckling / yield safety factor (SF >= 2.0) on the 10 mm 7075-T6 rods.

Run:
    conda activate pokebot
    python labs/lab01_ankle_pushrod_jacobian.py
"""

from __future__ import annotations

import math
import numpy as np

# Real Hitmonlee V2 physical parameters
MASS_KG = 38.92
G = 9.81
ANKLE_PITCH_OFFSET_M = 0.046   # 46 mm rear heel lever arm (r_p)
ANKLE_ROLL_HALF_SPAN_M = 0.028 # 28 mm lateral half-span (r_r)
ROD_DIAMETER_M = 0.010         # 10 mm 7075-T6 solid rod
ROD_LENGTH_M = 0.320           # 320 mm shank-to-heel pushrod span (pinned-pinned, K = 1.0)
AL7075_YIELD_PA = 503e6        # 503 MPa yield strength
AL7075_MODULUS_PA = 71.7e9     # 71.7 GPa Young's modulus


def ankle_jacobian(r_p: float = ANKLE_PITCH_OFFSET_M, r_r: float = ANKLE_ROLL_HALF_SPAN_M) -> np.ndarray:
    """Return J_a where [dz_L, dz_R]^T = J_a @ [d_pitch, d_roll]^T."""
    return np.array(
        [
            [r_p, r_r],
            [r_p, -r_r],
        ],
        dtype=np.float64,
    )


def solve_rod_forces(tau_pitch_nm: float, tau_roll_nm: float) -> np.ndarray:
    """Solve tau_ankle = J_a^T @ f_rods for twin pushrod forces [f_L, f_R] in Newtons."""
    J_a = ankle_jacobian()
    tau = np.array([tau_pitch_nm, tau_roll_nm], dtype=np.float64)
    return np.linalg.solve(J_a.T, tau)


def run_lab() -> dict[str, float]:
    # 1. Pure pitch torque (common-mode push: f_L == f_R)
    f_pitch = solve_rod_forces(tau_pitch_nm=50.0, tau_roll_nm=0.0)
    # 2. Pure roll torque (differential push: f_L == -f_R)
    f_roll = solve_rod_forces(tau_pitch_nm=0.0, tau_roll_nm=25.0)
    # 3. 4g single-foot drop landing with 0.09 m center-of-pressure pitch offset + 0.03 m roll offset
    f_peak_grf = 4.0 * MASS_KG * G * 0.5  # per leg at 4g symmetric impact
    tau_land_p = f_peak_grf * 0.09
    tau_land_r = f_peak_grf * 0.03
    f_land = solve_rod_forces(tau_land_p, tau_land_r)
    max_rod_n = float(np.max(np.abs(f_land)))

    rod_area_m2 = math.pi * (0.5 * ROD_DIAMETER_M) ** 2
    axial_stress_mpa = (max_rod_n / rod_area_m2) / 1e6
    sf_yield = (AL7075_YIELD_PA / 1e6) / axial_stress_mpa

    # 4. Euler critical buckling load (pinned-pinned spherical rod ends: K = 1.0)
    rod_inertia_m4 = math.pi * (ROD_DIAMETER_M ** 4) / 64.0
    p_cr_euler_n = (math.pi ** 2) * AL7075_MODULUS_PA * rod_inertia_m4 / (ROD_LENGTH_M ** 2)
    sf_buckling = p_cr_euler_n / max_rod_n

    print("=== LAB 01: HITMONLEE PARALLEL ANKLE PUSHROD JACOBIAN ===")
    print(f"Pure Pitch (50 Nm):     f_L = {f_pitch[0]:+7.1f} N,  f_R = {f_pitch[1]:+7.1f} N  (common-mode)")
    print(f"Pure Roll  (25 Nm):     f_L = {f_roll[0]:+7.1f} N,  f_R = {f_roll[1]:+7.1f} N  (differential)")
    print(f"4g Landing ({tau_land_p:.1f} Nm P, {tau_land_r:.1f} Nm R):")
    print(f"  Peak Rod Force          = {max_rod_n:.1f} N")
    print(f"  7075-T6 Axial Stress    = {axial_stress_mpa:.1f} MPa  (Yield = 503 MPa -> SF_yield = {sf_yield:.1f}x)")
    print(f"  Euler Buckling Load Pcr = {p_cr_euler_n:.1f} N  (L = 320 mm -> SF_buckling = {sf_buckling:.2f}x {'PASS' if sf_buckling >= 2.0 else 'FAIL'})")

    return {
        "max_rod_n": max_rod_n,
        "axial_stress_mpa": axial_stress_mpa,
        "sf_yield": sf_yield,
        "p_cr_euler_n": p_cr_euler_n,
        "sf_buckling": sf_buckling,
    }


if __name__ == "__main__":
    run_lab()
