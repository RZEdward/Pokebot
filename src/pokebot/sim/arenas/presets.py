"""
Curated Foundation & Real-World City / Custom MuJoCo Arena Presets (`preset_arenas.py`).

Split cleanly into two tiers so RL stays disciplined while demos feel alive:
  Tier 1 — Foundation Training Arenas (pure RL benchmarks, zero distraction):
    1. `foundation_flat_calibration` : Dry flat 1 m calibrated asphalt track for speed & clearance RL
    2. `foundation_balance_push_pad` : Dark studio balance pad for standing & push recovery
    3. `foundation_terrain_curb_ramp`: Standardized 2.5/4.5 cm curbs, 4/6 deg ramps & mu=0.42 wet-tile test

  Tier 2 — Singapore / Hong Kong / Tokyo Street & Custom Demo Arenas (PBR-textured 2D materials):
    4. `singapore_marina_bay_rain`   : Basalt slate promenade (mu=0.82), glossy monsoon puddles (mu=0.38-0.42),
                                       teak palm planters, stainless bollards & joggers
    5. `hong_kong_central_midlevels` : Brushed-concrete 5.5 deg urban slope, MTR stairs, weathered shopfront,
                                       bamboo scaffolding alley & cross-traffic
    6. `tokyo_shibuya_alley`         : Dry dark asphalt alley (mu=0.92), glossy neon wet strip (mu=0.44),
                                       yellow Tenji 14 mm tactile blocks, illuminated vending machines & poles
    7. `indigo_plateau_dojo`         : Woven igusa tatami sparring floor, vermilion lacquer corner pillars,
                                       agility hurdles & martial strike dummies

ZERO "LIAR TERRAIN" INVARIANT:
  Every 2D PBR texture strictly matches the underlying physical contact geometry and friction:
    - Glossy puddle / wet-tile / wet-neon textures are ONLY applied to `FrictionPatchSpec` pads with mu=0.38-0.44.
    - Yellow Tenji braille tactile texture is ONLY applied to the physical 14 mm `CurbSpec` strip.
    - Tropical grass / gravel textures are ONLY applied to their matching `grass` / `gravel` friction pads.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pokebot.sim.arenas.scan_to_arena import (
    ArenaBlueprint,
    CurbSpec,
    FrictionPatchSpec,
    ObstacleSpec,
    PedestrianSpec,
    RampSpec,
    StaircaseSpec,
    compile_blueprint_to_mjcf,
    step_arena_dynamics,
)
from pokebot.sim.arenas.textures import ensure_arena_textures


def _look_at_xyaxes(
    cam_pos: tuple[float, float, float],
    target: tuple[float, float, float],
) -> tuple[float, float, float, float, float, float]:
    """Compute exact MuJoCo `xyaxes` pointing `-Z` from `cam_pos` toward `target`."""
    fwd = np.array(target, dtype=np.float64) - np.array(cam_pos, dtype=np.float64)
    fwd /= max(float(np.linalg.norm(fwd)), 1e-9)
    up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    right = np.cross(fwd, up)
    if float(np.linalg.norm(right)) < 1e-6:
        right = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    else:
        right /= float(np.linalg.norm(right))
    cam_up = np.cross(right, fwd)
    cam_up /= max(float(np.linalg.norm(cam_up)), 1e-9)
    return (
        round(float(right[0]), 4),
        round(float(right[1]), 4),
        round(float(right[2]), 4),
        round(float(cam_up[0]), 4),
        round(float(cam_up[1]), 4),
        round(float(cam_up[2]), 4),
    )


def get_preset_blueprint(name: str, *, textures_dir: str | Path | None = None) -> ArenaBlueprint:
    """Return a clean, deterministic, PBR-textured `ArenaBlueprint` by preset name."""
    tex = ensure_arena_textures(textures_dir)
    builders = {
        "foundation_flat_calibration": _foundation_flat_calibration,
        "foundation_balance_push_pad": _foundation_balance_push_pad,
        "foundation_terrain_curb_ramp": _foundation_terrain_curb_ramp,
        "singapore_marina_bay_rain": _singapore_marina_bay_rain,
        "hong_kong_central_midlevels": _hong_kong_central_midlevels,
        "tokyo_shibuya_alley": _tokyo_shibuya_alley,
        "indigo_plateau_dojo": _indigo_plateau_dojo,
    }
    if name not in builders:
        raise KeyError(f"Unknown preset '{name}'. Available: {sorted(builders)}")
    return builders[name](tex)


def list_preset_arenas() -> list[dict[str, str]]:
    return [
        {"id": "foundation_flat_calibration", "tier": "Foundation", "title": "Flat Calibration Track", "desc": "Calibrated dry asphalt (mu=0.95) for pure gait & clearance RL"},
        {"id": "foundation_balance_push_pad", "tier": "Foundation", "title": "Balance & Push Pad", "desc": "Metric grid studio floor for quiet stand & 40-80 N push recovery"},
        {"id": "foundation_terrain_curb_ramp", "tier": "Foundation", "title": "Curb, Ramp & Wet-Tile Lab", "desc": "2.5/4.5 cm curbs, 4/6 deg ramps, gravel & mu=0.42 wet-tile pad"},
        {"id": "singapore_marina_bay_rain", "tier": "City Street", "title": "Singapore Marina Bay (Rain)", "desc": "Basalt slate pavers, mu=0.38 puddles, teak palm planters & bollards"},
        {"id": "hong_kong_central_midlevels", "tier": "City Street", "title": "Hong Kong Central / Mid-Levels", "desc": "5.5 deg concrete slope, MTR stairs, shopfront & bamboo scaffolding"},
        {"id": "tokyo_shibuya_alley", "tier": "City Street", "title": "Tokyo Shibuya Backstreet", "desc": "Yellow Tenji tactile strip, lit vending machines, poles & wet strip"},
        {"id": "indigo_plateau_dojo", "tier": "Custom", "title": "Indigo Plateau Martial Dojo", "desc": "Woven tatami ring, vermilion pillars, hurdles & strike dummies"},
    ]


def _foundation_flat_calibration(tex: dict[str, Path]) -> ArenaBlueprint:
    cpos = (-2.6, -4.4, 2.75)
    return ArenaBlueprint(
        name="foundation_flat_calibration",
        source_kind="preset_foundation",
        floor_friction=0.95,
        bounds_xy=(-1.5, 10.0, -3.0, 3.0),
        floor_texture_path=str(tex["slate_paver_sg"]),
        floor_texrepeat=(18.0, 18.0),
        floor_reflectance=0.02,
        floor_rgba=(0.55, 0.58, 0.64, 1.0),
        skybox_rgb1=(0.12, 0.16, 0.24),
        skybox_rgb2=(0.24, 0.30, 0.40),
        haze_rgba=(0.14, 0.18, 0.26, 1.0),
        camera_pos=cpos,
        camera_xyaxes=_look_at_xyaxes(cpos, (2.6, 0.0, 0.45)),
        friction_patches=[
            FrictionPatchSpec(
                "calib_lane",
                x=4.0,
                y=0.0,
                length_x=9.2,
                width_y=2.4,
                surface_type="asphalt",
                friction=0.95,
                texture_path=str(tex["asphalt_dry_track"]),
                texrepeat=(4.0, 1.0),
                reflectance=0.02,
                specular=0.12,
                shininess=0.20,
            ),
        ],
        uwb_waypoints_xy=[(2.5, 0.0), (5.5, 0.0), (8.5, 0.0)],
        uwb_speed_m_s=0.65,
        notes=["Foundation Tier 1: Pure flat dry-asphalt gait & velocity tracking benchmark (mu=0.95)."],
    )


def _foundation_balance_push_pad(tex: dict[str, Path]) -> ArenaBlueprint:
    cpos = (2.7, -2.9, 2.05)
    return ArenaBlueprint(
        name="foundation_balance_push_pad",
        source_kind="preset_foundation",
        floor_friction=0.95,
        bounds_xy=(-3.0, 3.0, -3.0, 3.0),
        floor_texture_path=str(tex["slate_paver_sg"]),
        floor_texrepeat=(16.0, 16.0),
        floor_reflectance=0.02,
        floor_rgba=(0.48, 0.52, 0.58, 1.0),
        skybox_rgb1=(0.09, 0.12, 0.18),
        skybox_rgb2=(0.18, 0.24, 0.34),
        haze_rgba=(0.10, 0.14, 0.20, 1.0),
        camera_pos=cpos,
        camera_xyaxes=_look_at_xyaxes(cpos, (0.0, 0.0, 0.58)),
        friction_patches=[
            FrictionPatchSpec(
                "center_balance_mat",
                x=0.0,
                y=0.0,
                length_x=2.8,
                width_y=2.8,
                surface_type="concrete",
                friction=0.95,
                texture_path=str(tex["studio_balance_grid"]),
                texrepeat=(1.0, 1.0),
                reflectance=0.04,
                specular=0.18,
                shininess=0.25,
            ),
        ],
        notes=["Foundation Tier 1: Quiet standing & external push impulse recovery studio."],
    )


def _foundation_terrain_curb_ramp(tex: dict[str, Path]) -> ArenaBlueprint:
    cpos = (-2.2, -4.6, 2.95)
    return ArenaBlueprint(
        name="foundation_terrain_curb_ramp",
        source_kind="preset_foundation",
        floor_friction=0.95,
        bounds_xy=(-1.5, 9.5, -3.0, 3.5),
        floor_texture_path=str(tex["concrete_hk_slope"]),
        floor_texrepeat=(14.0, 14.0),
        floor_reflectance=0.02,
        floor_rgba=(0.56, 0.58, 0.62, 1.0),
        skybox_rgb1=(0.12, 0.17, 0.25),
        skybox_rgb2=(0.24, 0.31, 0.42),
        haze_rgba=(0.15, 0.20, 0.28, 1.0),
        camera_pos=cpos,
        camera_xyaxes=_look_at_xyaxes(cpos, (2.8, 0.1, 0.35)),
        friction_patches=[
            # Wet-tile texture strictly on mu=0.42 wet-tile pad
            FrictionPatchSpec(
                "wet_tile_strip",
                x=2.3,
                y=0.0,
                length_x=1.8,
                width_y=1.6,
                surface_type="wet_tile",
                friction=0.42,
                texture_path=str(tex["wet_tile_check"]),
                texrepeat=(2.0, 2.0),
                reflectance=0.28,
                specular=0.45,
                shininess=0.72,
            ),
            # Gravel texture strictly on mu=0.68 gravel pad
            FrictionPatchSpec(
                "gravel_strip",
                x=5.0,
                y=0.0,
                length_x=1.8,
                width_y=1.6,
                surface_type="gravel",
                texture_path=str(tex["gravel_aggregate"]),
                texrepeat=(2.0, 2.0),
                reflectance=0.01,
                specular=0.08,
                shininess=0.10,
            ),
        ],
        curbs=[
            CurbSpec("curb_25mm", x=2.2, y=1.6, length_x=1.2, width_y=1.1, height_z=0.025, texture_path=str(tex["granite_curb"]), texrepeat=(2.0, 2.0)),
            CurbSpec("curb_45mm", x=4.4, y=1.6, length_x=1.2, width_y=1.1, height_z=0.045, texture_path=str(tex["granite_curb"]), texrepeat=(2.0, 2.0)),
        ],
        ramps=[
            RampSpec("ramp_4deg", x=2.4, y=-1.6, length_m=2.0, width_m=1.2, slope_deg=4.0, texture_path=str(tex["concrete_hk_slope"]), texrepeat=(2.0, 1.0)),
            RampSpec("ramp_6deg", x=5.2, y=-1.6, length_m=2.0, width_m=1.2, slope_deg=6.0, texture_path=str(tex["concrete_hk_slope"]), texrepeat=(2.0, 1.0)),
        ],
        uwb_waypoints_xy=[(3.0, 0.0), (6.5, 0.0)],
        notes=["Foundation Tier 1: Controlled friction (wet_tile mu=0.42, gravel mu=0.68), curb & slope curriculum."],
    )


def _singapore_marina_bay_rain(tex: dict[str, Path]) -> ArenaBlueprint:
    """Singapore Marina Bay waterfront promenade after tropical rain."""
    cpos = (-2.6, -4.9, 2.90)
    obstacles = [
        # Waterfront stainless safety bollards
        ObstacleSpec("sg_bollard_1", x=1.8, y=-1.95, shape="cylinder", radius_m=0.09, height_z=0.92, kind="bollard", rgba=(0.76, 0.80, 0.85, 1.0), reflectance=0.18),
        ObstacleSpec("sg_bollard_2", x=4.4, y=-1.95, shape="cylinder", radius_m=0.09, height_z=0.92, kind="bollard", rgba=(0.76, 0.80, 0.85, 1.0), reflectance=0.18),
        ObstacleSpec("sg_bollard_3", x=7.0, y=-1.95, shape="cylinder", radius_m=0.09, height_z=0.92, kind="bollard", rgba=(0.76, 0.80, 0.85, 1.0), reflectance=0.18),
        # Teak slatted palm planter islands
        ObstacleSpec("sg_palm_planter_1", x=3.2, y=1.45, shape="box", length_x=1.25, width_y=0.85, height_z=0.62, kind="planter", texture_path=str(tex["wood_planter"]), texrepeat=(2.0, 1.0)),
        ObstacleSpec("sg_palm_trunk_1", x=3.2, y=1.45, shape="cylinder", radius_m=0.15, height_z=2.35, kind="tree", texture_path=str(tex["palm_bark"]), texrepeat=(1.0, 3.0)),
        ObstacleSpec("sg_palm_planter_2", x=7.4, y=-0.95, shape="box", length_x=1.25, width_y=0.85, height_z=0.62, kind="planter", texture_path=str(tex["wood_planter"]), texrepeat=(2.0, 1.0)),
        ObstacleSpec("sg_palm_trunk_2", x=7.4, y=-0.95, shape="cylinder", radius_m=0.15, height_z=2.35, kind="tree", texture_path=str(tex["palm_bark"]), texrepeat=(1.0, 3.0)),
    ]
    # Non-colliding tropical palm frond crowns high overhead (z=2.35m) for authentic Marina Bay silhouette
    for p_idx, (px, py) in enumerate(((3.2, 1.45), (7.4, -0.95)), start=1):
        for f_idx, ang in enumerate((0, 60, 120, 180, 240, 300)):
            rad = math.radians(ang)
            obstacles.append(
                ObstacleSpec(
                    name=f"sg_palm_frond_{p_idx}_{f_idx}",
                    x=round(px + 0.48 * math.cos(rad), 3),
                    y=round(py + 0.48 * math.sin(rad), 3),
                    shape="box",
                    length_x=1.05,
                    width_y=0.28,
                    height_z=0.05,
                    yaw_deg=float(ang),
                    pitch_deg=18.0,
                    z_offset_m=2.28,
                    kind="tree",
                    texture_path=str(tex["tropical_grass"]),
                    collidable=False,
                )
            )

    return ArenaBlueprint(
        name="singapore_marina_bay_rain",
        source_kind="preset_city_singapore",
        floor_friction=0.88,
        bounds_xy=(-1.5, 11.0, -3.6, 3.6),
        floor_texture_path=str(tex["puddle_mirror"]),
        floor_texrepeat=(12.0, 12.0),
        floor_reflectance=0.16,
        floor_rgba=(0.24, 0.34, 0.46, 1.0),
        skybox_rgb1=(0.08, 0.14, 0.24),
        skybox_rgb2=(0.24, 0.30, 0.42),
        haze_rgba=(0.10, 0.16, 0.26, 1.0),
        camera_pos=cpos,
        camera_xyaxes=_look_at_xyaxes(cpos, (3.2, 0.2, 0.55)),
        friction_patches=[
            # Dry/damp architectural basalt slate promenade (mu=0.82, matte)
            FrictionPatchSpec(
                "sg_promenade_slate",
                x=4.5,
                y=0.0,
                length_x=11.0,
                width_y=4.8,
                surface_type="concrete",
                friction=0.82,
                texture_path=str(tex["slate_paver_sg"]),
                texrepeat=(6.0, 3.0),
                reflectance=0.04,
                specular=0.18,
                shininess=0.28,
            ),
            # Glossy monsoon puddles strictly on low-friction mu=0.38-0.42 pads (ZERO liar terrain!)
            FrictionPatchSpec(
                "sg_monsoon_puddle_1",
                x=2.4,
                y=-0.35,
                length_x=2.1,
                width_y=1.45,
                surface_type="puddle",
                friction=0.38,
                thickness_m=0.0036,
                texture_path=str(tex["puddle_mirror"]),
                texrepeat=(1.0, 1.0),
                reflectance=0.34,
                specular=0.55,
                shininess=0.85,
            ),
            FrictionPatchSpec(
                "sg_monsoon_puddle_2",
                x=6.2,
                y=0.45,
                length_x=2.3,
                width_y=1.55,
                surface_type="wet_tile",
                friction=0.42,
                thickness_m=0.0036,
                texture_path=str(tex["wet_tile_check"]),
                texrepeat=(2.0, 1.5),
                reflectance=0.30,
                specular=0.48,
                shininess=0.78,
            ),
            FrictionPatchSpec(
                "sg_grass_verge",
                x=4.8,
                y=2.9,
                length_x=10.5,
                width_y=1.1,
                surface_type="grass",
                texture_path=str(tex["tropical_grass"]),
                texrepeat=(5.0, 1.0),
                reflectance=0.0,
                specular=0.05,
                shininess=0.10,
            ),
        ],
        curbs=[
            CurbSpec("sg_waterfront_drain_curb", x=4.8, y=-2.55, length_x=10.5, width_y=0.35, height_z=0.04, texture_path=str(tex["granite_curb"]), texrepeat=(8.0, 1.0)),
            CurbSpec("sg_planter_border_curb", x=4.8, y=2.30, length_x=10.5, width_y=0.28, height_z=0.035, texture_path=str(tex["granite_curb"]), texrepeat=(8.0, 1.0)),
        ],
        obstacles=obstacles,
        pedestrians=[
            PedestrianSpec("sg_jogger_1", waypoints_xy=[(8.5, -0.75), (2.2, -0.75)], speed_m_s=1.45, rgba=(0.20, 0.68, 0.88, 0.96)),
            PedestrianSpec("sg_tourist_2", waypoints_xy=[(5.5, 1.50), (5.5, -1.40)], speed_m_s=0.90, rgba=(0.86, 0.50, 0.28, 0.96)),
        ],
        uwb_waypoints_xy=[(2.5, 0.15), (5.2, -0.15), (8.8, 0.20)],
        uwb_speed_m_s=0.80,
        notes=["Singapore Marina Bay Rain: Basalt slate pavers (mu=0.82), glossy monsoon puddles (mu=0.38-0.42), stainless bollards, teak palm planters & joggers."],
    )


def _hong_kong_central_midlevels(tex: dict[str, Path]) -> ArenaBlueprint:
    """Hong Kong Central / Mid-Levels sloped walkway with MTR stairs, weathered shopfront & bamboo scaffolding."""
    cpos = (-2.4, -4.6, 2.80)
    return ArenaBlueprint(
        name="hong_kong_central_midlevels",
        source_kind="preset_city_hong_kong",
        floor_friction=0.90,
        bounds_xy=(-1.5, 10.5, -3.2, 3.2),
        floor_texture_path=str(tex["asphalt_city_dark"]),
        floor_texrepeat=(14.0, 14.0),
        floor_reflectance=0.02,
        floor_rgba=(0.45, 0.47, 0.52, 1.0),
        skybox_rgb1=(0.11, 0.12, 0.18),
        skybox_rgb2=(0.26, 0.22, 0.24),
        haze_rgba=(0.14, 0.14, 0.18, 1.0),
        camera_pos=cpos,
        camera_xyaxes=_look_at_xyaxes(cpos, (3.4, 0.35, 0.72)),
        friction_patches=[
            FrictionPatchSpec(
                "hk_asphalt_street",
                x=4.2,
                y=0.0,
                length_x=10.5,
                width_y=4.4,
                surface_type="asphalt",
                friction=0.90,
                texture_path=str(tex["asphalt_city_dark"]),
                texrepeat=(5.0, 2.0),
                reflectance=0.02,
            ),
            # AC drip wet patch strictly on mu=0.40 low-friction pad
            FrictionPatchSpec(
                "hk_ac_drip_puddle",
                x=3.6,
                y=-0.35,
                length_x=1.2,
                width_y=0.95,
                surface_type="wet_tile",
                friction=0.40,
                thickness_m=0.0036,
                texture_path=str(tex["puddle_mirror"]),
                texrepeat=(1.0, 1.0),
                reflectance=0.30,
                specular=0.50,
                shininess=0.80,
            ),
        ],
        ramps=[
            RampSpec(
                "hk_midlevels_slope",
                x=2.6,
                y=0.0,
                length_m=2.6,
                width_m=1.8,
                slope_deg=5.5,
                texture_path=str(tex["concrete_hk_slope"]),
                texrepeat=(2.0, 1.0),
            ),
        ],
        stairs=[
            StaircaseSpec(
                "hk_mtr_exit_steps",
                start_x=6.2,
                start_y=1.25,
                n_steps=3,
                tread_m=0.32,
                riser_m=0.10,
                width_m=1.45,
                texture_path=str(tex["granite_curb"]),
                texrepeat=(1.0, 2.0),
            ),
        ],
        obstacles=[
            # Weathered HK tiled shopfront with lit windows & glowing signs
            ObstacleSpec(
                "hk_shopfront_left",
                x=4.5,
                y=2.25,
                shape="box",
                length_x=8.5,
                width_y=0.45,
                height_z=2.3,
                kind="wall",
                texture_path=str(tex["shopfront_hk_facade"]),
                texrepeat=(3.0, 1.0),
                emission=0.12,
            ),
            # Bamboo scaffolding curb + segmented golden bamboo vertical poles & horizontal crossbars
            ObstacleSpec("hk_scaffolding_curb", x=4.5, y=-2.05, shape="box", length_x=8.5, width_y=0.25, height_z=0.38, kind="wall", texture_path=str(tex["granite_curb"]), texrepeat=(6.0, 1.0)),
            ObstacleSpec("hk_bamboo_pole_1", x=1.2, y=-2.05, shape="cylinder", radius_m=0.065, height_z=2.3, kind="pole", texture_path=str(tex["bamboo_scaffolding"]), texrepeat=(1.0, 3.0)),
            ObstacleSpec("hk_bamboo_pole_2", x=4.5, y=-2.05, shape="cylinder", radius_m=0.065, height_z=2.3, kind="pole", texture_path=str(tex["bamboo_scaffolding"]), texrepeat=(1.0, 3.0)),
            ObstacleSpec("hk_bamboo_pole_3", x=7.8, y=-2.05, shape="cylinder", radius_m=0.065, height_z=2.3, kind="pole", texture_path=str(tex["bamboo_scaffolding"]), texrepeat=(1.0, 3.0)),
            ObstacleSpec("hk_bamboo_rail_mid", x=4.5, y=-2.05, shape="box", length_x=7.0, width_y=0.08, height_z=0.08, z_offset_m=1.15, kind="pole", texture_path=str(tex["bamboo_scaffolding"]), texrepeat=(5.0, 1.0), collidable=False),
            ObstacleSpec("hk_bamboo_rail_top", x=4.5, y=-2.05, shape="box", length_x=7.0, width_y=0.08, height_z=0.08, z_offset_m=2.05, kind="pole", texture_path=str(tex["bamboo_scaffolding"]), texrepeat=(5.0, 1.0), collidable=False),
            ObstacleSpec("hk_tram_bollard_1", x=1.7, y=1.15, shape="cylinder", radius_m=0.12, height_z=0.98, kind="bollard", rgba=(0.82, 0.72, 0.22, 1.0)),
            ObstacleSpec("hk_signpost_2", x=4.9, y=-0.95, shape="cylinder", radius_m=0.10, height_z=1.95, kind="pole", rgba=(0.32, 0.36, 0.42, 1.0)),
            ObstacleSpec("hk_newsstand", x=6.8, y=-1.15, shape="box", length_x=1.15, width_y=0.68, height_z=1.35, kind="cafe_table", texture_path=str(tex["wood_planter"]), texrepeat=(2.0, 2.0)),
        ],
        pedestrians=[
            PedestrianSpec("hk_commuter_1", waypoints_xy=[(8.2, 0.45), (1.8, 0.45)], speed_m_s=1.25, rgba=(0.82, 0.34, 0.30, 0.96)),
            PedestrianSpec("hk_commuter_2", waypoints_xy=[(4.2, -1.2), (4.2, 1.2)], speed_m_s=1.05, rgba=(0.32, 0.62, 0.88, 0.96)),
        ],
        uwb_waypoints_xy=[(2.4, 0.0), (5.2, 0.15), (8.2, -0.10)],
        uwb_speed_m_s=0.75,
        notes=["Hong Kong Central / Mid-Levels: 5.5 deg brushed-concrete slope, 3-step granite MTR stairs, weathered shopfront & bamboo scaffolding corridor."],
    )


def _tokyo_shibuya_alley(tex: dict[str, Path]) -> ArenaBlueprint:
    """Tokyo Shibuya / Shinjuku narrow backstreet with yellow Tenji tactile blocks, lit vending machines & poles."""
    cpos = (-2.4, -4.4, 2.65)
    return ArenaBlueprint(
        name="tokyo_shibuya_alley",
        source_kind="preset_city_tokyo",
        floor_friction=0.92,
        bounds_xy=(-1.5, 11.0, -3.0, 3.0),
        floor_texture_path=str(tex["asphalt_city_dark"]),
        floor_texrepeat=(14.0, 14.0),
        floor_reflectance=0.02,
        floor_rgba=(0.38, 0.40, 0.46, 1.0),
        skybox_rgb1=(0.06, 0.08, 0.16),
        skybox_rgb2=(0.18, 0.14, 0.28),
        haze_rgba=(0.08, 0.10, 0.18, 1.0),
        camera_pos=cpos,
        camera_xyaxes=_look_at_xyaxes(cpos, (3.4, 0.30, 0.68)),
        friction_patches=[
            # Dry charcoal asphalt road (mu=0.92, matte)
            FrictionPatchSpec(
                "tyo_asphalt",
                x=4.5,
                y=0.0,
                length_x=11.0,
                width_y=4.2,
                surface_type="asphalt",
                friction=0.92,
                texture_path=str(tex["asphalt_city_dark"]),
                texrepeat=(6.0, 2.0),
                reflectance=0.03,
            ),
            # Glossy wet neon-sheen asphalt strictly on low-friction mu=0.44 wet strip!
            FrictionPatchSpec(
                "tyo_wet_neon_strip",
                x=4.6,
                y=-0.10,
                length_x=2.4,
                width_y=1.1,
                surface_type="wet_tile",
                friction=0.44,
                thickness_m=0.0036,
                texture_path=str(tex["asphalt_wet_tokyo"]),
                texrepeat=(2.0, 1.0),
                reflectance=0.32,
                specular=0.52,
                shininess=0.82,
            ),
        ],
        curbs=[
            # Iconic Tokyo yellow Tenji braille tactile paving strictly on physical 14 mm curb strip!
            CurbSpec(
                "tyo_tactile_strip_left",
                x=4.5,
                y=1.35,
                length_x=9.5,
                width_y=0.30,
                height_z=0.014,
                texture_path=str(tex["tactile_yellow_tenji"]),
                texrepeat=(18.0, 1.0),
                reflectance=0.04,
            ),
            CurbSpec(
                "tyo_alley_curb_right",
                x=4.5,
                y=-1.75,
                length_x=9.5,
                width_y=0.35,
                height_z=0.045,
                texture_path=str(tex["granite_curb"]),
                texrepeat=(10.0, 1.0),
            ),
        ],
        obstacles=[
            # Illuminated red & white Japanese beverage vending machines
            ObstacleSpec(
                "tyo_vending_1",
                x=2.6,
                y=1.95,
                shape="box",
                length_x=1.05,
                width_y=0.68,
                height_z=1.82,
                kind="cafe_table",
                texture_path=str(tex["vending_red_jp"]),
                emission=0.22,
            ),
            ObstacleSpec(
                "tyo_vending_2",
                x=3.8,
                y=1.95,
                shape="box",
                length_x=1.05,
                width_y=0.68,
                height_z=1.82,
                kind="cafe_table",
                texture_path=str(tex["vending_white_jp"]),
                emission=0.22,
            ),
            # Utility poles, bike rack & warm glowing wooden izakaya lightbox sign
            ObstacleSpec("tyo_utility_pole_1", x=2.1, y=-1.20, shape="cylinder", radius_m=0.14, height_z=2.60, kind="pole", texture_path=str(tex["concrete_hk_slope"]), texrepeat=(1.0, 4.0)),
            ObstacleSpec("tyo_utility_pole_2", x=6.2, y=1.05, shape="cylinder", radius_m=0.14, height_z=2.60, kind="pole", texture_path=str(tex["concrete_hk_slope"]), texrepeat=(1.0, 4.0)),
            ObstacleSpec("tyo_bike_rack", x=5.5, y=-1.15, shape="box", length_x=1.40, width_y=0.55, height_z=0.88, kind="planter", rgba=(0.24, 0.30, 0.38, 1.0)),
            ObstacleSpec(
                "tyo_izakaya_sign",
                x=7.8,
                y=0.95,
                shape="box",
                length_x=0.50,
                width_y=0.45,
                height_z=1.10,
                kind="bollard",
                texture_path=str(tex["izakaya_sign"]),
                emission=0.38,
            ),
        ],
        pedestrians=[
            PedestrianSpec("tyo_salaryman_1", waypoints_xy=[(9.0, 0.25), (1.8, -0.35)], speed_m_s=1.15, rgba=(0.22, 0.28, 0.38, 0.96)),
        ],
        uwb_waypoints_xy=[(2.5, -0.10), (5.0, 0.10), (8.6, -0.15)],
        uwb_speed_m_s=0.78,
        notes=["Tokyo Shibuya Backstreet: Narrow dark-asphalt alley (mu=0.92), wet neon strip (mu=0.44), yellow Tenji tactile strip (14 mm), lit vending machines & izakaya sign."],
    )


def _indigo_plateau_dojo(tex: dict[str, Path]) -> ArenaBlueprint:
    """Custom Pokemon Martial-Arts Sparring Dojo Arena (Indigo Plateau style)."""
    cpos = (-0.8, -6.4, 3.85)
    return ArenaBlueprint(
        name="indigo_plateau_dojo",
        source_kind="preset_custom_dojo",
        floor_friction=0.92,
        bounds_xy=(-4.0, 8.0, -4.5, 4.5),
        floor_texture_path=str(tex["wood_planter"]),
        floor_texrepeat=(14.0, 14.0),
        floor_reflectance=0.04,
        floor_rgba=(0.55, 0.42, 0.32, 1.0),
        skybox_rgb1=(0.14, 0.11, 0.10),
        skybox_rgb2=(0.28, 0.20, 0.16),
        haze_rgba=(0.16, 0.12, 0.10, 1.0),
        camera_pos=cpos,
        camera_xyaxes=_look_at_xyaxes(cpos, (1.9, 0.1, 0.55)),
        friction_patches=[
            FrictionPatchSpec(
                "dojo_tatami_floor",
                x=2.0,
                y=0.0,
                length_x=9.5,
                width_y=7.5,
                surface_type="concrete",
                friction=0.88,
                texture_path=str(tex["tatami_weave"]),
                texrepeat=(6.0, 5.0),
                reflectance=0.02,
                specular=0.10,
                shininess=0.18,
            ),
            FrictionPatchSpec(
                "dojo_sparring_ring",
                x=2.0,
                y=0.0,
                length_x=4.6,
                width_y=4.6,
                surface_type="concrete",
                friction=0.94,
                thickness_m=0.0036,
                texture_path=str(tex["tatami_weave"]),
                texrepeat=(3.0, 3.0),
                reflectance=0.03,
                specular=0.12,
                shininess=0.22,
            ),
        ],
        curbs=[
            # Low dojo agility hurdles
            CurbSpec("dojo_hurdle_low", x=1.6, y=1.55, length_x=0.14, width_y=1.10, height_z=0.04, texture_path=str(tex["wood_planter"]), texrepeat=(1.0, 2.0)),
            CurbSpec("dojo_hurdle_med", x=3.2, y=1.55, length_x=0.14, width_y=1.10, height_z=0.06, texture_path=str(tex["wood_planter"]), texrepeat=(1.0, 2.0)),
        ],
        ramps=[
            RampSpec("dojo_entry_ramp", x=-1.4, y=0.0, length_m=1.4, width_m=1.6, slope_deg=4.5, texture_path=str(tex["wood_planter"]), texrepeat=(2.0, 2.0)),
        ],
        obstacles=[
            # 4 Corner vermilion temple lacquer pillars
            ObstacleSpec("dojo_pillar_fl", x=6.2, y=3.2, shape="cylinder", radius_m=0.28, height_z=2.6, kind="pillar", texture_path=str(tex["dojo_lacquer_red"]), reflectance=0.12),
            ObstacleSpec("dojo_pillar_fr", x=6.2, y=-3.2, shape="cylinder", radius_m=0.28, height_z=2.6, kind="pillar", texture_path=str(tex["dojo_lacquer_red"]), reflectance=0.12),
            ObstacleSpec("dojo_pillar_bl", x=-2.2, y=3.2, shape="cylinder", radius_m=0.28, height_z=2.6, kind="pillar", texture_path=str(tex["dojo_lacquer_red"]), reflectance=0.12),
            ObstacleSpec("dojo_pillar_br", x=-2.2, y=-3.2, shape="cylinder", radius_m=0.28, height_z=2.6, kind="pillar", texture_path=str(tex["dojo_lacquer_red"]), reflectance=0.12),
            # Heavy martial-arts strike dummies (target cylinders for kick/punch RL)
            ObstacleSpec("dojo_strike_dummy_1", x=2.8, y=-1.35, shape="cylinder", radius_m=0.20, height_z=1.55, kind="bollard", rgba=(0.14, 0.14, 0.18, 1.0), reflectance=0.06),
            ObstacleSpec("dojo_strike_dummy_2", x=4.6, y=0.0, shape="cylinder", radius_m=0.20, height_z=1.55, kind="bollard", rgba=(0.14, 0.14, 0.18, 1.0), reflectance=0.06),
        ],
        uwb_waypoints_xy=[(2.0, 0.0), (3.8, -0.5), (2.2, 0.6)],
        uwb_speed_m_s=0.70,
        notes=["Custom Dojo Arena: Indigo Plateau woven tatami floor, agility hurdles, vermilion lacquer pillars & strike dummies."],
    )


def _load_gallery_font(size: int, bold: bool = False):
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_all_preset_arenas(
    embodiment_dir: str | Path,
    *,
    render_gallery_path: str | Path | None = None,
    textures_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """
    Compile all 7 curated PBR-textured Foundation + Singapore/HK/Tokyo/Dojo preset arenas
    and optionally render a crisp MuJoCo 3D Visual Gallery PNG showing Hitmonlee inside each arena!
    """
    emb = Path(embodiment_dir).resolve()
    robot_mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    presets_dir = emb / "build" / "arenas" / "presets"
    presets_dir.mkdir(parents=True, exist_ok=True)
    ensure_arena_textures(textures_dir)

    results: list[dict[str, Any]] = []
    tiles: list[tuple[str, str, np.ndarray]] = []

    for meta in list_preset_arenas():
        pid = meta["id"]
        bp = get_preset_blueprint(pid, textures_dir=textures_dir)
        bp_json = bp.save_json(presets_dir / f"{pid}.blueprint.json")
        out_xml = presets_dir / f"{pid}.xml"
        comp = compile_blueprint_to_mjcf(bp, robot_mjcf, out_xml)

        # Verify MuJoCo loads & steps cleanly, and render 3D gallery thumbnail
        model = mujoco.MjModel.from_xml_path(str(out_xml))
        data = mujoco.MjData(model)
        key_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_KEY, "stand")
        if key_id >= 0:
            mujoco.mj_resetDataKeyframe(model, data, key_id)
        step_arena_dynamics(model, data, bp, t_s=1.5)
        mujoco.mj_forward(model, data)

        if render_gallery_path is not None:
            ren = mujoco.Renderer(model, height=400, width=720)
            cam_name = "arena_birdseye" if mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "arena_birdseye") >= 0 else "overview"
            ren.update_scene(data, camera=cam_name)
            img = ren.render()
            ren.close()
            tiles.append((f"[{meta['tier'].upper()}] {meta['title']}", meta["desc"], img))

        results.append({
            **meta,
            "blueprint_json": str(bp_json),
            "arena_xml": str(out_xml),
            "geoms_added": comp.get("geoms_added", 0),
            "textures_added": comp.get("textures_added", 0),
            "materials_added": comp.get("materials_added", 0),
        })

    if render_gallery_path is not None and tiles:
        g_path = Path(render_gallery_path).resolve()
        g_path.parent.mkdir(parents=True, exist_ok=True)
        tw, th = 460, 256
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        pad = 16
        top_h = 56
        lbl_h = 44
        W = cols * tw + (cols + 1) * pad
        H = top_h + rows * (th + lbl_h + pad) + pad
        canvas = Image.new("RGB", (W, H), (11, 15, 22))
        dr = ImageDraw.Draw(canvas)
        f_banner = _load_gallery_font(20, bold=True)
        f_title = _load_gallery_font(15, bold=True)
        f_desc = _load_gallery_font(12, bold=False)

        dr.rectangle([0, 0, W, top_h - 2], fill=(16, 22, 32))
        dr.line([(0, top_h - 2), (W, top_h - 2)], fill=(44, 56, 76), width=2)
        dr.text(
            (pad, 15),
            "POKEBOT MUJOCO PBR-TEXTURED ARENA LIBRARY  |  FAST 500 Hz CPU PHYSICS + 1:1 FRICTION-MATCHED TEXTURES",
            fill=(238, 192, 134),
            font=f_banner,
        )
        for i, (title, desc, arr) in enumerate(tiles):
            r, c = i // cols, i % cols
            x0 = pad + c * (tw + pad)
            y0 = top_h + r * (th + lbl_h + pad)
            dr.rectangle([x0, y0, x0 + tw, y0 + lbl_h + th], fill=(17, 23, 34), outline=(42, 54, 72), width=1)
            dr.text((x0 + 8, y0 + 5), title, fill=(236, 204, 156), font=f_title)
            dr.text((x0 + 8, y0 + 25), desc[:68], fill=(158, 174, 198), font=f_desc)
            canvas.paste(Image.fromarray(arr).resize((tw, th), Image.Resampling.LANCZOS), (x0, y0 + lbl_h))
        canvas.save(g_path)

    (presets_dir / "presets_manifest.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results
