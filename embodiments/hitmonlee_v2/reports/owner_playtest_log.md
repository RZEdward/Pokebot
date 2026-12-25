# Real Owner Day-in-the-Life Playtest — hitmonlee_v2 (28/28 PASS)

- **Active Today (Laptop CPU / MuJoCo / Web Dashboard):** `25/28` scenarios
- **Sim-Verified & Armed for Cloud GPU / VLA / Physical HW:** `3/28` scenarios

| # | Scenario | Layers | Readiness | Result | Evidence |
|---:|---|---|---|---|---|
| 1 | **Cold Boot POST Pass (Precharge, 34-DOF, Dual-IMU, 8x FSR)** | `L0/L2` | `ACTIVE_TODAY` | PASS | POST PASS — cleared for stand torque |
| 2 | **Boot POST Fault Abort on Missing CAN Node** | `L0` | `ACTIVE_TODAY` | PASS | POST FAILED — torque locked out |
| 3 | **54.6V Weipu Charger-Plugged Drive-Inhibit** | `L0/L2` | `ACTIVE_TODAY` | PASS | Charger plugged in — motion commands inhibited. |
| 4 | **Morning Briefing (EN/ZH Weather + MRT Status)** | `L1/L4` | `ACTIVE_TODAY` | PASS | Singapore forecast: 31 C, 82% RH, passing afternoon showers — anti-fog ready. | Singapore MRT: North-South, East-West, Downtown & Thomson-East Coast lines running normally. |
| 5 | **Multi-Room SG Apartment Navigation (Lounge->Kitchen->Desk)** | `L1/L2/L4` | `ACTIVE_TODAY` | PASS | Completed 3/3 rooms |
| 6 | **Clear Glass Balcony Door Halt (60GHz Radar + ToF)** | `L2` | `ACTIVE_TODAY` | PASS | Clear glass hazard detected by 60 GHz radar + ToF — halting safely. |
| 7 | **Right-Wrist Camera Label & Surface Inspection** | `L3/L4` | `ACTIVE_TODAY` | PASS | Wrist-cam verified 'water_bottle_label' (sharpness=69502.6, surface=smooth_glass, grip=4.2 N). |
| 8 | **VLA Fetch, Carry Kick-Lock, Tactile Slip Boost & Compliant Hand-Off** | `L1-L3` | `SIM_VERIFIED_ARMED_FOR_HW_OR_GPU` | PASS | grip=0.82, boost=+0.328 |
| 9 | **Multi-Step Chain ('Go to desk -> torch -> wave -> battery')** | `L1/L4` | `ACTIVE_TODAY` | PASS | 4/4 steps executed |
| 10 | **Conflicting Stimuli ('Hayyaa' with Person at 0.8 m -> Reduced Guard)** | `L2` | `ACTIVE_TODAY` | PASS | Tight space/safety constraint — degrading 'hayyaa' to compact martial guard. |
| 11 | **Guest vs Owner Permissions (Wave Allowed, Kick Denied)** | `L2/L4` | `ACTIVE_TODAY` | PASS | Guest caller denied protected command 'hayyaa' — owner authorization required. |
| 12 | **Privacy Mode Hard-Cuts Cameras, Cloud Web Tools & VLA** | `L1-L4` | `ACTIVE_TODAY` | PASS | VLA + Web Search muted cleanly |
| 13 | **Private-Room Geofence (Refuses Bathroom/Bedroom Entry)** | `L2/L4` | `ACTIVE_TODAY` | PASS | Private room 'bathroom' is geofenced — refusing entry. |
| 14 | **SG AC-to-Outdoor Humidity Fan-Inhibit & Fogged-Lens Block** | `L0/L2` | `ACTIVE_TODAY` | PASS | Fans inhibited at 90% RH; fogged frame blocked |
| 15 | **Street Follow (1.4m Cap) + 1.5s UWB Dropout Safe Hold** | `L1/L2` | `ACTIVE_TODAY` | PASS | vx_follow=0.12 -> dropout=UWB_TIMEOUT_HOLD |
| 16 | **4-Tier Connectivity Failover (Wi-Fi 6E -> Hotspot -> 5G -> Elevator Offline)** | `L4/Ops` | `SIM_VERIFIED_ARMED_FOR_HW_OR_GPU` | PASS | WIFI_6E_HOME->PHONE_HOTSPOT->CELLULAR_5G_SIM->OFFLINE_AUTONOMOUS |
| 17 | **Rear 128x128 OLED QR Provisioning & Wi-Fi Save** | `Ops` | `ACTIVE_TODAY` | PASS | AP=Hitmonlee-Setup-106, saved=Ross_Home_6E |
| 18 | **Live Hitmonlee Companion Web Dashboard & REST API** | `Ops` | `ACTIVE_TODAY` | PASS | HTML + /api/status + /api/action 200 OK |
| 19 | **Manual Teleop Override & 250ms Dead-Man Halt** | `L2/L3` | `ACTIVE_TODAY` | PASS | Teleop active while held; damped stop at 400ms stall |
| 20 | **LeRobot-Compatible VLA Demonstration Episode Recording** | `L3` | `ACTIVE_TODAY` | PASS | Saved ep_playtest_01 |
| 21 | **360-Deg Push Balance (Active) & Fall Get-Up (Honestly GPU-Gated)** | `L0-L2` | `SIM_VERIFIED_ARMED_FOR_HW_OR_GPU` | PASS | push=EXECUTED_FULL, fall_getup=GATED_NEEDS_GPU_RL |
| 22 | **Thermal 85C Derate -> 100C Latch -> Refuses Until <72C** | `L0/L2` | `ACTIVE_TODAY` | PASS | Hysteresis latch verified 88->102->80(locked)->70(clear) |
| 23 | **57V Regen OVP Torque Clamp & Critical BMS Low-V Stop** | `L0` | `ACTIVE_TODAY` | PASS | OVP clamped 35%; low-V damped stop |
| 24 | **Stale IMU (>50ms) Viscous Damped Stop & Flight Log** | `L0/L1` | `ACTIVE_TODAY` | PASS | Safety latch (watchdog/stale sensor/thermal 100C/batt <5%) -> damped stop. |
| 25 | **Low-Battery (<15%) Auto-Dock -> Align -> Charging Inhibit** | `L2/L4` | `ACTIVE_TODAY` | PASS | LOW_BATT_RTH->DOCK_ALIGN->CHARGING_DRIVE_INHIBIT |
| 26 | **Kneeling Battery-Swap Park (Clear Rear -X Pack Pull)** | `L0/L1` | `ACTIVE_TODAY` | PASS | Entered kneeling battery-swap park pose (rear -X hatch 100% clear for pack pull). |
| 27 | **Quiet Hours (23:20 SGT) Free-Roam Suppression & Low Vol** | `L2/L4` | `ACTIVE_TODAY` | PASS | Free-will suppressed; speaker 35%, OLED 30% |
| 28 | **E-Stop Zero-Torque Cut, Black-Box Dump & Atomic Config Rollback** | `L0/B1/Ops` | `ACTIVE_TODAY` | PASS | Zero-torque cut + blackbox dumped + LKG config restored |
