# Pokebot Production Factory — Reproducible 151-Robot Engineering Pipeline

> **Start here for the visual step-by-step guide:** [physical-build-pipeline.html](physical-build-pipeline.html) | [Central Factory Hub](../index.html)

**Purpose:** One standardized, reproducible hardware, CAD, companion-OS, and RL production factory for taking *any* robot embodiment (`embodiments/<robot_id>/`, designed to scale cleanly across the original 151 Pokémon robots) from locked 2D concept to orderable CNC/3D-print parts, live-verified supplier BOM, MuJoCo & Isaac Sim digital twins, bilingual companion controls, and sim-to-real RL policies.

---

## Repository Layout

```text
Pokebot/
  entrypoints/               # One-line launchers (`conda activate pokebot` -> `python entrypoints/<cmd>.py`)
  environment.yml            # Reproducible Miniconda `pokebot` environment (Python 3.11)
  assets/                    # Shared vendor CAD/datasheets + official references (reusable across all 151)
  embodiments/               # Self-contained per-robot folders (zero cross-dependencies, zero tmp/ refs)
    hitmonlee_v2/            # Robot #106 — Hitmonlee V2 Metallic (34-DOF, 38.955 kg, Checkpoint 1 APPROVED)
      spec/                  # Authoritative JSON specs (kinematics, actuators, sensors_and_io, bom_cost_mass, checkpoint1_approval)
      concept/               # Locked 4-view turnaround & A-pose studio renders
      build/                 # Orderable 66 CNC .step, 54 .3mf, CoACD collisions, MJCF, PBR interactive LOD, URDF, Isaac USD
      policies/              # Trained Checkpoint 2 RL skill checkpoints & VecNormalize stats
      renders/               # Blender Cycles multi-pose, 9-zone QA, X-ray & Sheet 6 Workbench Playtest
      reports/               # Automated QA JSONs, Sheet 7 World-IO, EN+中文 Procurement Playbook & Demo Videos
  src/
    pokebot_factory/         # Generic 151-robot CAD, sculpt, sim compiler, world-IO audit, playtest, Cycles studio & physics replay
    pokebot_runtime/         # Layer 2 Companion OS: Bilingual EN/ZH Voice, Dialogue/LLM, Living Eyes, VisionHealth, WorldIO, Programmed Actions
    pokebot_training/        # Layer 1 PBR Interactive Voice Arena, Preset & Scan-to-Arena, 9-Skill RL Suite & HTML Dashboards
    robot_twin/              # Sim-to-Real CAN Latency, IMU Noise, Winding I²t Thermal Tracker, Isaac Sim OpenUSD Handoff
  tests/                     # Automated pytest regression suite (`pytest`)
  docs/                      # Central Factory Hub (`index.html`), Visual Review, Pipeline Guide & Training Dashboard
  _archive/v1_legacy/        # Archived V1 experiments (preserved, isolated)
```

---

## Standard Factory Pipeline (`conda activate pokebot`)

| Stage | Module / Entrypoint | Outputs & Hard Exit Gate |
|---|---|---|
| **Stage 0–1 — Spec, FEA & World-IO** | `entrypoints/audit_world_io.py` | `4g` FEA (`SF >= 2.0`), 14/14 World-IO & 8-cam 0% self-occlusion gates, 19/19 3D CAD fit, `0.00%` mass parity, EN+中文 live BOM |
| **Stage 2–4 — B-Rep CAD & Sim Compiler** | `pokebot_factory.cad_library` + `sim_compiler` | Orderable CNC `.step`, MJF/TPU `.3mf`, `CoACD` hulls, MuJoCo `.xml`, PBR LOD `_interactive.xml`, Isaac Sim `.urdf`/USD (`training_authority: false` fail-closed until CP1 sign-off) |
| **Stage 5 — Cycles Visual Gate & Playtest** | `entrypoints/run_playtest.py` + `verify_embodiment.py` | 9-zone zoomed Cycles QA, 4-Challenger blind audit, 15/15+11/11+6/6+7/7 3D Human Workbench Playtest |
| **Stage 6 — Programmed Actions & Voice** | `entrypoints/voice_arena.py` + `run_actions_showcase.py` | Bilingual EN+ZH actions + env-aware safety degradation + live 60 FPS PBR MuJoCo voice arena |
| **Stage 7 — Checkpoint 2 RL & Cycles Replay** | `pokebot_training` + `entrypoints/render_demo_cycles.py` | Unlocked via `spec/checkpoint1_approval.json` (`training_authority: true`): 9 RL athletic skills + PBR & Blender Cycles photoreal demo videos |

---

## Onboarding a New Robot (e.g., `#107 Hitmonchan` or `#006 Charizard`)

1. Copy `embodiments/hitmonlee_v2/spec/` → `embodiments/<new_robot>/spec/` (do **NOT** copy `checkpoint1_approval.json` — every new robot starts strictly fail-closed `training_authority: false`!).
2. Update specs, locked 4-view concept turnaround (`concept/`), and run:
   ```powershell
   conda activate pokebot
   python -m pokebot_factory build embodiments/<new_robot>
   python entrypoints/run_playtest.py --robot <new_robot>
   ```
3. Inspect `docs/index.html` and sign off Checkpoint 1 before unlocking Checkpoint 2 RL training.
