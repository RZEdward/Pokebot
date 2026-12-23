# Candidate embodiment v1: CAD-linked visuals and component mass estimate

> **Historical snapshot:** This document describes an earlier candidate. Its masses, joint inventory and results are not the current design authority. See the [current checkpoint](../status/execution-checkpoint.md).

**Status:** simulation candidate for evaluating the next design iteration. It is not a released mechanical design, a supplier quote, or an as-built mass claim.

## Decisions for this model

- Keep the project-scale envelope at 1.35 m for this iteration. The fictional character mass is not a robot requirement.
- Use **44.285 kg nominal**, with a **37.5–52.5 kg engineering scenario range**, as the current component-budget estimate. The prior 39 kg simulation target forced the residual frame/electronics mass below the itemized allowance after the latest CAD-shell estimate was incorporated, so it is retained as historical training evidence only.
- Use the pinned open-source Hitmonlee mesh as a fit reference for the integrated head/torso, plum eye mask, outstretched neutral arms, banded legs, and pointed feet. MuJoCo now renders the same per-link shell meshes exported from the editable FreeCAD assembly; analytic contact proxies remain separate. The downloaded mesh is not manufacturing geometry.
- Keep the existing 28 joint anchors. Their kinematics still validate to numerical precision after the visual mesh import.
- Set simulated actuator force limits to catalog **rated torque**, not peak torque. This is a conservative continuous-duty proxy. Peak duty, speed-dependent output, voltage sag, temperature, and thermal shutdown still need models.

The [Unitree G1](https://www.unitree.com/operate/g1/) is a useful external comparator: the manufacturer lists about 1.32 m height and 35 kg including its battery, with 23–43 joints depending on version. It is evidence that the old 25 kg allocation was optimistic for a similarly sized powered humanoid, not proof that this project must weigh 35 or 44 kg.

## Mass budget

The actuator subtotal uses the selected catalog candidate below. Product weights and torque ratings come from the manufacturers' published values. The remaining packages are estimates pending CAD sections, purchased parts, and measurements.

| Package | Nominal mass | Evidence |
|---|---:|---|
| 6 × AK80-64, hip pitch, knees, ankle pitch | 5.10 kg | 0.85 kg each; 48 Nm rated, 120 Nm peak |
| 9 × AK60-39, hip yaw/roll, ankle roll, shoulder roll, waist pitch | 6.75 kg | 0.75 kg each; 24 Nm rated, 72 Nm peak |
| 6 × AK45-36, shoulder yaw/pitch and elbows | 2.04 kg | 0.34 kg each; 8 Nm rated, 24 Nm peak |
| 6 × AK45-10, wrists and neck | 1.57 kg | 0.262 kg each; 2.5 Nm rated, 7 Nm peak |
| 1 × AK70-9, waist yaw | 0.54 kg | 0.54 kg; 8.5 Nm rated, 29.2 Nm peak |
| Integrated actuator modules | **16.00 kg** | 28 actuators, candidate sizing only |
| CAD appearance shells | **12.14 kg** | 19 current CAD meshes at assumed Nylon 12 density; head uses exterior area × nominal wall because its appearance proxy is solid |
| Frame and links | 6.14 kg | Residual estimate to preserve the 44.285 kg nominal total; load-bearing sections and load cases open |
| Bearings and robot-side joint support | 2.50 kg | Estimate; actuator output support is not assumed to replace the robot frame bearings |
| Battery, BMS, enclosure | 2.60 kg | Allowance; runtime, cell, and safety design open |
| Compute and sensors | 1.50 kg | Allowance for camera, audio, IMU, and compute modules |
| Power, harness, and thermal hardware | 2.40 kg | Allowance; current, wire gauge, fusing, and heat path open |
| Fasteners, isolators, and service hardware | 1.00 kg | Allowance; shell attachment is not designed yet |
| **Nominal sum** | **44.285 kg** | Current line-item estimate; not an as-built prediction |
| **Engineering range** | **37.5–52.5 kg** | Independent engineering scenarios; not a statistical confidence interval |

Sources: [AK80-64 specifications](https://www.cubemars.com/goods.php?id=1143), [AK60-39 V3 specifications](https://www.cubemars.com/product/ak60-39-v3-0-kv80-robotic-actuator.html), [AK45-36 specifications](https://www.cubemars.com/product/AK45-36.html), [AK45-10 catalog](https://www.cubemars.com/category-155-AKSeries.html), [AK70-9 V3 specifications](https://www.cubemars.com/product/ak70-9-v3-0-kv60-robotic-actuator.html), and [printed Nylon 12 density](https://formlabs.com/materials/tds/nylon-12-powder/).

The CAD shell mass is based on the current 3 mm prototype geometry, before fasteners, flanges, padding, and finishing. It is not the mass of a chosen manufacturing process for this robot. The detailed assumptions and ranges are in [robot-mass-budget-v1.json](../../../design/cad/body-v2/robot-mass-budget-v1.json). Shoulder roll was upgraded from AK45-36 to AK60-39 because the smaller rated torque could not statically support the extended neutral-pose arms. A forward-slope failure trace then showed the 8.5 Nm waist-pitch axis saturating, so waist pitch was assigned an AK60-39. The 24 Nm AK60-39 ankle-pitch axes later saturated in high-mass slope trials, so those two packages were upgraded to AK80-64. Together, the changes add 1.23 kg to the actuator package relative to the original 14.77 kg estimate. These remain catalog candidates pending mechanical integration, torque-speed verification, and duty-cycle checks.

## CAD and simulator relationship

MuJoCo does not load a native FreeCAD document or STEP assembly directly as a robot. This pipeline keeps the editable FreeCAD document as the shape source and exports each part in the local coordinates of its moving joint link:

```text
FreeCAD assembly (.FCStd)
  -> body-specific shell panels exported as STL (one articulated body per mesh)
  -> MJCF mesh geoms for rendering only
  -> analytic MJCF collision shapes + link inertias + joint tree + actuator limits
  -> checked model/config pair used by training and evaluation
```

CAD joint origins, axes, and ranges are cross-checked from the shared design layout through the robot config to the compiled simulator. Exported shell frame origins are also checked against neutral-pose MuJoCo body origins at a 2 mm gate. This caught and fixed a 20 mm forearm / 35 mm hand mesh-origin error. A later STL audit found that boolean-fusing thin panels and digits silently discarded most of the hands; export now preserves independent CAD features as a compound. See [CAD ↔ MuJoCo alignment contract](../architecture/cad-mujoco-alignment.md) for the evidence levels and research workflow.

The CAD shell meshes have `contype=0`, `conaffinity=0`, and `mass=0`: they neither change contact behavior nor silently add mass. The mass is added explicitly in the candidate inertials using actuator catalog weights and CAD shell volumes. Core mass left after those explicit packages is allocated using the previous CAD-based link distribution, then mass and inertia are combined about each body frame. This keeps geometry and nominal kinematic frames aligned, but it does not make collision geometry or mass distribution exact; remaining core distribution and each product's mounting/inertia orientation are still estimates.

Rebuild the shell mesh assets and candidate MJCF with:

```powershell
& "$env:LOCALAPPDATA\Programs\FreeCAD 1.1\bin\freecadcmd.exe" tools/cad/export_shell_meshes_for_mujoco.FCMacro
.\.venv\Scripts\python.exe tools/cad/build_mujoco_cad_candidate.py
```

The current candidate output is `src/robot_twin/models/humanoid_28dof_candidate44kg.xml` with its paired `robot_config_candidate44kg.json`. The earlier 39 kg and 25 kg models and their training runs remain historical evidence for reproducibility.

## First checks and next gates

The current candidate compiles as a 28-actuator model at 44.285 kg. It uses 19 CAD shell meshes; all 28 joint anchors remain aligned to the CAD frame contract, 12 camera/mic/speaker positions match, and the estimated neutral COM is `[0.00064, 0.00570, 0.77214] m`. Eye-layer centers are co-located with camera frames. The 28 rated torque caps are checked against the matching config entries. The foot covers now reach the ground plane and overlap the shank covers in the neutral pose; the plum eye surrounds bridge into a continuous mask. These are neutral-view checks only, not validated moving clearances or retention design.

The 100,000-step residual-PPO policy and ankle-PD reference each passed **90/90** held-out eight-second episodes across six surfaces and three mass scales on the earlier 39 kg candidate. PPO mean return was 1996.6 vs 1997.3 for PD. The report is `runs/cad39kg-balance-residual-100k-ak80-v1/heldout5-policy.evaluation.json`; replay: `runs/cad39kg-balance-residual-100k-ak80-v1/heldout-eval.mp4`. These are static-stance results on an earlier synthetic mass distribution, not results for the current 44.285 kg candidate, walking, recovery, or hardware.

A small evaluation-only screen was then run on the rebuilt 44.285 kg candidate at 0.99× nominal mass (43.842 kg after seeded per-link redistribution), one seed on each of six contact conditions. Ankle-PD passed 4/6 (7.54 s mean), the earlier 39 kg residual-PPO policy passed 3/6 (7.45 s), and neutral hold passed 0/6 (1.88 s); both controllers fell on low friction and lateral slope. This does not establish robustness, and the historical PPO did not improve on PD. The report with model/config/checkpoint hashes and the PD replay are in `docs/design/results/cad44kg-balance/`.

**Appearance gate: failed.** The neutral CAD and MuJoCo views now use the same shell meshes and eye layers, with the foot-to-shank envelope connected at neutral pose and a continuous plum mask bridge. Character fit remains poor: screening p95 separations reach 124.9 mm on thighs and 107.1 mm on hands. The shell-panel STEP round-trip passes with 28 features; the full 115-feature concept STEP now also round-trips without invalid shapes (2.40e-6 relative volume delta and matching tessellated bounds). Its 26.5 mm BRep bounding-box discrepancy remains diagnostic. The head remains a solid appearance proxy. Refine outer forms and verify moving clearances before freezing the body and training the end design.

The hand-authored phase gait on the earlier 39 kg model fell in each of six directional/turning rollouts after 2.28–2.34 s. This does not pass walking. Prior 25 kg locomotion PPO results are historical evidence and do not establish capability on the current candidate.

Before calling this a realistic robot twin, the next mechanical gates are:

1. Reconcile each actuator's continuous/rated output with required joint torques for standing, stepping, falling, and recovery. Add torque-speed curves, thermal/duty limits, gearbox efficiency, and reflected rotor inertia.
2. Replace the estimated core link distribution with per-part material, measured/quoted mass, center of mass, and inertia. Verify the battery and computing payload locations.
3. Turn appearance envelopes into constrained mechanical CAD: split lines, flanges, inserts, cable passages, camera seals, articulated neck skin/clearance, tolerances, attachment, and impact structure. The silhouette is now visibly Hitmonlee-inspired, but the shell geometry remains a fit prototype.
4. Validate neutral stance, controlled pushes, and a single-foot recovery step under candidate torque limits before expanding to commanded walking.

