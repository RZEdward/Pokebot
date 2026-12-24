# Rule 01 — Visual Quality Gate, Physical Buildability & Per-Zone Audit Mandate

**Applies to:** All 3D CAD, sculpting, Blender rendering, concept generation, assembly design, and visual review work across Pokémon `#001..#151`.

## 1. The Visual & Physical Build Bar
- Every robot embodiment is a **real buildable physical machine**, NOT a 2D picture extruded into a 3D toy.
- Every exterior review asset is judged against two non-negotiable questions:
  1. **"Would Nintendo sell this? Would Ross spend $15k–$20k building it in reality?"**
  2. **"Can a human with a hex key actually fabricate, fasten, and assemble every part shown?"**
- If EITHER answer is **NO**, **DO NOT rationalize it, DO NOT praise global IoU numbers, and DO NOT move on to RL** — fix the root cause or report the exact flaws immediately.

## 2. Mandatory Concept-to-Hardware Triage (Before 3D Assembly)
Before assembling 3D meshes for ANY embodiment, you MUST author `embodiments/<robot_id>/spec/zone_checklist_and_joinery.json` dividing the entire body into an **exhaustive anatomical zone checklist** (e.g., Head/Eyes, Torso Rear/Hatch, Shoulders, Elbows, Hands/Fingers, Waist/Pelvis, Hips, Knees/Linkages, Feet/Claws — adapted to the creature's morphology). For EVERY zone, explicitly decide:
1. **Sculpt vs. Precision CAD Triage:**
   - **Hard-Surface Metallic Robots = True B-Rep NURBS CAD Everywhere (`precision_brep_cad`):** NEVER displace raw AI triangle meshes to carve smooth metallic armor domes, eye visor recesses, hatch grooves, or shoulder ports — author true OpenCASCADE B-Rep NURBS CAD (`build123d`, fitted directly to the locked multi-view silhouettes) across ALL exterior armor, joints, end-effectors, linkages, and mating rims.
   - **Track B (`sculpt_class_a_hollow`):** Reserved ONLY for genuinely organic, cloth, or fur continuous surfaces where freeform sculpt curvature dominates — MUST be surface-healed, watertight hollow (`>= 3.5 mm` wall), and have ZERO stray spikes, creases, or raw planar slice walls.
   - **No Potato/Egg Primitives & Never Chop AI Meshes:** NEVER use lazy smooth oval/ellipsoid blobs for palms, fingers, knees, pelvis, or boots, and NEVER chop an AI sculpt with flat planes to make joints or rims. Author crisp chamfered planar facets, central spine ridges, panel-line grooves, stepped collars, and perpendicular flat-faced pivot bezels matching the concept's industrial sharpness.
   - **Recessed Optics & Eye Containment (Hard Code Gate):** Recessed OLED/LED eyes and optical displays MUST sit inside a deeply chamfered socket (`>= 5 mm` recess depth), flush (`<= 0.3 mm`) on the visor floor, and strictly clipped `>= 3 mm` inside the dark visor perimeter (verified automatically by `assembly_audit.py`).
   - **Socket-to-Insert Coaxial Fit:** Any inserted part emerging from a hood or socket (talons, claws, horns, antennae, collars) MUST hold full coaxial root cross-section (`<= 0.5 mm` radial gap) all the way through the socket mouth before tapering or splaying — NEVER taper inside the socket and leave a dark hollow ring gap.
   - **NEVER Hand-Guess Sculpted Armor Coordinates (`part_overlay.py` First!):** For ANY sculpted exterior part visible in the 2D concept (feet, claws, shoulder pauldrons, torso cheek flares, knees), ALWAYS trace the exact Front + Side pixel contours from the locked concept FIRST and verify the part's 1:1 Front + Side overlay via `part_overlay.py` (`~3s`) BEFORE running a full-body build.
   - **Exterior-to-Exterior Zero-Bleed DFM Rule:** `dfm_audit.py` MUST verify `0%` solid intersection between exterior armor and adjacent bellows/shells (e.g., `knee_guard ↔ thigh/shank_bellows`, `foot_bronze ↔ shank_bellows`, `shoulder_pauldron ↔ torso`, `hip_shroud ↔ thigh_bellows`), and every inserted end-effector (talons/claws) MUST seat via a real coaxial mounting shank + tight `<= 0.6 mm` slip-fit matched contoured socket (closed cleanly underneath by the armor plinth — ZERO open rectangular floor cutouts).
   - **Bore-Clearance & Proud Surface-Detail Boss Rules:** Decorative accent fins/cheek wings MUST terminate cleanly clear of circular joint bores so zero triangular sliver or bronze tooth protrudes into a joint socket; circular hub disks/medallions mounted onto sloped curved walls (e.g., outer ankle hubs) MUST project cleanly past the steepest local flank slope so the full 360° chamfer and concentric ring groove remain cleanly visible at 10× macro zoom (NEVER half-buried into a "U" crescent!).
   - **Silhouette-Shadow Overhang Guard:** 2D orthographic silhouette extractors are easily fooled by dark shadows under curved overhangs (ribcages, bellies, chins), creating false 40° straight diagonal chops. Always inspect boundary stations against the 50/50 Front/Side overlays and preserve smooth G2 roll-unders instead of trusting shadowed silhouette edges.
2. **Physical Joinery & Assembly Interface:**
   - Every exterior shell and sub-assembly MUST define its real mounting method: parent load-bearing structure, fastener pattern (M3/M4/M5 bolt bosses, heat-set inserts, dowel pins, clevis pins, bellows retention grooves), split-clamshell parting line (if enclosing a skeleton), tool access, and assembly sequence.
   - Concept deviations are acceptable ONLY when physically necessary for real manufacturability, clearance, or kinematics — and MUST look intentional and industrial-grade, never butchered or accidental.

## 3. Hard Connectivity & Rendering Rules
- **HARD ZERO-FLOATING-PART GATE:** Every parent–child body pair AND every exterior armor-to-host pair MUST pass automated mathematical proximity verification (`connectivity.py`). Zero floating limbs or unseated armor.
- **Hide raw internal CNC brackets** inside exterior armor & machined dark-gunmetal collars (exposed only in X-Ray mode or deliberate exposed mechanisms like rear ankle pushrods).
- **Cycles Studio Only + Mandatory `EDGE_SPLIT (34°)` Auto-Smooth:** NEVER render metallic robots in flat-gray EEVEE with no reflection dome. Always use **Blender Cycles** + studio softbox reflections + AgX AND apply a `CADAutoSmooth` `EDGE_SPLIT` (`34°`) modifier to EVERY imported CAD STL so machined chamfers, bevels, panel-line seams, and circular pivot medallions render razor-crisp without shading bruises or knife-cut artifacts.

## 4. Mandatory Per-Zone Zoomed Visual Audit Gate (Anti-Blindspot Rule)
- **Whole-body IoU ALONE is NEVER sufficient to pass Visual QA.** A `0.87` whole-body score can completely hide butchered feet, jagged diagonal elbow cuts, lumpy hands, or mesh spikes.
- Every build MUST run the automated **Per-Zone Zoomed Cycles Audit** (`zone_audit.py` -> `renders/zone_audit_sheet.png` + `renders/zones/*.png`) rendering high-resolution close-ups of **every single zone** in `spec/zone_checklist_and_joinery.json` side-by-side against the locked concept.
- **Proactive 10× Macro Inspection Across ALL Zones:** ALWAYS inspect EVERY single zone close-up pixel-by-pixel at high resolution (checking surface finish, seam crispness, material sheen, zero grazing medallion cuts, zero potato blobs, and zero clipping) BEFORE presenting to the user, run `assembly_audit.py`, and lead with defects **first**.
- **NEVER advance to RL training** until 100% of zones pass BOTH visual craft AND physical joinery verification AND the user explicitly approves.

## 5. Mandatory Stage 1.5 Concept Scanner & Stage 2.5 Multi-Signal Visual Diff Gate (`#001..#151`)
Binary silhouette IoU is blind to internal material shifts (e.g., over-exposed waist / short pelvis), unwanted CAD creases (e.g., Polyline center ridge on knees), and missing interior styling bevels (e.g., torso cheek bevels). Every embodiment MUST enforce:
1. **Stage 1.5 Pixel-Exact Concept Anatomy Contract (`cli scan-concept` -> `spec/concept_anatomy_spec.json`):**
   - Scan locked orthographic views using border-flood matting (safe for white/pale Pokémon) + CIE-LCh material segmentation with topological specular-highlight repair.
   - Drive vertical material-transition landmarks (`z_torso_bot`, `z_pelvis_top`, `pelvis_width(z)`, wrist/knee widths) directly from `concept_anatomy_spec.json` — NEVER hand-guess magic numbers that drift from the 2D target!
   - Log EVERY intentional physical/DFM departure in `spec/concept_deviations.json`. Zero undocumented visual drift!
2. **Stage 2.5 Ground-Truth Ortho Passes + 4-Signal Perceptual Diff (`cli visual-diff` -> `reports/visual_diff_gate.json` + `renders/diff_sheets/*.png`):**
   - Render Blender RGBA **Flat Material-ID**, **World-Space Normal**, and **Matte-Clay Diffuse** passes (immune to Cycles specular reflection artifacts) using one shared `spec/canonical_pose.json`.
   - Enforce per-zone: **Material-Class IoU**, **World-Normal Geometric Crease Detector** (`false_crease_pct`), **Matte-Clay Interior Edge Recall/Precision/Chamfer**, **Centerline Landmark Tolerances**, and **1D Trunk Flank-Smoothness (`d²y/dz²` kink) + Waist-to-Torso Width Parity** (catches subtle 3–4 mm side steps and pinched waists that area IoU misses).
   - **Hard-Stop Enforcement:** NEVER present a physical embodiment as ready for visual sign-off or pivot to RL/arenas while `visual_diff_gate.json` reports failing targeted body zones or flank/waist mismatches unless every remaining difference is explicitly logged in `spec/concept_deviations.json`.
   - Use **Rigid Trunk alignment (`±2 mm`)** on trunk/waist/pelvis zones so vertical shifts can never hide; use **Articulated local alignment** on limbs while reporting BOTH local fidelity and global drift.
3. **Hard 3D Spatial-ROI Regression Locks (`spec/zone_locks.json`) + Fast Single-Zone Preview (`cli preview-zone`):**
   - Freeze approved exterior surfaces via deterministic 3D Spatial-ROI `p99` Chamfer locks (`<= 0.40 mm`), so editing one zone or pocketing internal DFM mass can NEVER silently break a locked exterior surface.
   - NEVER perform wholesale primitive swaps (e.g., replacing a sculpted torso with a plain `revolve()` or a smooth knee arc with a `Polyline`) without passing `verify_zone_locks()` and `visual_diff_gate`.
4. **4-Specialist Stateless Challenger Panel (`.agents/workflows/challenger-panel.md`):**
   - NEVER ask a reused challenger *"did it regress from Round N?"* — spawn **4 fresh stateless challengers** with zero prior-round history:
     1. **Human Silhouette & Industrial Design Critic** (visuals ONLY — no heatmaps/IoU — hunts top 3–5 human-eye flaws, flank smoothness, armor faceting, proportions, and finish).
     2. **Perceptual Diff & Metric Adjudicator** (classifies every Red/Blue cluster as `TRUE_DEFECT`, `APPROVED_DFM_DEVIATION`, or `METRIC_ARTIFACT` and audits metric blindspots).
     3. **Workbench DFM & Hardware Realism Challenger** (verifies bolt access, `0%` solid clashes, native-mm STEPs, mass parity, and `4g` structural safety).
     4. **Downstream Sim-to-Real, Control & Companion OS Challenger** (questions alignment with MuJoCo contact soles, full-ROM self-collision, D435i/LiDAR FOV, lighting, and zero-liar-terrain city arenas).
