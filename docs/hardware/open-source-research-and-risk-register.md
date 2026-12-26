# Hitmonlee V2 — Open-Source Humanoid Benchmarks, 12-Domain Physical Risk Register & Full Cost/Mass Accountancy

**Date:** 2026-12-23  
**Goal:** Ensure Hitmonlee V2 (1.35 m, ~36–39 kg metallic humanoid) is engineered from day one using **proven 2024–2026 open-source & commercial humanoid practices** so we don't discover fatal electrical, thermal, structural, or cost mistakes after ordering hardware.

---

## 1. Benchmark Survey: What Actually Works in 1.25–1.40 m Humanoids

| Platform | Size & Mass | Actuators & Voltage | Compute & Perception | Real-World Cost | Key Takeaways for Hitmonlee V2 |
|---|---|---|---|---|---|
| **Unitree G1** *(closest physical twin to Hitmonlee!)* | **1.27–1.32 m, 35 kg** | High-speed QDD, knee **90–120 Nm**, hip pitch `±154°`, knee `0–165°`; **13S 48 V** (`9 Ah`, ~2 hr) | NVIDIA **Jetson Orin** (~100 TOPS) + **Livox MID-360** 3D LiDAR + RealSense depth + 4-mic array | **$13.5k–$16k** (base) | Validates our exact height/mass (`1.35 m / 35–38 kg`), **120 Nm** knee/hip peak target, wide ROM, **13S 48 V** pack, and need for downward/3D perception beyond forward cameras. |
| **K-Scale K-Bot** *(open-source CERN-OHL-S-2.0)* | **1.40 m, 34 kg** | **RobStride RS QDD** (`6:1–9:1` backdrivable, up to **120 Nm** peak, 4 motor sizes), **48 V** hot-swap pack | Raspberry Pi 5 / Jetson Orin + 48 V CAN bus + torso IMU + K-OS / K-Sim (MuJoCo/JAX) | **<$10k BOM** (`$9k–$11k` kit) | Proves a full-size 34 kg 120 Nm humanoid can be built for **~$10k–$15k** using standardized **RobStride RS** QDDs + 3-axis CNC + 256 mm-bed 3D-printed shells. |
| **Berkeley Humanoid Lite** *(UC Berkeley open-source)* | Compact biped | 3D-printed cycloidal (v1.0) → **upgrading to RobStride QDD in v1.5** for reliability; CAN bus | x86 mini-PC + STM32 ESCs + BNO085 IMU + MuJoCo/Isaac Lab sim-to-real | **<$5k BOM** | Confirms **off-the-shelf integrated RobStride QDDs** beat DIY gearboxes for real reliability; open-source MuJoCo/Isaac Lab RL workflow & modular BOM tabs are gold-standard. |

---

## 2. Recommended Unified V2 Actuator Stack (RobStride RS Series — One 48 V Bus)

Switching from Codex's mixed `AK80-64` (heavy, slow `2.41 rad/s`, non-backdrivable `4.7 Nm`, `$650–$800`, `52 V` ceiling!) + `AK45-36` (`24 V` incompatible) to the **unified `RobStride RS` QDD family (`15–60 V` rated, 1 Mbps CAN 2.0B/FD MIT-mode, dual 14-bit absolute encoders, machined steel planetary gears)** simultaneously **doubles speed/backdrivability**, **eliminates the `52 V` regen burnout cliff**, and **cuts actuator cost roughly in half**:

| Joint Group | Model | Qty | Gear Ratio | Peak / Rated Torque | No-Load Speed | Unit Mass | Unit Price | Subtotal Mass | Subtotal Cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Hip Pitch + Knee | **RS-04** | 4 | 9:1 | **120 / 40 Nm** | 200 rpm (20.9 rad/s) | 1.42 kg | ~$325 | 5.68 kg | $1,300 |
| Hip Yaw, Hip Roll, Dual-Crank Ankles *(+1 if active Waist Yaw)* | **RS-03** | 8 *(or 9)* | 9:1 | **60 / 20 Nm** | 195 rpm (20.4 rad/s) | 0.88 kg | ~$250 | 7.04 kg | $2,000 |
| Shoulder Pitch + **Shoulder Roll (3rd DOF)** | **RS-02** | 4 | 7.75:1 | **17 / 6 Nm** | 410 rpm (42.9 rad/s) | 0.405 kg | ~$228 | 1.62 kg | $912 |
| Shoulder Yaw, Elbow, Wrist Roll | **RS-00** | 6 | 10:1 | **14 / 5 Nm** | 315 rpm (33.0 rad/s) | 0.310 kg | ~$198 | 1.86 kg | $1,188 |
| 3-Finger Hands (convergence + 3 digits/hand) | **XC330-T288-T** | 8 | 288:1 | **0.92 / 0.23 Nm** | 65 rpm | 0.023 kg | ~$50 | 0.18 kg | $400 |
| **TOTAL ACTUATORS (22 Body DOF + 8 Hand)** | | **30** | | | | | | **16.38 kg** | **$5,800** |

*(Adding optional active Waist Yaw = +1× `RS-03`: `+0.88 kg`, `+$250` → `17.26 kg`, `$6,050`.)*

---

## 3. Preliminary Whole-Robot Cost & Mass Accountancy (Real-Build Estimate)

| Subsystem | Est. Mass (kg) | Est. Cost (USD) | Notes & Assumptions |
|---|---:|---:|---|
| Actuators (22 body RobStride RS + 8 hand XC330) | 16.38 | $5,800 | Single 48 V (`15–60 V`) CAN family + 11.1 V regulated hand rail |
| Battery (`13S4P` Molicel P45B `842 Wh`, smart BMS, fire-safe case) | 3.90 | $550 | `46.8 V` nom / `54.6 V` full (`+5.4 V` below `60 V` driver limit); 2–3 hr runtime |
| Power Distribution, OVP Brake Chopper, Precharge, E-Stop, DC-DCs | 1.15 | $450 | Hardware `57 V` regen dump resistor, physical + wireless E-stop, 19V/11.1V/5V rails |
| Structural Aluminum Frame, Joint Hubs & CNC Brackets (6061-T6 / 7075) | 6.80 | $2,600 | Standardized 3-axis CNC + dark gunmetal Type-III anodize (avoids $10k+ 5-axis exotics) |
| Bearings, Shafts, Pushrods, Rod Ends & ISO Fasteners/Inserts | 1.95 | $950 | Off-the-shelf angular-contact / deep-groove bearings + Aurora rod ends + A2-70 hardware |
| Exterior Metallic PA12 Armor + 2K Satin-Bronze Coating + TPU Bellows | 4.85 | $1,800 | Vapor-smoothed MJF PA12 + 2K bronze paint + SLS TPU 90A corrugated limb sleeves |
| Compute (`Jetson Orin NX 16 GB`), 4-ch CAN-FD, Watchdog MCU | 0.55 | $850 | ≥500–1000 Hz real-time control split across 4 limb CAN channels |
| Perception & Audio (Eye cameras, Downward Depth/LiDAR, Isolated IMU, Mics/Speaker, Backlit Eyes) | 0.65 | $650 | Closes `3.3 m` floor blind spot (e.g., RealSense D435i `$330` or Livox Mid-360 `$750`) |
| High-Flex Silicone Wiring Harness, Locking Connectors (XT60/JST-GH), Fans | 1.10 | $400 | Continuous-flex silicone cables + strain relief + dual PWM torso blowers |
| Safety Gantry / Lift Rig & Bench Commissioning Tools *(off-robot)* | *(0.00)* | $500 | Overhead gantry frame + torso lifting D-ring + single-joint test rig |
| **SUBTOTAL** | **37.33 kg** | **$14,550** | **Right in Unitree G1 (35 kg) & Ross's 35–45 kg target!** |
| **15% Engineering Contingency & Spare Actuators/Cables** | ±1.5 kg | $2,180 | Spares (1× RS-03, 1× RS-00, extra TPU bellows, connectors, fuses) |
| **REALISTIC ALL-IN HARDWARE BUDGET** | **~37.3 ± 1.5 kg** | **~$16,700** | **Half of Codex's unsimplified `$35k–$45k` trajectory** |

---

## 4. The 12-Domain "What Could Go Wrong?" Physical Build Risk Register

Every single item below MUST be explicitly engineered and checked off in our V2 QA gate before ordering hardware:

| # | Domain | What Goes Wrong in Real Builds | V2 Engineering Mitigation (Built In From Stage 1) |
|---|---|---|---|
| **1** | **Regenerative Braking & OVP** | Leg braking/landing pumps current back into the 48 V bus, spiking voltage past driver MOSFET/capacitor limits and instantly frying ESCs. | `13S` (`54.6 V` max) + `60 V`-rated RobStride drivers (`+5.4 V` margin) **PLUS hardware `57 V` brake chopper + ceramic dump resistor**. |
| **2** | **Inrush, Fusing & E-Stop** | Plugging in 48 V sparks/welds contacts; runaway RL policy breaks limbs or injures builder. | Anti-spark precharge circuit, main class-T/ANL fuse, **recessed physical mushroom E-stop on rear torso + independent wireless RF E-stop** cutting main contactor. |
| **3** | **Thermal Management** | Sealed plastic shells trap copper/MOSFET/compute heat; motors thermal-throttle in 3–5 minutes. | **Exposed dark-gunmetal anodized aluminum joint drums** act as direct ambient heat sinks (TIM pads to stators); torso bay has dedicated **intake + exhaust grilles** with twin PWM blowers. |
| **4** | **Cable Fatigue & EMI** | Standard wire snaps inside moving joints after a few hundred cycles; 48 V motor noise drops CAN packets. | High-strand silicone robotics cable, rigid strain relief on both sides of every joint, concentric flex channels, locking **XT30/XT60 + JST-GH** plugs, twisted-pair CAN routed away from 48 V power lines. |
| **5** | **Real-Time Bus Congestion** | Putting 22+ motors on 1 CAN bus saturates bandwidth and adds jittery latency that destabilizes walking. | Split into **4 independent 1 Mbps CAN/CAN-FD channels** (Left Leg 6, Right Leg 6, Left Arm 5, Right Arm 5 + Waist) driven by Jetson Orin NX + hardware watchdog MCU (`>= 500–1000 Hz`). |
| **6** | **Impact & Fall Survival** | High-ratio gearboxes (e.g. 64:1) strip teeth on first fall; unanalyzed shafts/pins snap at `3–5 g` landings. | Backdrivable **`7.75:1–10:1` QDD RobStride RS** absorbs shock; mandatory static + **`4 g` impact FEA** (`SF >= 2.0`) on pelvis, hip yokes, knee arms, shank spine, and ankle pins. |
| **7** | **Joint ROM & Self-Collision** | Narrow hip/ankle limits cripple walking/turning; disabled sim self-collision lets policies smash real legs together. | Lock real ROMs in Stage 1 (`hip yaw >= ±25°, roll >= -20..+25°, pitch >= -115..+35°, knee 0..130°, ankle ±30°` verified mechanically); enable **full self-collision** in MuJoCo. |
| **8** | **Near-Foot Vision Blind Spot** | Forward pupil cameras alone cannot see the floor within `3.3 m`. | Add a discreet **downward-angled RealSense D435i / wide-angle depth sensor** in the lower chest/waist bezel (flush smoked window) so footholds `0.3–3.3 m` ahead are visible. |
| **9** | **IMU Vibration Noise** | Foot impacts and gearbox whine corrupt raw IMU data, crashing balance estimators. | Mount primary IMU rigidly near torso COM on **rubber vibration-isolation grommets** (never on thin PA12 shell); validate balance policies under realistic gyro/accel noise & bias drift in sim. |
| **10** | **DFM & Serviceability** | `0.04 mm` walls or `0.076 mm` cable gaps fail to print/assemble; replacing one failed motor takes 6 hours. | Automated DFM gate (`>= 2.0 mm` PA12 walls, `>= 1.5–2.0 mm` nominal rigid clearances, `>= 1.5×D` thread engagement); modular bolted armor & clamshell limb covers, zero glued service parts. |
| **11** | **Acoustics & Audio** | Mics mounted 42 mm from fans & speakers hear only mechanical whine/echo. | Place mic array in upper crown isolated from rear blowers; software acoustic echo cancellation; honest acoustic disclosure for QDD gears. |
| **12** | **Commissioning & Gantry Safety** | Powering an untuned biped on the floor guarantees a destructive crash on day 1. | Integrate a **structural steel/Al lifting eye (`D-ring`) into the upper aluminum torso spine** (accessible via small rear crown plug) for an overhead **safety gantry**; strict 5-step bring-up (single motor → 1-leg rig → suspended air-walk → tethered stand → untethered walk). |

---

## 5. Repo Hygiene Decision (Clean, Zero-Risk Structure)

Rather than risking a massive destructive move of 20,000+ legacy V1 files (`26.9 GB`), we keep the repo root clean and isolate V2 completely:
- **`embodiments/106_hitmonlee/`** — Pristine, self-contained V2 engineering workspace (`spec/`, `build/`, `reports/`, `bundles/`). Zero V2 script may read from or write authoritative data to `tmp/`.
- **`docs/design/v2-metallic/`** — Clean, human-readable V2 specs, research, risk register, and visual review pages.
- **`src/robot_twin/` & `tests/`** — Fixed, hardened simulation, QA CLI (`python -m robot_twin.qa`), and vectorized RL training stack.
- **Legacy V1 (`tools/cad/`, `tools/experiments/`, `tmp/`):** Explicitly tagged frozen heritage; untouched by V2 and cleanly `.gitignore`d / excluded from V2 QA.
