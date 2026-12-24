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
