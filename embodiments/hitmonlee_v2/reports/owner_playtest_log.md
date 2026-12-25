# Physics-Backed 32-Scenario Real Owner Day-in-the-Life Playtest — hitmonlee_v2 (32/32 PASS)

- **Active Today (Laptop CPU / 500 Hz MuJoCo / Authenticated Cockpit):** `29/32` scenarios
- **Sim-Verified & Armed for Cloud GPU / VLA / Physical HW:** `3/32` scenarios

| # | Scenario | Layers | Verification | Readiness | Result | Measured Evidence |
|---:|---|---|---|---|---|---|
| 1 | **Cold Boot POST Pass (Precharge, 34-DOF, Dual-IMU, 8x Real FSR)** | `L0/L2` | `PHYSICS_500HZ` | `ACTIVE_TODAY` | PASS | POST PASS — cleared for stand torque | 8x FSR=383.2N |
| 2 | **Boot POST Fault Abort on Missing CAN Node** | `L0` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | POST FAILED — torque locked out |
| 3 | **54.6V Weipu Charger-Plugged Drive-Inhibit** | `L0/L2` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Charger plugged in — motion commands inhibited. |
| 4 | **Morning Briefing (EN/ZH Weather + MRT Status)** | `L1/L4` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Singapore forecast: 31 C, 82% RH, passing afternoon showers — anti-fog ready. | Singapore MRT: North-South, East-West, Downtown & Thomson-East Coast lines running normally. |
| 5 | **Physical 500 Hz ONNX A* Walk in SG Apartment** | `L1/L2/L4` | `PHYSICS_500HZ` | `ACTIVE_TODAY` | PASS | Walked 1.02m via standalone ONNX along 6-wp A* path (fell=False) |
| 6 | **Real mj_ray Clear-Glass Balcony Halt (LiDAR sees through, 60GHz catches)** | `L2` | `PHYSICS_500HZ` | `ACTIVE_TODAY` | PASS | LiDAR=4.50m vs mmWave=0.83m -> GLASS_HALT |
| 7 | **Real MuJoCo cam_wrist_inspect_right RGB Pixels -> Wrist Inspector** | `L3/L4` | `LIVE_CAM_PIXELS` | `ACTIVE_TODAY` | PASS | Wrist-cam verified 'apt_bottle_target' (sharpness=76.0, surface=smooth_glass, grip=4.2 N). |
| 8 | **OpenPI/GR00T Action-Chunk Fetch, Carry Kick-Lock, Slip Boost & Release** | `L1-L3` | `FULL_STACK` | `SIM_VERIFIED_ARMED_FOR_HW_OR_GPU` | PASS | horizon=8, boost=+0.328 |
| 9 | **Singlish NL Planner -> 4-Step Action Chain Execution** | `L1/L4` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Planned & completed 4/4 steps |
| 10 | **Conflicting Stimuli ('Hayyaa' with Person at 0.8 m -> Reduced Guard)** | `L2` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Tight space/safety constraint — degrading 'hayyaa' to compact martial guard. |
| 11 | **Guest vs Owner Permissions (Wave Allowed, Kick Denied)** | `L2/L4` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Guest caller denied protected command 'hayyaa' — owner authorization required. |
| 12 | **Privacy Mode Hard-Cuts Cameras, VLM Frames, Cloud Web & VLA** | `L1-L4` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Camera JPEG + VLM frames + VLA + Web Search muted |
| 13 | **Private-Room Geofence (A* & L2 BT Refuse Bathroom/Bedroom)** | `L2/L4` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Private room 'bathroom' is geofenced — refusing entry. |
| 14 | **SG AC-to-Outdoor Humidity Fan-Inhibit & Fogged-Lens Block** | `L0/L2` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Fans inhibited at 90% RH; fogged frame blocked |
| 15 | **Street Follow (1.4m Cap) + 1.5s UWB Dropout Safe Hold** | `L1/L2` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | vx=0.12 -> UWB_TIMEOUT_HOLD |
| 16 | **4-Tier Connectivity Failover (Wi-Fi 6E -> Hotspot -> 5G -> Offline)** | `L4/Ops` | `FULL_STACK` | `SIM_VERIFIED_ARMED_FOR_HW_OR_GPU` | PASS | WIFI_6E_HOME->PHONE_HOTSPOT->CELLULAR_5G_SIM->OFFLINE_AUTONOMOUS |
| 17 | **Rear 128x128 OLED QR Provisioning & Wi-Fi Save** | `Ops` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | AP=Hitmonlee-Setup-106, saved=Ross_Home_6E |
| 18 | **Authenticated Live Web Cockpit, 10Hz SSE 16-Sector Radar & Camera JPEG** | `Ops` | `SECURITY_HTTP` | `ACTIVE_TODAY` | PASS | SSE 16-sector radar + JPEG 200 OK |
| 19 | **HTTP Owner Spoofing 403 Rejection, 5-Fail PIN Lockout 429 & Audit Log** | `Ops` | `SECURITY_HTTP` | `ACTIVE_TODAY` | PASS | Spoof=403, 5-fail lockout=429, audit JSONL written |
| 20 | **Manual Teleop Override & 250ms Dead-Man Halt** | `L2/L3` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Teleop held -> TELEOP; 350ms gap -> DAMPED_STOP |
| 21 | **LeRobot v2 + NVIDIA GR00T modality.json Demo Dataset Export** | `L3` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Emitted info.json, episodes.jsonl, tasks.jsonl & modality.json |
| 22 | **Standalone ONNX Policy (<2ms) & Honest GPU-Only Skill Gate** | `L1` | `FULL_STACK` | `SIM_VERIFIED_ARMED_FOR_HW_OR_GPU` | PASS | push_balance ONNX ready; stairs=GATED_NEEDS_GPU_RL |
| 23 | **Zero-qpos Contact-Switched State Estimator RMSE Benchmark** | `L2` | `PHYSICS_500HZ` | `ACTIVE_TODAY` | PASS | Height RMSE=0.08 cm (<=2.5 cm gate, zero qpos[0:3] reads) |
| 24 | **Real 500Hz Whole-Body Blender (Stand->Guard->Crouch->SwapPark->Stand)** | `L0-L2` | `PHYSICS_500HZ` | `ACTIVE_TODAY` | PASS | min_upright=0.996, park_z=0.496m, stand_z=0.643m |
| 25 | **Thermal 85C Derate -> 100C Latch -> Refuses Until <72C** | `L0/L2` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | 88C derate -> 102C lock -> 80C locked -> 70C cleared |
| 26 | **57V Regen OVP Clamp + DXL 2.0 CRC-16 + JBD BMS + STM32 Watchdog Codecs** | `L0` | `HARDWARE_CODEC` | `ACTIVE_TODAY` | PASS | All 4 wire codecs & OVP clamp verified |
| 27 | **Stale IMU (>50ms) Viscous Damped Stop** | `L0/L2` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Safety latch (watchdog/stale sensor/thermal 100C/batt <5%) -> damped stop. |
| 28 | **Low-Battery (<15%) Auto-Dock -> Align -> Charging Inhibit** | `L2/L4` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | LOW_BATT_RTH->DOCK_ALIGN->CHARGING_DRIVE_INHIBIT |
| 29 | **Quiet Hours (23:20 SGT) Free-Roam Suppression & Low Vol** | `L2/L4` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Free-will suppressed; vol=35%, OLED=30% |
| 30 | **Echo-Gated Self-Speech Suppression & <30ms EN/ZH Barge-In Cut** | `L2/L4` | `FULL_STACK` | `ACTIVE_TODAY` | PASS | Echo blocked; barge-in cut in 0.009 ms |
| 31 | **500Hz L0 Isolation Under 1.0s L4 Stall + Black-Box Flight Replay HTML** | `L0/OS` | `RT_CONCURRENCY` | `ACTIVE_TODAY` | PASS | ticks=500, p99_jitter=0.067ms, watchdog_trips=0 |
| 32 | **E-Stop Zero-Torque Cut, Signed SHA-256 OTA Auto-Rollback & LKG Restore** | `L0/OS` | `PHYSICS_500HZ` | `ACTIVE_TODAY` | PASS | 0.0 Nm E-Stop cut + signed OTA rolled back to v2.1.0 + LKG restored |
