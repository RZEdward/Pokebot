# Pokebot Full Project Audit & V2 Real-Build Master Blueprint

**Date:** 2026-12-23  
**Purpose:** Brutally honest first-principles audit of all mechanical, electrical, thermal, CAD, simulation, RL, and QA work completed to date — followed by a clean, real-build-ready V2 master plan, agent workflow, and QA/reporting architecture.

---

## 1. Executive Summary — What Happened & Why Pausing Now Was Crucial

Both Codex's V1 workflow and our initial V5/V6 pass suffered from the same structural trap: **treating static CAD packaging and visual matching as if they equal a buildable robot**, while neglecting dynamic motion, actuators, power, thermals, wiring, structural loads, and simulation fidelity.

Meanwhile, the repo accumulated **750+ one-off scripts (>104,000 LOC)**, **26.92 GB of uncommitted artifacts** (`tmp/` holding "authoritative" CAD), and **568 dirty git entries** — yet **0/12 readiness gates** passed and **zero RL policies** were ever trained on an engineered torque-motor model.

The good news: **core engineering infrastructure is solid** (content-addressed model bundler, closed-chain ankle math, BOM/inertia reconciler, Python `OCP` BRep kernel, Three.js PBR studio), and pivoting to the **V2 Metallic Mechanical-Joint architecture** directly solves several of V1's worst physical bottlenecks (joint clearance, heat sinking via exposed anodized aluminum joint drums, and serviceable modular armor).

---

## 2. Brutally Honest Keep-vs-Fix Audit

### A. What Is Solid & Reusable (Keep)
1. **Engineering & Verification Core (`src/robot_twin/engineering/`):**
   - Fail-closed SHA-256 MJCF bundler (`model_bundle.py`, `package_model.py`, 333 lines of tests).
   - Exact closed-chain ankle crank/rod kinematics & Jacobian (`rod_linkage.py`).
   - Exact 3D Parallel-Axis-Theorem BOM-to-MuJoCo inertia reconciler (`reconcile_candidate_bill_of_materials.py`), strict JSON/artifact loader (`artifacts.py`), evidence freezer (`evidence_snapshot.py`), and `model_validation.py`.
2. **Proven Mechanical Concepts:**
   - Separate metal structural frame vs. non-structural exterior armor shells.
   - R4 knee bearing-separation cassette concept & twin-pushrod parallel ankle topology (needs stronger pins & expanded ROM).
   - `XC330-T288-T` hand grasp sizing + `100 N` mechanical extension stops (`hand-grasp-bracing-v2`).
   - Optical ray-tracing methodology for behind-visor cameras.
3. **V2 Toolchain (`tools/v2_metallic/`):**
   - Python `OCP` (OpenCASCADE BRep) running natively in `.venv` (<1 s per solid → `.step` + analytical-normal `.obj` + exact `BRepGProp` mass/inertia) + local Chrome / Three.js `0.180.0` PBR Studio + automated magenta hardware-leak & X-ray checks.

### B. Critical Hardware & Physical-Reality Defects (Must Fix Before V2 CAD Freeze)
1. **Actuator Identity & Torque-Speed Corruption:**
   - CAD inventory used `12× AK80-64` (`0.85 kg`, 64:1, `2.41 rad/s` slow, `4.7 Nm` non-backdrivable → shatters gears on fall impact), while V5/V2 BOM ledgers mixed `AK80-9` (`0.485 kg`, real spec only `9 Nm` rated / `18 Nm` peak — cannot lift a 37 kg crouch needing `60–110 Nm`!) with `AK80-64` torque numbers, and capped shoulders at `8 Nm` (less than static arm + 350 g cup gravity torque!).
   - *Fix:* Run dynamic inverse-dynamics torque-speed-thermal sizing first and standardize on **true QDD (12:1–25:1, backdrivable, 48 V) actuators**.
2. **Crippling Joint ROM & Missing DOFs:**
   - Hip yaw `±8°` (needs `>= ±25°`), hip roll `-6°..+14°` (already hits `-6°` during slow walking! needs `>= -20°..+25°`), hip pitch `-85°..+35°` (needs `>= -115°..+35°`), knee cover/rear-web clash at `85°/129°` (needs `>= 0..130°`), ankle XML claims `±30°` while pushrod rod-ends bind at `±20°` (`18.9°/23°`), and **shoulders lack roll (only 2 DOF)** so the robot cannot lift its arms laterally to balance or brace!
3. **Unbuildable Power, Regen & Thermal Architecture:**
   - 3 incompatible voltage domains (`48 V` legs, `24 V` arms, `11.1 V` hands + `5–19 V` compute) with zero DC-DC, regen clamp, BMS, precharge, fuses, or E-stop.
   - `12S2P` (`50.4 V`, `388.8 Wh`) leaves only `1.6 V` margin below CubeMars's `52 V` ceiling (guaranteed overvoltage fault on landing regen) and is undersized in energy & peak current.
   - All motors sealed inside insulating PA12 (`0.23 W/m·K`) with zero leg cooling and no intake/exhaust airflow ducts. *(V2 Metallic's exposed anodized aluminum joint drums solve a huge fraction of this naturally!)*
4. **Zero Cable Routing Across Moving Joints & Vision Blind Spot:**
   - Zero power/CAN/sensor cables modeled across any of the 20+ moving joints; camera FFC (`272.4 mm`) exceeds the `200 mm` supplied ribbon and overlaps its mount; eye cameras alone have a **`3.30 m` blind spot in front of the feet**; mics sit `42 mm` from speakers + twin 40 mm fans inside a resonant shell.
5. **Unmanufacturable Clearances, Zero FEA & Unreconciled Cost:**
   - Surviving defects: `0.04 mm` wrist cuff wall, `0.076 mm` forearm harness gap (vs. `±0.3 mm` PA12 tolerance), `0.18 mm` shoulder gap, `1.0 mm` screw engagement, `168–265 MPa` ankle clevis pin bending at static load, zero FEA on primary frames/shafts/bolts.
   - `cost-estimate-v1.json` (`$24.7k`) priced only 6 leg motors instead of 12, omitted 8 hand servos, and severely underpriced precision THK/JTEKT bearings & 5-axis CNC (true unsimplified BOM is closer to `$35k–$45k`).

### C. Critical Software, Simulation & RL Defects (Must Fix Before Training)
1. **Walk-Killer Bug (`src/robot_twin/env.py:331–336`):** Terminates episode as "fallen" when `|x| > 0.8 m` or `|y| > 0.8 m` — making `2–3 m` walking impossible.
2. **Disabled Self-Collision (`contype="2" conaffinity="1"`):** Limbs can pass straight through each other during RL.
3. **Broken Training Plumbing:** Randomization disabled when `torque_position_control` is active (`env.py:249`); hardcoded 28-DOF joint names in `locomotion.py`; `locomotion_env` ignores `root_height_offset_m` and `model_bundle`; `training_gate.py` passes silently if key is omitted; policy sees privileged noiseless `root_height` and `model.opt.gravity` oracle; 1-env CPU `DummyVecEnv` is 100× too slow; near-zero unit tests on `env.py`/`locomotion_env.py`/`train.py`.
4. **Sim-to-Real Physics Gaps:** Zero actuator latency (2–10 ms CAN), zero `I²t` thermal/continuous-duty limiter, zero backlash/reflected inertia/cable drag, zero IMU/encoder noise.

---

## 3. Clean-Slate V2 Master Plan (Real-Build Sequence)

We work in **strict real-robotics engineering order** — locking physics, actuators, ROM, power, thermals, and wiring BEFORE freezing CAD or running RL:

| Stage | Goal | Key Deliverables | Hard Exit Gate |
|---|---|---|---|
| **Stage 0 — Clean House & QA Spine** | Stop the sprawl; establish one clean source-of-truth layout, Git discipline, and automated QA runner. | Freeze/ignore legacy V1 `tools/cad`, `tools/experiments`, `tmp/`; create `embodiments/106_hitmonlee/{spec,build,reports}`; build `python -m robot_twin.qa` emitting concise `qa-summary.json` (no 185 KB prose files). | Clean git milestone commit; zero authoritative paths inside `tmp/`; QA CLI runs cleanly. |
| **Stage 1 — Physics-First System Sizing (BEFORE CAD)** | Size the real robot across **all real states & actions** (standing, deep crouch, 0.5 m/s walk, 15 N·s push, get-up, balance kick). | Dynamic inverse-dynamics torque/speed/thermal study → lock final **DOF & ROM table** (expanded hips, 3-DOF shoulders, ±30° ankles, optional waist yaw), **unified 48 V QDD actuator family**, **power/BMS/regen/E-stop/voltage-rail architecture**, **thermal/ventilation plan**, **compute/CAN-FD & near-foot vision sensor**, and **realistic BOM cost model**. | Signed-off `spec/{kinematics,actuators,power_thermal,sensors,materials,cost}.json` with positive torque, thermal, voltage, and budget margins. |
| **Stage 2 — Single-Source Parametric Metallic CAD (`OCP`) & Visual Gate** | Design the **Singapore sofa metallic V2** directly around Stage 1's real actuators, cables, heat sinks, and DFM rules (`>= 2.0 mm` clearances & walls, real bolts/bearings, FEA load-path checks). | Single `OCP` BRep compiler (`python -m robot_twin.build`) → `.step`, analytical-normal `.obj`, convex collision hulls, exact `BRepGProp` mass/inertia, cable flex-loop corridors, static + `3–5 g` load-path FEA report, and 3-sheet PBR Studio + Zoomed Joint + X-Ray renders. | **Human Review Gate 1:** Zero interference, DFM pass, `0.000%` leak, all 6 joint close-ups & X-ray fit approved by Ross. |
| **Stage 3 — Hardened Sim-to-Real Digital Twin & Native FreeCAD Freeze** | Fix every `robot_twin` bug, add sim-to-real dynamics, freeze editable FreeCAD `.FCStd`, and verify Isaac Sim RTX import. | Fix `env.py`/`locomotion_env.py`/`model_validation.py`/`training_gate.py`; enable self-collision; add toggleable actuator delay, `I²t` thermal tracker, IMU/encoder noise, backlash/drag randomization, asymmetric critic, vectorized `SubprocVecEnv`, and full `pytest` suite; compile verified `model_bundle` + FreeCAD `.FCStd` + Isaac RTX handoff. | **Human Review Gate 2:** All unit + QA gates green, BOM/inertia exact (`< 1e-6`), Isaac RTX receipt verified → Ross signs off `training_authority: true`. |
| **Stage 4 — Learned Motion & Sim-to-Real Stress Audit** | Prove dynamic locomotion & recovery on the real frozen V2 embodiment under realistic noise, latency, and thermal limits. | 5-seed standing (`>= 20 s`), `5–15 N·s` lateral & fore-aft push boundary curve, controlled walking (`>= 0.25–0.4+ m/s` over `>= 2–3 m`), crouch/recovery — with full torque, `I²t` thermal, slip, and failure-mode telemetry + MP4 videos. | **Human Review Gate 3:** Verified motion report + clean pre-fabrication readiness checklist. |
| **Stage 5 — Physical Bench Qualification & Build** | De-risk hardware before full purchase. | Single-joint dyno + thermal + backlash bench test; supplier PA12 2K bronze / gunmetal anodize / TPU bellows / silicone grip coupons; 1-leg rig → full robot assembly. | Bench-qualified hardware BOM ready for production order. |

---

## 4. Reporting & QA Architecture (Simple, High-Trust, Agent-Proof)

- **Zero 185 KB prose walls:** Every stage outputs ONE concise machine-readable `reports/stage-N-qa.json` + ONE clean visual review page (`docs/design/v2-metallic/review.html`, max 3–5 clear images/tables per gate).
- **Single QA Command (`python -m robot_twin.qa embodiments/106_hitmonlee`):** Runs `pytest`, BRep validity/DFM/clearance checks, BOM-to-MuJoCo reconciliation, `validate_model()`, `verify_model_bundle()`, multi-pose self-collision, 3-sheet PBR + X-ray + `0.000%` leak audit, and 5 s dynamic stability dry-run.
- **Exactly 3 Human Review Gates:** Agents iterate internally until `robot_twin.qa` passes 100% AND the 6-point visual self-critique passes at high resolution — Ross only reviews clean, complete gate packages.
