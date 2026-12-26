# Pokebot Entrypoints (`conda activate pokebot`)

Clean one-line launchers for all critical Pokebot workflows.

## One-Time Conda Setup (Already Installed on This Machine!)

```powershell
conda activate pokebot
```

*(To recreate on a fresh machine: `conda env create -f environment.yml`)*

## Commands

```text
entrypoints/
├── open_hub.py                 # Refresh all 4 HTML portals & open docs/index.html (Purpose, Architecture & Dual Roadmap)
├── launch_companion_app.py     # Launch Hitmonlee Live Web Companion Dashboard (Telemetry, Actions, EN/中文 Chat, QR Wi-Fi, Capabilities)
├── run_owner_playtest.py       # 32-Scenario Physics-Backed Real Owner Day-in-the-Life Playtest across Layers L0 -> L4
├── bench_bringup.py            # Day-1 Workbench Boot POST & single-joint gantry bring-up verification
├── run_cp3_stimulus_suite.py   # Checkpoint 3: Full Sense -> Stimulus -> Response Matrix & Priority Behavior Tree suite
├── run_cp4_chaining_demo.py    # Checkpoint 4: Multi-Room SG Apartment Arena & Action Chaining interrupt demo
├── voice_arena.py              # Live 60 FPS PBR 3D MuJoCo Voice & Mandarin Arena (hands-free mic ON!)
├── train_checkpoint2.py        # Checkpoint 2: Verify all 9 un-cheated RL envs & evaluate saved policies
├── export_gpu_training_pack.py # Package self-contained Cloud GPU RL training archive (RunPod/Lambda/Vast)
├── render_demo_cycles.py       # Tier 1B: Render any MuJoCo physics rollout in Blender Cycles photoreal MP4
├── audit_world_io.py           # Audit 360° Sensors, Tactile Fingers, Power Rails, MuJoCo Parity & Sheet 7
├── run_actions_showcase.py     # 10-scenario Programmed Actions physics & MP4 showcase
├── render_activate_video.py    # Low-light "Hitmonlee, Activate" Blender Cycles MP4 + audio
├── run_playtest.py             # 3D Human Workbench Assembly & Field-Service Playtest
└── verify_embodiment.py        # Full CAD / BOM / DFM / Checkpoint verification gates
```

### Quick Examples

```powershell
conda activate pokebot

# 1. Talk to Hitmonlee live in 3D (English / Mandarin / code-switching — just speak!)
python entrypoints/voice_arena.py

# 2. Refresh and open the central Pokebot Hub in your browser
python entrypoints/open_hub.py

# 3. Re-run Programmed Actions physics & showcase MP4
python entrypoints/run_actions_showcase.py

# 4. Re-render the low-light "Hitmonlee, Activate" video
python entrypoints/render_activate_video.py
```

### Inside the 3D Voice Arena Window
- **Hands-free mic is ON automatically** (no button click needed) — watch the top-left HUD (`MIC STATUS: LISTENING — JUST SPEAK!`).
- **Voice examples:** `"Hitmonlee, Activate"`, `"Hitmonlee, Hayyaa"`, `"飞腿郎，卖萌"`, `"Hitmonlee, lights red"`, `"飞腿郎，变粉色"`, `"Hitmonlee, torch"`, `"停"`.
- **Direct 3D Window Keys (no alt-tab!):** `1` Guard · `2` Hayyaa · `3` T-Pose · `4` Crouch · `5` Dab · `6` Wave · `7` UwU · `A` Activate · `T` Torch · `C` Cycle RGBW Light Color · `S` Stop · `M` Mute/Unmute Mic.
