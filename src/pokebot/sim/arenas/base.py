"""
Composable 151-Robot MuJoCo Arena Compiler & Native 360-deg LiDAR Raycaster (`mj_ray`).

Injects standardized, seed-reproducible test arenas cleanly around ANY compiled embodiment MJCF XML
without altering the robot's geometry, inertia, or actuators:
  - `flat_track`         : 1 m calibrated distance stripes + center lane guides
  - `wet_tile_curb`      : Low-friction wet-tile slate patch (mu=0.42) + 4 deg test ramp & 2.5 cm sidewalk curb
  - `sidewalk_obstacles` : Seeded urban sidewalk corridor (bollards/planters/pedestrians) + moving UWB target beacon
  - `push_arena`         : Studio balance ring (0.6 m stability circle) for push-disturbance demos
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mujoco
import numpy as np


@dataclass(frozen=True)
class ArenaConfig:
    arena_type: str = "flat_track"
    seed: int = 42
    floor_friction: float = 0.95
    wet_tile_friction: float = 0.42
    n_obstacles: int = 6
    target_init_xy: tuple[float, float] = (3.5, 0.0)


def _rewrite_mesh_paths(root: ET.Element, src_dir: Path, dst_dir: Path) -> None:
    """Keep all relative mesh file references valid even when compiled arena XML lives in a different folder."""
    for mesh_el in root.findall(".//asset/mesh"):
        f_attr = mesh_el.get("file")
        if not f_attr:
            continue
        src_p = (src_dir / f_attr).resolve()
        try:
            rel = src_p.relative_to(dst_dir.resolve())
            mesh_el.set("file", rel.as_posix())
        except ValueError:
            mesh_el.set("file", src_p.as_posix())


def _add_geom(parent: ET.Element, **attrs: str) -> ET.Element:
    el = ET.SubElement(parent, "geom")
    for k, v in attrs.items():
        el.set(k, v)
    return el


def compile_arena_xml(
    robot_mjcf_path: str | Path,
    out_xml_path: str | Path,
    cfg: ArenaConfig | None = None,
) -> dict[str, Any]:
    """
    Compile a self-contained MuJoCo arena XML wrapping `robot_mjcf_path` with terrain, markings,
    obstacles, and an optional movable UWB companion target beacon (`uwb_target_beacon`).
    """
    cfg = cfg or ArenaConfig()
    src = Path(robot_mjcf_path).resolve()
    dst = Path(out_xml_path).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    tree = ET.parse(src)
    root = tree.getroot()
    _rewrite_mesh_paths(root, src.parent, dst.parent)

    worldbody = root.find("worldbody")
    if worldbody is None:
        raise ValueError(f"MJCF missing <worldbody>: {src}")

    # Update base floor friction if customized
    floor_el = worldbody.find("geom[@name='floor']")
    if floor_el is not None:
        floor_el.set("friction", f"{cfg.floor_friction:.3f} 0.01 0.002")

    rng = np.random.default_rng(cfg.seed)
    obstacles_meta: list[dict[str, Any]] = []

    if cfg.arena_type in ("flat_track", "wet_tile_curb", "sidewalk_obstacles"):
        # Crisp 1-meter visual distance stripes along +X walking track (non-colliding decals at Z=0.001)
        for xm in range(0, 9):
            rgba = "0.95 0.58 0.16 0.90" if xm in (0, 5) else "0.24 0.30 0.40 0.72"
            _add_geom(
                worldbody,
                name=f"arena_stripe_{xm}m",
                type="box",
                pos=f"{xm:.2f} 0 0.0008",
                size="0.025 1.60 0.0008",
                rgba=rgba,
                contype="0",
                conaffinity="0",
            )
        # Sidewalk / track boundary rails (visual guide lines at Y = ±1.6 m)
        for sy, tag in ((1.6, "left"), (-1.6, "right")):
            _add_geom(
                worldbody,
                name=f"arena_lane_{tag}",
                type="box",
                pos=f"4.0 {sy:.2f} 0.0008",
                size="4.5 0.022 0.0008",
                rgba="0.88 0.90 0.94 0.85",
                contype="0",
                conaffinity="0",
            )

    if cfg.arena_type == "wet_tile_curb":
        # Real low-friction wet-tile slate patch flush at Z=0.002 m (simulates rainy Singapore/Tokyo pavement!)
        _add_geom(
            worldbody,
            name="arena_wet_tile_patch",
            type="box",
            pos="2.40 0.0 0.0012",
            size="0.85 1.10 0.0012",
            rgba="0.18 0.34 0.48 0.88",
            friction=f"{cfg.wet_tile_friction:.3f} 0.006 0.001",
            priority="1",
            contype="1",
            conaffinity="1",
        )
        # Gentle 4-deg ramp + 2.5 cm sidewalk curb test lane on Y = +1.45 m side lane
        _add_geom(
            worldbody,
            name="arena_test_curb",
            type="box",
            pos="2.20 1.45 0.0125",
            size="0.45 0.55 0.0125",
            rgba="0.52 0.54 0.58 1.0",
            friction="0.90 0.01 0.002",
            contype="1",
            conaffinity="1",
        )
        _add_geom(
            worldbody,
            name="arena_test_ramp",
            type="box",
            pos="3.35 1.45 0.028",
            euler="0 -4.0 0",
            size="0.65 0.55 0.014",
            rgba="0.44 0.48 0.54 1.0",
            friction="0.90 0.01 0.002",
            contype="1",
            conaffinity="1",
        )

    elif cfg.arena_type == "sidewalk_obstacles":
        # Seeded urban obstacles (bollards, planters, pedestrians) strictly clear of spawn [0,0] and finish
        placed: list[tuple[float, float, float]] = []
        for idx in range(cfg.n_obstacles):
            for _ in range(40):
                ox = float(rng.uniform(1.35, 6.40))
                oy = float(rng.uniform(-1.25, 1.25))
                rad = float(rng.uniform(0.14, 0.24))
                # Ensure clear navigable sidewalk gaps (>= 0.85 m center-to-center) and clear spawn corridor
                if abs(ox) < 1.25 and abs(oy) < 0.70:
                    continue
                if all(math.hypot(ox - px, oy - py) >= (rad + pr + 0.72) for px, py, pr in placed):
                    placed.append((ox, oy, rad))
                    h = float(rng.uniform(0.85, 1.45))
                    rgba = "0.28 0.34 0.42 1.0" if idx % 2 == 0 else "0.62 0.38 0.24 1.0"
                    _add_geom(
                        worldbody,
                        name=f"arena_obstacle_{idx:02d}",
                        type="cylinder",
                        pos=f"{ox:.3f} {oy:.3f} {h * 0.5:.3f}",
                        size=f"{rad:.3f} {h * 0.5:.3f}",
                        rgba=rgba,
                        contype="1",
                        conaffinity="1",
                    )
                    obstacles_meta.append({"name": f"arena_obstacle_{idx:02d}", "x": round(ox, 3), "y": round(oy, 3), "r": round(rad, 3), "h": round(h, 3)})
                    break

        # Visual glowing green UWB companion target beacon (represents owner walking ahead — mocap body so scripts can move it!)
        tb = ET.SubElement(worldbody, "body", name="uwb_target_beacon", mocap="true", pos=f"{cfg.target_init_xy[0]:.3f} {cfg.target_init_xy[1]:.3f} 0.95")
        _add_geom(tb, name="uwb_beacon_sphere", type="sphere", size="0.09", rgba="0.18 0.92 0.48 0.90", contype="0", conaffinity="0")
        _add_geom(tb, name="uwb_beacon_pole", type="cylinder", pos="0 0 -0.475", size="0.018 0.475", rgba="0.18 0.82 0.44 0.45", contype="0", conaffinity="0")

    elif cfg.arena_type == "push_arena":
        # Concentric 0.6 m & 1.2 m stability reference pads on studio floor
        _add_geom(worldbody, name="push_inner_pad", type="cylinder", pos="0 0 0.0008", size="0.55 0.0008", rgba="0.22 0.56 0.86 0.35", contype="0", conaffinity="0")
        _add_geom(worldbody, name="push_outer_pad", type="cylinder", pos="0 0 0.0004", size="1.15 0.0004", rgba="0.86 0.52 0.20 0.25", contype="0", conaffinity="0")

    # Add wide bird's-eye arena camera for multi-obstacle & track telemetry renders
    _add_camera = ET.SubElement(
        worldbody,
        "camera",
        name="arena_birdseye",
        pos="3.2 -4.8 3.6",
        xyaxes="1 0 0 0 0.60 0.80",
    )
    _ = _add_camera

    tree.write(dst, encoding="utf-8", xml_declaration=False)
    return {
        "arena_xml": str(dst),
        "arena_type": cfg.arena_type,
        "seed": cfg.seed,
        "obstacles": obstacles_meta,
        "floor_friction": cfg.floor_friction,
        "wet_tile_friction": cfg.wet_tile_friction if cfg.arena_type == "wet_tile_curb" else None,
    }


def scan_mujoco_lidar_360(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    *,
    body_name: str = "torso",
    n_rays: int = 36,
    max_range_m: float = 6.0,
    z_offset_m: float = 0.05,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Native MuJoCo `mj_ray` 360-degree planar LiDAR scan in robot body frame (excluding robot's own geoms).
    Plugs directly into `pokebot.autonomy.street_follower.StreetFollowerController`!
    Returns `(angles_rad, ranges_m)`.
    """
    bid = model.body(body_name).id
    origin = data.xpos[bid].copy()
    origin[2] += z_offset_m
    R = data.xmat[bid].reshape(3, 3)
    yaw = math.atan2(R[1, 0], R[0, 0])

    # Build geomgroup mask: collide only with world/environment geoms (bodyid == 0)
    angles = np.linspace(-math.pi, math.pi, n_rays, endpoint=False, dtype=np.float64)
    ranges = np.full(n_rays, max_range_m, dtype=np.float64)
    geomid_out = np.zeros(1, dtype=np.int32)

    for i, ang_rel in enumerate(angles):
        ang_w = yaw + float(ang_rel)
        direction = np.array([math.cos(ang_w), math.sin(ang_w), 0.0], dtype=np.float64)
        dist = mujoco.mj_ray(
            model, data, origin, direction,
            None, 1, bid, geomid_out,
        )
        gid = int(geomid_out[0])
        if dist >= 0.0 and dist < max_range_m and gid >= 0 and int(model.geom_bodyid[gid]) == 0:
            # Ignore flat floor plane (type == PLANE)
            if int(model.geom_type[gid]) != int(mujoco.mjtGeom.mjGEOM_PLANE):
                ranges[i] = float(dist)
    return angles, ranges
