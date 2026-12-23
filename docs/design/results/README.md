# Balance experiment artifacts

These curated artifacts keep the training evidence viewable from a fresh checkout. The full run folders remain in local `runs/` and are excluded from Git.

## Current Hitmonlee-inspired CAD-linked candidate · 44.285 kg estimate

`cad44kg-balance/appearance-v3-transfer-5seed.evaluation.json` is the current five-seed paired static-stance screen at 43.842 kg (0.99× nominal), on six surfaces. Ankle-PD passed 21/30 episodes (7.45 s mean survival), a historical 39 kg PPO residual passed 13/30 (6.87 s), and neutral hold passed 0/30 (1.87 s). Both active controllers passed 0/5 lateral-slope episodes; PD passed 3/5 medium-friction episodes and all five forward-slope episodes. This is evaluation-only transfer evidence; the policy was trained against a different model. That five-seed result belongs to the preceding MJCF hash and must not be treated as the newest body result. After rebuilding the CAD export and correcting link-local sensor transforms, a fresh matched-gain three-seed ankle-PD screen on the current MJCF passed 4/18 episodes; it passed 3/3 forward-slope trials, 1/3 medium-friction trials, and 0/3 nominal, low-friction, lateral-slope, and compliant-pad trials. This weaker result is preliminary (three seeds per surface) and is preserved at `cad44kg-balance/appearance-v4-cad-aligned-pd.evaluation.json`; it flags that body/mass changes require controller retuning and another held-out evaluation. Appearance and surface-fit gates still fail; see `design/cad/body-v2/shell-reference-pointcloud-fit.json`.

## Hitmonlee-inspired CAD-linked candidate · 39 kg estimate

`cad39kg-balance/` is an archived earlier 39 kg candidate and its PPO/PD/neutral comparison. It is not the latest actuator allocation. The current candidate is `src/robot_twin/models/humanoid_28dof_candidate39kg.xml` with exact per-run snapshots under each `runs/<run-id>/` directory. New held-out stance results are `runs/stance-pd-heldout-ak80anklepitch-fullrange-20261102.json`, `runs/stance-pd-heldout-ak80anklepitch-fullrange-seed80000-20261102.json`, and the paired zero-residual result `runs/stance-pd-residual-heldout-seed70000.json`. `../assets/cad39kg-gait-reference-failed.mp4` still shows why the hand-authored gait is not accepted as walking.

The latest mass estimate remains 39 kg (34–44 kg engineering envelope), not an as-built measurement. The completed 100,000-step residual PPO policy and ankle-PD baseline each passed **90/90** held-out eight-second stance episodes across six surfaces, three total-mass scales (0.9×, 1.0×, 1.1×), and five seeds per condition. Neutral hold fell in 90/90. The per-surface evaluator label bug was corrected before generating the final report. See `runs/cad39kg-balance-residual-100k-ak80-v1/heldout5-policy.evaluation.json` and `runs/cad39kg-balance-residual-100k-ak80-v1/heldout-eval.mp4`. These results cover static stance only; they do not establish commanded walking, recovery, or hardware performance.

The exterior design gate currently fails. CAD shell and source-derived appearance meshes are separate and have large bidirectional nearest-vertex gaps; see `design/cad/body-v2/shell-reference-pointcloud-fit.json`. This screening metric is not exact surface deviation, but it rules out treating the current shell envelopes as a finalized Hitmonlee exterior.

## v4: curriculum + 50 Hz PPO

- `balance-v4-run.json` records 100,096 PPO steps, seed, package versions, and source/config/model hashes.
- `balance-v4-robot-config.json` is the exact runtime config snapshot used by the run.
- `balance-v4-policy.zip` is the resulting SB3 policy checkpoint.
- `balance-v4-evaluation.json` contains the full paired matrix: six surfaces × three total-mass scales × three controllers, one matched reset seed per condition. The nominal total mass is 25 kg; per-link mass redistribution is synthetic.
- `balance-v4-nominal-video-evaluation.json` records the separate nominal-mass video run and its seeds.
- `balance-v4-ankle-pd-video-evaluation.json` records the ankle-PD reference replay and seeds.
- `../assets/balance-v4-surface-matrix.mp4` shows that nominal-mass PPO run across the six surface profiles.
- `../assets/balance-v4-ankle-pd-reference.mp4` shows the ankle-PD baseline on the same profiles.

Result: direct-action PPO fell in all 18 full-matrix cases, with 2.37 s mean survival. Neutral hold completed 5/18; ankle PD completed 16/18 with 7.29 s mean survival. One reset per condition is only an initial diagnostic.

## Residual PPO: current balance foundation

`residual-v1/` holds the four-stage training chain (30k checkpoint, 20k continuation, 50k continuation, then 50k with a lower residual scale), its manifests/configs, the final policy, and exact MJCF. `balance-residual-v1-evaluation.json` has 162 paired episodes: 18 surface/mass conditions × three seeds × three controllers. `../assets/balance-residual-v1-surfaces.mp4` is a separate nominal-mass PPO replay.

At residual scale 0.05, ankle PD and residual PPO both completed 48/54 held-out-seed cases and averaged 7.29 s of an 8 s episode. Per mass scale, both passed 18/18 at 0.8×, 15/18 at 1.0×, and 15/18 at 1.2×. The residual policy matches the stabilizer in this test; it has not demonstrated an improvement. Mass properties and controller gains remain synthetic design allocations.

## Provisional mass-envelope extrapolation

`mass-envelope/` keeps the same 25 kg residual-PPO policy and MJCF while extrapolating total mass to 35 kg (1.4×) and 50 kg (2.0×). Each scale covers six configured surfaces, three seeds per condition, and neutral hold, ankle PD, and PPO. At 35 kg, PPO avoided falls in only 1/18 trials (4.91 s mean survival); ankle PD and neutral hold passed 0/18. At 50 kg, all three controllers passed 0/18 (PPO 2.34 s mean survival). This rejects a transfer claim for the current policy at those masses. It is an extrapolation: per-link mass shares are perturbed by bounded random factors and renormalized to the target total; inertia tensors are then scaled with each link's mass ratio. Actuator torque caps are held fixed, and none of these properties comes from a selected/assembled robot. The 50 kg case is a stress point near the character reference, not a build requirement.

Reproduce the mass sweep with the evaluation-only config, which widens the allowed test interval but does not change the archived training config:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m robot_twin.evaluate `
  --model docs\design\results\mass-envelope\policy.zip `
  --config docs\design\results\mass-envelope\evaluation_config.json `
  --mass-scales 1.4 2.0 --episodes 3 --torch-threads 1
```

## v3: corrected model, initial training schedule

- `balance-v3-run.json`, `balance-v3-robot-config.json`, and `balance-v3-evaluation.json` preserve the earlier run's manifest, config, and 18-episode report.
- `../assets/balance-v3-surfaces.mp4` preserves that policy's six-profile replay.

Result: 0 of 18 rollouts avoided a fall. This policy checkpoint is not archived because v4 is the current executable example.

Both experiments use placeholder masses and actuator values. Neither is calibrated to an assembled robot.

## Command-conditioned locomotion: experimental only

- `locomotion-v0/` preserves the 20,224-step PPO checkpoint, exact model/config, first evaluation, and the failed phase-reference comparison.
- `locomotion-v1/` preserves the 100,352-step nominal-only PPO checkpoint plus paired evaluations at mild and full randomization.
- `locomotion-v2/` preserves a 100,352-step PPO run with the corrected randomization curriculum and its full randomized held-out evaluation.
- `locomotion-v3/` preserves the 100,352-step, phase-aware PPO run, its exact model/config/policy and 12-episode held-out evaluation. The gait phase input was added following the phase/frequency seam used in MuJoCo Playground's Apollo joystick task.
- `locomotion-v4/` preserves the 100,352-step experiment that added the hand-authored phase gait as a motion prior under PPO residuals. The run manifest records this reference mode; source snapshots, MJCF, config, policy, evaluation and MP4 are retained.
- `../assets/locomotion-ppo-v1.mp4` through `../assets/locomotion-ppo-v5-gait-prior-residual.mp4` show the five PPO evaluations and the first failed reference. Episode reports include commands, seeds, initial states, randomization samples, velocities, falls, and displacements.

The 20k policy stayed upright but averaged only 0.568 velocity-tracking score and remained near zero velocity. The nominal-only 100k policy scored 0.175 at full randomization (7/12 episodes without falls) and 0.190 at 0.25 randomization (10/12 without falls). The corrected-curriculum policy scored 0.167 at full randomization and avoided falls in 9/12 cases. The phase-aware policy scored 0.174 and avoided falls in 8/12 cases. Adding that hand-authored gait as a prior under PPO residuals scored 0.164 and avoided falls in 5/12. Neither phase input nor this unvalidated prior helped; all policies remained near zero velocity and failed the 0.70 per-command walking criterion. The next useful experiment needs a validated, stable motion prior or walking expert, not further tuning of this heuristic.

Reproduce the archived gait-prior residual evaluation with the exact policy/config/model and reference mode from its run manifest:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m robot_twin.evaluate_locomotion_policy `
  --model docs\design\results\locomotion-v4\policy.zip `
  --episodes 3 --seconds 6 --randomization-intensity 1 --torch-threads 1 `
  --output runs\locomotion-v4-replay.mp4
```

## Reproduce v4 evaluation

From the repository root, this runs the archived policy on the full matrix and writes the report under `runs/`:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m robot_twin.evaluate `
  --model docs\design\results\balance-v4-policy.zip `
  --config docs\design\results\balance-v4-robot-config.json `
  --mass-scales 0.8 1.0 1.2
```

The adjacent `robot_model.xml` is the exact MJCF hash recorded in the run manifest. Add `--output runs\balance-v4-replay.mp4` to save a new PPO replay.

## Reproduce the residual-policy evaluation

The archived `residual-v1/run.json` selects `ankle_pd_residual` mode automatically. This command repeats the three-seed paired evaluation and saves a local MP4:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m robot_twin.evaluate `
  --model docs\design\results\residual-v1\balance-residual-v1-policy.zip `
  --config docs\design\results\residual-v1\balance-residual-v1-robot-config.json `
  --mass-scales 0.8 1.0 1.2 `
  --episodes 3 `
  --torch-threads 1 `
  --output runs\balance-residual-v1-replay.mp4
```

The evaluation JSON records the exact seeds, mass distribution, controller type, residual scale, and per-episode outcome. The policy and archived run history are all simulation artifacts; they do not represent physical validation.
