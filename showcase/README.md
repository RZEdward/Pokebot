# Pokebot Curated Showcase (`showcase/`)

Top-level, human-browsable media & IRL demo gallery organized by Pokedex-prefixed robot ID (`<NNN_name>/`), keeping `embodiments/` purely for engineering CAD, specs, builds, and policies.

```text
showcase/
├── README.md
└── 106_hitmonlee/
    ├── README.md
    ├── 01_hero_renders/            # Studio hero sheets, CAD close-ups & live on-body OLED/AMOLED Cycles demos
    ├── 02_programmed_actions/      # Pitch-dark Activate & deterministic bilingual Programmed Action clips
    ├── 03_rl_and_replays/          # Athletic RL rollouts & MuJoCo -> Blender Cycles photoreal city replays
    ├── 04_sandbox_and_interfaces/  # Live SG Apartment Sandbox Arenas, Companion Cockpit & wrist-cam captures
    └── 05_irl_demos/               # Drop physical robot MP4/WebM clips here (auto-published into docs/pokebot.html)
```

All media files follow the strict naming convention:
`<robot_id>__<environment>__<renderer>__<subject>.<ext>`
