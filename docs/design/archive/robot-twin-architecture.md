# Pokebot digital-twin architecture

> **Historical snapshot:** This document describes an earlier candidate. Its masses, joint inventory and results are not the current design authority. See the [current checkpoint](../status/execution-checkpoint.md).

**Current embodiment:** Hitmonlee-inspired, 1.35 m, 28 actuated joints, 44.285 kg nominal component-budget estimate. The fictional Pokédex mass is not adopted. This is a simulation and packaging candidate, not a released or as-built robot.

## Source and build graph

```text
design/cad/body-layout-v2.json
  ├─ FreeCAD macro -> editable .FCStd + concept STEP + shell panels
  ├─ joint/sensor frame contract -> candidate robot config checks
  └─ CAD mesh exporter -> one local-frame visual STL per articulated link
                               ↓ hashes + frame alignment checks
MJCF source -> analytic contact proxies + joint tree + actuator model
                               ↓ candidate builder adds CAD visuals and mass ledger
candidate MJCF + config -> validated MuJoCo/Gymnasium environment
                               ↓ fixed-seed evaluation + PPO runs
ignored runs/<run-id>/ -> model/config snapshot, checkpoint, telemetry, metrics, MP4
```

### Repository boundaries

- `design/cad/body-layout-v2.json` is the transition-stage canonical record for robot coordinates, joints, packaging, sensor frames, appearance profiles, and shell parameters. `tools/cad/build_hitmonlee_body_v2.FCMacro` creates the editable FreeCAD assembly; `tools/cad/export_shell_meshes_for_mujoco.FCMacro` exports each articulated CAD mesh in its MuJoCo link frame. The neutral arm pose is a long horizontal T-pose following the pinned Hitmonlee reference silhouette.
- `src/robot_twin/models/humanoid_28dof.xml` defines the rigid-body/joint tree, analytic collision shapes, cameras/sites, and position actuators. `tools/cad/build_mujoco_cad_candidate.py` checks the joint contract and source hashes, uses exported CAD meshes for the visible body, and combines shell mass estimates, actuator candidates, and residual core allocation into the 44.285 kg nominal mass-property candidate.
- `src/robot_twin/model_validation.py` checks compiled joint frames, axes, limits, actuator limits, total mass/COM, sensor names and mount positions. `env.py` provides seeded MuJoCo/Gymnasium standing trials. `controllers.py` keeps the hand-inspectable ankle-PD baseline. `train.py` and `evaluate.py` own PPO checkpoints, paired controller evaluation, and videos.
- `locomotion_env.py`, `locomotion.py`, `train_locomotion.py`, and the locomotion evaluators are a distinct command-conditioned task. This keeps task-specific observations/rewards and experimental motion priors out of the model builder.
- `hitmonlee_sim` is the earlier planar experiment; it is retained for reproducibility. `docs/` is where evidence, claims, interfaces, and run instructions live. CAD/model source is tracked; `runs/` is ignored and is where local checkpoints, telemetry, reports, and video output go.

## Geometry and physics are separate on purpose

The current candidate renders the same 19 exported per-link CAD shell meshes used in the FreeCAD assembly, plus eye-camera layers from shared JSON parameters. The pinned open-source Hitmonlee OBJ (`assets/reference_models/pokemon-3d-api/hitmonlee_1350mm_robot_frame.obj`) is now used for fit screening only. Visual meshes have zero MuJoCo mass and disabled contact; analytic capsules and ellipsoids remain separate physics/contact proxies. Neutral frames match to floating-point roundoff, but the shells remain far from the reference silhouette and have not passed pose-by-pose clearance or penetration audits.

The shell export preserves independent panels/features as a compound. A prior boolean fuse silently removed most hand geometry; the source-object volume and rendered STL bounds now catch that loss. Export manifests record object provenance, local bounds, display volume, mass-volume estimate, and SHA-256. The candidate builder rejects hash mismatches and checks every CAD link origin against the compiled neutral-pose MuJoCo body frame. The latest build has 19 CAD shell meshes; all 28 joint origins/axes/ranges and 12 sensor mounting positions are checked against the shared layout.

`MuJoCo` cannot ingest the editable FreeCAD `.FCStd` as a robot assembly directly. This repository uses the same practical pattern found in [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie): explicit MJCF articulation and dynamics with CAD packaging, appearance reference meshes, and simplified collision geometry kept distinct. [Onshape-to-robot](https://github.com/Rhoban/onshape-to-robot) and the [Onshape Robotics Toolkit](https://github.com/neurobionics/onshape-robotics-toolkit) are useful open-source references for CAD mate/joint graphs and robot-description export. As the structure moves past a fit study, the hand-maintained transition JSON should be replaced by joint frames and link properties generated from a fully constrained CAD assembly; do not allow two authoring sources to drift silently.

## Mass authority and transfer limits

The 44.285 kg model is a mass-budget estimate: 16.002 kg of vendor-catalog actuator-module candidates, 13.057 kg of provisional CAD shell mass, and a 15.226 kg residual allowance for frame, battery, compute, harness, bearings, and fasteners. The head shell uses an exterior-area × nominal-wall estimate because its source-derived appearance proxy is solid. Most other package masses and all residual inertias remain estimates. Actuator caps still omit speed and thermal effects, voltage/current limits, reflected rotor inertia, brakes, delays, friction, and compliance. The candidate is not safe to build from or drive a physical robot.

Replace estimates using a component BOM and detailed CAD material/mass/COM/inertia records. Then identify the assembled robot's joint friction, motor/gearbox dynamics, contact and sensor calibration from measured experiments. Preserve calibration data and held-out validation trajectories alongside model hashes. This is the transition from a CAD-linked simulation candidate to an as-built digital twin.

## Evidence snapshot (2 November 2026)

- Candidate: 44.285 kg, neutral COM `[-0.00189, 0.00538, 0.77412] m`, 34 bodies, 28 actuators, and 19 CAD shell meshes. The current neutral T-pose render is `docs/design/assets/hitmonlee-character-front-final.png`; exact values and hashes are in `design/cad/body-v2/candidate44kg-model-validation.json`.
- Balance reference: the completed 100,000-step residual PPO run and ankle-PD baseline each passed **90/90** held-out eight-second episodes on an earlier candidate over six surfaces, three mass scales, and five seeds. Those results predate the current CAD shell mass distribution. They establish neither current-candidate stance nor walking, recovery, or hardware performance.
- Appearance alignment gate: the neutral CAD and MuJoCo renders use the same shell meshes and eye layers, including a continuous mask and foot-to-shank envelope contact. The shell geometry remains far from the character-reference surface: nearest-vertex directional p95 separation reaches 104.8 mm on thighs, 89.5 mm on upper arms, and 68.2 mm on torso. Both the 28-feature shell STEP and 115-feature concept STEP now round-trip without invalid shapes; concept STEP volume delta is 1.99e-6 and tessellated bounds match. Its 26.5 mm BRep bounding-box discrepancy remains diagnostic. This screening rejects the shell set as a final exterior.
- Current-candidate balance screen: at 43.842 kg (0.99× nominal) and five paired seeds per surface, ankle-PD passed 21/30 episodes (7.45 s mean), the historical 39 kg PPO residual passed 13/30 (6.87 s), and neutral hold passed 0/30 (1.87 s). Both active controllers passed 0/5 lateral-slope trials; ankle-PD passed 3/5 at medium friction and 5/5 forward-slope trials. This is transfer evidence, not a final-body policy result. The PPO checkpoint was trained on the earlier 39 kg MJCF. See `docs/design/results/cad44kg-balance/appearance-v3-transfer-5seed.evaluation.json` and `appearance-v3-transfer-5seed.mp4`.
- PPO standing: the 100,000-step CPU residual-PPO run is complete at `runs/cad39kg-balance-residual-100k-ak80-v1`, with one PyTorch thread and below-normal priority. Its held-out survival matched ankle-PD while mean return was slightly lower; do not claim a learned gain from training reward or no-fall rate alone. Earlier PPO evaluations on previous candidates remain historical only.
- Locomotion: the hand-authored phase-gait reference fell on an earlier 39 kg candidate in about 2.3 seconds. The latest 500,224-transition four-direction PPO candidate avoided falls in only 5/12 held-out rollouts and had mean velocity-tracking score 0.149; lateral tracking passed 0/3. These are historical candidate results, not current 44.285 kg evidence. Walking, turning under command, stepping recovery, sitting/getting up, prone recovery, crouching, jumping, kicking, and punching remain unverified. Keep these as explicit future gates; do not infer competence from a rendered movement clip.

## Sensors and open-source references

The design reserves two eye cameras, side/rear/up/down cameras, four microphones, an IMU frame, and a front speaker position. These mounts are part of the CAD/MJCF frame check, but sensing is not enabled in the balance policy: there is no image/audio observation, lens calibration, acoustic propagation, microphone waveform, speaker model, or synchronization stack yet. Add sensor streams through timestamped adapters and replayable observations, separate from the control/task API. [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie), [MuJoCo Playground](https://github.com/google-deepmind/mujoco_playground), [Isaac Lab](https://github.com/isaac-sim/IsaacLab), [Legged Gym](https://github.com/leggedrobotics/legged_gym), and [LeRobot](https://github.com/huggingface/lerobot) offer complementary examples for model assets, GPU-scale batched simulation, locomotion randomization, and dataset/robot-interface tooling. Those systems are references, not claims that this repository already has their capabilities.

