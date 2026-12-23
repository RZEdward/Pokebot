# Hitmonlee V2 — Metallic Mechanical-Joint Edition

**Status:** Active Design Authority — **FULL 1.35 m 30-DOF DIGITAL TWIN BUILT & READY FOR VISUAL APPROVAL**  
**Training Authorization:** `false` (strictly fail-closed; gated on Ross's explicit visual approval of [visual-review.html](visual-review.html))  
**Design Intent:** Build a 1.35 m physically manufacturable, genuinely serviceable Hitmonlee robot with **brushed satin-bronze armored shells, dark gunmetal anodized mechanical joint drums, dark charcoal corrugated limb/waist bellows, precision Nintendo-accurate gloss-black eye visor with glowing white almond eyes, waist-integrated Intel RealSense D435i, and brushed silver claws** — built via the reusable **Pokebot 151-Robot Production Factory** (`src/pokebot_factory/`).

---

## V2 Specifications & Documentation Index

| Document / Spec | Purpose | Status |
|---|---|---|
| [visual-review.html](visual-review.html) | **Visual & Engineering Approval Portal:** All 3 Blender 5.3 photoreal sheets (4-View Turnaround, Articulation, Close-Ups + X-Ray), 2D blueprints, 6-pose zero-collision QA & full orderable parts registry | **READY FOR ROSS APPROVAL** |
| [master-architecture.html](master-architecture.html) | **Interactive Master Dashboard:** Dynamic 6-maneuver sizing, power/OVP/CAN, full supplier-backed Cost/Mass BOM (`$14.7k` / `37.8 kg`), and 12-domain risk register | **Active (Stage 1 PASS)** |
| [../../factory/README.md](../../factory/README.md) | **Pokebot 151-Robot Production Factory:** Reusable pipeline architecture for scaling from `#106 Hitmonlee` to all 151 Pokémon | **Active (Verified)** |
| [agentic-3d-cad-toolchain-research.md](agentic-3d-cad-toolchain-research.md) | **2025–2026 Agentic 3D & CAD-to-Sim Research:** 2-track split (`build123d` CNC skeleton + Image-to-3D/Blender armor + `CoACD` → MJCF/USD) | **Active** |
| [master-audit-and-blueprint.md](master-audit-and-blueprint.md) | Full Keep-vs-Fix Audit of all V1/V5/V6 work + Clean-Slate V2 Real-Build Master Plan | **Active** |
| [open-source-research-and-risk-register.md](open-source-research-and-risk-register.md) | Unitree G1 / K-Bot / Berkeley Humanoid Lite / RobStride RS benchmarks & 12-domain physical risk register | **Active** |
| [architecture-and-kinematics.md](architecture-and-kinematics.md) | Joint-by-joint motion, flex envelopes, actuator packaging, ROM limits, and service paths | **Active** |
| [materials-and-finish.md](materials-and-finish.md) | Manufacturable materials, coatings, wall thicknesses, fasteners, contact pads, and supplier qualification gates | **Active** |
| [embodiments/hitmonlee_v2/reports/order_bom.csv](../../../embodiments/hitmonlee_v2/reports/order_bom.csv) | Procurement-ready supplier BOM (`$14,703` base / `$16,908` all-in) + `order_manifest.json` + 48 2D blueprints | **Active (Exported)** |

---

## V2 Execution Phases & Gates

| Phase | Deliverable | Hard Exit Gate | Status |
|---|---|---|---|
| **Phase 0** | Clean V2 doc tree, self-contained specs (`embodiments/hitmonlee_v2/spec/`), Stage 1 sizing/BOM/power QA + Stage 2 `4g` FEA & `117/117` closed-chain ankle | All specs, 6-maneuver margins, `37.8 kg` mass, `$14.7k` BOM & `4g` FEA PASS | **DONE** |
| **Phase 1** | Archive V1 legacy to `_archive/v1_legacy/`, build reusable **`pokebot_factory`** 151-robot framework (`cad_library`, `sculpt_ops`, `sim_compiler`, `accounting`, `blueprints`, `render_studio`, `dashboard`) | Single CLI `python -m pokebot_factory build embodiments/<id>` verified | **DONE** |
| **Phase 2** | Full 1.35 m 30-DOF Hitmonlee V2 Metallic (`43` CNC `.step` parts + symmetrized sculpted armor + Nintendo-accurate eyes + `CoACD` MuJoCo `.xml` & Isaac Sim `.urdf`/OpenUSD handoff + 3-pass Blender visual polish) | `0` self-collisions (6/6 poses), stable dynamic PD stand, `37.96 kg` parity, 48 2D blueprints | **DONE (Awaiting Ross Visual Approval)** |
| **Phase 3** | Fixed & genericized `robot_twin` RL/sim-to-real runtime (`sim_to_real.py`, `isaac_export.py`, fail-closed `training_gate.py`, all 6 audit bugs fixed) | 100% green `pytest` (`92 passed, 0 failed`) | **DONE** |
| **Phase 4** | Post-approval 5-seed RL training & evaluation (standing `>= 20 s`, `5–15 N·s` push sweep, walking `>= 0.25–0.5 m/s` over `>= 2–3 m`, fist/grasp verification) + RTX Isaac Sim run | **Gated on Ross explicit approval of [visual-review.html](visual-review.html)** | Gated on Approval |

---

## Key Engineering Upgrades Over V1
- **Unified `48 V` QDD Actuators (`RobStride RS`):** Replaced V1's mismatched `AK80-64`/`AK80-9` mix with `4× RS-04` (`120 Nm`), `8× RS-03` (`60 Nm`), `4× RS-02` (`17 Nm`), `6× RS-00` (`14 Nm`) on one `15–60 V` CAN bus — halving actuator cost while increasing knee/hip peak torque and backdrivability.
- **Retained V1 Hand & Servicing Proofs:** `8× ROBOTIS XC330-T288-T` active 3-finger hands (`95°+95°` tight fist clench, 67 mm ball / 350 g cup grasp, `100 N` mechanical brace), rear-extractable `13S4P` `842 Wh` battery with `57 V` hardware OVP brake chopper, downward Intel RealSense D435i, and M8 forged gantry lift point.
