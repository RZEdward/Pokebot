# Cloud GPU RL Training Guide — Checkpoint 2 (9 Honest Skills)

Laptop CPUs are great for developing, debugging, and verifying physics/rewards at 500 Hz, but training genuinely athletic humanoid skills on **un-cheated real geometry** (90° vertical concrete stairs, explosive `>=15 cm` vertical jumps, vertical `+14 cm` plyo box mounts, and pure-physical `>=150°` CR7 Siuuu airborne spins) needs **2M–4M parallel environment steps per skill** on a GPU box.

This guide gives you exact copy-paste commands to train all 9 skills on **RunPod**, **Lambda Labs**, or **Vast.ai** for roughly **$3–$8 total**.

---

## 1. Recommended Cloud GPU Spec

| Provider | Machine | vCPU / RAM | Hourly Cost | Est. Time (All 9 Skills) |
|---|---|---|---:|---:|
| **RunPod / Vast.ai** | 1× RTX 4090 (24 GB) | 32 vCPU / 64 GB RAM | ~$0.40–$0.70/hr | ~2.5 – 4.5 hrs (~$2–$3) |
| **Lambda / RunPod** | 1× L40S or A100 (48–80 GB) | 32–64 vCPU / 128 GB RAM | ~$1.10–$1.80/hr | ~1.5 – 3.0 hrs (~$3–$5) |

> **Why CPU cores matter with MuJoCo CPU `SubprocVecEnv`:** Standard MuJoCo steps physics on CPU cores while PyTorch PPO updates weights on CUDA. Pick a GPU instance with **at least 32 vCPUs** so `--n-envs 32` runs at full speed (~12,000–25,000 env steps/sec).

---

## 2. Option A — Clone Directly From GitHub (Recommended)

```bash
git clone <your-pokebot-repo-url> pokebot
cd pokebot
pip install mujoco gymnasium stable-baselines3 tensorboard trimesh imageio imageio-ffmpeg pillow

# Quick 10-second sanity check (zero wasted compute)
python tools/training/train_cp2_gpu.py --skill all --dry-run

# Launch full 9-skill training on GPU + 32 parallel MuJoCo envs
python tools/training/train_cp2_gpu.py --skill all --n-envs 32 --device cuda
```

## 3. Option B — Upload the Self-Contained GPU Pack (No Git Auth Needed)

Generate the minimal `.zip` locally on your Windows laptop:

```powershell
conda activate pokebot
python entrypoints/training/export_gpu_training_pack.py
```

Upload `embodiments/106_hitmonlee/reports/106_hitmonlee_gpu_pack.zip` to your GPU instance, then run:

```bash
unzip 106_hitmonlee_gpu_pack.zip -d pokebot && cd pokebot
pip install mujoco gymnasium stable-baselines3 tensorboard trimesh imageio imageio-ffmpeg pillow
python tools/training/train_cp2_gpu.py --skill all --n-envs 32 --device cuda
```

---

## 4. Target Timesteps & Honest Pass Criteria (All 9 Un-Cheated Skills)

| # | Skill ID | Real Arena Geometry (Zero Cheating) | Default GPU Steps | Strict Pass Gate |
|---|---|---|---:|---|
| 1 | `walk_omni` | Flat PBR track, randomized `(vx, yaw)`, wet/dry μ & shoves | `1.5M` | Dist `>= 2.5 m`, clearance `>= 3 cm`, 0 falls |
| 2 | `push_balance` | Wet granite pad (`μ=0.45`) + 360° directional shoves | `1.0M` | Survive 4 shoves (`+85/-80/+70/-70 N`), tilt `< 28°` |
| 3 | `fall_getup` | Collapsed deep-crouch / tilted start inside ±22° ankle stop | `2.0M` | Self-right to `z >= 0.62 m`, `upright >= 0.96` |
| 4 | `stairs` | **Real 90° vertical 5-step concrete stairs** (`12 cm × 34 cm`, ZERO ramps) | `3.0M` | Climb `>= 2` real vertical steps (`+22 cm`), 0 falls |
| 5 | `flat_jump` | Flat PBR track | `2.5M` | Both feet airborne `>= 15 cm`, `< 4.0g` landing, `<= 15 cm` drift |
| 6 | `box_jump` | **Real vertical `+14 cm` plyo box** (ZERO ramp) | `3.0M` | Airborne clear lip & balanced hold on top deck |
| 7 | `dojo_combat` | Real `16 kg` 2-axis pendulum heavy punching bag | `1.5M` | `>= 3` strikes swinging bag `>= 5°`, 0 balance loss |
| 8 | `siuuu_spin` | Flat PBR track (**ZERO fake external yaw torque**) | `3.5M` | Both feet airborne `>= 12 cm`, physical spin `>= 150°`, upright landing |
| 9 | `obstacle_follow` | Cluttered bollard corridor + live 74-dim `mj_ray` LiDAR + UWB obs | `2.0M` | Progress `>= 2.0 m` toward UWB beacon, `0` bollard hits |

---

## 5. Monitor Live Telemetry & Bring Trained Policies Home

While training runs on the cloud box, watch live reward/entropy curves with TensorBoard:

```bash
tensorboard --logdir embodiments/106_hitmonlee/reports/tb_cp2 --port 6006 --bind_all
```

When training finishes, download `embodiments/106_hitmonlee/policies/` back to your laptop and run:

```powershell
conda activate pokebot
python entrypoints/training/run_rl_framework_verify.py --record-videos
python entrypoints/factory/render_cycles_replay.py --bundle embodiments/106_hitmonlee/policies/siuuu_spin/replay_bundle.npz --out embodiments/106_hitmonlee/reports/videos/cp2_siuuu_cycles.mp4
python entrypoints/runtime/open_documentation_hub.py
```

---

## 6. Future Scale-Out: MuJoCo MJX & NVIDIA Isaac Lab (1,000–4,096 Parallel Envs on 1 GPU)

When you are ready to scale beyond 32 CPU-stepped workers to **4,096 GPU-accelerated parallel environments** (cutting 3M-step training down to ~4 minutes per skill):

- **MuJoCo MJX (JAX):** Reuses the exact `embodiments/106_hitmonlee/build/arenas/cp2_*.xml` files directly with zero geometry re-authoring.
- **NVIDIA Isaac Lab (OpenUSD):** Exports directly from `embodiments/106_hitmonlee/build/hitmonlee_v2_metallic.urdf` + `src/pokebot/factory/export/isaac_usd.py` with identical joint ranges, inertias, and RobStride torque/thermal bounds.
