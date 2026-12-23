# Pokebot Production Factory — Reproducible 151-Robot Engineering Pipeline

> **Start here for the visual step-by-step guide (Stage 0 → Stage 7 with real Hitmonlee V2 images):** [physical-build-pipeline.html](physical-build-pipeline.html) | [physical-build-pipeline.md](physical-build-pipeline.md)

**Purpose:** One standardized, reproducible software & hardware research factory for taking *any* robot embodiment (`embodiments/<robot_id>/`, designed to scale cleanly across the original 151 Pokémon robots) from concept to orderable CNC/3D-print parts, MuJoCo & Isaac Sim digital twins, sim-to-real RL policies, and complete cost/mass/risk accountancy.

---

## Repository Layout

```text
Pokebot/
  assets/                    # Shared vendor CAD/datasheets + official references (reusable across all 151)
  embodiments/               # Self-contained per-robot folders (zero cross-dependencies, zero tmp/ refs)
    hitmonlee_v2/            # Robot #106 — Hitmonlee V2 Metallic (reference flagship implementation)
      spec/                  # Authoritative JSON specs (kinematics, actuators, materials, power, BOM, risks)
      concept/               # Locked 4-view turnaround & A-pose studio renders
      sculpt/                # High-res 3D sculpted master (.glb)
      build/                 # Generated orderable CNC .step, MJF .stl/.3mf, CoACD collisions, MJCF, URDF, USD script
      renders/               # Blender 5.3 multi-pose, close-up & X-ray photoreal review sheets
      reports/               # Automated Stage 1–4 QA JSONs & interactive visual/engineering review HTML
  src/
    pokebot_factory/         # Generic 151-robot factory engine (CAD library, sculpt ops, sim compiler, Blender studio, CLI)
    robot_twin/              # Embodiment-agnostic MuJoCo/Isaac Sim RL training, sim-to-real realism & verification
  tests/                     # Automated pytest regression suite (factory + engineering + sim-to-real)
  docs/
    factory/                 # Factory architecture & onboarding guide for adding robot #001..#151
    design/                  # Per-robot design records & interactive review dashboards
  _archive/v1_legacy/        # Archived V1 FreeCAD sprite-trace experiments (preserved, isolated)
```

---

## Standard 6-Stage Factory Pipeline (`python -m pokebot_factory`)

Every new robot embodiment executes the exact same reproducible stages:

| Stage | Module | Inputs | Outputs & Hard Exit Gate |
|---|---|---|---|
| **Stage 0 — Spec & Accounting** | `robot_twin.qa` | `spec/*.json` | 6-maneuver dynamics, torque/speed margins, power/OVP/CAN bus, supplier-backed BOM (`$`, `kg`), 12-domain risk register (`PASS`) |
| **Stage 1 — Structural FEA & Mechanisms** | `robot_twin.structural_fea_v2` | `spec/` | `4g` impact FEA (`SF >= 2.0`), closed-chain ankle grid (`100%` solved), DFM wall/cable-fill/sensor FOV (`PASS`) |
| **Stage 2 — Track A Parametric CNC Skeleton** | `pokebot_factory.cad_library` | `spec/kinematics.json`, `actuators.json` | Orderable CNC **`.step`** parts (skeleton spines, `RobStride` drums, clevises, pushrods, active 3-finger hands, internal battery/Jetson chassis, precision eye visor) |
| **Stage 3 — Track B Sculpted Hero Armor** | `pokebot_factory.sculpt_ops` | `sculpt/*.glb` | Exact-symmetrized, link-bound, smooth-seam hero armor shells (`.stl`/`.3mf` for MJF PA12) + TPU bellows sleeves fitted over Track A skeleton |
| **Stage 4 — Track C Unified Sim Compiler** | `pokebot_factory.sim_compiler` | Track A + Track B + `spec/` | `CoACD` collision hulls, **MuJoCo MJCF (`.xml`)**, **Isaac Sim URDF (`.urdf`) + OpenUSD converter**, `0` self-collisions across full ROM, `training_authority: false` until visual approval |
| **Stage 5 — Blender Visual Gate & Dashboard** | `pokebot_factory.render_studio` | Compiled assembly | Photorealistic Blender 5.3 review sheets (4-view turnaround, full articulation poses, zoomed face/hand/ankle close-ups, X-ray skeleton) + interactive HTML review dashboard |
| **Stage 6 — Post-Approval Sim-to-Real RL** | `robot_twin` (`sim_to_real.py`) | Approved bundle (`training_authority: true`) | Asymmetric actor-critic PPO with CAN latency, `I²t` thermal derating, IMU noise, backlash/drag, multi-seed evaluation videos & failure logs |

---

## Onboarding a New Robot (e.g., `#107 Hitmonchan` or `#006 Charizard`)

1. Copy `embodiments/hitmonlee_v2/spec/` → `embodiments/<new_robot>/spec/` and update `kinematics.json`, `actuators.json`, `materials.json`, `bom_cost_mass.json`.
2. Generate locked 4-view concept turnaround (`concept/`) → generate 3D sculpted master (`sculpt/*.glb`) via Hunyuan3D / TRELLIS / Rodin.
3. Run:
   ```powershell
   .venv\Scripts\python.exe -m pokebot_factory build embodiments/<new_robot>
   ```
4. Inspect `embodiments/<new_robot>/reports/visual-review.html` and approve visual + mechanical fit before unlocking `training_authority`.
