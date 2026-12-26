# Pokebot — 151-Robot Hardware, CAD, Simulation, RL & 5-Layer Humanoid OS Factory

Production engineering platform for physically manufacturable, companion-grade Pokémon humanoid robots (`#001..#151`) under **$20,000 USD**, demonstrated end-to-end through flagship **Hitmonlee V2 Metallic (`#106`, `1.35 m`, `34-DOF`, `38.97 kg`, `$17,964` detailed SG base BOM / `$20,659` SG all-in +15%)**.

- **13-Chapter Central Documentation Hub (Start Here):** [`docs/pokebot.html`](docs/pokebot.html) (`01 Introduction` → `02 Roadmap` → `03 Architecture & CLI` → `04 Build Pipeline` → `05 Capabilities` → `06 Training Arenas` → `07 Sandbox Arenas` → `08 Interfaces` → `09 BOM & Procurement` → `10 Assembly Guide` → `11 Setup Guide` → `12 Showcase & IRL Demos` → `13 Robotics 101`)
- **Headliner Vision & 5-Layer Humanoid Stack:** [`docs/architecture/vision-and-architecture.md`](docs/architecture/vision-and-architecture.md)
- **Repository Architecture, Naming & Health Standard:** [`docs/architecture/repository-health.md`](docs/architecture/repository-health.md)
- **Future-Proofing, Modularity & Expansion Bays (`E1–E5`):** [`docs/architecture/future-proofing-and-modularity.md`](docs/architecture/future-proofing-and-modularity.md)
- **Hardware Architecture, Materials & Blueprint Audit:** [`docs/hardware/README.md`](docs/hardware/README.md)
- **Physical Build Pipeline Spec (151-Robot Template):** [`docs/factory/physical-build-pipeline.md`](docs/factory/physical-build-pipeline.md)
- **Curated Robot Showcase:** [`embodiments/106_hitmonlee/showcase/`](embodiments/106_hitmonlee/showcase/README.md) (`01_hero_renders` → `05_irl_demos`, `<robot>__<env>__<renderer>__<subject>`)
- **Robotics 101 Applied Curriculum (Physics/Quant → Frontier Humanoid):** [`docs/learning/robotics-101.md`](docs/learning/robotics-101.md) & runnable [`labs/`](labs/README.md)
- **Cloud GPU RL Training Guide:** [`docs/training/cloud-gpu-rl-guide.md`](docs/training/cloud-gpu-rl-guide.md)
- **Bilingual Procurement Playbook (EN + 中文 / Shenzhen → Singapore):** [`embodiments/106_hitmonlee/reports/procurement_master_sourcing_sg_sz.md`](embodiments/106_hitmonlee/reports/procurement_master_sourcing_sg_sz.md)

## Current Status (5-Layer Humanoid OS & Physical Factory)

- **Checkpoint 1 — Physical Embodiment, World-I/O & Programmed Actions (DONE & LOCKED):**
  - 1:1 concept-locked B-Rep CAD (`68/68` FreeCAD single-solid `.step`, `74` parts, `55` `.3mf`), `4g` structural FEA (`SF >= 2.0`), full-ROM zero-collision proof, 3D hex-key Workbench Assembly & Field-Service Playtest (`PASS`), `14/14` World-I/O audit (`360°` vision/LiDAR/mmWave/thermal/tactile/8× sole FSRs, `Delta BFB0712HH-A` tropical cooling, dual `2.41"` living AMOLED eyes + fixed-chassis `128×128` rear stealth QR OLED behind passive smoked hatch window), and 7 bilingual EN/中文 Programmed Actions.
- **Checkpoint 2 — Un-Cheated Athletic RL & Edge ONNX (FRAMEWORK DONE · GPU TRAINING NEXT):**
  - `9/9` honest un-cheated RL environments (omni-walk, 360° push/wet-tile balance, fall get-up, 90° vertical stairs, flat/box jumps, dojo punching bag, CR7 `"Siuuu!"` spin, obstacle follow), standalone graph-folded ONNX inference (`walk_omni` p99 `0.050 ms`, `push_balance` p99 `0.046 ms`, `<1e-5` parity), and one-command Cloud GPU Training Pack (`entrypoints/training/export_gpu_training_pack.py`).
- **Checkpoints 3 & 4 — Autonomy, Sense-Stimulus Matrix, Priority BT & SG Apartment A\* Nav (DONE):**
  - Zero-`qpos` `ContactSwitchedStateEstimator` (dual-IMU Mahony + leg FK + 8× real sole FSRs + wet-tile slip), Priority Behavior Tree, multi-room Singapore apartment 2D A\* navigation (`mean CTE = 0.03 m`), private-room geofences (`bathroom`, `master_bedroom`), and real `mj_ray` 60 GHz clear-glass balcony braking.
- **Checkpoints 5 & 6 — VLA Bridge, Wrist-Cam Inspection, Local Qwen 2.5 Brain & 3-Pillar Memory (DONE · QWEN READY):**
  - OpenPI/GR00T action-chunking client, live `cam_wrist_inspect_right` pixel verification, LeRobot v2.1 demo recorder, async local **Qwen 2.5 (`qwen2.5:3b` via Ollama)** + Cloud VLM router, 3-pillar SQLite memory, `<30 ms` echo-gated EN/中文/Singlish barge-in, and opt-in Homeostatic Free-Will drives.
- **Checkpoints 7 & 8 — 500 Hz Real-Time OS, Authenticated Web Cockpit & Verification (OS DONE · HARDWARE BUILD NEXT):**
  - Lock-free 500 Hz RT scheduler (`<5 ms` max jitter under `2.0 s` L4 stall), O(1) black-box flight logger + HTML replay, Ed25519 signed A/B OTA rollback, PBKDF2+HMAC Companion Web Cockpit (10 Hz SSE + 360° SVG radar), **32/32 PASS** physics-backed Owner Playtest, and **4/4 PASS** blind Hardware & Software Challenger panels. All unbuilt hardware/GPU/cloud flags stay strictly **fail-closed (`false`)** in `spec/capabilities.json`.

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
├── assets/                 # Shared cross-robot vendor CAD/datasheets & open-source hand/skin reference models
├── config/                 # Global OS rates, security PIN/TTL/lockout & OTA defaults (`default_os_config.json`)
├── data/                   # Multi-robot runtime store partitioned by domain & Pokedex ID (`memory/`, `datasets/`, `telemetry/`, `maps/`, `scans/`)
├── docs/                   # Central Hub (`pokebot.html`) + `README.md` + typed specs (`architecture/`, `decisions/`, `factory/`, `hardware/`, `learning/`, `training/`)
├── embodiments/
│   └── 106_hitmonlee/      # Pokedex-prefixed self-contained robot (`spec/`, `concept/`, `build/`, `policies/`, `renders/`, `reports/`, `showcase/`)
├── entrypoints/            # Categorized one-line launchers (`runtime/`, `training/`, `factory/`, `qa/`) — strict `<verb>_<target>.py`
├── labs/                   # 6 Runnable Robotics 101 Python/MuJoCo Coding Labs (`lab01..lab06`)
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
