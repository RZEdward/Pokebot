# Training model snapshots

`robot_twin.engineering.model_bundle` creates a content-verified copy of one MJCF entrypoint and its file dependencies. It walks nested `<include>` files, and discovers file-backed `<mesh>`, `<hfield>`, `<skin>`, and `<texture>` assets. It applies global relative `meshdir`, `texturedir`, and `assetdir` values in expanded XML order; included XML paths are resolved relative to the including XML. The files keep their relative layout so MuJoCo loads the same paths from the bundle.

The bundler rejects absolute or URI paths, missing files, source-root escapes, include cycles and duplicate includes, `strippath=true`, plugin file resources, and unknown elements with `file=`. MuJoCo documents duplicate MJCF includes as parse errors; the bundler rejects them before packaging. These cases need explicit support before they can be packaged safely. Generated/procedural MuJoCo assets with no source file are represented by their XML definition and do not add a separate file entry.

Each file receives a SHA-256 and byte count. The aggregate digest covers sorted file entries and semantic identity fields: schema, bundle kind, model entrypoint, config/provenance role maps, and the fixed unverified-authority status. Notes and the digest field itself are excluded. `verify_model_bundle()` fails on missing, modified, or unlisted files, duplicate manifest paths, role paths not present in the file list, invalid schema, and aggregate digest mismatch. This detects edits when a run is verified; it does not make the filesystem itself read-only, and the manifest is not a signature against an attacker who can replace both assets and manifest.

Optional `config_files` and `provenance_files` add JSON/config and design authority inputs by named role. Provenance is recorded as `UNVERIFIED_PROVENANCE_ONLY`; including CAD, BOM, or mass-ledger files does not approve the embodiment or authorize training. The standing trainer checks the bundled robot configuration for inspection-only status before starting.

## MuJoCo path behavior

The official [MJCF XML reference](https://mujoco.readthedocs.io/en/latest/XMLreference.html) documents that mesh and heightfield paths use `compiler.meshdir`, texture paths use `compiler.texturedir`, and `assetdir` supplies both unless individually overridden. Its [modeling guide](https://mujoco.readthedocs.io/en/latest/modeling.html) describes include expansion, including nested modular MJCF composition. The implementation preserves the original path layout and uses native `MjModel.from_xml_path` compilation in tests to compare a source model with its bundle.

## Create and verify

```powershell
.venv/Scripts/python.exe tools/engineering/package_model.py create `
  --model src/robot_twin/models/humanoid_28dof_candidate44kg.xml `
  --source-root src/robot_twin `
  --destination runs/model-bundles/candidate44-example `
  --config robot_config=src/robot_twin/robot_config_candidate44kg.json

.venv/Scripts/python.exe tools/engineering/package_model.py verify `
  runs/model-bundles/candidate44-example
```

## Standing training, resume and evaluation

Supply the verified bundle with a `robot_config` role to the standing trainer. The bundle entrypoint determines the model path. The trainer copies the verified bundle into the run, records its digest and the runtime configuration hash, and stores both with the controller mode in every saved PPO checkpoint. Evaluation and resume check the run copy, its assets and configuration, and the checkpoint's recorded identity. Resume also requires the same input bundle digest and the same effective configuration.

```powershell
.venv/Scripts/python.exe -m robot_twin.train --model-bundle runs/model-bundles/engineered --control-mode direct --seed 7 --run-dir runs/engineered-standing
.venv/Scripts/python.exe -m robot_twin.train --model-bundle runs/model-bundles/engineered --control-mode direct --resume runs/engineered-standing/policy.zip --run-dir runs/engineered-standing-resume
.venv/Scripts/python.exe -m robot_twin.evaluate --model runs/engineered-standing/policy.zip --mass-scales 1.0
```

These commands show the intended launch after embodiment approval and validation. The current verification exercises a provisional model through 256 PPO steps, resume and evaluation. The engineered candidate has a separate inspection-only runtime configuration for its torque motors. Final embodiment validation and the recovery task configuration still precede launch. Torque motor runs use the direct control mode.
