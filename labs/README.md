# Robotics 101 — Hands-On Labs (`conda activate pokebot`)

Six self-contained 15–20 minute Python/MuJoCo experiments paired directly with **Chapter 13 · Robotics 101** in [`docs/pokebot.html`](../docs/pokebot.html).

```powershell
conda activate pokebot
python labs/lab01_ankle_pushrod_jacobian.py   # M01: Parallel ankle Jacobian & 4g 7075-T6 landing SF
python labs/lab02_can_delay_and_thermal.py    # M02: CAN-FD phase margin collapse + 57 V OVP + I²t thermal
python labs/lab03_so3_mahony_filter.py        # M03: Zero-qpos SO(3) Mahony attitude fusion
python labs/lab04_ppo_clip_and_onnx.py        # M04: GAE(λ), PPO trust region & 0.050 ms ONNX benchmark
python labs/lab05_glass_radar_astar.py        # M05: SG apartment A* & 60 GHz clear-glass radar fusion
python labs/lab06_flow_matching_2d.py         # M06: 45-line PyTorch Conditional Flow Matching vs. MSE crash
```
