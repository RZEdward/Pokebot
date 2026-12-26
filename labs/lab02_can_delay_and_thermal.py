"""Robotics 101 — Lab 02: CAN-FD Bus Latency Phase Margin & Motor I²t Thermal ODE.

Objective:
  1. Sweep CAN-FD bus delay (0 ms, 2 ms Hitmonlee real bus, 6 ms, 12 ms) on a 500 Hz
     PD joint loop and measure overshoot & instability.
  2. Compute regenerative braking energy (E = m*g*h) when Hitmonlee (38.92 kg) drops 0.40 m
     and verify why the 57 V OVP brake chopper is mandatory above the 54.6 V 13S4P pack.
  3. Step Hitmonlee's real `ThermalI2tTracker` from `pokebot.hal.sim_to_real` under sustained
     peak hip torque to observe copper winding heating & smooth thermal derating.

Run:
    conda activate pokebot
    python labs/lab02_can_delay_and_thermal.py
"""

from __future__ import annotations

import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from pokebot.hal.sim_to_real import CANLatencyBuffer, ThermalI2tTracker


def simulate_can_delay_step(delay_ms: float, *, kp: float = 280.0, kd: float = 5.2, i_eff: float = 0.055) -> dict[str, float]:
    dt = 0.002  # 500 Hz
    steps = 800
    d_steps = max(0, int(round(delay_ms / 2.0)))
    buf = CANLatencyBuffer(1, delay_steps=d_steps)
    q, qd = 0.0, 0.0
    max_q = 0.0
    for _ in range(steps):
        tau_cmd = np.array([np.clip(kp * (1.0 - q) - kd * qd, -120.0, 120.0)], dtype=np.float64)
        tau = float(buf.push_and_pop(tau_cmd)[0])
        qdd = (tau - 0.12 * qd) / i_eff
        qd += qdd * dt
        q += qd * dt
        max_q = max(max_q, abs(q))
    return {"delay_ms": delay_ms, "peak_q": max_q, "final_err": abs(1.0 - q), "stable": float(max_q < 1.55 and abs(1.0 - q) < 0.05)}


def run_lab() -> dict[str, float]:
    print("=== LAB 02: CAN-FD LATENCY & 48V THERMAL/REGEN PHYSICS ===")
    results = {}
    for d_ms in (0.0, 2.0, 6.0, 12.0):
        r = simulate_can_delay_step(d_ms)
        results[f"peak_q_{int(d_ms)}ms"] = r["peak_q"]
        results[f"stable_{int(d_ms)}ms"] = r["stable"]
        status = "STABLE" if r["stable"] else "UNSTABLE (PHASE COLLAPSE)"
        print(f"  Delay {d_ms:4.1f} ms -> peak q = {r['peak_q']:.3f} rad, err = {r['final_err']:.3f} [{status}]")

    # Regen drop energy (38.95 kg, 0.40 m) into 50% efficient regen path
    regen_j = 38.95 * 9.81 * 0.40 * 0.50
    ovp_chopper_w = 57.0 * 57.0 / 1.0  # 1.0 Ohm brake resistor at 57 V
    print(f"\nDrop Landing Regen Energy (50% mech->elec): {regen_j:.1f} J")
    print(f"57 V OVP Brake Chopper Dump Capacity:       {ovp_chopper_w:.0f} W  (dumps landing pulse in {1000 * regen_j / ovp_chopper_w:.1f} ms)")

    # Real Hitmonlee RS-04 hip ThermalI2tTracker (40 Nm cont, 120 Nm peak)
    therm = ThermalI2tTracker(
        continuous_torque_nm=np.array([40.0]),
        peak_torque_nm=np.array([120.0]),
        ambient_temp_c=30.0,  # Singapore tropical ambient!
    )
    for _ in range(4200):  # 8.4 s sustained 100 Nm heavy squat hold -> crosses derate threshold!
        applied = therm.apply(np.array([100.0]), dt=0.002)
    peak_temp = float(therm.winding_temperatures_c()[0])
    derate = float(therm.derate_factors()[0])
    print(f"RS-04 Hip after 8.4 s @ 100 Nm cmd (30 C SG ambient): Temp = {peak_temp:.1f} C, Applied = {float(applied[0]):.1f} Nm (derated!), Derate = {derate:.2f}")
    results["peak_temp_c"] = peak_temp
    results["applied_nm"] = float(applied[0])
    return results


if __name__ == "__main__":
    run_lab()
