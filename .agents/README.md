# `.agents/` — Pokebot Agent Governance & Quality Gates

All persistent rules and checklists governing AI work in Pokebot live here:

```text
.agents/
├── README.md
└── rules/
    ├── 01-visual-quality-gate.md         # Nintendo bar, Cycles reflections, zero-floating gate, ruthless QA
    ├── 02-engineering-and-safety.md      # Fail-closed training gate, real BOM/FEA/ROM, repo safety
    ├── 03-factory-architecture-and-naming.md  # 151-robot factory layout & strict file naming conventions
    └── 04-communication-style.md         # Crisp responses, ASCII trees, flaws-first reporting
```

Mirrored rule stubs also live in `.cursor/rules/*.mdc` for Cursor/Codex auto-loading, and the top-level summary lives in `AGENTS.md`.
