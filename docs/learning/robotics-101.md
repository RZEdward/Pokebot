# Robotics 101 — From Physics & Quant to Frontier Humanoids

**Target Audience:** Quantitative & physics-trained builders (Master's in Physics / Quant Analyst background) entering robotics from zero. Assumes fluency in linear algebra, multivariable calculus, ODEs, Lagrangian mechanics, probability/SDEs, and Python — skips undergrad math review and goes straight to the spatial algebra, mechatronics, RL, VLA, and World Model machinery running inside **Hitmonlee V2 (#106)**.

**Core Learning Rule:** Never study theory in isolation. Every equation maps directly to a real file in `src/pokebot/`, one best-in-class external lecture/paper, and a 20-minute hands-on experiment on your laptop.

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
- **20-Min Lab:** Inspect MIT-mode 8-byte CAN-FD packing in `wire_codecs.py` and run `pytest tests/test_wire_codecs_and_ota.py -v` to see round-trip quantization error across `KP / KD / tau_ff`.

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
- **20-Min Lab:** Run `pytest tests/test_rt_isolation.py -v` and inspect `embodiments/hitmonlee_v2/reports/flight_replay_sample.html` to verify `<5 ms` L0 jitter while L4 sleeps for `2.0 s`.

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
- **20-Min Lab:** Run `pytest tests/test_state_estimator_and_blender.py -v` and inspect how `ContactSwitchedStateEstimator` rejects wet bathroom tile slip without touching `qpos[0:3]`.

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
- **20-Min Lab:** Run `python tools/bench_onnx_policy.py` and `pokebot verify-cp2` to inspect the 9 un-cheated reward functions and measure folded ONNX inference latency (`0.050 ms` p99).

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
- **20-Min Lab:** Run `pytest tests/test_apartment_nav_and_cams.py -v` and inspect `embodiments/hitmonlee_v2/reports/videos/cp4_apartment_nav_overlay.png` to see A* planning + clear-glass braking in action.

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
- **20-Min Lab:** Run `pytest tests/test_l3_vla_bridge.py -v` to watch action-chunk execution, real MuJoCo `cam_wrist_inspect_right` pixel verification, and LeRobot v2.1 episode export.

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
