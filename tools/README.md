# Pokebot Offline & Remote Engineering Tools (`tools/`)

Standalone engineering utilities that run offline or on remote GPU instances (distinct from `entrypoints/`, which launch local Pokebot workflows):

- **`tools/training/train_cp2_gpu.py`** — Standalone Cloud GPU (RTX 4090 / A100) PPO trainer for all 9 CP2 athletic RL skills.
- **`tools/training/benchmark_onnx_policy.py`** — Measures folded ONNX edge latency (`p50`/`p99`) and `<1e-5` PyTorch parity.
- **`tools/telemetry/export_flight_replay.py`** — Generates standalone offline 500 Hz oscilloscope HTML replays from `.npz` flight logs.
- **`tools/learning/render_r101_animations.py`** — Generates the 5 dark-Obsidian Robotics 101 physics/math MP4 animations & posters.
