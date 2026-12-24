# Workflow — Physical Hardware Design, Joinery Triage & Per-Zone Visual Audit

**Applies to:** Every embodiment in `embodiments/<robot_id>/` (`#001..#151`) at **Stage 3–7** BEFORE simulation sign-off or RL training.

> **Core Principle:** The 2D orthographic concept is a visual target, NOT a magical blueprint. By the end of 3D engineering, every single part must be **physically fabricatable, mechanically joinable with real fasteners, articulated without collision, AND visually faithful** to the concept.

---

## Step 1 — Exhaustive Zone Checklist & Sculpt-vs-CAD Triage
Before building or editing 3D parts for `<robot_id>`, create/update:
`embodiments/<robot_id>/spec/zone_checklist_and_joinery.json`

Break the robot into **every distinct anatomical & mechanical zone** (e.g., 8–12 zones for a biped, adapted for quadrupeds/flyers/etc.) and fill out this mandatory decision table for each zone:

| Field | Required Decision |
| :--- | :--- |
| `zone_id` & `label` | Unique `snake_case` ID & human name (e.g. `feet_claws`, `elbows_forearms`). |
| `modeling_track` | **`precision_brep_cad`** (MANDATORY for 100% of hard-surface metallic robots including torso domes/visors/hatches, AND for all feet, claws, hands, fingers, elbows, knees, pelvis rim, collars, linkages, actuator housings) OR **`sculpt_class_a_hollow`** (reserved ONLY for organic/cloth/fur continuous surfaces — must be healed & watertight hollow). |
| `why_this_track` | Explicit engineering justification (why AI sculpt works here OR why manual B-Rep CAD is required to avoid planar cuts/weak joinery). |
| `parts` | Exact list of `.step` / `.stl` / `.3mf` part IDs belonging to this zone. |
| `parent_structure` | Exact rigid load-bearing structural part/link it mounts to (e.g., `ankle_clevis_7075`, `torso_spine_7075`). |
| `fastening_method` | Real hardware joinery (e.g., `4x M5 SHCS + dowel pins`, `2-piece clamshell + 6x M4 heat-set inserts`, `machined groove bellows clamp ring`). |
| `clamshell_or_access` | How a human installs/services it with a hex key (split line, rear hatch, bottom counterbored access). |
| `visual_acceptance_criteria` | Specific visual defects that cause an automatic **FAIL** (e.g. "zero vertical cut wall at toes", "zero diagonal cut at inner elbow", "clean spacing between 3 fingers"). |
| `camera_target_m` & `camera_zoom_m` | 3D world-space focus point `[x, y, z]` and framing radius for automated zoomed Cycles crops! |

---

## Step 2 — Author & Verify Physical Geometry + Joinery
1. **True B-Rep NURBS CAD for Hard-Surface Armor & No Potato/Egg Primitives:** Never displace raw AI triangle meshes for smooth metallic armor, visor recesses, hatch grooves, or shoulder ports, and never slice AI meshes across joints/rims. Author crisp chamfered planar facets, central spine ridges, panel-line grooves, stepped collars, and perpendicular flat-faced circular pivot bezels in `build123d` with internal structural clearance and real mounting bosses.
   - **Recessed Optics Containment:** Seat glowing eyes/displays flush (`<= 0.3 mm`) on a deeply recessed (`>= 5 mm` chamfered) visor floor, strictly clipped `>= 3 mm` inside the dark visor perimeter (enforced automatically by `assembly_audit.py`).
   - **Socket-to-Insert Coaxial Fit:** Keep inserted talons, claws, horns, or collars at full coaxial root diameter (`<= 0.5 mm` radial clearance) through the full socket mouth before tapering or splaying.
   - **Silhouette-Shadow Overhang Guard:** Inspect lower/upper boundary stations of lofted shells against the 50/50 overlays and preserve smooth G2 overhang roll-unders rather than trusting dark silhouette shadow edges.
2. **Mandatory Blender `EDGE_SPLIT (34°)` Auto-Smooth:** Every CAD STL imported into Cycles studio/zone renderers MUST use `EDGE_SPLIT (34°)` auto-smooth so machined chamfers, bevels, and circular medallions render cleanly without shading bruises.
3. **Heal any organic `sculpt_class_a_hollow` zone** cleanly (zero stray spikes, creases, or open cut rims; `>= 3.5 mm` hollow wall; 100% watertight `.3mf`; real parting seam or service hatch).
4. Run the automated gates:
   - `verify_supplier_imports()` -> **100% valid OpenCASCADE B-Rep `.step`**, watertight `.3mf`, FreeCAD `.FCStd` PASS.
   - `check_zero_floating_connectivity()` -> **100% parent–child + armor-to-host PASS**.
   - `run_assembly_and_joinery_audit()` -> **100% zones verified** for complete joinery spec, existing CAD/print files, and watertight/B-Rep validity.

---

## Step 3 — Automated Per-Zone Zoomed Cycles Visual Audit
Run `zone_audit.py` to render high-resolution Cycles close-ups of **every zone** in `zone_checklist_and_joinery.json`:
- Each zone produces a 3-panel comparison row:
  `[1. Locked Concept Zoom]  |  [2. Compiled 3D Main Zoom]  |  [3. Compiled 3D Side/3-4 Zoom]`
- Outputs:
  - `embodiments/<robot_id>/renders/zones/zone_<zone_id>.png`
  - `embodiments/<robot_id>/renders/zone_audit_sheet.png`

---

## Step 4 — Mandatory 10× Macro Pixel-by-Pixel & Adversarial Zone Review
1. **Inspect EVERY individual `zone_<zone_id>.png` at high resolution** (never rely only on a zoomed-out whole-body sheet or global IoU!) — proactively hunting surface finish flaws, wavy/bruised shading, grazing medallion cuts, potato blobs, material sheen mismatches, and clipping across ALL zones.
2. Score every zone explicitly as **`PASS`** or **`FAIL`** against its `visual_acceptance_criteria` AND its `fastening_method`:
   - If ANY single zone fails (e.g., flat-chopped foot, diagonal elbow slice, lumpy fingers, sharp pelvis rim, stray torso spike, impossible assembly), the **entire visual gate is FAIL** — fix it and re-render that zone until `100%` pass!
3. Spawn an independent **Adversarial Visual & Assembly Challenger** subagent to inspect EVERY individual zone close-up (`renders/zones/*.png`) + `assembly_and_joinery_audit.json` and try to fail the build.
4. **HARD STOP before RL:** Present the 9-Zone Zoomed Audit Sheet + Assembly Joinery Summary to the user (leading honestly with any remaining tradeoffs/deviations from 2D concept for physical buildability) and wait for explicit visual approval before unlocking `training_authority`.
