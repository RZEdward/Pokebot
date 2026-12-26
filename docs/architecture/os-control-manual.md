# Pokebot Companion OS Control & Activation Manual (`os-control-manual.md`)

> **How to operate, secure, troubleshoot, and level up Hitmonlee V2 (`#106`) at your own pace — from laptop MuJoCo today to physical Singapore apartment companion & general physical intelligence.**

Every subsystem across all **5 Layers (`L0 → L4`)** is built, wired, and verified across the **32-Scenario Physics-Backed Real Owner Day-in-the-Life Playtest** (`embodiments/106_hitmonlee/reports/owner_playtest_log.md`). Anything requiring a cloud GPU, local Ollama/VLM server, remote VLA server, or physical CAN-FD hardware sits cleanly **fail-closed (`enabled: false`)** inside [`embodiments/106_hitmonlee/spec/capabilities.json`](../../embodiments/106_hitmonlee/spec/capabilities.json) until you flip it on.

---

## 1. Unified `pokebot` CLI & One-Line Launchers (Live Today on Laptop CPU)

```powershell
conda activate pokebot

# Refresh docs/pokebot.html & open it in your browser
pokebot hub                           # or: python entrypoints/runtime/open_documentation_hub.py

# Launch Authenticated Live Companion Web Cockpit (10 Hz SSE, 16-sector radar, live cameras, memory forget)
pokebot app --port 8765               # or: python entrypoints/runtime/launch_companion_cockpit.py

# Run the full 32-Scenario Physics-Backed Owner Playtest + regenerate flight replay HTML & nav overlay
pokebot playtest                      # or: python entrypoints/qa/run_owner_playtest.py

# Run Day-1 Boot POST & Gantry Ramp Check (honors hal_backend in capabilities.json!)
pokebot bench                         # or: python entrypoints/runtime/run_bench_bringup.py

# Verify all 9 un-cheated CP2 RL environments honestly
pokebot verify-cp2                    # or: python entrypoints/training/run_rl_framework_verify.py --verify-framework

# Render any black-box .npz incident dump into a standalone HTML flight replay report
pokebot replay-flight --npz logs/incidents/<dump>.npz --out logs/incidents/replay.html

# Talk to Hitmonlee live in 3D MuJoCo (English + Mandarin 中文 / Pinyin + Auto-VAD mic + Qwen)
pokebot sandbox --arena sg_apartment --qwen  # or: python entrypoints/runtime/launch_sandbox_arena.py --qwen
```

---

## 2. Owner Onboarding, Security, Privacy & Apartment Policies

- **Owner PIN Login & Lockout (`config/default_os_config.json`):**
  - Set a custom PIN before exposing on your apartment LAN via environment variable `POKEBOT_OWNER_PIN` (default bench PIN in `config/default_os_config.json` is `106106`).
  - Passwords are verified with 100k-iteration PBKDF2-HMAC-SHA256; sessions use 12-hour HMAC-SHA256 signed Bearer tokens (`POST /api/auth/login`, `POST /api/auth/logout`).
  - **5 consecutive failed PIN attempts** trigger exponential lockout (`429 Too Many Requests`), and every auth/action/camera event is appended to `logs/security_audit/companion_auth.jsonl`.
- **Guest vs. Owner Authorization:**
  - Unauthenticated guests can view non-sensitive status, chat without accessing private SQLite memories, trigger friendly `wave` / `uwu`, and **ENGAGE E-STOP** (fail-safe!).
  - Only an authenticated Owner can **clear E-STOP**, view onboard cameras (`/api/camera/<cam>.jpg`), toggle capabilities/privacy, save Wi-Fi, purge memory, or command protected high-energy skills (`hayyaa`, `flat_jump`, `box_jump`, `stairs`, `walk_omni`, `battery_swap_park`, `vla_*`, `zero_torque`).
- **Privacy Mode & Memory Forget:**
  - Click **Privacy Mute** in the Companion Cockpit (or set `privacy_mode: true` in `capabilities.json`, persisted atomically via `save_atomic()`): hard-cuts camera JPEGs (`403`), microphone ASR, VLM image frames, cloud web search, and remote VLA streams while keeping offline safety running.
  - Use the **Forget** box in the Cockpit (`DELETE /api/memory`) to purge matching personal episodic records from `data/memory/106_hitmonlee/memory.sqlite`.
- **Singapore Quiet Hours & Private Room Geofences:**
  - Configured inside `safety_and_owner_policy` in `spec/capabilities.json` (`22:30–07:30 Asia/Singapore`, private rooms `["master_bedroom", "bathroom"]`). During Quiet Hours, free-roam pauses, speaker volume caps at 35%, OLED dims to 30%, and dynamic jumps/kicks lock. Both 2D A* planning and Layer 2 BT block entry into geofenced rooms from ALL origins (User, VLA, and Free-Will).
- **Manual Gamepad Teleop & 250 ms Dead-Man Switch:**
  - Holding the dead-man bumper overrides autonomous L3/L4 goals (`P3_MANUAL_TELEOP`); releasing it OR a `>250 ms` packet gap immediately triggers `DAMPED_STOP`.

---

## 3. Flipping Capabilities On — At Your Own Pace

| Milestone | What You Add | Flag(s) to Flip `false -> true` in `capabilities.json` | Exact Next Command / Env Var |
|---|---|---|---|
| **A. Cloud GPU RL (CP2 Full)** | Rent 1× RTX 4090 / A100 (~$3 total) | `l1_gpu_athletic_rl_policies: true` | `python tools/training/train_cp2_gpu.py --skill all --n-envs 32 --device cuda` -> `python tools/training/benchmark_onnx_policy.py` |
| **B. Local Bilingual VLM (L4)** | Install Ollama (`ollama pull qwen2.5:3b`) | `l4_local_vlm_gguf: true` | Instant local EN/中文 chat + vision + memory on laptop or Jetson Orin NX |
| **C. Cloud VLM & Web Research** | Set `POKEBOT_CLOUD_VLM_URL` & `POKEBOT_CLOUD_VLM_API_KEY` | `l4_cloud_vlm_api: true`, `l4_live_web_research: true` | Live weather, MRT, web research & multimodal reasoning |
| **D. Generalist VLA Manipulation (L3)** | Point `VLAClient` at home RTX / cloud `pi0` / `GR00T` / `OpenVLA` | `l3_vla_remote_endpoint: true` | Streams eye stereo + `cam_wrist_inspect_right` + 6× tactile fingertips; demos saved in LeRobot v2.1 + GR00T `modality.json` |
| **E. Autonomous Co-Existence ("Free Will")** | Explicit owner opt-in | `l4_autonomous_free_will: true` | Homeostatic curiosity/social/battery loop (still gated by L2 Quiet Hours & Geofences!) |
| **F. Physical Hardware Bring-Up (CP5/CP6)** | Wire 4-ch CAN-FD (`can0..can3`) + dual DXL TTL (`/dev/ttyUSB0`, `/dev/ttyUSB1`) + JBD BMS + STM32 watchdog + Quectel 5G on gantry | `hal_backend: "robstride_can"`, `l0_robstride_can_hw: true`, `l0_bms_hardware_telemetry: true`, `ops_cellular_5g_modem: true` | `pokebot bench` (runs SocketCAN/DXL POST + 0.08 rad/tick gantry ramp limiter!) |

---

## 4. Field Troubleshooting & Recovery Runbook

1. **Boot POST Failed:** Run `pokebot bench` to inspect which check failed (500 ms precharge relay, missing CAN/DXL node, dual-IMU disagreement `>2.5°`, STM32 50 ms watchdog, 8× sole FSR range, or E-Stop loop). Torque stays locked at `0 Nm` until 6/6 checks pass.
2. **Thermal Cooldown Latch (`100 °C`):** Motors derate to 55% torque at `85 °C` and latch `DAMPED_STOP` at `100 °C`. Hitmonlee intentionally refuses torque restart until peak winding temperature cools below **`72 °C`**.
3. **E-Stop Cut:** Hardware IDEC button, RF fob, or Cockpit **E-STOP CUT** cuts bus torque to `0.0 Nm` in `<10 ms`. Clear physically, then authenticate as Owner in Cockpit and click **Clear E-Stop**.
4. **Post-Incident Flight Replay:** Every E-Stop/watchdog fault dumps `.npz` + `.jsonl` + Foxglove MCAP-compatible `.mcap_schema.json`. Run `pokebot replay-flight --npz <file>.npz --out replay.html` (sample proof: [`embodiments/106_hitmonlee/reports/flight_replay_sample.html`](../../embodiments/106_hitmonlee/reports/flight_replay_sample.html)).
5. **Signed OTA Rollback & LKG Config Restore:** `SignedOTAManager` stages verified `.tar.gz` releases in isolation and automatically rolls back to `last_known_good` if Boot POST returns `False` or raises an exception. `CapabilityRegistry.rollback_to_last_known_good()` restores `.last_known_good.json` atomically.
