"""
Custom Arena & Scan-to-Arena Framework (`scan_to_arena.py`).

Converts declarative blueprints and real-world street inputs into ready-to-simulate MuJoCo arena XMLs
wrapping ANY 151-robot embodiment MJCF without altering the robot's geometry, inertia, or actuators:

  - Path 1: Declarative `ArenaBlueprint` (JSON/dict/dataclass) -> MuJoCo MJCF XML
            (curbs, multi-step stairs, sloped ramps, friction patches, static obstacles,
             moving `mocap` pedestrians with waypoint trajectories, UWB target waypoint paths,
             and optional `<hfield>` elevation maps)
  - Path 2: 2D Schematic / Floorplan / Top-Down Map PNG (`schematic_image_to_arena`)
            -> dark/wall obstacles (OBBs & cylinders), blue/cyan wet-tile patches (`mu=0.40`),
               green start + UWB waypoint markers -> Blueprint JSON + MJCF XML + 2-panel verification PNG
  - Path 3: 3D Street Scan `.ply`/`.obj`/`.stl`/`.glb` (`scan_3d_to_arena`)
            -> RANSAC + SVD ground-plane leveling (`Z=0` sidewalk), low terrain (`0 < Z <= 0.18 m`)
               exported as a 16-bit MuJoCo `<hfield>` PNG, tall structures (`Z > 0.20 m`) clustered
               into non-overlapping cylinder/box geoms -> Blueprint JSON + MJCF XML + preview PNG
  - Path 4: Real Street Photo Layout Proxy (`street_photo_to_arena`)
            -> lower-half perspective sidewalk corridor width, dark vertical pole columns,
               wet specular reflection fraction -> parametric Singapore/HK/Tokyo sidewalk arena
               with explicit monocular depth limitation notes & optional Depth-Anything/Metric3D hook.
"""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import mujoco
import numpy as np
import trimesh
from PIL import Image
from scipy import ndimage
from skimage import measure


# ---------------------------------------------------------------------------
# Surface Friction & Appearance Presets
# ---------------------------------------------------------------------------

SURFACE_PRESETS: dict[str, dict[str, Any]] = {
    "wet_tile": {
        "friction": 0.40,
        "torsional": 0.005,
        "rolling": 0.001,
        "rgba": (0.16, 0.44, 0.64, 0.86),
    },
    "puddle": {
        "friction": 0.36,
        "torsional": 0.004,
        "rolling": 0.001,
        "rgba": (0.12, 0.50, 0.76, 0.84),
    },
    "grass": {
        "friction": 0.74,
        "torsional": 0.015,
        "rolling": 0.004,
        "rgba": (0.24, 0.52, 0.26, 0.92),
    },
    "gravel": {
        "friction": 0.68,
        "torsional": 0.012,
        "rolling": 0.005,
        "rgba": (0.56, 0.53, 0.48, 0.94),
    },
    "ice": {
        "friction": 0.18,
        "torsional": 0.002,
        "rolling": 0.0005,
        "rgba": (0.72, 0.86, 0.96, 0.88),
    },
    "asphalt": {
        "friction": 0.95,
        "torsional": 0.010,
        "rolling": 0.002,
        "rgba": (0.28, 0.30, 0.34, 0.96),
    },
    "concrete": {
        "friction": 0.92,
        "torsional": 0.010,
        "rolling": 0.002,
        "rgba": (0.62, 0.64, 0.66, 0.96),
    },
}

OBSTACLE_COLORS: dict[str, tuple[float, float, float, float]] = {
    "bollard": (0.26, 0.32, 0.40, 1.0),
    "pole": (0.30, 0.35, 0.42, 1.0),
    "planter": (0.56, 0.38, 0.24, 1.0),
    "cafe_table": (0.64, 0.48, 0.32, 1.0),
    "pillar": (0.46, 0.48, 0.52, 1.0),
    "wall": (0.34, 0.37, 0.42, 1.0),
    "tree": (0.36, 0.28, 0.20, 1.0),
}


# ---------------------------------------------------------------------------
# Path 1: Declarative Arena Blueprint Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class CurbSpec:
    name: str
    x: float
    y: float
    length_x: float
    width_y: float
    height_z: float = 0.03
    yaw_deg: float = 0.0
    friction: float = 0.90
    rgba: tuple[float, float, float, float] = (0.54, 0.56, 0.60, 1.0)
    texture_path: str | None = None
    texrepeat: tuple[float, float] = (1.0, 1.0)
    reflectance: float = 0.0
    specular: float = 0.22
    shininess: float = 0.30
    emission: float = 0.0


@dataclass
class StaircaseSpec:
    name: str
    start_x: float
    start_y: float
    n_steps: int = 4
    tread_m: float = 0.30
    riser_m: float = 0.12
    width_m: float = 1.40
    yaw_deg: float = 0.0
    friction: float = 0.92
    rgba: tuple[float, float, float, float] = (0.50, 0.53, 0.58, 1.0)
    texture_path: str | None = None
    texrepeat: tuple[float, float] = (1.0, 1.0)
    reflectance: float = 0.0


@dataclass
class RampSpec:
    name: str
    x: float
    y: float
    length_m: float
    width_m: float
    slope_deg: float = 5.0
    thickness_m: float = 0.03
    base_z: float = 0.0
    yaw_deg: float = 0.0
    friction: float = 0.90
    rgba: tuple[float, float, float, float] = (0.44, 0.48, 0.54, 1.0)
    texture_path: str | None = None
    texrepeat: tuple[float, float] = (1.0, 1.0)
    reflectance: float = 0.0


@dataclass
class FrictionPatchSpec:
    name: str
    x: float
    y: float
    length_x: float
    width_y: float
    surface_type: str = "wet_tile"
    friction: float | None = None
    torsional_friction: float | None = None
    rolling_friction: float | None = None
    yaw_deg: float = 0.0
    thickness_m: float = 0.0024
    rgba: tuple[float, float, float, float] | None = None
    texture_path: str | None = None
    texrepeat: tuple[float, float] = (1.0, 1.0)
    reflectance: float = 0.0
    specular: float = 0.25
    shininess: float = 0.35

    def resolved_friction(self) -> tuple[float, float, float]:
        preset = SURFACE_PRESETS.get(self.surface_type, SURFACE_PRESETS["wet_tile"])
        return (
            float(preset["friction"] if self.friction is None else self.friction),
            float(preset["torsional"] if self.torsional_friction is None else self.torsional_friction),
            float(preset["rolling"] if self.rolling_friction is None else self.rolling_friction),
        )

    def resolved_rgba(self) -> tuple[float, float, float, float]:
        if self.rgba is not None:
            return tuple(float(v) for v in self.rgba)  # type: ignore[return-value]
        preset = SURFACE_PRESETS.get(self.surface_type, SURFACE_PRESETS["wet_tile"])
        return tuple(float(v) for v in preset["rgba"])  # type: ignore[return-value]


@dataclass
class ObstacleSpec:
    name: str
    x: float
    y: float
    shape: str = "cylinder"  # "cylinder" or "box"
    radius_m: float = 0.18
    length_x: float = 0.50
    width_y: float = 0.50
    height_z: float = 1.15
    yaw_deg: float = 0.0
    kind: str = "bollard"
    rgba: tuple[float, float, float, float] | None = None
    texture_path: str | None = None
    texrepeat: tuple[float, float] = (1.0, 1.0)
    reflectance: float = 0.0
    specular: float = 0.26
    shininess: float = 0.35
    emission: float = 0.0
    collidable: bool = True
    z_offset_m: float = 0.0
    pitch_deg: float = 0.0

    def resolved_rgba(self) -> tuple[float, float, float, float]:
        if self.rgba is not None:
            return tuple(float(v) for v in self.rgba)  # type: ignore[return-value]
        return OBSTACLE_COLORS.get(self.kind, (0.34, 0.38, 0.44, 1.0))


@dataclass
class PedestrianSpec:
    name: str
    waypoints_xy: list[tuple[float, float]]
    speed_m_s: float = 1.10
    radius_m: float = 0.22
    height_m: float = 1.68
    loop: bool = True
    ping_pong: bool = True
    rgba: tuple[float, float, float, float] = (0.84, 0.44, 0.26, 0.96)


@dataclass
class HeightfieldSpec:
    name: str
    png_path: str
    extent_x_m: float
    extent_y_m: float
    max_height_m: float
    base_depth_m: float = 0.05
    center_x_m: float = 0.0
    center_y_m: float = 0.0
    friction: float = 0.90
    rgba: tuple[float, float, float, float] = (0.58, 0.60, 0.63, 1.0)
    texture_path: str | None = None
    texrepeat: tuple[float, float] = (1.0, 1.0)
    reflectance: float = 0.0
    visual_alpha: float = 1.0


@dataclass
class ArenaBlueprint:
    name: str = "custom_arena"
    source_kind: str = "declarative"
    floor_friction: float = 0.95
    spawn_xy: tuple[float, float] = (0.0, 0.0)
    spawn_yaw_deg: float = 0.0
    bounds_xy: tuple[float, float, float, float] = (-2.0, 10.0, -4.0, 4.0)
    curbs: list[CurbSpec] = field(default_factory=list)
    stairs: list[StaircaseSpec] = field(default_factory=list)
    ramps: list[RampSpec] = field(default_factory=list)
    friction_patches: list[FrictionPatchSpec] = field(default_factory=list)
    obstacles: list[ObstacleSpec] = field(default_factory=list)
    pedestrians: list[PedestrianSpec] = field(default_factory=list)
    uwb_waypoints_xy: list[tuple[float, float]] = field(default_factory=list)
    uwb_speed_m_s: float = 0.85
    heightfield: HeightfieldSpec | None = None
    notes: list[str] = field(default_factory=list)
    # Optional photorealistic / PBR visual styling & projected scan/photo assets
    floor_texture_path: str | None = None
    floor_texrepeat: tuple[float, float] = (16.0, 16.0)
    floor_reflectance: float = 0.03
    floor_rgba: tuple[float, float, float, float] | None = None
    skybox_rgb1: tuple[float, float, float] | None = None
    skybox_rgb2: tuple[float, float, float] | None = None
    haze_rgba: tuple[float, float, float, float] | None = None
    camera_pos: tuple[float, float, float] | None = None
    camera_xyaxes: tuple[float, float, float, float, float, float] | None = None
    visual_mesh_path: str | None = None
    visual_mesh_texture_path: str | None = None
    ground_texture_path: str | None = None
    ground_texture_bounds_xy: tuple[float, float, float, float] | None = None
    backdrop_image_path: str | None = None
    backdrop_pos: tuple[float, float, float] | None = None
    backdrop_size_wh: tuple[float, float] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def save_json(self, path: str | Path) -> Path:
        p = Path(path).resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.to_json(indent=2), encoding="utf-8")
        return p

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> ArenaBlueprint:
        def _t2(v: Any) -> tuple[float, float]:
            return (float(v[0]), float(v[1]))

        def _t3(v: Any) -> tuple[float, float, float]:
            return (float(v[0]), float(v[1]), float(v[2]))

        def _t4(v: Any) -> tuple[float, float, float, float]:
            return (float(v[0]), float(v[1]), float(v[2]), float(v[3]))

        def _t6(v: Any) -> tuple[float, float, float, float, float, float]:
            return (float(v[0]), float(v[1]), float(v[2]), float(v[3]), float(v[4]), float(v[5]))

        def _norm_tex(d: dict[str, Any]) -> dict[str, Any]:
            out = dict(d)
            if "texrepeat" in out and out["texrepeat"] is not None:
                out["texrepeat"] = _t2(out["texrepeat"])
            return out

        curbs = [
            CurbSpec(**_norm_tex({**c, "rgba": _t4(c["rgba"])} if "rgba" in c else c))
            for c in raw.get("curbs", [])
        ]
        stairs = [
            StaircaseSpec(**_norm_tex({**s, "rgba": _t4(s["rgba"])} if "rgba" in s else s))
            for s in raw.get("stairs", [])
        ]
        ramps = [
            RampSpec(**_norm_tex({**r, "rgba": _t4(r["rgba"])} if "rgba" in r else r))
            for r in raw.get("ramps", [])
        ]
        patches = [
            FrictionPatchSpec(
                **_norm_tex({**p, "rgba": _t4(p["rgba"]) if p.get("rgba") is not None else None})
            )
            for p in raw.get("friction_patches", [])
        ]
        obstacles = [
            ObstacleSpec(
                **_norm_tex({**o, "rgba": _t4(o["rgba"]) if o.get("rgba") is not None else None})
            )
            for o in raw.get("obstacles", [])
        ]
        pedestrians = [
            PedestrianSpec(
                **{
                    **p,
                    "waypoints_xy": [_t2(w) for w in p.get("waypoints_xy", [])],
                    "rgba": _t4(p["rgba"]) if "rgba" in p else (0.84, 0.44, 0.26, 0.96),
                }
            )
            for p in raw.get("pedestrians", [])
        ]
        hf_raw = raw.get("heightfield")
        hf = (
            HeightfieldSpec(
                **_norm_tex({**hf_raw, "rgba": _t4(hf_raw["rgba"])} if "rgba" in hf_raw else hf_raw)
            )
            if hf_raw is not None
            else None
        )
        return cls(
            name=str(raw.get("name", "custom_arena")),
            source_kind=str(raw.get("source_kind", "declarative")),
            floor_friction=float(raw.get("floor_friction", 0.95)),
            spawn_xy=_t2(raw.get("spawn_xy", (0.0, 0.0))),
            spawn_yaw_deg=float(raw.get("spawn_yaw_deg", 0.0)),
            bounds_xy=_t4(raw.get("bounds_xy", (-2.0, 10.0, -4.0, 4.0))),
            curbs=curbs,
            stairs=stairs,
            ramps=ramps,
            friction_patches=patches,
            obstacles=obstacles,
            pedestrians=pedestrians,
            uwb_waypoints_xy=[_t2(w) for w in raw.get("uwb_waypoints_xy", [])],
            uwb_speed_m_s=float(raw.get("uwb_speed_m_s", 0.85)),
            heightfield=hf,
            notes=[str(n) for n in raw.get("notes", [])],
            floor_texture_path=raw.get("floor_texture_path"),
            floor_texrepeat=_t2(raw["floor_texrepeat"]) if raw.get("floor_texrepeat") is not None else (16.0, 16.0),
            floor_reflectance=float(raw.get("floor_reflectance", 0.03)),
            floor_rgba=_t4(raw["floor_rgba"]) if raw.get("floor_rgba") is not None else None,
            skybox_rgb1=_t3(raw["skybox_rgb1"]) if raw.get("skybox_rgb1") is not None else None,
            skybox_rgb2=_t3(raw["skybox_rgb2"]) if raw.get("skybox_rgb2") is not None else None,
            haze_rgba=_t4(raw["haze_rgba"]) if raw.get("haze_rgba") is not None else None,
            camera_pos=_t3(raw["camera_pos"]) if raw.get("camera_pos") is not None else None,
            camera_xyaxes=_t6(raw["camera_xyaxes"]) if raw.get("camera_xyaxes") is not None else None,
            visual_mesh_path=raw.get("visual_mesh_path"),
            visual_mesh_texture_path=raw.get("visual_mesh_texture_path"),
            ground_texture_path=raw.get("ground_texture_path"),
            ground_texture_bounds_xy=_t4(raw["ground_texture_bounds_xy"]) if raw.get("ground_texture_bounds_xy") is not None else None,
            backdrop_image_path=raw.get("backdrop_image_path"),
            backdrop_pos=_t3(raw["backdrop_pos"]) if raw.get("backdrop_pos") is not None else None,
            backdrop_size_wh=_t2(raw["backdrop_size_wh"]) if raw.get("backdrop_size_wh") is not None else None,
        )

    @classmethod
    def load_json(cls, path: str | Path) -> ArenaBlueprint:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(raw)


# ---------------------------------------------------------------------------
# Geometry, Quaternion & XML Helpers
# ---------------------------------------------------------------------------

def _fmt_rgba(rgba: tuple[float, float, float, float]) -> str:
    return f"{rgba[0]:.3f} {rgba[1]:.3f} {rgba[2]:.3f} {rgba[3]:.3f}"


def _quat_from_yaw_pitch(yaw_deg: float = 0.0, pitch_deg: float = 0.0) -> str:
    """
    Quaternion `w x y z` for `R = Rz(yaw) @ Ry(pitch)`.
    Using quaternions makes compiled arena XML 100% invariant to `<compiler angle="radian|degree"/>`.
    """
    hy = 0.5 * math.radians(yaw_deg)
    hp = 0.5 * math.radians(pitch_deg)
    cy, sy = math.cos(hy), math.sin(hy)
    cp, sp = math.cos(hp), math.sin(hp)
    # q = qz(yaw) * qy(pitch)
    w = cy * cp
    x = -sy * sp
    y = cy * sp
    z = sy * cp
    return f"{w:.6f} {x:.6f} {y:.6f} {z:.6f}"


def _add_el(parent: ET.Element, tag: str, **attrs: str) -> ET.Element:
    el = ET.SubElement(parent, tag)
    for k, v in attrs.items():
        el.set(k, v)
    return el


def _rewrite_asset_paths(root: ET.Element, src_dir: Path, dst_dir: Path) -> None:
    """Keep all relative mesh/texture/hfield file paths valid when writing XML to a different folder."""
    compiler = root.find("compiler")
    meshdir = compiler.get("meshdir") if compiler is not None else None
    texturedir = compiler.get("texturedir") if compiler is not None else None
    assetdir = compiler.get("assetdir") if compiler is not None else None

    def _resolve_base(sub: str | None) -> Path:
        if sub:
            return (src_dir / sub).resolve()
        if assetdir:
            return (src_dir / assetdir).resolve()
        return src_dir.resolve()

    if compiler is not None:
        # Clear relative directory prefixes after rebasing every asset explicitly so added hfields resolve cleanly
        for attr in ("meshdir", "texturedir", "assetdir"):
            if attr in compiler.attrib:
                del compiler.attrib[attr]

    for tag, sub in (("mesh", meshdir), ("texture", texturedir), ("hfield", assetdir)):
        base = _resolve_base(sub)
        for el in root.findall(f".//asset/{tag}"):
            f_attr = el.get("file")
            if not f_attr:
                continue
            src_p = Path(f_attr)
            if not src_p.is_absolute():
                src_p = (base / src_p).resolve()
            try:
                rel = src_p.relative_to(dst_dir.resolve())
                el.set("file", rel.as_posix())
            except ValueError:
                el.set("file", src_p.as_posix())


def _sample_polyline_trajectory(
    waypoints: list[tuple[float, float]],
    speed_m_s: float,
    t_s: float,
    *,
    loop: bool = True,
    ping_pong: bool = True,
) -> tuple[float, float, float]:
    """Return `(x, y, heading_deg)` along a 2D polyline at time `t_s`."""
    if not waypoints:
        return (0.0, 0.0, 0.0)
    if len(waypoints) == 1 or speed_m_s <= 1e-6:
        return (float(waypoints[0][0]), float(waypoints[0][1]), 0.0)

    pts = list(waypoints)
    if ping_pong and len(pts) >= 2:
        pts = pts + list(reversed(pts[1:-1]))
        if loop:
            pts.append(pts[0])
    elif loop and pts[0] != pts[-1]:
        pts = pts + [pts[0]]

    seg_lens = [
        math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        for i in range(len(pts) - 1)
    ]
    total_len = sum(seg_lens)
    if total_len <= 1e-6:
        return (float(pts[0][0]), float(pts[0][1]), 0.0)

    dist = max(0.0, t_s) * speed_m_s
    if loop:
        dist = dist % total_len
    else:
        dist = min(dist, total_len)

    acc = 0.0
    for i, slen in enumerate(seg_lens):
        if acc + slen >= dist or i == len(seg_lens) - 1:
            frac = 0.0 if slen <= 1e-9 else (dist - acc) / slen
            frac = max(0.0, min(1.0, frac))
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            x = x0 + frac * (x1 - x0)
            y = y0 + frac * (y1 - y0)
            heading = math.degrees(math.atan2(y1 - y0, x1 - x0))
            return (float(x), float(y), float(heading))
        acc += slen
    return (float(pts[-1][0]), float(pts[-1][1]), 0.0)


# ---------------------------------------------------------------------------
# Path 1: Blueprint -> MuJoCo MJCF Compiler & Dynamic Stepper
# ---------------------------------------------------------------------------

def _rel_asset_path(target: str | Path, dst_dir: Path) -> str:
    src_p = Path(target).resolve()
    try:
        return src_p.relative_to(dst_dir.resolve()).as_posix()
    except ValueError:
        return src_p.as_posix()


def compile_blueprint_to_mjcf(
    blueprint: ArenaBlueprint | dict[str, Any] | str | Path,
    robot_mjcf_path: str | Path,
    out_xml_path: str | Path,
    *,
    reposition_robot: bool = False,
) -> dict[str, Any]:
    """
    Compile any `ArenaBlueprint` (or JSON file / dict) into a self-contained MuJoCo XML
    wrapping `robot_mjcf_path` without modifying robot links, joints, inertia, or actuators.
    """
    if isinstance(blueprint, (str, Path)):
        bp = ArenaBlueprint.load_json(blueprint)
    elif isinstance(blueprint, dict):
        bp = ArenaBlueprint.from_dict(blueprint)
    else:
        bp = blueprint

    src = Path(robot_mjcf_path).resolve()
    dst = Path(out_xml_path).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    tree = ET.parse(src)
    root = tree.getroot()
    _rewrite_asset_paths(root, src.parent, dst.parent)

    worldbody = root.find("worldbody")
    if worldbody is None:
        raise ValueError(f"Robot MJCF missing <worldbody>: {src}")

    asset_el = root.find("asset")
    if asset_el is None:
        asset_el = ET.Element("asset")
        root.insert(0, asset_el)

    tex_cache: dict[str, str] = {}
    mat_cache: dict[tuple[Any, ...], str] = {}
    textures_added = 0
    materials_added = 0
    geoms_added = 0

    def _ensure_texture_2d(tex_path: str | Path) -> str:
        nonlocal textures_added
        rel = _rel_asset_path(tex_path, dst.parent)
        if rel not in tex_cache:
            tname = f"arena_tex_{len(tex_cache):03d}"
            _add_el(
                asset_el,
                "texture",
                name=tname,
                type="2d",
                file=rel,
            )
            tex_cache[rel] = tname
            textures_added += 1
        return tex_cache[rel]

    def _ensure_material(
        tex_path: str | Path,
        *,
        texrepeat: tuple[float, float] = (1.0, 1.0),
        texuniform: bool = False,
        reflectance: float = 0.0,
        specular: float = 0.22,
        shininess: float = 0.32,
        emission: float = 0.0,
        rgba: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    ) -> str:
        nonlocal materials_added
        tname = _ensure_texture_2d(tex_path)
        key = (
            tname,
            round(float(texrepeat[0]), 3),
            round(float(texrepeat[1]), 3),
            bool(texuniform),
            round(float(reflectance), 3),
            round(float(specular), 3),
            round(float(shininess), 3),
            round(float(emission), 3),
            tuple(round(float(c), 3) for c in rgba),
        )
        if key not in mat_cache:
            mname = f"arena_mat_{len(mat_cache):03d}"
            _add_el(
                asset_el,
                "material",
                name=mname,
                texture=tname,
                texrepeat=f"{texrepeat[0]:.3f} {texrepeat[1]:.3f}",
                texuniform="true" if texuniform else "false",
                reflectance=f"{reflectance:.3f}",
                specular=f"{specular:.3f}",
                shininess=f"{shininess:.3f}",
                emission=f"{emission:.3f}",
                rgba=_fmt_rgba(rgba),
            )
            mat_cache[key] = mname
            materials_added += 1
        return mat_cache[key]

    # Optional themed skybox & atmospheric haze (eliminates washed-out white void in city/dojo arenas)
    if bp.skybox_rgb1 is not None and bp.skybox_rgb2 is not None:
        sky_el = asset_el.find("texture[@type='skybox']")
        r1 = f"{bp.skybox_rgb1[0]:.3f} {bp.skybox_rgb1[1]:.3f} {bp.skybox_rgb1[2]:.3f}"
        r2 = f"{bp.skybox_rgb2[0]:.3f} {bp.skybox_rgb2[1]:.3f} {bp.skybox_rgb2[2]:.3f}"
        if sky_el is not None:
            sky_el.set("rgb1", r1)
            sky_el.set("rgb2", r2)
        else:
            _add_el(asset_el, "texture", type="skybox", builtin="gradient", rgb1=r1, rgb2=r2, width="512", height="512")

    if bp.haze_rgba is not None:
        vis_el = root.find("visual")
        if vis_el is None:
            vis_el = ET.Element("visual")
            root.insert(0, vis_el)
        rgba_el = vis_el.find("rgba")
        if rgba_el is None:
            rgba_el = _add_el(vis_el, "rgba")
        rgba_el.set("haze", _fmt_rgba(bp.haze_rgba))

    # Tone down harsh overhead white specular glare on base lights when themed textures are active
    if bp.floor_texture_path is not None or bp.skybox_rgb1 is not None:
        for l_idx, light_el in enumerate(worldbody.findall("light")):
            if l_idx == 0:
                light_el.set("specular", "0.14 0.14 0.14")
                light_el.set("diffuse", "0.78 0.76 0.74")

    # Base floor plane: preserve or create; keep flush at z=0 (or z=-0.002 under heightfield)
    floor_el = worldbody.find("geom[@name='floor']")
    floor_fric = f"{bp.floor_friction:.3f} 0.010 0.002"
    floor_mat_name: str | None = None
    if bp.floor_texture_path is not None and Path(bp.floor_texture_path).exists():
        floor_mat_name = _ensure_material(
            bp.floor_texture_path,
            texrepeat=bp.floor_texrepeat,
            texuniform=True,
            reflectance=bp.floor_reflectance,
            specular=0.14,
            shininess=0.22,
            rgba=bp.floor_rgba or (1.0, 1.0, 1.0, 1.0),
        )

    if floor_el is not None:
        floor_el.set("friction", floor_fric)
        if bp.heightfield is not None:
            floor_el.set("pos", "0 0 -0.002")
        if floor_mat_name is not None:
            floor_el.set("material", floor_mat_name)
            if "rgba" in floor_el.attrib:
                del floor_el.attrib["rgba"]
        elif bp.floor_rgba is not None:
            if "material" in floor_el.attrib:
                del floor_el.attrib["material"]
            floor_el.set("rgba", _fmt_rgba(bp.floor_rgba))
    else:
        fl_attrs: dict[str, str] = {
            "name": "floor",
            "type": "plane",
            "pos": "0 0 -0.002" if bp.heightfield is not None else "0 0 0",
            "size": "30 30 0.1",
            "friction": floor_fric,
        }
        if floor_mat_name is not None:
            fl_attrs["material"] = floor_mat_name
        else:
            fl_attrs["rgba"] = _fmt_rgba(bp.floor_rgba or (0.82, 0.84, 0.87, 1.0))
        _add_el(worldbody, "geom", **fl_attrs)

    # Optionally reposition root freejoint body to blueprint.spawn_xy while preserving standing Z
    if reposition_robot and (abs(bp.spawn_xy[0]) > 1e-6 or abs(bp.spawn_xy[1]) > 1e-6):
        for body in worldbody.findall("body"):
            if body.find("freejoint") is not None or body.find("joint[@type='free']") is not None:
                parts = [float(v) for v in body.get("pos", "0 0 0.7").split()]
                z0 = parts[2] if len(parts) >= 3 else 0.7
                body.set("pos", f"{bp.spawn_xy[0]:.4f} {bp.spawn_xy[1]:.4f} {z0:.4f}")
                if abs(bp.spawn_yaw_deg) > 1e-4:
                    body.set("quat", _quat_from_yaw_pitch(bp.spawn_yaw_deg, 0.0))
                break

    # Optional <hfield> elevation terrain (from 3D street scan or custom heightfield)
    if bp.heightfield is not None:
        hf = bp.heightfield
        hf_rel = _rel_asset_path(hf.png_path, dst.parent)
        rx = max(0.25, 0.5 * hf.extent_x_m)
        ry = max(0.25, 0.5 * hf.extent_y_m)
        z_top = max(1e-3, hf.max_height_m)
        z_base = max(1e-3, hf.base_depth_m)
        _add_el(
            asset_el,
            "hfield",
            name=hf.name,
            file=hf_rel,
            size=f"{rx:.4f} {ry:.4f} {z_top:.4f} {z_base:.4f}",
        )
        hf_attrs: dict[str, str] = {
            "name": f"{hf.name}_geom",
            "type": "hfield",
            "hfield": hf.name,
            "pos": f"{hf.center_x_m:.4f} {hf.center_y_m:.4f} 0.0000",
            "friction": f"{hf.friction:.3f} 0.010 0.002",
            "contype": "1",
            "conaffinity": "1",
        }
        if hf.texture_path is not None and Path(hf.texture_path).exists() and hf.visual_alpha > 0.01:
            hf_attrs["material"] = _ensure_material(
                hf.texture_path,
                texrepeat=hf.texrepeat,
                reflectance=hf.reflectance,
                rgba=(1.0, 1.0, 1.0, hf.visual_alpha),
            )
        else:
            hf_rgba = (hf.rgba[0], hf.rgba[1], hf.rgba[2], hf.rgba[3] * hf.visual_alpha)
            hf_attrs["rgba"] = _fmt_rgba(hf_rgba)
        _add_el(worldbody, "geom", **hf_attrs)
        geoms_added += 1

    # Optional preserved visual mesh + embedded texture from 3D scan (non-colliding visual overlay!)
    if bp.visual_mesh_path is not None and Path(bp.visual_mesh_path).exists():
        mesh_rel = _rel_asset_path(bp.visual_mesh_path, dst.parent)
        _add_el(asset_el, "mesh", name="arena_scan_visual_mesh", file=mesh_rel)
        vm_attrs: dict[str, str] = {
            "name": "arena_scan_visual_geom",
            "type": "mesh",
            "mesh": "arena_scan_visual_mesh",
            "pos": "0 0 0.001",
            "contype": "0",
            "conaffinity": "0",
        }
        if bp.visual_mesh_texture_path is not None and Path(bp.visual_mesh_texture_path).exists():
            vm_attrs["material"] = _ensure_material(
                bp.visual_mesh_texture_path,
                texrepeat=(1.0, 1.0),
                reflectance=0.04,
                specular=0.18,
                shininess=0.28,
            )
        else:
            vm_attrs["rgba"] = "0.72 0.74 0.76 1.0"
        _add_el(worldbody, "geom", **vm_attrs)
        geoms_added += 1

    # Optional perspective-rectified ground texture overlay (from `street_photo_to_arena`)
    if (
        bp.ground_texture_path is not None
        and Path(bp.ground_texture_path).exists()
        and bp.ground_texture_bounds_xy is not None
    ):
        gxmin, gxmax, gymin, gymax = bp.ground_texture_bounds_xy
        gcx = 0.5 * (gxmin + gxmax)
        gcy = 0.5 * (gymin + gymax)
        glx = max(0.2, gxmax - gxmin)
        gwy = max(0.2, gymax - gymin)
        g_mat = _ensure_material(
            bp.ground_texture_path,
            texrepeat=(1.0, 1.0),
            reflectance=0.05,
            specular=0.18,
            shininess=0.25,
        )
        _add_el(
            worldbody,
            "geom",
            name="photo_rectified_ground",
            type="box",
            pos=f"{gcx:.4f} {gcy:.4f} 0.0005",
            size=f"{0.5 * glx:.4f} {0.5 * gwy:.4f} 0.0005",
            material=g_mat,
            contype="0",
            conaffinity="0",
        )
        geoms_added += 1

    # Optional street backdrop image plane (from `street_photo_to_arena`)
    if bp.backdrop_image_path is not None and Path(bp.backdrop_image_path).exists():
        bx, by, bz = bp.backdrop_pos or (bp.bounds_xy[1], 0.0, 2.2)
        bw, bh = bp.backdrop_size_wh or (max(4.0, bp.bounds_xy[3] - bp.bounds_xy[2] + 2.0), 4.4)
        b_mat = _ensure_material(
            bp.backdrop_image_path,
            texrepeat=(1.0, 1.0),
            reflectance=0.0,
            specular=0.04,
            shininess=0.10,
            emission=0.28,
        )
        _add_el(
            worldbody,
            "geom",
            name="photo_street_backdrop",
            type="box",
            pos=f"{bx:.4f} {by:.4f} {bz:.4f}",
            size=f"0.015 {0.5 * bw:.4f} {0.5 * bh:.4f}",
            material=b_mat,
            contype="0",
            conaffinity="0",
        )
        geoms_added += 1

    # Curbs
    for idx, curb in enumerate(bp.curbs):
        hz = max(0.002, 0.5 * curb.height_z)
        attrs: dict[str, str] = {
            "name": curb.name or f"arena_curb_{idx:02d}",
            "type": "box",
            "pos": f"{curb.x:.4f} {curb.y:.4f} {hz:.4f}",
            "quat": _quat_from_yaw_pitch(curb.yaw_deg, 0.0),
            "size": f"{max(0.01, 0.5 * curb.length_x):.4f} {max(0.01, 0.5 * curb.width_y):.4f} {hz:.4f}",
            "friction": f"{curb.friction:.3f} 0.010 0.002",
            "contype": "1",
            "conaffinity": "1",
        }
        if curb.texture_path is not None and Path(curb.texture_path).exists():
            attrs["material"] = _ensure_material(
                curb.texture_path,
                texrepeat=curb.texrepeat,
                reflectance=curb.reflectance,
                specular=curb.specular,
                shininess=curb.shininess,
                emission=curb.emission,
            )
        else:
            attrs["rgba"] = _fmt_rgba(curb.rgba)
        _add_el(worldbody, "geom", **attrs)
        geoms_added += 1

    # Multi-step staircases (solid risers from z=0 to avoid snagging under floating steps)
    stair_step_count = 0
    for s_idx, st in enumerate(bp.stairs):
        yaw_rad = math.radians(st.yaw_deg)
        dx, dy = math.cos(yaw_rad), math.sin(yaw_rad)
        quat = _quat_from_yaw_pitch(st.yaw_deg, 0.0)
        base_name = st.name or f"arena_stairs_{s_idx:02d}"
        st_mat = (
            _ensure_material(st.texture_path, texrepeat=st.texrepeat, reflectance=st.reflectance)
            if (st.texture_path is not None and Path(st.texture_path).exists())
            else None
        )
        for k in range(max(1, int(st.n_steps))):
            step_h = (k + 1) * st.riser_m
            dist = (k + 0.5) * st.tread_m
            cx = st.start_x + dist * dx
            cy = st.start_y + dist * dy
            s_attrs: dict[str, str] = {
                "name": f"{base_name}_step_{k:02d}",
                "type": "box",
                "pos": f"{cx:.4f} {cy:.4f} {0.5 * step_h:.4f}",
                "quat": quat,
                "size": f"{max(0.02, 0.5 * st.tread_m):.4f} {max(0.05, 0.5 * st.width_m):.4f} {0.5 * step_h:.4f}",
                "friction": f"{st.friction:.3f} 0.010 0.002",
                "contype": "1",
                "conaffinity": "1",
            }
            if st_mat is not None:
                s_attrs["material"] = st_mat
            else:
                s_attrs["rgba"] = _fmt_rgba(st.rgba)
            _add_el(worldbody, "geom", **s_attrs)
            stair_step_count += 1
            geoms_added += 1

    # Sloped ramps (positive slope_deg tilts upward along local +X -> pitch = -slope_deg around +Y)
    for r_idx, rp in enumerate(bp.ramps):
        slope_rad = math.radians(abs(rp.slope_deg))
        cz = rp.base_z + 0.5 * rp.length_m * math.sin(slope_rad) + 0.5 * rp.thickness_m * math.cos(slope_rad)
        r_attrs: dict[str, str] = {
            "name": rp.name or f"arena_ramp_{r_idx:02d}",
            "type": "box",
            "pos": f"{rp.x:.4f} {rp.y:.4f} {cz:.4f}",
            "quat": _quat_from_yaw_pitch(rp.yaw_deg, -rp.slope_deg),
            "size": f"{max(0.05, 0.5 * rp.length_m):.4f} {max(0.05, 0.5 * rp.width_m):.4f} {max(0.005, 0.5 * rp.thickness_m):.4f}",
            "friction": f"{rp.friction:.3f} 0.010 0.002",
            "contype": "1",
            "conaffinity": "1",
        }
        if rp.texture_path is not None and Path(rp.texture_path).exists():
            r_attrs["material"] = _ensure_material(rp.texture_path, texrepeat=rp.texrepeat, reflectance=rp.reflectance)
        else:
            r_attrs["rgba"] = _fmt_rgba(rp.rgba)
        _add_el(worldbody, "geom", **r_attrs)
        geoms_added += 1

    # Surface friction patches (wet tiles, puddles, grass, gravel, textured roads)
    for p_idx, fp in enumerate(bp.friction_patches):
        mu_s, mu_t, mu_r = fp.resolved_friction()
        hz = max(0.0008, 0.5 * fp.thickness_m)
        p_attrs: dict[str, str] = {
            "name": fp.name or f"arena_patch_{p_idx:02d}",
            "type": "box",
            "pos": f"{fp.x:.4f} {fp.y:.4f} {hz:.4f}",
            "quat": _quat_from_yaw_pitch(fp.yaw_deg, 0.0),
            "size": f"{max(0.04, 0.5 * fp.length_x):.4f} {max(0.04, 0.5 * fp.width_y):.4f} {hz:.4f}",
            "friction": f"{mu_s:.3f} {mu_t:.4f} {mu_r:.4f}",
            "priority": "1",
            "contype": "1",
            "conaffinity": "1",
        }
        if fp.texture_path is not None and Path(fp.texture_path).exists():
            p_attrs["material"] = _ensure_material(
                fp.texture_path,
                texrepeat=fp.texrepeat,
                reflectance=fp.reflectance,
                specular=fp.specular,
                shininess=fp.shininess,
            )
        else:
            p_attrs["rgba"] = _fmt_rgba(fp.resolved_rgba())
        _add_el(worldbody, "geom", **p_attrs)
        geoms_added += 1

    # Static obstacles & decorative street props (cylinders & oriented boxes)
    for o_idx, ob in enumerate(bp.obstacles):
        hz = max(0.02, 0.5 * ob.height_z)
        oname = ob.name or f"arena_obstacle_{o_idx:02d}"
        c_flag = "1" if ob.collidable else "0"
        o_attrs: dict[str, str] = {
            "name": oname,
            "pos": f"{ob.x:.4f} {ob.y:.4f} {ob.z_offset_m + hz:.4f}",
            "contype": c_flag,
            "conaffinity": c_flag,
        }
        if ob.shape == "cylinder":
            o_attrs["type"] = "cylinder"
            o_attrs["size"] = f"{max(0.015, ob.radius_m):.4f} {hz:.4f}"
            if abs(ob.yaw_deg) > 1e-4 or abs(ob.pitch_deg) > 1e-4:
                o_attrs["quat"] = _quat_from_yaw_pitch(ob.yaw_deg, ob.pitch_deg)
        else:
            o_attrs["type"] = "box"
            o_attrs["quat"] = _quat_from_yaw_pitch(ob.yaw_deg, ob.pitch_deg)
            o_attrs["size"] = f"{max(0.015, 0.5 * ob.length_x):.4f} {max(0.015, 0.5 * ob.width_y):.4f} {hz:.4f}"

        if ob.texture_path is not None and Path(ob.texture_path).exists():
            o_attrs["material"] = _ensure_material(
                ob.texture_path,
                texrepeat=ob.texrepeat,
                reflectance=ob.reflectance,
                specular=ob.specular,
                shininess=ob.shininess,
                emission=ob.emission,
            )
        else:
            o_attrs["rgba"] = _fmt_rgba(ob.resolved_rgba())
        _add_el(worldbody, "geom", **o_attrs)
        geoms_added += 1

    # Dynamic moving pedestrians (`mocap` bodies driven via `step_arena_dynamics`)
    for d_idx, ped in enumerate(bp.pedestrians):
        x0, y0, yaw0 = _sample_polyline_trajectory(
            ped.waypoints_xy, ped.speed_m_s, 0.0, loop=ped.loop, ping_pong=ped.ping_pong
        )
        pname = ped.name or f"arena_pedestrian_{d_idx:02d}"
        torso_h = max(0.40, ped.height_m - 0.30)
        head_r = min(0.14, max(0.09, ped.radius_m * 0.58))
        pbody = _add_el(
            worldbody,
            "body",
            name=pname,
            mocap="true",
            pos=f"{x0:.4f} {y0:.4f} 0.0000",
            quat=_quat_from_yaw_pitch(yaw0, 0.0),
        )
        _add_el(
            pbody,
            "geom",
            name=f"{pname}_torso",
            type="cylinder",
            pos=f"0 0 {0.5 * torso_h:.4f}",
            size=f"{max(0.10, ped.radius_m):.4f} {0.5 * torso_h:.4f}",
            rgba=_fmt_rgba(ped.rgba),
            contype="1",
            conaffinity="1",
        )
        _add_el(
            pbody,
            "geom",
            name=f"{pname}_head",
            type="sphere",
            pos=f"0 0 {torso_h + head_r + 0.02:.4f}",
            size=f"{head_r:.4f}",
            rgba="0.90 0.78 0.68 0.96",
            contype="1",
            conaffinity="1",
        )

    # UWB owner target beacon (`mocap` body) + non-colliding waypoint floor markers
    if bp.uwb_waypoints_xy:
        wx0, wy0 = bp.uwb_waypoints_xy[0]
        tb = _add_el(
            worldbody,
            "body",
            name="uwb_target_beacon",
            mocap="true",
            pos=f"{wx0:.4f} {wy0:.4f} 0.9500",
        )
        _add_el(
            tb,
            "geom",
            name="uwb_beacon_sphere",
            type="sphere",
            size="0.09",
            rgba="0.18 0.92 0.48 0.92",
            contype="0",
            conaffinity="0",
        )
        _add_el(
            tb,
            "geom",
            name="uwb_beacon_pole",
            type="cylinder",
            pos="0 0 -0.475",
            size="0.018 0.475",
            rgba="0.18 0.82 0.44 0.48",
            contype="0",
            conaffinity="0",
        )
        for w_idx, (wx, wy) in enumerate(bp.uwb_waypoints_xy):
            _add_el(
                worldbody,
                "geom",
                name=f"uwb_waypoint_dot_{w_idx:02d}",
                type="cylinder",
                pos=f"{wx:.4f} {wy:.4f} 0.002",
                size="0.08 0.002",
                rgba="0.18 0.90 0.46 0.65",
                contype="0",
                conaffinity="0",
            )

    # Auto-framed bird's-eye camera covering `bounds_xy` (or custom cinematic framing)
    xmin, xmax, ymin, ymax = bp.bounds_xy
    cx = 0.5 * (xmin + xmax)
    cy = 0.5 * (ymin + ymax)
    span = max(xmax - xmin, ymax - ymin, 4.0)
    cam_pos_str = (
        f"{bp.camera_pos[0]:.3f} {bp.camera_pos[1]:.3f} {bp.camera_pos[2]:.3f}"
        if bp.camera_pos is not None
        else f"{cx:.3f} {cy - 0.85 * span:.3f} {0.72 * span:.3f}"
    )
    cam_axes_str = (
        " ".join(f"{v:.4f}" for v in bp.camera_xyaxes)
        if bp.camera_xyaxes is not None
        else "1 0 0 0 0.62 0.78"
    )
    existing_cam = worldbody.find("camera[@name='arena_birdseye']")
    if existing_cam is None:
        _add_el(
            worldbody,
            "camera",
            name="arena_birdseye",
            pos=cam_pos_str,
            xyaxes=cam_axes_str,
        )
    else:
        existing_cam.set("pos", cam_pos_str)
        existing_cam.set("xyaxes", cam_axes_str)

    from pokebot.sim.arenas.pbr_showcase import apply_pbr_showcase_styling

    apply_pbr_showcase_styling(root, tex_dir=dst.parent / "textures_pbr", override_floor_and_sky=False)

    tree.write(dst, encoding="utf-8", xml_declaration=False)
    return {
        "arena_xml": str(dst),
        "blueprint_name": bp.name,
        "source_kind": bp.source_kind,
        "curbs_count": len(bp.curbs),
        "stairs_count": len(bp.stairs),
        "stair_steps_count": stair_step_count,
        "ramps_count": len(bp.ramps),
        "friction_patches_count": len(bp.friction_patches),
        "obstacles_count": len(bp.obstacles),
        "pedestrians_count": len(bp.pedestrians),
        "uwb_waypoints_count": len(bp.uwb_waypoints_xy),
        "has_heightfield": bp.heightfield is not None,
        "textures_added": textures_added,
        "materials_added": materials_added,
        "geoms_added": geoms_added,
        "has_visual_mesh": bp.visual_mesh_path is not None and Path(bp.visual_mesh_path).exists(),
        "has_ground_texture": bp.ground_texture_path is not None and Path(bp.ground_texture_path).exists(),
        "has_backdrop": bp.backdrop_image_path is not None and Path(bp.backdrop_image_path).exists(),
    }


def step_arena_dynamics(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    blueprint: ArenaBlueprint,
    t_s: float,
) -> dict[str, tuple[float, float]]:
    """
    Update all moving `mocap` pedestrians and `uwb_target_beacon` along their blueprint trajectories
    at simulation time `t_s`. Call inside the MuJoCo rollout loop before `mj_step`.
    """
    positions: dict[str, tuple[float, float]] = {}

    for d_idx, ped in enumerate(blueprint.pedestrians):
        pname = ped.name or f"arena_pedestrian_{d_idx:02d}"
        bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, pname)
        if bid < 0:
            continue
        mid = int(model.body_mocapid[bid])
        if mid < 0:
            continue
        x, y, yaw_deg = _sample_polyline_trajectory(
            ped.waypoints_xy, ped.speed_m_s, t_s, loop=ped.loop, ping_pong=ped.ping_pong
        )
        data.mocap_pos[mid] = [x, y, 0.0]
        hy = 0.5 * math.radians(yaw_deg)
        data.mocap_quat[mid] = [math.cos(hy), 0.0, 0.0, math.sin(hy)]
        positions[pname] = (x, y)

    if blueprint.uwb_waypoints_xy:
        bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "uwb_target_beacon")
        if bid >= 0:
            mid = int(model.body_mocapid[bid])
            if mid >= 0:
                tx, ty, _ = _sample_polyline_trajectory(
                    blueprint.uwb_waypoints_xy,
                    blueprint.uwb_speed_m_s,
                    t_s,
                    loop=False,
                    ping_pong=False,
                )
                data.mocap_pos[mid] = [tx, ty, 0.95]
                positions["uwb_target_beacon"] = (tx, ty)

    return positions


# ---------------------------------------------------------------------------
# Shape Fitting Helpers (Shared by Path 2 & Path 3)
# ---------------------------------------------------------------------------

def _fit_pca_obb(points_xy: np.ndarray, pad_m: float = 0.0) -> tuple[float, float, float, float, float]:
    """
    Fit a tight 2D oriented bounding box via PCA on `(N, 2)` world XY points.
    Returns `(cx, cy, length_x, width_y, yaw_deg)` with `length_x >= width_y`.
    """
    pts = np.asarray(points_xy, dtype=np.float64)
    mean = pts.mean(axis=0)
    centered = pts - mean
    if len(pts) >= 3:
        cov = np.cov(centered.T)
        eigvals, eigvecs = np.linalg.eigh(cov)
        order = np.argsort(eigvals)[::-1]
        u0 = eigvecs[:, order[0]]
    else:
        u0 = np.array([1.0, 0.0], dtype=np.float64)
    u0 = u0 / max(np.linalg.norm(u0), 1e-12)
    u1 = np.array([-u0[1], u0[0]], dtype=np.float64)

    p0 = centered @ u0
    p1 = centered @ u1
    min0, max0 = float(p0.min()), float(p0.max())
    min1, max1 = float(p1.min()), float(p1.max())

    length_x = (max0 - min0) + pad_m
    width_y = (max1 - min1) + pad_m
    center = mean + 0.5 * (min0 + max0) * u0 + 0.5 * (min1 + max1) * u1
    yaw_deg = math.degrees(math.atan2(float(u0[1]), float(u0[0])))
    if width_y > length_x:
        length_x, width_y = width_y, length_x
        yaw_deg = ((yaw_deg + 90.0 + 180.0) % 360.0) - 180.0
    return (float(center[0]), float(center[1]), float(length_x), float(width_y), float(yaw_deg))


def _decompose_concave_mask_to_boxes(
    mask: np.ndarray,
    *,
    meters_per_pixel: float,
    origin_col: float,
    origin_row: float,
    min_box_area_px: int = 16,
) -> list[tuple[float, float, float, float, float]]:
    """
    Decompose a concave/L-shaped binary mask into non-blocking axis-aligned horizontal run rectangles
    so corridor walls never collapse into a giant solid box blocking the street.
    Returns list of `(cx, cy, length_x, width_y, yaw_deg=0.0)`.
    """
    rows, cols = mask.shape
    # Merge consecutive identical row spans into clean rectangles
    active: dict[tuple[int, int], int] = {}
    rects: list[tuple[int, int, int, int]] = []  # (r0, r1_excl, c0, c1_excl)

    for r in range(rows):
        row_arr = mask[r]
        spans: list[tuple[int, int]] = []
        c = 0
        while c < cols:
            if row_arr[c]:
                c0 = c
                while c < cols and row_arr[c]:
                    c += 1
                spans.append((c0, c))
            else:
                c += 1

        span_set = set(spans)
        # Close spans not continuing on this row
        for sp in list(active.keys()):
            if sp not in span_set:
                r0 = active.pop(sp)
                rects.append((r0, r, sp[0], sp[1]))
        # Open new spans
        for sp in spans:
            if sp not in active:
                active[sp] = r

    for sp, r0 in active.items():
        rects.append((r0, rows, sp[0], sp[1]))

    # Merge tiny vertical slices if adjacent widths are nearly identical (quantize noise)
    out: list[tuple[float, float, float, float, float]] = []
    for r0, r1, c0, c1 in rects:
        if (r1 - r0) * (c1 - c0) < min_box_area_px:
            continue
        cx = (0.5 * (c0 + c1 - 1) - origin_col) * meters_per_pixel
        cy = (origin_row - 0.5 * (r0 + r1 - 1)) * meters_per_pixel
        lx = (c1 - c0) * meters_per_pixel
        wy = (r1 - r0) * meters_per_pixel
        out.append((float(cx), float(cy), float(lx), float(wy), 0.0))
    return out


def _plot_blueprint_topdown(ax: plt.Axes, bp: ArenaBlueprint, title: str) -> None:
    """Render a crisp top-down map of an `ArenaBlueprint` onto a Matplotlib axis."""
    ax.set_facecolor("#111722")
    ax.set_title(title, color="#f0f4f8", fontsize=11, fontweight="bold", pad=8)
    ax.set_xlabel("X (meters)", color="#cbd5e1", fontsize=9)
    ax.set_ylabel("Y (meters)", color="#cbd5e1", fontsize=9)
    ax.tick_params(colors="#94a3b8", labelsize=8)
    ax.grid(True, color="#253042", linestyle="--", linewidth=0.5, alpha=0.7)

    def _draw_rotated_box(cx: float, cy: float, lx: float, wy: float, yaw_deg: float, fc: Any, ec: Any, alpha: float = 0.85, zorder: int = 3) -> None:
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        hx, hy = 0.5 * lx, 0.5 * wy
        corners = np.array([[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy]], dtype=np.float64)
        rot = np.array([[c, -s], [s, c]], dtype=np.float64)
        world = corners @ rot.T + np.array([cx, cy])
        poly = mpatches.Polygon(world, closed=True, facecolor=fc, edgecolor=ec, linewidth=1.1, alpha=alpha, zorder=zorder)
        ax.add_patch(poly)

    # Friction patches
    for fp in bp.friction_patches:
        mu_s, _, _ = fp.resolved_friction()
        rgba = fp.resolved_rgba()
        _draw_rotated_box(fp.x, fp.y, fp.length_x, fp.width_y, fp.yaw_deg, fc=rgba[:3], ec="#38bdf8", alpha=0.55, zorder=2)
        ax.text(fp.x, fp.y, f"{fp.surface_type}\nmu={mu_s:.2f}", color="#e0f2fe", fontsize=7, ha="center", va="center", zorder=6)

    # Curbs & ramps
    for curb in bp.curbs:
        _draw_rotated_box(curb.x, curb.y, curb.length_x, curb.width_y, curb.yaw_deg, fc="#64748b", ec="#cbd5e1", alpha=0.75, zorder=3)
    for rp in bp.ramps:
        _draw_rotated_box(rp.x, rp.y, rp.length_m, rp.width_m, rp.yaw_deg, fc="#475569", ec="#94a3b8", alpha=0.80, zorder=3)

    # Stairs
    for st in bp.stairs:
        yaw_rad = math.radians(st.yaw_deg)
        dx, dy = math.cos(yaw_rad), math.sin(yaw_rad)
        for k in range(st.n_steps):
            cx = st.start_x + (k + 0.5) * st.tread_m * dx
            cy = st.start_y + (k + 0.5) * st.tread_m * dy
            _draw_rotated_box(cx, cy, st.tread_m, st.width_m, st.yaw_deg, fc="#6b7280", ec="#e2e8f0", alpha=0.85, zorder=3)

    # Obstacles
    for ob in bp.obstacles:
        if ob.shape == "cylinder":
            circ = mpatches.Circle((ob.x, ob.y), radius=ob.radius_m, facecolor="#f59e0b", edgecolor="#fef3c7", linewidth=1.1, alpha=0.88, zorder=4)
            ax.add_patch(circ)
        else:
            _draw_rotated_box(ob.x, ob.y, ob.length_x, ob.width_y, ob.yaw_deg, fc="#475569", ec="#f8fafc", alpha=0.92, zorder=4)

    # Pedestrians
    for ped in bp.pedestrians:
        if ped.waypoints_xy:
            xs = [w[0] for w in ped.waypoints_xy]
            ys = [w[1] for w in ped.waypoints_xy]
            ax.plot(xs, ys, linestyle=":", color="#fb923c", linewidth=1.4, zorder=5)
            circ = mpatches.Circle((xs[0], ys[0]), radius=ped.radius_m, facecolor="#ea580c", edgecolor="#ffedd5", linewidth=1.1, zorder=6)
            ax.add_patch(circ)

    # Spawn & UWB waypoints
    ax.scatter([bp.spawn_xy[0]], [bp.spawn_xy[1]], marker="*", s=160, color="#22c55e", edgecolor="#ffffff", linewidth=0.8, zorder=7, label="Spawn")
    if bp.uwb_waypoints_xy:
        path_pts = [bp.spawn_xy] + list(bp.uwb_waypoints_xy)
        ax.plot([p[0] for p in path_pts], [p[1] for p in path_pts], linestyle="--", color="#4ade80", linewidth=1.8, zorder=6, label="UWB Path")
        ax.scatter([p[0] for p in bp.uwb_waypoints_xy], [p[1] for p in bp.uwb_waypoints_xy], marker="o", s=45, color="#4ade80", edgecolor="#052e16", zorder=7)

    xmin, xmax, ymin, ymax = bp.bounds_xy
    pad_x = max(0.3, 0.06 * (xmax - xmin))
    pad_y = max(0.3, 0.06 * (ymax - ymin))
    ax.set_xlim(xmin - pad_x, xmax + pad_x)
    ax.set_ylim(ymin - pad_y, ymax + pad_y)
    ax.set_aspect("equal", adjustable="box")


# ---------------------------------------------------------------------------
# Path 2: 2D Schematic / Floorplan / Top-Down Map PNG -> MuJoCo Arena
# ---------------------------------------------------------------------------

def schematic_image_to_arena(
    image_path: str | Path,
    meters_per_pixel: float,
    *,
    out_dir: str | Path,
    robot_mjcf_path: str | Path | None = None,
    arena_name: str = "schematic_arena",
    origin_mode: str = "spawn_or_center",
    obstacle_height_m: float = 1.25,
    wet_friction: float = 0.40,
    min_component_area_px: int = 20,
    render_preview: bool = True,
) -> dict[str, Any]:
    """
    Convert a top-down 2D schematic / floorplan / street map PNG into an `ArenaBlueprint` JSON,
    a compiled MuJoCo XML (if `robot_mjcf_path` is provided), and a 2-panel verification PNG.

    Color legend:
      - Dark pixels (`max(R,G,B) < 85` or luminance < 75) -> solid walls/pillars/bollards (OBBs & cylinders)
      - Blue / cyan pixels (`B > 130` & `B - R > 45`)    -> low-friction wet-tile / puddle contact patches
      - Green pixels (`G > 130`, `G - R > 45`, `G - B > 35`) -> spawn (first marker) & UWB waypoint path
    """
    img_p = Path(image_path).resolve()
    out_p = Path(out_dir).resolve()
    out_p.mkdir(parents=True, exist_ok=True)
    mpp = float(meters_per_pixel)
    if mpp <= 0.0:
        raise ValueError(f"meters_per_pixel must be positive, got {mpp}")

    rgb = np.asarray(Image.open(img_p).convert("RGB"), dtype=np.uint8)
    h, w, _ = rgb.shape
    r_ch = rgb[:, :, 0].astype(np.int16)
    g_ch = rgb[:, :, 1].astype(np.int16)
    b_ch = rgb[:, :, 2].astype(np.int16)
    lum = 0.299 * r_ch + 0.587 * g_ch + 0.114 * b_ch

    # 1. Color segmentation masks
    green_mask = (g_ch > 130) & ((g_ch - r_ch) > 45) & ((g_ch - b_ch) > 35)
    blue_mask = (b_ch > 130) & ((b_ch - r_ch) > 45) & (g_ch >= 60) & (~green_mask)
    dark_mask = ((np.maximum(np.maximum(r_ch, g_ch), b_ch) < 85) | (lum < 72)) & (~blue_mask) & (~green_mask)

    # 2. Extract green markers first so we can anchor world origin on spawn if requested
    green_labels = measure.label(green_mask, connectivity=2)
    green_raw: list[tuple[float, float, float]] = []  # (row, col, area)
    for prop in measure.regionprops(green_labels):
        if prop.area >= max(8, min_component_area_px // 2):
            rr, cc = prop.centroid
            green_raw.append((float(rr), float(cc), float(prop.area)))

    # Order green markers: leftmost (smallest col) as spawn, then nearest-neighbor greedy path
    ordered_green_px: list[tuple[float, float]] = []
    if green_raw:
        green_raw.sort(key=lambda item: (item[1], -item[2]))
        remaining = [(rr, cc) for rr, cc, _ in green_raw]
        cur = remaining.pop(0)
        ordered_green_px.append(cur)
        while remaining:
            nxt_idx = min(
                range(len(remaining)),
                key=lambda i: math.hypot(remaining[i][0] - cur[0], remaining[i][1] - cur[1]),
            )
            cur = remaining.pop(nxt_idx)
            ordered_green_px.append(cur)

    if origin_mode == "spawn_or_center" and ordered_green_px:
        origin_row, origin_col = ordered_green_px[0]
    else:
        origin_row, origin_col = 0.5 * (h - 1), 0.5 * (w - 1)

    def _px_to_world(rr: float, cc: float) -> tuple[float, float]:
        return ((cc - origin_col) * mpp, (origin_row - rr) * mpp)

    spawn_xy = _px_to_world(*ordered_green_px[0]) if ordered_green_px else (0.0, 0.0)
    uwb_waypoints = [_px_to_world(rr, cc) for rr, cc in ordered_green_px[1:]]

    # 3. Extract dark/wall obstacles via connected components -> cylinders & oriented bounding boxes
    obstacles: list[ObstacleSpec] = []
    dark_labels = measure.label(dark_mask, connectivity=2)
    ob_idx = 0
    for prop in measure.regionprops(dark_labels):
        if prop.area < min_component_area_px:
            continue
        coords_rc = prop.coords  # (N, 2) -> (row, col)
        pts_xy = np.column_stack([
            (coords_rc[:, 1] - origin_col) * mpp,
            (origin_row - coords_rc[:, 0]) * mpp,
        ])
        cx, cy, lx, wy, yaw_deg = _fit_pca_obb(pts_xy, pad_m=mpp)
        area_m2 = float(prop.area) * (mpp ** 2)
        obb_area_m2 = max(1e-6, lx * wy)
        fill_ratio = area_m2 / obb_area_m2

        # Check circularity for bollards/pillars vs boxes/walls
        aspect = wy / max(lx, 1e-6)
        eq_rad = math.sqrt(area_m2 / math.pi)
        circle_fill = area_m2 / max(1e-6, math.pi * (0.5 * lx) * (0.5 * wy))
        is_circle = (
            aspect >= 0.78
            and 0.82 <= circle_fill <= 1.18
            and eq_rad <= 0.85
            and prop.solidity >= 0.85
        )

        if is_circle:
            obstacles.append(
                ObstacleSpec(
                    name=f"schem_cyl_{ob_idx:02d}",
                    x=round(cx, 4),
                    y=round(cy, 4),
                    shape="cylinder",
                    radius_m=round(max(0.05, eq_rad), 4),
                    height_z=round(obstacle_height_m, 3),
                    kind="bollard" if eq_rad <= 0.30 else "pillar",
                )
            )
            ob_idx += 1
        elif fill_ratio < 0.45:
            # Concave / L-shaped / hollow border wall -> decompose into non-blocking wall runs
            comp_mask = dark_labels == prop.label
            sub_boxes = _decompose_concave_mask_to_boxes(
                comp_mask,
                meters_per_pixel=mpp,
                origin_col=origin_col,
                origin_row=origin_row,
                min_box_area_px=max(8, min_component_area_px // 2),
            )
            for scx, scy, slx, swy, syaw in sub_boxes:
                obstacles.append(
                    ObstacleSpec(
                        name=f"schem_wall_{ob_idx:02d}",
                        x=round(scx, 4),
                        y=round(scy, 4),
                        shape="box",
                        length_x=round(max(0.06, slx), 4),
                        width_y=round(max(0.06, swy), 4),
                        height_z=round(obstacle_height_m, 3),
                        yaw_deg=round(syaw, 2),
                        kind="wall",
                    )
                )
                ob_idx += 1
        else:
            obstacles.append(
                ObstacleSpec(
                    name=f"schem_box_{ob_idx:02d}",
                    x=round(cx, 4),
                    y=round(cy, 4),
                    shape="box",
                    length_x=round(max(0.06, lx), 4),
                    width_y=round(max(0.06, wy), 4),
                    height_z=round(obstacle_height_m, 3),
                    yaw_deg=round(yaw_deg, 2),
                    kind="wall" if lx > 1.2 * wy else "planter",
                )
            )
            ob_idx += 1

    # 4. Extract blue/cyan wet-tile / puddle regions -> low-friction patches
    friction_patches: list[FrictionPatchSpec] = []
    blue_labels = measure.label(blue_mask, connectivity=2)
    for p_idx, prop in enumerate(measure.regionprops(blue_labels)):
        if prop.area < min_component_area_px:
            continue
        coords_rc = prop.coords
        pts_xy = np.column_stack([
            (coords_rc[:, 1] - origin_col) * mpp,
            (origin_row - coords_rc[:, 0]) * mpp,
        ])
        cx, cy, lx, wy, yaw_deg = _fit_pca_obb(pts_xy, pad_m=mpp)
        friction_patches.append(
            FrictionPatchSpec(
                name=f"schem_wet_{p_idx:02d}",
                x=round(cx, 4),
                y=round(cy, 4),
                length_x=round(max(0.10, lx), 4),
                width_y=round(max(0.10, wy), 4),
                surface_type="wet_tile",
                friction=round(float(wet_friction), 3),
                yaw_deg=round(yaw_deg, 2),
            )
        )

    xmin, ymax = _px_to_world(0.0, 0.0)
    xmax, ymin = _px_to_world(float(h - 1), float(w - 1))

    bp = ArenaBlueprint(
        name=arena_name,
        source_kind="schematic_2d",
        spawn_xy=(round(spawn_xy[0], 4), round(spawn_xy[1], 4)),
        bounds_xy=(round(xmin, 3), round(xmax, 3), round(ymin, 3), round(ymax, 3)),
        friction_patches=friction_patches,
        obstacles=obstacles,
        uwb_waypoints_xy=[(round(x, 4), round(y, 4)) for x, y in uwb_waypoints],
        notes=[
            f"Converted from 2D schematic '{img_p.name}' ({w}x{h} px) at {mpp:.4f} m/px.",
            f"Detected {len(obstacles)} obstacles, {len(friction_patches)} wet-tile patches (mu={wet_friction:.2f}), and {len(uwb_waypoints)} UWB waypoints.",
        ],
    )

    bp_json = bp.save_json(out_p / f"{arena_name}_blueprint.json")
    compile_meta: dict[str, Any] | None = None
    arena_xml_path: str | None = None
    if robot_mjcf_path is not None:
        arena_xml_p = out_p / f"{arena_name}.xml"
        compile_meta = compile_blueprint_to_mjcf(bp, robot_mjcf_path, arena_xml_p)
        arena_xml_path = str(arena_xml_p)

    preview_png_path: str | None = None
    if render_preview:
        prev_p = out_p / f"{arena_name}_verification.png"
        fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.6), dpi=140)
        fig.patch.set_facecolor("#0b0f17")

        axes[0].imshow(rgb)
        axes[0].set_title(f"Input Schematic ({w}x{h} px, {mpp:.3f} m/px)", color="#f0f4f8", fontsize=11, fontweight="bold", pad=8)
        axes[0].axis("off")

        _plot_blueprint_topdown(axes[1], bp, f"Extracted MuJoCo Arena Map ({len(obstacles)} obs, {len(friction_patches)} wet)")
        plt.tight_layout(pad=1.4)
        fig.savefig(prev_p, facecolor=fig.get_facecolor())
        plt.close(fig)
        preview_png_path = str(prev_p)

    return {
        "blueprint": bp,
        "blueprint_json": str(bp_json),
        "arena_xml": arena_xml_path,
        "verification_png": preview_png_path,
        "compile_meta": compile_meta,
    }


# ---------------------------------------------------------------------------
# Path 3: 3D Street Scan (.ply / .obj / .stl / .glb) -> MuJoCo Arena
# ---------------------------------------------------------------------------

def _load_scan_points(scan_path: Path, max_points: int, seed: int) -> np.ndarray:
    """Load vertices + uniformly sampled surface points from any mesh, scene, or point cloud."""
    loaded = trimesh.load(str(scan_path), force=None)
    rng = np.random.default_rng(seed)
    chunks: list[np.ndarray] = []

    def _collect_geom(geom: Any) -> None:
        if isinstance(geom, trimesh.Trimesh):
            verts = np.asarray(geom.vertices, dtype=np.float64)
            if len(verts) > 0:
                chunks.append(verts)
            if len(geom.faces) > 0 and geom.area > 1e-6:
                n_samp = min(max_points, max(12_000, int(round(geom.area * 2500.0))))
                pts, _ = trimesh.sample.sample_surface(geom, n_samp, seed=int(rng.integers(0, 1_000_000)))
                chunks.append(np.asarray(pts, dtype=np.float64))
        elif isinstance(geom, trimesh.PointCloud):
            verts = np.asarray(geom.vertices, dtype=np.float64)
            if len(verts) > 0:
                chunks.append(verts)

    if isinstance(loaded, trimesh.Scene):
        for g in loaded.dump():
            _collect_geom(g)
    else:
        _collect_geom(loaded)

    if not chunks:
        raise ValueError(f"No 3D points or mesh geometry found in {scan_path}")

    pts = np.vstack(chunks)
    pts = pts[np.all(np.isfinite(pts), axis=1)]
    if len(pts) > max_points:
        idx = rng.choice(len(pts), size=max_points, replace=False)
        pts = pts[idx]
    return pts


def _fit_and_level_ground_plane(
    pts: np.ndarray,
    *,
    ransac_iters: int = 220,
    inlier_tol_m: float = 0.025,
    seed: int = 42,
) -> tuple[np.ndarray, dict[str, Any]]:
    """
    Fit dominant lower ground plane via RANSAC + SVD refinement and transform `pts` so that
    the ground plane normal aligns with `+Z` and ground sidewalk elevation sits at `Z = 0.0`.
    """
    rng = np.random.default_rng(seed)
    n_pts = len(pts)
    if n_pts < 10:
        raise ValueError("Need at least 10 3D points to fit ground plane.")

    # Subsample for fast RANSAC plane search
    sub = pts[rng.choice(n_pts, size=min(n_pts, 12_000), replace=False)]
    z_cap = float(np.percentile(sub[:, 2], 65))
    low_sub = sub[sub[:, 2] <= z_cap]
    if len(low_sub) < 10:
        low_sub = sub

    median_xy = np.median(sub[:, :2], axis=0)
    best_score = -1.0
    best_normal = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    best_d = 0.0

    for _ in range(ransac_iters):
        tri = low_sub[rng.choice(len(low_sub), size=3, replace=False)]
        v1 = tri[1] - tri[0]
        v2 = tri[2] - tri[0]
        normal = np.cross(v1, v2)
        norm = float(np.linalg.norm(normal))
        if norm < 1e-8:
            continue
        normal /= norm
        if normal[2] < 0.0:
            normal = -normal
        # Reject near-vertical walls (must be within ~50 deg of horizontal)
        if normal[2] < 0.65:
            continue
        d = -float(np.dot(normal, tri[0]))
        signed_dist = sub @ normal + d
        inliers = np.abs(signed_dist) <= inlier_tol_m
        count = int(np.count_nonzero(inliers))
        # Prefer planes with very few points strictly below them (true ground, not a ceiling/canopy)
        below_frac = float(np.count_nonzero(signed_dist < -2.0 * inlier_tol_m)) / float(len(sub))
        # Plane Z at median XY
        z_mid = -(normal[0] * median_xy[0] + normal[1] * median_xy[1] + d) / max(normal[2], 1e-6)
        score = count * (1.0 - 0.85 * below_frac) - 25.0 * max(0.0, z_mid - z_cap)
        if score > best_score:
            best_score = score
            best_normal = normal
            best_d = d

    # SVD least-squares refinement on ground inliers
    dist_all = np.abs(pts @ best_normal + best_d)
    inlier_mask = dist_all <= inlier_tol_m
    if int(np.count_nonzero(inlier_mask)) >= 12:
        inlier_pts = pts[inlier_mask]
        centroid = inlier_pts.mean(axis=0)
        _, _, vh = np.linalg.svd(inlier_pts - centroid, full_matrices=False)
        refined_n = vh[-1]
        if refined_n[2] < 0.0:
            refined_n = -refined_n
        if refined_n[2] >= 0.60:
            best_normal = refined_n / np.linalg.norm(refined_n)
            best_d = -float(np.dot(best_normal, centroid))
            inlier_mask = np.abs(pts @ best_normal + best_d) <= inlier_tol_m

    # Rodrigues rotation mapping `best_normal` -> [0, 0, 1]
    z_axis = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    axis = np.cross(best_normal, z_axis)
    sin_a = float(np.linalg.norm(axis))
    cos_a = float(np.clip(np.dot(best_normal, z_axis), -1.0, 1.0))
    if sin_a < 1e-8:
        R = np.eye(3, dtype=np.float64)
    else:
        u = axis / sin_a
        K = np.array(
            [[0.0, -u[2], u[1]], [u[2], 0.0, -u[0]], [-u[1], u[0], 0.0]],
            dtype=np.float64,
        )
        R = np.eye(3, dtype=np.float64) + sin_a * K + (1.0 - cos_a) * (K @ K)

    leveled = pts @ R.T
    ground_z0 = float(np.median(leveled[inlier_mask, 2])) if np.any(inlier_mask) else float(np.percentile(leveled[:, 2], 5))
    leveled[:, 2] -= ground_z0

    tilt_deg = math.degrees(math.acos(float(np.clip(best_normal[2], -1.0, 1.0))))
    diag = {
        "fitted_normal": [round(float(v), 5) for v in best_normal],
        "ground_tilt_deg": round(tilt_deg, 3),
        "inlier_fraction": round(float(np.mean(inlier_mask)), 4),
        "ground_z_offset_m": round(ground_z0, 4),
        "_R": R,
        "_ground_z0": ground_z0,
    }
    return leveled, diag


def _extract_embedded_texture_image(mesh: trimesh.Trimesh) -> Image.Image | None:
    """Extract embedded texture image from a trimesh PBRMaterial / SimpleMaterial if present."""
    vis = getattr(mesh, "visual", None)
    if vis is None:
        return None
    mat = getattr(vis, "material", None)
    if mat is None:
        return None
    for attr in ("image", "baseColorTexture"):
        img = getattr(mat, attr, None)
        if img is not None:
            try:
                if isinstance(img, Image.Image):
                    return img.convert("RGB")
                if isinstance(img, np.ndarray):
                    return Image.fromarray(img).convert("RGB")
            except Exception:
                continue
    return None


def _decimate_trimesh(mesh: trimesh.Trimesh, max_faces: int) -> trimesh.Trimesh:
    """Decimate a Trimesh cleanly to `<= max_faces` while preserving geometry (fast CPU fallback)."""
    if len(mesh.faces) <= max_faces or max_faces < 4:
        return mesh
    # 1. Try trimesh's quadric decimation if fast_simplification is installed
    try:
        dec = mesh.simplify_quadric_decimation(face_count=int(max_faces))
        if isinstance(dec, trimesh.Trimesh) and 4 <= len(dec.faces) <= max_faces:
            return dec
    except Exception:
        pass
    # 2. Deterministic vertex-grid quantization clustering fallback (zero external deps, preserves silhouette!)
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    faces = np.asarray(mesh.faces, dtype=np.int64)
    vmin, vmax = verts.min(axis=0), verts.max(axis=0)
    span = np.maximum(vmax - vmin, 1e-6)
    ratio = math.sqrt(max_faces / max(float(len(faces)), 1.0))
    bins = max(12, int(round(64 * ratio)))
    q = np.floor(((verts - vmin) / span) * bins).astype(np.int64)
    _, uniq_idx, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    new_faces = inv[faces]
    valid = (new_faces[:, 0] != new_faces[:, 1]) & (new_faces[:, 1] != new_faces[:, 2]) & (new_faces[:, 0] != new_faces[:, 2])
    new_faces = new_faces[valid]
    if len(new_faces) > max_faces:
        stride = max(1, int(math.ceil(len(new_faces) / float(max_faces))))
        new_faces = new_faces[::stride]
    if len(new_faces) < 4:
        stride = max(1, int(math.ceil(len(faces) / float(max_faces))))
        return trimesh.Trimesh(vertices=verts, faces=faces[::stride], process=False)
    new_verts = verts[uniq_idx]
    return trimesh.Trimesh(vertices=new_verts, faces=new_faces, process=False)


def _write_visual_obj_with_uvs(
    verts: np.ndarray,
    faces: np.ndarray,
    uvs: np.ndarray | None,
    out_obj: Path,
) -> Path:
    """Write a clean Wavefront OBJ with `v`, optional `vt`, and `f` indices compatible with MuJoCo."""
    lines: list[str] = ["# Pokebot leveled 3D scan visual mesh\n"]
    for v in verts:
        lines.append(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
    has_uv = uvs is not None and len(uvs) == len(verts)
    if has_uv:
        for uv in uvs:  # type: ignore[union-attr]
            lines.append(f"vt {float(uv[0]):.6f} {float(uv[1]):.6f}\n")
        for f in faces:
            a, b, c = int(f[0]) + 1, int(f[1]) + 1, int(f[2]) + 1
            lines.append(f"f {a}/{a} {b}/{b} {c}/{c}\n")
    else:
        for f in faces:
            a, b, c = int(f[0]) + 1, int(f[1]) + 1, int(f[2]) + 1
            lines.append(f"f {a} {b} {c}\n")
    out_obj.write_text("".join(lines), encoding="utf-8")
    return out_obj


def _export_leveled_visual_mesh_and_texture(
    scan_path: Path,
    R: np.ndarray,
    ground_z0: float,
    out_dir: Path,
    arena_name: str,
    *,
    max_visual_faces: int = 20_000,
) -> tuple[str | None, str | None, int]:
    """
    Preserve the real visual mesh + embedded texture (or baked vertex colors) from a `.glb`/`.obj`/`.ply` scan,
    transformed by the exact ground-leveling rotation `(R, ground_z0)` and decimated to `<= max_visual_faces`.
    Returns `(visual_obj_path, visual_tex_path, face_count)`.
    """
    loaded = trimesh.load(str(scan_path), force=None)
    meshes: list[trimesh.Trimesh] = []
    if isinstance(loaded, trimesh.Scene):
        for g in loaded.dump():
            if isinstance(g, trimesh.Trimesh) and len(g.faces) > 0:
                meshes.append(g)
    elif isinstance(loaded, trimesh.Trimesh) and len(loaded.faces) > 0:
        meshes.append(loaded)

    if not meshes:
        return (None, None, 0)

    # Prefer keeping texture/UV from the largest textured sub-mesh if multiple meshes exist
    tex_img: Image.Image | None = None
    best_mesh: trimesh.Trimesh | None = None
    for m in sorted(meshes, key=lambda mm: len(mm.faces), reverse=True):
        img = _extract_embedded_texture_image(m)
        if img is not None:
            tex_img = img
            best_mesh = m
            break

    if best_mesh is not None and len(meshes) == 1:
        vis_mesh = best_mesh.copy()
    elif len(meshes) == 1:
        vis_mesh = meshes[0].copy()
    else:
        vis_mesh = trimesh.util.concatenate(meshes)
        if tex_img is None:
            tex_img = _extract_embedded_texture_image(vis_mesh)

    # Preserve original UVs or vertex colors before decimation
    orig_uv = getattr(getattr(vis_mesh, "visual", None), "uv", None)
    has_orig_uv = orig_uv is not None and len(orig_uv) == len(vis_mesh.vertices)

    orig_vcolors = None
    if tex_img is None and getattr(vis_mesh, "visual", None) is not None:
        vc = getattr(vis_mesh.visual, "vertex_colors", None)
        if vc is not None and len(vc) == len(vis_mesh.vertices):
            vc_arr = np.asarray(vc, dtype=np.uint8)[:, :3]
            if float(vc_arr.std()) > 3.0:
                orig_vcolors = vc_arr

    # Apply exact ground-leveling transform
    leveled_verts = np.asarray(vis_mesh.vertices, dtype=np.float64) @ R.T
    leveled_verts[:, 2] -= ground_z0
    vis_mesh = trimesh.Trimesh(vertices=leveled_verts, faces=np.asarray(vis_mesh.faces, dtype=np.int64), process=False)

    # Decimate if needed so MuJoCo stays fast
    was_decimated = len(vis_mesh.faces) > max_visual_faces
    if was_decimated:
        vis_mesh = _decimate_trimesh(vis_mesh, max_visual_faces)

    verts = np.asarray(vis_mesh.vertices, dtype=np.float64)
    faces = np.asarray(vis_mesh.faces, dtype=np.int64)
    if len(faces) == 0:
        return (None, None, 0)

    uvs: np.ndarray | None = None
    tex_out_path: str | None = None

    if tex_img is not None:
        tex_p = out_dir / f"{arena_name}_visual_tex.png"
        tex_img.save(tex_p, format="PNG")
        tex_out_path = str(tex_p)
        if has_orig_uv and not was_decimated:
            uvs = np.asarray(orig_uv, dtype=np.float64)
        else:
            # Planar XY projection fallback when decimation changed vertex indexing
            xmin, ymin = float(verts[:, 0].min()), float(verts[:, 1].min())
            dx = max(float(verts[:, 0].max()) - xmin, 1e-4)
            dy = max(float(verts[:, 1].max()) - ymin, 1e-4)
            uvs = np.column_stack([(verts[:, 0] - xmin) / dx, (verts[:, 1] - ymin) / dy])
    elif orig_vcolors is not None:
        # Bake top-down vertex colors into a 512x512 RGB texture + planar UVs so MuJoCo displays real scan colors
        tex_res = 512
        xmin, ymin = float(leveled_verts[:, 0].min()), float(leveled_verts[:, 1].min())
        dx = max(float(leveled_verts[:, 0].max()) - xmin, 1e-4)
        dy = max(float(leveled_verts[:, 1].max()) - ymin, 1e-4)
        u_all = np.clip((leveled_verts[:, 0] - xmin) / dx, 0.0, 1.0)
        v_all = np.clip((leveled_verts[:, 1] - ymin) / dy, 0.0, 1.0)
        cols = np.clip(np.round(u_all * (tex_res - 1)).astype(np.int32), 0, tex_res - 1)
        rows = np.clip(np.round((1.0 - v_all) * (tex_res - 1)).astype(np.int32), 0, tex_res - 1)
        baked = np.zeros((tex_res, tex_res, 3), dtype=np.uint8)
        hit = np.zeros((tex_res, tex_res), dtype=bool)
        baked[rows, cols] = orig_vcolors
        hit[rows, cols] = True
        if np.any(hit) and not np.all(hit):
            _, nearest = ndimage.distance_transform_edt(~hit, return_indices=True)
            baked = baked[nearest[0], nearest[1]]
        tex_p = out_dir / f"{arena_name}_visual_tex.png"
        Image.fromarray(baked, mode="RGB").save(tex_p, format="PNG")
        tex_out_path = str(tex_p)
        uvs = np.column_stack([
            np.clip((verts[:, 0] - xmin) / dx, 0.0, 1.0),
            np.clip((verts[:, 1] - ymin) / dy, 0.0, 1.0),
        ])

    obj_p = _write_visual_obj_with_uvs(verts, faces, uvs, out_dir / f"{arena_name}_visual.obj")
    return (str(obj_p), tex_out_path, int(len(faces)))


def _resolve_obstacle_overlaps(obstacles: list[ObstacleSpec], min_gap_m: float = 0.02) -> list[ObstacleSpec]:
    """Ensure extracted obstacles are cleanly non-overlapping by gently trimming colliding radii/extents."""
    cleaned: list[ObstacleSpec] = []
    for ob in obstacles:
        r_cur = ob.radius_m if ob.shape == "cylinder" else 0.5 * math.hypot(ob.length_x, ob.width_y)
        keep = True
        for prev in cleaned:
            r_prev = prev.radius_m if prev.shape == "cylinder" else 0.5 * math.hypot(prev.length_x, prev.width_y)
            d = math.hypot(ob.x - prev.x, ob.y - prev.y)
            if ob.shape == "cylinder" and prev.shape == "cylinder":
                overlap = (r_cur + r_prev + min_gap_m) - d
                if overlap > 0.0:
                    if d < 0.5 * max(r_cur, r_prev):
                        keep = False
                        break
                    ob.radius_m = round(max(0.05, ob.radius_m - overlap), 4)
                    r_cur = ob.radius_m
        if keep:
            cleaned.append(ob)
    return cleaned


def scan_3d_to_arena(
    scan_path: str | Path,
    *,
    out_dir: str | Path,
    robot_mjcf_path: str | Path | None = None,
    arena_name: str = "scan_3d_arena",
    grid_resolution_m: float = 0.04,
    low_terrain_max_z_m: float = 0.18,
    obstacle_min_z_m: float = 0.20,
    ransac_iters: int = 220,
    ransac_inlier_tol_m: float = 0.025,
    max_points: int = 120_000,
    preserve_visual_mesh: bool = True,
    max_visual_faces: int = 20_000,
    seed: int = 42,
    render_preview: bool = True,
) -> dict[str, Any]:
    """
    Convert a 3D street scan (`.ply`/`.obj`/`.stl`/`.glb` mesh or point cloud from iPhone LiDAR/Polycam)
    into a leveled MuJoCo arena:
      1. Automatic RANSAC + SVD ground-plane leveling (`Z = 0` sidewalk)
      2. Low terrain (`0 <= Z <= low_terrain_max_z_m`, curbs/ramps/uneven paving) -> 16-bit MuJoCo `<hfield>` PNG
      3. Tall structures (`Z > obstacle_min_z_m`, bollards/walls/trees/poles) -> clean non-overlapping geoms
      4. Preserves the leveled visual mesh (decimated `<= max_visual_faces`) + embedded texture / vertex colors
         as a non-colliding overlay alongside `<hfield>` collision physics.
      5. Saves `ArenaBlueprint` JSON + compiled MuJoCo XML + top-down elevation/obstacle preview PNG.
    """
    src_p = Path(scan_path).resolve()
    out_p = Path(out_dir).resolve()
    out_p.mkdir(parents=True, exist_ok=True)

    raw_pts = _load_scan_points(src_p, max_points=max_points, seed=seed)
    pts, plane_diag_full = _fit_and_level_ground_plane(
        raw_pts,
        ransac_iters=ransac_iters,
        inlier_tol_m=ransac_inlier_tol_m,
        seed=seed,
    )
    level_R = plane_diag_full.pop("_R")
    level_z0 = float(plane_diag_full.pop("_ground_z0"))
    plane_diag = plane_diag_full

    visual_mesh_obj: str | None = None
    visual_tex_png: str | None = None
    visual_faces = 0
    if preserve_visual_mesh:
        visual_mesh_obj, visual_tex_png, visual_faces = _export_leveled_visual_mesh_and_texture(
            src_p,
            level_R,
            level_z0,
            out_p,
            arena_name,
            max_visual_faces=max_visual_faces,
        )

    xmin, ymin = float(pts[:, 0].min()), float(pts[:, 1].min())
    xmax, ymax = float(pts[:, 0].max()), float(pts[:, 1].max())
    extent_x = max(0.5, xmax - xmin)
    extent_y = max(0.5, ymax - ymin)
    cx_grid = 0.5 * (xmin + xmax)
    cy_grid = 0.5 * (ymin + ymax)

    # Grid dimensions clamped cleanly to [32, 256] per axis for crisp, fast MuJoCo <hfield>
    nx = int(np.clip(round(extent_x / max(grid_resolution_m, 0.01)) + 1, 32, 256))
    ny = int(np.clip(round(extent_y / max(grid_resolution_m, 0.01)) + 1, 32, 256))
    cell_x = extent_x / max(nx - 1, 1)
    cell_y = extent_y / max(ny - 1, 1)

    # 1. Project low terrain (0 <= Z <= low_terrain_max_z_m) into MuJoCo <hfield> array
    # MuJoCo convention (verified): row=0 -> +Y (ymax), row=ny-1 -> -Y (ymin), col=0 -> -X (xmin), col=nx-1 -> +X (xmax)
    low_mask = (pts[:, 2] >= -0.05) & (pts[:, 2] <= low_terrain_max_z_m)
    low_pts = pts[low_mask]
    elev = np.full((ny, nx), np.nan, dtype=np.float64)

    if len(low_pts) > 0:
        cols = np.clip(np.round((low_pts[:, 0] - xmin) / cell_x).astype(np.int32), 0, nx - 1)
        rows = np.clip(np.round((ymax - low_pts[:, 1]) / cell_y).astype(np.int32), 0, ny - 1)
        z_clamped = np.clip(low_pts[:, 2], 0.0, low_terrain_max_z_m)
        # Keep maximum low-terrain elevation per cell so curb lips stay crisp and ramps stay exact
        flat_idx = rows * nx + cols
        max_flat = np.full(ny * nx, -1.0, dtype=np.float64)
        np.maximum.at(max_flat, flat_idx, z_clamped)
        valid = max_flat >= 0.0
        elev.ravel()[valid] = max_flat[valid]

    valid_mask = np.isfinite(elev)
    if np.any(valid_mask):
        if not np.all(valid_mask):
            _, nearest_idx = ndimage.distance_transform_edt(~valid_mask, return_indices=True)
            elev = elev[nearest_idx[0], nearest_idx[1]]
    else:
        elev = np.zeros((ny, nx), dtype=np.float64)

    max_height_m = max(float(elev.max()), 0.005)
    norm_u16 = np.clip(np.round((elev / max_height_m) * 65535.0), 0, 65535).astype(np.uint16)
    hfield_png = out_p / f"{arena_name}_hfield.png"
    Image.fromarray(norm_u16).save(hfield_png)

    hf_spec = HeightfieldSpec(
        name=f"{arena_name}_hfield",
        png_path=str(hfield_png),
        extent_x_m=round(extent_x, 4),
        extent_y_m=round(extent_y, 4),
        max_height_m=round(max_height_m, 4),
        base_depth_m=0.05,
        center_x_m=round(cx_grid, 4),
        center_y_m=round(cy_grid, 4),
        friction=0.90,
        visual_alpha=0.0 if (visual_mesh_obj is not None and visual_tex_png is not None) else 1.0,
    )

    # 2. Cluster taller vertical structures (Z > obstacle_min_z_m) into clean obstacle geoms
    tall_pts = pts[pts[:, 2] > obstacle_min_z_m]
    obstacles: list[ObstacleSpec] = []
    if len(tall_pts) >= 5:
        occ = np.zeros((ny, nx), dtype=bool)
        t_cols = np.clip(np.round((tall_pts[:, 0] - xmin) / cell_x).astype(np.int32), 0, nx - 1)
        t_rows = np.clip(np.round((ymax - tall_pts[:, 1]) / cell_y).astype(np.int32), 0, ny - 1)
        occ[t_rows, t_cols] = True
        # Gentle 1-pixel closing merges sparse scan hits on the same bollard/wall
        occ_closed = ndimage.binary_closing(occ, structure=np.ones((3, 3), dtype=bool))
        labels = measure.label(occ_closed, connectivity=2)

        for ob_idx, prop in enumerate(measure.regionprops(labels)):
            if prop.area < 3:
                continue
            # Gather actual 3D points belonging to this cluster
            pt_lbls = labels[t_rows, t_cols]
            c_pts = tall_pts[pt_lbls == prop.label]
            if len(c_pts) < 4:
                continue
            cx, cy, lx, wy, yaw_deg = _fit_pca_obb(c_pts[:, :2], pad_m=0.5 * max(cell_x, cell_y))
            hz = float(np.clip(np.percentile(c_pts[:, 2], 98), obstacle_min_z_m, 4.0))
            aspect = wy / max(lx, 1e-6)
            eq_rad = 0.5 * math.sqrt(max(lx * wy, 1e-4))
            is_cyl = aspect >= 0.72 and eq_rad <= 0.60 and prop.solidity >= 0.72
            if is_cyl:
                # Fit radius from 92nd percentile radial distance to center for accurate bollard radius
                rad_est = float(np.percentile(np.hypot(c_pts[:, 0] - cx, c_pts[:, 1] - cy), 92))
                obstacles.append(
                    ObstacleSpec(
                        name=f"scan_obs_{ob_idx:02d}",
                        x=round(cx, 4),
                        y=round(cy, 4),
                        shape="cylinder",
                        radius_m=round(max(0.05, rad_est), 4),
                        height_z=round(hz, 3),
                        kind="bollard" if rad_est <= 0.28 else "tree",
                    )
                )
            else:
                obstacles.append(
                    ObstacleSpec(
                        name=f"scan_obs_{ob_idx:02d}",
                        x=round(cx, 4),
                        y=round(cy, 4),
                        shape="box",
                        length_x=round(max(0.08, lx), 4),
                        width_y=round(max(0.08, wy), 4),
                        height_z=round(hz, 3),
                        yaw_deg=round(yaw_deg, 2),
                        kind="wall" if lx > 1.3 * wy else "planter",
                    )
                )

    obstacles = _resolve_obstacle_overlaps(obstacles)

    bp = ArenaBlueprint(
        name=arena_name,
        source_kind="scan_3d",
        spawn_xy=(0.0, 0.0),
        bounds_xy=(round(xmin, 3), round(xmax, 3), round(ymin, 3), round(ymax, 3)),
        obstacles=obstacles,
        heightfield=hf_spec,
        visual_mesh_path=visual_mesh_obj,
        visual_mesh_texture_path=visual_tex_png,
        notes=[
            f"Converted from 3D scan '{src_p.name}' ({len(pts)} sampled points).",
            f"Ground plane leveled: tilt={plane_diag['ground_tilt_deg']:.2f} deg, inliers={plane_diag['inlier_fraction']*100:.1f}%.",
            f"Exported 16-bit MuJoCo <hfield> ({nx}x{ny}, max_z={max_height_m:.3f} m) + {len(obstacles)} vertical obstacle geoms (Z > {obstacle_min_z_m:.2f} m).",
            f"Preserved leveled visual mesh ({visual_faces} faces, textured={visual_tex_png is not None}) over collision <hfield>."
            if visual_mesh_obj is not None
            else "Point-cloud only scan (no mesh faces to preserve visually).",
        ],
    )

    bp_json = bp.save_json(out_p / f"{arena_name}_blueprint.json")
    compile_meta: dict[str, Any] | None = None
    arena_xml_path: str | None = None
    if robot_mjcf_path is not None:
        arena_xml_p = out_p / f"{arena_name}.xml"
        compile_meta = compile_blueprint_to_mjcf(bp, robot_mjcf_path, arena_xml_p)
        arena_xml_path = str(arena_xml_p)

    preview_png_path: str | None = None
    if render_preview:
        prev_p = out_p / f"{arena_name}_preview.png"
        fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=140)
        fig.patch.set_facecolor("#0b0f17")

        im = axes[0].imshow(
            elev,
            extent=[xmin, xmax, ymin, ymax],
            cmap="viridis",
            origin="upper",
            interpolation="nearest",
        )
        axes[0].set_title(
            f"Leveled Terrain <hfield> (tilt={plane_diag['ground_tilt_deg']:.1f} deg, max Z={max_height_m*100:.1f} cm)",
            color="#f0f4f8",
            fontsize=10.5,
            fontweight="bold",
            pad=8,
        )
        axes[0].set_xlabel("X (meters)", color="#cbd5e1", fontsize=9)
        axes[0].set_ylabel("Y (meters)", color="#cbd5e1", fontsize=9)
        axes[0].tick_params(colors="#94a3b8", labelsize=8)
        cbar = fig.colorbar(im, ax=axes[0], fraction=0.046, pad=0.04)
        cbar.set_label("Elevation (m)", color="#cbd5e1", fontsize=8)
        cbar.ax.yaxis.set_tick_params(color="#94a3b8", labelcolor="#94a3b8", labelsize=8)

        _plot_blueprint_topdown(axes[1], bp, f"Extracted Vertical Obstacles ({len(obstacles)} geoms, Z>{obstacle_min_z_m:.2f}m)")
        plt.tight_layout(pad=1.4)
        fig.savefig(prev_p, facecolor=fig.get_facecolor())
        plt.close(fig)
        preview_png_path = str(prev_p)

    return {
        "blueprint": bp,
        "blueprint_json": str(bp_json),
        "hfield_png": str(hfield_png),
        "visual_mesh_obj": visual_mesh_obj,
        "visual_mesh_texture_png": visual_tex_png,
        "visual_mesh_faces": visual_faces,
        "arena_xml": arena_xml_path,
        "preview_png": preview_png_path,
        "plane_fit": plane_diag,
        "compile_meta": compile_meta,
    }


def _solve_perspective_coeffs(
    dst_quad: list[tuple[float, float]],
    src_quad: list[tuple[float, float]],
) -> tuple[float, ...]:
    """Solve 8-DOF homography mapping destination pixel coords `(x, y)` -> source image coords `(u, v)`."""
    matrix = []
    rhs = []
    for (x, y), (u, v) in zip(dst_quad, src_quad):
        matrix.append([x, y, 1.0, 0.0, 0.0, 0.0, -u * x, -u * y])
        matrix.append([0.0, 0.0, 0.0, x, y, 1.0, -v * x, -v * y])
        rhs.extend([u, v])
    coeffs = np.linalg.solve(np.asarray(matrix, dtype=np.float64), np.asarray(rhs, dtype=np.float64))
    return tuple(float(c) for c in coeffs)


def _extract_photo_ground_and_backdrop(
    rgb: np.ndarray,
    left_c: int,
    right_c: int,
    r_lo: int,
    r_hi: int,
    out_dir: Path,
    arena_name: str,
) -> tuple[Path, Path]:
    """
    Project the lower-half sidewalk trapezoid from `rgb` into a top-down perspective-rectified
    512x512 ground texture PNG AND export a crisp 512x320 street horizon backdrop PNG.
    """
    h, w, _ = rgb.shape
    src_img = Image.fromarray(rgb, mode="RGB")

    # Trapezoid on lower-half sidewalk (narrower near horizon r_lo, wider at bottom r_hi)
    span_bot = max(16.0, float(right_c - left_c))
    mid_x = 0.5 * (left_c + right_c)
    top_half = max(8.0, 0.36 * span_bot)
    bot_half = min(0.49 * w, max(12.0, 0.52 * span_bot))

    x_tl = float(np.clip(mid_x - top_half, 0.0, w - 2.0))
    x_tr = float(np.clip(mid_x + top_half, x_tl + 2.0, w - 1.0))
    x_bl = float(np.clip(mid_x - bot_half, 0.0, w - 2.0))
    x_br = float(np.clip(mid_x + bot_half, x_bl + 2.0, w - 1.0))
    y_top = float(np.clip(r_lo, 0, h - 4))
    y_bot = float(np.clip(r_hi, y_top + 3.0, h - 1.0))

    tex_sz = 512
    # Map rectified square (x=+forward right, y=+left top) -> photo trapezoid
    dst_quad = [(0.0, 0.0), (float(tex_sz), 0.0), (float(tex_sz), float(tex_sz)), (0.0, float(tex_sz))]
    # Orient so +X (right in MuJoCo box UV) goes from near (bottom) -> far (top) cleanly
    src_quad = [(x_bl, y_bot), (x_tl, y_top), (x_tr, y_top), (x_br, y_bot)]
    coeffs = _solve_perspective_coeffs(dst_quad, src_quad)
    rectified = src_img.transform(
        (tex_sz, tex_sz),
        Image.Transform.PERSPECTIVE,
        coeffs,
        resample=Image.Resampling.BICUBIC,
    )
    ground_tex_p = out_dir / f"{arena_name}_ground_tex.png"
    rectified.save(ground_tex_p, format="PNG")

    # Street backdrop: upper ~78% horizon + buildings/sky from the supplied street photo
    crop_h = max(32, int(round(h * 0.78)))
    backdrop = src_img.crop((0, 0, w, crop_h)).resize((512, 320), Image.Resampling.LANCZOS)
    backdrop_p = out_dir / f"{arena_name}_backdrop.png"
    backdrop.save(backdrop_p, format="PNG")
    return ground_tex_p, backdrop_p


# ---------------------------------------------------------------------------
# Path 4: Real Street Photo Layout Proxy -> Parametric Sidewalk MuJoCo Arena
# ---------------------------------------------------------------------------

def street_photo_to_arena(
    photo_path: str | Path,
    *,
    out_dir: str | Path,
    robot_mjcf_path: str | Path | None = None,
    arena_name: str = "street_photo_arena",
    corridor_length_m: float = 10.0,
    city_preset: str = "singapore_sidewalk",
    depth_estimator: Callable[[np.ndarray], np.ndarray] | None = None,
    render_preview: bool = True,
) -> dict[str, Any]:
    """
    Convert a single-view street photograph into a parametric sidewalk MuJoCo arena layout proxy.

    Image heuristics extracted:
      - Lower-half perspective sidewalk corridor width (central bright/open pavement band vs dark edges)
      - Dark vertical pole / bollard columns in mid-frame -> parametric sidewalk obstacles
      - Wet specular reflection fraction on lower pavement -> low-friction `wet_tile` patches (`mu=0.40..0.46`)

    IMPORTANT LIMITATION (Honest Engineering Note):
      Single-view monocular street photos have fundamental scale and depth ambiguity. Without a
      metric depth estimator or LiDAR scan, object coordinates are an approximate parametric layout
      proxy (Singapore/HK/Tokyo sidewalk geometry) suited for domain-randomized locomotion testing.
      For true metric geometry, supply `depth_estimator` (e.g. Depth-Anything-V2 / Metric3D returning
      `(H, W)` float meters) or use Path 3 (`scan_3d_to_arena`) with an iPhone LiDAR/Polycam `.ply`/`.glb`.
    """
    img_p = Path(photo_path).resolve()
    out_p = Path(out_dir).resolve()
    out_p.mkdir(parents=True, exist_ok=True)

    rgb = np.asarray(Image.open(img_p).convert("RGB"), dtype=np.uint8)
    h, w, _ = rgb.shape
    rf = rgb.astype(np.float32) / 255.0
    lum = 0.299 * rf[:, :, 0] + 0.587 * rf[:, :, 1] + 0.114 * rf[:, :, 2]
    cmax = np.max(rf, axis=2)
    cmin = np.min(rf, axis=2)
    sat = np.where(cmax > 1e-5, (cmax - cmin) / np.maximum(cmax, 1e-5), 0.0)

    # Optional Depth-Anything / Metric3D hook
    depth_map: np.ndarray | None = None
    if depth_estimator is not None:
        dm = np.asarray(depth_estimator(rgb), dtype=np.float32)
        if dm.shape[:2] == (h, w):
            depth_map = dm

    # 1. Estimate lower-half perspective sidewalk corridor width
    r_lo, r_hi = int(0.55 * h), int(0.95 * h)
    lower_lum = lum[r_lo:r_hi, :]
    lower_sat = sat[r_lo:r_hi, :]
    col_lum = lower_lum.mean(axis=0)
    col_sat = lower_sat.mean(axis=0)
    # Pavement pixels are typically moderate-to-bright and low-saturation compared to dark curbs/foliage/walls
    center_med = float(np.median(col_lum[int(0.30 * w) : int(0.70 * w)]))
    pavement_col = (col_lum >= max(0.24, center_med * 0.72)) & (col_sat <= 0.45)

    # Expand outward from image center to find contiguous sidewalk corridor span
    mid_c = w // 2
    left_c = mid_c
    while left_c > 0 and pavement_col[left_c - 1]:
        left_c -= 1
    right_c = mid_c
    while right_c < w - 1 and pavement_col[right_c + 1]:
        right_c += 1
    corridor_frac = float(np.clip((right_c - left_c) / max(float(w), 1.0), 0.25, 0.92))

    preset_widths = {
        "singapore_sidewalk": (1.8, 3.8),
        "hk_arcade": (1.6, 3.2),
        "tokyo_alley": (1.5, 3.4),
    }
    w_min, w_max = preset_widths.get(city_preset, (1.8, 3.8))
    corridor_width_m = round(w_min + (w_max - w_min) * ((corridor_frac - 0.25) / 0.67), 2)
    half_w = 0.5 * corridor_width_m

    # 2. Detect dark vertical pole / obstacle columns in mid-frame
    m_lo, m_hi = int(0.22 * h), int(0.84 * h)
    mid_lum = lum[m_lo:m_hi, :]
    col_profile = mid_lum.mean(axis=0)
    # Local horizontal baseline via wide uniform filter to catch dark vertical poles regardless of exposure
    win = max(11, int(0.14 * w) | 1)
    local_bg = ndimage.uniform_filter1d(col_profile, size=win, mode="nearest")
    dark_col_mask = (local_bg - col_profile) > 0.14
    # Require vertical consistency (low vertical std inside dark column)
    col_std = mid_lum.std(axis=0)
    pole_col_mask = dark_col_mask & (col_std < 0.22)

    # Extract contiguous dark vertical column runs (thin-to-medium poles/pillars)
    pole_runs: list[tuple[int, int]] = []
    c = 0
    while c < w:
        if pole_col_mask[c]:
            c0 = c
            while c < w and pole_col_mask[c]:
                c += 1
            run_w = c - c0
            if max(3, int(0.01 * w)) <= run_w <= int(0.18 * w):
                pole_runs.append((c0, c))
        else:
            c += 1

    obstacles: list[ObstacleSpec] = []
    detected_pole_centers_px: list[int] = []
    for idx, (c0, c1) in enumerate(pole_runs[:8]):
        cc = 0.5 * (c0 + c1)
        detected_pole_centers_px.append(int(round(cc)))
        # Lateral Y: left in photo -> +Y, right in photo -> -Y
        norm_u = (cc / max(float(w - 1), 1.0)) - 0.5  # [-0.5, +0.5]
        y_m = float(np.clip(-norm_u * (corridor_width_m * 1.15), -half_w + 0.18, half_w - 0.18))

        # Estimate forward X from depth_map if available, else bottom-edge perspective anchor
        if depth_map is not None:
            patch_d = depth_map[m_lo:m_hi, c0:c1]
            valid_d = patch_d[np.isfinite(patch_d) & (patch_d > 0.4)]
            x_m = float(np.clip(np.median(valid_d) if len(valid_d) else 3.0 + 1.1 * idx, 1.4, corridor_length_m - 0.8))
        else:
            # Find lowest dark pixel in column -> higher row index means closer to camera
            col_slice = mid_lum[:, c0:c1].mean(axis=1)
            dark_rows = np.where(col_slice < float(local_bg[int(cc)]) - 0.10)[0]
            bot_frac = float(dark_rows[-1]) / max(float(m_hi - m_lo - 1), 1.0) if len(dark_rows) else 0.5
            # Map bottom_frac (1.0=near, 0.0=far) to [1.8 m, corridor_length_m - 1.2 m]
            x_m = float(1.8 + (1.0 - np.clip(bot_frac, 0.0, 1.0)) * max(2.0, corridor_length_m - 3.0))

        # Keep clear of spawn (0, 0)
        if x_m < 1.35 and abs(y_m) < 0.65:
            x_m = 1.65
        rad_m = float(np.clip(((c1 - c0) / max(float(w), 1.0)) * corridor_width_m * 0.45, 0.08, 0.24))
        obstacles.append(
            ObstacleSpec(
                name=f"photo_pole_{idx:02d}",
                x=round(x_m, 3),
                y=round(y_m, 3),
                shape="cylinder",
                radius_m=round(rad_m, 3),
                height_z=2.10 if rad_m < 0.15 else 1.25,
                kind="pole" if rad_m < 0.15 else "bollard",
            )
        )
    obstacles = _resolve_obstacle_overlaps(obstacles)

    # 3. Measure wet specular reflection fraction on lower pavement corridor
    pave_lum = lower_lum[:, left_c : max(left_c + 1, right_c)]
    pave_sat = lower_sat[:, left_c : max(left_c + 1, right_c)]
    specular_mask = (pave_lum > 0.76) & (pave_sat < 0.28)
    wet_fraction = float(np.mean(specular_mask))

    friction_patches: list[FrictionPatchSpec] = []
    if wet_fraction >= 0.08:
        n_patches = 1 if wet_fraction < 0.22 else (2 if wet_fraction < 0.45 else 3)
        wet_mu = round(max(0.36, 0.48 - 0.18 * min(wet_fraction, 0.60)), 3)
        patch_len = round(min(2.6, 1.1 + 2.2 * wet_fraction), 2)
        patch_w = round(min(corridor_width_m * 0.78, 0.9 + 1.4 * wet_fraction), 2)
        for k in range(n_patches):
            px = round(2.2 + k * ((corridor_length_m - 3.6) / max(n_patches, 1)), 2)
            py = round(0.18 * ((-1) ** k) * half_w, 2) if n_patches > 1 else 0.0
            friction_patches.append(
                FrictionPatchSpec(
                    name=f"photo_wet_patch_{k:02d}",
                    x=px,
                    y=py,
                    length_x=patch_len,
                    width_y=patch_w,
                    surface_type="wet_tile",
                    friction=wet_mu,
                )
            )

    # 4. Left & right sidewalk curb edges framing the corridor
    curbs = [
        CurbSpec(
            name="sidewalk_curb_left",
            x=round(0.5 * corridor_length_m, 3),
            y=round(half_w + 0.18, 3),
            length_x=round(corridor_length_m, 3),
            width_y=0.36,
            height_z=0.045,
        ),
        CurbSpec(
            name="sidewalk_curb_right",
            x=round(0.5 * corridor_length_m, 3),
            y=round(-(half_w + 0.18), 3),
            length_x=round(corridor_length_m, 3),
            width_y=0.36,
            height_z=0.045,
        ),
    ]

    uwb_waypoints = [
        (round(corridor_length_m * 0.35, 2), 0.0),
        (round(corridor_length_m * 0.70, 2), 0.0),
        (round(corridor_length_m - 0.8, 2), 0.0),
    ]

    # 5. Extract perspective-rectified ground pavement texture + horizon backdrop directly from photo
    ground_tex_p, backdrop_p = _extract_photo_ground_and_backdrop(
        rgb,
        left_c=left_c,
        right_c=right_c,
        r_lo=r_lo,
        r_hi=r_hi,
        out_dir=out_p,
        arena_name=arena_name,
    )

    depth_mode_note = (
        "Metric depth supplied via custom `depth_estimator` callback (Depth-Anything / Metric3D hook active)."
        if depth_map is not None
        else "Monocular proxy mode (no metric depth model attached): single-view street photos have inherent scale/depth ambiguity. Pass `depth_estimator` (Depth-Anything-V2 / Metric3D) or use `scan_3d_to_arena` with a LiDAR `.ply`/`.glb` for true metric geometry."
    )

    bp = ArenaBlueprint(
        name=arena_name,
        source_kind="street_photo_proxy",
        spawn_xy=(0.0, 0.0),
        bounds_xy=(-1.0, round(corridor_length_m + 0.5, 2), round(-(half_w + 0.8), 2), round(half_w + 0.8, 2)),
        curbs=curbs,
        friction_patches=friction_patches,
        obstacles=obstacles,
        uwb_waypoints_xy=uwb_waypoints,
        ground_texture_path=str(ground_tex_p),
        ground_texture_bounds_xy=(0.0, round(corridor_length_m, 3), round(-half_w, 3), round(half_w, 3)),
        backdrop_image_path=str(backdrop_p),
        backdrop_pos=(round(corridor_length_m + 0.4, 3), 0.0, 2.2),
        backdrop_size_wh=(round(corridor_width_m + 2.6, 3), 4.4),
        notes=[
            f"Parametric '{city_preset}' layout proxy extracted from '{img_p.name}' ({w}x{h} px).",
            f"Estimated sidewalk corridor width={corridor_width_m:.2f} m (lower-frame span={corridor_frac*100:.0f}%), poles={len(obstacles)}, specular wetness={wet_fraction*100:.1f}%.",
            f"Projected perspective-rectified ground texture ({ground_tex_p.name}) + street backdrop ({backdrop_p.name}) directly from photo.",
            depth_mode_note,
        ],
    )

    bp_json = bp.save_json(out_p / f"{arena_name}_blueprint.json")
    compile_meta: dict[str, Any] | None = None
    arena_xml_path: str | None = None
    if robot_mjcf_path is not None:
        arena_xml_p = out_p / f"{arena_name}.xml"
        compile_meta = compile_blueprint_to_mjcf(bp, robot_mjcf_path, arena_xml_p)
        arena_xml_path = str(arena_xml_p)

    preview_png_path: str | None = None
    if render_preview:
        prev_p = out_p / f"{arena_name}_verification.png"
        fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=140)
        fig.patch.set_facecolor("#0b0f17")

        axes[0].imshow(rgb)
        axes[0].axvline(left_c, color="#38bdf8", linestyle="--", linewidth=1.6)
        axes[0].axvline(right_c, color="#38bdf8", linestyle="--", linewidth=1.6)
        axes[0].axhline(r_lo, color="#22c55e", linestyle=":", linewidth=1.2)
        for pc in detected_pole_centers_px:
            axes[0].axvline(pc, color="#f59e0b", linestyle="-", linewidth=1.4, alpha=0.85)
        axes[0].set_title(
            f"Street Photo Analysis (W~{corridor_width_m:.1f}m | Poles={len(obstacles)} | Wet={wet_fraction*100:.0f}%)",
            color="#f0f4f8",
            fontsize=10.5,
            fontweight="bold",
            pad=8,
        )
        axes[0].axis("off")

        _plot_blueprint_topdown(axes[1], bp, f"Parametric Sidewalk Proxy ({city_preset})")
        plt.tight_layout(pad=1.4)
        fig.savefig(prev_p, facecolor=fig.get_facecolor())
        plt.close(fig)
        preview_png_path = str(prev_p)

    return {
        "blueprint": bp,
        "blueprint_json": str(bp_json),
        "arena_xml": arena_xml_path,
        "verification_png": preview_png_path,
        "ground_texture_png": str(ground_tex_p),
        "backdrop_png": str(backdrop_p),
        "analysis": {
            "corridor_width_m": corridor_width_m,
            "corridor_span_fraction": round(corridor_frac, 4),
            "detected_poles_count": len(obstacles),
            "wet_specular_fraction": round(wet_fraction, 4),
            "used_metric_depth": depth_map is not None,
        },
        "compile_meta": compile_meta,
    }
