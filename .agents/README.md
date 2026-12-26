# `.agents/` — Pokebot Agent Governance, Workflows & Skills

All persistent rules, workflows, and reusable operational skills governing AI work in Pokebot live here:

```text
.agents/
├── README.md
├── rules/
│   ├── 01-visual-quality-gate.md             # Nintendo bar, Cycles reflections, zero-floating gate, ruthless QA
│   ├── 02-engineering-and-safety.md          # Fail-closed training gate, real BOM/FEA/ROM, workbench playtest
│   ├── 03-factory-architecture-and-naming.md # 151-robot factory layout & strict file naming conventions
│   └── 04-communication-style.md             # Crisp responses, ASCII trees, flaws-first reporting
├── workflows/
│   ├── challenger-panel.md                   # 4-specialist blind adversarial hardware/visual challenger panel
│   ├── physical-design-and-zone-audit.md     # Full 151-robot physical design, CAD triage & zone audit workflow
│   └── software-os-challenger-panel.md       # 4-specialist blind adversarial 5-layer OS challenger panel
└── skills/
    ├── pokebot-hardware-change/SKILL.md      # Tiered CAD/display/actuator/BOM change propagation runbook
    └── pokebot-action-and-stimulus/SKILL.md  # Add/refine CP1 actions, RL/VLA skills & L2 sense-stimulus reflexes
```

Mirrored rule stubs also live in `.cursor/rules/*.mdc` for Cursor/Codex auto-loading, and the top-level summary lives in `AGENTS.md`.
