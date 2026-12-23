# Rule 02 — Engineering Rigor, Real Buildability & Safety Locks

**Applies to:** All specs, CAD, FEA, BOM accounting, simulation, and RL training work.

## 1. Fail-Closed Training Authority
- `training_authority` MUST remain **`false`** in every new/unapproved embodiment manifest and sim bundle.
- `robot_twin.training_gate` MUST remain strictly **fail-closed** (missing, `None`, or `false` always blocks training).
- **NEVER** launch RL training until the user explicitly approves the complete visual & engineering review package.

## 2. Real Physical Build Standards (Principled, Adaptable Across All 151 Morphologies)
- Every embodiment maintains synced specs in `embodiments/<robot_id>/spec/` (`kinematics`, `actuators`, `power_thermal_comms`, `materials`, `bom_cost_mass`, `risk_register`).
- **Mass & Cost Parity:** Keep simulated mass tightly reconciled with supplier-backed BOM mass (target `±2%` once detailed); every part routes to a real shippable supplier & manufacturing process (CNC `.step`, MJF/SLA `.stl`/`.3mf`, SLS TPU, or COTS SKU).
- **Structural, Safety & Control Invariants:**
  - Structural load paths sized with healthy safety factor for the robot's weight class (e.g., `4g` impact `SF >= 2.0` and lifting point `>= 5.0` on full-size bipeds).
  - Active self-collision enabled across the full ROM (`0` unexpected self-collisions across standard poses).
  - Positive electrical OVP headroom above max pack voltage + hardware regen protection sized to the robot's bus voltage (e.g., 13S 54.6 V on 60 V drivers + 57 V brake chopper for 48 V humanoids) and explicit thermal dissipation paths.
  - Sim-to-real RL separates hardware-deployable actor observations (no privileged oracle height/gravity) from privileged critic states, modeling realistic actuator delay, thermal limits, sensor noise, and joint imperfections.

## 3. Workspace & Environment Safety
- **Zero `tmp/` dependencies** in any active `embodiments/` or `src/` file.
- **NEVER** kill or touch the user's open desktop GUI apps (e.g., FreeCAD GUI).
- **NEVER** run destructive git resets/deletions; move superseded files safely into `_archive/`.
- Monitor weekly quota during long autonomous sprints and stop safely before dropping below `2%` remaining.
