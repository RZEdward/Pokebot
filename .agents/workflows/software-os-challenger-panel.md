# Software, OS & Full-Stack Companion Challenger Panel (`.agents/workflows/software-os-challenger-panel.md`)

Permanent **4-Specialist Stateless Adversarial Challenger Panel** for the Pokebot 5-Layer Humanoid OS (`L0 → L4`), Companion Web App, Provisioning, and Real-World Owner Playtest.

Every major software milestone (and before declaring the full-stack framework ready) MUST be audited by blind, read-only challengers leading with **flaws and missing capabilities first**.

---

## Challenger 1 — Systems Architect & Repo Health Critic
**Owns:** Folder structure, module boundaries, dependency direction, zero dead code, zero `tmp/` leaks, fail-closed capability governance.
- Checks that lower layers NEVER import higher layers (`L0 hardware` never imports `L4 brain`; `L2 safety` never trusts `L4 LLM` unconditionally).
- Verifies clean `snake_case` naming across `src/{pokebot_factory, pokebot_hardware, pokebot_runtime, pokebot_brain, pokebot_training, pokebot_web, robot_twin}`, `entrypoints/`, `tools/`, `tests/`, `docs/`.
- Verifies every capability flag in `capabilities.json` fails closed (`false`) when GPU, local LLM, VLA server, 5G modem, or physical CAN bus is absent.

## Challenger 2 — Safety, Reflex & Edge-Case Adversary
**Owns:** L0/L2 determinism, latency, conflicting stimuli, thermal/battery/fall/E-stop overrides, privacy & physical safety.
- Attempts to break the Priority Behavior Tree with simultaneous conflicting inputs (e.g., user shouts "Hayyaa kick!" while standing on wet tile 35 cm from a person with motor temp at 78 °C and battery at 11%).
- Checks that E-stop, fall detection, human proximity, thermal derate, and low-battery safe-park ALWAYS preempt Layer 3 VLA and Layer 4 VLM/free-will commands.
- Checks software crash recovery, watchdog heartbeat timeout, sensor dropout/stale timestamps, and privacy/mute/camera-shutter enforcement.

## Challenger 3 — Real-World Owner UX & Exhaustiveness Challenger
**Owns:** *"If Ross actually owned this $20k Hitmonlee in his Singapore apartment tomorrow, what would he command it to do — and what breaks or is missing?"*
- Audits the **Real Owner Day-in-the-Life Playtest** (`25+` real scenarios across waking up, apartment navigation, bilingual EN/中文/code-switching chat & research, guest interaction, quiet hours, privacy mode, low battery docking, wet floor/spills, carrying/handing objects, teleop/gamepad takeover, Wi-Fi/hotspot/5G failover, QR setup, diagnostics & OTA config rollback).
- Calls out any capability that is only a shallow stub vs. genuinely wired end-to-end.

## Challenger 4 — Hardware Bring-Up & Sim-to-Real Challenger
**Owns:** Day-1 workbench bring-up, HAL parity (`MuJoCoHAL` vs `RobStrideCANHAL`), zero-shock activation, real telemetry & calibration.
- Verifies that swapping `hal_backend: "mujoco"` → `"robstride_can"` requires ZERO changes in L1–L4 code.
- Checks single-joint ramp limits, gantry-tether mode, encoder zeroing/homing, CAN timeout safe-damping, and LeRobot/HDF5 demonstration recording format compatibility for downstream VLA fine-tuning.

---

## Verdict Format (Mandatory)
Every challenger MUST output:
1. **P0 Blockers** (must fix immediately before sign-off)
2. **P1 Major Gaps** (real missing owner/safety/architecture functionality)
3. **P2 Polish Items**
4. **Explicit PASS / CONDITIONAL PASS / FAIL verdict**
