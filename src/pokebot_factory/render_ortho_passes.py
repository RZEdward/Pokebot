"""
Pokebot Production Factory — Fast Ground-Truth Blender Ortho Passes & Single-Zone Preview

Runs headless inside Blender 5.3 (`< 5 seconds` total for all 3 orthographic views!) to render
lighting- and specular-invariant 3D geometry buffers calibrated 1:1 with `concept_scanner.py`:
  1. `ortho_<view>_matid.png`  — 1-sample flat unlit RGBA Material-ID map (from `concept_palette.json`)
  2. `ortho_<view>_normal.png` — 1-sample Raw World-Space Normal map (exact geometric crease detection!)
  3. `ortho_<view>_clay.png`   — 8-sample Matte-Clay Diffuse pass (specular-free shading & bevel edges!)

Also supports `--zone <zone_id>` for a fast `~15-20s` single-zone Cycles + Ortho diff preview.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Allow importing sibling render_studio when launched by Blender
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import render_studio as rs  # noqa: E402


# Match concept_scanner.py exact metric grid: 1350 px canvas, 1200 px = height_m, floor at row 1280
CANVAS_PX = 1350
ROBOT_SPAN_PX = 1200
FLOOR_ROW = 1280


def _load_canonical_pose(emb_dir: Path) -> dict:
    """Load shared canonical pose (`spec/canonical_pose.json`) mapped cleanly to render_studio joint keys."""
    p_file = emb_dir / "spec" / "canonical_pose.json"
    default_pose = {
        "_root_z": rs.HIP_Z - 0.003,
        "left_hip_roll": 5.8, "right_hip_roll": -5.8,
        "left_hip_yaw": 6.5, "right_hip_yaw": -6.5,
        "left_ankle_roll": -5.8, "right_ankle_roll": 5.8,
        "left_shoulder_roll": 15.5, "right_shoulder_roll": -15.5,
        "left_elbow": -10.0, "right_elbow": -10.0,
        "left_wrist": -32.0, "right_wrist": 32.0,
        "left_d1p": 42.0, "left_d1d": 44.0, "left_d2p": 42.0, "left_d2d": 46.0, "left_d3p": 42.0, "left_d3d": 46.0,
        "right_d1p": 42.0, "right_d1d": 44.0, "right_d2p": 42.0, "right_d2d": 46.0, "right_d3p": 42.0, "right_d3d": 46.0,
    }
    if not p_file.exists():
        return default_pose
    cfg = json.loads(p_file.read_text(encoding="utf-8"))
    jdeg = cfg.get("joints_deg", {})
    pose = dict(default_pose)
    # Map canonical joint names (e.g. left_wrist_roll -> left_wrist, left_digit2_prox -> left_d2p)
    for k, v in jdeg.items():
        if k.endswith("_wrist_roll"):
            pose[k.replace("_wrist_roll", "_wrist")] = float(v)
        elif "_digit" in k:
            side, rest = k.split("_digit", 1)
            d_num = rest[0]
            suf = "p" if "prox" in rest else "d"
            pose[f"{side}_d{d_num}{suf}"] = float(v)
        else:
            pose[k] = float(v)
    return pose


def _slot_to_matid_rgb(mat_name: str, palette: dict) -> tuple[float, float, float]:
    """Map Blender material slot name to exact unlit RGB (0..1) defined in concept_palette.json."""
    low = mat_name.lower()
    mats = palette.get("materials", [])
    by_name = {m["name"]: m for m in mats}

    if "eye" in low:
        m = by_name.get("emissive_white")
    elif "visor" in low:
        m = by_name.get("visor_black")
    elif "silver" in low or "titanium" in low or "chrome" in low or "rod" in low:
        m = by_name.get("metal_bright")
    elif "bellows" in low or "gunmetal" in low or "cnc" in low or "batt" in low or "elec" in low:
        m = by_name.get("joint_dark")
    else:
        m = by_name.get("armor_primary")

    if m is None and mats:
        m = mats[0]
    rgb255 = m.get("matid_rgb", m["ref_rgb"]) if m else [180, 110, 60]
    return (rgb255[0] / 255.0, rgb255[1] / 255.0, rgb255[2] / 255.0)


def _make_unlit_emission(name: str, rgb: tuple[float, float, float]):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_world_normal_mat():
    mat = bpy.data.materials.new("WorldNormalPass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    vmath_mul = nt.nodes.new("ShaderNodeVectorMath")
    vmath_mul.operation = "SCALE"
    vmath_mul.inputs["Scale"].default_value = 0.5
    vmath_add = nt.nodes.new("ShaderNodeVectorMath")
    vmath_add.operation = "ADD"
    vmath_add.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(geom.outputs["Normal"], vmath_mul.inputs[0])
    nt.links.new(vmath_mul.outputs["Vector"], vmath_add.inputs[0])
    nt.links.new(vmath_add.outputs["Vector"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_matte_clay_mat():
    mat = bpy.data.materials.new("MatteClayPass")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.68, 0.68, 0.68, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    return mat


def _setup_ortho_cam(cam, height_m: float, view: str, roi_z: tuple[float, float] | None = None, roi_y: tuple[float, float] | None = None):
    cam.data.type = "ORTHO"
    # Center row = 675; floor row = 1280 -> center Z = (1280 - 675) / 1200 * height_m
    px_per_m = ROBOT_SPAN_PX / height_m
    if roi_z is not None and roi_y is not None:
        z_c = 0.5 * (roi_z[0] + roi_z[1])
        y_c = 0.5 * (roi_y[0] + roi_y[1])
        span = max(roi_z[1] - roi_z[0], roi_y[1] - roi_y[0]) * 1.15
        cam.data.ortho_scale = max(0.18, span)
    else:
        z_c = (FLOOR_ROW - CANVAS_PX * 0.5) / px_per_m
        y_c = 0.0
        cam.data.ortho_scale = CANVAS_PX / px_per_m

    if view == "front":
        rs.aim(cam, (3.2, y_c, z_c), (0.0, y_c, z_c), 85.0)
    elif view == "side":
        rs.aim(cam, (0.0, 3.2, z_c), (0.0, 0.0, z_c), 85.0)
    elif view == "rear":
        rs.aim(cam, (-3.2, -y_c, z_c), (0.0, -y_c, z_c), 85.0)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    emb_dir = Path(argv[0]).resolve()
    zone_only = None
    if "--zone" in argv:
        zone_only = argv[argv.index("--zone") + 1]

    mesh_dir = emb_dir / "build" / "meshes"
    spec_dir = emb_dir / "spec"
    out_dir = emb_dir / "renders" / "ortho_passes"
    out_dir.mkdir(parents=True, exist_ok=True)

    emb_json = spec_dir / "embodiment.json"
    height_m = float(json.loads(emb_json.read_text(encoding="utf-8")).get("height_m", 1.35)) if emb_json.exists() else 1.35
    pal_p = spec_dir / "concept_palette.json"
    palette = json.loads(pal_p.read_text(encoding="utf-8")) if pal_p.exists() else {"materials": []}

    scene, cam, joints, pushrod_pairs = rs.build_robot_scene(mesh_dir, xray=False)
    pose = _load_canonical_pose(emb_dir)
    rs.apply_pose(joints, pushrod_pairs, pose)

    # Hide shadow catcher floor so RGBA silhouette is 100% crisp robot-only!
    for obj in list(scene.objects):
        if obj.type == "MESH" and obj.is_shadow_catcher:
            obj.hide_render = True

    # Snapshot original PBR materials on every mesh object
    mesh_objs = [o for o in scene.objects if o.type == "MESH" and not o.hide_render]
    orig_mats = {o.name: (o.data.materials[0] if len(o.data.materials) else None) for o in mesh_objs}

    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    if zone_only is not None:
        zcfg = next((z for z in palette.get("zones", []) if z["zone_id"] == zone_only), None)
        if zcfg is None:
            raise SystemExit(f"Zone '{zone_only}' not found in concept_palette.json")
        scene.render.resolution_x = 768
        scene.render.resolution_y = 768
        roi_z = tuple(zcfg["z_band_m"])
        roi_y = tuple(zcfg["y_band_m"])
        _setup_ortho_cam(cam, height_m, "front", roi_z=roi_z, roi_y=roi_y)

        # 1) Fast 16-sample Cycles beauty crop
        scene.cycles.samples = 16
        scene.cycles.use_denoising = True
        scene.view_settings.view_transform = "AgX"
        scene.render.filepath = str(out_dir / f"preview_{zone_only}_cycles.png")
        bpy.ops.render.render(write_still=True)

        # 2) 1-sample Ground-Truth Material-ID (Raw = exact 1:1 RGB with zero gamma shift!)
        scene.cycles.samples = 1
        scene.cycles.use_denoising = False
        scene.view_settings.view_transform = "Raw"
        scene.view_settings.look = "None"
        matid_cache = {}
        for o in mesh_objs:
            m_orig = orig_mats[o.name]
            mname = m_orig.name if m_orig else "bronze"
            rgb = _slot_to_matid_rgb(mname, palette)
            if rgb not in matid_cache:
                matid_cache[rgb] = _make_unlit_emission(f"MatID_{len(matid_cache)}", rgb)
            o.data.materials.clear()
            o.data.materials.append(matid_cache[rgb])
        scene.render.filepath = str(out_dir / f"preview_{zone_only}_matid.png")
        bpy.ops.render.render(write_still=True)

        # 3) 1-sample World-Normal
        scene.view_settings.view_transform = "Raw"
        m_norm = _make_world_normal_mat()
        for o in mesh_objs:
            o.data.materials.clear()
            o.data.materials.append(m_norm)
        scene.render.filepath = str(out_dir / f"preview_{zone_only}_normal.png")
        bpy.ops.render.render(write_still=True)
        print(f"[OrthoPasses] Fast preview complete for zone '{zone_only}' -> {out_dir}")
        return

    # Full-body calibrated 1350x1350 RGBA passes for Front, Side, Rear
    scene.render.resolution_x = CANVAS_PX
    scene.render.resolution_y = CANVAS_PX
    views = ("front", "side", "rear")

    # PASS 1: 1-sample Unlit Material-ID (Raw = exact 1:1 matid_rgb with zero gamma/lighting artifacts!)
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "Raw"
    scene.view_settings.look = "None"
    matid_cache = {}
    for o in mesh_objs:
        m_orig = orig_mats[o.name]
        mname = m_orig.name if m_orig else "bronze"
        rgb = _slot_to_matid_rgb(mname, palette)
        if rgb not in matid_cache:
            matid_cache[rgb] = _make_unlit_emission(f"MatID_{len(matid_cache)}", rgb)
        o.data.materials.clear()
        o.data.materials.append(matid_cache[rgb])
    for v in views:
        _setup_ortho_cam(cam, height_m, v)
        scene.render.filepath = str(out_dir / f"ortho_{v}_matid.png")
        bpy.ops.render.render(write_still=True)

    # PASS 2: 1-sample Raw World-Space Normal Map (exact geometric crease detector!)
    scene.view_settings.view_transform = "Raw"
    m_norm = _make_world_normal_mat()
    for o in mesh_objs:
        o.data.materials.clear()
        o.data.materials.append(m_norm)
    for v in views:
        _setup_ortho_cam(cam, height_m, v)
        scene.render.filepath = str(out_dir / f"ortho_{v}_normal.png")
        bpy.ops.render.render(write_still=True)

    # PASS 3: 8-sample Matte-Clay Diffuse (zero metallic specular, clean geometry bevel shading!)
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    m_clay = _make_matte_clay_mat()
    for o in mesh_objs:
        o.data.materials.clear()
        o.data.materials.append(m_clay)
    for v in views:
        _setup_ortho_cam(cam, height_m, v)
        scene.render.filepath = str(out_dir / f"ortho_{v}_clay.png")
        bpy.ops.render.render(write_still=True)

    print(f"[OrthoPasses] Rendered 9 ground-truth RGBA buffers (MatID + Normal + Clay x 3 views) -> {out_dir}")


if __name__ == "__main__":
    main()
