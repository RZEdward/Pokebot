# CAD ↔ MuJoCo alignment: evidence and contract

> **Status clarification — 4 November 2026:** Alignment research and earlier embodiment evidence. Later CAD-to-MuJoCo inspection uses the current master assembly; older 39/44 kg models and their training results below are historical. See the [current checkpoint](../status/execution-checkpoint.md).

**Purpose:** keep mechanical design, simulation geometry, and the eventual physical robot traceably consistent. “Perfectly aligned” is treated as three different requirements; passing one does not imply passing the others.

## What established projects do

- **Generate robot descriptions from articulated CAD.** [Onshape-to-robot](https://github.com/Rhoban/onshape-to-robot) exports an Onshape assembly to URDF, SDF, or MuJoCo and asks the designer to specify degrees of freedom, link names, joint frames, axes, and custom frames. The [design-time guide](https://onshape-to-robot.readthedocs.io/en/latest/) makes those assembly conventions explicit. This is stronger than exporting a single whole-robot mesh because the output retains the kinematic tree.
- **Use CAD-to-description libraries with an explicit graph pipeline.** [Onshape Robotics Toolkit](https://github.com/neurobionics/onshape-robotics-toolkit) parses assembly/mate data into a graph, then emits robot/link/joint descriptions and mesh assets. That decomposition is a useful architecture pattern: CAD parsing, kinematic graph, exporter, then validation should be distinct stages.
- **Keep model assets and MJCF together and describe how they were derived.** [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie) organizes each robot as MJCF, scene, assets, image, license, and derivation notes. Its [OP3 derivation](https://github.com/google-deepmind/mujoco_menagerie/blob/main/robotis_op3/README.md) simplifies collision meshes separately from original CAD meshes. The [MuJoCo modeling guide](https://github.com/google-deepmind/mujoco/blob/main/doc/modeling.rst) describes MJCF as the full-fidelity native format and URDF as a supported but less expressive interchange format.
- **Calibrate the twin against the built robot.** A CAD export provides nominal geometry and material-derived mass properties; it does not know wiring, fasteners, manufacturing variation, gearbox friction, motor response, battery placement, or contact behavior unless those are modeled. The deployed twin therefore needs measured component mass/COM and system-identification data, not just a successful file conversion.

## Contract for this project

```text
design/cad/body-layout-v2.json   canonical nominal frame/joint table (mm, degrees)
          ├── FreeCAD macro       editable parametric envelope assembly
          ├── CAD mesh exporter   per-link visual meshes in link-local frames
          ├── reference-skin segmenter  pinned Hitmonlee surface in each neutral link frame
          └── MJCF generator      bodies, joint tree, limits, collision proxies
                    ↓
        compiled-model audit      frame, axis, range, mass and asset checks
                    ↓
        as-built identification   measured inertias, actuator, friction/contact fit
```

The canonical source should ultimately be the articulated CAD assembly and its mate/joint data, with the MuJoCo model generated from it. While the current FreeCAD study is not yet a complete actuator-bearing mechanical assembly, `body-layout-v2.json` is the shared nominal kinematic contract: the current robot config is checked against its 28 named joint origins, axes, and ranges before candidate MJCF generation. A future detailed CAD source must replace the envelope study without changing those interfaces silently.

### Required checks and tolerances

| Layer | Required comparison | Current gate | Current status |
|---|---|---:|---|
| Joint origins | CAD neutral-pose origin vs compiled MuJoCo world anchor | ≤2 mm | 28 joints checked by `model_validation.py` |
| Joint axes | CAD robot-frame axis vs compiled MuJoCo world axis | ≤1e-4 vector norm | checked by `model_validation.py` |
| Joint ranges | CAD study limits vs MJCF ranges | ≤0.001 rad | checked by `model_validation.py` |
| Visual link frames | exported CAD link origins vs compiled neutral-pose body origins | ≤2 mm | checked during candidate generation; current maximum error is 2.3e-16 m |
| Eye-camera package | paired camera frame and CAD/MJCF sclera/window layer center | ≤1 mm | both eye frames match at 0 mm; 8×74×56 mm ivory surround and 6×38×32 mm optical glass are visual/package placeholders |
| Mesh content | exported mesh SHA-256 and source-object provenance | exact asset identity | manifest has source objects, body, bounds, volume, and SHA-256; builder rejects changed mesh hashes |
| Collision shape | CAD envelope vs collision proxy over relevant poses | overlap/distance audit required | not yet implemented; current collision primitives are independent approximations |
| Per-link mass/COM/inertia | detailed CAD/material/component ledger vs compiled MuJoCo inertials | explicit per-link tolerance | not met: some packages are estimates and actuator positions/inertias are approximated |
| Actuator dynamics | motor/gearbox torque-speed, control delay, current and temperature vs model | measured/vendor curve fit | not met: current rated-torque caps omit speed and thermal derating |
| As-built twin | measured robot response vs simulation predictions | task-specific residual limits | not applicable until hardware exists |

The tolerances are engineering gates for this candidate, not a claim of printer-level metrology. An eventual physical build will add manufacturing and assembly tolerances.

## CAD-to-MuJoCo mesh path and remaining defects

The earlier forearm and hand mesh-frame offsets are corrected; hand covers now backset toward the wrist and toe/foot covers are authored in CAD. The exporter preserves separately authored panels/features in compounds after a boolean fuse silently discarded some thin geometry. The current candidate renders 19 hash-checked CAD mesh assets as its sole body-surface authority; the segmented source mesh remains a fit reference only. The CAD and reference frame checks remain in the builder, while only CAD meshes are added as visible link geoms. Neutral CAD mesh origins match compiled body origins to floating-point roundoff.

The CAD-to-MuJoCo shell surfaces and eye layers now match in the neutral render. This does not establish reference-shape fit, moving-pose gap/overlap, collision accuracy, or an as-built twin. The head remains a solid appearance proxy and uses an exterior-area × nominal-wall shell-mass estimate. The current candidate mass is 44.285 kg: 13.057 kg provisional CAD shells, 16.002 kg candidate actuators, and 15.226 kg residual core allowance; estimated COM is [-0.00189, 0.00538, 0.77412] m. None of these values are measured hardware.

## Appearance pass and current visual evidence

The [appearance review](../archive/hitmonlee-appearance-comparison.html) compares the MuJoCo render, an isolated render of the same exported CAD shells, a bent-knee CAD-mesh pose, and official Hitmonlee art. Shared JSON parameters supply colors, eye layers, and camera positions. The current native assembly contains 115 concept parts; its 28 split-shell panels pass STEP round-trip checks (1.52e-5 relative volume delta). The full 115-feature concept STEP now also round-trips without invalid shapes; total volume delta is 1.99e-6 and tessellated bounds match. A 26.5 mm BRep bounding-box discrepancy remains diagnostic because trimmed surfaces can have oversized underlying bounds. These are file-integrity checks, not manufacturing approval. `tools/cad/analyze_shell_surface_fit.py` screens exported CAD vertices against the same-link source mesh; directional p95 separation reaches 104.8 mm on thighs, 89.5 mm on upper arms, and 68.2 mm on torso. This is not exact surface deviation, but rejects the shells as a faithful exterior. A five-seed current-candidate screen at 43.842 kg completed 90 paired episodes across six surfaces: ankle-PD passed 21/30 (7.45 s mean), the 39 kg PPO residual passed 13/30 (6.87 s), and neutral hold passed 0/30 (1.87 s). Both active controllers passed 0/5 trials on a 5° lateral slope; ankle-PD passed 3/5 medium-friction trials and 5/5 forward-slope trials. This remains a transfer evaluation—the PPO checkpoint predates the 44.285 kg CAD mass distribution. The earlier 90-episode report also used an older embodiment.

## Next steps before trusting training

1. Refine the current parameterized shells against the reference silhouette and fit report, especially head/face, torso, thighs, hands, and feet; retain actuator access and removable-panel boundaries.
2. Preserve the shared CAD mesh path and eye layers, then add articulated joint-extreme visibility, surface-gap, overlap, and collision-clearance checks before freezing geometry.
3. Replace the conceptual envelope assembly with explicit load-bearing links, actuator packages, output bearings, fasteners, cable/service paths, and shell retainers. Assign materials and per-part identities in CAD.
4. Derive collision shapes from the approved link geometry using convex decomposition or conservative primitives; resolve the remaining BRep bounds diagnostic, run per-pose collision/clearance checks, and inspect foot/hand contact patches. Export per-link mass properties from CAD and assemble the motor/battery/electronics BOM at actual mounting frames.
5. After fabrication, measure component and link masses/COMs, identify actuator/friction dynamics, then calibrate and validate against held-out motions and disturbances. Keep walking and recovery training on hold until the appearance, mechanics, and mass properties refer to the same frozen embodiment.

## Reproduce the nominal alignment checks

```powershell
& "$env:LOCALAPPDATA\Programs\FreeCAD 1.1\bin\freecadcmd.exe" tools/cad/export_shell_meshes_for_mujoco.FCMacro
.\.venv\Scripts\python.exe tools/cad/build_mujoco_cad_candidate.py
```

The generator now fails if the CAD joint table drifts from the robot config or if any exported shell link frame differs from the compiled neutral pose by more than 2 mm. The separate model validator checks compiled joint origins, axes, ranges, actuator limits, total mass, COM, and sensor names.
