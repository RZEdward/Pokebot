# Pokebot Vision, Objectives & 5-Layer Humanoid Architecture

> **Headliner North Star Document** — Defines *why* we are building Hitmonlee (`#106`) and the 151-Robot Pokebot Factory, the exact **5-layer behavioral intelligence stack** (industry standard mapped directly to our codebase & hardware), and how our Checkpoints (`CP1 → CP4+`) level up one permanent physical robot toward general physical intelligence.
>
> **Companion Engineering Doc:** [Future-Proofing, Hardware Modularity & Internal Expansion Map](architecture/future-proofing-and-modularity.md) · **Live Factory Hub:** [Central Hub (`docs/index.html`)](index.html)

---

## 1. Purpose & Objectives

Our objective is to build a **real, full-scale (`1.35 m`, `34-DOF`, `38.955 kg`) physical Hitmonlee humanoid** that:

1. **Co-exists naturally in an apartment** (and walks outdoors across Singapore, Hong Kong, and Tokyo streets),
2. **Responds safely to multimodal inputs + live environment** — English & Mandarin voice, buttons/controllers, touch, vision, LiDAR, radar, thermal, and audio — using a blend of **Programmed Actions**, **Guided / Residual RL**, and **Learned Skills** (emotes, natural walking, stairs, jumping, martial strikes, obstacle & human avoidance),
3. **Carries out practical tasks for Ross** (fetching, inspecting objects up close with its wrist camera, guiding/following, guarding, lighting the way), and
4. **Levels up continuously over years into an autonomous companion with general physical intelligence** — walking around as it pleases, interacting naturally with people, managing its own battery & safety, and learning new skills through **software and modular hardware upgrades, without ever building a fresh robot**.

---

## 2. Industry-Standard 5-Layer Humanoid Stack → Mapped to Pokebot

Every leading humanoid platform (Unitree G1, Figure 02, 1X NEO, Tesla Optimus, Physical Intelligence `π0`, OpenAI `GPT-Ada`) separates intelligence into **5 decoupled frequency layers** from `500 Hz` hardware reflexes up to `0.2–2 Hz` deliberative reasoning. Safety always sits at the bottom and can veto anything above it.

![Pokebot 5-Layer Humanoid Intelligence Architecture](architecture/diagrams/five_layer_stack_architecture.png)

### System Flow & Control Graph (Nodes & Edges)

```mermaid
flowchart TB
    subgraph L4["LAYER 4 · Companion Brain, Memory & Free Will (0.2–2 Hz · Cloud / RTX / Jetson)"]
        VLM["Multimodal VLM & Persona<br/>(EN+ZH Dialogue · Episodic Memory)"]
        DRIVES["Homeostatic Drive Loop<br/>(Battery · Curiosity · Social · Time)"]
        PLAN["Long-Horizon Task Planner<br/>(Multi-Step Chaining · Goals)"]
    end

    subgraph L3["LAYER 3 · Generalist Manipulation & Task Policies (5–20 Hz · RTX Offload / Future Thor)"]
        VLA["VLA / Generalist Policy<br/>(pi0 · GR00T · OpenVLA · GPT-Ada)"]
        INSPECT["Active Wrist-Cam Inspection<br/>(cam_wrist_inspect_right + Tactile)"]
    end

    subgraph L2["LAYER 2 · Perception, World State & Safety Arbiter (10–30 Hz · Orin NX 16GB)"]
        FUSION["360° Multi-Wave Fusion & SLAM<br/>(8 Cams · LiDAR L2 · 2x 60GHz Radar · FLIR · 4-Mic DoA · UWB)"]
        VHEALTH["VisionHealthMonitor<br/>(Rain/Fog/Smudge/Glare + 8W Heater)"]
        BT["Priority Behavior Tree & Safety Gate<br/>(E-Stop > Fall > Human/Obstacle > Low Batt > Cmd > Free Roam)"]
    end

    subgraph L1["LAYER 1 · Whole-Body Motor Skill Library (50 Hz · Orin NX 16GB)"]
        PROG["Programmed Actions (CP1)<br/>(Guard · Hayyaa · UwU · Dab · Wave · T-Pose · Crouch)"]
        GRL["Guided / Residual RL Policies (CP2)<br/>(Omni-Walk · 360° Push · Get-Up · Stairs · Jumps · Dojo · Siuuu · Follow)"]
        EYE["Expressive Output Engine<br/>(Living AMOLED Eyes · Rear OLED · RGBW Halo · 5W Torch · Speech)"]
    end

    subgraph L0["LAYER 0 · Real-Time Safety & Torque Spine (500–1000 Hz · STM32 + CAN-FD)"]
        PD["34-DOF Torque & PD Spine<br/>(22x RobStride RS-04/03/02/00 + 12x XC330)"]
        THERM["I2t Winding Thermal Guard & 4g FEA Envelope"]
        ESTOP["Hard IP65 IDEC + IMDA 433/920MHz RF E-Stop & 200A BMS"]
    end

    DRIVES --> PLAN
    VLM <--> PLAN
    PLAN -->|"High-Level Intent / Task"| BT
    VLA -->|"Arm/Hand/Body Targets"| BT
    INSPECT --> VLA

    FUSION -->|"Live Scene Graph"| BT
    FUSION -->|"Eye + Wrist RGB + Depth"| VLA
    FUSION -->|"Context Summary"| VLM
    VHEALTH -->|"Degraded-Sensor Guard"| BT

    BT -->|"EXECUTE_FULL / REDUCED / REJECT"| PROG
    BT -->|"Velocity / Skill Command"| GRL
    BT -->|"Expression & Audio Cue"| EYE

    PROG -->|"Joint Targets (50 Hz)"| PD
    GRL -->|"Residual Joint Targets (50 Hz)"| PD
    PD --> THERM
    ESTOP -.->|"Hardware Cut (<10 ms)"| PD
    THERM -->|"Thermal Derate / Telemetry"| BT
```

---

## 3. Industry Standard vs. Pokebot Mapping Table

| Layer | Industry Standard Concept | Exact Pokebot Implementation (`src/` + Hardware) | Primary Compute | Checkpoint |
|---|---|---|---|---|
| **L0 · Hardware Reflex & Safety** | Real-time actuator control loop, STO/E-stop, thermal & bus protection (`500–1000 Hz`) | `robot_twin/sim_to_real.py` (`CANLatencyBuffer`, `ThermalI2tTracker`) · 4-ch CAN-FD · STM32 Watchdog · `200A` JBD BMS + 57V OVP chopper · Hard + IMDA RF E-stop | STM32 + `RobStride` FOC drives | **CP1 (DONE)** |
| **L1 · Motor Skill Library** | Deterministic keyframes + **Guided/Residual RL** + **Whole-Body Control (WBC)** (`50 Hz`) | `src/pokebot/control/programmed_actions.py` (7 bilingual actions) · `src/pokebot/sim/training/checkpoint2_rl.py` (9 RL skills: omni-walk, 360° push, get-up, stairs, flat/box jumps, dojo bag, CR7 Siuuu, LiDAR follow) · `pixel_display.py` & `lighting_controller.py` | Onboard `Jetson Orin NX 16GB` | **CP1 Done · CP2 Active** |
| **L2 · Perception & Safety Arbiter** | 3D SLAM, multi-sensor fusion, health diagnostics, deterministic **Behavior Tree (BT)** (`10–30 Hz`) | `src/pokebot/autonomy/world_io.py` + `vision_health.py` + `street_follower.py` · 8 robot cams (incl. right-wrist cam), Unitree L2 LiDAR, 2× TI 60 GHz radar, FLIR 3.5, ReSpeaker 4-mic DoA, 6 tactile fingertips, 8 sole FSRs, Qorvo UWB | Onboard `Jetson Orin NX 16GB` | **Hardware Done · CP3** |
| **L3 · Task & Manipulation (VLA)** | **Vision-Language-Action (VLA)** & Generalist Robot Foundation Models (`π0`, `GR00T`, `OpenVLA`, `GPT-Ada`) (`5–20 Hz`) | Eye stereo RGB + **`cam_wrist_inspect_right`** + 6× 3-axis tactile fingertips (`MLX90393` + `BMP390`) streamed over Wi-Fi 6E (`<5 ms`) to local RTX workstation / cloud VLA endpoint, returning safe joint/gripper deltas validated by L2/L0 | Home RTX GPU / Cloud → Future `Jetson Thor` | **Hardware Ready · CP4+** |
| **L4 · Companion Brain & Free Will** | **Multimodal VLM** + episodic memory + homeostatic drive scheduler (`0.2–2 Hz`) | `src/pokebot/cognition/vlm_router.py` + `src/pokebot/hri/dialogue.py` (bilingual EN+ZH persona, local Qwen 2.5 / API LLM) + 3-pillar SQLite memory, curiosity/battery/social drives, and autonomous idle scheduler gated by L2 BT | Local LLM / Cloud VLM API | **Live · Qwen Ready** |

---

## 4. Behavioral Frameworks Explained (When to Use Which)

- **Programmed Actions (`CP1`):** Hand-crafted, deterministic trajectories + closed-loop COM balance. Best for expressive signature emotes (`Guard`, `Hayyaa`, `UwU`, `Dab`, `Wave`, `T-Pose`, `Crouch`) where style and silhouette precision matter most.
- **Guided / Residual RL (`CP2`):** PPO reinforcement learning that learns balance, push recovery, and terrain adaptation **on top of** a biomechanical motion prior. Trains 100× faster on CPU/single-GPU and produces natural athletic motion without flailing.
- **Pure RL (`CP2+ / Cloud Scale`):** Large-scale scratch exploration (MuJoCo MJX / Isaac Lab on cloud GPUs) for exotic acrobatics or recovery from arbitrary fallen poses.
- **Behavior Trees / Priority Arbiters (`CP3`):** Hard deterministic priority rules (`E-Stop > Fall > Human/Obstacle > Battery Low > User Command > Autonomous Idle`). Guarantees safety never depends on an LLM "remembering" rules.
- **VLA / Generalist Models (`CP4+`):** End-to-end visuomotor neural policies (`π0`, `GR00T`, `OpenVLA`, `GPT-Ada`) that look through Hitmonlee's eyes + right-wrist camera to manipulate novel apartment objects (cups, doors, lift buttons, parcels).
- **Autonomous "Free Will" Loop (`Long-Term`):** A drive-based scheduler (`curiosity`, `social_affinity`, `battery`, `thermal_comfort`, `quiet_hours`) that proposes self-initiated actions when idle — always filtered by L2 safety and L0 torque/thermal protection.

---

## 5. Connectivity, Persistent Memory & Internet Intelligence (Built Into V1!)

Hitmonlee is designed from Day 1 to be a **connected, learning companion** that still works 100% safely when completely offline:

1. **4-Tier Automatic Connectivity (Already in BOM `CMP-01`):**
   - **Tier 1 — Apartment Wi-Fi 6E (`Intel AX210`):** `<5 ms` LAN link to a home RTX workstation (heavy L3 VLA / L4 VLM) + high-speed fiber internet.
   - **Tier 2 — Phone Hotspot Fallback:** Seamless Wi-Fi roaming when traveling with Ross.
   - **Tier 3 — Built-In 5G Mobile Data (`Quectel RM520N-GL` M.2 5G + SIM + Taoglas Crown Antennas):** Hitmonlee has his own 5G SIM (e.g., Singtel / StarHub / Simba in Singapore) for live outdoor internet, remote telemetry, and cloud VLM/research anywhere in the city.
   - **Tier 4 — 100% Offline Autonomy (`Jetson Orin NX 16GB`):** Even in an elevator or basement with zero signal, L0–L2 safety/RL + local `faster-whisper` STT + local `Qwen2.5-3B` / `Gemma-3-4B` VLM keep him walking, speaking EN+ZH, and avoiding obstacles cleanly.
2. **3-Pillar Persistent Memory on Onboard NVMe SSD (`512 GB`, upgradable to `2–4 TB`):**
   - **Spatial & Object Map Memory (3D SLAM + Semantic Scene Graph):** Learns your apartment layout (*Ross's desk, kitchen counter, sofa, balcony door, charging dock*) and remembers where objects live over time.
   - **Episodic & Personal Memory (Local Vector DB + Structured Profile):** Learns your preferences, routines, Mandarin learning level, recognized faces/voices, and past conversations — stored privately on Hitmonlee's own SSD.
   - **Procedural / Skill Memory:** Stores short human-guided demos and corrections (using eye + right-wrist camera + tactile fingertips) so L3 VLA manipulation and L1 skills improve over time.
3. **Live Internet Research & Tool-Calling (Sandboxed in Layer 4):**
   - Ask Hitmonlee anything in English or Mandarin (*weather, MRT directions, restaurant lookups, coding/robotics facts, smart-home controls, timers*). Layer 4 invokes live web search or APIs over Wi-Fi/5G and speaks the answer through the `Visaton K50WP` speaker while displaying visual cards on the rear `128×128` OLED.
   - **Hard Safety Isolation:** Internet tools and LLMs sit strictly in Layer 4; they can propose actions, never override Layer 2 collision/human avoidance or Layer 0 torque/thermal/E-stop protection.
4. **LLM vs. VLM vs. VLA (Model Separation) & Headless Wi-Fi Provisioning:**
   - **One Single VLM = Chat + Personality + Vision + Planning (Layer 4):** An onboard quantized bilingual VLM (`Qwen2.5-3B` / `Qwen2.5-VL` or `Gemma-3-4B-it`, `~2.1–4.5 GB` RAM at `20–35 tok/s` on `Orin NX 16GB`, or cloud Gemini/GPT when online) handles English + Mandarin conversation, visual scene reasoning, episodic memory, and web-search tool calls.
   - **Separate VLA = Specialist Motor Cortex (Layer 3):** Built from a VLM backbone plus a continuous motor action head (`π0`, `GR00T`, `OpenVLA`, `GPT-Ada`) that outputs `5–20 Hz` smooth arm/hand trajectories from eye + right-wrist camera frames + tactile fingertips.
   - **4 Zero-Pain Headless Setup & Wi-Fi Provisioning Flows (No Screen/Keyboard Needed):**
     1. *QR Code on Rear `128×128` OLED + Captive Portal:* On boot in a new location, `Intel AX210` opens `Hitmonlee-Setup-106` and displays a QR code on the rear OLED → scan with iPhone → `http://hitmonlee.local` → pick Wi-Fi & save.
     2. *Bluetooth 5.3 (BLE) Provisioning:* Push Wi-Fi credentials from phone/laptop over BLE even when offline.
     3. *Zero-Touch Remote via Built-In 5G SIM + Tailscale VPN:* Open `http://hitmonlee-106:8080` from anywhere in Singapore to manage Wi-Fi, logs, or OTA updates.
     4. *Physical IP67 USB-C / Gigabit RJ45 Service Flap (`PWR-03`):* Direct wired laptop connection for Day-1 workbench bring-up.

---

## 6. Complete End-to-End Solution Roadmap (Digital Twin → General Physical Intelligence)

| Phase / Checkpoint | Focus | Key Engineering Deliverables | Status |
|---|---|---|---|
| **CP1 — Physical Embodiment, World I/O & Programmed Actions** | Visual craft, DFM, playtest, live BOM & bilingual emotes | 1:1 CAD (`66` STEP + `54` 3MF), `15/15+11/11+6/6+7/7` Workbench Playtest, `14/14` World-IO & 8-cam 0% occlusion, `0.00%` mass parity (`38.955 kg`), 100% live EN+中文 BOM (`$17,944` base), 7 bilingual programmed actions | **APPROVED (`1265e8a`)** |
| **CP2 — Learned Actions (RL) + PBR & Cycles Demo Bridge** | Athletic motion & visual sim realism | 9 RL/athletic skills (`walk_omni`, `push_balance`, `fall_getup`, `stairs`, `flat_jump`, `box_jump`, `dojo_combat`, `siuuu_spin`, `obstacle_follow`) + Tier 1A 60 FPS PBR MuJoCo + Tier 1B MuJoCo→Cycles photoreal physics replay | **ACTIVE NOW** |
| **CP3 — Full Sense → Stimulus → Response Matrix** | Deterministic reactive safety & sensor fusion | Layer 2 Behavior Tree mapping every sensor (360° vision/LiDAR/60GHz radar/FLIR, tactile fingers, sole CoP, 4-mic DoA, rain/fog/glare `VisionHealthMonitor`) to safe overrides & graceful action degradation | Next after CP2 |
| **CP4 — Complex Arenas, Chaining & Multi-Stimulus Fusion** | Real-world complexity in simulation | Multi-room apartment & SG/HK/Tokyo city arenas, multi-action command chaining, simultaneous conflicting stimuli, local `Qwen2.5` / `Gemma-3` + memory + web-search agent loop in sim | Next after CP3 |
| **CP5 — Procurement, Fabrication & Physical Assembly** | Ordering & building the real robot | Execute [Master EN+中文 PO Playbook](../embodiments/hitmonlee_v2/reports/procurement_master_sourcing_sg_sz.md) → receive JLCCNC/JLC3DP/RobStride/DigiKey parts in SG → follow `assembly_manual.md` + gantry bring-up rig (`RIG-01`) | Physical Build |
| **CP6 — Sim-to-Real Bring-Up & Apartment Co-Existence** | First real-world steps & daily companion | Bench-test single joints → tethered gantry stand/walk → deploy CP1–CP4 policies onto `Orin NX 16GB` → apartment SLAM mapping, bilingual Mandarin companion, 5G + Wi-Fi 6E online brain | Physical V1.0 |
| **CP7 — Generalist Manipulation (VLA Level-Up)** | Practical household tasks | Stream eye + right-wrist cam + tactile fingers to open-source VLA (`π0` / `GR00T` / `OpenVLA` / `GPT-Ada`) via home RTX / cloud → pick-and-place, object fetch, lift buttons, continuous learning from demos | OTA V2.0 |
| **CP8 — Autonomous Co-Existence & Modular Hardware Level-Up** | Long-term general physical intelligence | Enable Layer 4 homeostatic drive loop (self-initiated wandering, curiosity, social interaction, auto-docking in Bay E2) + optional drop-in `Jetson Thor` & 5-finger bolt-on wrist upgrade | OTA V3.0+ |
