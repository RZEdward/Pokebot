# Pokebot 151-Robot Physical Build Pipeline (Stage 0 → Stage 10)

Interactive visual version with real embedded renders, exploded assembly player, weight/load parity, and itemized BOM:  
[physical-build-pipeline.html](file:///C:/Users/ross/Projects/Pokebot/docs/factory/physical-build-pipeline.html)

| Stage | Name | Primary Tools | Core Outputs | Exit Gate |
|---|---|---|---|---|
| **Stage 0** | Reference Gathering & Engineering Spec Lock | Official refs, `robot_twin.qa`, `structural_fea_v2` | `spec/*.json`, 4g FEA, ankle grid | 4g FEA `SF >= 2.0`, 117/117 ankle PASS |
| **Stage 1** | Locked 4-View Orthographic Concept Master | `image-generator` (4 separate portrait plates) | `concept/views/*.png`, `turnaround_4view_locked.png` | Front-vs-Mirrored-Rear `IoU >= 0.90` |
| **Stage 2** | Multi-View 3D Sculpt Generation (Raw Diffusion) | Tencent `Hunyuan3D-2mv` (`384`-res via `sculptor.py`) | `sculpt/*_384.glb` | Clean silhouette, zero webbing |
| **Stage 3** | 1:1 Sculpt Cleanup & Orthographic Projection Lock | Blender 5.3 (`sculpt_cleanup.py`) + `sculpt_ops.py` | `*_cleaned.glb`, 1:1 torso/pelvis/visor/U-eyes | Zero diffusion drift vs. Stage 1 (`< 1 mm`) |
| **Stage 4** | Precision Internal CNC Skeleton & Mechanisms | `build123d` (OpenCASCADE), `blueprints.py`, FreeCAD 1.1 | `build/step/*.step` (40), `.FCStd`, 46 2D blueprints | 40/40 OpenCASCADE STEP + FreeCAD PASS |
| **Stage 5** | Hybrid Armor Fitting & Zero-Floating Gate | `hitmonlee_builder.py`, `connectivity.py`, `import_verify.py` | `build/print_3mf/*.3mf` (40), `supplier_import_verification.json` | 31/31 joint connectivity PASS (`<= 1.6 mm`) |
| **Stage 6** | Manufacturing Pack by Source & Exploded Assembly | `exploded_anim.py`, `order_pack_summary.md` | CNC / MJF / TPU / COTS source pack + Cycles exploded player | 100% supplier-uploadable files |
| **Stage 7** | Blender Cycles Visual QA & True-Ortho 1:1 Overlay | Blender 5.3 Cycles (`render_studio.py`) | `sheet1/2/3`, `overlay_3d_vs_locked_front.png` | Explicit user visual approval |
| **Stage 8** | Unified Sim-to-Real Port & Weight/Load Parity | `CoACD`, `sim_compiler.py`, `isaac_export.py`, `twin_config.py` | `.xml`, `.urdf`, `isaac_usd_handoff/`, `twin_config.json` | Mass parity `±2%` (`+0.44%`), 6/6 0 hits |
| **Stage 9** | Simple Motion RL Verification & Video Evidence | `motion_suite.py`, `stable-baselines3` PPO, `sim_to_real.py` | 3× 1280×720 MP4s, `motion_evaluation_report.json` | Balance, walk, fist videos + honest limits |
| **Stage 10** | Itemized BOM Procurement & Hardware Build Release | `accounting.py`, `dashboard.py` | `order_bom.csv`, `order_manifest.json`, `visual-review.html` | Unit vs. row mass & cost verified |
