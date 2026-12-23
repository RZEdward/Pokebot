# Robot design workspace

**Active Design Authority (V2):** Start with [Hitmonlee V2 — Metallic Mechanical-Joint Edition](v2-metallic/README.md) for the active manufacturable metallic architecture, kinematics, flex/servicing specs ([architecture-and-kinematics.md](v2-metallic/architecture-and-kinematics.md)), and real material/coating specifications ([materials-and-finish.md](v2-metallic/materials-and-finish.md)).  
**Superseded V1 Sprite-Trace Heritage:** The earlier [illustrated V1 design review](full-appearance-review.html) and [V1 whole-body review](status/whole-body-integration-review.html) retain all validated internal mechanical, actuator, battery, and hand-drive evidence reused inside V2. Neither is a manufacturing release.

## Current design documents

- [Requirements and evidence register](requirements/requirements-v2.md): appearance, motion, maintenance and release gates. The [current body-readiness contract](../../design/character-exterior/body-readiness-contract-v1.json) records the complete active goal and distinguishes local evidence from the unfinished integrated body.
- [Design-to-twin architecture](architecture/design-pipeline-architecture.md): authority boundaries and the export pipeline. [CAD/MuJoCo alignment](architecture/cad-mujoco-alignment.md) records research and earlier candidates; [model bundles](architecture/training-model-bundles.md) describes reproducible simulation snapshots.
- [Crank/rod calculation model](architecture/rod-linkage-model.md): tested kinematics, Jacobians and ideal forces for evaluating an alternative ankle transmission.
- [Mechanics](mechanics/): actuator evidence, bearings, knee service geometry, ankle candidates and open-hardware references. Start with [R4 knee servicing](mechanics/knee-service-r4.md), the [ankle integration screen](mechanics/ankle-bearing-integration-screen.md) and the [hip mechanism proposal](mechanics/hip-mechanism-proposal.md). A passing package screen does not approve a mechanism.
- [Rear shank spine study](mechanics/ankle-shank-repack-study.md): sampled fit and load-path changes needed to package the ankle drives around the retained R4 knee interfaces.
- [Upper-limb actuator interfaces](mechanics/ak45-interface-evidence.md): current V3 drawings and version differences. The [left elbow cassette](mechanics/elbow-cassette-v1.md) records neutral packaging, a finite metal sweep and a matching MuJoCo inspection.
- [Joint-cover geometry](mechanics/joint-cover-geometry.md): how far the current knee and elbow skin splits move, where they cross, and what the next cover design needs to resolve.
- [R3 core and hip layout](mechanics/core-hip-service-variant.md): alternate native frame and service arrangement, finite housing clearances and a matching static MuJoCo cutaway.
- [Systems and servicing](systems/): [maintenance audit](systems/serviceability-audit.md), [eye-camera aperture study](systems/eye-camera-aperture-screen.md), [replaceable eye-window study](systems/eye-camera-window-cartridge.md), [raised battery tray supports](systems/raised-battery-tray-support.md) and [power architecture](systems/power-architecture-options.md).
- [Simulation runbook](operations/robot-twin-runbook.md): commands for historical research models. The unfinished appearance candidate is inspection-only.
- [Reproducibility record](operations/reproducibility-record.md) links all nine phases to the evidence, regeneration commands and logging conventions.

## Historical work and evidence

- [Archive](archive/): earlier body concepts, architecture descriptions and phase 1–4 reports. Their masses, geometry and training results do not describe the current engineered candidate.
- [Results](results/README.md): curated research runs; each result belongs to its recorded model and configuration.
- [Presentation assets](assets/): images and videos used by older reports.
- [Native design and machine-readable evidence](../../design/appearance-v1/README.md): CAD, specifications, sources, exports, mass ledgers and validation reports. Keep those artifacts outside the documentation tree.

## Keeping this orderly

Keep this index and the generated `full-appearance-review.html` at the top level. Place new documents in the relevant subject folder and link them from an existing entry point. Maintain one current checkpoint; label superseded narratives and retain them in `archive/`. Do not copy CAD, reports or vendor files into documentation folders. Update the review generator when document links change, and verify local links after moves.
