# Pokebot — Mandatory Agent Operating Rules (`AGENTS.md`)

This repository is a **151-Robot Hardware, CAD, Simulation & RL Production Factory** (`src/pokebot/factory/` + `src/robot_twin/`). Every AI agent (Antigravity/Gemini, Codex, Claude Code, Cursor, or subagents) MUST follow the rules in `.agents/rules/` and workflows in `.agents/workflows/` before editing code, generating 3D assets, or presenting work to the user.

## Non-Negotiable Rules (Read `.agents/rules/` in Full)
1. **Visual Quality, Buildability & Per-Zone Audit Gate** (`.agents/rules/01-visual-quality-gate.md`)
   - Bar: *"Would Nintendo sell this? Would Ross spend $15k–$20k building it? Can a human with a hex key actually assemble it?"*
   - **Mandatory Triage First:** Author `embodiments/<robot_id>/spec/zone_checklist_and_joinery.json` (see `.agents/workflows/physical-design-and-zone-audit.md`) deciding per zone what comes from the cleaned 3D sculpt vs. precision `build123d` B-Rep CAD, plus real mechanical fastening & bellows/clamshell joinery.
   - **NEVER** chop an AI sculpt with flat planes to make feet, elbows, knees, hands, or pelvis rims — author mechanical joint armor & end-effectors as smooth, filleted B-Rep CAD with real mounting interfaces.
   - **NEVER** sign off on global IoU alone — render and inspect the **Per-Zone Zoomed Cycles Audit Sheet** (`renders/zone_audit_sheet.png`) pixel-by-pixel across every zone, pass `pokebot-factory verify-checkpoint`, and run the **4-Specialist Stateless Adversarial Challenger Panel** (`.agents/workflows/challenger-panel.md`: Human Visual Critic, Diff Adjudicator, DFM Hardware Challenger, and Downstream Sim-to-Real Challenger) leading with flaws first.
   - **NEVER** present floating/detached limbs (`connectivity.py` 100% PASS) or flat-gray EEVEE metallic renders (Cycles + studio softbox only).
2. **Engineering, Safety & Training Lock** (`.agents/rules/02-engineering-and-safety.md`)
   - `training_authority` is **strictly fail-closed (`false`)** until explicit user visual & assembly approval.
   - Maintain real supplier-backed BOM, mass parity (`±2%`), `4g` FEA (`SF >= 2.0`), 100% single-solid B-Rep `.step` + watertight `.3mf` (`FreeCAD` verified), `0` self-collisions across full ROM (`rom_clearance_sweep.json`), **100% PASS on the 3D Human Workbench Assembly & Field-Service Playtest** (`pokebot-factory playtest` -> `workbench_playtest_report.json`, `workbench_playtest_log.md`, `sheet6_workbench_playtest.png`: anti-ship-in-a-bottle swept insertion, 3D hex-key tool envelopes, coaxial tap/insert checks, hand reach & rigid connector-plug pull-through).
   - Zero `tmp/` dependencies in active embodiments; never kill or touch the user's open FreeCAD GUI.
3. **151-Robot Factory Architecture & Naming** (`.agents/rules/03-factory-architecture-and-naming.md`)
   - Keep `embodiments/<robot_id>/` self-contained and uniform across `#001..#151`.
   - Use clean, intuitive `snake_case` naming across modules, assets, and concepts; archive superseded experiments in `_archive/`.
4. **Communication Style** (`.agents/rules/04-communication-style.md`)
   - Keep replies short, scannable, and plain-English — **no walls of text**.
   - Use crisp **ASCII trees** for folder structures and clickable `file:///` links for every file referenced.
