# 106_hitmonlee — Curated Media Showcase

Curated studio renders, photoreal Cycles motion replays, Sandbox proofs, and real-world physical demos (mirrored in [`docs/pokebot.html#showcase`](../../docs/pokebot.html#showcase)).

## Multi-Robot & Multi-Environment Filename Convention
Every showcase asset follows one strict, self-describing format reusable across `#001..#151` and any arena/renderer:

```text
<robot_id>__<environment>__<engine_or_renderer>__<subject>.<ext>
```

- **`<robot_id>`**: Pokedex-prefixed embodiment ID (`106_hitmonlee`, `025_pikachu`, `150_mewtwo`)
- **`<environment>`**: `studio` · `lowlight` · `pitch_dark` · `sg_apartment` · `sg_marina_bay` · `hk_midlevels` · `tokyo_shibuya` · `dojo` · `irl_gantry` · `irl_apartment`
- **`<engine_or_renderer>`**: `cycles` · `cycles_replay` · `mujoco_pbr` · `isaac_rtx` · `cockpit_and_hud` · `real`

## Folder Structure
```text
showcase/106_hitmonlee/
├── README.md
├── 01_hero_renders/
│   ├── 106_hitmonlee__studio__cycles__4view_turnaround.png
│   ├── 106_hitmonlee__studio__cycles__internal_7075_skeleton.png
│   ├── 106_hitmonlee__lowlight__cycles__eyes_and_halos.png
│   ├── 106_hitmonlee__lowlight__cycles__onbody_oled_screens.png
│   └── 106_hitmonlee__lowlight__cycles__onbody_oled_demo.mp4
├── 02_programmed_actions/
│   ├── 106_hitmonlee__pitch_dark__cycles__activate_to_guard.mp4
│   └── 106_hitmonlee__studio__cycles_replay__guard_stance.mp4
├── 03_rl_and_replays/
│   ├── 106_hitmonlee__studio__cycles_replay__omni_walk.mp4
│   ├── 106_hitmonlee__multi_arena__mujoco_pbr__9_rl_skills_grid.png
│   └── 106_hitmonlee__sg_hk_tokyo__cycles_replay__city_arenas.png
├── 04_sandbox_and_interfaces/
│   ├── 106_hitmonlee__sg_apartment__mujoco_pbr__sandbox_preview.png
│   ├── 106_hitmonlee__sg_apartment__mujoco_pbr__astar_nav_overlay.png
│   ├── 106_hitmonlee__sg_apartment__mujoco_pbr__wrist_cam_live.png
│   └── 106_hitmonlee__all_layers__cockpit_and_hud__interfaces_sheet.png
└── 05_irl_demos/
    └── (drop future clips e.g. 106_hitmonlee__irl_gantry__real__01_day1_stand.mp4 -> run `pokebot hub`)
```

## Headline Specs (`106_hitmonlee`)
- **Geometry & Mass:** `1.35 m` · `34-DOF` (`22` RobStride QDD + `12` XC330 hands) · `38.97 kg` (±0.01% CAD ↔ MuJoCo)
- **Power & Thermal:** `842 Wh` 13S4P Molicel P45B · `57 V` 3.25 kW regen OVP clamp · `≤44.5 °C` @ 35 °C Singapore outdoor
- **Sensing & Compute:** `8` zero-occlusion cams · 4D LiDAR L2 · `2×` 60 GHz clear-glass radars · FLIR LWIR · `8×` sole FSRs · `2× 2.41"` AMOLED eyes + fixed `Z=338 mm` rear `128×128` OLED · Jetson Orin NX 16 GB + STM32 watchdog
- **BOM & Verification:** `$17,964` base / `$20,659` SG all-in (+15%) · `68` CNC STEPs · `55` 3MFs · `15/15` hex-key insertions · `32/32` OS Playtest PASS
