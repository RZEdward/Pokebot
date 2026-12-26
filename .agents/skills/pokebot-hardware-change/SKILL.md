---
name: pokebot-hardware-change
description: >-
  Propagate physical hardware, CAD, display, actuator, or BOM changes across a
  Pokebot embodiment (#001-#151) without redoing unrelated layers. Use whenever
  modifying B-Rep CAD parts, carapace shells, on-body displays, optics,
  actuators, joints, mass/inertia, or BOM specs on any Pokebot robot.
---

# Pokebot Hardware-Change Propagation Skill

Follow this tiered runbook whenever a physical hardware feature changes on an
embodiment (`embodiments/<robot_id>/`, e.g. `embodiments/106_hitmonlee/`).

Never guess what needs rebuilding and never leave a hardware feature half-wired
(in BOM/software only without physical CAD geometry, or in CAD without updated
STEP/3MF, renders, BOM, and hub docs).

## 1. Classify the Change Tier First

| Tier | Scope | Examples | Touches Physics / RL? |
| :--- | :--- | :--- | :--- |
| **Tier 0** | Display bitmaps, lighting curves, firmware/HRI only | Eye expressions, rear OLED UI, LED dimming | No |
| **Tier 1** | Carapace shell, display pockets, optics mounts, decals (`delta_mass < 1%`, zero joint/link change) | Rear OLED pocket + pogo pins, front AMOLED mounts, louver/visor tweaks | No |
| **Tier 2** | Structural spine, actuator, linkage, joint limits, end-effector, or `delta_mass >= 1%` | Motor swap, pushrod change, hand/foot geometry, battery move | Yes |
| **Tier 3** | New embodiment (`#002-#151`) or full silhouette redesign | New Pokemon concept lock through full build | Yes (full pipeline) |

## 2. Source-of-Truth Files to Keep Synchronized

Check every applicable file before running exports:

1. **Physical CAD (OpenCASCADE B-Rep):** `src/pokebot/factory/cad/torso_brep.py`, `src/pokebot/factory/cad/hitmonlee_builder.py` (or `<robot>_builder.py`)
2. **Zone & Joinery Contract:** `embodiments/<robot_id>/spec/zone_checklist_and_joinery.json`
3. **Hardware BOM & Accounting:** `src/pokebot/factory/accounting.py` and generated `embodiments/<robot_id>/reports/order_bom*.csv`
4. **HRI / Display / Lighting Software:** `src/pokebot/hri/pixel_display.py`, `src/pokebot/hri/lighting_controller.py`
5. **Visual & Hub Interfaces:** `src/pokebot/interfaces/render_oled_showcase.py`, `src/pokebot/interfaces/hub_sections.py`, `src/pokebot/interfaces/site_builder.py`
6. **Showcase Index:** `embodiments/<robot_id>/showcase/README.md`

## 3. Tiered Execution Checklists

Activate `.venv/Scripts/python.exe` for `build123d` CAD builds (`pokebot-factory build`)
and `conda activate pokebot` for simulation, HRI, hub, and pytest gates.
Never kill or touch any open FreeCAD GUI.

### Tier 0 — Display Bitmap / Lighting Only

```
Progress:
- [ ] Update pixel_display.py / lighting_controller.py + hub_sections.py canvas emulator
- [ ] Run HRI unit tests
- [ ] Re-render affected OLED showcase media (if visuals changed)
- [ ] Rebuild docs/pokebot.html and run repo-health test
```

```bash
pytest -k "lighting or world_interaction" -q
python -m pokebot.interfaces.render_oled_showcase
python -m pokebot hub --no-open
pytest tests/repo_health/test_repo_health.py -q
```

### Tier 1 — Carapace, Display Pocket, or Optics Mount Change

**Do NOT redo:** limb/hand/foot CAD, 9 RL environments, ONNX policies, Sandbox
Arena physics, A* navigation, VLA, or Qwen 2.5 brain.

#### Visual Staleness Map (Re-run EVERY script whose view exposes the changed part)

| Changed Zone | Render / Video Scripts That MUST Re-run |
| :--- | :--- |
| **Front Visor / Eyes** | `render_studio.py` (`sheet1/2/3`), `render_lowlight.py` (`sheet4`), `render_zones_blender.py`, `render_oled_showcase.py`, `render_activate_video.py` (if silhouette changes) |
| **Rear Torso / Hatch / OLED** | `render_studio.py` (`sheet1/3`), `render_lowlight.py` (`sheet4`), `render_zones_blender.py`, `exploded_anim.py` (exploded frames + assembly video), `render_playtest_sheet.py` (`sheet6`), `render_oled_showcase.py` |
| **Limbs / Hands / Feet / Joints** | All of the above + `render_rom_proof.py` + `render_mujoco_cycles.py` + MuJoCo showcase clips (Tier 2) |

```
Progress:
- [ ] Step 1: Cut real B-Rep geometry (pockets, bosses, windows, pogo pads) in CAD
- [ ] Step 2: Sync zone_checklist_and_joinery.json, spec/bom_cost_mass.json, and HRI specs
- [ ] Step 3: Run pokebot-factory build (regenerates STEP/STL/3MF, FreeCAD check, DFM, Playtest, BOM, Blueprints, Mass Audit, Studio sheets, Zone Audit & Exploded)
- [ ] Step 4: Re-run affected specialty renders (render_lowlight.py, render_playtest_sheet.py, render_oled_showcase.py)
- [ ] Step 5: Run visual-diff + verify-checkpoint gates
- [ ] Step 6: Inspect ALL updated PNG/MP4 pixels directly (zero clipping, zero floating parts)
- [ ] Step 7: Rebuild docs/pokebot.html and run factory + repo-health pytest gates
```

Exact commands (replace `embodiments/106_hitmonlee` with target embodiment):

```bash
# 1. Automated CAD + STEP/3MF + DFM + Serviceability + Playtest + BOM + Blueprints + Studio + Zone Audit + Exploded
pokebot-factory build embodiments/106_hitmonlee

# 2. Refresh specialty renders exposing torso/displays/playtest + stitch composite sheets
blender --background --python src/pokebot/factory/render/render_lowlight.py -- embodiments/106_hitmonlee
blender --background --python src/pokebot/factory/render/render_playtest_sheet.py -- embodiments/106_hitmonlee
python -c "from pathlib import Path; from pokebot.factory.render.render_lowlight import stitch_lowlight_sheet; from pokebot.factory.render.render_playtest_sheet import stitch_playtest_sheet; r=Path('embodiments/106_hitmonlee/renders'); stitch_lowlight_sheet(r); stitch_playtest_sheet(r)"
python -m pokebot.interfaces.render_oled_showcase

# 3. Sync downstream sim artifacts (undecimated meshes_vis_lod/*.obj, URDF, Isaac USD, 7 arenas & World-IO audit)
python -c "from pathlib import Path; from pokebot.sim.arenas.mesh_lod import ensure_interactive_lod_xml; from pokebot.sim.training.world_io_audit import sync_downstream_sim_artifacts, audit_world_interaction_io; emb=Path('embodiments/106_hitmonlee').resolve(); ensure_interactive_lod_xml(emb/'build'/'hitmonlee_v2_metallic.xml', force_rebuild=True); sync_downstream_sim_artifacts(emb); audit_world_interaction_io(emb, render_sheet=False)"

# 4. Verify perceptual visual diff & fail-closed checkpoint gate
pokebot-factory visual-diff embodiments/106_hitmonlee
pokebot-factory verify-checkpoint embodiments/106_hitmonlee

# 5. Refresh central documentation hub & verify full test suite (zero broken links / DAG / sensor regressions)
python -m pokebot hub --no-open
pytest tests/ -q
```

### Tier 2 — Structural, Actuator, Mass, or Kinematics Change

Run **all Tier 1 steps**, plus the simulation & control parity gates:

```
Additional Tier 2 Progress:
- [ ] Verify MJCF + URDF + Isaac USD export regenerated by pokebot-factory build
- [ ] Verify mass parity (<= +-2.0%) and 4g FEA (SF >= 2.0) in mass_and_load_audit
- [ ] Verify 0 self-collisions across full ROM sweep (rom_clearance_sweep.json)
- [ ] Re-run full simulation, control, autonomy & cognition pytest suites
- [ ] Check whether existing ONNX policies require cloud GPU retraining
```

```bash
pokebot-factory build embodiments/106_hitmonlee
pokebot-factory visual-diff embodiments/106_hitmonlee
pokebot-factory verify-checkpoint embodiments/106_hitmonlee
python -m pokebot hub --no-open
pytest tests/ -q
```

### Tier 3 — Full New Embodiment (`#002-#151`)

Follow `.agents/workflows/physical-design-and-zone-audit.md` end-to-end:
1. Lock 4-view 2D concept art -> `pokebot-factory scan-concept embodiments/<id>`
2. Author `spec/zone_checklist_and_joinery.json` (triage sculpt vs. B-Rep CAD per zone)
3. Build CAD -> `pokebot-factory build embodiments/<id>` -> `visual-diff` -> `verify-checkpoint`
4. Run the 4-Specialist Challenger Panel (`.agents/workflows/challenger-panel.md`) until 4/4 PASS
5. Keep `training_authority: false` until explicit user visual & assembly sign-off

## 4. Mandatory Sign-Off Gates Before Committing

Never report a hardware change as complete until all of these pass:

- [ ] **Real Physical Geometry:** New feature exists in `.step` and `.3mf` (single-solid watertight, FreeCAD import verified) — never Blender-overlay-only.
- [ ] **Zone Locks & Deviation Ledger:** Document any human-approved deviation from 2D concept in `spec/concept_deviations.json` and refresh affected `spec/zone_locks_ref/*.npz` ONLY after human sign-off.
- [ ] **Zero Stale Spec/BOM Drift:** Part names, panel dimensions, and line costs match across CAD, `zone_checklist_and_joinery.json`, `accounting.py` / `order_bom*.csv`, `pixel_display.py`, and `docs/pokebot.html`.
- [ ] **Workbench Playtest 100% PASS:** `workbench_playtest_report.json` confirms swept insertion, 3D hex-key clearance, coaxial taps, and cable-free hot-swap (e.g. blind-mate pogo pins on rear battery hatch).
- [ ] **Visual Inspection Passed:** Opened updated PNG/MP4 directly and checked pixels for clipping, misalignment, inverted UVs, or floating parts.
- [ ] **Repo Health & Layer DAG Green:** `pytest tests/repo_health/test_repo_health.py -q` passes 100% (strict `<robot>__<env>__<renderer>__<subject>` showcase naming, zero hardcoded user paths, zero broken links in `docs/pokebot.html`).
