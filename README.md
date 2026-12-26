# Pokebot — 151-Robot Hardware, CAD, Simulation, RL & 5-Layer Humanoid OS Factory

Production engineering platform for physically manufacturable, companion-grade Pokémon humanoid robots (`#001..#151`) under **$20,000 USD**, demonstrated end-to-end through flagship **Hitmonlee V2 Metallic (`#106`, `1.35 m`, `34-DOF`, `38.97 kg`, `$17,964` detailed SG base BOM / `$20,659` SG all-in +15%)**.

- **13-Chapter Central Documentation Hub (Start Here):** [`docs/pokebot.html`](docs/pokebot.html) (`01 Introduction` → `02 Roadmap` → `03 Architecture & CLI` → `04 Build Pipeline` → `05 Capabilities` → `06 Training Arenas` → `07 Sandbox Arenas` → `08 Interfaces` → `09 BOM & Procurement` → `10 Assembly Guide` → `11 Setup Guide` → `12 Showcase & IRL Demos` → `13 Robotics 101`)
- **Headliner Vision & 5-Layer Humanoid Stack:** [`docs/architecture/vision-and-architecture.md`](docs/architecture/vision-and-architecture.md)
- **Repository Architecture, Naming & Health Standard:** [`docs/architecture/repository-health.md`](docs/architecture/repository-health.md)
- **Future-Proofing, Modularity & Expansion Bays (`E1–E5`):** [`docs/architecture/future-proofing-and-modularity.md`](docs/architecture/future-proofing-and-modularity.md)
- **Hardware Architecture, Materials & Blueprint Audit:** [`docs/hardware/README.md`](docs/hardware/README.md)
- **Physical Build Pipeline Spec (151-Robot Template):** [`docs/factory/physical-build-pipeline.md`](docs/factory/physical-build-pipeline.md)
- **Curated Robot Showcase:** [`showcase/106_hitmonlee/`](showcase/106_hitmonlee/README.md) (`01_hero_renders` → `05_irl_demos`, `<robot>__<env>__<renderer>__<subject>`)
- **Robotics 101 Applied Curriculum (Physics/Quant → Frontier Humanoid):** [`docs/learning/robotics-101.md`](docs/learning/robotics-101.md) & runnable [`labs/`](labs/README.md)
- **Cloud GPU RL Training Guide:** [`docs/training/cloud-gpu-rl-guide.md`](docs/training/cloud-gpu-rl-guide.md)
- **Bilingual Procurement Playbook (EN + 中文 / Shenzhen → Singapore):** [`embodiments/106_hitmonlee/reports/procurement_master_sourcing_sg_sz.md`](embodiments/106_hitmonlee/reports/procurement_master_sourcing_sg_sz.md)

## Current Status — Foundation Checkpoint Locked (`Stage I: 8/8 DONE`)

- **Stage I — Foundation Checkpoint (DONE & LOCKED):**
  - **Physical Embodiment & CAD (`H0`):** 1:1 concept-locked OpenCASCADE B-Rep CAD (`68/68` FreeCAD single-solid `.step`, `74` parts, `55` `.3mf`, `±0.01%` BOM↔Sim mass parity), `4g` structural FEA (`SF >= 2.0`), full-ROM zero-collision proof, 3D hex-key Workbench Assembly & Field-Service Playtest (`15/15` steps, `11/11` bolts, `6/6` missions, `7/7` conduits), `14/14` World-I/O audit (`360°` vision/LiDAR/mmWave/thermal/tactile/8× live sole FSRs, `Delta BFB0712HH-A` tropical cooling, dual `2.41"` living AMOLED eyes + twin `5 W` Cree torches + fixed-chassis `Z=338 mm` rear `128×128` OLED behind passive smoked hatch window), and 7 bilingual EN/中文 Programmed Actions (incl. upgraded Cam Newton/Migos Dab).
  - **Athletic RL & Edge ONNX (`CP2` Framework):** `9/9` honest un-cheated RL environments (omni-walk, 360° push/wet-tile balance, fall get-up, 90° vertical stairs, flat/box jumps, dojo punching bag, CR7 `"Siuuu!"` spin, obstacle follow), standalone graph-folded ONNX inference (`walk_omni` p99 `0.050 ms`, `push_balance` p99 `0.046 ms`, `<1e-5` parity), and one-command Cloud GPU Training Pack (`entrypoints/training/export_gpu_training_pack.py`).
  - **Autonomy, VLA, Local Qwen 2.5 & 500 Hz RT OS (`L0–L4`):** Zero-`qpos` `ContactSwitchedStateEstimator`, Stimulus Matrix, Priority Behavior Tree, SG apartment 2D A\* nav (`0.03 m` CTE), 60 GHz clear-glass braking, OpenPI/GR00T VLA chunking, live `cam_wrist_inspect_right` inspection, LeRobot v2.1 recorder, async local **Qwen 2.5 (`qwen2.5:3b` via Ollama)** + 3-pillar SQLite memory, `<5 ms` RT jitter, PBKDF2+HMAC Companion Web Cockpit (10 Hz SSE, 360° SVG radar, QR & live display endpoints), **32/32 PASS** Owner Playtest, and **4/4 PASS** Challenger panels. All unbuilt hardware/GPU/cloud flags stay fail-closed (`false`) in `spec/capabilities.json`.
- **Stage II — Complete Digital Twin, Actions & AI Brain (`D1–D4` · NEXT):** Unconstrained hero action library in Sandbox Arenas (`D1`) → Cloud GPU RL training (`D2`, `~$15–$40`) → Input-feed constraints & Sense→Stimulus→Action map (`D3`) → Qwen personality, real apartment memory & first sim VLA demos (`D4`).
- **Stages III–V — Hardware (`H1–H3`), IRL Sim-to-Real (`R1–R2`) & Frontier GPI (`G1–G3`):** `$755` single-motor RS-04 bench rig (`H1`) → Full SG/Shenzhen BOM & hex-key assembly (`H2–H3`) → Untethered walking & 24/7 home co-existence (`R1–R2`) → Real-world LeRobot/VLA manipulation, Jetson Thor (`E1`) + latent World Model, and cross-embodiment transfer across `#001..#151` (`G1–G3`).

## Quick Start (`conda activate pokebot`)

```powershell
conda env create -f environment.yml   # First time only
conda activate pokebot

# 1. Open the 13-chapter Pokebot Factory Hub (Roadmap, Architecture, BOM, Assembly, Setup, Robotics 101)
pokebot hub

# 2. Live 60 FPS Full-Stack 3D Sandbox Arenas (SG Apartment + Async Local Qwen 2.5 + A* + ONNX + F1-F12)
pokebot sandbox --arena sg_apartment --qwen

# 3. Launch Authenticated Companion Web Cockpit (10 Hz SSE, 360° Radar, Chat, Capability Switchboard)
pokebot app --port 8765

# 4. Run 32-Scenario Physics-Backed Owner Playtest across Layers L0 -> L4
pokebot playtest

# 5. Run Day-1 Gantry Boot POST (honors hal_backend in spec/capabilities.json)
pokebot bench

# 6. Export Self-Contained Cloud GPU RL Training Pack (RunPod / Lambda / Vast)
python entrypoints/training/export_gpu_training_pack.py
```

*(Optional local LLM setup: `winget install Ollama.Ollama` → `ollama pull qwen2.5:3b`, then launch `pokebot sandbox --qwen`.)*

## Repository Structure

```text
Pokebot/
├── .agents/                # Agent governance (`rules/`, `workflows/`, reusable `skills/pokebot-hardware-change` & `pokebot-action-and-stimulus`)
├── assets/                 # Shared cross-robot vendor CAD/datasheets & open-source hand/skin reference models
├── config/                 # Global OS rates, security PIN/TTL/lockout & OTA defaults (`default_os_config.json`)
├── data/                   # Multi-robot runtime store partitioned by domain & Pokedex ID (`memory/`, `datasets/`, `telemetry/`, `maps/`, `scans/`)
├── docs/                   # Central Hub (`pokebot.html`) + `README.md` + typed specs (`architecture/`, `decisions/`, `factory/`, `hardware/`, `learning/`, `training/`)
├── embodiments/
│   └── 106_hitmonlee/      # Pokedex-prefixed engineering robot definition (`spec/`, `concept/`, `build/`, `policies/`, `renders/`, `reports/`)
├── entrypoints/            # Categorized one-line launchers (`runtime/`, `training/`, `factory/`, `qa/`) — strict `<verb>_<target>.py`
├── labs/                   # 6 Runnable Robotics 101 Python/MuJoCo Coding Labs (`lab01..lab06`)
├── showcase/               # Curated per-robot media & IRL demos (`106_hitmonlee/01_hero_renders` .. `05_irl_demos`)
├── src/
│   └── pokebot/            # Unified 5-Layer Humanoid OS & 151-Robot Factory (strict zero-cycle DAG):
│       ├── common/         #   Paths (`DEFAULT_ROBOT_ID = "106_hitmonlee"`), os_config, capabilities.json & EventBus
│       ├── factory/        #   Pure standalone 151-robot CAD, sculpt, Cycles studio, DFM/playtest & STEP/3MF/Isaac USD export
│       ├── hal/            #   Layer 0: MuJoCo & RobStride CAN-FD HALs, wire codecs, sim2real (CAN/IMU/I²t), BMS & Wi-Fi/5G
│       ├── hri/            #   Voice wake, echo-gated audio, bilingual dialogue, RGBW/torch, living eyes, OLED QR
│       ├── control/        #   Layer 1: Zero-qpos state estimator, folded ONNX runner, 500 Hz blender, 7 actions
│       ├── autonomy/       #   Layer 2: World I/O, stimulus matrix, Priority BT, 2D A* nav, clear-glass halt
│       ├── cognition/      #   Layer 3+4: OpenPI/GR00T VLA, wrist-cam inspector, Qwen/Cloud VLM, SQLite memory
│       ├── sim/            #   Digital twin: Live Sandbox Arenas, SG Apartment & photoreal arenas, CP2 RL & audits
│       ├── interfaces/     #   Companion Web Cockpit, central docs/pokebot.html builder, Robotics 101 & design system
│       └── os/             #   500 Hz RT scheduler, flight logger/replay, signed OTA, 32-scen playtest & `pokebot` CLI
├── tests/                  # Layer-aligned pytest suite (`repo_health/`, `factory/`, `hal_and_os/`, `control_and_autonomy/`, `cognition_and_sim/`, `learning/`)
└── tools/                  # Offline & Cloud GPU engineering utilities (`training/`, `telemetry/`, `learning/`)
```

> Superseded early V1 prototypes and research drafts are archived under `_archive/`.
