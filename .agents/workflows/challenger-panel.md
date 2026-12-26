# Workflow — 4-Specialist Stateless Adversarial Challenger Panel (`#001..#151`)

**Applies to:** Every physical embodiment (`embodiments/<robot_id>/`) and arena release BEFORE human sign-off or RL training unlock.

> **Core Principle:** One generalist agent grading its own work ALWAYS develops blindspots and alert fatigue. Every embodiment checkpoint MUST be interrogated by **4 fresh, stateless specialist challengers** (zero prior-round conversation history, zero anchoring) covering **human visual craft**, **perceptual diff rigor**, **physical workbench buildability**, and **downstream sim-to-real/RL/runtime alignment**.

---

## Mandatory Challenger Invocation Rules
1. **Fresh & Stateless ALWAYS:** Never message a previous-round challenger asking *"is this better than Round N?"* Spawn fresh `research` subagents with zero prior history.
2. **Blunt Defects First:** Every challenger MUST lead with `VERDICT: PASS | FAIL` and rank defects by severity (`CRITICAL` / `MAJOR` / `MINOR`).
3. **Zero Silent Rationalization:** Any `CRITICAL` or `MAJOR` defect raised by ANY of the 4 challengers blocks `ready_for_human_review` until either fixed in CAD/code OR explicitly logged in `spec/concept_deviations.json` with human approval.

---

## Specialist 1 — Human Silhouette & Industrial Design Critic (`human_visual_critic`)
**Goal:** Judge the robot strictly like a discerning human product designer (Nintendo / Sony / Apple industrial design bar) — **NO metrics, NO IoU numbers, NO diff heatmaps**!

**Inputs Only:**
- `renders/overlay_3d_vs_locked_front.png`
- `renders/sheet1_hero_turnaround.png`
- `renders/sheet4_lowlight_lighting.png`
- All zoomed Cycles zone strips (`renders/zones/*.png`)

**Mandatory Human-Eye Questions:**
1. *"In the first 3 seconds of looking side-by-side at Concept vs. 3D, what are the top 3–5 areas that jump out as 'off'?"*
2. **Silhouette Flow & Continuity:** Trace every major outer curve (crown → brow → shoulder flare → armpit → waist → pelvis → thigh → knee → foot). Are there ANY abrupt steps, jut-outs, pinched waists, or flat-cut boxy transitions?
3. **Sculptural Definition vs. Lazy Primitives:** Do armor pieces (shoulder caps, cheek hoods, knee shields, hands, boots) have intentional chamfered facets, bevels, and lighting catch-lines matching the concept — or do any look like blank oval soap bars, chopped cylinders, or skinny sticks?
4. **Proportions & Character Charisma:** Do hands/fingers, feet/claws, eyes/brow, and stance convey the exact weight, sharpness, and personality of the concept?
5. **Surface Finish & Night Luxury:** Are reflections rich satin anodized metal with zero washed-out eye glare, zero dark poke-throughs, and zero unintended low-light leaks?

---

## Specialist 2 — Perceptual Diff & Metric Adjudicator (`diff_adjudicator`)
**Goal:** Audit the automated evaluation stack itself so metrics neither cry wolf nor miss real flaws.

**Inputs:**
- `reports/visual_diff_gate.json` & `reports/checkpoint_gate_status.json`
- `renders/concept_vs_3d_diff_sheet.png` & `renders/diff_sheets/zone_*_diff.png`
- `spec/concept_deviations.json` & `spec/zone_locks.json`

**Mandatory Questions:**
1. Classify EVERY significant Red (wrong material / false 3D crease) and Blue (missing concept edge) cluster as `TRUE_DEFECT`, `APPROVED_DFM_DEVIATION`, or `METRIC_ARTIFACT`.
2. Did the 1D flank-smoothness (`d²y/dz²`) and waist/torso width parity checks pass on BOTH left and right sides?
3. Did ANY locked zone in `zone_locks.json` drift beyond `0.40 mm` (`p99`)?
4. Are there ANY metric blindspots where a visible human defect scored green, OR noisy false positives causing alert fatigue that must be fixed in `visual_diff_gate.py` / `concept_scanner.py`?

---

## Specialist 3 — Workbench DFM, Assembly & Hardware Realism Challenger (`dfm_hardware_challenger`)
**Goal:** Verify the robot can actually be machined, printed, wired, bolted together with a hex key, and serviced in real life for `$15k–$20k`.

**Inputs:**
- `renders/sheet3_engineering_closeups.png` (including X-Ray) & `renders/sheet6_workbench_playtest.png`
- `reports/dfm_clearance_audit.json`, `reports/rom_clearance_sweep.json`, `reports/supplier_import_verification.json`
- `reports/serviceability_and_maintenance_audit.json`, `reports/workbench_playtest_report.json`, `reports/workbench_playtest_log.md`
- `reports/fastener_schedule.json`, `reports/order_bom.csv`, `reports/mass_and_load_audit.json`

**Mandatory Downstream Buildability Questions:**
1. **Human Workbench Playtest & Serviceability:** Did `workbench_playtest.py` pass 100% on forward swept part insertion (zero ship-in-a-bottle traps!), 3D hex-key tool-envelope sweeps across every bolt group, coaxial clearance/tap/insert raycasts, XT90-S hand pinch-grip clearance, and terminated rigid connector-plug pull-through across all hollow spines & waist port? Can a human actually reach every fastener, bolt clamshells around the 7075-T6 skeleton, route terminated cables without snagging, and slide out the battery pack cleanly?
2. **Manufacturing Feasibility:** Are 100% of `.step` files native-mm valid B-Rep, 100% of `.stl`/`.3mf` watertight (`>= 3.0 mm` walls), `0%` pairwise solid clashes, and `1` continuous connected spine load path?
3. **Mass, Inertia & Structural Safety:** Does custom CAD + COTS mass stay within `±2%` of the MuJoCo XML inertial model, and do all structural links hold `SF >= 2.0` under `4g` landing/kick loads?
4. **Styling vs. Hardware Conflicts:** Did any new visual styling update (flared shoulder hoods, wide boots, thicker fingers, faceted knees) silently introduce thin walls, unmachinable undercuts, or actuator interference?

---

## Specialist 4 — Downstream Sim-to-Real, Control, Vision & Companion OS Challenger (`downstream_sim_challenger`)
**Goal:** Interrogate how the physical embodiment AND arenas align with every downstream robotics layer (MuJoCo RL, Isaac Sim OpenUSD, RGB-D/LiDAR perception, Voice/Lighting runtime, and real-world street deployment).

**Inputs:**
- `build/<robot_id>_metallic.xml`, `build/build_manifest.json`, `reports/mass_and_load_audit.json`
- `reports/oos_demo_report.json`, `docs/training/arenas_gallery.png`, `docs/training/city_arenas_photoreal_cycles.png`
- `src/pokebot/{hri,control,autonomy}/` & `src/pokebot/sim/`

**Mandatory Downstream Alignment Questions:**
1. **Contact Geometry & Gait Fidelity:** Do the MuJoCo foot sole boxes and CoACD collision hulls match the actual sculpted boot/claw footprint so walking RL neither floats on invisible air nor snags on oversized collision boxes?
2. **Full-ROM Kinematic Clearance:** Across deep crouches, walking strides, kicks, and fist clenches, do the updated shoulder hoods, pauldrons, knee shields, wide boots, or chunky fingers self-collide or limit joint range?
3. **Sensor, Optics & Lighting Alignment:** Do the recessed visor, lower torso lip, or shoulder flares occlude the D435i camera FOV, 360° LiDAR scan plane, or 5W eye torch beam?
4. **Arena Realism & "Zero Liar Terrain":** Do visual textures in MuJoCo arenas (wet rain puddles, yellow Tenji tactile strips, slopes, curbs, stairs) match physical friction (`mu`) and collision geometry 1:1? Are Policies honestly evaluated out-of-sample on unseen seeds/arenas before claiming walking readiness?
5. **Compute & Scale-Out Readiness:** Does the exact same embodiment compile cleanly for CPU MuJoCo today AND preserve 1:1 compatibility for GPU MJX / Isaac Sim OpenUSD tomorrow?
