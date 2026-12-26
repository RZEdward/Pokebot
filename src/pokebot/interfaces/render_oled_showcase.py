"""Render real Blender 5.3 Cycles photos & animated MP4 of Hitmonlee #106's On-Body Displays.

Shows BOTH physical OLED/AMOLED screens seated flush on Hitmonlee's actual 3D satin-bronze metallic CAD body:
  1. Front Visor: 2x Waveshare 2.41" Living AMOLED Eyes (450x600, 36.7x49.0 mm active, behind visor_left / visor_right)
     cycling Wake Ramp -> Canon U-Eyes (Blink & Gaze) -> UwU Hearts -> Hayyaa Fierce -> Qwen Thinking EQ.
  2. Rear Upper Torso: 1x Waveshare 1.5" 128x128 Dead-Front Stealth RGB OLED mounted rigidly on the fixed
     stationary internal carrier (`rear_oled_module_fixed`, Z=338 mm, strictly above battery bay) viewing
     through the passive flush smoked hatch window (`rear_oled_window_smoked`), cycling
     Stealth Off -> Status HUD (88% / 38C / 5G+UWB) -> Wi-Fi Setup QR -> Bilingual Card -> Voice EQ.

Outputs:
  - showcase/106_hitmonlee/01_hero_renders/106_hitmonlee__lowlight__cycles__onbody_oled_screens.png
  - showcase/106_hitmonlee/01_hero_renders/106_hitmonlee__lowlight__cycles__onbody_oled_demo.mp4
"""

from __future__ import annotations

import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")


def _load_font(size: int):
    from PIL import ImageFont

    for p in (r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _render_qr_oled_bitmap(width: int = 256, height: int = 256) -> np.ndarray:
    """Crisp 128x128-style Wi-Fi onboarding QR bitmap matching pokebot.hri.pixel_display."""
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (width, height), (4, 6, 10))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, width, int(height * 0.16)], fill=(18, 24, 38))
    dr.text((int(width * 0.16), int(height * 0.03)), "WI-FI SETUP", fill=(235, 190, 140), font=_load_font(int(height * 0.095)))
    pad = int(width * 0.10)
    top = int(height * 0.19)
    size = min(width - 2 * pad, height - top - int(height * 0.06))
    dr.rectangle([pad, top, pad + size, top + size], fill=(248, 248, 250))

    n = 15
    cell = size / n
    def _finder(r0: int, c0: int) -> None:
        for r in range(5):
            for c in range(5):
                on = (r in (0, 4) or c in (0, 4) or (1 < r < 3 and 1 < c < 3))
                if on:
                    x0 = pad + int((c0 + c) * cell)
                    y0 = top + int((r0 + r) * cell)
                    dr.rectangle([x0, y0, int(x0 + cell + 0.6), int(y0 + cell + 0.6)], fill=(10, 10, 14))

    _finder(1, 1)
    _finder(1, n - 6)
    _finder(n - 6, 1)
    pattern = [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 0, 1, 0]
    for r in range(1, n - 1):
        for c in range(1, n - 1):
            in_tl = r < 7 and c < 7
            in_tr = r < 7 and c >= n - 7
            in_bl = r >= n - 7 and c < 7
            if in_tl or in_tr or in_bl:
                continue
            if pattern[(r * 11 + c * 7) % len(pattern)]:
                x0 = pad + int(c * cell)
                y0 = top + int(r * cell)
                dr.rectangle([x0, y0, int(x0 + cell + 0.6), int(y0 + cell + 0.6)], fill=(10, 10, 14))
    return np.asarray(im, dtype=np.uint8)


def _save_eye_rgba(rgb: np.ndarray, out_path: Path) -> None:
    """Convert RGB eye bitmap into RGBA where black pixels are transparent (clean over dark visor)."""
    from PIL import Image

    lum = np.max(rgb, axis=2)
    alpha = np.clip((lum.astype(np.float32) - 10.0) * 6.0, 0.0, 255.0).astype(np.uint8)
    rgba = np.dstack([rgb, alpha])
    Image.fromarray(rgba, mode="RGBA").save(out_path)


def _prepare_textures(tex_dir: Path) -> dict[str, list[Path]]:
    """Pre-render crisp PNG frames directly from `pokebot.hri.pixel_display` before invoking Blender."""
    from PIL import Image
    from pokebot.hri.pixel_display import (
        EyePixelMode,
        RearPixelMode,
        render_eye_oled_bitmap,
        render_rear_matrix_bitmap,
    )

    tex_dir.mkdir(parents=True, exist_ok=True)

    # 1. Static Hero Sheet textures
    hero_map: dict[str, Path] = {}
    eye_specs = [
        ("eye_uwu_L", EyePixelMode.UWU_HEARTS, (255, 118, 202), "left", 1.0, (0.0, 0.0), 0.0),
        ("eye_uwu_R", EyePixelMode.UWU_HEARTS, (255, 118, 202), "right", 1.0, (0.0, 0.0), 0.0),
        ("eye_hayyaa_L", EyePixelMode.HAYYAA_FIERCE, (255, 98, 42), "left", 1.0, (0.0, 0.0), 0.0),
        ("eye_hayyaa_R", EyePixelMode.HAYYAA_FIERCE, (255, 98, 42), "right", 1.0, (0.0, 0.0), 0.0),
        ("eye_canon_L", EyePixelMode.CANON_U_EYES, (238, 246, 255), "left", 1.0, (0.0, 0.0), 0.0),
        ("eye_canon_R", EyePixelMode.CANON_U_EYES, (238, 246, 255), "right", 1.0, (0.0, 0.0), 0.0),
    ]
    for name, mode, col, side, lid, gaze, ph in eye_specs:
        arr = render_eye_oled_bitmap(mode, color=col, width=384, height=224, phase=ph, eyelid_open=lid, gaze_xy=gaze, side=side)
        p = tex_dir / f"{name}.png"
        _save_eye_rgba(arr, p)
        hero_map[name] = p

    rear_status = render_rear_matrix_bitmap(RearPixelMode.STATUS_HUD, battery_pct=88.0, temp_c=38.0, width=256, height=256)
    Image.fromarray(rear_status).save(tex_dir / "rear_status.png")
    Image.fromarray(_render_qr_oled_bitmap(256, 256)).save(tex_dir / "rear_qr.png")
    rear_zh = render_rear_matrix_bitmap(RearPixelMode.MANDARIN_CARD, label="卖萌 UwU", width=256, height=256)
    Image.fromarray(rear_zh).save(tex_dir / "rear_mandarin.png")
    rear_off = render_rear_matrix_bitmap(RearPixelMode.STEALTH_OFF, width=256, height=256)
    Image.fromarray(rear_off).save(tex_dir / "rear_stealth.png")

    # 2. Animated Sequence Textures (48 frames @ 10 FPS = 4.8 s crisp seamless loop)
    n_frames = 48
    anim_eye_L: list[Path] = []
    anim_eye_R: list[Path] = []
    anim_rear: list[Path] = []
    for i in range(n_frames):
        t = i / float(n_frames)
        # Front Living AMOLED Eyes timeline:
        #   0..7:   Wake Ramp (eyelid opens smoothly from slit -> full)
        #   8..17:  Canon U-Eyes (gaze left -> right + crisp blink at frame 13)
        #   18..27: UwU Hearts (pulsing pink glow)
        #   28..37: Hayyaa Fierce (sharp amber-orange battle slits)
        #   38..47: Qwen Thinking EQ (animated cyan equalizer bars)
        if i < 8:
            lid = 0.05 + 0.95 * (i / 7.0)
            em, col, gaze, ph = EyePixelMode.CANON_U_EYES, (238, 246, 255), (0.0, 0.0), 0.0
        elif i < 18:
            lid = 0.08 if i == 13 else (0.45 if i in (12, 14) else 1.0)
            gaze = (0.75 * math.sin((i - 8) * 0.75), 0.0)
            em, col, ph = EyePixelMode.CANON_U_EYES, (238, 246, 255), 0.0
        elif i < 28:
            lid, gaze, ph = 1.0, (0.0, 0.0), (i - 18) * 0.4
            em, col = EyePixelMode.UWU_HEARTS, (255, 118, 202)
        elif i < 38:
            lid, gaze, ph = 1.0, (0.0, 0.0), (i - 28) * 0.4
            em, col = EyePixelMode.HAYYAA_FIERCE, (255, 98, 42)
        else:
            lid, gaze, ph = 1.0, (0.0, 0.0), (i - 38) * 0.55
            em, col = EyePixelMode.THINKING_EQ, (105, 210, 255)

        pL = tex_dir / f"anim_eye_L_{i:02d}.png"
        pR = tex_dir / f"anim_eye_R_{i:02d}.png"
        _save_eye_rgba(render_eye_oled_bitmap(em, color=col, width=320, height=192, phase=ph, eyelid_open=lid, gaze_xy=gaze, side="left"), pL)
        _save_eye_rgba(render_eye_oled_bitmap(em, color=col, width=320, height=192, phase=ph, eyelid_open=lid, gaze_xy=gaze, side="right"), pR)
        anim_eye_L.append(pL)
        anim_eye_R.append(pR)

        # Rear Dead-Front 128x128 Stealth OLED timeline:
        #   0..5:   STEALTH_OFF (100% invisible dark flush panel)
        #   6..17:  STATUS_HUD (88% battery / 38C / 5G+UWB)
        #   18..29: QR_PROVISIONING (Wi-Fi Setup QR)
        #   30..38: MANDARIN_CARD ("卖萌 UwU")
        #   39..47: VOICE_EQUALIZER (animated audio spectrum bars)
        pRear = tex_dir / f"anim_rear_{i:02d}.png"
        if i < 6:
            r_arr = rear_off
        elif i < 18:
            r_arr = rear_status
        elif i < 30:
            r_arr = _render_qr_oled_bitmap(256, 256)
        elif i < 39:
            r_arr = rear_zh
        else:
            r_arr = render_rear_matrix_bitmap(RearPixelMode.VOICE_EQUALIZER, color=(110, 178, 255), width=256, height=256, phase=(i - 39) * 0.45)
        Image.fromarray(r_arr).save(pRear)
        anim_rear.append(pRear)

    return {"eye_L": anim_eye_L, "eye_R": anim_eye_R, "rear": anim_rear}


def _compose_2x2_sheet(panels: list[tuple[Path, str, tuple[int, int, int]]], out_path: Path) -> None:
    """Assemble 4 high-res Cycles panels into a crisp Obsidian 2x2 showcase sheet."""
    from PIL import Image, ImageDraw

    ims = [Image.open(p).convert("RGB") for p, _, _ in panels]
    pw, ph = ims[0].size
    pad, hdr, bar = 18, 72, 40
    W = 2 * pw + 3 * pad
    H = hdr + 2 * (ph + bar) + 3 * pad
    canvas = Image.new("RGB", (W, H), (7, 7, 10))
    dr = ImageDraw.Draw(canvas)

    f_title = _load_font(26)
    f_sub = _load_font(15)
    f_bar = _load_font(17)

    dr.text((pad, 14), "HITMONLEE #106 — LIVE ON-BODY OLED & AMOLED SCREENS (BLENDER CYCLES)", fill=(242, 242, 246), font=f_title)
    dr.text((pad, 46), "FRONT VISOR: 2x WAVESHARE 2.41in AMOLED (450x600)  |  FIXED CHASSIS REAR OLED (Z=338mm): 1.5in 128x128 BEHIND PASSIVE HATCH WINDOW", fill=(200, 147, 98), font=f_sub)

    for idx, (im, (_, label, accent)) in enumerate(zip(ims, panels)):
        r, c = divmod(idx, 2)
        x = pad + c * (pw + pad)
        y = hdr + pad + r * (ph + bar + pad)
        canvas.paste(im, (x, y))
        dr.rectangle([x, y + ph, x + pw, y + ph + bar], fill=(17, 17, 23))
        dr.rectangle([x, y + ph, x + 5, y + ph + bar], fill=accent)
        dr.text((x + 16, y + ph + 10), label, fill=(238, 238, 245), font=f_bar)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, optimize=True)


def _compose_side_by_side_mp4(front_frames: list[Path], rear_frames: list[Path], out_mp4: Path, fps: int = 10) -> None:
    """Compose paired Front AMOLED + Rear OLED Cycles frames into a crisp 1280x720 MP4."""
    import imageio.v2 as imageio
    from PIL import Image, ImageDraw

    f_hdr = _load_font(20)
    f_sub = _load_font(14)
    f_tag = _load_font(15)

    front_labels = (
        ["WAKE RAMP · AMOLED EYELID OPENING"] * 8
        + ["CANON U-EYES · NATURAL BLINK & GAZE"] * 10
        + ["UWU HEARTS · LIVING AMOLED EMOTE"] * 10
        + ["HAYYAA FIERCE · COMBAT EXPRESSION"] * 10
        + ["QWEN 2.5 THINKING · LIVE AUDIO EQ"] * 10
    )
    rear_labels = (
        ["STEALTH OFF · DEAD-FRONT INVISIBLE"] * 6
        + ["STATUS HUD · 88% BATT · 38C · 5G+UWB"] * 12
        + ["WI-FI SETUP QR · HEADLESS ONBOARDING"] * 12
        + ["BILINGUAL EMOTE CARD · MAIMENG UwU"] * 9
        + ["VOICE EQUALIZER · LIVE SPEECH SPECTRUM"] * 9
    )

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with imageio.get_writer(str(out_mp4), fps=fps, codec="libx264", quality=8, macro_block_size=8) as w:
        for i, (fp, rp) in enumerate(zip(front_frames, rear_frames)):
            im_f = Image.open(fp).convert("RGB").resize((616, 616), Image.Resampling.LANCZOS)
            im_r = Image.open(rp).convert("RGB").resize((616, 616), Image.Resampling.LANCZOS)
            frame = Image.new("RGB", (1280, 720), (7, 7, 10))
            dr = ImageDraw.Draw(frame)
            dr.text((16, 10), "HITMONLEE #106 — ON-BODY SCREENS LIVE CYCLES DEMO", fill=(242, 242, 246), font=f_hdr)
            dr.text((16, 36), "LEFT: FRONT VISOR 2x 2.41in AMOLED (450x600)    |    RIGHT: FIXED CHASSIS REAR 1.5in 128x128 OLED (PASSIVE HATCH WINDOW @ Z=338mm)", fill=(200, 147, 98), font=f_sub)
            frame.paste(im_f, (16, 60))
            frame.paste(im_r, (648, 60))
            dr.rectangle([16, 676, 632, 710], fill=(18, 18, 25))
            dr.rectangle([16, 676, 21, 710], fill=(200, 147, 98))
            dr.text((30, 684), f"FRONT: {front_labels[i]}", fill=(238, 238, 245), font=f_tag)
            dr.rectangle([648, 676, 1264, 710], fill=(18, 18, 25))
            dr.rectangle([648, 676, 653, 710], fill=(47, 209, 128))
            dr.text((662, 684), f"REAR:  {rear_labels[i]}", fill=(238, 238, 245), font=f_tag)
            w.append_data(np.asarray(frame, dtype=np.uint8))


def _run_blender_oled_render(emb_dir: Path, tex_dir: Path, tmp_out: Path) -> None:
    """Runs inside Blender 5.3 Python (`--background --python`)."""
    import bpy
    from mathutils import Euler, Vector

    script_dir = str(Path(__file__).resolve().parents[1] / "factory" / "render")
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    from render_studio import aim, apply_pose, build_robot_scene

    mesh_dir = emb_dir / "build" / "meshes"
    scene, cam, joints, pushrods = build_robot_scene(mesh_dir, xray=False)

    # Studio low-light Cycles setup
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    for obj in list(scene.objects):
        if obj.type == "LIGHT" or getattr(obj, "is_shadow_catcher", False):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Hide static default white eye mesh so our curved dynamic AMOLED displays shine cleanly on the dark visor!
    for obj in list(scene.objects):
        if "eye" in obj.name.lower() and "lifting" not in obj.name.lower() and "gantry" not in obj.name.lower():
            obj.hide_render = True
            obj.hide_viewport = True

    # Dark studio world with crisp bronze-flattering softbox reflections
    world = bpy.data.worlds.new("OledShowcaseWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.012, 0.015, 0.022, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # Clean dark slate floor
    bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0.0, 0.0, -0.001))
    fl = bpy.context.active_object
    m_fl = bpy.data.materials.new("OledFloor")
    m_fl.use_nodes = True
    fbsdf = m_fl.node_tree.nodes["Principled BSDF"]
    fbsdf.inputs["Base Color"].default_value = (0.014, 0.016, 0.022, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.24
    fl.data.materials.append(m_fl)

    # Sculpted studio key + rim lights so satin-bronze armor gleams without washing out the OLED screens!
    def _add_area(name: str, loc: tuple[float, float, float], target: tuple[float, float, float], energy: float, size: float, color: tuple[float, float, float]):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    _add_area("FrontKey", (1.65, -1.25, 1.65), (0.0, 0.0, 1.08), 55.0, 1.1, (1.0, 0.94, 0.88))
    _add_area("FrontRim", (0.40, 1.55, 1.50), (0.0, 0.0, 1.08), 42.0, 0.9, (0.76, 0.88, 1.0))
    _add_area("RearKey", (-1.65, 1.15, 1.55), (0.0, 0.0, 1.02), 52.0, 1.1, (1.0, 0.94, 0.88))
    _add_area("RearRim", (-0.55, -1.45, 1.45), (0.0, 0.0, 1.02), 38.0, 0.9, (0.76, 0.88, 1.0))

    # Locate torso shell objects for shrinkwrap targets
    torso_parent = joints["torso"]
    visor_obj = next((o for o in scene.objects if "visor" in o.name.lower()), None)
    hatch_obj = next((o for o in scene.objects if "hatch" in o.name.lower() or "torso" in o.name.lower()), None)

    # Helper: make emissive image-textured shader (transparent black for front visor AMOLEDs; dead-front glass for rear OLED)
    def _make_screen_mat(name: str, img_path: Path, *, alpha_cutout: bool, emission_strength: float):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(img_path))
        tex.extension = "CLIP"
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = emission_strength
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])

        if alpha_cutout:
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            mix = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
            nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
            nt.links.new(em.outputs["Emission"], mix.inputs[2])
            nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        else:
            # Dead-front smoked glass + emissive OLED pixels (glossy smoked black when pixels are black!)
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (0.012, 0.013, 0.018, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.08
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 1.0
                bsdf.inputs["Coat Roughness"].default_value = 0.04
            add = nt.nodes.new("ShaderNodeAddShader")
            nt.links.new(bsdf.outputs["BSDF"], add.inputs[0])
            nt.links.new(em.outputs["Emission"], add.inputs[1])
            nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
        return mat, tex

    def _create_curved_panel(
        name: str,
        size_xy: tuple[float, float],
        loc: tuple[float, float, float],
        rot_euler_deg: tuple[float, float, float],
        shrink_target,
        offset_m: float,
    ):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=14, y_subdivisions=14, size=1.0, location=(0, 0, 0))
        obj = bpy.context.active_object
        obj.name = name
        obj.parent = torso_parent
        obj.location = loc
        obj.rotation_euler = Euler([math.radians(a) for a in rot_euler_deg], "XYZ")
        obj.scale = (size_xy[0], size_xy[1], 1.0)
        bpy.context.view_layer.update()
        if shrink_target is not None:
            mod = obj.modifiers.new("Conform", type="SHRINKWRAP")
            mod.wrap_method = "NEAREST_SURFACEPOINT"
            mod.wrap_mode = "ABOVE_SURFACE"
            mod.target = shrink_target
            mod.offset = offset_m
        return obj

    # Front Left & Right Living AMOLED Eyes (curved flush over visor_gloss_black!)
    # Normal at visor_L is (+0.875, +0.358, +0.325) -> grid local +Z must face (+X, +Y, +Z)
    eye_L = _create_curved_panel("AMOLED_Eye_L", (0.068, 0.050), (0.180, 0.068, 0.404), (90.0, 0.0, 112.0), visor_obj, 0.0012)
    eye_R = _create_curved_panel("AMOLED_Eye_R", (0.068, 0.050), (0.180, -0.068, 0.404), (90.0, 0.0, 68.0), visor_obj, 0.0012)

    # Rear Upper Torso Dead-Front 128x128 OLED — snap strictly to OUTER (-X) face of `rear_oled_window_smoked` @ Z=338 mm!
    rear_win_obj = next((o for o in scene.objects if "rear_oled_window" in o.name.lower()), None)
    rear_target = rear_win_obj if rear_win_obj is not None else hatch_obj
    rear_oled = _create_curved_panel("Rear_OLED_Screen", (0.044, 0.044), (-0.218, 0.0, 0.338), (94.0, 0.0, -90.0), rear_target, 0.0010)
    if rear_oled.modifiers.get("Conform"):
        rear_oled.modifiers["Conform"].wrap_mode = "OUTSIDE_SURFACE"

    # Subtle backlit 4-slot rear exhaust louvers (just like s4_night_rear.png)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    louver = bpy.context.active_object
    louver.name = "RearLouverBacklight"
    louver.parent = torso_parent
    louver.location = (-0.150, 0.0, 0.193)
    louver.rotation_euler = (0.0, math.radians(-13.5), 0.0)
    louver.scale = (0.004, 0.112, 0.064)
    m_lvr = bpy.data.materials.new("LouverGlow")
    m_lvr.use_nodes = True
    lbsdf = m_lvr.node_tree.nodes["Principled BSDF"]
    lbsdf.inputs["Emission Color"].default_value = (0.82, 0.92, 1.0, 1.0)
    lbsdf.inputs["Emission Strength"].default_value = 3.2
    louver.data.materials.append(m_lvr)

    # Bind dynamic screen materials
    mat_L, tex_L = _make_screen_mat("EyeMatL", tex_dir / "eye_uwu_L.png", alpha_cutout=True, emission_strength=4.5)
    mat_R, tex_R = _make_screen_mat("EyeMatR", tex_dir / "eye_uwu_R.png", alpha_cutout=True, emission_strength=4.5)
    mat_Rear, tex_Rear = _make_screen_mat("RearMat", tex_dir / "rear_status.png", alpha_cutout=False, emission_strength=3.6)
    eye_L.data.materials.append(mat_L)
    eye_R.data.materials.append(mat_R)
    rear_oled.data.materials.append(mat_Rear)

    # Standing hero pose
    apply_pose(joints, pushrods, {
        "left_shoulder_roll": 14.0, "right_shoulder_roll": -14.0,
        "left_elbow": -16.0, "right_elbow": -16.0,
    })

    def _swap_img(tex_node, path: Path) -> None:
        tex_node.image = bpy.data.images.load(str(path), check_existing=True)

    # --- PART 1: 4 HIGH-RES STUDIO HERO PANELS (64 samples) ---
    scene.cycles.samples = 56
    scene.render.resolution_x = 840
    scene.render.resolution_y = 840
    cam.data.lens = 68.0

    # Front camera framing upper body + visor clearly
    front_cam_loc = (1.18, -0.34, 1.18)
    front_cam_tgt = (0.04, 0.0, 1.04)
    # Rear camera framing full rear torso + 128x128 OLED + 4 louvers clearly
    rear_cam_loc = (-1.18, 0.28, 1.10)
    rear_cam_tgt = (-0.06, 0.0, 1.00)

    # Panel 1: Front UwU Hearts
    aim(cam, front_cam_loc, front_cam_tgt, lens=68.0)
    _swap_img(tex_L, tex_dir / "eye_uwu_L.png")
    _swap_img(tex_R, tex_dir / "eye_uwu_R.png")
    scene.render.filepath = str(tmp_out / "panel1_front_uwu.png")
    bpy.ops.render.render(write_still=True)

    # Panel 2: Front Hayyaa Fierce
    _swap_img(tex_L, tex_dir / "eye_hayyaa_L.png")
    _swap_img(tex_R, tex_dir / "eye_hayyaa_R.png")
    scene.render.filepath = str(tmp_out / "panel2_front_hayyaa.png")
    bpy.ops.render.render(write_still=True)

    # Panel 3: Rear Back 128x128 Status HUD
    aim(cam, rear_cam_loc, rear_cam_tgt, lens=68.0)
    _swap_img(tex_Rear, tex_dir / "rear_status.png")
    scene.render.filepath = str(tmp_out / "panel3_rear_status.png")
    bpy.ops.render.render(write_still=True)

    # Panel 4: Rear Back 128x128 Wi-Fi Setup QR
    _swap_img(tex_Rear, tex_dir / "rear_qr.png")
    scene.render.filepath = str(tmp_out / "panel4_rear_qr.png")
    bpy.ops.render.render(write_still=True)

    # --- PART 2: 48-FRAME ANIMATED DEMO (Front Eyes + Rear OLED) ---
    scene.cycles.samples = 18
    scene.render.resolution_x = 560
    scene.render.resolution_y = 560
    front_dir = tmp_out / "anim_front"
    rear_dir = tmp_out / "anim_rear"
    front_dir.mkdir(parents=True, exist_ok=True)
    rear_dir.mkdir(parents=True, exist_ok=True)

    for i in range(48):
        # Gentle living camera orbit (subtle +-4 deg breath)
        ang = math.sin(i / 48.0 * 2.0 * math.pi) * 0.08
        aim(cam, (1.16 * math.cos(ang), -0.26 + 0.16 * math.sin(ang), 1.18), front_cam_tgt, lens=68.0)
        _swap_img(tex_L, tex_dir / f"anim_eye_L_{i:02d}.png")
        _swap_img(tex_R, tex_dir / f"anim_eye_R_{i:02d}.png")
        scene.render.filepath = str(front_dir / f"f_{i:02d}.png")
        bpy.ops.render.render(write_still=True)

        aim(cam, (-1.16 * math.cos(ang), 0.24 - 0.16 * math.sin(ang), 1.10), rear_cam_tgt, lens=68.0)
        _swap_img(tex_Rear, tex_dir / f"anim_rear_{i:02d}.png")
        scene.render.filepath = str(rear_dir / f"r_{i:02d}.png")
        bpy.ops.render.render(write_still=True)


def render_oled_showcase(embodiment_dir: str | Path) -> tuple[Path, Path]:
    """Generate the 2x2 Cycles OLED photo sheet AND animated Cycles demo video."""
    emb = Path(embodiment_dir).resolve()
    scratch = Path(tempfile.mkdtemp(prefix="pokebot_oled_"))
    tex_dir = scratch / "textures"
    tmp_out = scratch / "frames"
    tmp_out.mkdir(parents=True, exist_ok=True)

    _prepare_textures(tex_dir)

    cmd = [
        str(BLENDER_EXE),
        "--background",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        str(emb),
        str(tex_dir),
        str(tmp_out),
    ]
    res = subprocess.run(cmd, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Blender Cycles OLED render failed with exit code {res.returncode}")

    from pokebot.common.paths import showcase_dir

    sc_dir = showcase_dir(emb.name) / "01_hero_renders"
    out_sheet = sc_dir / f"{emb.name}__lowlight__cycles__onbody_oled_screens.png"
    out_mp4 = sc_dir / f"{emb.name}__lowlight__cycles__onbody_oled_demo.mp4"

    _compose_2x2_sheet(
        [
            (tmp_out / "panel1_front_uwu.png", "01 // FRONT VISOR AMOLED EYES — UWU HEARTS", (255, 118, 202)),
            (tmp_out / "panel2_front_hayyaa.png", "02 // FRONT VISOR AMOLED EYES — HAYYAA FIERCE", (255, 98, 42)),
            (tmp_out / "panel3_rear_status.png", "03 // REAR BACK 128x128 STEALTH OLED — LIVE TELEMETRY HUD", (47, 209, 128)),
            (tmp_out / "panel4_rear_qr.png", "04 // REAR BACK 128x128 STEALTH OLED — WI-FI SETUP QR", (200, 147, 98)),
        ],
        out_sheet,
    )

    front_frames = sorted((tmp_out / "anim_front").glob("f_*.png"))
    rear_frames = sorted((tmp_out / "anim_rear").glob("r_*.png"))
    _compose_side_by_side_mp4(front_frames, rear_frames, out_mp4, fps=10)
    return out_sheet, out_mp4


if __name__ == "__main__":
    if "--" in sys.argv:
        idx = sys.argv.index("--")
        _run_blender_oled_render(Path(sys.argv[idx + 1]), Path(sys.argv[idx + 2]), Path(sys.argv[idx + 3]))
    else:
        sheet, mp4 = render_oled_showcase(Path("embodiments/106_hitmonlee"))
        print("SHEET:", sheet)
        print("MP4:  ", mp4)
