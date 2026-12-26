# Rule 03 — 151-Robot Production Factory Architecture & Naming Conventions

**Applies to:** All repository organization, new files, and onboarding of Pokémon `#001..#151`.

## 1. Canonical Repository Structure
```text
Pokebot/
├── AGENTS.md / .agents/      # Mandatory agent rules & quality gates
├── src/
│   ├── pokebot/              # Unified 151-robot factory (`factory/`) & 5-Layer OS (`common/`, `hal/`, `hri/`, `control/`, `autonomy/`, `cognition/`, `sim/`, `interfaces/`, `os/`)
│   └── robot_twin/           # Embodiment-agnostic RL, sim-to-real & Isaac Sim OpenUSD runtime
├── embodiments/<robot_id>/   # Self-contained per-robot workspace (e.g., 106_hitmonlee)
│   ├── spec/                 # 6 authoritative JSON specs
│   ├── concept/              # Locked visual references only (`_drafts/` for superseded images)
│   ├── sculpt/               # High-res 3D master meshes (.glb)
│   ├── build/                # step/, meshes/, collision/, <id>.xml, <id>.urdf, isaac_usd_handoff/
│   ├── renders/              # Blender visual review sheets (`sheet1_*`, `sheet2_*`, `sheet3_*`)
│   └── reports/              # visual-review.html, order_bom.csv, order_manifest.json, blueprints/
├── assets/                   # Shared vendor CAD/datasheets & official refs reused across all 151
├── docs/                     # factory/ standard + design/<robot_id>/ records
├── tests/                    # Automated pytest regression suite (always 100% green)
├── tools/                    # Cloud GPU training, ONNX benchmarking & flight replay utilities
└── _archive/                 # Preserved legacy experiments (never imported by active code)
```

## 2. Clean Naming Guidelines (Consistent, Adaptable Across 151 Morphologies)
- **Python modules & functions:** `snake_case.py` (clear noun/verb names, e.g., `cad_library.py`, `sim_compiler.py`).
- **Embodiment folders:** `snake_case` (e.g., `106_hitmonlee`, `107_hitmonchan`, `059_arcanine`).
- **Locked concept files:** Keep clean canonical names at top of `concept/` (`front_apose_locked.png`, `turnaround_4view_locked.png`, plus individual view plates as needed) and move intermediate drafts into `concept/_drafts/`.
- **CAD & mesh parts:** Descriptive `snake_case` names indicating subsystem, part, and material/side (e.g., `thigh_spine_7075.step`, `foot_right_bronze.stl`, `rs04_drum_y.step`).
- **No scratch pollution:** Keep experimental/obsolete artifacts out of repo root and `tmp/`; archive cleanly into `_archive/`.
