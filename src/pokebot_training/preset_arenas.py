"""
Curated Foundation & Real-World City / Custom MuJoCo Arena Presets (`preset_arenas.py`).

Split cleanly into two tiers so RL stays disciplined while demos feel alive:
  Tier 1 — Foundation Training Arenas (pure RL benchmarks, zero distraction):
    1. `foundation_flat_calibration` : Dry flat 1 m calibrated track for speed & clearance RL
    2. `foundation_balance_push_pad` : Open studio balance arena for standing & push recovery
    3. `foundation_terrain_curb_ramp`: Standardized 2.5 cm curb, 4 deg / 6 deg ramps & mu=0.42 wet-tile test

  Tier 2 — Singapore / Hong Kong / Tokyo Street & Custom Demo Arenas:
    4. `singapore_marina_bay_rain`   : Post-monsoon glossy wet-slate promenade, palm planters, waterfront bollards & joggers
    5. `hong_kong_central_midlevels` : Steep 6 deg Mid-Levels slope, MTR exit stairs, tight 1.8 m scaffolding alley & cross-traffic
    6. `tokyo_shibuya_alley`         : Narrow Shibuya backstreet, yellow tactile curb blocks, vending machines, utility poles & rain strips
    7. `indigo_plateau_dojo`         : Custom martial-arts sparring dojo ring with corner pillars, training hurdles & strike dummies
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import mujoco
import numpy as np
from PIL import Image, ImageDraw

from .scan_to_arena import (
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


def get_preset_blueprint(name: str) -> ArenaBlueprint:
    """Return a clean, deterministic `ArenaBlueprint` by preset name."""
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
    return builders[name]()


def list_preset_arenas() -> list[dict[str, str]]:
    return [
        {"id": "foundation_flat_calibration", "tier": "Foundation", "title": "Flat Calibration Track", "desc": "Dry asphalt (mu=0.95) for pure gait & clearance RL"},
        {"id": "foundation_balance_push_pad", "tier": "Foundation", "title": "Balance & Push Pad", "desc": "Studio floor for quiet stand & 40-80 N push recovery"},
        {"id": "foundation_terrain_curb_ramp", "tier": "Foundation", "title": "Curb, Ramp & Wet-Tile Lab", "desc": "2.5 cm curb, 4/6 deg ramps & mu=0.42 wet-tile slip test"},
        {"id": "singapore_marina_bay_rain", "tier": "City Street", "title": "Singapore Marina Bay (Rain)", "desc": "Wet slate puddles, bollards, palm planters & joggers"},
        {"id": "hong_kong_central_midlevels", "tier": "City Street", "title": "Hong Kong Central / Mid-Levels", "desc": "5.5 deg urban slope, MTR stairs, tight alley & crowd"},
        {"id": "tokyo_shibuya_alley", "tier": "City Street", "title": "Tokyo Shibuya Backstreet", "desc": "Yellow tactile strip, vending machines & utility poles"},
        {"id": "indigo_plateau_dojo", "tier": "Custom", "title": "Indigo Plateau Martial Dojo", "desc": "Sparring ring, corner pillars, hurdles & strike dummies"},
    ]


def _foundation_flat_calibration() -> ArenaBlueprint:
    return ArenaBlueprint(
        name="foundation_flat_calibration",
        source_kind="preset_foundation",
        floor_friction=0.95,
        bounds_xy=(-1.5, 10.0, -3.0, 3.0),
        friction_patches=[
            FrictionPatchSpec("calib_lane", x=4.0, y=0.0, length_x=9.0, width_y=2.2, surface_type="concrete", rgba=(0.74, 0.76, 0.80, 0.95)),
        ],
        uwb_waypoints_xy=[(2.5, 0.0), (5.5, 0.0), (8.5, 0.0)],
        uwb_speed_m_s=0.65,
        notes=["Foundation Tier 1: Pure flat gait & velocity tracking benchmark."],
    )


def _foundation_balance_push_pad() -> ArenaBlueprint:
    return ArenaBlueprint(
        name="foundation_balance_push_pad",
        source_kind="preset_foundation",
        floor_friction=0.95,
        bounds_xy=(-3.0, 3.0, -3.0, 3.0),
        friction_patches=[
            FrictionPatchSpec("center_balance_mat", x=0.0, y=0.0, length_x=2.4, width_y=2.4, surface_type="concrete", rgba=(0.24, 0.44, 0.66, 0.45)),
        ],
        notes=["Foundation Tier 1: Quiet standing & external push impulse recovery studio."],
    )


def _foundation_terrain_curb_ramp() -> ArenaBlueprint:
    return ArenaBlueprint(
        name="foundation_terrain_curb_ramp",
        source_kind="preset_foundation",
        floor_friction=0.95,
        bounds_xy=(-1.5, 9.5, -3.0, 3.5),
        friction_patches=[
            FrictionPatchSpec("wet_tile_strip", x=2.3, y=0.0, length_x=1.8, width_y=1.6, surface_type="wet_tile", friction=0.42),
            FrictionPatchSpec("gravel_strip", x=5.0, y=0.0, length_x=1.8, width_y=1.6, surface_type="gravel"),
        ],
        curbs=[
            CurbSpec("curb_25mm", x=2.2, y=1.6, length_x=1.2, width_y=1.1, height_z=0.025),
            CurbSpec("curb_45mm", x=4.4, y=1.6, length_x=1.2, width_y=1.1, height_z=0.045),
        ],
        ramps=[
            RampSpec("ramp_4deg", x=2.4, y=-1.6, length_m=2.0, width_m=1.2, slope_deg=4.0),
            RampSpec("ramp_6deg", x=5.2, y=-1.6, length_m=2.0, width_m=1.2, slope_deg=6.0),
        ],
        uwb_waypoints_xy=[(3.0, 0.0), (6.5, 0.0)],
        notes=["Foundation Tier 1: Controlled friction, curb & slope curriculum."],
    )


def _singapore_marina_bay_rain() -> ArenaBlueprint:
    """Singapore Marina Bay waterfront promenade after tropical rain."""
    return ArenaBlueprint(
        name="singapore_marina_bay_rain",
        source_kind="preset_city_singapore",
        floor_friction=0.88,
        bounds_xy=(-1.5, 11.0, -3.6, 3.6),
        friction_patches=[
            FrictionPatchSpec("sg_promenade_slate", x=4.5, y=0.0, length_x=11.0, width_y=4.8, surface_type="concrete", friction=0.82, rgba=(0.30, 0.34, 0.38, 0.96)),
            FrictionPatchSpec("sg_monsoon_puddle_1", x=2.4, y=-0.35, length_x=2.1, width_y=1.45, surface_type="puddle", friction=0.38),
            FrictionPatchSpec("sg_monsoon_puddle_2", x=6.2, y=0.45, length_x=2.3, width_y=1.55, surface_type="wet_tile", friction=0.42),
            FrictionPatchSpec("sg_grass_verge", x=4.8, y=2.9, length_x=10.5, width_y=1.1, surface_type="grass"),
        ],
        curbs=[
            CurbSpec("sg_waterfront_drain_curb", x=4.8, y=-2.55, length_x=10.5, width_y=0.35, height_z=0.04, rgba=(0.56, 0.58, 0.62, 1.0)),
            CurbSpec("sg_planter_border_curb", x=4.8, y=2.30, length_x=10.5, width_y=0.28, height_z=0.035, rgba=(0.56, 0.58, 0.62, 1.0)),
        ],
        obstacles=[
            # Waterfront stainless safety bollards
            ObstacleSpec("sg_bollard_1", x=1.8, y=-1.95, shape="cylinder", radius_m=0.09, height_z=0.92, kind="bollard", rgba=(0.74, 0.78, 0.82, 1.0)),
            ObstacleSpec("sg_bollard_2", x=4.4, y=-1.95, shape="cylinder", radius_m=0.09, height_z=0.92, kind="bollard", rgba=(0.74, 0.78, 0.82, 1.0)),
            ObstacleSpec("sg_bollard_3", x=7.0, y=-1.95, shape="cylinder", radius_m=0.09, height_z=0.92, kind="bollard", rgba=(0.74, 0.78, 0.82, 1.0)),
            # Tropical palm planter islands
            ObstacleSpec("sg_palm_planter_1", x=3.2, y=1.35, shape="box", length_x=1.25, width_y=0.85, height_z=0.62, kind="planter", rgba=(0.52, 0.44, 0.34, 1.0)),
            ObstacleSpec("sg_palm_trunk_1", x=3.2, y=1.35, shape="cylinder", radius_m=0.16, height_z=2.40, kind="tree", rgba=(0.42, 0.32, 0.22, 1.0)),
            ObstacleSpec("sg_palm_planter_2", x=7.4, y=-0.95, shape="box", length_x=1.25, width_y=0.85, height_z=0.62, kind="planter", rgba=(0.52, 0.44, 0.34, 1.0)),
            ObstacleSpec("sg_palm_trunk_2", x=7.4, y=-0.95, shape="cylinder", radius_m=0.16, height_z=2.40, kind="tree", rgba=(0.42, 0.32, 0.22, 1.0)),
        ],
        pedestrians=[
            PedestrianSpec("sg_jogger_1", waypoints_xy=[(8.5, -0.75), (2.2, -0.75)], speed_m_s=1.45, rgba=(0.20, 0.68, 0.88, 0.96)),
            PedestrianSpec("sg_tourist_2", waypoints_xy=[(5.5, 1.50), (5.5, -1.40)], speed_m_s=0.90, rgba=(0.86, 0.50, 0.28, 0.96)),
        ],
        uwb_waypoints_xy=[(2.5, 0.15), (5.2, -0.15), (8.8, 0.20)],
        uwb_speed_m_s=0.80,
        notes=["Singapore Marina Bay Rain: Post-monsoon wet slate puddles (mu=0.38-0.42), waterfront bollards, palm planters & joggers."],
    )


def _hong_kong_central_midlevels() -> ArenaBlueprint:
    """Hong Kong Central / Mid-Levels sloped walkway with MTR stairs & tight scaffolding alley."""
    return ArenaBlueprint(
        name="hong_kong_central_midlevels",
        source_kind="preset_city_hong_kong",
        floor_friction=0.90,
        bounds_xy=(-1.5, 10.5, -3.2, 3.2),
        friction_patches=[
            FrictionPatchSpec("hk_asphalt_street", x=4.2, y=0.0, length_x=10.5, width_y=4.4, surface_type="asphalt"),
            FrictionPatchSpec("hk_ac_drip_puddle", x=3.6, y=-0.35, length_x=1.2, width_y=0.95, surface_type="wet_tile", friction=0.40),
        ],
        ramps=[
            RampSpec("hk_midlevels_slope", x=2.6, y=0.0, length_m=2.6, width_m=1.8, slope_deg=5.5, rgba=(0.42, 0.44, 0.48, 1.0)),
        ],
        stairs=[
            StaircaseSpec("hk_mtr_exit_steps", start_x=6.2, start_y=1.25, n_steps=3, tread_m=0.32, riser_m=0.10, width_m=1.45),
        ],
        obstacles=[
            # Tight shopfront + bamboo scaffolding alley corridor (cutaway south barrier so birdseye view stays clear)
            ObstacleSpec("hk_shopfront_left", x=4.5, y=2.25, shape="box", length_x=8.5, width_y=0.45, height_z=2.1, kind="wall", rgba=(0.30, 0.34, 0.40, 1.0)),
            ObstacleSpec("hk_scaffolding_curb", x=4.5, y=-2.05, shape="box", length_x=8.5, width_y=0.25, height_z=0.38, kind="wall", rgba=(0.64, 0.52, 0.28, 1.0)),
            ObstacleSpec("hk_bamboo_pole_1", x=1.2, y=-2.05, shape="cylinder", radius_m=0.07, height_z=2.2, kind="pole", rgba=(0.72, 0.60, 0.32, 1.0)),
            ObstacleSpec("hk_bamboo_pole_2", x=4.5, y=-2.05, shape="cylinder", radius_m=0.07, height_z=2.2, kind="pole", rgba=(0.72, 0.60, 0.32, 1.0)),
            ObstacleSpec("hk_bamboo_pole_3", x=7.8, y=-2.05, shape="cylinder", radius_m=0.07, height_z=2.2, kind="pole", rgba=(0.72, 0.60, 0.32, 1.0)),
            ObstacleSpec("hk_tram_bollard_1", x=1.7, y=1.15, shape="cylinder", radius_m=0.12, height_z=0.98, kind="bollard", rgba=(0.82, 0.72, 0.22, 1.0)),
            ObstacleSpec("hk_signpost_2", x=4.9, y=-0.95, shape="cylinder", radius_m=0.11, height_z=1.95, kind="pole"),
            ObstacleSpec("hk_newsstand", x=6.8, y=-1.15, shape="box", length_x=1.15, width_y=0.68, height_z=1.35, kind="cafe_table", rgba=(0.24, 0.46, 0.38, 1.0)),
        ],
        pedestrians=[
            PedestrianSpec("hk_commuter_1", waypoints_xy=[(8.2, 0.45), (1.8, 0.45)], speed_m_s=1.25, rgba=(0.82, 0.34, 0.30, 0.96)),
            PedestrianSpec("hk_commuter_2", waypoints_xy=[(4.2, -1.2), (4.2, 1.2)], speed_m_s=1.05, rgba=(0.32, 0.62, 0.88, 0.96)),
        ],
        uwb_waypoints_xy=[(2.4, 0.0), (5.2, 0.15), (8.2, -0.10)],
        uwb_speed_m_s=0.75,
        notes=["Hong Kong Central / Mid-Levels: 5.5 deg urban slope, 3-step MTR stairs, tight shopfront/scaffolding corridor & crowd traffic."],
    )


def _tokyo_shibuya_alley() -> ArenaBlueprint:
    """Tokyo Shibuya / Shinjuku narrow backstreet with yellow tactile blocks, vending machines & poles."""
    return ArenaBlueprint(
        name="tokyo_shibuya_alley",
        source_kind="preset_city_tokyo",
        floor_friction=0.92,
        bounds_xy=(-1.5, 11.0, -3.0, 3.0),
        friction_patches=[
            FrictionPatchSpec("tyo_asphalt", x=4.5, y=0.0, length_x=11.0, width_y=4.2, surface_type="asphalt", rgba=(0.22, 0.24, 0.28, 0.98)),
            FrictionPatchSpec("tyo_wet_neon_strip", x=4.6, y=-0.10, length_x=2.4, width_y=1.1, surface_type="wet_tile", friction=0.44, rgba=(0.24, 0.32, 0.48, 0.88)),
        ],
        curbs=[
            # Iconic Tokyo yellow Tenji tactile braille blocks along sidewalk edge
            CurbSpec("tyo_tactile_strip_left", x=4.5, y=1.35, length_x=9.5, width_y=0.30, height_z=0.014, rgba=(0.94, 0.78, 0.14, 1.0)),
            CurbSpec("tyo_alley_curb_right", x=4.5, y=-1.75, length_x=9.5, width_y=0.35, height_z=0.045, rgba=(0.56, 0.58, 0.60, 1.0)),
        ],
        obstacles=[
            # Vending machines tucked along left shop wall
            ObstacleSpec("tyo_vending_1", x=2.6, y=1.95, shape="box", length_x=1.05, width_y=0.68, height_z=1.82, kind="cafe_table", rgba=(0.84, 0.22, 0.22, 1.0)),
            ObstacleSpec("tyo_vending_2", x=3.8, y=1.95, shape="box", length_x=1.05, width_y=0.68, height_z=1.82, kind="cafe_table", rgba=(0.90, 0.92, 0.96, 1.0)),
            # Narrow overhead-wire utility poles & parked bicycle rack
            ObstacleSpec("tyo_utility_pole_1", x=2.1, y=-1.20, shape="cylinder", radius_m=0.14, height_z=2.60, kind="pole", rgba=(0.46, 0.48, 0.50, 1.0)),
            ObstacleSpec("tyo_utility_pole_2", x=6.2, y=1.05, shape="cylinder", radius_m=0.14, height_z=2.60, kind="pole", rgba=(0.46, 0.48, 0.50, 1.0)),
            ObstacleSpec("tyo_bike_rack", x=5.5, y=-1.15, shape="box", length_x=1.40, width_y=0.55, height_z=0.88, kind="planter", rgba=(0.28, 0.34, 0.42, 1.0)),
            ObstacleSpec("tyo_izakaya_sign", x=7.8, y=0.95, shape="box", length_x=0.50, width_y=0.45, height_z=1.10, kind="bollard", rgba=(0.92, 0.84, 0.64, 1.0)),
        ],
        pedestrians=[
            PedestrianSpec("tyo_salaryman_1", waypoints_xy=[(9.0, 0.25), (1.8, -0.35)], speed_m_s=1.15, rgba=(0.22, 0.28, 0.38, 0.96)),
        ],
        uwb_waypoints_xy=[(2.5, -0.10), (5.0, 0.10), (8.6, -0.15)],
        uwb_speed_m_s=0.78,
        notes=["Tokyo Shibuya Backstreet: Narrow alley, yellow Tenji tactile strip (14 mm), vending machines, utility poles & wet asphalt."],
    )


def _indigo_plateau_dojo() -> ArenaBlueprint:
    """Custom Pokemon Martial-Arts Sparring Dojo Arena (Indigo Plateau style)."""
    return ArenaBlueprint(
        name="indigo_plateau_dojo",
        source_kind="preset_custom_dojo",
        floor_friction=0.92,
        bounds_xy=(-4.0, 8.0, -4.5, 4.5),
        friction_patches=[
            FrictionPatchSpec("dojo_tatami_floor", x=2.0, y=0.0, length_x=9.5, width_y=7.5, surface_type="concrete", friction=0.88, rgba=(0.68, 0.56, 0.38, 0.96)),
            FrictionPatchSpec("dojo_sparring_ring", x=2.0, y=0.0, length_x=4.6, width_y=4.6, surface_type="concrete", friction=0.94, rgba=(0.78, 0.66, 0.44, 0.96)),
        ],
        curbs=[
            # Low dojo agility hurdles & perimeter tatami border
            CurbSpec("dojo_hurdle_low", x=1.6, y=1.55, length_x=0.14, width_y=1.10, height_z=0.04, rgba=(0.42, 0.24, 0.14, 1.0)),
            CurbSpec("dojo_hurdle_med", x=3.2, y=1.55, length_x=0.14, width_y=1.10, height_z=0.06, rgba=(0.42, 0.24, 0.14, 1.0)),
        ],
        ramps=[
            RampSpec("dojo_entry_ramp", x=-1.4, y=0.0, length_m=1.4, width_m=1.6, slope_deg=4.5, rgba=(0.50, 0.36, 0.22, 1.0)),
        ],
        obstacles=[
            # 4 Corner temple pillars
            ObstacleSpec("dojo_pillar_fl", x=6.2, y=3.2, shape="cylinder", radius_m=0.28, height_z=2.6, kind="pillar", rgba=(0.64, 0.18, 0.16, 1.0)),
            ObstacleSpec("dojo_pillar_fr", x=6.2, y=-3.2, shape="cylinder", radius_m=0.28, height_z=2.6, kind="pillar", rgba=(0.64, 0.18, 0.16, 1.0)),
            ObstacleSpec("dojo_pillar_bl", x=-2.2, y=3.2, shape="cylinder", radius_m=0.28, height_z=2.6, kind="pillar", rgba=(0.64, 0.18, 0.16, 1.0)),
            ObstacleSpec("dojo_pillar_br", x=-2.2, y=-3.2, shape="cylinder", radius_m=0.28, height_z=2.6, kind="pillar", rgba=(0.64, 0.18, 0.16, 1.0)),
            # Heavy martial-arts strike dummies (target cylinders for future kick/punch RL!)
            ObstacleSpec("dojo_strike_dummy_1", x=2.8, y=-1.35, shape="cylinder", radius_m=0.20, height_z=1.55, kind="bollard", rgba=(0.18, 0.18, 0.22, 1.0)),
            ObstacleSpec("dojo_strike_dummy_2", x=4.6, y=0.0, shape="cylinder", radius_m=0.20, height_z=1.55, kind="bollard", rgba=(0.18, 0.18, 0.22, 1.0)),
        ],
        uwb_waypoints_xy=[(2.0, 0.0), (3.8, -0.5), (2.2, 0.6)],
        uwb_speed_m_s=0.70,
        notes=["Custom Dojo Arena: Indigo Plateau martial sparring floor, agility hurdles, red corner pillars & strike dummies."],
    )


def build_all_preset_arenas(
    embodiment_dir: str | Path,
    *,
    render_gallery_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """
    Compile all 7 curated Foundation + Singapore/HK/Tokyo/Dojo preset arenas for an embodiment
    and optionally render a crisp MuJoCo 3D Visual Gallery PNG showing Hitmonlee inside each arena!
    """
    emb = Path(embodiment_dir).resolve()
    robot_mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    presets_dir = emb / "build" / "arenas" / "presets"
    presets_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    tiles: list[tuple[str, str, np.ndarray]] = []

    for meta in list_preset_arenas():
        pid = meta["id"]
        bp = get_preset_blueprint(pid)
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
            ren = mujoco.Renderer(model, height=360, width=640)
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
        })

    if render_gallery_path is not None and tiles:
        g_path = Path(render_gallery_path).resolve()
        g_path.parent.mkdir(parents=True, exist_ok=True)
        tw, th = 420, 236
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        pad = 12
        top_h = 48
        lbl_h = 36
        W = cols * tw + (cols + 1) * pad
        H = top_h + rows * (th + lbl_h + pad) + pad
        canvas = Image.new("RGB", (W, H), (14, 18, 26))
        dr = ImageDraw.Draw(canvas)
        dr.text((pad, 14), "POKEBOT MUJOCO ARENA LIBRARY  |  FOUNDATION RL + SINGAPORE / HONG KONG / TOKYO / DOJO PRESETS", fill=(235, 186, 132))
        for i, (title, desc, arr) in enumerate(tiles):
            r, c = i // cols, i % cols
            x0 = pad + c * (tw + pad)
            y0 = top_h + r * (th + lbl_h + pad)
            dr.text((x0 + 2, y0 + 2), title, fill=(232, 198, 152))
            dr.text((x0 + 2, y0 + 18), desc[:66], fill=(162, 178, 200))
            canvas.paste(Image.fromarray(arr).resize((tw, th), Image.LANCZOS), (x0, y0 + lbl_h))
        canvas.save(g_path)

    (presets_dir / "presets_manifest.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results
