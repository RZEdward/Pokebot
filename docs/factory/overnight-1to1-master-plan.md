# Pokebot Overnight 1:1 Master Execution Plan (`Hitmonlee V2 Metallic #106` & 151-Robot Factory)

**Created:** 2026-12-23 23:02 local  
**Window:** ~8 hours autonomous overnight sprint (`23:00` → `07:00`)  
**Goal:** Deliver a genuinely 1:1 concept-faithful compiled 3D digital twin, verified supplier-orderable manufacturing pack + exploded assembly, link-by-link mass & load parity, verified MuJoCo + Isaac Sim ports, and real trained locomotion/balance/fist-clench policies — backed by a reusable, robust Stage 0 → Stage 10 factory architecture for all 151 robots.

---

## 0. Non-Negotiable Quality Gates & Hard Rules
1. **Zero Hand-Coded Organic Armor Primitives:** Never replace sculpted exterior bronze armor (torso, pelvis, shoulder pauldrons, outer hip caps, elbow cuffs, knee shields, hand dorsal shells, 3-claw feet) with raw Python ellipsoids/boxes. Exterior Class-A armor MUST be sliced/extracted directly from the multi-view silhouette-locked 3D master, hollowed inward (`3.5 mm` wall), with `build123d` CNC `.step` parts strictly inside (internal 7075-T6 skeleton, motor drums, uniform bellows, pushrods, finger hinge pins).
2. **Multi-View Orthographic Silhouette Lock (Not Front-Only!):** Lock the 3D master simultaneously against **Front (`+X`)**, **Left Profile (`-Y`)**, and **Rear (`-X`)** orthographic silhouettes from `concept/turnaround_4view_locked.png` + `concept/front_apose_locked.png`.
   - Hard quantitative gate:
     - **Front Whole-Body IoU >= 0.91** (Upper >= 0.94, Lower >= 0.87)
     - **Side Profile IoU >= 0.88** (torso depth/thickness MUST match side view — zero over-pinched torso!)
     - **Rear View IoU >= 0.89**
   - Hard qualitative gate: **Adversarial Visual QA Challenger Subagent** must inspect high-res side-by-side & 50/50 overlays for Front, Side, Rear, and 3/4 views and sign off `PASS` with zero obvious deviations on torso, eyes, shoulders, pelvis, outer hip caps, elbows, forearms, hands, knees, bellows, or 3-claw feet.
3. **Zero Floating Limbs & Zero Self-Collisions:**
   - `connectivity.py`: `31/31` parent–child joint pairs `<= 2.0 mm` gap (target `<= 1.0 mm`).
   - `sim_compiler.py`: `0` self-collisions across all 6 extreme ROM poses (`standing`, `deep_crouch`, `mid_walk`, `martial_guard_fist`, `balance_kick`, `wide_reach`).
4. **Supplier-Orderable Manufacturing Pack & Mass/Load Parity:**
   - 100% OpenCASCADE `.step` verification, millimetre `.3mf` print pack, native FreeCAD `.FCStd` assembly (without touching user's open FreeCAD GUI).
   - Link-by-link mass, COM, and inertia reconciliation: `|Sim Mass - Physical BOM Mass| <= 2.0%`, COM Z verified against foot support polygon, peak sim joint torques verified against RobStride/XC330 actuator limits & 4g FEA (`SF >= 2.0`).
5. **Real MuJoCo Locomotion Training & Isaac Sim Port:**
   - Train a real athletic walking gait on the **frozen, visually-approved 1:1 body** (target: sustained forward walking `>= 0.35 m/s`, clear alternating swing-foot lift `>= 0.04 m`, `>= 3.0 m` traveled over `10–12 s`, `0` falls — NOT a `0.065 m/s` shuffle!), plus disturbance push recovery (`>= 130 N`) and active 3-finger fist clench + martial squat.
   - Verify Isaac Sim OpenUSD handoff bundle (`URDF`, `meshes/`, `collision/`, `isaac_import_config.json`, `import_to_isaac_sim.py`) matches the exact updated 1:1 meshes and inertias.
6. **Operational Safety:**
   - Never commit `.env` or `_archive/v1_legacy/`.
   - Never touch user's open FreeCAD GUI process.
   - Periodically verify Gemini quota remains safely above `2%`.
   - Maintain a clean sequential **Stage 0 → Stage 10** factory architecture in `src/pokebot/factory/` so robot `#001..#151` can run the exact same pipeline via `python -m pokebot.factory build <embodiment_dir>`.

---

## 1. Phased Execution Plan & Checkpoints

### Phase 0 — Plan Review & Adversarial Challenge (`23:00 – 23:15`)
- Write this plan (`docs/factory/overnight-1to1-master-plan.md`).
- Spawn **Adversarial Plan Challenger Subagent** to audit the plan against the actual repo, current sculpts, and concept views.
- Probe available Hugging Face / open 3D multi-view generators (`TRELLIS`, `Hunyuan3D-2.1`, `Hunyuan3D-2mv`, `Hi3DGen`, `Direct3D-S2`, `TripoSG`) with Ross's `HF_TOKEN`.
- Incorporate Challenger feedback directly into this plan before executing Phase 1.

### Phase 1 — Stage 2 Upgrade: Best Possible 1:1 Multi-View 3D Master (`23:15 – 00:15`)
- Test whether **TRELLIS** (multi-view >4 images — we can even generate 45° intermediate orthographic views with `image-generator` if TRELLIS supports multi-image!) or **Hunyuan3D-2.1 / 2.5** produces an even sharper, higher-detail 3D master than our current `hunyuan2mv_locked_4view_cleaned.glb`.
- Measure objective 3-view silhouette IoU (`Front`, `Side`, `Rear`) of every candidate raw 3D master against `turnaround_4view_locked.png` + `front_apose_locked.png`, plus inspect Cycles renders of each candidate.
- Lock the highest-fidelity 3D master as `sculpt/master_multiview_v3.glb`.
- **Checkpoint 1 Gate:** Raw master mesh cleanly captures torso, brow/eye recess, rear battery hatch + vents, lifting eye, shoulders, pelvis, outer hip caps, elbows, knees, curved hands, and 3-claw feet with zero major missing geometry.

### Phase 2 — Stage 3: True Multi-View Orthographic Silhouette Lock & Class-A Armor Extractor (`00:15 – 02:00`)
- Build reusable `src/pokebot/factory/silhouette_lock.py` (works for ANY of the 151 robots!):
  - Extracts clean orthographic target masks for **Front**, **Side Profile**, and **Rear** from `concept/front_apose_locked.png` & `concept/turnaround_4view_locked.png`.
  - Runs smooth multi-view 3D cage / Laplacian-regularized FFD / slice-coupled `(X, Y, Z)` deformation on the 3D master so **Front width `Y(z)` AND Side depth `X(z)` AND Rear profile** all match the locked concept simultaneously (eliminating the thin-torso pinch completely!).
  - Preserves exact bilateral Y-symmetry (`Y = 0` mirror) and sharp panel seams / rear hatch detail.
- Upgrade `src/pokebot/factory/sculpt_ops.py` (**Class-A Exterior Armor Extraction**):
  - Extract **ALL** sculpted bronze exterior shells directly from the multi-view-locked 3D master (ZERO Python ellipsoids for exterior armor!):
    1. `torso_monocoque_bronze.stl` + exact pixel-traced `visor_gloss_black.stl` + `eyes_glowing_white.stl` (with clean rear hatch seam & lifting eye preserved!)
    2. `pelvis_armor_bronze.stl` (exact inverted-trapezoid crotch & hip socket arches — zero flat cut, zero pinched waist!)
    3. `shoulder_pauldron_left/right.stl` (directly sliced from the locked 3D master, hollowed cleanly over `RS-02`!)
    4. `hip_armor_cap_left/right.stl` (directly sliced from the locked 3D master's outer hip shields, hollowed cleanly over `RS-04` so inner dark semicircular hip dome sits flush with zero gap!)
    5. `elbow_cuff_left/right.stl` (directly sliced from the locked 3D master's curved bronze elbow sleeves!)
    6. `knee_guard_left/right.stl` (directly sliced from the locked 3D master's exact knee shields — zero egg-shaped ellipsoids!)
    7. `hand_palm_bronze_left/right.stl` + sculpted curved bronze phalanx dorsal shells (`finger_prox/dist`, `thumb_prox/dist`) fitted onto our active 95+95° XC330 mechanical finger hinges!
    8. `foot_left/right_bronze.stl` + `foot_left/right_claws.stl` (matching exact concept splayed width & 3 sharp tapered chrome claws!)
  - Keep `build123d` CNC `.step` strictly for:
    - Internal 7075-T6 skeleton (`torso_spine`, `pelvis_bridge`, `thigh/shank/upper_arm/forearm_spine`, `ankle_clevis`)
    - RobStride actuator drums (`RS-04/03/02/00`), dark inner shoulder/hip joint collars
    - Uniform corrugated SLS TPU 90A bellows (waist, upper arm, brushed-pewter forearm, 7-rib thigh & shank matched to exact concept ring thickness & radii!)
    - Live rear dual-pushrod ankle linkages + internal 13S4P battery/Jetson/OVP/cooling stack.
- Upgrade `src/pokebot/factory/visual_qa.py` to compute **3-View Orthographic Visual Fidelity** (`Front`, `Side`, `Rear` IoU + 50/50 blend sheets!).
- **Checkpoint 2 Gate (Adversarial Visual QA Loop):**
  - Render fast 4-view Cycles turnaround (`s1_front`, `s1_hero34`, `s1_side`, `s1_rear`) + **Front AND Side 50/50 overlays**.
  - Spawn a fresh **Adversarial Visual QA Subagent** to inspect high-res images against `front_apose_locked.png` & `turnaround_4view_locked.png`.
  - Iterate until ALL hard visual gates pass: Front IoU >= 0.91, Side IoU >= 0.88, Rear IoU >= 0.89, AND Challenger signs off `PASS` with zero major discrepancies!

### Phase 3 — Stage 4–7: Full Manufacturing Pack, Exploded Assembly, Mass/Load Parity & 12-View Cycles (`02:00 – 03:30`)
- Verify `connectivity.py` (`31/31` pairs <= 2.0 mm) & `sim_compiler.py` (`6/6` poses 0 self-collisions + gravity PD stand).
- Verify `import_verify.py` (`100%` OpenCASCADE `.step`, full millimetre `.3mf` print pack including every Class-A armor shell, native FreeCAD `.FCStd` assembly).
- Run **Link-by-Link Weight, Inertia & Load Distribution Reconciliation** (`src/pokebot/factory/mass_audit.py` — reusable for all 151 robots!):
  - Compute exact physical mass of every CAD `.step` part (`volume × alloy density`), every 3D-printed `.3mf` armor/bellows shell (`hollowed shell volume × PA12/TPU density`), and every COTS line item (`actuators, battery, Jetson, bearings, fasteners, harnesses`).
  - Reconcile per-body masses & inertias directly into `hitmonlee_v2_metallic.xml` and `hitmonlee_v2_metallic.urdf` so **every single link** matches physical BOM within `±2%` (not just total mass!).
  - Compute standing COM `(X, Y, Z)` vs. dual-foot support polygon margin, single-stance stability margin, and static/dynamic peak torque ratios vs. `RS-04 (120 Nm)` / `RS-03 (60 Nm)` / `RS-02 (17 Nm)` / `RS-00 (14 Nm)`.
  - Emit `reports/mass_and_load_audit.json` + load-distribution chart (`renders/weight_load_distribution.png`).
- Render all 12 production Blender 5.3 Cycles views (`sheet1_hero_turnaround.png`, `sheet2_articulation_poses.png`, `sheet3_engineering_closeups.png`) + 6-frame uncropped Cycles exploded-to-assembled animation (`renders/exploded/frame_00..05.png`) + 2D blueprints (`blueprints_index.png`).
- **Checkpoint 3 Gate:** Inspect all 3 sheets + exploded frames + mass audit chart at high resolution; confirm `passed: true` on connectivity, supplier import, 6-pose collision, and `±2%` per-link mass parity.

### Phase 4 — Stage 8–9: MuJoCo + Isaac Sim Port & First Real Athletic RL Training (`03:30 – 06:00`)
- Rebuild validated `hitmonlee_v2_twin_config.json` & Isaac Sim OpenUSD handoff bundle (`build/isaac_usd_handoff/`) on the final frozen 1:1 meshes and reconciled inertias.
- Upgrade `src/pokebot/factory/motion_suite.py` for **real athletic walking RL** (fixing the slow `0.065 m/s` shuffle!):
  - Add explicit **periodic gait phase oscillator** `(sin(phi), cos(phi))` to observation & reward:
    - Alternating left/right swing-foot clearance reward (`z_foot >= 0.055 m` during swing phase!)
    - Forward velocity tracking reward (`v_x -> 0.45–0.65 m/s`) + upright torso (`pitch/roll -> 0`) + zero lateral drift + symmetric hip/knee/ankle stride tracking + energy/smoothness penalty.
    - Train on 4–6 CPU workers with `OMP_NUM_THREADS=1` for **400k–800k+ timesteps** (using checkpoints every 100k steps so we track velocity, stride length, foot clearance, and zero-fall duration objectively — and iterate reward weights if needed!).
  - Retrain/verify **Task 1 (Balance & Push Recovery)** on the final reconciled body (target: `15 s` quiet stand + recover `>= 130 N` torso pushes + measure exact honest failure boundary).
  - Verify **Task 3 (Active 3-Finger Fist Clench, Martial Squat & Guard Strike)** on the final body (`0` self-collisions, full `90°+` finger curl).
  - Render crisp **1280×720 MuJoCo MP4 videos** + updated `motion_keyframes_strip.png` on the final 1:1 cocoa-bronze meshes!
- **Checkpoint 4 Gate:** Inspect `motion_keyframes_strip.png` + quantitative RL metrics (speed, distance, foot clearance, peak joint torques vs actuator ratings, honest failure boundaries).

### Phase 5 — Stage 10: Pipeline Documentation, Full Verification, Final Challenger Sign-Off & Git Push (`06:00 – 06:45`)
- Update `src/pokebot/factory/pipeline_guide.py`, `src/pokebot/factory/dashboard.py`, `docs/factory/physical-build-pipeline.md`, and `tests/test_pokebot.factory.py` for clean sequential **Stage 0 → Stage 10** covering the upgraded multi-view silhouette lock, Class-A shell extractor, per-link mass/load audit, and real trained RL metrics.
- Regenerate:
  - `docs/factory/physical-build-pipeline.html`
  - `embodiments/hitmonlee_v2/reports/visual-review.html` + `docs/design/v2-metallic/visual-review.html`
  - `embodiments/hitmonlee_v2/reports/morning-summary.md`
- Run full `.venv\Scripts\python.exe -m pytest -q` → verify 100% green (`0` failures).
- Spawn final **Adversarial Deliverable Auditor Subagent** to verify every deliverable, file link, visual sheet, and metric.
- Check `git status` (verify `.env` and `_archive/v1_legacy/` are strictly ignored/untracked), commit cleanly, and `git push origin main`.

---

## 2. Adversarial Challenger Audit Incorporation (23:05)

All 5 Challenger findings have been folded into the active execution spec:
1. **Phase 1 Timebox (`<= 20 min` hard cap):** Benchmark `tencent/Hunyuan3D-2.1` (4-view `512` octree), `trellis-community/TRELLIS` (multi-image `multidiffusion`), and `microsoft/TRELLIS.2` (`1024` res) against `hunyuan2mv_locked_4view_cleaned.glb` on raw Front + Side + Rear silhouette IoU & Cycles inspection. Pick the highest-fidelity winner and move immediately to Phase 2.
2. **Occlusion-Safe Multi-View Silhouette Lock (`src/pokebot/factory/silhouette_lock.py`):**
   - Fit **Front `Y(z)` AND Side `X_front(z), X_rear(z)` simultaneously** (eliminating thin torso!).
   - Mask out Side-view occluders (`rear lifting eye` at `Z ∈ [1.15, 1.26]`; hanging arm/hand over pelvis below `Z = 0.72`).
   - Parametrically carve exact pixel-traced **front visor recess**, **glowing U-eyes**, AND **rear battery hatch seam + 4 horizontal vent louvers** from `turnaround_4view_locked.png` panel 3!
3. **100% Watertight Printable 3.5 mm Voxel-SDF Class-A Shell Extractor (`sculpt_ops.py`):**
   - Extract `torso`, `pelvis`, `shoulder_pauldron`, `hip_armor_cap`, `elbow_cuff`, `knee_guard`, `foot_bronze + claws`, and `hand_palm_bronze` directly from the multi-view-locked 3D master (remove ALL Python-ellipsoid overwrites in `hitmonlee_builder.py`!).
   - Hollow every armor part to true uniform `3.5 mm` printable wall via 1.4 mm 3D SDF + explicit internal actuator/flexion clearance subtraction (`RS-04/02/00` + swept 135° knee / 125° elbow / 120° hip corridors) + Taubin smoothing -> guaranteed `is_watertight == True`, real printable volume, zero actuator poke-through!
   - Build sleek spline-lofted tapered dorsal bronze phalanx shells (matched to concept finger silhouette) onto the 12 active XC330 finger hinges.
4. **Factory Infrastructure Fixes (`connectivity.py`, `sim_compiler.py`, `accounting.py`, `import_verify.py`, `urdf_export.py`):**
   - Tighten `connectivity.py` to `max_gap_mm=2.0` + add geom-level outer-armor-to-skeleton attachment check (`<= 1.5 mm`).
   - Replace broken 10-DOF `_emit_hitmonlee_urdf()` with a **generic 151-robot MJCF-to-URDF compiler** exporting all 34 joints, reconciled inertias, visual meshes + materials, and collision hulls 1:1.
   - Fix `accounting.py:40` (`eyes/visor` before `lift/eye`), auto-fit `rubber_sole_pad` from sculpted foot bottom bounds, use CoACD (`3` hulls) for pelvis & strip lifting eye from torso collision hull, and enforce `is_watertight == True` in `import_verify.py` for `.3mf` print parts.
   - Pose-matched multi-view visual QA (`Front/Rear` A-pose vs `Side` profile pose + unoccluded Torso-Only Side IoU >= 0.92).
5. **Real Athletic Walking RL (`motion_suite.py`):**
   - Fix the **180° inverted `_phase_reference_offsets()`** (`step_amp` positive `+0.22 rad`, `lift_amp = 0.45 rad`, synchronized hip-roll pelvis weight shift) and unit-test the closed-loop reference walks `>= 0.25 m/s` BEFORE launching PPO.
   - Add `toe_site` and `heel_site` in MJCF for honest anti-toe-drag foot clearance (`min(toe_z, heel_z) >= 0.04 m`).
   - Wrap 6-worker `SubprocVecEnv` in `VecNormalize`, fix dead velocity gradient at `vx = 0`, train `600k–1.0M` steps (~12–18 min) with 100k eval checkpoints targeting **`mean_vx >= 0.40 m/s`**, **`dist >= 4.5 m` in 12 s**, **`0` falls**, **`>= 0.04 m` true swing clearance**.
