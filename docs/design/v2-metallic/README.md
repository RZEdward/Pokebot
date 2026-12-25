# Hitmonlee V2 — Metallic Mechanical-Joint Edition (`#106`)

**Status:** **CHECKPOINT 1 SIGNED OFF & LOCKED** → **CHECKPOINT 2 (RL LEARNED ACTIONS) ACTIVE**  
**Training Authorization:** `true` (explicitly unlocked by Ross on `2026-12-25` via [`spec/checkpoint1_approval.json`](../../../embodiments/hitmonlee_v2/spec/checkpoint1_approval.json), commit `1265e8a`)  
**Physical Build Summary:** `1.35 m` · `34 Active DOF` · `38.955 kg` (`0.00%` BOM/MJCF/URDF mass parity) · `$17,944` live-verified Base BOM (`$20,636` SG all-in w/ 15% contingency, or `~$16,900` base via RobStride Taobao official store) · `66` FreeCAD-verified CNC `.step` + `54` `.3mf` + 8 onboard robot cams (`0%` self-occlusion) + 24 world-IO sensors + living AMOLED eyes + dead-front `128×128` rear OLED + dual `Delta BFB0712HH-A` `35 °C` Singapore tropical cooling.

---

## V2 Specifications & Documentation Index

| Document / Spec | Purpose | Status |
|---|---|---|
| [../../index.html](../../index.html) | **Central Pokebot 151-Robot Factory Hub** | **Active (Live)** |
| [visual-review.html](visual-review.html) | **Visual, CAD, Low-Light & Workbench Playtest Review** | **Checkpoint 1 APPROVED** |
| [../../factory/physical-build-pipeline.html](../../factory/physical-build-pipeline.html) | **End-to-End Physical Embodiment Pipeline Guide** | **Active** |
| [../../training/training-dashboard.html](../../training/training-dashboard.html) | **Programmed Actions, Custom Arenas & Checkpoint 2 RL Dashboard** | **Active** |
| [embodiments/hitmonlee_v2/reports/procurement_master_sourcing_sg_sz.md](../../../embodiments/hitmonlee_v2/reports/procurement_master_sourcing_sg_sz.md) | **Master Bilingual (EN + 中文) Singapore + Shenzhen Procurement Playbook** | **100% Live-Verified** |
| [embodiments/hitmonlee_v2/reports/order_bom_detailed_sg.csv](../../../embodiments/hitmonlee_v2/reports/order_bom_detailed_sg.csv) | **PO-Ready Granular Singapore Supplier BOM CSV** | **Exported** |
| [embodiments/hitmonlee_v2/reports/sheet7_world_interaction_io.png](../../../embodiments/hitmonlee_v2/reports/sheet7_world_interaction_io.png) | **Sheet 7: 360° Sensors, 5-Rail DC-DC, Living AMOLED Eyes & Physical Lock** | **14/14 Gates PASS** |
| [architecture-and-kinematics.md](architecture-and-kinematics.md) | Joint-by-joint motion, flex envelopes, actuator packaging & ROM limits | **Active** |
| [materials-and-finish.md](materials-and-finish.md) | Satin-bronze MJF PA12, 7075-T6 gunmetal CNC, SLS TPU 90A bellows & seals | **Active** |
| [open-source-research-and-risk-register.md](open-source-research-and-risk-register.md) | Unitree G1 / K-Bot / RobStride RS benchmarks & 12-domain risk register | **Active** |

---

## Milestone Progress

| Checkpoint | Scope | Hard Exit Gate | Status |
|---|---|---|---|
| **Checkpoint 1** | **1. Visuals · 2. Assemblability · 3. Serviceability · 4. Exportability & Live BOM · 5. Programmed Actions** | 9-zone Cycles QA, 15/15+11/11+6/6+7/7 Workbench Playtest, 14/14 World-IO & CAD fit, 66/66 STEP, 0.00% mass parity, 100% EN+中文 procurement sweep, 10/10 bilingual programmed actions | **APPROVED (`1265e8a`)** |
| **Checkpoint 2** | **Tier 1A PBR MuJoCo + Tier 1B MuJoCo→Cycles Replay + 9 Learned RL Skills** (`walk_omni`, `push_balance`, `fall_getup`, `stairs`, `flat_jump`, `box_jump`, `dojo_combat`, `siuuu_spin`, `obstacle_follow`) | Multi-seed out-of-sample MuJoCo physics verification + PBR live demos + Cycles photoreal replays | **IN PROGRESS** |
| **Checkpoint 3** | **Full Sense → Stimulus → Response Matrix** (360° multi-wave, tactile fingers, sole CoP, DoA voice, rain/fog/glare vision health) | Safe priority arbitration & graceful action degradation | Queued |
| **Checkpoint 4** | **Complex City/Dojo Arenas, Action Chaining & Multi-Stimulus Fusion** | Simultaneous multi-input stress tests across SG / HK / Tokyo / Dojo | Queued |
