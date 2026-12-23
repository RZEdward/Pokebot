# Pokebot Active Plan, Checkpoints & Success Criteria

**Recorded:** 2026-12-22 (Updated for V6 Visual Rebuild — V5 visual exterior rejected by Ross; V6 Stage 3 visual gate PASSED 100%)  
**Active V6 Visual Rebuild Plan & Guardrails:** `docs/design/status/v6-visual-rebuild-plan-and-guardrails.md`  
**V6 Stage 3 Visual Gate Receipt (PASSED):** `tmp/whole-body-integration-v2/v6-visual-prototype/visual-gate-r3/frozen-report.json` (`nskin=0`, standing IoU `0.9951–0.9982`, bent IoU `0.9791`, PBR Studio RGB MAE `0.58–0.90/255` standing / `4.96/255` bent, `0.000%` full-body leak)  
**Retained Internal/Service CAD Reference:** `tmp/whole-body-integration-v2/standing-body-v5-r5/standing-body-v5-NOT-APPROVED.FCStd` (internal envelopes, rear/battery/forearm serviceability retained; exterior shells superseded by V6)  
**Baseline contract (retained unchanged):** `design/character-exterior/body-readiness-contract-v1.json`  
**Training authorization:** `false` (strictly gated on Ross's explicit visual approval of the complete V6 matched body in `docs/design/status/whole-body-integration-review.html`)

---

## 1. Confirmed Scope Decisions (2026-12-22)

1. **Pre-training CAD detail:** Full finite native CAD + swept extraction checks for exterior shells, joint mechanisms/covers, load-bearing structure, hand mechanisms, and major service paths (battery, actuators, eyes/cameras). Verified conservative volumetric, mass, and routing envelopes for electronics, connectors, wire runs, cooling channels, and coatings until hardware release.
2. **Early motion acceptance targets (flat indoor floor, 5 held-out seeds, post-approval frozen bundle):**
   - *Standing:* >= 20 s upright without falling or exceeding continuous actuator torque limits.
   - *Disturbance response:* Measured lateral and fore-aft torso push sweep (5–15 N·s impulse), recording pass/fail boundary, saturation, and failures.
   - *Initial stepping / slow walking:* Controlled forward stepping/walking (>= 0.25–0.4 m/s over >= 2–3 m) with zero falls and documented failure cases.
3. **Hand grasp & bracing benchmarks:**
   - *Grasp objects:* Standard tennis ball (67 mm OD, 58 g) and rigid cup (80 mm OD, 350 g), evaluating `XC330-T288-T` vs. `XL330-M288-T`.
   - *Bracing:* Designed around mechanical joint stops / structural frame load paths so bracing loads do not back-drive micro-servos.
4. **Total robot mass target:** No artificial Pokédex mass ceiling; keep total mass as light as practical around ~35–45 kg driven by reconciled BOM/CAD and actuator torque margins.
5. **Isaac Sim RTX host:** Complete all local CAD, MuJoCo, and USD/MJCF preparation locally; flag Ross when the export package is ready to run on an external RTX machine he authorizes/provides.

---

## 2. Active Session Goal & Checkpoints (Session 1)

**Goal:** Advance the two highest-priority physical-integration blockers on V3 (physical shoulder closure and forearm convergence drive hardware) while completing a full coordinate/interference audit of V3 against battery extraction, lower-body/ankle studies, and hand covers.

| Checkpoint | Deliverable | Status & Verified Receipt |
| --- | --- | --- |
| **C1. Plan & Live Readiness Baseline** | `docs/design/status/gemini-milestones-and-criteria.md` | **DONE** — 5 decisions locked; 12-gate live readiness table synced without mutating `body-readiness-contract-v1.json`. |
| **C2. Track A — Physical Shoulder Closure** | `tmp/torso-native-surface/faired-crown-v2/port-surround-v1/closure-v3/bilateral-shoulder-closure-v1-NOT-FOR-MANUFACTURE.FCStd` + `closure-v3/frozen-report.json` + `closure-v3/render/shoulder-closure-comparison.png` | **DONE (30-pose bilateral pass)** — `ContouredShoulderSurround` (`|Y|<=272 mm`, `104.4/104.7 g`) + `CapOverlapLeaf` (`R=78.2..80.2 mm`, `23.4 g/side`) pass 0 mm³ standing & 30-pose overlaps (`min_cap_to_rim = 8.09/8.06 mm`, `0.0 mm` readback error). Standing gap cut 50.4% (`19,494 → 9,675` px). Failing trials `closure-v1`/`v2` retained. Upper cap mouth at `+25°` outward yaw still requires a short compliant collar or upper cap-root baffle in Session 2. |
| **C3. Track B1 — V3 Whole-Body Compatibility & Battery Audit** | `tmp/whole-body-integration-v2/v3-compatibility-audit-v1/frozen-report.json` | **DONE** — Full V3 inventory (695 objects: 622 finite solids, 6 display buffers). Proved old `Z=800` battery spec collides with V3 hip pitch motors (`246,165 mm³`), while V3 *already* holds the relocated R3 battery pack (`ComparisonPart179` + 24 cells + tray at `[-45, 0, 1000] mm`) directly behind `ServiceCoreRearPanel` (`Z=[910, 1200]`). Mapped V3 wrist/hand, hip, knee, ankle, foot, and eye bounds. |
| **C4. Track B2 — Forearm Drive Hardware & Service** | `tmp/whole-body-integration-v2/hand-drive-fit-v1/forearm-drive-hardware-v2/forearm-convergence-drive-hardware-NOT-FOR-MANUFACTURE.FCStd` + `forearm-drive-hardware-v2/frozen-report.json` + `forearm-wider-hatch-v1/visual/rear-seam-closeup.png` | **DONE (100% bilateral pass)** — Added clamp ears, 2× M2 clamp bolts, 4× M2 motor screws into 2.4 mm tapped bosses, 6 straight driver corridors, Ø16/13 mm output spool (`3.67/3.61 mm` hatch gap), wrist-bound tendon corridor, 3.4 mm micro-plug (`1.92/1.99 mm` wrap gap), and proximal harness. `0 mm³` overlaps across standing, closed hatch, motor withdrawal, and 60 mm hatch extraction; 22/22 readbacks pass (`7.58 g/side` Al+PA12). Failing `v1` archived. |
| **C5. Combined Milestone Review** | Updated `gemini-milestones-and-criteria.md` + Session 1 summary | **DONE** — All hashes verified on disk; Session 2 promotion (`standing-body-v4`), upper-mouth compliant shoulder collar, battery rear-panel extraction check, and hand cover/transmission integration queued. |

---

## 3. Live 12-Gate Readiness Audit (Mapped to `body-readiness-contract-v1.json`)

| Gate ID | Status | Latest Verified Receipt | Remaining Gap |
| --- | --- | --- | --- |
| `appearance` | `STAGE_3_VISUAL_CHECKPOINT` | `v6-visual-prototype/visual-gate-r3/frozen-report.json` (`compare-satin-arms-down-full.png`, `compare-satin-bend-full.png`, `v6-mujoco-8view-sheet.png`: `IoU 0.995–0.998`, `RGB MAE 0.58–0.90/255`, `0.000%` leak) | Ross Stage 3 eye check → Stages 4–5 FreeCAD & V6 bundle promotion → final explicit approval. |
| `materials` | `PRE_HARDWARE_SPEC` | `design/character-exterior/materials/textured-metallic-pa12-v1.json`, `frozen-bom-mass-ledger-v5-r2.json` (coating & compliant-joint mass allowances) | Physical supplier PA12 master samples & coating coupons (hardware phase). |
| `mechanical_body` | `PASSED_PRE_TRAINING` | `standing-body-v5-r5/frozen-report.json` (`0.0 mm³` overlaps, 17 finite exterior shells + 12 finger covers + 4 shoulder closure solids + 26 forearm v5 parts + 10 torso envelopes, 27/27 readbacks) | Physical fasteners/retaining clips for compliant joint sleeves (hardware phase). |
| `hands` | `PASSED_PRE_TRAINING` | `forearm-drive-hardware-v5/frozen-report.json`, `hand-covers-v3-refit-v4/frozen-report.json`, `hand-grasp-bracing-v2/frozen-report.json`, `standing-body-v5-r5/frozen-report.json` (4 split palm shells) | Bench pull/slip qualification of tendons & Shore 40A pads (hardware phase); striking explicitly unqualified. |
| `clearance` | `PASSED_SAMPLED_CONTINUOUS_RUNNING` | `closure-v4-tabbed-r2/frozen-report.json` (30/30 bilateral poses), `compliant-collar-screen-v3/frozen-report.json`, `standing-body-v5-r5/frozen-report.json`, CAD hip stops (`±8°` yaw, `-6°..+14°` roll) | Background `continuous-surround-v2` 9,500 deg² proof completing. |
| `servicing` | `PASSED_PRE_TRAINING` | `standing-body-v4/frozen-report.json` (360-obstacle `Z=1000` battery extraction `2.00 mm` gap), `standing-body-v5-r5/frozen-report.json` (staged fan/compute/PDB/eye extraction), `forearm-drive-hardware-v5/frozen-report.json` (8/8 60 mm withdrawals) | Physical harness disconnect & tool ergonomics (hardware phase). |
| `bom_physics` | `PASSED_PRE_TRAINING` | `unified-digital-twin-v5/frozen-bom-mass-ledger-v5-r6.json` (`37.312 ± 0.363 kg`, exact 3D Parallel Axis Theorem per-link COM/inertia, vendor continuous/peak torque-speed limits, 3 s dynamic stability `0.73°` tilt / `8.8%` peak torque / `3000/3000` contacts) | Physical weigh-in & inertia verification (hardware phase). |
| `one_embodiment` | `PASSED_PRE_TRAINING` | `unified-digital-twin-v5/verified-bundle/` (`package_model.py verify` PASS, digest `5b01dfbbff18...`, `validate_model()` + 200-step `HumanoidBalanceEnv` PASS, 100% finite CAD-derived visuals, separate collision primitives) | Keep bundle frozen once Ross approves. |
| `isaac` | `BLOCKED_EXTERNAL_HOST` | `isaac-export-v1/ISAAC_RTX_HANDOFF.md` + `verify_isaac_import_rtx.py` + bundled model copy | Run `verify_isaac_import_rtx.py` on Ross-authorized external NVIDIA RTX host (local machine is Intel Arc only). |
| `approval` | `AWAITING_STAGE_3_CHECKPOINT` | `tmp/whole-body-integration-v2/v6-visual-prototype/visual-gate-r3/frozen-report.json` | **Waiting for Ross's Stage 3 visual sign-off before Stages 4–5 FreeCAD/bundle promotion and final pre-training approval.** |
| `early_motion` | `GATED_ON_APPROVAL` | `robot_config_hitmonlee_v5.json` (`training_authority: false`) | Immediately launch 5-seed PPO standing (`>= 20 s`), `5–15 N·s` push sweep, and slow walking (`>= 0.25–0.4 m/s`) once Ross approves! |
| `delivery` | `IN_PROGRESS` | `docs/design/status/whole-body-integration-review.html` (refreshed for V5 visual approval) | Final post-training video/metrics/link/hash audit at completion. |

---

## 4. Execution Efficiency Protocol & Multi-Session Roadmap (Added 2026-12-22)

### Execution Rules (Avoiding Brute-Force Slowdowns & Silent Bugs)
1. **Pre-screen before OpenCASCADE:** Always bound clearances, trajectories, and forces in Python/NumPy or MuJoCo first (seconds), then run ONE targeted native FreeCAD build & verification instead of 300+ trial native sweeps.
2. **Primary vendor PDFs + zero-exclusion collision checks:** Verify mounting hole depth/type, connectors, and envelopes directly against cached vendor drawings (`assets/vendor/`) before modeling hardware, and never exempt a non-fastener solid from overlap checks against its mating package.
3. **Tight continuous-sweep bounds:** Never run `native_rotational_domain` with an inflated AABB corner radius when the actual solid radius is much smaller; split tight high-pitch zones from wide-gap low-pitch zones so continuous proofs close in under a minute.
4. **One `BelowNormal` FreeCAD worker at a time + parallel Python/MuJoCo work:** Keep CPU light and GUI PID 30516 untouched while running analysis, rendering, and documentation in parallel.
5. **Freeze failures before editing producers:** Retain every failing receipt in its own versioned folder and promote verified batches into numbered master assemblies (`standing-body-v4`, `v5`, ...).

### Sessions 2–5 Master Roadmap
- **Session 2 (Active):**
  - `S2.1`: Fix Session 1 self-audit bugs in `forearm-drive-hardware-v3` (Detail-B/A blind X330 mounting + zero-exclusion `HarnessInstalled`/`PlugServiceCorridor` clearance).
  - `S2.2`: Exact native Boolean audit of V3's `Z = 1000 mm` battery pack (`ComparisonPart179`), tray, `v1_bilateral_yaw_carrier_bridge`, and `ServiceCoreRearPanel` extraction.
  - `S2.3`: Smooth `ContouredShoulderSurround` + **100% continuous rotational proof** (zero unresolved cells) + physical `CapOverlapLeaf` attachment tabs + upper-mouth compliant collar screen.
  - `S2.4`: `XC330-T288-T` vs. `XL330-M288-T` grasp/torque selection (67 mm/58 g ball, 80 mm/350 g cup) + V3 standing coordinate refit & clearance check of the 6 finite finger covers.
- **Session 3 — Whole-Body V4 Integration & Lower Body:**
  - Promote verified shoulder closure + forearm drive hardware + finger covers into `standing-body-v4`.
  - Resolve V3/V4 battery hatch/bridge conflicts, lower-body finite PA12 exterior shells (lower torso/hip transition, thigh/knee/shin bands), R3 hip + ankle `v6` promotion, bilateral leg clash fixes, and eye/camera/mic/speaker/IMU service paths.
- **Session 4 — Unified Digital Twin, BOM & Visual Approval Freeze:**
  - Reconcile complete per-link BOM, mass, COM, inertia, actuator torque-speed/duty limits, and contact parameters.
  - Generate one relocatable verified MuJoCo model bundle replacing legacy `humanoid_28dof` physics; update `whole-body-integration-review.html` + PBR studio captures for **Ross's explicit visual approval**.
- **Session 5 — Post-Approval Isaac RTX & Early Learned Motion:**
  - Run actual Isaac Sim import & articulation verification on Ross-authorized external RTX host.
  - Train & evaluate 5-seed standing (>= 20 s), 5–15 N·s push sweep, and slow indoor walking (>= 0.25–0.4 m/s over >= 2–3 m) on the frozen approved bundle; publish videos, metrics, and failure reports.
