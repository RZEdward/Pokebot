# Rule 01 — Visual Quality Gate & Zero-Floating Hardware Mandate

**Applies to:** All 3D CAD, sculpting, Blender rendering, concept generation, and visual review work.

## 1. The Visual Bar
- Every exterior review asset is judged against one question: **"Would Nintendo sell this? Would Ross spend $15k–$20k building it in reality?"**
- If the answer is **NO**, **DO NOT rationalize it, DO NOT praise it, and DO NOT ship it as "good enough"** — fix the root cause or report the exact flaw immediately.

## 2. Hard Geometry & Modeling Rules
- **NEVER hand-code sculpted character/industrial-design exterior shells from raw geometric primitives** (`make_sphere`, `make_cylinder`, `make_torus`). Use the 2-track factory split:
  - **Track A (`build123d` CNC B-Rep `.step`):** Internal structural skeleton (`7075-T6`), actuator drums (`RobStride`), gears, pushrods, active finger linkages, fasteners, tolerances.
  - **Track B (Sculpted/SubD Exterior Armor):** Matched directly to the locked concept orthographic views, with clean chamfered seams, recessed visor cavities, and smooth socket transitions.
- **Keep raw internal CNC brackets HIDDEN inside exterior armor & dark-gunmetal joint housings** (visible only in X-Ray mode or deliberate exposed mechanisms like rear ankle pushrods).
- **HARD ZERO-FLOATING-PART GATE:** Every parent–child body pair (torso↔shoulder, shoulder↔upper arm, torso↔waist↔pelvis, pelvis↔hip↔thigh, knee, ankle, wrist, fingers) MUST be verified programmatically for physical engagement (`min_surface_gap <= 0.0 mm`). A build with ANY floating limb or air gap is an automatic **HARD FAIL**.
- **NEVER slice stretchy organic skins into rigid chunks and plug gaps with spheres.** Every rigid armor shell MUST belong to one rigid link and clear full joint ROM without clipping.

## 3. Rendering & Material Realism Rules
- **NEVER render anodized metallic robots in flat-gray EEVEE with no reflection environment.** Metallic finishes require **Blender Cycles** path tracing + a studio softbox reflection environment + real crevice ambient occlusion + subtle brushed-metal roughness variation.
- **ALWAYS run a front-view 50/50 silhouette overlay** comparing the 3D render against the locked concept master (`concept/front_apose_locked.png`) before claiming visual match.
- **ALWAYS inspect every generated image at high resolution before replying** and list defects **first**.
