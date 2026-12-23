# Hitmonlee V2 — Mechanical Architecture, Motion, Flex & Servicing

**Authority Spec:** [design/v2-metallic/v2-spec.json](../../../design/v2-metallic/v2-spec.json)  
**Materials Spec:** [materials-and-finish.md](materials-and-finish.md)

---

## 1. Core Design Principle: Motion-First Parametric BRep
Every exterior part in V2 is generated as an exact analytical OpenCASCADE BRep solid via Python `OCP` (exporting identical `.step` CAD and `.obj` simulation meshes with exact surface normals). Every moving joint is centered directly on its true kinematic pivot with a **concentric spherical or cylindrical gunmetal housing** — making it geometrically impossible for rigid armor plates to jut out, float, or pop through neighboring panels during articulation.

---

## 2. Joint-by-Joint Kinematic, Flex & Servicing Matrix

| # | Zone & Standing Bounds | Active DOF & CAD ROM Limits | Mechanical & Flex Architecture | Internal Hardware & Keep-Out | Servicing Access |
|---|---|---|---|---|---|
| **1** | **Chest Capsule & Eye Visor** (`Z = 900..1350 mm`) | Rigid chassis | Smooth revolved satin-bronze egg hull (`MAT_BRONZE_PA12`) with chamfered circular shoulder ports (`R = 76 mm`), recessed gloss-black visor bezel (`MAT_VISOR_PC`), and backlit white almond eye lenses (`MAT_EYE_OPTICS`). | Houses `Z = 1000 mm` battery pack (`[-45, 0, 1000]`), BMS, Compute, MotorCtrl, PDB, IMU, stereo eye cameras, mics, rear speaker, twin 40 mm quiet fans. | Bolted flush rear service door (`|Y| <= 72 mm, Z = 958..1150 mm`) withdraws straight `-X` for battery, fans, speaker, compute (55 mm drop-pull), PDB, and eye cassettes. |
| **2** | **Ribbed Waist Collar & Pelvic Armor** (`Z = 705..906 mm`) | **Fixed structural waist (V2.0)** | 4-rib dark gunmetal waist collar (`Z = 838..906 mm`) separating chest capsule from sculpted satin-bronze pelvic armor (`Z = 705..844 mm`). Pelvic block terminates cleanly at chamfered circular hip sockets (`R = 76 mm`) centered on `Z = 840 mm` — eliminating V1's hanging 300 mm rigid skirt. | Central load-bearing aluminum spine + bilateral hip yaw/roll `AK80-9` mounts. | Split front/rear bolted pelvic armor shells unbolt cleanly for hip actuator inspection. |
| **3** | **Shoulders (Yaw + Pitch)** (`[-29.5, ±315.8, 1004.5] mm`) | Yaw `±25°`, Pitch `-100°..+90°` | Concentric dark-gunmetal spherical ball housing (`R = 68 mm`, `MAT_GUNMETAL_AL`) centered directly on the shoulder pivot inside the chamfered chest port, topped externally by a satin-bronze deltoid pauldron cap (`shoulder_pitch`). | Bilateral `AK60-6` shoulder yaw/pitch drives, yoke, and cable loop. | Pauldron cap unbolts via 2 flush M3 screws exposing shoulder yoke and harness. |
| **4** | **Upper Arm & Elbow** (`elbow [-19.7, ±318.4, 766.0] mm`) | Elbow `0°..110°` | Satin-bronze upper bicep cuff + dark charcoal corrugated bellows (`OD = 88 mm`, `ID = 77 mm`, `MAT_CHARCOAL_TPU_BELLOWS`) feeding into a concentric dark-gunmetal cylindrical/spherical elbow hinge hub (`R = 41 mm`, `MAT_GUNMETAL_AL`) centered on the elbow axis. | `AK60-6` elbow cassette (`Ø77 mm` class) + arm power/CAN harness. | 2-piece clamshell bicep cuff + slide-back bellows expose elbow cassette. |
| **5** | **Forearm & Wrist** (`wrist [39.0, ±364.4, 440.5] mm`) | Wrist roll `±45°` | Dark charcoal ribbed forearm clamshell (`OD = 82 mm`, `±60°` wider rear hatch preserving `forearm-drive-hardware-v5`) tapering cleanly into a satin-bronze wrist armor cuff (`R = 36 mm`) seated flush over a dark metallic wrist swivel ring (`R = 27 mm`). | `AK45` wrist drive + bench-bolted `XC330-T288-T` convergence drive cartridge (`r_spool = 5 mm`, outboard plug/harness). | Rear forearm hatch unbolts (`4× M2`) for straight 60 mm cartridge withdrawal (8/8 verified). |
| **6** | **Gauntlet Palm & 3 Metallic Fingers** (`Z = 253..455 mm`) | Spread `±18°`, Proximal & Distal Flex `0°..75°` | Sculpted satin-bronze gauntlet palm housing 3× `XC330-T288-T` digit flexion drives & `R = 9 mm` pulleys; 3 tapered satin-bronze robotic fingers pivoting around explicit **dark-gunmetal cylindrical pin-knuckle barrels** (`Ø24 mm`), lined with black Shore 40A silicone grip pads (`mu = 0.75`). | `3× XC330-T288-T` wrist flexion servos, tendons, mechanical extension hard stops (`100 N` brace, `0 N·m` servo back-drive). | Dorsal bronze palm plate unbolts for tendon, pulley, and servo servicing. |
| **7** | **Hips (Yaw + Roll + Pitch)** (`[0, ±120, 840] mm`) | Yaw `±8°`, Roll `-6°..+14°`, Pitch `-85°..+35°` | Concentric dark-gunmetal spherical hip ball housing (`R = 72 mm`, `MAT_GUNMETAL_AL`) centered directly on `[0, ±120, 840] mm`, nested inside the chamfered bronze pelvic socket — zero popping across full crouch & step. | Bilateral `3× AK80-9` hip actuators (`Ø98 mm` class). | Thigh top cuff unbolts for hip pitch/roll access; bilateral limits prevent thigh clash. |
| **8** | **Corrugated Thighs, Knees & Shanks** (`knee [-33.9, ±120.3, 475.0] mm`) | Knee `-2°..+115°` | Dark charcoal corrugated spring-coil sleeves (`OD = 144 mm`, `ID = 129 mm`, `MAT_CHARCOAL_TPU_BELLOWS`) sized honestly around real `AK80-9` knees & dual ankle pushrods; concentric dark-gunmetal cylindrical knee drum (`R = 66 mm`) shielded anteriorly by a curved satin-bronze floating knee-cap armor plate (`R = 73 mm`). | `AK80-9` knee cassette + dual `AK80-9` ankle cranks (`Z = 230 / 340 mm`) + twin closed-chain pushrods. | Split rear shank clamshell panels expose knee cassette and ankle pushrod cranks. |
| **9** | **Ankles, Armored Boots & Silver Claws** (`ankle [-32.5, ±132.3, 145.0] mm`) | Pitch `±30°`, Roll `±18°` | Dark corrugated ankle gaiter (`R = 62 mm`) seating into a wide, flat-soled sculpted satin-bronze armored boot (`Z = 0..118 mm`) with 3 bolted brushed-silver metallic claws (`MAT_BRUSHED_SILVER_CLAW`) and replaceable `4 mm` black nitrile sole tread (`mu = 0.85`). | Ankle gimbal bearings, twin pushrod lower ball joints, foot load frame. | Top ankle collar unbolts for pushrod ball-joint & sole replacement. |

---

## 3. Agent-Executed Verification & Self-Critique Workflow
1. **Single-Source BRep Pipeline:** `design/v2-metallic/v2-spec.json` + `materials-spec-v2.json` → Python `OCP` builds analytical BRep solids → exports identical `.step` CAD + `.obj` simulation meshes + exact `BRepGProp` mass/COM/inertia.
2. **Three-Sheet PBR Visual Gate (`tools/v2_metallic/verify_v2_pbr_gate.py`):**
   - **Sheet 1:** Hero Standing (Front, 3/4, Side, Rear flush hatch)
   - **Sheet 2:** Full Articulation (Deep Bend, Walking Step, High Arm Raise `+85°/+25°`)
   - **Sheet 3:** Zoomed Joint Close-Ups (Shoulder, Elbow, Hip, Knee, Curled Hand `65°`) + **Translucent X-Ray Internal-Fit Overlay** + `G2` `0.000%` magenta internal-hardware leak check.
3. **Mandatory 6-Point Self-Critique Before User Review:** Every build must pass visual inspection at high resolution on wrists, bent elbows, bent hips, shoulder/bicep line, curled pin-knuckle fingers, and finish fidelity before presentation.
