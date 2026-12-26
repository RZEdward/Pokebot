# Pokebot Entrypoints (`conda activate pokebot`)

Clean one-line launchers for all critical Pokebot workflows (also available via the unified `pokebot` CLI).

## One-Time Conda Setup

```powershell
conda activate pokebot
```

*(To recreate on a fresh machine: `conda env create -f environment.yml`)*

## Commands

```text
entrypoints/
├── sandbox_arena.py            # Live 60 FPS Full-Stack 3D MuJoCo Sandbox Arena (SG Apartment, Voice, A*, ONNX, Qwen Brain)
├── launch_companion_app.py     # Launch Hitmonlee Authenticated Companion Web Cockpit (10 Hz SSE, Radar, Chat, Capabilities, QR Wi-Fi)
├── open_hub.py                 # Refresh 11-chapter docs/index.html + all 4 HTML portals & open in browser
├── run_owner_playtest.py       # 32-Scenario Physics-Backed Real Owner Day-in-the-Life Playtest across Layers L0 -> L4
├── bench_bringup.py            # Day-1 Workbench Boot POST & single-joint gantry bring-up verification
├── run_cp3_stimulus_suite.py   # Checkpoint 3: Full Sense -> Stimulus -> Response Matrix & Priority Behavior Tree suite
├── run_cp4_chaining_demo.py    # Checkpoint 4: Multi-Room SG Apartment Arena & Action Chaining interrupt demo
├── voice_arena.py              # Backward-compatible alias to sandbox_arena.py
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

# 1. Test-drive Hitmonlee live in the Singapore Apartment Sandbox (EN / 中文 / Singlish + A* + Qwen)
pokebot sandbox --arena sg_apartment
# (or: python entrypoints/sandbox_arena.py)

# 2. Refresh and open the 11-chapter Pokebot Factory Engineering Hub
pokebot hub

# 3. Launch the authenticated Companion Web Cockpit (10 Hz SSE + 360° Radar + Capability Toggles)
pokebot app --port 8765

# 4. Run the 32-scenario physics-backed Owner Playtest
pokebot playtest
```

### Inside the 3D Sandbox Arena Window
- **Hands-free mic is ON automatically** (no button click needed) — watch the top-left HUD (`MIC STATUS: LISTENING — JUST SPEAK!`).
- **Voice examples:** `"Walk to study desk"`, `"Go to kitchen"`, `"Go to bathroom"` (geofence refusal!), `"Where is my water bottle?"`, `"Hitmonlee, Activate"`, `"Hitmonlee, Hayyaa"`, `"飞腿郎，卖萌"`, `"Hitmonlee, lights red"`, `"停"`.
- **Direct 3D Window Keys (no alt-tab!):** `1` Guard · `2` Hayyaa · `3` T-Pose · `4` Crouch · `5` Dab · `6` Wave · `7` UwU · `W` ONNX Walk · `D` A* Study Desk · `K` A* Kitchen · `A` Activate · `T` Torch · `C` RGBW Color · `H` Head-Pat · `S` Stop · `M` Mute Mic.
