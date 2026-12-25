# Hitmonlee V2 — Companion Intelligence & Level-Up Roadmap (Day 1 → Autonomous Co-Existence)

## North Star Vision (Ross's Goal)
Build **one permanent, physical Hitmonlee humanoid (`#106`)** that:
1. **Co-exists naturally in an apartment** (and walks outside in Singapore/HK/Tokyo),
2. **Responds to voice, buttons, touch, vision, and environment** via programmed, guided, and learned actions (emotes, walking, jumping, martial strikes, obstacle & human avoidance),
3. **Carries out real household/companion tasks** ("bring me my bottle", "check if the window is open", "follow me"), and
4. **Long-term, levels up via software & compute upgrades** into an autonomous companion with personality, memory, curiosity, and initiative — **without ever needing to build a fresh robot**.

---

## The 5-Layer Behavioral Stack (Plain English)

Real production humanoids (Unitree G1, Figure 02, 1X NEO, Tesla Optimus, Physical Intelligence π0) do **not** run one giant monolithic AI. They run a **5-layer stack** from fastest reflex (500 Hz) to slowest conscious thought (0.2–2 Hz):

| Layer | Name & Rate | What It Does | Robotics Terms Explained | Hitmonlee Status |
|---|---|---|---|---|
| **L0** | **Hardware Reflex & Safety Spine** (`500–1000 Hz`) | Motor torque/PD control, `I²t` winding thermal protection, hard/RF E-stop, `4g` impact protection, fall kill-switch. | **Low-Level PD / WBC Spine** | **DONE (CP1)** |
| **L1** | **Motor Skill Library** (`50 Hz`) | *How* to move the body without falling: **Programmed Actions** (deterministic poses/emotes) + **Guided/Residual RL** (walking, stairs, jumps, push recovery, get-up, boxing/kicks). | **Programmed Actions**, **Guided / Residual RL**, **Pure RL**, **Whole-Body Control (WBC)** | **CP1 Done · CP2 Active** |
| **L2** | **Perception & Reactive Arbiter** (`10–30 Hz`) | Turns raw sensors (8 cams, 360° LiDAR, 60 GHz radar, FLIR, 4-mic DoA, tactile fingers, sole CoP) into a live **Scene Graph** ("Ross is 2.1 m left, chair 0.6 m ahead, floor wet") + safety overrides. | **SLAM**, **Sensor Fusion**, **Behavior Tree (BT)** / **FSM**, **VisionHealth** | **Hardware & WorldIO Done · CP3** |
| **L3** | **Task & Manipulation Policies** (`5–20 Hz`) | Visuomotor policies that look through eye + wrist cameras and move arms/hands/body to complete open-ended physical tasks ("pick up bottle", "press lift button", "hand me towel"). | **VLA (Vision-Language-Action)**, **Generalist / Foundation Robot Model** (e.g. π0, GR00T, OpenVLA, GPT-Ada) | **Hardware Ready (Wrist Cam + Tactile!) · CP4+** |
| **L4** | **Companion Brain, Memory & Free Will** (`0.2–2 Hz`) | Personality, Mandarin/English conversation, episodic memory ("Ross likes quiet after 11pm"), internal drives (curiosity, battery awareness, social affection), and autonomous goal scheduling. | **VLM (Vision-Language Model)**, **Agentic Planner**, **Cognitive / Free-Will Loop** | **Dialogue Stub Done · Long-Term Level-Up** |

---

## Plain-English Dictionary of Modern Robotics Terms

- **Programmed Actions (CP1):** Hand-crafted, deterministic joint trajectories + balance feedback (Guard, Hayyaa, UwU, Dab, Wave, T-Pose, Crouch). 100% predictable, instant to tune, safe.
- **Guided / Residual RL (CP2):** Reinforcement Learning (PPO in MuJoCo) that learns balance, push recovery, and terrain adaptation **on top of** a biomechanical motion prior. Trains 100× faster and moves far more naturally than pure scratch RL.
- **Pure RL:** Tabula-rasa trial-and-error in simulation (millions of falls until it discovers a gait). Great for exotic acrobatics or get-up from arbitrary weird poses once you have cloud GPU clusters (Isaac Lab / MuJoCo MJX).
- **Behavior Tree (BT) / State Machine (CP3):** Explicit priority logic that arbitrates competing stimuli (*E-Stop > Fall Recovery > Avoid Human/Obstacle > Battery Low → Charge > User Command > Free-Roam Idle*). Predictable, auditable, never hallucinates safety.
- **VLM (Vision-Language Model):** A multimodal AI (like Gemini / GPT / Qwen-VL) that sees Hitmonlee's camera images + hears speech and reasons in language ("I see Ross holding a cup; I should ask if he wants a refill or step aside"). It outputs **high-level decisions**, not motor torques.
- **VLA (Vision-Language-Action) / Generalist Model:** A neural policy (like Physical Intelligence `π0`, NVIDIA `GR00T`, `OpenVLA`, or OpenAI's `GPT-Ada`) that takes **camera images (eyes + wrist cam) + a text command ("pick up the mug") + joint angles** and directly outputs **smooth arm/hand/body actions** at 10–50 Hz. Trained via human teleoperation demonstrations + sim data.
- **"Free Will" / Autonomous Co-Existence Engine:** An always-on **Homeostatic / Drive Loop** running on Layer 4:
  - Tracks internal states (`battery`, `temperature`, `boredom/curiosity`, `social_affinity`, `time_of_day`, `apartment_map`).
  - When idle (no direct command from Ross), a Behavior Tree + VLM picks low-risk autonomous behaviors: wander to a sunlit window, stretch/shadow-box in the living room, check on Ross when he enters the apartment, look toward sudden sounds (4-mic DoA + living AMOLED eye gaze), and walk to its charging spot before battery hits 20%.
  - **Hard Guardrail:** Layer 4 *proposes* intents; Layer 2 (safety/clearances) and Layer 0 (torque/thermal/E-stop) can always veto or scale them down.

---

## Why This V1 Physical Build Levels Up Without Starting Over

Your locked **Hitmonlee V2 (`34-DOF`, `38.955 kg`)** hardware was specifically designed so **software is your primary upgrade path for years**:
1. **Already VLA-Ready Sensors:** Eye stereo RGB + **right-wrist close-up USB-UVC camera** (the exact GPT-Ada / π0 inspection view!) + **6× 3-axis tactile fingertips** + 360° LiDAR/60 GHz radar/FLIR + 4-mic DoA. You will NOT need to rip open the robot just to run modern VLAs.
2. **Compute Split (Edge + Wi-Fi 6E / 5G Offload):** Onboard `Jetson Orin NX 16GB` handles Layers 0–2 + local Whisper/TTS + small RL policies at 50 Hz natively. Heavy Layer 3 VLAs and Layer 4 VLMs can stream over your apartment **Wi-Fi 6E (<5 ms latency)** to a home RTX workstation or cloud API — and later you can drop-in swap the rear compute cassette to a **Jetson Thor** without touching the body!
3. **Modular Mechanical Interfaces:** Wrist roll (`RS-00`) uses a standard bolted flange — if in Year 2 you want a 5-finger dexterous hand for fine kitchen tasks, you unbolt the 3-finger hand and swap just the end-effector while keeping the entire body.
4. **Same Digital Twin Forever:** Every new RL skill or VLA fine-tune gets validated in our **exact 38.955 kg MuJoCo / Isaac Sim twin** before pushing OTA to the real robot.
