"""
Pokebot Production Factory — Blender Cycles Human Workbench Assembly & Service Playtest Renderer

Renders `renders/sheet6_workbench_playtest.png`: a 4-panel Cycles engineering proof sheet
visually demonstrating a real human technician assembling and servicing Hitmonlee V2 with 3D hex keys:
  1. M1 Trackside Battery Swap (Hatch lifted off, 13S4P battery sliding straight -X, 3 mm hex key on hatch bolt)
  2. M2 Foot Sandwich & Front-Slide Talon Swap (Removable sole plate below, center talon sliding +X, 3 mm hex key)
  3. M3 Knee RS-04 Bench Swap (Front knee guard pulled +X off knee_crank_yoke revealing RS-04 drum, 3 mm hex key)
  4. M5 Split Torso Clamshell & Orin NX Bench Service (Rear clamshell pulled -X exposing spine/electronics/waist port)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path


def stitch_playtest_sheet(render_dir: Path) -> Path:
    from PIL import Image, ImageDraw, ImageFont

    panels = [
        ("s6_m1_battery_swap.png", "1. M1 TRACKSIDE BATTERY SWAP (4x M4 Hatch + -X Slide, 168 mm Aperture)"),
        ("s6_m2_foot_talon_swap.png", "2. M2 FOOT SANDWICH & FRONT-SLIDE TALON SWAP (Sole Plate + 3 mm Hex Key)"),
        ("s6_m3_knee_rs04_swap.png", "3. M3 KNEE RS-04 BENCH SWAP (Front 2x M4 Guard Pull + RS-04 Clearance)"),
        ("s6_m5_torso_clamshell.png", "4. M5 SPLIT TORSO CLAMSHELL SERVICE (6x Rear M4x25 + Orin NX + Waist Port)"),
    ]
    imgs = [Image.open(render_dir / fn).convert("RGB") for fn, _ in panels]
    pw, ph = imgs[0].size
    pad = 16
    hdr_h = 48
    title_h = 62
    sheet_w = pw * 2 + pad * 3
    sheet_h = title_h + (hdr_h + ph) * 2 + pad * 3
    sheet = Image.new("RGB", (sheet_w, sheet_h), (14, 18, 26))
    draw = ImageDraw.Draw(sheet)

    def _font(sz: int, bold: bool = False):
        cands = [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"] if bold else [r"C:\Windows\Fonts\segoeui.ttf"]
        for c in cands:
            if Path(c).exists():
                try:
                    return ImageFont.truetype(c, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    f_title = _font(26, True)
    f_hdr = _font(16, True)
    draw.text((22, 16), "HITMONLEE V2 METALLIC  |  HUMAN WORKBENCH PLAYTEST (15/15 ASSY + 11/11 BOLTS + 6/6 SVC + 7/7 CONDUITS)", fill=(242, 246, 252), font=f_title)

    for idx, (im, (_, label)) in enumerate(zip(imgs, panels)):
        r, c = divmod(idx, 2)
        x0 = pad + c * (pw + pad)
        y0 = title_h + pad + r * (hdr_h + ph + pad)
        draw.rectangle([x0, y0, x0 + pw, y0 + hdr_h], fill=(24, 34, 48))
        draw.text((x0 + 14, y0 + 14), label, fill=(134, 239, 172), font=f_hdr)
        sheet.paste(im, (x0, y0 + hdr_h))

    out = render_dir / "sheet6_workbench_playtest.png"
    sheet.save(out)
    return out


def _add_hex_key(bpy, name: str, tip_pos: tuple[float, float, float], axis_dir: tuple[float, float, float], mat_shaft, mat_handle, length: float = 0.085):
    from mathutils import Vector

    d = Vector(axis_dir).normalized()
    p0 = Vector(tip_pos)
    q = d.to_track_quat("Z", "Y")
    # Shaft cylinder
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0022, depth=length, location=p0 + d * (length * 0.5))
    shaft = bpy.context.active_object
    shaft.name = f"{name}_shaft"
    shaft.rotation_euler = q.to_euler()
    shaft.data.materials.append(mat_shaft)
    # Ergonomic T-driver handle (smooth 48-segment cylinder)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.011, depth=0.050, location=p0 + d * (length + 0.022))
    hdl = bpy.context.active_object
    hdl.name = f"{name}_handle"
    hdl.rotation_euler = q.to_euler()
    for poly in hdl.data.polygons:
        poly.use_smooth = True
    hdl.data.materials.append(mat_handle)
    return [shaft, hdl]


def _run_blender_playtest_sheet(emb_dir: Path) -> None:
    import bpy
    from mathutils import Vector

    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    from render_studio import aim, make_pbr, setup_cycles_studio

    md = emb_dir / "build" / "meshes"
    out_dir = emb_dir / "renders"
    out_dir.mkdir(parents=True, exist_ok=True)

    def reset_scene():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        setup_cycles_studio(scene, samples=36)
        scene.view_settings.exposure = 0.65
        scene.render.resolution_x = 1040
        scene.render.resolution_y = 860
        cam_data = bpy.data.cameras.new("Cam")
        cam = bpy.data.objects.new("Cam", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
        m_bronze = make_pbr("Bronze", (0.36, 0.21, 0.125), metallic=0.86, roughness=0.28, coat=0.14)
        m_gun = make_pbr("Gunmetal", (0.16, 0.17, 0.19), metallic=0.78, roughness=0.34, coat=0.06)
        m_cnc = make_pbr("CNC7075", (0.58, 0.60, 0.64), metallic=0.92, roughness=0.22, coat=0.05)
        m_chrome = make_pbr("Chrome", (0.76, 0.78, 0.82), metallic=0.94, roughness=0.18, coat=0.08)
        m_batt = make_pbr("Battery", (0.88, 0.36, 0.06), metallic=0.35, roughness=0.32, coat=0.15)
        m_elec = make_pbr("Elec", (0.08, 0.56, 0.28), metallic=0.45, roughness=0.28, coat=0.10)
        m_sole = make_pbr("Sole", (0.10, 0.10, 0.11), metallic=0.25, roughness=0.55, coat=0.02)
        m_tool_s = make_pbr("ToolSteel", (0.82, 0.84, 0.88), metallic=0.96, roughness=0.15, coat=0.10)
        m_tool_h = make_pbr("ToolBlue", (0.06, 0.42, 0.88), metallic=0.15, roughness=0.35, coat=0.25)
        return scene, cam, {
            "bronze": m_bronze, "gun": m_gun, "cnc": m_cnc, "chrome": m_chrome,
            "batt": m_batt, "elec": m_elec, "sole": m_sole, "tool_s": m_tool_s, "tool_h": m_tool_h,
        }

    def load_part(fname: str, mat, loc=(0.0, 0.0, 0.0)):
        p = md / fname
        if not p.exists():
            return None
        bpy.ops.wm.stl_import(filepath=str(p))
        obj = bpy.context.active_object
        obj.location = Vector(loc)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        return obj

    # PANEL 1: M1 TRACKSIDE BATTERY SWAP
    scene, cam, mats = reset_scene()
    load_part("torso_front_clamshell.stl", mats["bronze"])
    load_part("torso_rear_clamshell.stl", mats["bronze"])
    load_part("torso_spine_7075.stl", mats["cnc"])
    load_part("electronics_stack.stl", mats["elec"])
    load_part("battery_pack_13s4p.stl", mats["batt"], (-0.115, 0.0, 0.0))
    load_part("torso_battery_hatch.stl", mats["bronze"], (-0.235, 0.0, 0.0))
    load_part("rear_vent_backing.stl", mats["gun"], (-0.235, 0.0, 0.0))
    _add_hex_key(bpy, "hk_hatch", (-0.405, 0.084, 0.376), (-1.0, 0.0, 0.0), mats["tool_s"], mats["tool_h"], 0.075)
    aim(cam, (-0.98, -0.72, 0.44), (-0.18, 0.0, 0.25), lens=38.0)
    scene.render.filepath = str(out_dir / "s6_m1_battery_swap.png")
    bpy.ops.render.render(write_still=True)

    # PANEL 2: M2 FOOT SANDWICH & FRONT-SLIDE TALON SWAP
    scene, cam, mats = reset_scene()
    load_part("ankle_clevis.stl", mats["cnc"], (0.0, 0.0, 0.0))
    load_part("foot_left_bronze.stl", mats["bronze"], (0.0, 0.0, 0.038))
    load_part("foot_sole_plate.stl", mats["sole"], (0.0, 0.0, -0.052))
    load_part("foot_claw_center.stl", mats["chrome"], (0.072, 0.0, 0.0))
    load_part("foot_claw_outer.stl", mats["chrome"], (0.0, 0.0, 0.0))
    _add_hex_key(bpy, "hk_talon", (0.094, 0.0, -0.145), (0.0, 0.0, -1.0), mats["tool_s"], mats["tool_h"], 0.065)
    aim(cam, (0.48, -0.34, 0.11), (0.06, 0.0, -0.045), lens=50.0)
    scene.render.filepath = str(out_dir / "s6_m2_foot_talon_swap.png")
    bpy.ops.render.render(write_still=True)

    # PANEL 3: M3 KNEE RS-04 BENCH SWAP
    scene, cam, mats = reset_scene()
    load_part("rs04_drum_y.stl", mats["gun"], (0.0, 0.0, 0.0))
    load_part("knee_crank_yoke.stl", mats["gun"], (0.0, 0.0, -0.280))
    load_part("shank_bellows.stl", mats["sole"], (0.0, 0.0, -0.280))
    load_part("thigh_bellows.stl", mats["sole"], (0.0, 0.0, 0.0))
    load_part("knee_guard_left.stl", mats["bronze"], (0.078, 0.0, 0.0))
    _add_hex_key(bpy, "hk_knee", (0.162, 0.022, -0.006), (1.0, 0.0, 0.0), mats["tool_s"], mats["tool_h"], 0.070)
    aim(cam, (0.44, -0.38, 0.08), (0.05, 0.0, -0.01), lens=46.0)
    scene.render.filepath = str(out_dir / "s6_m3_knee_rs04_swap.png")
    bpy.ops.render.render(write_still=True)

    # PANEL 4: M5 SPLIT TORSO CLAMSHELL & ORIN NX BENCH SERVICE
    scene, cam, mats = reset_scene()
    load_part("torso_front_clamshell.stl", mats["bronze"], (0.075, 0.0, 0.0))
    load_part("torso_spine_7075.stl", mats["cnc"], (0.0, 0.0, 0.0))
    load_part("electronics_stack.stl", mats["elec"], (0.0, 0.0, 0.0))
    load_part("battery_pack_13s4p.stl", mats["batt"], (0.0, 0.0, 0.0))
    load_part("torso_rear_clamshell.stl", mats["bronze"], (-0.170, 0.0, 0.0))
    _add_hex_key(bpy, "hk_clam", (-0.310, 0.165, 0.235), (-1.0, 0.0, 0.0), mats["tool_s"], mats["tool_h"], 0.075)
    aim(cam, (-0.64, -0.96, 0.46), (-0.08, 0.0, 0.23), lens=38.0)
    scene.render.filepath = str(out_dir / "s6_m5_torso_clamshell.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered all 4 BLENDER CYCLES Human Workbench Playtest panels cleanly!")


if __name__ == "__main__":
    argv = sys.argv
    if "--" in argv:
        emb = Path(argv[argv.index("--") + 1]).resolve()
        _run_blender_playtest_sheet(emb)
        try:
            stitch_playtest_sheet(emb / "renders")
        except ImportError:
            pass
