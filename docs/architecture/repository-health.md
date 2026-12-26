# Pokebot Repository Architecture, Naming & Health Standard

This document defines the **permanent structural contract** for the Pokebot 151-Robot Production Factory. Every rule below is enforced automatically by [`tests/repo_health/test_repo_health.py`](../../tests/repo_health/test_repo_health.py) — PRs or edits that violate any invariant fail CI immediately.

---

## 1. Canonical Top-Level Directory Layout

```text
Pokebot/
├── config/                    # Global OS timing, security PIN/TTL/lockout & OTA defaults
├── data/                      # Multi-robot runtime state, datasets, flight telemetry, maps & scans
│   ├── README.md              #   Retention, privacy & gitignore rules
│   ├── memory/<robot_id>/     #   L4 3-pillar persistent SQLite memory (`memory.sqlite`)
│   ├── datasets/<robot_id>/   #   L3 LeRobot v2.1 + GR00T imitation episodes
│   ├── telemetry/<robot_id>/  #   L0 500 Hz black-box `.npz` flight logs
│   ├── maps/<robot_id>/       #   L2 apartment occupancy grids & private-room geofences
│   └── scans/                 #   Shared real-world iPhone LiDAR / Polycam `.glb`/`.ply` scans
├── docs/                      # Central human hub (`pokebot.html`) + typed markdown specs ONLY
│   ├── pokebot.html           #   Single-page 13-chapter Obsidian Spec v4 hub (ONLY HTML at root)
│   ├── README.md              #   Directory map of all documentation folders
│   ├── architecture/          #   Vision, 5-layer OS, future-proofing, voice pipeline & repo health
│   ├── assets/                #   Generated brand marks & dark hero renders (`106_hitmonlee-*.png`)
│   ├── decisions/             #   Architecture Decision Records (ADRs)
│   ├── factory/               #   151-robot build pipeline & new-robot scaffolding template
│   ├── hardware/              #   Kinematics, materials, CAD toolchain & blueprint audit specs
│   ├── learning/              #   Robotics 101 study notes & dark-Obsidian physics animations
│   └── training/              #   Cloud GPU RL guide & photoreal arena galleries
├── embodiments/               # Self-contained per-robot specs, CAD, sim, policies & showcase
│   └── <NNN_name>/            #   Strictly Pokedex-prefixed (`001_bulbasaur` .. `106_hitmonlee` .. `151_mew`)
│       ├── spec/              #     Single-source JSON specs (actuators, motor_map, capabilities, actions)
│       ├── concept/           #     Locked 4-view orthographic industrial-design masters
│       ├── cad/ & build/      #     CNC `.step`, MJF `.3mf`, STL, MJCF `.xml`, URDF & Isaac `.usd`
│       ├── policies/          #     Trained PPO checkpoints & graph-folded edge `.onnx`
│       ├── renders/ & reports/#     Cycles visual audits, BOM CSV, blueprints, playtest JSONs
│       └── showcase/          #     Curated media gallery (`01_hero_renders`..`05_irl_demos`, `<robot>__<env>__<renderer>__<subject>`)
├── entrypoints/               # Thin user-facing workflow launchers (strict `<domain>/<verb>_<target>.py`)
│   ├── runtime/               #   Live apps: sandbox arena, web cockpit, hub, bench bring-up
│   ├── training/              #   GPU training pack export, RL verify, stimulus & A* demos
│   ├── factory/               #   CAD checkpoint verify, World-I/O audit & Cycles demo renders
│   └── qa/                    #   32-scenario owner playtest & 3D hex-key workbench playtest
├── labs/                      # Standalone Robotics 101 hands-on Python/MuJoCo labs (`lab01..lab06`)
├── src/pokebot/               # Unified 10-package Python codebase (strict zero-cycle Layer DAG)
├── tests/                     # Layer-aligned automated pytest suite (0 loose files at root)
│   ├── repo_health/           #   Repo structure, naming, DAG, cold imports & zero-broken-links
│   ├── factory/               #   CAD, visual diff & World-I/O packaging tests
│   ├── hal_and_os/            #   L0 HAL, wire codecs, OTA, 500 Hz RT isolation, security & web
│   ├── control_and_autonomy/  #   L1 estimator, blender, ONNX, actions & L2 BT/A* navigation
│   ├── cognition_and_sim/     #   L3 VLA, L4 Qwen/memory, Sandbox, arenas, RL & integration
│   └── learning/              #   Automated verification of all 6 Robotics 101 labs
└── tools/                     # Offline & remote-GPU engineering utilities (strict `<domain>/<verb>_<target>.py`)
    ├── training/              #   Standalone Cloud GPU RL trainer & ONNX latency benchmarker
    ├── telemetry/             #   Offline 500 Hz `.npz` -> HTML flight replay exporter
    └── learning/              #   Dark-Obsidian Robotics 101 animation generator
```

---

## 2. Core Structural & Naming Invariants

1. **Pokedex-Prefixed Embodiment IDs (`NNN_<pokemon_name>`):**
   - Every directory under `embodiments/` MUST match `^\d{3}_[a-z0-9_]+$` (e.g., `106_hitmonlee`, `025_pikachu`).
   - Version suffixes (`_v2`, `_final`, `_new`) are forbidden on active embodiment IDs — supersede old work cleanly into `_archive/`.
2. **Clean Root Boundaries (Zero Loose Files):**
   - `docs/` root may contain ONLY `pokebot.html`, `README.md`, and approved typed subfolders.
   - `data/` root may contain ONLY `README.md` and domain subfolders (`memory/`, `datasets/`, `telemetry/`, `maps/`, `scans/`), partitioned by `<robot_id>/` inside each domain.
   - `entrypoints/`, `tools/`, and `tests/` roots may contain ONLY `README.md` and their approved domain subfolders — never loose `.py` files.
3. **`entrypoints/` vs. `tools/` Distinction:**
   - **`entrypoints/<domain>/<verb>_<target>.py`**: Thin, standardized launchers for operating the Pokebot stack locally (`launch_*`, `open_*`, `run_*`, `verify_*`, `render_*`, `export_*`).
   - **`tools/<domain>/<verb>_<target>.py`**: Standalone offline/remote engineering scripts (e.g., Cloud RTX 4090 trainer, ONNX micro-benchmark, offline flight-replay builder, curriculum animation renderer).
4. **Strict Zero-Cycle Import DAG (`src/pokebot/`):**
   - `common` (L0-Base) → 0 sibling imports
   - `factory` (Physical CAD/DFM) → `common` only
   - `hal` (L0) & `hri` (I/O) → `common` only
   - `control` (L1) → `common`, `hal`, `hri`
   - `autonomy` (L2) → `common`, `hal`, `hri`, `control`
   - `cognition` (L3/L4) → `common`, `hal`, `hri`, `control`, `autonomy`
   - `sim` → never `interfaces` or `os`
   - `interfaces` → never `os`
   - `os` → never `tools`
5. **Zero Environment / Legacy Leaks:**
   - Zero `/tmp/`, `Desktop\`, `C:\Users\`, `_archive/`, or legacy `hitmonlee_v2` embodiment IDs in active source, entrypoints, tools, or tests.
   - Zero broken local relative `href` / `src` / `poster` links inside `docs/pokebot.html`.

---

## 3. Running the Health Gate

```powershell
conda activate pokebot
pytest tests/repo_health/test_repo_health.py -v
```
