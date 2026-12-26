# Hitmonlee V2 Metallic (#106) — Curated Robot Showcase

> **"So show me your robot!"** — Point anyone straight to this folder (or open [`docs/pokebot.html#showcase`](../../../docs/pokebot.html#showcase)) for curated studio builds, action videos, photoreal Cycles motion replays, Sandbox clips, and real-world physical demos.

## Headline Engineering Specs
| Spec | Verified Value |
| :--- | :--- |
| **Height / Mass / DOF** | `1.35 m` · `38.95 kg` (±0.0% CAD ↔ MuJoCo) · `34-DOF` (22 RobStride QDD + 12 XC330 hands) |
| **Power & Cooling** | `842 Wh` 13S4P Molicel P45B · `57 V` 3.25 kW regen OVP clamp · `≤44.5 °C` @ 35 °C Singapore ambient |
| **Sensing & World-I/O** | `8` zero-occlusion cameras · 4D LiDAR L2 · `2×` 60 GHz clear-glass radars · FLIR LWIR · `8×` sole FSRs · `6×` tactile fingertips |
| **Onboard Compute & Brain** | Jetson Orin NX 16 GB + STM32 watchdog · `0.033 ms` folded ONNX · Local Ollama `qwen2.5:3b` (EN/中文) + 3-pillar SQLite |
| **BOM & Buildability** | `$17,954` base / `$20,647` SG all-in (+15%) · `66` CNC STEPs · `15/15` hex-key swept insertions · `32/32` OS Playtest PASS |

## Folder Map
```text
embodiments/hitmonlee_v2/showcase/
├── README.md                  # You are here — shareable spec card & media index
├── 01_hero_builds/            # Studio Cycles 4-view turnaround, internal 7075-T6 skeleton, low-light optics
├── 02_programmed_actions/     # Pitch-dark "Hitmonlee, Activate" & all 7 bilingual programmed actions (.mp4)
├── 03_training_and_sim/       # MuJoCo -> Blender Cycles photoreal walk replay (.mp4), 9 RL skills, city arenas
├── 04_sandbox_and_hud/        # Singapore apartment Sandbox, 2D A* nav overlay, live wrist-cam, Companion Cockpit
└── 05_irl_demos/              # Drop recorded physical build .mp4 clips here -> run `pokebot hub` to auto-publish!
```

## Exporting New MuJoCo / Isaac Rollouts to Photoreal Blender Cycles
Any physics trajectory recorded in MuJoCo or Isaac Lab (`(t, qpos, qvel)` `.npz`) can be reverse-rendered onto the full satin cocoa-bronze metallic Cycles rig with cinema lighting and city backdrops — train fast in physics, render hero demos after the fact!
