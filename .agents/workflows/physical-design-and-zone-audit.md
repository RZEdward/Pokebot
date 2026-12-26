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

## Step 1.5 — Universal 2D Concept Anatomy & Material-Zone Scan (`cli scan-concept`)
Before writing or modifying ANY exterior B-Rep geometry:
1. Author `embodiments/<robot_id>/spec/concept_palette.json` (declaring the robot's CIE-LCh materials, semantic roles including `vfx_non_structural`, and view/alignment zone boxes) + `spec/canonical_pose.json` + `spec/concept_deviations.json`.
2. Run `.venv\Scripts\python.exe -m pokebot.factory.cli scan-concept embodiments/<robot_id>`:
   - Generates `spec/concept_anatomy_spec.json` (pixel-exact millimeter vertical material-run landmarks, bilateral symmetry score, per-zone widths, cross-view Z-reconciliation) and `renders/concept_material_map.png`.
   - Inspect `renders/concept_material_map.png` to verify clean segmentation (zero specular highlight misclassifications).
   - **Drive CAD landmark dimensions directly from `concept_anatomy_spec.json`** (zero hand-guessed heights/widths). Log any unavoidable physical/DFM deviation explicitly in `spec/concept_deviations.json`.

---

## Step 2 — Author & Verify Physical Geometry + Joinery + 3D Zone Locks
1. **True B-Rep NURBS CAD for Hard-Surface Armor & No Potato/Egg Primitives:** Never displace raw AI triangle meshes for smooth metallic armor, visor recesses, hatch grooves, or shoulder ports, and never slice AI meshes across joints/rims. Author crisp chamfered planar facets, smooth curved domes (NEVER use sharp-centered Polylines where the concept is smooth!), panel-line grooves, stepped collars, and perpendicular flat-faced circular pivot bezels in `build123d` with internal structural clearance and real mounting bosses.
   - **Recessed Optics Containment:** Seat glowing eyes/displays flush (`<= 0.3 mm`) on a deeply recessed (`>= 5 mm` chamfered) visor floor, strictly clipped `>= 3 mm` inside the dark visor perimeter (enforced automatically by `assembly_audit.py`).
   - **Socket-to-Insert Coaxial Fit:** Keep inserted talons, claws, horns, or collars at full coaxial root diameter (`<= 0.5 mm` radial clearance) through the full socket mouth before tapering or splaying.
   - **Silhouette-Shadow Overhang Guard:** Inspect lower/upper boundary stations of lofted shells against the 50/50 overlays and preserve smooth G2 overhang roll-unders rather than trusting dark silhouette shadow edges.
2. **Freeze Approved Exterior Zones via 3D Spatial-ROI Locks (`spec/zone_locks.json`):**
   - Before editing any single zone or running internal DFM pocketing, freeze approved exterior zones via `save_zone_locks()` (`p99` bidirectional Chamfer <= `0.40 mm`). Run `verify_zone_locks()` after every build — zero silent regressions!
3. **Fast 3-Second Single-Part Front+Side Overlay (`part_overlay.py`) & Single-Zone Preview (`cli preview-zone`):**
   - **ALWAYS** trace exact Front + Side 2D pixel contours and verify individual sculpted parts (feet, claws, pauldrons, cheek wings, knees) via `pokebot.factory.render.part_overlay.render_part_concept_overlay()` (`~3s` Front + Side 50/50 & Green/Orange/Purple diff) BEFORE launching any multi-minute full-body build!
   - Then run `cli preview-zone embodiments/<robot_id> --zone <zone_id>` (`~20s`) to check shaded lighting & bore/medallion clearance before the full studio pass.
4. **Mandatory Blender `EDGE_SPLIT (34°)` Auto-Smooth & Automated Mechanical Gates:**
   - Apply `EDGE_SPLIT (34°)` to every imported CAD STL.
   - Run `verify_supplier_imports()` (100% single-solid native-mm STEP + `<5%` STEP-vs-STL volume parity + watertight `.3mf` + FreeCAD PASS), `check_zero_floating_connectivity()`, `run_assembly_and_joinery_audit()`, `generate_fastener_schedule_and_manual()` (true pairwise solid-clash + full-MJCF-limit bidirectional ROM sweep + 1-solid spine DFM gate), `run_serviceability_and_maintenance_audit()`, AND the **3D Human Workbench Assembly & Field-Service Playtest** (`cli playtest embodiments/<robot_id>` + `render_playtest_sheet.py` -> `reports/workbench_playtest_report.json`, `reports/workbench_playtest_log.md`, `renders/sheet6_workbench_playtest.png`: anti-ship-in-a-bottle swept part insertion, 3D hex-key shaft+handle tool envelopes, coaxial clearance/tap/insert raycasts, hand pinch-grip clearance, and rigid terminated connector-plug pull-through).

---

## Step 3 — Stage 2.5 Multi-Signal Perceptual Visual Diff Gate & Per-Zone Cycles Audit
1. Run `.venv\Scripts\python.exe -m pokebot.factory.cli visual-diff embodiments/<robot_id>`:
   - Renders calibrated transparent RGBA **Ground-Truth Material-ID**, **World-Space Normal**, and **Matte-Clay Diffuse** orthographic passes (`render_ortho_passes.py`) using `spec/canonical_pose.json`.
   - Computes per-zone **Material-Class IoU**, **World-Normal Geometric Crease detection (`false_crease_pct`)**, **Matte-Clay Interior Edge Recall/Precision/Chamfer**, **Curvature Gradient Cosine**, and **Centerline Landmark Tolerances** -> `reports/visual_diff_gate.json` + 4-panel diff strips (`renders/diff_sheets/zone_<id>_diff.png` + `renders/concept_vs_3d_diff_sheet.png`).
2. Run `zone_audit.py` to render high-resolution Cycles close-ups of **every zone** (`renders/zones/zone_<zone_id>.png` + `renders/zone_audit_sheet.png`).

---

## Step 4 — Two-Pass Stateless Blind Challenger & Human Sign-Off
1. **NEVER reuse an anchored challenger with "did it regress from Round N?"** Always spawn a **fresh, stateless Visual Challenger** with zero previous-round history:
   - **Pass 1 (Pure Blind Visual):** Feed ONLY high-res zoomed Cycles zone strips (`renders/zones/*.png`) + Hero 3/4 turnaround (`sheet1_hero_turnaround.png`). Require an independent per-zone defect list FIRST (no heatmaps or metrics!).
   - **Pass 2 (Heatmap Adjudication):** Then feed the high-res 4-panel diff strips (`renders/diff_sheets/zone_<id>_diff.png`) and require every Red (wrong material / false 3D crease) and Blue (missing concept styling edge) cluster to be classified as `TRUE_DEFECT`, `APPROVED_DFM_DEVIATION`, or `METRIC_ARTIFACT`.
2. Spawn an independent **DFM & Workbench Assembly Challenger** verifying native-mm STEPs, pairwise solid clashes (`0%`), single-piece connected load paths, realistic hollowed custom CAD mass, and reconciled fastener schedules.
3. **MANDATORY FAIL-CLOSED GATE (`cli verify-checkpoint embodiments/<robot_id>`):**
   - Run `.venv\Scripts\python.exe -m pokebot.factory.cli verify-checkpoint embodiments/<robot_id>` -> writes `reports/checkpoint_gate_status.json` with SHA-256 STL/spec fingerprint + live `verify_zone_locks()` + `visual_diff_gate` (including 1D flank-kink & waist-width parity) + `dfm_clearance_audit` + `connectivity`.
   - **NON-ZERO EXIT = HARD STOP:** You may NEVER present an embodiment as "ready for sign-off" or pivot to training/arenas while `checkpoint_gate_status.json` has `ready_for_human_review == false` (unless the user explicitly requests a WIP check). Every approved physical/DFM waiver MUST carry explicit `waive_metrics` in `spec/concept_deviations.json` — zero silent waivers!
4. **HARD STOP before RL:** Present the live Checkpoint Gate Verdict + 4-Panel Diff Sheet + 9-Zone Cycles Audit + Hero Turnaround + Deviation Ledger to the user (leading honestly with any flaws or physical tradeoffs) and wait for explicit human visual sign-off before unlocking `training_authority`.
