# Pokebot Automated Test Suite (`tests/`)

Layer-aligned `pytest` suites mirroring `src/pokebot/` — zero loose test files at root:

- **`tests/repo_health/`** — Repo structure, Pokedex embodiment naming (`NNN_<name>`), zero-cycle import DAG, cold imports & broken-link gate.
- **`tests/factory/`** — Physical CAD, visual diff pipeline & 14-gate World-I/O packaging parity.
- **`tests/hal_and_os/`** — L0 HAL, CAN-FD/DXL/BMS wire codecs, signed Ed25519 OTA, 500 Hz RT isolation, runtime kernel, provisioning & Companion Web security.
- **`tests/control_and_autonomy/`** — L1 zero-`qpos` state estimator, 500 Hz skill blender, folded ONNX, 7 programmed actions, L2 Priority BT, 2D A* nav & clear-glass braking.
- **`tests/cognition_and_sim/`** — L3 VLA bridge, L4 Qwen/SQLite memory, 9 CP2 RL envs, photoreal arenas, Scan-to-Arena, 3D Sandbox, full-stack integration & challenger regressions.
- **`tests/learning/`** — Automated runtime verification of all 6 Robotics 101 hands-on Python labs (`labs/lab01..lab06.py`).

Run everything: `pytest` · Run a single layer: `pytest tests/repo_health/ -v`
