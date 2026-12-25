# Pokebot Companion OS Control & Activation Manual (`os-control-manual.md`)

> **How to level up Hitmonlee V2 (`#106`) at your own pace — from laptop MuJoCo today to physical apartment companion & general physical intelligence.**

Every subsystem across all **5 Layers (`L0 → L4`)** is already built, wired, and verified across the **28-Scenario Real Owner Day-in-the-Life Playtest**. Anything requiring external compute or physical hardware sits cleanly **fail-closed (`enabled: false`)** inside [`embodiments/hitmonlee_v2/spec/capabilities.json`](../../embodiments/hitmonlee_v2/spec/capabilities.json) until you are ready to flip it on.

---

## 1. Live Today on Your Laptop (Zero Extra Hardware Needed)

```powershell
conda activate pokebot

# 1. Open the Central Factory & Roadmap Hub (Purpose, Architecture, Software + Hardware Roadmap)
python entrypoints/open_hub.py

# 2. Launch Hitmonlee's Live Companion Web Dashboard (Telemetry, Actions, Bilingual Chat, QR Setup, Capability Switchboard)
python entrypoints/launch_companion_app.py

# 3. Talk to Hitmonlee live in 3D MuJoCo (English + Mandarin / Pinyin + hands-free mic)
python entrypoints/voice_arena.py

# 4. Run the full 28-Scenario Real Owner Day-in-the-Life Playtest across L0 -> L4
python entrypoints/run_owner_playtest.py

# 5. Run Day-1 Workbench Boot POST & Single-Joint Gantry Check (MuJoCo HAL)
python entrypoints/bench_bringup.py
```

---

## 2. Flipping Capabilities On — At Your Own Pace

| Milestone | What You Add | Flag(s) to Flip `false -> true` in `capabilities.json` | Exact Next Command |
|---|---|---|---|
| **A. Cloud GPU RL (CP2 Full)** | Rent 1× RTX 4090 / A100 (~$3 total) | `l1_gpu_athletic_rl_policies: true` | `python tools/gpu_train_cp2.py --skill all --n-envs 32 --device cuda` |
| **B. Local Bilingual VLM (L4)** | Install Ollama (`ollama pull qwen2.5:3b`) | `l4_local_vlm_gguf: true` | Instant local EN/中文 chat + memory on laptop or Orin NX |
| **C. Cloud VLM & Web Research** | Set cloud API key + online Wi-Fi/5G | `l4_cloud_vlm_api: true`, `l4_live_web_research: true` | Live weather, MRT, web research & visual reasoning |
| **D. Generalist VLA Manipulation (L3)** | Point `VLAClient` at home RTX / cloud `pi0` / `GR00T` / `OpenVLA` | `l3_vla_remote_endpoint: true` | Streams eye stereo + `cam_wrist_inspect_right` + 6× tactile fingertips |
| **E. Autonomous Co-Existence ("Free Will")** | Explicit owner opt-in | `l4_autonomous_free_will: true` | Curiosity/social/battery drive loop (still gated by L2 Quiet Hours & Geofences!) |
| **F. Physical Hardware Bring-Up (CP5/CP6)** | Wire 4-ch CAN-FD RobStride + JBD BMS + Quectel 5G on gantry | `hal_backend: "robstride_can"`, `l0_robstride_can_hw: true`, `l0_bms_hardware_telemetry: true`, `ops_cellular_5g_modem: true` | `python entrypoints/bench_bringup.py` (runs Boot POST + 0.08 rad/tick gantry limiter!) |

---

## 3. Hard Safety Invariants (Never Bypassed by Any Flag)

1. **Layer 0 (`pokebot_hardware/bms_estop.py`):** `<10 ms` E-Stop cut, 500 ms precharge interlock, 54.6 V Weipu charger drive-inhibit, 50 ms STM32 watchdog damped stop, 57 V regen OVP clamp, `85 °C` derate / `100 °C` cooldown latch (refuses restart until `< 72 °C`).
2. **Layer 2 (`pokebot_runtime/behavior_tree.py`):** `E-Stop > Fall > Glass/Geofence > Teleop (250 ms dead-man) > Auto-Dock/Slip > User Command (Owner Auth) > L3 VLA > L4 Free Will`.
3. **Privacy Mode (`privacy_mode: true`):** Immediately cuts cloud VLM, live web search, and remote VLA streams while keeping offline safety & local actions running cleanly.
4. **Atomic Rollback (`capabilities.py`):** Every config edit keeps `.last_known_good.json` and rolls back atomically if Boot POST fails.
