# Pokebot Physical Build Pipeline (Stage 0 → Stage 7)

> **Interactive visual version (with real Hitmonlee V2 images at every stage):** [physical-build-pipeline.html](physical-build-pipeline.html)

This is the exact, repeatable 8-stage pipeline used by the **Pokebot 151-Robot Production Factory** to turn a character concept into a **real, factory-orderable, sim-to-real humanoid or quadruped robot**.

```text
Stage 0: References & Specs    (Official art, inspiration, prompts, spec/*.json)
   │
   ▼
Stage 1: Locked 4-View Concept (Nano Banana portrait views + Python IoU align -> .png)
   │
   ▼
Stage 2: 3D Exterior Sculpt    (Hunyuan3D-2mv / Rodin / TRELLIS 2 -> sculpt/*.glb)
   │
   ▼
Stage 2.5: Master Sculpt Cleanup (Blender bpy: mirror symmetry, quad/voxel remesh, sharp seams & visor cutouts)
   │
   ▼
Stage 3: CNC Metal Skeleton    (build123d OpenCASCADE B-Rep -> build/step/*.step)
   │
   ▼
Stage 4: Hybrid Armor Fit      (Blender bpy + trimesh hollowing 2.8 mm -> .stl/.3mf + zero-gap check)
   │
   ▼
Stage 5: Photoreal Visual QA   (Blender Cycles + studio softbox HDRI + 50/50 front overlay -> renders/*.png)
   │
   ▼
Stage 6: Sim-to-Real Port      (CoACD -> MuJoCo .xml + Isaac Sim .urdf / OpenUSD -> 0-collision ROM)
   │
   ▼
Stage 7: Order & RL Training   (order_bom.csv + 2D blueprints -> supplier order; unlock RL after approval)
```

---

## Plain-English FAQ (Tools & File Types)

- **What is an orthographic image?** A straight-on blueprint view with zero perspective distortion—every millimeter on the robot maps to the exact same pixel scale across Front, Side, and Rear views.
- **Is Nano Banana making special files?** No—just standard 2D `.png`/`.jpg` images. What makes them 3D-ready is prompting pure `#FFFFFF` backgrounds, zero shadows, straight-on framing, and generating Side/Rear/3/4 directly from the locked Front master (verified with a 50/50 silhouette overlay).
- **What is a `.glb`?** Binary glTF ("the JPEG of 3D"): a compact 3D triangle mesh for sculpting, Blender rendering, and 3D-printing (`.stl`/`.3mf`), *not* CNC metal CAD.
- **Is Hunyuan3D free?** Yes—open-weight from Tencent (free locally with an NVIDIA GPU, or free on HuggingFace Spaces with a small anonymous daily GPU limit; a free/Pro HF token or cheap cloud GPU removes the cap).
- **Why `.step` AND `.stl`/`.3mf`?** CNC aluminum structural parts (`7075-T6`/`6061-T6`) require exact mathematical B-Rep **`.step`** files (`±0.05–0.10 mm`). Outer sculpted bronze armor shells printed in **MJF PA12 Nylon** (or flexible **SLS TPU 90A** bellows) upload directly to JLCPCB/Xometry as watertight **`.3mf`/`.stl`** (and can optionally convert to `.step` via `stepOUT`/Rhino for billet or injection molding).

---

## Stage Summary Table

| Stage | Goal | Tools | Input → Output Files | Hard Exit Gate |
|---|---|---|---|---|
| **Stage 0** | Lock character vision, physical envelope, BOM & risk specs | Official refs, prompts, `robot_twin.qa`, `structural_fea_v2` | `assets/reference_images/*`, `spec/*.json` → `stage1-sizing-qa.json`, `batch2-structural-dfm-qa.json` | Torque/speed, power/OVP, `4g` FEA & linkage PASS |
| **Stage 1** | Lock pixel-consistent Front, Side, Rear & 3/4 views | Nano Banana (`image-generator`), Python `Pillow`/`NumPy` | `concept/views/*.png` → `turnaround_4view_locked.png`, `compare_front_vs_4view.png` | Front-vs-Rear silhouette `IoU >= 0.90`, user visual lock |
| **Stage 2** | Generate high-res 3D outer sculpted form | Hunyuan3D-2mv (4 fixed ortho slots) / Rodin / TRELLIS 2 | 4 locked view `.png` → `sculpt/<robot>_master.glb` | Clean silhouette, zero stray webbing |
| **Stage 2.5** | Clean raw AI clay mesh into Class-A automotive surfaces | Blender 5.3 (`bpy`: mirror, voxel/quad remesh, fairing, boolean grooves) | Raw `.glb` → `sculpt/<robot>_cleaned.glb` | Exact bilateral symmetry, smooth specular dome, crisp seams |
| **Stage 3** | Engineer load-bearing CNC skeleton & mechanisms | `build123d` (Python OpenCASCADE B-Rep) | `spec/*.json` → `build/step/*.step` + `reports/blueprints/*.png` | Exact motor/battery/clearance fit, CNC DFM |
| **Stage 4** | Split sculpted armor, hollow `2.8 mm`, hide CNC forks | Blender 5.3 (`bpy`), `trimesh`, `shapely` | `.glb` + `.step` → link-bound `.stl`/`.3mf` armor + TPU bellows | **Zero-floating gate (`gap <= 0.0 mm`)** on every joint |
| **Stage 5** | Verify Nintendo-grade look across standing & bent poses | Blender 5.3 **Cycles** (path tracing + studio HDRI) | Assembly → `renders/sheet{1,2,3}_*.png` + 50/50 front overlay | Passes *"Would Nintendo sell this?"* & Ross approval |
| **Stage 6** | Port 1:1 physical twin into MuJoCo & NVIDIA Isaac Sim | `CoACD`, `sim_compiler.py`, `isaac_export.py` | `collision/*.stl` → `<robot>.xml` (MJCF), `<robot>.urdf`, `convert_to_usd.py` | `0` self-collisions (6 poses), stable stand, mass `±2%` |
| **Stage 7** | Order physical parts & train sim-to-real RL policies | `accounting.py`, `blueprints.py`, `robot_twin/sim_to_real.py` | `order_bom.csv`, `order_manifest.json`, `visual-review.html` | `training_authority` fail-closed until visual approval |
