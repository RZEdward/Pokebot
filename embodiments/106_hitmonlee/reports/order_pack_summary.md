# Hitmonlee V2 Metallic (#106) — Supplier Order & Import Pack (Checkpoint 1 Final)

All manufacturing & simulation handoff files are verified automatically by `src/pokebot_factory/import_verify.py` (`reports/supplier_import_verification.json`) and `src/pokebot_factory/workbench_playtest.py` (`reports/workbench_playtest_report.json`):

- **CNC B-Rep `.step`:** `66 / 66` valid single-solid parts verified via OpenCASCADE round-trip import (`build/step/*.step`)
- **3D-Print `.3mf` (millimetres):** `54` verified millimetre `.3mf` files ready for direct drag-and-drop upload (`build/print_3mf/*.3mf`)
- **FreeCAD 1.1 Native Assembly:** `build/hitmonlee_v2_cnc_library.FCStd` verified cleanly in headless `freecadcmd.exe` (`66/66` PASS)
- **Human Workbench Playtest:** `15/15` swept assembly steps, `11/11` hex-key bolt groups, `6/6` field-service missions, `7/7` rigid connector-plug conduits (`PASS`)
- **2D Dimensioned Blueprints:** `reports/blueprints/` (`blueprints_index.png` + per-part orthographic/isometric drawings)

## Upload Routing by Supplier

```text
embodiments/106_hitmonlee/
├── build/
│   ├── step/                          -> Upload CNC 7075-T6 / 6061-T6 parts to JLCCNC / PCBWay CNC / Xometry
│   │   ├── torso_spine_7075.step      (7075-T6, ±0.10 mm, Type-III hard anodize, Y=±166 mm face-to-face)
│   │   ├── pelvis_bridge_7075.step    (7075-T6, ±0.10 mm, Ø21 mm vertical waist-to-hip conduit)
│   │   ├── thigh_spine_7075.step      (qty 2, 7075-T6)
│   │   ├── shank_spine_7075.step      (qty 2, 7075-T6)
│   │   ├── upper_arm_spine_7075.step  (qty 2, 7075-T6)
│   │   ├── forearm_spine_7075.step    (qty 2, 7075-T6)
│   │   ├── ankle_clevis.step          (qty 2, 7075-T6)
│   │   ├── ankle_collar_lower.step    (qty 2, 6061-T6 gunmetal anodize)
│   │   ├── knee_crank_yoke.step       (qty 2, 6061-T6 open-top U-cradle for +Z RS-04 swap)
│   │   ├── ankle_rod_short/long.step  (qty 2 each, 7075-T6)
│   │   ├── foot_sole_plate.step       (qty 2, 6061-T6 stepped clamp + bonded Shore 65A tread)
│   │   ├── foot_claw_center/outer.step (qty 2 center + qty 4 outer, 6061-T6 brushed chrome)
│   │   ├── shoulder_collar_left/right.step (6061-T6 gunmetal anodize)
│   │   ├── hip_shroud_gunmetal.step   (qty 2, 6061-T6 gunmetal anodize)
│   │   └── gantry_lifting_eye.step    (17-4PH stainless / forged M8)
│   ├── print_3mf/                     -> Direct mm upload to JLCPCB 3D / Xometry (MJF PA12 & SLS TPU 90A)
│   │   ├── torso_front/rear_clamshell.3mf + torso_battery_hatch.3mf (MJF PA12 + 2K satin bronze)
│   │   ├── pelvis_front/rear_clamshell.3mf (MJF PA12 + 2K satin bronze)
│   │   ├── shoulder_pauldron_left/right.3mf (MJF PA12 + satin bronze)
│   │   ├── elbow_cuff_left/right.3mf  (MJF PA12 + satin bronze)
│   │   ├── knee_guard_left/right.3mf  (MJF PA12 + satin bronze, 2x front M4 service bores)
│   │   ├── foot_left/right_bronze.3mf (MJF PA12 + satin bronze, uniform 1.8 mm talon shadow reveal)
│   │   ├── hand_palm_* & finger_*.3mf (MJF PA12 + satin bronze)
│   │   └── *_bellows.3mf              (SLS TPU 90A, dark metallic-bronze tint)
│   ├── hitmonlee_v2_cnc_library.FCStd -> Open directly in FreeCAD 1.1 (66/66 single-solid STEPs)
│   ├── hitmonlee_v2_metallic.xml      -> 34-DOF MuJoCo simulation model (zero self-collisions)
│   ├── hitmonlee_v2_metallic.urdf     -> 34-DOF URDF with datasheet velocities & efforts
│   ├── hitmonlee_v2_twin_config.json  -> Sim-to-real config (`training_authority: false` fail-closed)
│   └── isaac_usd_handoff/             -> Fresh SHA-256 verified RTX Isaac Sim OpenUSD converter & Isaac Lab cfg
└── reports/
    ├── order_bom.csv                  -> Complete 18-line COTS + Mfg BOM ($15,038 base / $17,294 all-in, 34-DOF + RGBW LGT-01)
    ├── order_manifest.json            -> Machine-readable parts & vendor ledger (COTS & composites excluded from fab)
    ├── supplier_import_verification.json -> Automated OpenCASCADE / 3MF / FreeCAD proof
    ├── workbench_playtest_log.md      -> First-person human workbench assembly & service diary (15/15 + 11/11 + 6/6 + 7/7)
    ├── programmed_actions_report.json -> Checkpoint 1 Pillar 5 Programmed Actions (10/10 PASS + EN/ZH voice)
    └── visual-review.html             -> Full Cycles visual & engineering review dashboard
```
