# Hitmonlee V2 Metallic (#106) — Supplier Order & Import Pack

All manufacturing files are verified automatically by `src/pokebot_factory/import_verify.py` (`reports/supplier_import_verification.json`):
- **CNC B-Rep `.step`:** `40 / 40` valid solids verified via OpenCASCADE round-trip import (`build/step/*.step`)
- **3D-Print `.3mf` (millimetres):** `40` verified millimetre `.3mf` files ready for direct drag-and-drop upload (`build/print_3mf/*.3mf`)
- **FreeCAD 1.1 Native Assembly:** `build/hitmonlee_v2_cnc_library.FCStd` verified cleanly in headless `freecadcmd.exe`
- **2D Dimensioned Blueprints:** `reports/blueprints/` (`46` drawings + `blueprints_index.png`)

## Upload Routing by Supplier

```text
embodiments/hitmonlee_v2/
├── build/
│   ├── step/                          -> Upload CNC 7075-T6 / 6061-T6 parts to JLCCNC / PCBWay CNC / Xometry
│   │   ├── torso_spine_7075.step      (7075-T6, ±0.10 mm, Type-III hard anodize)
│   │   ├── pelvis_bridge_7075.step    (7075-T6, ±0.10 mm, Type-III hard anodize)
│   │   ├── thigh_spine_7075.step      (qty 2, 7075-T6)
│   │   ├── shank_spine_7075.step      (qty 2, 7075-T6)
│   │   ├── upper_arm_spine_7075.step  (qty 2, 7075-T6)
│   │   ├── forearm_spine_7075.step    (qty 2, 7075-T6)
│   │   ├── ankle_clevis.step          (qty 2, 7075-T6)
│   │   ├── ankle_collar_cranks.step   (qty 2, 6061-T6 gunmetal anodize)
│   │   ├── ankle_rod_short/long.step  (qty 2 each, 7075-T6)
│   │   ├── shoulder_collar_left/right.step (6061-T6 gunmetal anodize)
│   │   ├── hip_shroud_gunmetal.step   (qty 2, 6061-T6 gunmetal anodize)
│   │   └── gantry_lifting_eye.step    (17-4PH stainless / forged M8)
│   ├── print_3mf/                     -> Direct mm upload to JLCPCB 3D / Xometry (MJF PA12 & SLS TPU 90A)
│   │   ├── torso_monocoque_bronze.3mf (MJF PA12 + vapor smooth + 2K satin bronze)
│   │   ├── pelvis_armor_bronze.3mf    (MJF PA12 + satin bronze)
│   │   ├── shoulder_pauldron_*.3mf    (MJF PA12 + satin bronze)
│   │   ├── elbow_cuff_bronze.3mf      (qty 2, MJF PA12 + satin bronze)
│   │   ├── knee_guard_bronze.3mf      (qty 2, MJF PA12 + satin bronze)
│   │   ├── foot_*_bronze.3mf          (MJF PA12 + satin bronze)
│   │   ├── foot_*_claws.3mf           (6061-T6 CNC or MJF + brushed chrome)
│   │   ├── hand_palm_* & finger_*.3mf (MJF PA12 + satin bronze)
│   │   └── *_bellows.3mf              (SLS TPU 90A, dark metallic-bronze tint)
│   ├── hitmonlee_v2_cnc_library.FCStd -> Open directly in FreeCAD 1.1
│   ├── hitmonlee_v2_metallic.xml      -> 30-DOF MuJoCo simulation model
│   ├── hitmonlee_v2_metallic.urdf     -> Verified URDF for Isaac Sim / ROS
│   └── isaac_usd_handoff/             -> RTX Isaac Sim OpenUSD converter & Isaac Lab ArticulationCfg
└── reports/
    ├── order_bom.csv                  -> Complete 17-line COTS + Mfg BOM ($14,703 base / $16,908 all-in)
    ├── order_manifest.json            -> Machine-readable parts & vendor ledger
    ├── supplier_import_verification.json -> Automated OpenCASCADE / 3MF / FreeCAD proof
    ├── glb-viewer.html                -> Trackpad-friendly 3D browser viewer (no mouse required)
    └── visual-review.html             -> Full Cycles visual & engineering review dashboard
```
