# Pokebot — Mandatory Agent Operating Rules (`AGENTS.md`)

This repository is a **151-Robot Hardware, CAD, Simulation & RL Production Factory** (`src/pokebot_factory/` + `src/robot_twin/`). Every AI agent (Antigravity/Gemini, Codex, Claude Code, Cursor, or subagents) MUST follow the rules in `.agents/rules/` before editing code, generating 3D assets, or presenting work to the user.

## Non-Negotiable Rules (Read `.agents/rules/` in Full)
1. **Visual Quality & Zero-Floating Gate** (`.agents/rules/01-visual-quality-gate.md`)
   - Bar: *"Would Nintendo sell this? Would Ross spend $15k–$20k building it?"*
   - **NEVER** hand-code sculpted/organic character armor out of raw Python primitives (`make_sphere`/`make_torus`).
   - **NEVER** present a 3D build with floating/detached limbs — every parent–child joint MUST pass mathematical connectivity (`gap <= 0.0 mm`).
   - **NEVER** render metallic robots in flat-gray EEVEE with no reflection dome — use **Blender Cycles + studio softbox reflections**.
   - **ALWAYS** inspect every rendered image pixel-by-pixel before showing it and lead with flaws first.
2. **Engineering, Safety & Training Lock** (`.agents/rules/02-engineering-and-safety.md`)
   - `training_authority` is **strictly fail-closed (`false`)** until explicit user visual approval.
   - Maintain real supplier-backed BOM, mass parity (`±2%`), `4g` FEA (`SF >= 2.0`), and `0` self-collisions across full ROM.
   - Zero `tmp/` dependencies in active embodiments; never kill or touch the user's open FreeCAD GUI.
3. **151-Robot Factory Architecture & Naming** (`.agents/rules/03-factory-architecture-and-naming.md`)
   - Keep `embodiments/<robot_id>/` self-contained and uniform across `#001..#151`.
   - Use clean, intuitive `snake_case` naming across modules, assets, and concepts; archive superseded experiments in `_archive/`.
4. **Communication Style** (`.agents/rules/04-communication-style.md`)
   - Keep replies short, scannable, and plain-English — **no walls of text**.
   - Use crisp **ASCII trees** for folder structures and clickable `file:///` links for every file referenced.
