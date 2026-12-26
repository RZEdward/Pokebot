# Pokebot Entrypoints (`entrypoints/`)

Clean, standardized one-line launchers (`conda activate pokebot && python entrypoints/<domain>/<verb>_<target>.py`), grouped by engineering lifecycle:

## `runtime/` — Interactive Apps & Hardware Bring-Up
- `python entrypoints/runtime/launch_sandbox_arena.py --qwen` — 60 FPS Singapore Apartment 3D Sandbox + local Qwen 2.5
- `python entrypoints/runtime/launch_companion_cockpit.py` — PIN-authenticated Web Cockpit (`http://127.0.0.1:8765`, 10 Hz SSE)
- `python entrypoints/runtime/open_documentation_hub.py` — Rebuild & open `docs/pokebot.html`
- `python entrypoints/runtime/run_bench_bringup.py` — Day-1 gantry Boot POST & hardware bring-up

## `training/` — RL Verification, Autonomy & Cloud GPU Packs
- `python entrypoints/training/export_gpu_training_pack.py` — Export self-contained RunPod / Lambda RTX 4090 training zip
- `python entrypoints/training/run_rl_framework_verify.py` — Verify all 9 un-cheated CP2 RL environments
- `python entrypoints/training/run_stimulus_suite.py` — Verify L2 Sense-Stimulus Matrix & Priority Behavior Tree
- `python entrypoints/training/run_apartment_nav_demo.py` — Verify multi-room A* navigation & 60 GHz clear-glass halt

## `factory/` — Physical CAD, World-I/O & Photoreal Renders
- `python entrypoints/factory/verify_embodiment_cad.py` — Run CAD checkpoint, ROM & containment verification
- `python entrypoints/factory/verify_world_io_parity.py` — Run 14-gate 360° World-I/O & sensor parity audit
- `python entrypoints/factory/render_activate_video.py` — Render pitch-dark `"Hitmonlee, Activate"` showcase video
- `python entrypoints/factory/render_actions_showcase.py` — Render all 7 bilingual programmed actions showcase video
- `python entrypoints/factory/render_cycles_replay.py` — Reverse-render a MuJoCo `.npz` rollout onto the Blender Cycles metallic rig

## `qa/` — End-to-End Playtests
- `python entrypoints/qa/run_owner_playtest.py` — 32-scenario L0 → L4 physics-backed Owner Playtest
- `python entrypoints/qa/run_workbench_playtest.py` — 3D hex-key assembly & field-service workbench playtest
