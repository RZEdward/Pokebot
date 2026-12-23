# V1 Legacy Archive (`_archive/v1_legacy/`)

Archived on 2026-12-23 when Pokebot migrated to the clean, scalable **`pokebot_factory`** 151-robot production architecture (2-track hybrid `build123d` CNC skeleton + AI-sculpted/Blender hero armor + `CoACD` → MuJoCo & Isaac Sim).

## What Is Preserved Here (Nothing Deleted)
- `tools/cad/` — 464 legacy V1 FreeCAD/sprite-trace scripts
- `tools/experiments/` — 268 legacy V1 scratch experiments
- `tools/v2_metallic/` — early superseded raw-primitive `OCP` scripts
- `src/build_v2_primitive_prototype.py` — early superseded primitive exterior script
- `design/` — legacy V1 FreeCAD/mesh/render artifacts
- `tests/` — V1-specific `tools/cad/` & `tools/experiments/` tests

## What Remains Active in Root
- `assets/` — Shared vendor STEP files, datasheets (`ROBOTIS XC330`, `Yale OpenHand`, `Ruthex`, `THK`, `Raspberry Pi Camera`), and official references reused across all embodiments
- `src/pokebot_factory/` — Generic 151-robot design, CAD, sculpt, sim-porting, visual QA, and accounting factory
- `src/robot_twin/` — Fixed, embodiment-agnostic MuJoCo/Isaac Sim RL training & sim-to-real evaluation runtime
- `embodiments/` — Self-contained robot specs, CAD `.step`, MJF `.3mf`/`.stl`, MuJoCo/URDF/USD bundles, and QA reports (starting with `#106 hitmonlee_v2`)
