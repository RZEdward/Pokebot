# Robotics 101 — From Physics & Quant to Frontier Humanoids

**Target Audience:** Quantitative & physics-trained builders (Master's in Physics / Quant Analyst background) entering robotics from zero while working full-time alongside AI tooling. Assumes fluency in linear algebra, multivariable calculus, ODEs, Lagrangian mechanics, probability/SDEs, and Python — skips undergrad math review and goes straight to the spatial algebra, mechatronics, toolchain, RL, VLA, and World Model machinery running inside **Hitmonlee V2 (#106)**.

**Dual-Depth Study Paths (Interactive Toggle inside `docs/pokebot.html#robotics-101`):**
- **Builder Brief (~4.5 hrs):** Executive intuition, system boundaries, failure modes, and AI-oversight checklists across all 10 modules (`M01–M03`, `T01–T03`, `M04–M07`).
- **Full Depth (~22 hrs):** Complete worked equations with hoverable symbol definitions + Hitmonlee numerical injections, 5 Obsidian physics animations, 6 runnable coding labs (`labs/README.md`), and 30 3-style mastery exam questions.

**Core Learning Rule:** Never study theory in isolation. Every equation maps directly to a real file in `src/pokebot/`, summarized best-in-class external lectures/papers, and a runnable hands-on lab on your laptop (`pytest tests/learning/test_robotics_101_labs.py`).

---

## M01 · Spatial Mechanics, Closed-Chain Ankles & QDD Actuators
- **Core Equations:**
  - Manipulator Dynamics: $\mathbf{M}(\mathbf{q})\ddot{\mathbf{q}} + \mathbf{C}(\mathbf{q},\dot{\mathbf{q}})\dot{\mathbf{q}} + \mathbf{g}(\mathbf{q}) = \boldsymbol{\tau} + \mathbf{J}^T(\mathbf{q})\mathbf{f}_{\text{ext}}$
  - Parallel Pushrod Ankle Coupling: $\boldsymbol{\tau}_{\text{ankle}} = \mathbf{J}_a^T(\theta_p, \theta_r)\mathbf{f}_{\text{rods}}$
  - QDD MIT-Mode Impedance Control: $\tau = K_p(q^* - q) + K_d(\dot{q}^* - \dot{q}) + \tau_{\text{ff}}$
- **Why It Matters on Hitmonlee:** Explains why we chose low-gear-ratio RobStride QDD actuators (backdrivable, impact-tolerant torque control) and why twin rear 7075-T6 pushrods keep ankle inertia low in the foot.
- **Curated External Anchors:**
  - *Kevin Lynch — Modern Robotics* (Northwestern free book + short YouTube videos, Ch. 3–8): https://hades.mech.northwestern.edu/index.php/Modern_Robotics
  - *Ben Katz — A Low Cost Modular Actuator for Dynamic Robots* (MIT Cheetah thesis — exact ancestor of RobStride RS): https://dspace.mit.edu/handle/1721.1/118671
- **Read Hitmonlee's Code:** `src/pokebot/hal/robstride_can.py`, `src/pokebot/hal/wire_codecs.py`, `src/pokebot/hal/actuator_specs.py`
- **20-Min Lab:** Inspect MIT-mode 8-byte CAN-FD packing in `wire_codecs.py` and run `pytest tests/hal_and_os/test_wire_codecs_and_ota.py -v` to see round-trip quantization error across `KP / KD / tau_ff`.

---

## M02 · 48 V Power Electronics, Thermal $I^2t$ & 500 Hz Real-Time OS
- **Core Equations:**
  - Winding Thermal ODE: $C_{\text{th}}\frac{dT}{dt} = I^2 R(T) - \frac{T - T_{\text{amb}}}{R_{\text{th}}}, \quad R(T)=R_0[1+\alpha_{\text{Cu}}(T-T_0)]$
  - Phase Margin Loss Under Bus Delay $\Delta t$: $\Delta \phi = -\omega_c \Delta t$
- **Why It Matters on Hitmonlee:** Landing from a jump drives actuators as generators (regenerative back-EMF spiking bus voltage above 54.6 V → why we need a 57 V OVP brake chopper), winding heat builds as $I^2 t$ (not linear in torque), and a 2 s LLM pause must NEVER stall the 500 Hz L0 loop.
- **Curated External Anchors:**
  - *Russ Tedrake — MIT 6.8210 Underactuated Robotics* (Control Limits & Stability): https://underactuated.mit.edu/
  - *TI Motor Drive & Regenerative Braking / FOC App Notes*: https://www.ti.com/motor-drivers/overview.html
- **Read Hitmonlee's Code:** `src/pokebot/hal/bms_estop.py`, `src/pokebot/hal/sim_to_real.py`, `src/pokebot/os/scheduler.py`
- **20-Min Lab:** Run `pytest tests/hal_and_os/test_rt_isolation.py -v` and inspect `embodiments/106_hitmonlee/reports/flight_replay_sample.html` to verify `<5 ms` L0 jitter while L4 sleeps for `2.0 s`.

---

## M03 · Manifold State Estimation ($\mathrm{SO}(3)$) & Whole-Body Control
- **Core Equations:**
  - Attitude Error on $\mathrm{SO}(3)$: $\mathbf{e}_R = \frac{1}{2}(\mathbf{R}^T\mathbf{R}_d - \mathbf{R}_d^T\mathbf{R})^\vee$
  - Contact-Switched Velocity Update: $\hat{\mathbf{v}}_b = -\mathbf{R}_b\big(\mathbf{J}_f(\mathbf{q})\dot{\mathbf{q}} + \boldsymbol{\omega}_b \times \mathbf{p}_{bf}\big)$ when $F_{\text{FSR}} > F_{\text{th}}$
- **Why It Matters on Hitmonlee:** On a real robot there is NO `qpos[0:3]` oracle — you only have noisy dual IMUs (MTi-3 + BMI088), joint encoders, and 8× sole FSRs. You must fuse them on the rotation manifold and detect wet-tile slip before the robot falls.
- **Curated External Anchors:**
  - *Hartley et al. — Contact-Aided Invariant Extended Kalman Filtering for Robot State Estimation* (IJRR): https://arxiv.org/abs/1904.09251
  - *ETH Zurich Robot Dynamics Lecture Notes* (Hutter / Siegwart): https://arxiv.org/abs/1705.05065
- **Read Hitmonlee's Code:** `src/pokebot/control/state_estimator.py`, `src/pokebot/control/skill_blender.py`, `src/pokebot/control/programmed_actions.py`
- **20-Min Lab:** Run `pytest tests/control_and_autonomy/test_state_estimator_and_blender.py -v` and inspect how `ContactSwitchedStateEstimator` rejects wet bathroom tile slip without touching `qpos[0:3]`.

---

## M04 · Deep RL, Asymmetric Actor-Critic & Sim-to-Real Locomotion
- **Core Equations:**
  - PPO Clipped Surrogate: $L^{\text{CLIP}}(\theta) = \mathbb{E}_t\Big[\min\big(r_t(\theta)\hat{A}_t,\ \text{clip}(r_t(\theta), 1-\epsilon, 1+\epsilon)\hat{A}_t\big)\Big]$
  - Generalized Advantage Estimation: $\hat{A}_t^{\text{GAE}} = \sum_{l=0}^{\infty}(\gamma\lambda)^l \delta_{t+l}, \quad \delta_t = r_t + \gamma V(s_{t+1}) - V(s_t)$
- **Why It Matters on Hitmonlee:** Directly mirrors stochastic optimal control / HJB with variance reduction. The **Asymmetric Critic** sees ground-truth COM, friction, and contacts during training, while the **Deployable Actor** sees ONLY noisy IMU + encoders — then folds `VecNormalize` into standalone `<0.05 ms` ONNX.
- **Curated External Anchors:**
  - *OpenAI Spinning Up — PPO & Policy Gradients*: https://spinningup.openai.com/en/latest/algorithms/ppo.html
  - *Rudin et al. (ETH Zurich) — Learning to Walk in Minutes Using Massively Parallel Deep RL*: https://arxiv.org/abs/2109.11978
- **Read Hitmonlee's Code:** `src/pokebot/sim/training/cp2_envs.py`, `src/pokebot/sim/training/checkpoint2_rl.py`, `src/pokebot/control/onnx_policy.py`
- **20-Min Lab:** Run `python tools/training/benchmark_onnx_policy.py` and `pokebot verify-cp2` to inspect the 9 un-cheated reward functions and measure folded ONNX inference latency (`0.050 ms` p99).

---

## M05 · Multi-Wave Perception, Occupancy Mapping & Priority Autonomy
- **Core Equations:**
  - Perspective Projection: $\mathbf{u} \sim \mathbf{K}[\mathbf{R}\mid \mathbf{t}]\mathbf{X}_w$
  - A* Optimal Heuristic Search: $f(n) = g(n) + h(n)$ with admissible Euclidean heuristic $h(n) \le h^*(n)$
- **Why It Matters on Hitmonlee:** Optical cameras and LiDAR pass straight through clean Singapore apartment balcony glass — which is why Hitmonlee pairs them with dual 60 GHz mmWave radar and routes every sensory interrupt through a deterministic Priority Behavior Tree (`E-Stop > Fall > Thermal > Glass Halt > Geofence > User Goal`).
- **Curated External Anchors:**
  - *Cyrill Stachniss — Photogrammetry, Mapping & SLAM Lectures* (University of Bonn, YouTube): https://www.youtube.com/@CyrillStachniss
  - *Colledanchise & Ögren — Behavior Trees in Robotics and AI* (free open book): https://arxiv.org/abs/1709.00084
- **Read Hitmonlee's Code:** `src/pokebot/autonomy/world_io.py`, `src/pokebot/autonomy/apartment_nav.py`, `src/pokebot/autonomy/behavior_tree.py`
- **20-Min Lab:** Run `pytest tests/control_and_autonomy/test_apartment_nav_and_cams.py -v` and inspect `embodiments/106_hitmonlee/reports/videos/cp4_apartment_nav_overlay.png` to see A* planning + clear-glass braking in action.

---

## M06 · Vision-Language-Action (VLA), Action Chunking & Flow Matching
- **Core Equations:**
  - Conditional Flow Matching ODE (Transport from Gaussian Noise $x_0 \sim \mathcal{N}(0,\mathbf{I})$ to Action Chunk $\mathbf{a}_{t:t+H}$):
    $$\frac{dx_\tau}{d\tau} = v_\theta(x_\tau, \tau \mid o_t, \ell), \quad \mathcal{L}_{\text{CFM}} = \mathbb{E}_{\tau, x_0, x_1}\big\|v_\theta(x_\tau, \tau \mid o_t, \ell) - (x_1 - x_0)\big\|^2$$
- **Why It Matters on Hitmonlee:** Continuous-time optimal transport (straight out of physics continuity equations & quant SDEs!) lets a 20 Hz VLA output smooth, multi-modal 16-step manipulation trajectories instead of jerky single-step tokens — verified by Hitmonlee's live right-wrist camera and recorded in HuggingFace LeRobot v2.1 format.
- **Curated External Anchors:**
  - *Physical Intelligence — $\pi_0$: A Vision-Language-Action Flow Model for General Robot Control*: https://www.physicalintelligence.company/blog/pi0
  - *Figure AI — Helix: A Vision-Language-Action Model for Generalist Humanoid Control*: https://www.figure.ai/news/helix
  - *NVIDIA Isaac GR00T N1 Open Foundation Model*: https://arxiv.org/abs/2503.14734
  - *Lipman et al. — Flow Matching for Generative Modeling*: https://arxiv.org/abs/2210.02747
- **Read Hitmonlee's Code:** `src/pokebot/cognition/vla_client.py`, `src/pokebot/cognition/wrist_inspector.py`, `src/pokebot/cognition/demo_recorder.py`
- **20-Min Lab:** Run `pytest tests/cognition_and_sim/test_l3_vla_bridge.py -v` to watch action-chunk execution, real MuJoCo `cam_wrist_inspect_right` pixel verification, and LeRobot v2.1 episode export.

---

## M07 · VLMs, World Models & General Physical Intelligence
- **Core Equations:**
  - Latent World Model Rollout (Imagined Dynamics): $z_{t+1} \sim p_\phi(z_{t+1} \mid z_t, a_t), \quad \hat{r}_t = R_\phi(z_t)$
  - Dual-System Frequency Separation: $\text{S2 (VLM, 0.2–2 Hz)} \xrightarrow{\text{semantic goal } g} \text{S1 (VLA/RL, 20–50 Hz)} \xrightarrow{\text{joint targets}} \text{S0 (WBC/CAN, 500 Hz)}$
- **Why It Matters on Hitmonlee:** Separates **conversational intelligence & long-horizon reasoning** (local Qwen 2.5 + 3-pillar SQLite memory) from **physical prediction & control**. World Models (V-JEPA, DreamerV3) learn latent physical prediction from video/interaction so future upgrades (Jetson Thor in Bay `E1`) can imagine consequences of novel apartment tasks before moving a limb.
- **Curated External Anchors:**
  - *Yann LeCun — A Path Towards Autonomous Machine Intelligence (JEPA / World Models)*: https://openreview.net/forum?id=BZ5a1r-kVsf
  - *Hafner et al. — Mastering Diverse Domains through World Models (DreamerV3)*: https://arxiv.org/abs/2301.04104
  - *HuggingFace LeRobot Open-Source Robotics Stack*: https://github.com/huggingface/lerobot
- **Read Hitmonlee's Code:** `src/pokebot/cognition/vlm_router.py`, `src/pokebot/cognition/memory_store.py`, `src/pokebot/cognition/free_will_loop.py`
- **20-Min Lab:** Launch `pokebot sandbox --arena sg_apartment --qwen`, tell Hitmonlee `"Remember my sunglasses are on the kitchen"`, ask `"Where are my sunglasses?"`, then test `"Go to the bathroom"` to watch L4 memory + L2 safety arbitration work live together.

---

## Track B · Modern Robotics Toolchain (`T01 → T03` — Zero Dead-End Theory)

### T01 · Concept, 3D Sculpt, Parametric B-Rep CAD & Photoreal Renders
- **Pipeline Stack:** `Nano Banana` (orthographic silhouette & industrial-design concepting — NOT a CAD geometry source!) → `Hunyuan3D-2mv` (multi-view organic shell sculpt) → `build123d` (parametric 7075-T6 B-Rep CAD with real tolerances & fasteners) → `FreeCAD` (single-solid STEP/STL/3MF DFM verification) → `Blender Cycles` (physically-based studio audit & photoreal replay).
- **Key Rule:** Never slice an AI mesh with flat planes to create joints or end-effectors. Keep organic aesthetic curvature in cleaned meshes and author every load-bearing interface as exact NURBS B-Rep CAD (`.step`).
- **Hitmonlee Code:** `src/pokebot/factory/cad/hitmonlee_builder.py`, `src/pokebot/factory/audit/workbench_playtest.py`.

### T02 · Simulators, Collision Geometry & GPU RL Compute
- **Pipeline Stack:** `URDF / MJCF / USD` (robot descriptions) → `CoACD` (convex decomposition of non-convex armor for watertight collision) → `MuJoCo / MJX` (500 Hz contact dynamics & JAX GPU rollouts) → `NVIDIA Isaac Sim / Isaac Lab` (4,096+ parallel GPU RL humanoids & RTX vision) → `ONNX Runtime` (graph-folded `<0.05 ms` edge inference).
- **Hitmonlee Code:** `src/pokebot/factory/export/isaac_usd.py`, `src/pokebot/sim/training/cp2_envs.py`, `tools/training/train_cp2_gpu.py`.

### T03 · Edge Compute, Middleware, Telemetry & Imitation Data
- **Pipeline Stack:** `Jetson Orin NX` (`PREEMPT_RT` 500 Hz spine, upgradeable to `Jetson Thor` in Bay `E1`) · `ROS 2 DDS vs. Zenoh` (lightweight pub/sub without discovery storms) · `Foxglove MCAP` (500 Hz black-box logging & replay) · `Ollama + Qwen 2.5` (async local bilingual dialogue) · `HuggingFace LeRobot v2.1` (Parquet + MP4 VLA dataset standard).
- **Hitmonlee Code:** `src/pokebot/os/scheduler.py`, `src/pokebot/cognition/demo_recorder.py`, `src/pokebot/cognition/vlm_router.py`.

---

## Runnable Hands-On Coding Labs (`labs/`)
Run any lab standalone (`conda activate pokebot && python labs/lab0X_*.py`) or verify all 6 via `pytest tests/learning/test_robotics_101_labs.py -v`:
1. `labs/lab01_ankle_pushrod_jacobian.py` — Parallel closed-chain ankle Jacobian & 4g 7075-T6 safety factor (`SF = 34.2x`).
2. `labs/lab02_can_delay_and_thermal.py` — 500 Hz CAN-FD latency phase-margin sweep, 57 V OVP regen energy & `ThermalI2tTracker`.
3. `labs/lab03_so3_mahony_filter.py` — Zero-`qpos` SO(3) Mahony attitude filter convergence under gyro bias + accelerometer noise.
4. `labs/lab04_ppo_clip_and_onnx.py` — GAE($\lambda$) bias-variance sweep, PPO clipping trust region & folded ONNX parity.
5. `labs/lab05_glass_radar_astar.py` — Multi-room SG apartment 2D A* planning & 60 GHz radar clear-glass balcony halt.
6. `labs/lab06_flow_matching_2d.py` — Train a PyTorch Conditional Flow Matching ODE in <3 s on CPU vs. naive MSE obstacle crash.

---

## Robotics Event, Twitter/X & `r/robotics` Jargon Decoder (28 Essential Terms)

| Term | Category | What It Actually Means | Where on Hitmonlee |
| :--- | :--- | :--- | :--- |
| **VLA** | Frontier AI | Vision-Language-Action model ($\pi_0$, Helix, GR00T) mapping pixels + text directly to robot actions. | `L3 · vla_client.py` |
| **VLM** | Frontier AI | Vision-Language Model reasoning about scenes/commands at ~0.5–2 Hz (no direct motor torques). | `L4 · vlm_router.py` |
| **JEPA / V-JEPA** | World Models | Joint-Embedding Predictive Architecture (LeCun): predicts future states in latent space instead of raw pixels. | `M07 · Future Bay E1` |
| **World Model** | World Models | Neural physics simulator (DreamerV3, Cosmos, JEPA) letting a robot imagine outcomes before moving. | `M07 · Sim + Learned` |
| **System 1 / System 2** | Frontier AI | Slow 1–2 Hz semantic VLM (S2) steering a fast 20–50 Hz reactive visuomotor policy (S1). | `L4 → L3/L1 → L0` |
| **Action Chunking (ACT)** | Imitation | Predicting $H$ future actions at once (e.g. 16 steps) to eliminate jitter & latency lag. | `L3 · vla_client.py` |
| **Flow Matching** | Imitation | Optimal-transport ODE transforming Gaussian noise into smooth action chunks in 5–10 steps. | `M06 · π₀ / GR00T` |
| **Diffusion Policy** | Imitation | Denoising SDE generating multimodal trajectories without averaging conflicting paths. | `M06 · Imitation` |
| **Embodied / Physical AI** | Frontier AI | Intelligence grounded in a physical body under real inertia, friction, contact & energy limits. | `Entire Pokebot Stack` |
| **Cross-Embodiment** | Frontier AI | One model trained across many robot bodies via unified state/action tokenization. | `151-Robot Factory` |
| **Sim2Real** | RL & Sim | Transferring sim-trained policies onto physical hardware without crashing. | `L0 · sim_to_real.py` |
| **Domain Randomization** | RL & Sim | Randomizing mass, friction, latency & sensor noise in sim so policies generalize to reality. | `CP2 · cp2_envs.py` |
| **Asymmetric Actor-Critic** | RL & Sim | Privileged sim-truth Critic training a deployable noisy-sensor Actor. | `M04 · sim_to_real.py` |
| **PPO + GAE** | RL & Sim | Clipped policy-gradient RL + bias-variance advantage estimator for locomotion. | `CP2 · checkpoint2_rl.py` |
| **Reward Hacking** | RL & Sim | Policies exploiting sim/reward loopholes instead of learning real athletic motion. | `Honest CP2 Envs` |
| **Teleop / Leader-Follower** | Imitation | Human steering a robot (VR / ALOHA leader arm) to record imitation datasets. | `L3 · demo_recorder.py` |
| **LeRobot** | Imitation | HuggingFace's open Parquet+MP4 dataset standard & VLA training stack. | `L3 · demo_recorder.py` |
| **MJX / Isaac Lab** | RL & Sim | GPU physics engines simulating 4,000+ parallel humanoids at once. | `tools/training/train_cp2_gpu.py` |
| **WBC** | Control | Whole-Body Control coordinating legs, torso, arms & contacts simultaneously. | `L1 · skill_blender.py` |
| **MPC** | Control | Model Predictive Control solving receding-horizon optimal control online. | `M03 · Classical Ctrl` |
| **ZMP / Capture Point** | Control | Classic bipedal balance stability criteria governing foot placement. | `M03 · Mass/COM Audit` |
| **Invariant EKF (IEKF)** | Control | Kalman filter on Lie groups ($\mathrm{SE}_2(3)$) with heading-invariant error dynamics. | `L1 · state_estimator.py` |
| **Behavior Tree (BT)** | Control | Modular priority tree arbitrating safety overrides & user goals cleanly. | `L2 · behavior_tree.py` |
| **QDD** | Hardware | Quasi-Direct-Drive: high-torque motor + low gear ratio (~6:1–12:1) for impact-safe backdrivability. | `22× RobStride RS` |
| **FOC** | Hardware | 20 kHz Field-Oriented Control aligning stator current 90° to rotor flux for smooth torque. | `Inside RobStride Drives` |
| **MIT Mode** | Hardware | Single CAN frame sending $(q^*, \dot{q}^*, K_p, K_d, \tau_{ff})$ to the motor's 20 kHz loop. | `L0 · wire_codecs.py` |
| **CAN-FD** | Hardware | 1/5 Mbps deterministic industrial fieldbus linking Jetson to motor drives. | `4× Isolated Buses` |
| **Closed-Chain Linkage** | Hardware | Parallel rod loop (twin rear ankle pushrods) moving motor mass up the leg. | `Ankle 7075-T6 Rods` |
