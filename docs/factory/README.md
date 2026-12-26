# Pokebot Production Factory — Reproducible 151-Robot Engineering Pipeline

> **Start here for the human-readable documentation hub:** [`docs/pokebot.html`](../pokebot.html) | [Repository Health Standard](../architecture/repository-health.md)

**Purpose:** One standardized, reproducible hardware, CAD, companion-OS, and RL production factory for taking *any* robot embodiment (`embodiments/<robot_id>/`, designed to scale cleanly across the original 151 Pokémon robots) from locked 2D concept to orderable CNC/3D-print parts, live-verified supplier BOM, MuJoCo & Isaac Sim digital twins, bilingual companion controls, and sim-to-real RL policies.

---

## Repository Layout

```text
Pokebot/
  entrypoints/               # Categorized one-line launchers (`python entrypoints/<domain>/<verb>_<target>.py`)
  environment.yml            # Reproducible Miniconda `pokebot` environment (Python 3.11)
  assets/                    # Shared vendor CAD/datasheets + official references (reusable across all 151)
  embodiments/               # Self-contained per-robot folders (zero cross-dependencies, zero tmp/ refs)
    106_hitmonlee/            # Robot #106 — Hitmonlee V2 Metallic (34-DOF, 38.955 kg, Checkpoint 1 APPROVED)
      spec/                  # Authoritative JSON specs (kinematics, actuators, sensors_and_io, bom_cost_mass, checkpoint1_approval)
      concept/               # Locked 4-view turnaround & A-pose studio renders
      build/                 # Orderable 66 CNC .step, 54 .3mf, CoACD collisions, MJCF, PBR interactive LOD, URDF, Isaac USD
      policies/              # Trained Checkpoint 2 RL skill checkpoints & VecNormalize stats
      renders/               # Blender Cycles multi-pose, 9-zone QA, X-ray & Sheet 6 Workbench Playtest
      reports/               # Automated QA JSONs, Sheet 7 World-IO, EN+中文 Procurement Playbook & Demo Videos
  src/
    pokebot/                 # Unified 5-Layer Humanoid OS & 151-Robot Production Factory:
      common/                #   Paths, os_config, capabilities.json & EventBus
      factory/               #   Pure standalone 151-robot CAD, sculpt, sim compiler, playtest & Cycles studio
      hal/                   #   Layer 0: MuJoCo & RobStride CAN-FD HALs, wire codecs, BMS/E-stop, Wi-Fi/5G
      hri/                   #   Bilingual EN/ZH voice, dialogue, living AMOLED eyes, RGBW/torch, rear OLED QR
      control/               #   Layer 1: Zero-qpos estimator, folded ONNX runner, skill blender, 7 actions
      autonomy/              #   Layer 2: World I/O, stimulus matrix, Priority BT, 2D A* nav, street follower
      cognition/             #   Layer 3+4: VLA bridge, wrist-cam inspector, Qwen/Cloud VLM, SQLite memory
      sim/                   #   PBR Live Sandbox Arena, SG Apartment & photoreal arenas, CP2 RL & World-IO audit
      interfaces/            #   Companion Web Cockpit, 13-chapter docs/pokebot.html & static portals
      os/                    #   500 Hz RT scheduler, flight logger/replay, signed OTA, 32-scen playtest & CLI
  tests/                     # Domain-structured pytest suite (`repo_health/`, `factory/`, `hal_and_os/`, `control_and_autonomy/`, `cognition_and_sim/`, `learning/`)
  docs/                      # Central Human Hub (`pokebot.html`) + exhaustive Markdown specs (`architecture/`, `hardware/`, `factory/`, `training/`)
  _archive/v1_legacy/        # Archived V1 experiments (preserved, isolated)
```

---

## Standard Factory Pipeline (`conda activate pokebot`)

| Stage | Module / Entrypoint | Outputs & Hard Exit Gate |
|---|---|---|
| **Stage 0–1 — Spec, FEA & World-IO** | `entrypoints/factory/verify_world_io_parity.py` | `4g` FEA (`SF >= 2.0`), 14/14 World-IO & 8-cam 0% self-occlusion gates, 19/19 3D CAD fit, `0.00%` mass parity, EN+中文 live BOM |
| **Stage 2–4 — B-Rep CAD & Sim Compiler** | `pokebot.factory.cad_library` + `sim_compiler` | Orderable CNC `.step`, MJF/TPU `.3mf`, `CoACD` hulls, MuJoCo `.xml`, PBR LOD `_interactive.xml`, Isaac Sim `.urdf`/USD (`training_authority: false` fail-closed until CP1 sign-off) |
| **Stage 5 — Cycles Visual Gate & Playtest** | `entrypoints/qa/run_workbench_playtest.py` + `entrypoints/factory/verify_embodiment_cad.py` | 9-zone zoomed Cycles QA, 4-Challenger blind audit, 15/15+11/11+6/6+7/7 3D Human Workbench Playtest |
| **Stage 6 — Programmed Actions & Voice** | `entrypoints/runtime/launch_sandbox_arena.py` + `entrypoints/factory/render_actions_showcase.py` | Bilingual EN+ZH actions + env-aware safety degradation + live 60 FPS PBR MuJoCo sandbox arena |
| **Stage 7 — Checkpoint 2 RL & Cycles Replay** | `pokebot.sim` + `entrypoints/factory/render_cycles_replay.py` | Unlocked via `spec/checkpoint1_approval.json` (`training_authority: true`): 9 RL athletic skills + PBR & Blender Cycles photoreal demo videos |

---

## Onboarding a New Robot (e.g., `#107 Hitmonchan` or `#006 Charizard`)

1. Copy `embodiments/106_hitmonlee/spec/` → `embodiments/<new_robot>/spec/` (do **NOT** copy `checkpoint1_approval.json` — every new robot starts strictly fail-closed `training_authority: false`!).
2. Update specs, locked 4-view concept turnaround (`concept/`), and run:
   ```powershell
   conda activate pokebot
   python -m pokebot.factory build embodiments/<new_robot>
   python entrypoints/qa/run_workbench_playtest.py --robot <new_robot>
   ```
3. Inspect `docs/pokebot.html` and sign off Checkpoint 1 before unlocking Checkpoint 2 RL training.
