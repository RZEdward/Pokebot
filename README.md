# Pokebot — 151-Robot Hardware, CAD, Companion & RL Production Factory

Production engineering workspace for full-scale physical Pokémon robots (`#001..#151`), led by flagship **Hitmonlee V2 Metallic (`#106`, `1.35 m`, `34-DOF`, `38.955 kg`, `$17,944` live-verified base BOM / `$20,636` SG all-in)**.

- **Headliner Vision & 5-Layer Humanoid Stack:** [`docs/VISION_AND_ARCHITECTURE.md`](docs/VISION_AND_ARCHITECTURE.md)
- **Future-Proofing, Modularity & Expansion Bays:** [`docs/architecture/future-proofing-and-modularity.md`](docs/architecture/future-proofing-and-modularity.md)
- **Central Factory Hub:** [`docs/index.html`](docs/index.html)
- **Visual, CAD & Workbench Playtest Review:** [`docs/design/v2-metallic/visual-review.html`](docs/design/v2-metallic/visual-review.html)
- **Physical Embodiment Pipeline Guide:** [`docs/factory/physical-build-pipeline.html`](docs/factory/physical-build-pipeline.html)
- **Programmed Actions, Arenas & RL Dashboard:** [`docs/training/training-dashboard.html`](docs/training/training-dashboard.html)
- **Bilingual Procurement Playbook (EN + 中文 / Shenzhen → Singapore):** [`embodiments/hitmonlee_v2/reports/procurement_master_sourcing_sg_sz.md`](embodiments/hitmonlee_v2/reports/procurement_master_sourcing_sg_sz.md)

## Milestone Architecture

- **Checkpoint 1 (Physical Embodiment + World I/O + Programmed Actions) — APPROVED & LOCKED:**
  1. **Visuals** — 1:1 locked-concept B-Rep CAD, 9-zone Cycles QA, uniform `1.8 mm` talon reveal, living scalable AMOLED eyes + dead-front `128×128` rear OLED, RGBW halo + 5W TIR torch optics.
  2. **Assemblability** — `15/15` swept insertion, `11/11` hex-key bolt groups, `129` real fasteners, `19/19` torso COTS CAD modules verified with zero spine/battery/pair collisions.
  3. **Serviceability & Tropical Resilience** — `6/6` field-service missions, `7/7` rigid plug pull-throughs, dual `Delta BFB0712HH-A` `15.3 CFM` blowers (`44.5 °C` @ `35 °C` SG outdoor ambient), `8W` anti-fog hysteresis heater + `VisionHealthMonitor`, `200A` BMS + 5 isolated DC-DC rails, IMDA SG `433.92/920–925 MHz` RF E-stop.
  4. **Exportability & Live Procurement** — `66/66` FreeCAD-verified single-solid `.step`, `54` mm `.3mf`, 20-line live-verified EN+中文 supplier BOM, `0.00%` mass parity across BOM/MJCF/URDF (`38.955 kg`), 8 onboard robot cameras (`0%` self-occlusion including right-wrist GPT-Ada inspection cam), 24 world-IO sensors, Isaac Sim OpenUSD handoff.
  5. **Programmed Actions** — Trigger-agnostic, stateful, environment-aware framework (`guard` with staggered orthodox boxing footwork, `hayyaa`, `t_pose`, `crouch`, `dab`, `wave`, `uwu`) with English + Mandarin (中文 / Pinyin) voice & dialogue (`"Hitmonlee, Hayyaa"` / `"飞腿郎，哈呀"` / `"飞腿郎，卖萌"`), pluggable LLM personality, and `EXECUTE_FULL / EXECUTE_REDUCED / REJECTED` safety gating.
- **Checkpoint 2 (Learned Actions / RL) — ACTIVE:**
  - `training_authority: true` unlocked via [`spec/checkpoint1_approval.json`](embodiments/hitmonlee_v2/spec/checkpoint1_approval.json).
  - 9 learned RL skills: natural athletic omni-walk, 360° push/wet-tile balance, autonomous fall get-up, stairs ascent/descent, flat-surface jump & soft landing, box/landing-pad jump, dojo punching-bag strikes & recoil recovery, CR7 `"Siuuu!"` jump-spin-land, and LiDAR/UWB obstacle-avoidance street follow.
  - Visual showcase stack: **Tier 1A** PBR 60 FPS live MuJoCo + **Tier 1B** MuJoCo-to-Blender-Cycles photorealistic physics replay.
- **Checkpoint 3 (Sense → Stimulus → Response Matrix) & Checkpoint 4 (Complex Arenas, Chaining & Multi-Stimulus):** Queued after Checkpoint 2.

## Quick Start (`conda activate pokebot` + `entrypoints/`)

```powershell
conda env create -f environment.yml   # First time only
conda activate pokebot

# Live 60 FPS PBR Interactive Voice Arena (Auto-VAD EN+ZH Mic + Hotkeys 1-7)
python entrypoints/voice_arena.py

# Run 14-Gate World-Interaction Hardware, CAD, 8-Cam Raycast & BOM Audit + Sheet 7
python entrypoints/audit_world_io.py

# Run Checkpoint 1 Programmed Actions MuJoCo Showcase
python entrypoints/run_actions_showcase.py

# Render Pitch-Dark -> Staggered Boxing Guard "Hitmonlee, Activate" Cycles Video
python entrypoints/render_activate_video.py

# Render any MuJoCo Physics Rollout in Photorealistic Blender Cycles (Tier 1B)
python entrypoints/render_demo_cycles.py --help

# Refresh All 4 HTML Portals & Open docs/index.html
python entrypoints/open_hub.py
```

## Repository Structure

```text
Pokebot/
├── entrypoints/            # One-line launchers (`conda activate pokebot` -> `python entrypoints/<script>.py`)
├── environment.yml         # Reproducible Miniconda `pokebot` environment (Python 3.11, MuJoCo, SB3, Whisper, Pytest)
├── src/
│   ├── pokebot/            # Unified 5-Layer Humanoid OS & 151-Robot Factory:
│   │   ├── common/         #   Paths, os_config, capabilities.json & typed EventBus
│   │   ├── hal/            #   Layer 0: MuJoCo & RobStride CAN-FD HALs, wire codecs, BMS/E-stop, Wi-Fi/5G
│   │   ├── hri/            #   Voice wake, echo-gated audio, bilingual dialogue, RGBW/torch, living eyes, OLED QR
│   │   ├── control/        #   Layer 1: Zero-qpos state estimator, folded ONNX runner, 500 Hz blender, 7 actions
│   │   ├── autonomy/       #   Layer 2: World I/O, stimulus matrix, Priority BT, 2D A* nav, clear-glass halt
│   │   ├── cognition/      #   Layer 3+4: OpenPI/GR00T VLA, wrist-cam inspector, Qwen/Cloud VLM, SQLite memory
│   │   ├── sim/            #   Digital twin: Live Sandbox Arena, SG Apartment & photoreal arenas, CP2 RL
│   │   ├── factory/        #   Pure standalone 151-robot CAD, sculpt, Cycles studio, DFM/playtest & exporter
│   │   ├── interfaces/     #   Companion Web Cockpit, 11-chapter docs/index.html builder & portals
│   │   └── os/             #   500 Hz RT scheduler, flight logger/replay, signed OTA, 32-scen playtest & CLI
│   └── robot_twin/         # Sim-to-Real CAN Latency, IMU Noise, Winding I²t Thermal Tracker, Isaac Sim OpenUSD Handoff
├── embodiments/
│   └── hitmonlee_v2/       # Self-contained #106 spec, locked concepts, 66 STEPs, 54 3MFs, MJCF/URDF, policies, renders, reports
├── docs/                   # Central Factory Hub (`index.html`), Visual Review, Pipeline Guide & Training Dashboard
└── tests/                  # Automated unit, physics, runtime & world-IO verification suite (`pytest`)
```

> Historical research notes and earlier prototype studies live under [`docs/design/archive/`](docs/design/archive/) and [`docs/design/README.md`](docs/design/README.md).
