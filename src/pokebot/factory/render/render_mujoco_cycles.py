"""Tier 1B — MuJoCo Physics -> Blender Cycles Photorealistic Replay Bridge (`render_mujoco_cycles.py`).

Records exact 500 Hz MuJoCo simulation trajectories (`geom_xpos`, `geom_xmat` for all visual CAD
meshes + dynamic arena props such as stairs, landing pads, and swinging punching bags) into a
compact `.npz` bundle, then renders that exact physical rollout inside headless Blender 5.3 Cycles
with satin-bronze metallic clearcoat, dark gunmetal CNC, carbon bellows, glowing AMOLED eyes,
and studio softbox lighting.

Reusable across all 151 robot embodiments (`embodiments/<robot_id>/`) with zero manual bone rigging.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import numpy as np


DEFAULT_BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")


def _parse_visual_and_prop_geoms(xml_path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Parse visual CAD mesh geoms and arena primitive prop geoms from a compiled MJCF."""
    tree = ET.parse(str(xml_path))
    root = tree.getroot()
    compiler = root.find("compiler")
    meshdir = compiler.attrib.get("meshdir", ".") if compiler is not None else "."
    base_dir = (xml_path.parent / meshdir).resolve()

    mesh_files: dict[str, Path] = {}
    for m_el in root.findall(".//asset/mesh"):
        mname = m_el.get("name", "")
        mfile = m_el.get("file", "")
        if mname and mfile:
            p = Path(mfile)
            if not p.is_absolute():
                p = (base_dir / mfile).resolve()
            # Prefer high-res STL in meshes/ over decimated .obj in meshes_vis_lod/ for Cycles!
            if p.suffix.lower() == ".obj" and "meshes_vis_lod" in p.as_posix():
                hi_stl = p.parent.parent / "meshes" / f"{p.stem}.stl"
                if hi_stl.exists():
                    p = hi_stl
            mesh_files[mname] = p

    vis_geoms: list[dict[str, Any]] = []
    prop_geoms: list[dict[str, Any]] = []

    robot_body_names: set[str] = set()
    pelvis_el = root.find(".//worldbody//body[@name='pelvis']")
    if pelvis_el is not None:
        for b in pelvis_el.iter("body"):
            if b.get("name"):
                robot_body_names.add(b.get("name", ""))

    # Walk worldbody tracking parent body name so STL vertices use exact T_body @ T_geom_xml
    # (never MuJoCo's internal mesh principal-axis recentering!).
    def _walk_body(el: ET.Element, body_name: str) -> None:
        for child in list(el):
            if child.tag == "body":
                _walk_body(child, child.get("name", body_name))
            elif child.tag == "geom":
                gname = child.get("name", "")
                gtype = child.get("type", "sphere")
                group = int(child.get("group", "0"))
                if gname == "floor" or gtype == "plane":
                    continue
                if group >= 3 or gname.startswith("col_"):
                    continue
                pos_l = [float(x) for x in child.get("pos", "0 0 0").split()]
                quat_l = [float(x) for x in child.get("quat", "1 0 0 0").split()]
                mesh_ref = child.get("mesh", "")
                if gtype == "mesh" and mesh_ref and mesh_ref in mesh_files:
                    stl_p = mesh_files[mesh_ref]
                    if stl_p.exists():
                        vis_geoms.append(
                            {
                                "name": gname,
                                "body_name": body_name,
                                "pos": pos_l,
                                "quat": quat_l,
                                "mesh_name": mesh_ref,
                                "file": stl_p.as_posix(),
                                "material": child.get("material", "bronze"),
                                "rgba": child.get("rgba", ""),
                            }
                        )
                elif gtype in {"box", "cylinder", "capsule", "sphere"} and gname:
                    prop_geoms.append(
                        {
                            "name": gname,
                            "body_name": body_name,
                            "type": gtype,
                            "size": [float(x) for x in child.get("size", "0.1 0.1 0.1").split()],
                            "material": child.get("material", ""),
                            "rgba": [float(x) for x in child.get("rgba", "0.35 0.38 0.44 1.0").split()],
                        }
                    )

    wb = root.find("worldbody")
    if wb is not None:
        _walk_body(wb, "world")

    return vis_geoms, prop_geoms


def export_mujoco_replay_bundle(
    xml_path: str | Path,
    qpos_frames: list[np.ndarray] | np.ndarray,
    out_bundle_npz: str | Path,
    *,
    fps: int = 24,
    title: str = "Hitmonlee V2 — MuJoCo Physics Replay (Cycles)",
    subtitle: str = "500 Hz MuJoCo Physics -> Blender Cycles Photorealistic Render",
    camera_mode: str = "three_quarter",
    lighting_theme: str = "studio",
    eye_rgb: tuple[float, float, float] = (0.92, 0.96, 1.0),
) -> Path:
    """Evaluate exact MuJoCo FK across `qpos_frames` and write a self-contained Cycles replay `.npz`."""
    import mujoco

    xml_p = Path(xml_path).resolve()
    out_p = Path(out_bundle_npz).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    model = mujoco.MjModel.from_xml_path(str(xml_p))
    data = mujoco.MjData(model)

    vis_geoms, prop_geoms = _parse_visual_and_prop_geoms(xml_p)
    vis_bids = [
        0 if g["body_name"] == "world" else mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, g["body_name"])
        for g in vis_geoms
    ]
    valid_vis = [(g, bid) for g, bid in zip(vis_geoms, vis_bids) if bid >= 0]
    vis_geoms = [g for g, _ in valid_vis]
    vis_bids = [bid for _, bid in valid_vis]

    # Precompute local geom (pos, R_local) in parent body frame (bypassing MuJoCo mesh recentering!)
    vis_local_pos = [np.asarray(g["pos"], dtype=np.float64) for g in vis_geoms]
    vis_local_rot = []
    for g in vis_geoms:
        rl = np.empty(9, dtype=np.float64)
        mujoco.mju_quat2Mat(rl, np.asarray(g["quat"], dtype=np.float64))
        vis_local_rot.append(rl.reshape(3, 3))

    prop_gids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, g["name"]) for g in prop_geoms]
    valid_prop = [(g, gid) for g, gid in zip(prop_geoms, prop_gids) if gid >= 0]
    prop_geoms = [g for g, _ in valid_prop]
    prop_gids = [gid for _, gid in valid_prop]

    pelvis_bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "pelvis")
    q_arr = np.asarray(qpos_frames, dtype=np.float64)
    n_t = int(len(q_arr))
    n_v = len(vis_bids)
    n_p = len(prop_gids)

    vis_xpos = np.zeros((n_t, n_v, 3), dtype=np.float32)
    vis_xmat = np.zeros((n_t, n_v, 9), dtype=np.float32)
    prop_xpos = np.zeros((n_t, max(1, n_p), 3), dtype=np.float32)
    prop_xmat = np.zeros((n_t, max(1, n_p), 9), dtype=np.float32)
    com_pos = np.zeros((n_t, 3), dtype=np.float32)

    for ti in range(n_t):
        nq = min(model.nq, q_arr.shape[1])
        data.qpos[:nq] = q_arr[ti, :nq]
        data.qvel[:] = 0.0
        mujoco.mj_forward(model, data)
        if pelvis_bid >= 0:
            com_pos[ti] = data.xpos[pelvis_bid]
        for gi, bid in enumerate(vis_bids):
            rb = data.xmat[bid].reshape(3, 3)
            pb = data.xpos[bid]
            vis_xpos[ti, gi] = pb + rb @ vis_local_pos[gi]
            vis_xmat[ti, gi] = (rb @ vis_local_rot[gi]).reshape(9)
        for pi, gid in enumerate(prop_gids):
            prop_xpos[ti, pi] = data.geom_xpos[gid]
            prop_xmat[ti, pi] = data.geom_xmat[gid]

    meta = {
        "xml_path": xml_p.as_posix(),
        "fps": int(fps),
        "title": title,
        "subtitle": subtitle,
        "camera_mode": camera_mode,
        "lighting_theme": lighting_theme,
        "eye_rgb": list(eye_rgb),
        "vis_geoms": vis_geoms,
        "prop_geoms": prop_geoms,
    }
    np.savez_compressed(
        str(out_p),
        meta_json=np.array(json.dumps(meta)),
        vis_xpos=vis_xpos,
        vis_xmat=vis_xmat,
        prop_xpos=prop_xpos,
        prop_xmat=prop_xmat,
        com_pos=com_pos,
    )
    return out_p


def render_cycles_replay_video(
    bundle_npz: str | Path,
    out_mp4: str | Path,
    *,
    width: int = 1280,
    height: int = 720,
    samples: int = 24,
    frame_stride: int = 1,
    blender_exe: str | Path = DEFAULT_BLENDER_EXE,
) -> tuple[Path, Path]:
    """Invoke headless Blender 5.3 Cycles to render a recorded MuJoCo replay bundle into MP4 + strip."""
    bundle_p = Path(bundle_npz).resolve()
    out_p = Path(out_mp4).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    frames_dir = out_p.parent / f"_tmp_cycles_{out_p.stem}"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("frame_*.png"):
        old.unlink()

    cmd = [
        str(blender_exe),
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        "--bundle",
        str(bundle_p),
        "--frames-dir",
        str(frames_dir),
        "--width",
        str(int(width)),
        "--height",
        str(int(height)),
        "--samples",
        str(int(samples)),
        "--stride",
        str(int(frame_stride)),
    ]
    res = subprocess.run(cmd, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Blender Cycles replay render failed with exit code {res.returncode}")

    return _encode_replay_mp4(bundle_p, frames_dir, out_p, stride=frame_stride)


def _encode_replay_mp4(bundle_p: Path, frames_dir: Path, out_mp4: Path, *, stride: int = 1) -> tuple[Path, Path]:
    import imageio.v2 as imageio
    from PIL import Image, ImageDraw, ImageFont

    z = np.load(str(bundle_p), allow_pickle=False)
    meta = json.loads(str(z["meta_json"]))
    fps = max(8, int(round(int(meta.get("fps", 24)) / max(1, stride))))
    title = str(meta.get("title", "Hitmonlee V2 — Cycles Physics Replay"))
    subtitle = str(meta.get("subtitle", ""))

    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        raise FileNotFoundError(f"No Cycles replay frames found in {frames_dir}")

    def _font(sz: int, bold: bool = False):
        cands = [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"] if bold else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
        for c in cands:
            if Path(c).exists():
                try:
                    return ImageFont.truetype(c, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    f_title = _font(17, bold=True)
    f_sub = _font(14, bold=False)

    strip_png = out_mp4.with_name(f"{out_mp4.stem}_strip.png")
    picks = sorted({0, len(frames) // 3, (2 * len(frames)) // 3, len(frames) - 1})
    kf_imgs: list[Image.Image] = []

    with imageio.get_writer(str(out_mp4), fps=fps, codec="libx264", quality=8, macro_block_size=16) as writer:
        for i, fp in enumerate(frames):
            im = Image.open(fp).convert("RGBA")
            ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(ov)
            dr.rounded_rectangle([(18, 16), (min(im.width - 18, 690), 68)], radius=8, fill=(10, 14, 22, 185), outline=(232, 168, 107, 150))
            dr.text((32, 22), title, fill=(242, 200, 145, 255), font=f_title)
            if subtitle:
                dr.text((32, 44), subtitle, fill=(214, 226, 244, 240), font=f_sub)
            comp = Image.alpha_composite(im, ov).convert("RGB")
            writer.append_data(np.asarray(comp))
            if i in picks:
                kf_imgs.append(comp)

    if kf_imgs:
        tw, th = 640, 360
        strip = Image.new("RGB", (tw * len(kf_imgs), th), (8, 10, 14))
        for k, kimg in enumerate(kf_imgs):
            strip.paste(kimg.resize((tw, th), Image.Resampling.LANCZOS), (k * tw, 0))
        strip.save(strip_png)

    # Clean up temporary PNG frames to keep repo tidy
    for fp in frames:
        fp.unlink(missing_ok=True)
    try:
        frames_dir.rmdir()
    except OSError:
        pass

    return out_mp4, strip_png


# ==============================================================================
# BLENDER HEADLESS CYCLES WORKER (invoked via `blender --background --python`)
# ==============================================================================
def _blender_main() -> None:
    import bpy
    from mathutils import Matrix, Vector

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []

    def _arg(flag: str, default: str = "") -> str:
        if flag in argv:
            i = argv.index(flag)
            if i + 1 < len(argv):
                return argv[i + 1]
        return default

    bundle_p = Path(_arg("--bundle"))
    frames_dir = Path(_arg("--frames-dir"))
    width = int(_arg("--width", "1280"))
    height = int(_arg("--height", "720"))
    samples = int(_arg("--samples", "24"))
    stride = max(1, int(_arg("--stride", "1")))

    z = np.load(str(bundle_p), allow_pickle=False)
    meta = json.loads(str(z["meta_json"]))
    vis_xpos = z["vis_xpos"]
    vis_xmat = z["vis_xmat"]
    prop_xpos = z["prop_xpos"]
    prop_xmat = z["prop_xmat"]
    com_pos = z["com_pos"]

    vis_geoms = meta["vis_geoms"]
    prop_geoms = meta["prop_geoms"]
    lighting_theme = meta.get("lighting_theme", "studio")
    eye_rgb = meta.get("eye_rgb", [0.92, 0.96, 1.0])

    # Clear default scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    # Studio PBR material library matching Hitmonlee V2 locked Cycles materials
    def _mk_pbr(name: str, rgba, metallic: float, roughness: float, coat: float = 0.0, emission: float = 0.0):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
        if emission > 0.0:
            bsdf.inputs["Emission Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission
        return mat

    mats = {
        "bronze": _mk_pbr("bronze", (0.285, 0.145, 0.088), metallic=0.84, roughness=0.28, coat=0.35),
        "gunmetal": _mk_pbr("gunmetal", (0.095, 0.105, 0.120), metallic=0.88, roughness=0.25, coat=0.15),
        "bellows": _mk_pbr("bellows", (0.070, 0.068, 0.066), metallic=0.25, roughness=0.46),
        "silver_bellows": _mk_pbr("silver_bellows", (0.115, 0.110, 0.105), metallic=0.45, roughness=0.36),
        "chrome": _mk_pbr("chrome", (0.76, 0.78, 0.82), metallic=0.96, roughness=0.14, coat=0.20),
        "visor_black": _mk_pbr("visor_black", (0.010, 0.012, 0.018), metallic=0.12, roughness=0.05, coat=0.85),
        "eye_white": _mk_pbr("eye_white", eye_rgb, metallic=0.0, roughness=0.08, emission=7.5),
    }

    # Studio reflective dark-slate floor
    bpy.ops.mesh.primitive_plane_add(size=36.0, location=(0.0, 0.0, 0.0))
    floor_obj = bpy.context.active_object
    floor_obj.name = "studio_floor"
    m_floor = _mk_pbr("studio_floor_mat", (0.032, 0.036, 0.044), metallic=0.15, roughness=0.24, coat=0.25)
    floor_obj.data.materials.append(m_floor)

    # World background & 3-point softbox lighting
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if lighting_theme == "night":
        bg.inputs["Color"].default_value = (0.015, 0.020, 0.032, 1.0)
        bg.inputs["Strength"].default_value = 0.45
    else:
        bg.inputs["Color"].default_value = (0.060, 0.072, 0.095, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    def _add_area(name: str, loc, target, energy: float, size: float, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        d = Vector(target) - lo.location
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return lo

    _add_area("key_softbox", (3.2, -2.6, 3.8), (0.0, 0.0, 0.72), 480.0, 2.4, (1.0, 0.94, 0.86))
    _add_area("fill_softbox", (-2.6, 3.2, 2.8), (0.0, 0.0, 0.72), 210.0, 3.0, (0.82, 0.90, 1.0))
    _add_area("rim_kicker", (-2.8, -1.8, 2.5), (0.0, 0.0, 0.85), 320.0, 1.6, (0.76, 0.88, 1.0))

    # Import unique STL meshes once & instantiate one Blender object per MuJoCo visual geom
    mesh_cache: dict[str, Any] = {}
    vis_objs: list[Any] = []
    for gi, gspec in enumerate(vis_geoms):
        fpath = gspec["file"]
        if fpath not in mesh_cache:
            bpy.ops.wm.stl_import(filepath=fpath)
            imp = bpy.context.active_object
            for poly in imp.data.polygons:
                poly.use_smooth = True
            mesh_data = imp.data
            bpy.data.objects.remove(imp, do_unlink=True)
            mesh_cache[fpath] = mesh_data
        mesh_data = mesh_cache[fpath].copy()
        obj = bpy.data.objects.new(f"vis_{gi:03d}_{gspec['name']}", mesh_data)
        scene.collection.objects.link(obj)
        mat = mats.get(gspec["material"], mats["bronze"])
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        vis_objs.append(obj)

    # Create primitive meshes for arena props (stairs, landing pad, swinging punching bag, obstacles)
    prop_objs: list[Any] = []
    for pi, pspec in enumerate(prop_geoms):
        ptype = pspec["type"]
        sz = pspec["size"]
        rgba = pspec.get("rgba", [0.35, 0.38, 0.44, 1.0])
        if ptype == "box":
            bpy.ops.mesh.primitive_cube_add(size=2.0)
            pobj = bpy.context.active_object
            pobj.scale = (sz[0], sz[1], sz[2])
        elif ptype == "cylinder":
            r = sz[0]
            hh = sz[1] if len(sz) > 1 else sz[0]
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=2.0 * hh, vertices=32)
            pobj = bpy.context.active_object
        elif ptype == "capsule":
            r = sz[0]
            hh = sz[1] if len(sz) > 1 else sz[0]
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=2.0 * (hh + r), vertices=28)
            pobj = bpy.context.active_object
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=sz[0], segments=24, ring_count=16)
            pobj = bpy.context.active_object
        pobj.name = f"prop_{pi:03d}_{pspec['name']}"
        pmat = _mk_pbr(f"pmat_{pi}", rgba, metallic=0.12, roughness=0.45, coat=0.10)
        pobj.data.materials.append(pmat)
        prop_objs.append(pobj)

    # Camera setup (smooth COM tracking!)
    cam_data = bpy.data.cameras.new("ReplayCam")
    cam_data.lens = 40.0
    cam = bpy.data.objects.new("ReplayCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def _set_world_xform(obj, pos3, mat9, scale3=None):
        m = Matrix(
            (
                (float(mat9[0]), float(mat9[1]), float(mat9[2]), float(pos3[0])),
                (float(mat9[3]), float(mat9[4]), float(mat9[5]), float(pos3[1])),
                (float(mat9[6]), float(mat9[7]), float(mat9[8]), float(pos3[2])),
                (0.0, 0.0, 0.0, 1.0),
            )
        )
        if scale3 is not None:
            sm = Matrix.Diagonal((scale3[0], scale3[1], scale3[2], 1.0))
            m = m @ sm
        obj.matrix_world = m

    prop_scales = [
        (p["size"][0], p["size"][1], p["size"][2]) if p["type"] == "box" else None
        for p in prop_geoms
    ]

    n_t = int(vis_xpos.shape[0])
    cam_mode = meta.get("camera_mode", "three_quarter")
    out_idx = 0
    for ti in range(0, n_t, stride):
        for gi, obj in enumerate(vis_objs):
            _set_world_xform(obj, vis_xpos[ti, gi], vis_xmat[ti, gi])
        for pi, pobj in enumerate(prop_objs):
            _set_world_xform(pobj, prop_xpos[ti, pi], prop_xmat[ti, pi], prop_scales[pi])

        cx, cy, cz = float(com_pos[ti, 0]), float(com_pos[ti, 1]), max(0.58, float(com_pos[ti, 2]))
        if cam_mode == "side":
            cam.location = Vector((cx + 0.15, cy - 3.35, 0.88))
        elif cam_mode == "front":
            cam.location = Vector((cx + 3.25, cy - 0.55, 0.90))
        else:
            cam.location = Vector((cx + 2.65, cy - 2.25, 0.96))
        tgt = Vector((cx, cy, 0.67))
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()

        scene.render.filepath = str(frames_dir / f"frame_{out_idx:04d}.png")
        bpy.ops.render.render(write_still=True)
        out_idx += 1


if __name__ == "__main__":
    if "--bundle" in sys.argv:
        _blender_main()
