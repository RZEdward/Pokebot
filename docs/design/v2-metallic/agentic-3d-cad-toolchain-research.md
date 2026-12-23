# 2025–2026 Agentic 3D, CAD & Sim-to-Real Toolchain Research

**Date:** 2026-12-23  
**Purpose:** Identify the real-world 2025–2026 software stack, AI 3D generators, MCP servers, file formats, and closed-loop QA workflows used by modern robotics labs and AI-assisted builders to produce **Nintendo-grade exterior aesthetics AND real, CNC/3D-print-manufacturable mechanical assemblies** ported cleanly into **MuJoCo and NVIDIA Isaac Sim**.

---

## 1. The Root Cause of Earlier Visual Failures (And Why This Is 100% Solvable)

Before picking tools, here is the honest diagnosis of why earlier attempts failed:

1. **Why Codex's V1 looked 1:1 with Hitmonlee (standing):** Codex did **not** sculpt Hitmonlee from scratch in CAD or Python. It imported Nintendo's official 3D game mesh (`assets/reference_models/pokemon-3d-api/hitmonlee_106.glb`) and patched rigid covers over it — which matched the static silhouette, but shattered the moment joints flexed.
2. **Why raw Python CAD (`build_v2.py` with `OCP` primitives) looked like a toy:** Trying to hand-code an industrial-design humanoid exterior out of `make_sphere`, `make_cylinder`, `make_torus`, and revolved egg profiles guarantees a crude geometric look. **No frontier model (Gemini, Claude, or GPT) and no real robotics lab builds sculpted exterior character/robot armor by hand-coding raw math primitives.**
3. **What fast 2025–2026 robotics teams actually do:** They **split the robot cleanly into two coupled tracks** (the exact same split used by Unitree, Figure, K-Scale, and Booster), then fuse them into one single-source simulation pipeline:
   - **Track A — Precision Mechanical Skeleton & Actuators (Parametric B-Rep CAD):** Structural frames, RobStride RS motor housings, bearings, clevis pins, pushrods, active 3-finger hand mechanisms, battery bay, bolt circles, exact mm tolerances → exported as true **STEP (AP214/AP242)** for CNC machining (`6061-T6` / `7075-T6`).
   - **Track B — Sculpted Industrial-Design Exterior Shells (Image-to-3D + Blender SubD/Hard-Surface):** Generated from locked multi-view renders via 3D foundation models, then cleaned, split into rigid link-bound armor plates, fitted around the exact Track A skeleton & joint sweep zones, given real wall thickness (`2.5–3.0 mm`), mounting bosses, and crisp panel lines inside **Blender** → exported as watertight **`.3mf`/`.stl`** for MJF PA12 / SLS / SLA 3D printing (and optionally **`.step` B-Rep** via `stepOUT` / Rhino / Plasticity where CNC or mold tooling is needed).
   - **Track C — Unified CAD-to-Sim Compiler (MuJoCo + Isaac Sim):** Single automated pipeline merging Track A's exact structural mass/inertia/joints with Track B's visual shells + **`CoACD` convex collision hulls** → emitting **MJCF (`.xml`)** for MuJoCo/MJX and **URDF → OpenUSD (`.usd`)** for Isaac Sim / Isaac Lab.

---

## 2. Layer-by-Layer 2025–2026 Toolchain Findings

### Layer 1: Sculpted Exterior Master (Achieving the "Would Nintendo Sell This?" Bar)

| Tool / Engine | Role | License / Cost | Why 2025–2026 Teams Use It |
|---|---|---|---|
| **Multi-View Image Gen** (`Nano Banana` / Flux / Midjourney) | Lock exact orthographic turnaround sheets (Front, Back, Left, Right, 3/4) before touching 3D | Built-in (`image-generator`) | Eliminates 3D guesswork; locks exact proportions (`1.35 m` height, joint centerlines, visor geometry, metallic colorway) for human sign-off *before* 3D build. |
| **Tencent Hunyuan3D (v3.1 / Pro / open-weight)** | Multi-view image-to-3D sculpted master (`.glb`/`.obj`) | Cloud API or local GPU | Widely cited in 2025–2026 as the strongest 3D generator for **symmetrical, structured, hard-surface / mechanical volumes** with crisp contours. |
| **Microsoft TRELLIS 2** | Open-source image-to-3D sculpted master (`.glb`) | **MIT open-source** (local GPU or cloud API) | Structured latent (SLAT / O-Voxel) architecture; fast, intricate structural detail, open-weight. |
| **Hyper3D Rodin (Gen-2) / Tripo / Meshy** | Cloud multi-view image-to-3D + automated quad retopo | Cloud API / Credits | **Rodin** leads multi-view geometric fidelity; **Tripo** adds clean automated quad retopology. Both plug directly into `blender-mcp`. |
| **Blender + `blender-mcp`** | Agent-controlled 3D cleanup, armor splitting, boolean clearances, wall thickness, mounting bosses, Cycles photoreal renders | **100% Free & Open-Source** (Windows local) | Connects AI agents directly to Blender's full Python API (`bpy`) + viewport renders + built-in Hyper3D Rodin / Hunyuan3D / Tripo / Meshy bridges. Turns a single sculpted `.glb` into **20+ link-bound, articulated, non-colliding armor shells** wrapped precisely around the real mechanical skeleton. |

**Important Manufacturing Reality Check (Mesh vs. STEP for Outer Shells):**
- **Structural skeleton parts** (pelvis, hip/knee/ankle yokes, motor mounts, pushrod clevises) are **CNC aluminum** and **must** be true mathematical **B-Rep `.step`**.
- **Cosmetic & protective outer armor shells** on real `$10k–$25k` custom humanoids are **MJF PA12 Nylon** (bead-blasted + satin metallic Cerakote / 2K automotive lacquer) or **SLA/SLS printed** — manufacturing bureaus (JLCPCB, PCBWay, Xometry, Protolabs) accept **watertight `.3mf` / `.stl` directly** from Blender!
- If true mathematical **NURBS B-Rep `.step`** is also desired for outer shells (for CAD assembly mating, CNC billet panels, or tooling):
  - **`stepOUT`** (open-source Blender add-on using OpenCASCADE): converts Blender quad/SubD cages directly into NURBS `.step` without leaving Blender.
  - **Rhino 8 (`QuadRemesh` → `ToSubD` → `ToNURBS` → `.step`)**: industry gold standard for organic/curved industrial design shells (~$995, 90-day free full evaluation).
  - **Plasticity** (Parasolid kernel): best for manually/semi-automatically tracing crisp hard-surface CAD panels over an AI 3D underlay (~$149–$299 indie license).

---

### Layer 2: Precision Mechanical Skeleton & Actuators (Parametric B-Rep CAD)

| Tool / Platform | Kernel & Format | Agent Integration (2025–2026) | Strengths & Tradeoffs |
|---|---|---|---|
| **`build123d` (Python) + `CAD-Harness` MCP** | OpenCASCADE (OCCT) → native `.step` / `.stl` / `.brep` | **Best code-first local agent workflow** (`r/ClaudeAI`, `r/build123d`) | 100% free, local, headless, Git-versioned Python. Exact bolt circles, motor pockets, fillets, automatic interference & mass calculations. Zero fragile GUI clicking. Ideal for the **internal mechanical skeleton**. |
| **Onshape + Official Onshape Labs MCP** | Cloud Parasolid (industry CAD kernel) → `.step`, native assemblies, mates | **Official Onshape Labs MCP** (`FeatureScript MCP` + `Metadata MCP`) + `onshape-to-robot` | **#1 robotics lab standard** (K-Scale Labs, RoboCup, university humanoid labs). Cloud browser viewing for Ross anytime, real kinematic mates, automatic mass/inertia, direct `onshape-to-robot` export. Free tier makes documents public; Standard/Pro is paid for private docs. |
| **FreeCAD 1.1 + `freecad-mcp`** | OpenCASCADE (OCCT) → `.FCStd` / `.step` | `freecad-mcp` (RPC bridge to Python console + viewport screenshots) | Already installed on Ross's PC. Good for viewing/editing imported STEP assemblies and checking interferences; slower & more fragile to drive from scratch than `build123d` or Onshape. |
| **Zoo (KittyCAD) + Zoo MCP** | Custom GPU-accelerated B-Rep kernel → `KCL` + `.step` / `.gltf` | Official **Zoo MCP server** & **Zookeeper** agent | Purpose-built for AI coding agents generating parametric mechanical parts via API; newer ecosystem than Onshape/`build123d`, cloud-billed. |
| **Autodesk Fusion 360 + Fusion MCP** | ASM B-Rep kernel → `.f3d` / `.step` | Community `fusion-mcp` bridges | Great desktop CAM/CAD, Windows-native, but closed desktop API and subscription licensing. |

---

### Layer 3: Single-Source CAD-to-Sim Pipeline (`MuJoCo` + `Isaac Sim`)

Real open-source humanoid teams (**K-Scale Labs K-Bot**, **Berkeley Humanoid Lite**, **Rhoban**, **Unitree**) converge on one clean architecture:

```text
[ Track A: Parametric B-Rep Skeleton ]        [ Track B: Sculpted Armor Master ]
  (build123d Python OR Onshape)                 (Multi-view Gen -> Hunyuan3D/TRELLIS/Rodin
  • Exact RobStride RS motor mounts              -> Blender + blender-mcp cleanup,
  • 6061/7075 CNC brackets & clevises               link-bound panel splits, ROM cutouts,
  • Exact CAD mass & inertia tensors                2.5-3mm wall thickness, mounting bosses)
  • Active 3-finger hand linkage                         │
                │                                        │ Watertight .glb/.3mf (MJF print)
                │ Exact STEP (CNC) + link frames         │ + optional STEP (stepOUT/Rhino)
                └────────────────────┬───────────────────┘
                                     ▼
            [ Unified Robot Compiler + CoACD Convex Decomposition ]
              (onshape-to-robot OR robot_twin unified builder)
              • Exact summed mass & inertia per link (skeleton + hardware + armor)
              • CoACD tight convex collision hulls (never sloppy boxes, never slow tri-meshes)
              • Self-collision bitmasks & zero-interpenetration ROM sweep proof
              • Real actuator limits, closed-chain ankle linkage, 3-finger hand tendons
                         │                               │
                         ▼                               ▼
           [ MJCF (.xml) -> MuJoCo / MJX ]   [ URDF (.urdf) -> OpenUSD (.usd) ]
           • Fast contact-rich control         • NVIDIA Isaac Sim / Isaac Lab
           • K-Sim / sim-to-sim verification   • Massive parallel GPU RL training
           • CAN delay, I²t thermal, IMU noise • Photorealistic D435i camera sim
```

---

### Layer 4: The Agentic Visual & Engineering Feedback Loop

What actually makes AI-built 3D work in 2026 (instead of "blindly generating garbage") is a **closed verification loop** on every iteration:
1. **Reference Lock First:** Lock Front / Back / Side / 3/4 concept renders with Ross *before* generating 3D geometry.
2. **Skeleton-First Packaging:** Build the exact parametric mechanical skeleton (`RobStride RS` drums, battery, jetson, 3-finger hands, joint pivot axes) and prove `0 mm` collision across full ROM.
3. **Sculpt-to-Skeleton Fitting in Blender:** Import the AI-sculpted 3D master directly over the real skeleton inside Blender; split every armor shell onto its parent rigid link and carve exact mechanical clearance around moving joint drums so **nothing ever breaks, floats, or clips when flexed**.
4. **Automated Multi-Pose Photorealistic Render + Adversarial Critique:** Blender Cycles renders 5 standard poses (Standing, Deep Crouch, Mid-Walk, Arm Reach, Clenched Fist Close-Up) + X-Ray Skeleton Overlay. Every revision is checked automatically for:
   - `0` self-collisions across all poses (`CoACD` + `MuJoCo` contact audit)
   - `0` hardware poke-throughs
   - Exact BOM mass & inertia parity (`±1%`)
   - Visual fidelity against the locked multi-view reference (*"Would Nintendo sell this?"*).

---

## 3. Concrete Recommended Stacks for Pokebot (Choose One)

### Option A — Best Local-First / Open-Source + Cloud-Sculpt Hybrid (Recommended Fastest Start)
*Everything mechanical & visual runs cleanly on Ross's Windows PC, Git-versioned, zero CAD license lock-in; only the 3D exterior sculpt uses a cloud API (or free trial credits).*
- **Exterior Sculpt:** Built-in `image-generator` (locked 4-view V2 Metallic turnaround) → **Hunyuan3D v3.1 / Hyper3D Rodin / Tripo** API (or web upload, ~$5–$20 total for dozens of sculpt iterations) → **Blender (free) + `blender-mcp`** (armor panel splitting, hard-surface detailing, boolean ROM clearances, Solidify wall thickness, Cycles photoreal renders, `stepOUT` optional STEP export).
- **Mechanical Skeleton:** **`build123d` (Python, free, local)** → CNC-ready **`.step`** parts + FreeCAD `.FCStd` master assembly for inspection.
- **Sim-to-Real Compiler:** Local **`trimesh` + `coacd` + `robot_twin` unified builder** → **MJCF (MuJoCo)** + **URDF → OpenUSD (Isaac Sim)**.
- **Cost:** **$0 software** (just ~$10–$30 cloud credits for Hunyuan3D / Rodin / Tripo generations).
- **Pros:** 100% private, 100% local reproducible code/files in Git, agent can run end-to-end autonomously on Windows today.

### Option B — Full Robotics Lab Stack (Onshape + Blender MCP)
*Matches how K-Scale Labs and top university humanoid teams work.*
- **Exterior Sculpt:** Same as Option A (Multi-view turnaround → **Hunyuan3D / Rodin** → **Blender + `blender-mcp`** → clean armor shells imported into Onshape via `stepOUT` or Rhino 90-day trial).
- **Mechanical Skeleton & Master Assembly:** **Onshape** + **Official Onshape Labs MCP** (cloud Parasolid kernel, real assembly mates; Ross can spin/measure the full robot in any web browser anytime).
- **Sim-to-Real Compiler:** **`onshape-to-robot` + `CoACD` + `urdf2mjcf`** → **MJCF (MuJoCo)** + **URDF → OpenUSD (Isaac Sim)**.
- **Cost:** Free if Onshape workspace is public; **~$1,500/yr** for Onshape Standard (private documents) + ~$10–$30 3D gen credits.
- **Pros:** Gold-standard browser CAD UI for Ross to inspect/tweak mates directly; battle-tested `onshape-to-robot` exporter.

### Option C — Maximum Class-A Industrial Surfacing (Option A + Rhino 8 / Plasticity)
*Same as Option A, adding **Rhino 8** (90-day full free evaluation) or **Plasticity** ($149) specifically to convert the Blender-cleaned armor shells into mathematically flawless Class-A NURBS `.step` files (useful later if Ross decides to CNC-mill billet aluminum exterior panels or commission injection molds instead of MJF PA12 3D-printed shells).*

---

## 4. What We Can Install & Test Immediately on This PC

To stand up **Option A** right now on Windows:
1. Install **Blender 4.x** (free) + **`blender-mcp`** (and optional **`stepOUT`** add-on).
2. Install into `.venv`: **`build123d`**, **`trimesh`**, **`coacd`**, **`urdf2mjcf`** (or `onshape-to-robot` if choosing Option B).
3. Pick our 3D sculptor backend (**Hunyuan3D**, **Hyper3D Rodin**, **Tripo**, or **TRELLIS 2** cloud API — or quick web generation for the 1–2 master sculpts).
4. **First Visual Milestone (Zero Wasted Work):** Generate a locked **4-view orthographic turnaround sheet** of Hitmonlee V2 Metallic for Ross to approve *before* a single 3D polygon is generated, then run a rapid end-to-end **single-limb proof** (e.g., sculpted + articulated lower leg/knee/foot over the real `RobStride RS-04` skeleton) so Ross verifies the visual & mechanical bar immediately before scaling to the full body.
