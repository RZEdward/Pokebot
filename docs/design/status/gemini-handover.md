# Pokebot handover for Gemini

The project is a 1.35 m physical Hitmonlee and a matching digital twin. The work is paused in Codex at Ross's request while Gemini takes over. This is a local workspace handover. No files were sent externally, no training was launched, and no candidate has been released for fabrication.

## Start here

| Item | Location |
| --- | --- |
| Workspace | `C:\Users\ross\Projects\Pokebot` |
| Git at handoff | `main` at `1836f38`, with extensive local changes and untracked evidence. Use the local worktree. Remote HEAD does not represent the work described here. |
| Entry point for visual review | [Whole-body integration review](whole-body-integration-review.html) |
| Engineering chronology and reproducible artifacts | [Execution checkpoint](execution-checkpoint.md) |
| Sequencing | [Remaining work plan](remaining-work-plan.html) |
| Evidence required for acceptance | [Body readiness contract](../../../design/character-exterior/body-readiness-contract-v1.json) |
| Exact original goal | [Goal text preserved at handoff](gemini-goal.md) |
| Copyable Gemini kickoff | [Takeover prompt](gemini-takeover-prompt.md) |

Open the workspace in a Gemini coding agent with local filesystem and terminal access. The Markdown alone will not give a chat-only assistant access to FreeCAD, source assets, or background job results. For a different machine, transfer the working tree and required local CAD, model dependencies and evidence referenced below. Preserve paths or repair and reverify them. Check asset permissions before transferring vendor or character reference files to an external service.

Before edits, inspect `git status --short`, save a local checkpoint or backup with Ross's preferred workflow, and avoid any reset, clean, checkout over modified files, broad staging or push. Numerous CAD artifacts and reports live in `tmp/`, and some are reachable only in this working tree. Treat these paths as evidence. The status documents link to them.

## Scope and acceptance

- Preserve the 1.35 m form and the visual authorities `assets/reference_images/hitmonlee-official-color-reference.png` (with its adjacent provenance JSON) and `design/appearance-v1/render-surface-after.png`. Keep the brown exterior, cream bands, white claws, eyes, mask, proportions, and continuous shoulder silhouette. The approved November render is a reference. The integrated embodiment still needs Ross's approval.
- The shell direction is fine-textured metallic PA12 with the fixed colours. Keep the structure separate, engineer the compliant transitions, and budget coating thickness. Use `design/character-exterior/materials/textured-metallic-pa12-v1.json`. Physical samples are required for adhesion, texture, wear and finish validation.
- Finish an editable, practical body with actual service paths. Keep battery, actuator, camera, eye, speaker and microphone replacement in scope, plus cable routing, cooling, fasteners and covers. Finish both three-finger hands for bending, convergence and basic object grasping, and assess supported bracing separately.
- Produce one resolved CAD embodiment, matching CAD-derived MuJoCo rendering on the correct moving links, and a real Isaac Sim import and articulation check. Reconcile each link's mass, centre of mass and inertia against the sourced BOM. Keep visual, collision and inertial geometry distinct.
- Training is gated on explicit approval of the **integrated visual body** and passed engineering readiness. Then freeze it and demonstrate learned balance, measured disturbance response and early stepping or slow indoor walking on representative flat surfaces. Preserve seeds, configurations, hashes, metrics, failures and video. Scripted articulation and historical PPO runs are separate evidence.
- Keep the full [12-part readiness contract](../../../design/character-exterior/body-readiness-contract-v1.json). Existing local results close narrow questions within those gates. No final gate or goal completion was declared at handoff. Advanced motions, outdoor navigation and speech are later phases.

## Current files and their authority

Use `H` below for `tmp/whole-body-integration-v2/hand-drive-fit-v1` and `C` for `tmp/torso-native-surface/faired-crown-v2`. Expand them as repository-relative paths.

| Artifact | Exact location and status |
| --- | --- |
| Latest reopened standing FreeCAD assembly | `H/standing-body-v2/standing-body-with-hand-drive-packages-NOT-APPROVED.FCStd`. `frozen-report.json` in the same directory verifies 56 added drive-related solids, 97 retained solids and six preserved display buffers. Includes the faired crown, bilateral hand mechanisms and shoulder shields. The wider panels and spine clamp study have yet to be promoted into this file. |
| Editable crown source | `C/ported-shell-v3/faired-crown-ported-core-NOT-FOR-MANUFACTURE.FCStd` and adjacent `frozen-report.json`. The shell has separate native Boolean history. Latest geometric standing match is `C/standing-body-v1/gui-review-v3/frozen-display-alignment-report.json`. The exact brown buffer match covers 23,845 vertices and 45,452 triangles in that standing assembly. |
| Whole-body visual baseline | `C/faired-crown-APPEARANCE-ONLY.xml`, with standing/bent renders under `C/mujoco-review/`. For the later yoke-shield preview use `C/shoulder-baffle-v2/rail-v3/visual/yoke-baffles-APPEARANCE-ONLY.xml`. These are appearance models and contain local absolute asset paths. |
| Hand package provenance and clearance | `H/frozen-assembly-frames.json`, `H/native-standing/frozen-report.json`, `H/frozen-hand-drive-mass-bounds.json`; source `design/character-exterior/studies/articulated-hands/` and `assets/vendor/robotis/`. All eight occupied envelopes pass the declared standing fit. Right uses a proper placement of the same supplier module. Six axes are wrist-owned and two shared convergence drives are elbow-owned. The supplier reference has some invalid strict Boolean leaves, so fit uses conservative envelopes and the whole-body review displays the validated case and connector leaves. |
| Forearm service and mount | `H/forearm-withdrawal-v1/frozen-report.json`, `H/forearm-detours-v1/frozen-report.json`, `H/forearm-spine-mount-v1/frozen-report.json`, `H/mount-datums-v1/frozen-report.json`, `H/forearm-wider-hatch-v1/`. See next section before rerunning. |
| Shoulder service and covering | `C/shoulder-baffle-v2/rail-v3/` and `C/port-surround-v1/upper-rim-v1/`. Review the HTML shoulder section and `frozen-continuous-cap.json` before treating the upper surround as accepted. |
| Lower body and optics | Use the dated checkpoint for real component studies. Latest recorded local ankle revision `tmp/ankle-rod-connections-v6/native-review/` has evidence at sampled poses. It still needs whole-body adoption. Eye and camera studies sit under `design/character-exterior/studies/eye-service/` and the torso study tree. Upper torso panel access does not reach the battery. |
| Physical masses and training workflow | `design/appearance-v1/body-candidate-mass-ledger.json`, `design/appearance-v1/partial-assembly-mass-ledger.json`, and [model bundle instructions](../architecture/training-model-bundles.md). Current CAD variants, finish, fasteners and actuator choices still need reconciliation. |

## Immediate handoff checkpoint

1. **The wider hatch passed on both sides during handoff.** FreeCADCmd **14784** has exited. The terminal `H/forearm-wider-hatch-v1/frozen-report.json` records a **60°** half-angle on each side and **1.01 mm left / 1.05 mm right** minimum clearance from the nominal 60 mm motor withdrawal envelope to the fixed wrap. Both hatch paths clear their revised front wrap and 75 declared hardware parts per side. The swept motor uses 0.5 mm allowance. The finished worker's identity remains in `worker.json` for provenance.
2. **The automatic follow-up wrapper was stopped during transfer.** Its stale `followup-status.json` may still say waiting. No render or combined assembly was started. Ross's FreeCAD GUI **30516** was left untouched. When Ross asks Gemini to resume, inspect the frozen report and run the command below. It checks the bilateral pass, runs the colour-preserving MuJoCo check and then the combined mounting/withdrawal check. Preserve partial outputs if it fails. The wrapper creates new directories on a first run. If an output directory already exists, inspect its reports and use a new versioned output or continue the failed stage in isolation.
3. **Verify the full assembly.** The positive result from `H/forearm-spine-mount-v1/` is a standing geometry fit of four native jaws and plates at vendor-frame Y = −32 mm. The backplate touches the seated case at its intended datum. The next check combines the clamp solids with each new panel and resulting removal envelope. Verify the generated MuJoCo frame error, the rendered stripes and seam, the FreeCAD save/reopen, and the preserved appearance buffers. Then design actual mounting screws and tools, spool and tendon attachment, electrical plug and strain relief, and a service disconnect. Recheck the two-stage service sequence with these parts in place. The CAD fits give no load capacity or manufacturability approval.
4. **Avoid repeating the old hatch search.** The original 60 mm straight path overlaps the fixed wrap by ~227 mm³ left and ~220 mm³ right. All 338 tested fixed-orientation angled paths hit the same wrap. That grid covers neither rotation nor multi-leg motion. The wider hatch uses the existing loft controls and moves the seam. If it fails, identify the interfering part and pose before choosing another geometry.

```powershell
Set-Location -LiteralPath 'C:\Users\ross\Projects\Pokebot'
$fit = 'tmp/whole-body-integration-v2/hand-drive-fit-v1/forearm-wider-hatch-v1'
Get-Content "$fit/frozen-report.json" -TotalCount 25
Get-ChildItem -LiteralPath $fit
# After Ross resumes the work
pwsh -NoProfile -File tools/experiments/run_forearm_service_followup.ps1
```

## What to tackle after the immediate checkpoint

1. **Close the actual shoulder opening.** The yaw-mounted shields are useful internal hardware, with a 4.87 mm conservative lower bound to the rotating cap in their native check. Their apparent 2,950/2,952 coverage applies only to original sampled sightlines in the inherited display skin. That skin hid the larger physical port and protrudes at arm raise. Use the physical-port comparison and actual CAD opening. The upper rim trial passes 22 nominal snapshots with a 7.98 mm observed minimum. Its independent continuous sweep reached 410 queries per side and left unresolved cells. Keep the removable negative-X clamp as a candidate. Its standing driver and rail withdrawal reservations are 80 and 30 mm. A fixed membrane to the same yoke endpoints hits the cap, even with folds. All 440 one-waypoint detours per side failed at least one sampled pose. The first slip-on clip overlaps its target rail by ~9 mm³ per side. Work on a locally pitched overlap or split cover from the actual cap and rim. Screen the extreme poses early and use a render with the inherited blend strips disabled to verify that the new part closes the real port.
2. **Integrate in parallel where useful.** Advance the hand transmission, wrist crossings and cup/ball checks, lower-body and ankle mechanism integration, battery extraction, sensor replacement, wiring, cooling and the exterior finish. Keep separate isolated cases only while they answer a specific integration question. Promote a passing case to the shared review body and audit the retained neighbours. Maintain a single named CAD/MuJoCo candidate and log each superseded version.
3. **Finish embodiment and physics.** Record mass and COM delays explicitly. The eight candidate X330 units contribute 144 g or 184 g depending on variant. That excludes mounts, spools, cables and finish. The package study gives bounds and link ownership, without measured inertia or a selected motor. Resolve contact settings, friction, torque-speed, continuous/peak limits, timing and mass properties before training. Log mesh, collision, joint-axis and link-transform differences between CAD, MuJoCo and Isaac.
4. **Get actual Isaac runtime evidence.** `tmp/body-readiness/environment-2026-12-12/isaac-runtime-environment.json` records Intel Arc as the observed local GPU and no verified Isaac runtime. Recheck current hardware and supported requirements. Use a compatible host with Ross's authorization. Save runtime version, import logs, joint mapping, measured units, limits, articulation and a visual/internal comparison. A USD file or screenshot alone does not close it.
5. **Prepare a single approval package.** Present the matched body in the requested views, show edited finite parts with service parts removed, and disclose visible compromises. Obtain Ross's explicit approval before using the final model for training. Then run [bundle creation and verification](../architecture/training-model-bundles.md) and the approved-motion sequence. Historical scripts and prior results in `runs/` are starting material. Do not present them as tests of the new embodiment.

## Working conventions and commands

- Python environment `.venv/Scripts/python.exe`. FreeCAD is currently installed at `$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe`. Check local versions on startup. Prefer headless macros, low priority and bounded CPU use. Close only GUI processes you started for the task. A PID can be reused, so verify identity before taking action.
- Freeze finished evidence before editing a producer or its inputs. Run `.venv/Scripts/python.exe tools/experiments/freeze_evidence_report.py --report <report.json> --output <new-frozen-report.json>`. The utility records SHA-256 fingerprints and snapshots changed-source evidence under `design/character-exterior/exports/evidence-inputs`. Keep failures alongside passes. Use fresh output directories for experiments.
- Most FreeCAD workers do not reliably reflect macro failures in process exit status. Read `completed`, `error`, and scope-specific pass fields, verify output hashes, and reopen native outputs. For a new action, pin actual input files, tool versions and the command. Verify linked review files resolve.
- The standing and inspection XMLs are intentionally appearance-only. The model bundler rejects absolute paths. Before packaging the final training XML, make its path graph relocatable and compile it again from the bundle to verify equivalence.
- Report progress by integrated milestones and open decisions. For every claim state the body/pose/range tested and distinguish checked samples, continuous bounds, prototype fit, actual hardware and learned performance. If a study keeps reproducing the same failure, change the underlying design or shift to an independent readiness item. Ask only when approval, external compute, purchases or material user decisions are needed.
