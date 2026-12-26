---
name: pokebot-action-and-stimulus
description: >-
  Add, refine, or wire new Programmed Actions (CP1), Learned RL/VLA Skills
  (CP2/L3), voice/button/touch triggers, or Sense-Stimulus-Response reflexes
  (L2) across a Pokebot embodiment (#001-#151). Use whenever creating or
  modifying robot actions, animations, poses, voice commands, sensor reflexes,
  behavior-tree rules, or on-body display/lighting responses.
---

# Pokebot Action & Input-Response Skill

Follow this runbook whenever adding or refining an action, skill, voice/button
trigger, or sensor-driven reflex on any Pokebot embodiment (e.g.,
`embodiments/106_hitmonlee/`).

Never wire an action in only one file (e.g., adding a pose without spatial
envelope safety, RBAC policy, eye/rear OLED expression, voice/sandbox bindings,
Capability Registry entry, or physics verification).

## 1. Pick the Track First

| Track | Use When Adding / Refining... | Layer(s) Touched |
| :--- | :--- | :--- |
| **Track A** | Deterministic whole-body Programmed Action (e.g., Dab, Bow, Salute, Guard, UwU) | L1 Control, HRI, L2 BT, Sandbox, Web Cockpit, Hub |
| **Track B** | Learned Athletic RL policy or L3 VLA manipulation skill (e.g., Kick, Jump, Fetch) | Sim/Training, L1 ONNX/Router, L2/L3, Capabilities, Hub |
| **Track C** | Sense -> Stimulus -> Response reflex or input trigger (touch, voice, button, vision, radar, lux, thermal, rain) | L2 Sensor Fusion / Stimulus Matrix / BT, HRI, Playtest, Hub |

## 2. Mandatory Multi-Candidate Rule for Expressive Actions

For any new or redesigned physical pose/action (Track A):

1. **Research real biomechanics/references first** (limb angles, torso twist/lean,
   counter-balance, timing snap vs. hold).
2. **Generate 3 distinct physics-balanced MuJoCo candidates side-by-side** (live
   PD-controlled standing balance check — reject any candidate that falls or clips).
3. **Inspect the 3-panel contact sheet pixels directly**, pick or combine the
   cleanest, most expressive candidate, and only then lock the joint keyframes.

## 3. Track A — Add / Refine a Programmed Action (CP1)

```
Progress:
- [ ] Step 1: Define action spec, spatial envelopes (full + reduced) & timing in programmed_actions.py
- [ ] Step 2: Author & visually verify multi-candidate physics-balanced keyframes in programmed_actions_sim.py
- [ ] Step 3: Register action ID in skill_router.py & voice/button/stimulus bindings in voice_wake.py / programmed_actions.py
- [ ] Step 4: Wire on-body AMOLED eye & rear 128x128 OLED sync in pixel_display.py (+ lighting cue)
- [ ] Step 5: Set Owner vs. Guest RBAC in embodiments/<robot_id>/spec/capabilities.json (safety_and_owner_policy)
- [ ] Step 6: Wire interactive triggers in sandbox_arena.py & companion_web.py
- [ ] Step 7: Add to Capability Registry in hub_sections.py and rebuild docs/pokebot.html
- [ ] Step 8: Run control, HRI, sandbox, web & repo-health pytest gates
```

### Exact File Map (Track A)

1. **Action Spec & Safety Envelopes:** `src/pokebot/control/programmed_actions.py`
   - Add `ProgrammedActionSpec` (`enter_s`, `default_hold_s`, `return_s`,
     `full_envelope`, `reduced_envelope`, `reduced_scale`, `voice_confirm_full`).
   - Add `SkillCommand` / `DPAD_*` / stimulus bindings where appropriate.
2. **Physics Pose & Motion Keyframes:** `src/pokebot/sim/training/programmed_actions_sim.py`
   - Implement `elif action_id == "<new_id>":` in `_make_pose_targets()` with
     flat-foot balance (`hip_pitch + knee + ankle_pitch` controlled) and `variant`
     (`full` vs. `reduced`) scaling.
3. **Skill Router & Voice:**
   - `src/pokebot/control/skill_router.py` (`PROGRAMMED_ACTIONS`)
   - `src/pokebot/hri/voice_wake.py` (`SkillCommand` enum + bilingual EN/中文/Singlish trigger phrases)
   - `src/pokebot/cognition/vlm_router.py` (if compound action chaining should invoke it)
4. **On-Body Display & Lighting Sync:**
   - `src/pokebot/hri/pixel_display.py` (`PixelDisplayController.sync_for_action()`)
   - `src/pokebot/hri/lighting_controller.py` (confirm/reduced/reject halo feedback)
5. **Security / RBAC & Interactive Surfaces:**
   - `embodiments/<robot_id>/spec/capabilities.json` (`owner_auth_required_for`:
     add any high-reach / combat / dynamic action; leave low-risk gestures like
     `wave` guest-callable only if safe)
   - `src/pokebot/sim/sandbox_arena.py` (hotkey/voice list + live display sync)
   - `src/pokebot/interfaces/companion_web.py` (action button if primary)
6. **Documentation Hub:**
   - `src/pokebot/interfaces/hub_sections.py` (Chapter 05 Capability Registry)

## 4. Track B — Add a Learned RL Policy or L3 VLA Skill

```
Progress:
- [ ] Step 1: Author physics-honest environment/reward (zero ramps/shortcuts) in src/pokebot/sim/training/
- [ ] Step 2: Register fail-closed capability flag (`enabled: false`) in spec/capabilities.json until trained/verified
- [ ] Step 3: Register skill ID in skill_router.py (CPU_RL_SKILLS, GPU_RL_SKILLS, or VLA) & behavior_tree.py
- [ ] Step 4: Wire ONNX export/loader (onnx_policy.py) or VLA client (vla_client.py) + safety bounds
- [ ] Step 5: Add Owner RBAC entry in spec/capabilities.json (`owner_auth_required_for`)
- [ ] Step 6: Update Capability Registry & Roadmap status in hub_sections.py / site_builder.py
- [ ] Step 7: Rebuild docs/pokebot.html and run pytest gates
```

## 5. Track C — Add a Sense -> Stimulus -> Response Rule (L2 Reflex / Input)

Use this track for any new physical sensor input, safety reflex, ambient trigger,
or human touch/voice/visual stimulus (e.g., crown pat, rain sensor, glass halt,
low-lux torch suggestion, battery threshold, privacy mute).

```
Progress:
- [ ] Step 1: Verify sensor/hardware binding exists in spec/sensors_and_io.json & hitmonlee_builder.py (MJCF)
- [ ] Step 2: Ingest raw input in src/pokebot/autonomy/world_io.py or sensor_fusion.py
- [ ] Step 3: Add deterministic evaluation rule & severity in src/pokebot/autonomy/stimulus_matrix.py
- [ ] Step 4: Enforce arbitration / preemption priority in src/pokebot/autonomy/behavior_tree.py
- [ ] Step 5: Wire corresponding HRI feedback (pixel_display.py, lighting_controller.py, dialogue.py)
- [ ] Step 6: Add an automated verification scenario in src/pokebot/os/owner_playtest.py and tests/
- [ ] Step 7: Document the trigger -> response row in hub_sections.py and rebuild docs/pokebot.html
```

**Priority Ladder (never invert):**
1. Hardware E-Stop / Thermal Cutoff / Fall-Guard (`SAFE_STOP`)
2. Hard Obstacle / 60 GHz Glass Halt / Drop-Off / Private-Room Geofence (`BLOCKED_BY_L2`)
3. Explicit Owner Voice / Web / Button Command (`EXECUTE_FULL` / `EXECUTE_REDUCED`)
4. Social / Ambient Stimulus (Touch, Cheer, Low-Lux Torch, Rain)
5. Opt-in Homeostatic Free Will / Idle Roam (lowest priority; always preemptible)

## 6. Mandatory Verification Commands Before Committing

Run inside `conda activate pokebot`:

```bash
# 1. Refresh central documentation hub (Capability Registry + Interfaces)
python -m pokebot hub --no-open

# 2. Run targeted behavioral, HRI, sandbox, web & repo-health tests
pytest tests/control_and_autonomy/ tests/hal_and_os/test_provisioning_and_web.py \
       tests/cognition_and_sim/test_sandbox_arena.py tests/factory/test_world_interaction_io.py \
       tests/repo_health/test_repo_health.py -q
```

## 7. Sign-Off Checklist

- [ ] **Physics Balance Verified:** Action holds stable standing balance in live MuJoCo PD stepping (0 falls, 0 self-collisions).
- [ ] **Fail-Closed Safety Preserved:** High-energy / dynamic skills require Owner auth (`403` for unauthenticated guests), respect E-Stop, and degrade cleanly under cramped clearance (`EXECUTE_REDUCED` or `REJECTED`).
- [ ] **Multi-Modal Sync Complete:** Eye AMOLEDs, rear 128x128 OLED, lighting halos, and voice response all react cleanly and return to idle.
- [ ] **Layer DAG & Repo Health Green:** `test_repo_health.py` passes 100% (no forbidden upward imports across `hri -> control -> autonomy -> cognition -> sim -> interfaces -> os`).
