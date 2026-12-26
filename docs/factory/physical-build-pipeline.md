# Pokebot 151-Robot Physical Build Pipeline (Stage 0 → Stage 10)

Interactive visual version with real embedded renders, 9-zone zoomed audits, low-light lighting showcase, exploded assembly player, weight/load parity, and itemized BOM:  
[physical-build-pipeline.html](file:///C:/Users/ross/Projects/Pokebot/docs/factory/physical-build-pipeline.html)

| Stage | Name | Primary Tools | Core Outputs | Exit Gate |
|---|---|---|---|---|
| **Stage 0** | Reference Gathering & Engineering Spec Lock | Official refs, `robot_twin.qa`, `structural_fea_v2` | `spec/*.json`, 4g FEA, ankle grid | 4g FEA `SF >= 2.0`, 117/117 ankle PASS |
| **Stage 1** | Locked 4-View Orthographic Concept Master | `image-generator` (4 separate portrait plates) | `concept/views/*.png`, `turnaround_4view_locked.png` | Front-vs-Mirrored-Rear `IoU >= 0.90` |
| **Stage 2** | Concept-to-Hardware Zone Triage (`#001..#151`) | `zone_checklist_and_joinery.json`, `.agents/workflows/physical-design-and-zone-audit.md` | Per-zone Track A (`precision_brep_cad`) vs Track B (`sculpt_class_a_hollow`) + joinery map | 100% zones triaged with real fasteners |
| **Stage 3** | Deterministic 2D → 3D B-Rep CAD (or Organic Sculpt) | Track A: `silhouette_lock.py` + `torso_brep.py` + `cad_library.py` (`build123d`); Track B: `Hunyuan3D-2mv` + `sculpt_ops.py` | C∞-faired B-Rep NURBS shells, pixel-traced 1:1 visor/U-eyes/hatch, split clamshells | 100% valid OpenCASCADE B-Rep `.step`, zero AI triangle noise on hard-surface metal |
| **Stage 4** | Precision Internal CNC Skeleton, Mechanisms & Lighting | `build123d`, `blueprints.py`, FreeCAD 1.1 | `build/step/*.step` (`60/60`), `.FCStd`, `51` 2D blueprints, `LGT-01` recessed LED/TIR diffusers | `60/60` STEP + FreeCAD PASS |
| **Stage 5** | Assembly, Connectivity, Optics & DFM Clearance Gates | `hitmonlee_builder.py`, `connectivity.py`, `import_verify.py`, `assembly_audit.py`, `dfm_audit.py` | `52` mm-scale `.3mf`, `dfm_clearance_audit.json`, `fastener_schedule.json`, `assembly_manual.md` | `31/31` connectivity, `100%` watertight, `optics_containment` PASS, `0` internal breakthroughs |
| **Stage 6** | Manufacturing Pack by Source & Exploded Assembly | `exploded_anim.py`, `order_pack_summary.md` | CNC / MJF / TPU / COTS source pack + Cycles exploded player | 100% supplier-uploadable files |
| **Stage 7** | Cycles 9-Zone Zoomed QA, Overlays & Low-Light Showcase | Blender 5.3 Cycles (`EDGE_SPLIT 34°`), `render_studio.py`, `zone_audit.py`, `render_lowlight.py` | `sheet1/2/3`, `sheet4_lowlight_lighting.png`, `zone_audit_sheet.png`, 3-view 50/50 overlays | Multi-pass adversarial QA + user sign-off + strict Part-Locking |
| **Stage 8** | Unified Sim-to-Real Port & Weight/Load Parity | `CoACD`, `sim_compiler.py`, `isaac_export.py`, `mass_audit.py` | `.xml`, `.urdf`, `isaac_usd_handoff/`, `mass_and_load_audit.json` | Mass parity `±2%` (`+0.06%`), `6/6` poses `0` self-collisions |
| **Stage 9** | Motion RL Arena & Companion Runtime Verification | `motion_suite.py`, `stable-baselines3` PPO, `sim_to_real.py`, `src/pokebot/{control,autonomy,hri}/` | Stand/Push + Athletic Walk + Fist/Guard MP4s, Voice/Lighting/UWB Street-Follower tests | Real foot clearance `>= 4 cm`, zero shuffle, E-Stop `< 10 ms` |
| **Stage 10** | Itemized BOM Procurement & Hardware Build Release | `accounting.py`, `dashboard.py` | `order_bom.csv`, `order_manifest.json`, `visual-review.html` | Unit vs. row mass & cost verified (`18` lines) |
