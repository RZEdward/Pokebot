# Pokebot Master Goal & Context Pack (Anti-Drift Anchor)

**Last refreshed:** 2026-12-23 (Overnight `/goal` Sprint — Hitmonlee V2 Metallic; Stage 0 & Stage 1 QA PASSED; Batch 1 OCP CAD + Gate 1 PBR rendering active; weekly usage guardrail >= 2% strictly enforced via `agy -p "/usage"`)  
**Workspace:** `C:\Users\ross\Projects\Pokebot` (local worktree; never reset/clean/force-push; leave Ross's FreeCAD GUI **PID 30516** untouched)  
**Training authorization:** `false` (strictly gated on Ross's explicit approval of the complete matched visual body + passed engineering freeze)

---

## 1. Original Goal (Un-Narrowed)
Deliver the **1.35 m faithful, serviceable Hitmonlee digital-twin foundation** through:
1. **Appearance:** Official Hitmonlee reference (`assets/reference_images/hitmonlee-official-color-reference.png`) & Nov 3 render (`design/appearance-v1/render-surface-after.png`) authorities. Preserve brown body, cream bands, white claws, eyes/mask, continuous torso/shoulder curves, and manufacturable finite geometry across front/side/rear/3Q/bent/articulated views.
2. **Materials:** Industrial PA12 rigid shells with fine-textured metallic finish & fixed colours (`design/character-exterior/materials/textured-metallic-pa12-v1.json`), separate structural frame, compliant joint transitions. Physical supplier samples required for finish qualification (never claim qualification from renders).
3. **Practical Body & Servicing:** Structure, actuators, transmissions, power, cameras, mics, speakers, IMU, wiring, cooling behind exterior. Complete shoulders, hips, knees, ankles, feet, and bilateral 3-finger hands (grasping, bracing, striking assessed separately). Verified assembly & replacement paths for batteries, actuators, senses, eyes, and damaged panels.
4. **One Embodiment & Physics:** One editable native CAD assembly → matching CAD-derived MuJoCo visuals/collisions/inertials (relocatable verified bundle) + real **Isaac Sim runtime import & articulation check** (external RTX host). Full reconciled BOM (mass, COM, inertia, actuator limits, contacts, uncertainty).
5. **Approval & Early Learned Motion:** Present complete matched body for Ross's explicit approval **before** training. Then freeze bundle and demonstrate learned standing balance, disturbance response, and initial stepping/slow indoor walking with seeds, configs, hashes, videos, metrics, and failures. Polished HTML review (`docs/design/status/whole-body-integration-review.html`).

---

## 2. Locked Decisions Confirmed by Ross (2026-12-22)
- **Pre-training CAD detail:** Full finite CAD + swept extraction for exterior shells, joint mechanisms/covers, load-bearing structure, hand mechanisms, and major service paths (battery, actuators, eyes/cameras). Verified conservative volumetric/mass/routing envelopes for electronics, connectors, wire runs, cooling channels, and coatings until hardware release.
- **Early motion pass criteria (flat indoor floor, 5 held-out seeds):**
  - Standing: `>= 20 s` upright without falling or exceeding continuous torque limits.
  - Disturbance: `5–15 N·s` lateral & fore-aft torso push sweep (report pass/fail boundary & saturation).
  - Stepping / slow walking: `>= 0.25–0.4 m/s` over `>= 2–3 m` with zero falls + documented failures.
- **Hand grasp & bracing:** Standard **67 mm / 58 g tennis ball** and **80 mm / 350 g rigid cup**. **Actuator direction:** `XC330-T288-T` (`0.92 N·m` stall, metal gears, 23 g, 11.1 V) with `r_spool = 5.0 mm` (`28%` stall on 350 g cup vs. `XL330` at `50–65%`). Bracing uses mechanical joint stops / structural load paths (not servo-held).
- **Mass target:** Pokédex 50 kg ignored; practical target around `~35–45 kg` driven by reconciled BOM & actuator torque margins.
- **Isaac Sim RTX host:** Local machine is Intel Arc only; prepare export locally and flag Ross when ready for external RTX host verification.

---

## 3. Current Authoritative Artifacts
- **Active V2 Metallic Design Authority (Zero `tmp/` dependencies!):**
  - Clean Self-Contained Specs: `embodiments/hitmonlee_v2/spec/{kinematics,actuators,power_thermal_comms,materials,bom_cost_mass,risk_register}.json`
  - Single QA & Sizing CLI: `python -m robot_twin.qa embodiments/hitmonlee_v2` → `embodiments/hitmonlee_v2/reports/stage1-sizing-qa.json` (PASSED: `37.79 kg`, `$14,703` base / `$16,908` all-in w/ 15% spares, all 6 real maneuvers PASS, `13S4P 842 Wh` + `57 V` OVP chopper `+5.4 V` margin).
  - Single-Source Parametric OCP CAD Compiler: `python -m robot_twin.build_v2 embodiments/hitmonlee_v2` → `embodiments/hitmonlee_v2/build/{step/*.step, assets/*.obj, hitmonlee_v2_metallic.xml, build_manifest.json}`.
  - Master V2 Docs: `docs/design/v2-metallic/{README.md, master-architecture.html, master-audit-and-blueprint.md, open-source-research-and-risk-register.md, architecture-and-kinematics.md, materials-and-finish.md}`.
- **Preserved Validated V1 Details Carried Forward Into V2 (Zero Detail Lost):**
  - Eye camera optics: Snell ray-traced `8.5 mm` flat optical window inside curved gloss-black PC visor (upgraded to 350 mm EMI-shielded FFC/coax + downward RealSense D435i closing V1's 3.30 m blind spot).
  - Rear battery & core servicing: `Z=1000` 400 mm `-X` rear-pull battery corridor + staged rear core service (blowers, compute, PDB, OVP resistors, E-stop, M8 upper-spine lifting D-ring).
  - Active 3-finger hands: `8× ROBOTIS XC330-T288-T` Detail-B `4.5 mm` blind-hole forearm cartridge (`60 mm` rear withdrawal), `r_spool=5 mm`, `R_pulley=9 mm`, Shore 40A `mu=0.75` pads (67 mm ball + 350 g cup), `100 N` mechanical extension stops (`0 Nm` backdrive) — upgraded to **`95°+95°` full tight fist clench with real MuJoCo actuators & contact collisions**.
  - Verified software modules: `model_bundle.py`, `rod_linkage.py`, `reconcile_candidate_bill_of_materials.py`, `model_validation.py`, `evidence_snapshot.py`, `training_gate.py`.
- **Baseline contract (unchanged):** `design/character-exterior/body-readiness-contract-v1.json`.

---

## 4. Non-Negotiable V2 Agent-Executed Tooling & Quality Guardrails
1. **Single-Source Parametric BRep (`OCP`):** Build all V2 exterior parts from `design/v2-metallic/v2-spec.json` + `materials-spec-v2.json` using Python `OCP` (OpenCASCADE BRep in `.venv`), exporting identical `.step` CAD solids, exact smooth-normal `.obj` meshes, and exact `BRepGProp` mass/COM/inertia — zero CAD-vs-render drift.
2. **Maintain Real Specs & Materials:** Every part must map to a real material in `materials-spec-v2.json` with realistic wall thickness, coating mass allowance, fastener/insert strategy, and honest `UNQUALIFIED_COUPON_REQUIRED` status until hardware bench testing.
3. **Modular Subsystem-First Micro-Loops:** Build & visually verify one subsystem at a time (`torso_visor`, `waist_pelvis`, `shoulder_arm`, `hand_fingers`, `leg_knee_foot`) before whole-body assembly.
4. **Mandatory 3-Sheet PBR Studio + X-Ray Visual Gate:** Render every build in local Chrome + Three.js `0.180.0` PBR Studio (`v2_pbr_studio.html`) producing 3 clean sheets: (1) Hero Standing 4-view, (2) Full Articulation (deep bend, step, `+85°/+25°` arm raise), (3) Zoomed Joint Close-Ups (shoulder, elbow, hip, knee, `65°` curled hand) + Translucent X-Ray Internal-Fit Overlay + `0.000%` magenta internal-hardware leak check.
5. **Hard 6-Point Self-Critique Before Showing Ross:** Inspect every sheet at high resolution for: flush wrists, clean bent elbows, nested hips (zero popping), single-layer clean shoulders, engineered pin-knuckle curled fingers, and realistic bronze/gunmetal metallic PBR finish. Fix any defect BEFORE presenting.
6. **Engineering & Workflow Discipline:** Pre-screen clearances in Python/`OCP`/MuJoCo BEFORE FreeCAD; one `BelowNormal` (`ProcessorAffinity = 1`) FreeCADCmd worker at a time; Ross's FreeCAD GUI PID `30516` untouched; freeze reports before editing producers; `training_authority: false` strictly locked until Ross explicitly approves the complete V2 digital twin.

---

## 5. Active Queue (Overnight V2 Metallic Sprint — Strict Quota Floor >= 2% Weekly)
- **Stage 0 & Stage 1 (DONE):** Clean `embodiments/hitmonlee_v2/` + `robot_twin.qa` + `master-architecture.html` (all 6 maneuvers, power/OVP/CAN & supplier BOM PASS).
- **Batch 1 (RUNNING):** Build V2 Metallic `OCP` BRep CAD + 3-sheet PBR Gate 1 + strict 6-point visual self-critique & polish passes until museum-grade.
- **Batch 2:** Structural `4 g` impact FEA (`structural_fea_v2.py`), closed-chain `±30°/±20°` dual-pushrod ankle verification (`rod_linkage.py`), DFM/cable-routing/serviceability audit.
- **Batch 3:** Fix all `robot_twin` bugs (`env.py` 0.8 m walk-killer, `locomotion_env.py`, `training_gate.py` fail-closed, `model_validation.py` keyframe), add `sim_to_real.py` (CAN delay, `I²t` thermal, IMU noise, asymmetric critic), and achieve 100% green `pytest` suite.
- **Batch 4:** Freeze native FreeCAD `.FCStd` master (`0.0 mm` readbacks, GUI PID `30516` untouched), package verified relocatable `model_bundle` (`training_authority: false`), run 5 s dynamic standing + push + **clenched-fist & 350 g cup grasp** MuJoCo physics verification + `HumanoidBalanceEnv` dry-run, prepare Isaac RTX handoff, and publish the **Morning Review HTML (`docs/design/v2-metallic/visual-review.html`)** with 0 broken links.
