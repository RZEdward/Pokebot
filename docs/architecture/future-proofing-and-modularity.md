# Future-Proofing, Hardware Modularity & Internal Expansion Architecture

> **Core Principle:** Build **one permanent, physical Hitmonlee V2 Metallic (`#106`, `34-DOF`, `38.955 kg`)** that works reliably on Day 1 for programmed & RL companion behaviors — while baking in **clean mechanical interfaces, reserved internal volume, power headroom, and decoupled software buses** so Hitmonlee can level up all the way to VLA manipulation and autonomous general physical intelligence without ever building a fresh robot.
>
> **Companion Headliner Doc:** [Vision, Objectives & 5-Layer Architecture](../architecture/vision-and-architecture.md)

---

## 1. Visual Modularity & Internal Expansion Blueprint

![Hitmonlee V2 Hardware Modularity & Internal Expansion Map](diagrams/hardware_modularity_and_expansion_map.png)

---

## 2. Software Decoupling: How Intelligence Levels Up Without Rewrites

Every layer communicates over **strict typed contracts** (never spaghetti coupling), so upgrading a brain module is a drop-in swap:

```mermaid
flowchart LR
    subgraph SENSORS["Physical / Sim Sensors (Same Schema)"]
        S1["8x RGB/Depth/Thermal Cams"]
        S2["LiDAR L2 + 2x 60GHz Radar"]
        S3["6x Tactile + 8x Sole FSR"]
        S4["4-Mic DoA + UWB + Dual IMU"]
    end

    subgraph BUS["Decoupled Core Contracts (src/pokebot/{hri,control,autonomy}/)"]
        WIO["WorldIO Snapshot<br/>(world_io.py)"]
        VH["VisionHealthMonitor<br/>(vision_health.py)"]
        ARB["BehaviorTree & Safety Arbiter<br/>(CP3 Upgradeable)"]
        ROUTER["Skill & Policy Router<br/>(Programmed / RL / VLA)"]
    end

    subgraph EXEC["Deterministic Motor & Expression Spine"]
        SPINE["34-DOF PD + I2t Thermal + E-Stop<br/>(500 Hz Real / MuJoCo)"]
        EXP["Living AMOLED Eyes + Rear OLED + RGBW + Speech"]
    end

    S1 & S2 & S3 & S4 --> WIO
    WIO --> VH --> ARB
    ARB --> ROUTER
    ROUTER -->|"Swap: Keyframe -> PPO -> VLA"| SPINE
    ROUTER --> EXP
```

### Why This Prevents Lock-In
1. **Sim-to-Real Parity:** The exact `WorldIO` snapshot & `34-DOF` action schema runs identically in MuJoCo (`500 Hz`), Isaac Sim (OpenUSD), and on the physical Jetson Orin NX.
2. **Swap Any Skill Independently:** Today `"walk"` calls our PPO policy (`policies/walk_omni/`); tomorrow you can drop in a cloud-trained Isaac Lab / MJX locomotion policy or a `π0` / `GR00T` VLA manipulation policy by updating one router entry.
3. **Edge + Wi-Fi 6E / 5G Hybrid Compute:**
   - **Onboard (Zero Latency, Offline-Safe):** `Jetson Orin NX 16GB` runs L0–L2 (`500 Hz` CAN-FD via STM32, `50 Hz` RL locomotion, `30 Hz` LiDAR/radar safety, local Whisper EN+ZH wake-word, living AMOLED eyes). Even if Wi-Fi drops completely, Hitmonlee stays 100% balanced, safe, and responsive.
   - **Apartment RTX PC / Cloud Offload (`<5 ms` over Intel AX210 Wi-Fi 6E / Quectel 5G):** Heavy 7B–70B VLMs (Layer 4) and 3B–7B VLA generalist models (Layer 3) run remotely on your GPU rig or cloud API and stream high-level intents or `10–20 Hz` arm/hand targets back to Hitmonlee's safety arbiter.

---

## 3. Hardware Modularity & Upgrade Interfaces (Designed Into V1!)

| Modular Subsystem | Day 1 Locked V1 Build (`38.955 kg`) | Future Level-Up Path (Zero Chassis Redesign!) | Exact Mechanical / Electrical Interface |
|---|---|---|---|
| **1. Compute Cassette** | `Seeed reComputer J4012` (`Jetson Orin NX 16GB`, 19V 5A rail, `130×120×58 mm`) | Drop-in swap to **NVIDIA Jetson Thor** or next-gen AI SoM (`100–200+ TOPS` onboard VLA!) | Rear clamshell service hatch (`4× M4` captive bolts), isolated `19V` rail (expandable to `24V` brick on same PDB footprint), 4-port USB3 + 4-ch CAN-FD + M.2 5G/Wi-Fi 6E. |
| **2. End-Effectors (Hands)** | Active 3-finger hands (`12× ROBOTIS XC330-T288-T`, 6× tactile flex PCBs, right-wrist GPT-Ada inspection cam) | Drop-in swap to **5-finger dexterous anthropomorphic hands** (e.g., Inspire / Ability / LEAP / Sharpa-class) for fine household manipulation | Standardized bolted flange on `RS-00` wrist-roll output (`4× M4` bolt circle) + dedicated `11.1V 10A` trimmed rail (111W capacity!) + locking `JST-GH` USB/TTL pass-through conduit. |
| **3. Battery Cassette** | Rear-pull `13S4P Molicel P45B` (`842 Wh`, `48V`, `200A` JBD BMS, 4-min swap) | Drop-in **solid-state / silicon-anode `1,300–1,600 Wh` pack** (2× runtime) + **autonomous self-docking charging** | Rear sliding cassette (`198×145×78 mm`) + `XT90S` blind-mate upgrade path + `Weipu SP21 30A` charge port wired with drive-inhibit & `20A` fuse (supports future rear magnetic pogo dock!). |
| **4. VLA Vision & Tactile Suite** | Already built-in: Stereo eye RGB + **`cam_wrist_inspect_right`** + D435i depth + Unitree L2 LiDAR + 2× 60 GHz radar + FLIR 3.5 + 6× 3-axis tactile fingertips | Add **left-wrist inspection cam** (USB3 hub already has a spare port!) or upgrade to next-gen global-shutter stereo / solid-state LiDAR | Through-visor optical baffle tubes + spare USB3 port on industrial hub + `5V 8A` clean sensor rail (`29%` spare headroom) + `12V 3A` dedicated LiDAR rail (`62%` spare headroom!). |
| **5. Power & Thermal Headroom** | 5 isolated DC-DC rails (`19V`, `11.1V`, `5V`, `12V LiDAR`, `12V Lgt/Aud`) + dual `Delta BFB0712HH-A` (`30.6 CFM` free-air, `44.5 °C` @ `35 °C` SG outdoor) | Supports `+35 W` extra compute/VLA accelerator or upgraded dexterous hands without overheating even in tropical Singapore | All 5 rails currently run `<= 71%` peak load (`>= 29%` continuous headroom); `Delta 7525` dual blowers have `40+ °C` margin below `85 °C` Orin throttle. |

---

## 4. Reserved Internal Torso Expansion Bays (Pre-Planned Coordinates)

All 19 active COTS torso modules were verified with `0` collisions (`sensor_io_audit.py`). Below are the **pre-reserved internal growth zones** inside Hitmonlee's monocoque torso (in torso-local mm, origin at waist-torso interface) kept deliberately clear for future hardware upgrades:

| Reserved Bay | Torso-Local Coordinates `(X, Y, Z)` mm | Available Envelope | Intended Future Upgrade(s) |
|---|---|---|---|
| **Bay E1 — Upper-Front AI Co-Processor Slot** | `(+45, 0, +270)` | `95 × 110 × 35 mm` | Dedicated Edge NPU / Hailo-10 / Coral-next or Jetson Thor carrier thermal spreader |
| **Bay E2 — Lower-Rear Auto-Dock Relay Bay** | `(-105, 0, +95)` | `65 × 120 × 45 mm` | Magnetic blind-mate autonomous charging pogo contacts + contactor relay (parallel to `Weipu SP21`) |
| **Bay E3 — Left-Wrist Conduit Expansion** | Left forearm conduit (`7/7` verified) | `12 mm` ID channel | Mirror `cam_wrist_inspect_left` USB-UVC camera for dual-arm bimanual VLA manipulation |
| **Bay E4 — Upper-Crown RF / Audio Dome** | `(-15, ±55, +495)` | `2× 45 × 45 × 25 mm` | Secondary UWB rear anchor, millimeter-wave presence module, or directional beamforming mic upgrade |
| **Bay E5 — Side-Flank Auxiliary Rail Tap** | `(0, ±125, +170)` | `40 × 28 × 60 mm` | Future haptic torso feedback actuator, environmental air-quality/VOC sensor, or auxiliary LiDAR |

---

## 5. Level-Up Timeline (How Your Robot Grows Over Time)

1. **Stage V1.0 (Real Build Bring-Up):** Onboard `Orin NX 16GB` runs L0 safety, CP1 bilingual programmed actions, CP2 RL walk/balance/stairs/jumps/dojo, and CP3 reactive sensor safety in your apartment.
2. **Stage V1.5 (Software-Only OTA):** Enable Wi-Fi 6E offload to your home RTX PC / cloud VLM → Hitmonlee gains rich bilingual memory, sees & comments on your apartment, and chains multi-step requests (`CP4`).
3. **Stage V2.0 (Software + Optional Left Wrist Cam):** Fine-tune an open-source **VLA** (`π0` / `GR00T` / `OpenVLA`) using Hitmonlee's eye + wrist cameras + tactile fingers → Hitmonlee picks up bottles, tidies objects, presses lift buttons, and hands you items.
4. **Stage V3.0 (Modular Swap Only — Same Robot Body!):** Drop-in swap the rear compute cassette (`Orin NX` → `Jetson Thor`) + optional bolt-on 5-finger hands + magnetic auto-dock charger → fully onboard autonomous companion co-existence with zero fresh-robot rebuild.
