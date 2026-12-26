"""
Blender Cycles Photorealistic City Showcase Renderer (`photoreal.py`).

Renders Hitmonlee V2 (or any compatible Pokebot embodiment) inside 3 genuinely photorealistic
architectural city environments using Blender Cycles path tracing + AgX Medium High Contrast:
  1. Singapore Marina Bay (Post-Monsoon Rain Dusk)
     — Rain-slicked basalt granite pavers, mirror puddles, waterfront stainless bollards,
       slatted teak palm planters & glowing Marina Bay skyline reflected across dark dusk water
  2. Hong Kong Central / Mid-Levels (Sloped Urban Evening)
     — 5.5° brushed-concrete street slope, granite MTR exit stairs with steel handrail,
       tiled Hong Kong shopfront with warm lit window & corrugated shutter, neon signage,
       and multi-tier golden bamboo scaffolding under a warm sodium streetlamp
  3. Tokyo Shibuya Backstreet (Wet Neon Night)
     — Rain-drenched neon-reflected asphalt, raised yellow Tenji tactile braille strip,
       illuminated red & white Japanese vending machines with 3D beverage cans,
       concrete utility pole with transformer & wires, izakaya lightbox & neon bokeh

Stitches the 3 cinema-grade Cycles renders into `docs/training/city_arenas_photoreal_cycles.png`.
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def find_blender_executable() -> Path:
    """Locate Blender 4.x/5.x executable on Windows or PATH."""
    candidates = [
        Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"),
    ]
    for p in candidates:
        if p.exists():
            return p
    found = shutil.which("blender")
    if found:
        return Path(found)
    raise FileNotFoundError(
        "Blender executable not found in standard Windows paths or PATH. "
        "Install Blender 4.3+ / 5.3 to run the Cycles Photorealistic City Showcase renderer."
    )


def stitch_city_showcase_sheet(
    render_dir: str | Path,
    out_path: str | Path,
    *,
    target_width: int = 2400,
) -> Path:
    """Stitch the 3 rendered Cycles city showcase panels into a crisp hero triptych PNG."""
    from PIL import Image, ImageDraw, ImageFont

    rdir = Path(render_dir).resolve()
    out_p = Path(out_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    panels = [
        (
            "city_sg_marina_bay.png",
            "1. SINGAPORE MARINA BAY (RAIN DUSK)",
            "Wet Basalt Pavers • Mirror Puddles • Stainless Bollards • Dusk Skyline",
            (130, 214, 255),
        ),
        (
            "city_hk_midlevels.png",
            "2. HONG KONG CENTRAL / MID-LEVELS",
            "5.5° Urban Slope • MTR Stairs • Lit Shopfront • Bamboo Scaffolding",
            (255, 198, 126),
        ),
        (
            "city_tokyo_shibuya.png",
            "3. TOKYO SHIBUYA BACKSTREET (NIGHT)",
            "Wet Neon Asphalt • Yellow Tenji Strip • Lit Vending Machines • Poles",
            (242, 152, 232),
        ),
    ]

    imgs = [Image.open(rdir / fn).convert("RGB") for fn, _, _, _ in panels]
    pw, ph = imgs[0].size
    pad = 20
    title_h = 78
    hdr_h = 70
    sheet_w = pw * 3 + pad * 4
    sheet_h = title_h + hdr_h + ph + pad * 2
    sheet = Image.new("RGB", (sheet_w, sheet_h), (9, 12, 18))
    draw = ImageDraw.Draw(sheet)

    def _load_font(size: int, bold: bool = False):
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

    f_main = _load_font(28, bold=True)
    f_sub = _load_font(17, bold=False)
    f_panel = _load_font(19, bold=True)
    f_pdesc = _load_font(14, bold=False)

    draw.rectangle([0, 0, sheet_w, title_h], fill=(14, 19, 28))
    draw.line([(0, title_h - 1), (sheet_w, title_h - 1)], fill=(46, 58, 78), width=2)
    draw.text(
        (pad + 6, 12),
        "HITMONLEE V2 METALLIC  |  PHOTOREALISTIC CYCLES CITY SHOWCASE (REPLAY & DEPLOYMENT TARGETS)",
        fill=(242, 246, 252),
        font=f_main,
    )
    draw.text(
        (pad + 6, 46),
        "Blender 5.3 Cycles Path Tracing • AgX Medium High Contrast • Visual Hero Replay paired with 500 Hz MuJoCo PBR Physics",
        fill=(152, 168, 192),
        font=f_sub,
    )

    for i, ((_, heading, sub, accent), im) in enumerate(zip(panels, imgs)):
        x0 = pad + i * (pw + pad)
        y_hdr = title_h + pad // 2
        y_img = title_h + hdr_h
        draw.rectangle([x0, y_hdr, x0 + pw, y_img - 5], fill=(17, 22, 33), outline=(40, 52, 70), width=1)
        draw.rectangle([x0, y_hdr, x0 + 5, y_img - 5], fill=accent)
        draw.text((x0 + 16, y_hdr + 9), heading, fill=accent, font=f_panel)
        draw.text((x0 + 16, y_hdr + 36), sub, fill=(176, 190, 210), font=f_pdesc)
        sheet.paste(im, (x0, y_img))
        draw.rectangle([x0, y_img, x0 + pw - 1, y_img + ph - 1], outline=(42, 54, 72), width=1)

    target_h = int(round(sheet_h * (target_width / float(sheet_w))))
    sheet.resize((target_width, target_h), Image.Resampling.LANCZOS).save(out_p, format="PNG")
    return out_p


def render_photoreal_city_showcase(
    embodiment_dir: str | Path,
    out_path: str | Path,
    *,
    samples: int = 44,
    render_dir: str | Path | None = None,
    blender_exe: str | Path | None = None,
) -> dict[str, Any]:
    """
    Launch Blender Cycles headless to render Hitmonlee V2 inside Singapore Marina Bay,
    Hong Kong Central/Mid-Levels, and Tokyo Shibuya Backstreet, then stitch into `out_path`.
    """
    emb = Path(embodiment_dir).resolve()
    out_p = Path(out_path).resolve()
    rdir = Path(render_dir).resolve() if render_dir is not None else (out_p.parent / "_city_cycles_panels").resolve()
    rdir.mkdir(parents=True, exist_ok=True)
    blender = Path(blender_exe).resolve() if blender_exe is not None else find_blender_executable()

    cmd = [
        str(blender),
        "--background",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        str(emb),
        str(rdir),
        str(int(samples)),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Blender Cycles city showcase failed (exit={proc.returncode}):\n"
            f"STDOUT:\n{proc.stdout[-1500:]}\nSTDERR:\n{proc.stderr[-1500:]}"
        )

    stitched = stitch_city_showcase_sheet(rdir, out_p)
    return {
        "showcase_png": str(stitched),
        "panels_dir": str(rdir),
        "panels": [
            str(rdir / "city_sg_marina_bay.png"),
            str(rdir / "city_hk_midlevels.png"),
            str(rdir / "city_tokyo_shibuya.png"),
        ],
        "samples": int(samples),
    }


render_photoreal_city_showcase_cycles = render_photoreal_city_showcase


# ===========================================================================
# Blender-Internal Photorealistic Cycles Scene Builders
# ===========================================================================

def _run_blender_city_showcase(emb_dir: Path, out_dir: Path, samples: int = 44) -> None:
    import bpy
    from mathutils import Vector

    # Invoked inside Blender's embedded Python — resolve repo root purely from __file__
    # (src/pokebot/sim/arenas/photoreal.py -> parents[4] == repo root) before any pokebot imports.
    repo_root = Path(__file__).resolve().parents[4]
    src_dir = str(repo_root / "src")
    render_dir = str(repo_root / "src" / "pokebot" / "factory" / "render")
    for p_str in (src_dir, render_dir):
        if p_str not in sys.path:
            sys.path.insert(0, p_str)

    from render_studio import (
        HIP_Z,
        SHOULDER_Z,
        WAIST_Z,
        aim,
        apply_pose,
        build_robot_scene,
    )

    mesh_dir = emb_dir / "build" / "meshes"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Build Hitmonlee V2 ONCE and reuse across all 3 city environments!
    scene, cam, joints, pushrods = build_robot_scene(mesh_dir, xray=False)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.volume_bounces = 0
    scene.cycles.sample_clamp_indirect = 8.0
    scene.render.resolution_x = 900
    scene.render.resolution_y = 760
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0

    # Remove bright studio lights & shadow catcher
    for obj in list(scene.objects):
        if obj.type == "LIGHT" or getattr(obj, "is_shadow_catcher", False):
            bpy.data.objects.remove(obj, do_unlink=True)

    root = bpy.data.objects.new("RobotWorldRoot", None)
    scene.collection.objects.link(root)
    joints["pelvis"].parent = root

    # Calibrated cool-white OLED eyes + sleek monochrome recessed joint halos
    eye_mat = bpy.data.materials["GlowingWhiteEyes"]
    eye_bsdf = eye_mat.node_tree.nodes["Principled BSDF"]
    eye_bsdf.inputs["Base Color"].default_value = (0.86, 0.94, 1.0, 1.0)
    eye_bsdf.inputs["Emission Color"].default_value = (0.84, 0.94, 1.0, 1.0)
    eye_bsdf.inputs["Emission Strength"].default_value = 7.8

    m_halo = bpy.data.materials.new("CityRecessedHalo")
    m_halo.use_nodes = True
    hbsdf = m_halo.node_tree.nodes["Principled BSDF"]
    hbsdf.inputs["Base Color"].default_value = (0.76, 0.90, 1.0, 1.0)
    hbsdf.inputs["Emission Color"].default_value = (0.76, 0.90, 1.0, 1.0)
    hbsdf.inputs["Emission Strength"].default_value = 5.8

    def _add_robot_torus(name, parent, loc, rot_deg, maj_r, min_r):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=64, minor_segments=14, major_radius=maj_r, minor_radius=min_r
        )
        o = bpy.context.active_object
        o.name = name
        o.parent = parent
        o.location = loc
        o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.materials.append(m_halo)
        return o

    sh_z_loc = SHOULDER_Z - WAIST_Z
    for side, sy in (("left", 1.0), ("right", -1.0)):
        _add_robot_torus(f"city_halo_sh_{side}", joints["torso"], (0.010, sy * 0.2070, sh_z_loc), (90, 0, 0), 0.052, 0.0012)
        for flk, fy in (("out", 1.0), ("in", -1.0)):
            _add_robot_torus(f"city_halo_kn_{side}_{flk}", joints[f"{side}_knee"], (0.0, fy * 0.0401, -0.002), (90, 0, 0), 0.0282, 0.00105)

    # Track environment objects so each city scene starts completely clean without reloading robot STLs
    env_objects: list[Any] = []

    def _clear_env():
        for obj in list(env_objects):
            try:
                bpy.data.objects.remove(obj, do_unlink=True)
            except Exception:
                pass
        env_objects.clear()

    def _mat_pbr(name, color, metallic=0.0, roughness=0.45, coat=0.0, coat_r=0.10, emission=0.0, em_col=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if coat > 0.0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
            bsdf.inputs["Coat Roughness"].default_value = coat_r
        if emission > 0.0:
            ec = em_col if em_col is not None else color
            bsdf.inputs["Emission Color"].default_value = (*ec, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission
        return m

    def _add_box(name, loc, scale, mat, rot_deg=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = scale
        o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        o.data.materials.append(mat)
        env_objects.append(o)
        return o

    def _add_cyl(name, loc, rad, depth, mat, rot_deg=(0, 0, 0), verts=32):
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=rad, depth=depth, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.materials.append(mat)
        env_objects.append(o)
        return o

    def _add_area(name, loc, target, energy, size, color, spread_deg=100.0):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
        env_objects.append(lo)
        return lo

    def _add_spot(name, loc, target, energy, color, spot_deg=48.0, blend=0.55, radius=0.14):
        ld = bpy.data.lights.new(name, type="SPOT")
        ld.energy = energy
        ld.color = color
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = blend
        ld.shadow_soft_size = radius
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
        env_objects.append(lo)
        return lo

    def _set_gradient_world(stops: list[tuple[float, tuple[float, float, float]]], strength: float = 0.95):
        world = bpy.data.worlds.new("CitySkyWorld")
        scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = strength
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = stops[0][0]
        ramp.color_ramp.elements[0].color = (*stops[0][1], 1.0)
        ramp.color_ramp.elements[1].position = stops[-1][0]
        ramp.color_ramp.elements[1].color = (*stops[-1][1], 1.0)
        for pos, col in stops[1:-1]:
            e = ramp.color_ramp.elements.new(pos)
            e.color = (*col, 1.0)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # WORLD-SPACE procedural shaders (using Geometry.Position so scales stay true in meters — NEVER stretched!)
    def _make_world_paver_mat(
        name: str,
        base_dark=(0.028, 0.033, 0.040),
        base_light=(0.056, 0.062, 0.072),
        scale=1.65,
        mortar_sz=0.012,
        puddle_scale=0.65,
        wet_coat=0.78,
        min_rough=0.025,
        max_rough=0.34,
    ):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Metallic"].default_value = 0.03
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.62
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = wet_coat
            bsdf.inputs["Coat Roughness"].default_value = 0.035

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value = scale
        brick.inputs["Mortar Size"].default_value = mortar_sz
        brick.inputs["Mortar Smooth"].default_value = 0.20
        brick.inputs["Brick Width"].default_value = 0.72
        brick.inputs["Row Height"].default_value = 0.36
        brick.inputs["Color1"].default_value = (*base_dark, 1.0)
        brick.inputs["Color2"].default_value = (*base_light, 1.0)
        brick.inputs["Mortar"].default_value = (0.008, 0.010, 0.014, 1.0)

        # Stone grain mixed into brick color
        g_noise = nt.nodes.new("ShaderNodeTexNoise")
        g_noise.inputs["Scale"].default_value = 18.0
        g_noise.inputs["Detail"].default_value = 7.0
        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.blend_type = "MULTIPLY"
        mix_c.inputs["Factor"].default_value = 0.28

        # Large organic rainwater puddles where roughness drops to mirror-like 0.025
        p_noise = nt.nodes.new("ShaderNodeTexNoise")
        p_noise.inputs["Scale"].default_value = puddle_scale
        p_noise.inputs["Detail"].default_value = 4.5
        p_noise.inputs["Roughness"].default_value = 0.55
        p_map = nt.nodes.new("ShaderNodeMapRange")
        p_map.inputs["From Min"].default_value = 0.36
        p_map.inputs["From Max"].default_value = 0.62
        p_map.inputs["To Min"].default_value = min_rough
        p_map.inputs["To Max"].default_value = max_rough

        # Combine mortar groove + stone grain bump (attenuated in deep puddles)
        b_mul = nt.nodes.new("ShaderNodeMath")
        b_mul.operation = "MULTIPLY"
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.008

        nt.links.new(geom.outputs["Position"], brick.inputs["Vector"])
        nt.links.new(geom.outputs["Position"], g_noise.inputs["Vector"])
        nt.links.new(geom.outputs["Position"], p_noise.inputs["Vector"])
        nt.links.new(brick.outputs["Color"], mix_c.inputs["A"])
        nt.links.new(g_noise.outputs["Color"], mix_c.inputs["B"])
        nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])
        nt.links.new(p_noise.outputs["Fac"], p_map.inputs["Value"])
        nt.links.new(p_map.outputs["Result"], bsdf.inputs["Roughness"])
        nt.links.new(g_noise.outputs["Fac"], b_mul.inputs[0])
        nt.links.new(p_map.outputs["Result"], b_mul.inputs[1])
        nt.links.new(b_mul.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    def _make_world_asphalt_mat(name: str, base_col=(0.018, 0.020, 0.025), puddle_scale=0.55):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.03
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.65
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.85
            bsdf.inputs["Coat Roughness"].default_value = 0.028

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        p_noise = nt.nodes.new("ShaderNodeTexNoise")
        p_noise.inputs["Scale"].default_value = puddle_scale
        p_noise.inputs["Detail"].default_value = 5.0
        p_map = nt.nodes.new("ShaderNodeMapRange")
        p_map.inputs["From Min"].default_value = 0.34
        p_map.inputs["From Max"].default_value = 0.64
        p_map.inputs["To Min"].default_value = 0.018
        p_map.inputs["To Max"].default_value = 0.38

        grit = nt.nodes.new("ShaderNodeTexNoise")
        grit.inputs["Scale"].default_value = 42.0
        grit.inputs["Detail"].default_value = 8.0
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.18
        bump.inputs["Distance"].default_value = 0.005

        nt.links.new(geom.outputs["Position"], p_noise.inputs["Vector"])
        nt.links.new(geom.outputs["Position"], grit.inputs["Vector"])
        nt.links.new(p_noise.outputs["Fac"], p_map.inputs["Value"])
        nt.links.new(p_map.outputs["Result"], bsdf.inputs["Roughness"])
        nt.links.new(grit.outputs["Fac"], mul.inputs[0])
        nt.links.new(p_map.outputs["Result"], mul.inputs[1])
        nt.links.new(mul.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    def _make_wood_or_bark_mat(name: str, col1, col2, scale=8.0, bump_str=0.22):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.54
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.inputs["Scale"].default_value = scale
        wave.inputs["Distortion"].default_value = 4.5
        wave.inputs["Detail"].default_value = 4.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*col1, 1.0)
        ramp.color_ramp.elements[1].color = (*col2, 1.0)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.006
        nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    # Athletic grounded city poses
    stride_pose = {
        "_root_z": HIP_Z - 0.010,
        "left_hip_pitch": -14.0, "left_knee": 20.0, "left_ankle_pitch": -6.0, "left_hip_roll": 4.0, "left_ankle_roll": -4.0,
        "right_hip_pitch": 10.0, "right_knee": 16.0, "right_ankle_pitch": -16.0, "right_hip_roll": -4.0, "right_ankle_roll": 4.0,
        "left_shoulder_pitch": 12.0, "left_shoulder_roll": 14.0, "left_elbow": -24.0,
        "right_shoulder_pitch": -18.0, "right_shoulder_roll": -14.0, "right_elbow": -32.0,
        "left_d1p": 46.0, "left_d1d": 48.0, "left_d2p": 50.0, "left_d2d": 54.0, "left_d3p": 50.0, "left_d3d": 54.0,
        "right_d1p": 46.0, "right_d1d": 48.0, "right_d2p": 50.0, "right_d2d": 54.0, "right_d3p": 50.0, "right_d3d": 54.0,
    }
    ready_pose = {
        "_root_z": HIP_Z - 0.005,
        "left_hip_roll": 5.5, "right_hip_roll": -5.5,
        "left_hip_yaw": 7.0, "right_hip_yaw": -7.0,
        "left_hip_pitch": -10.0, "left_knee": 18.0, "left_ankle_pitch": -8.0, "left_ankle_roll": -5.5,
        "right_hip_pitch": -10.0, "right_knee": 18.0, "right_ankle_pitch": -8.0, "right_ankle_roll": 5.5,
        "left_shoulder_pitch": -14.0, "left_shoulder_roll": 15.0, "left_elbow": -36.0,
        "right_shoulder_pitch": -22.0, "right_shoulder_roll": -15.0, "right_elbow": -46.0,
        "left_d1p": 56.0, "left_d1d": 56.0, "left_d2p": 62.0, "left_d2d": 62.0, "left_d3p": 62.0, "left_d3d": 62.0,
        "right_d1p": 56.0, "right_d1d": 56.0, "right_d2p": 62.0, "right_d2d": 62.0, "right_d3p": 62.0, "right_d3d": 62.0,
    }

    # =========================================================================
    # PANEL 1: SINGAPORE MARINA BAY (POST-MONSOON RAIN DUSK)
    # =========================================================================
    _clear_env()
    apply_pose(joints, pushrods, stride_pose)
    root.location = (0.0, 0.0, 0.0)
    root.rotation_euler = (0.0, 0.0, math.radians(-16.0))

    _set_gradient_world(
        [
            (0.00, (0.010, 0.018, 0.038)),
            (0.47, (0.042, 0.088, 0.165)),
            (0.515, (0.48, 0.24, 0.14)),
            (0.56, (0.20, 0.16, 0.26)),
            (0.72, (0.045, 0.085, 0.185)),
            (0.95, (0.012, 0.022, 0.052)),
        ],
        strength=1.15,
    )

    m_sg_slate = _make_world_paver_mat("SGWetBasaltPavers", scale=1.75, mortar_sz=0.012, puddle_scale=0.60, wet_coat=0.82)
    m_granite = _mat_pbr("GraniteCurb", (0.20, 0.22, 0.24), metallic=0.02, roughness=0.38, coat=0.45)
    m_steel = _mat_pbr("BrushedStainless", (0.76, 0.80, 0.84), metallic=0.95, roughness=0.20)
    m_bollard_led = _mat_pbr("BollardLED", (1.0, 0.84, 0.56), emission=12.0)
    m_teak = _make_wood_or_bark_mat("TeakPlanter", (0.09, 0.050, 0.026), (0.19, 0.11, 0.058), scale=12.0, bump_str=0.20)
    m_bark = _make_wood_or_bark_mat("PalmBark", (0.06, 0.045, 0.032), (0.14, 0.105, 0.078), scale=18.0, bump_str=0.32)
    m_frond = _mat_pbr("PalmFrond", (0.028, 0.115, 0.046), roughness=0.34, coat=0.30)
    m_water = _mat_pbr("MarinaBayWater", (0.008, 0.018, 0.036), roughness=0.035, coat=0.92)
    m_tower = _mat_pbr("SkylineTower", (0.016, 0.024, 0.042), metallic=0.40, roughness=0.26)
    m_win_warm = _mat_pbr("SkylineWinWarm", (1.0, 0.78, 0.42), emission=9.5)
    m_win_cyan = _mat_pbr("SkylineWinCyan", (0.36, 0.84, 1.0), emission=8.0)

    # Promenade slab runs along X; waterfront edge is at y = +1.75 m so looking from -Y toward +Y shows Bay + Skyline right behind Hitmonlee!
    _add_box("SGPromenade", (0.0, -0.8, -0.05), (28.0, 5.2, 0.10), m_sg_slate)
    _add_box("SGWaterfrontCurb", (0.0, 1.85, 0.035), (28.0, 0.30, 0.07), m_granite)
    # Brushed steel waterfront glass-free safety balustrade along the bay edge
    _add_cyl("SGRailTop", (0.0, 1.92, 0.96), 0.028, 22.0, m_steel, rot_deg=(0, 90, 0))
    _add_cyl("SGRailMid", (0.0, 1.92, 0.56), 0.016, 22.0, m_steel, rot_deg=(0, 90, 0))
    for rx in (-6.0, -4.2, -2.4, -0.6, 1.2, 3.0, 4.8):
        _add_cyl(f"SGRailPost_{rx}", (rx, 1.92, 0.48), 0.022, 0.96, m_steel)

    # Mirror Marina Bay water stretching out behind Hitmonlee (+Y)
    _add_box("SGMarinaWater", (-4.0, 14.0, -0.25), (60.0, 24.0, 0.05), m_water)

    # Brushed stainless waterfront bollards with warm subtle top rings
    for bx in (-3.2, -1.25, 0.35, 2.25):
        _add_cyl(f"SGBollard_{bx}", (bx, 1.48, 0.43), 0.072, 0.86, m_steel)
        _add_cyl(f"SGBollardLED_{bx}", (bx, 1.48, 0.81), 0.074, 0.022, m_bollard_led)

    # Detailed slatted teak planter + tropical palm tree on the left-midground
    for p_idx, (px, py) in enumerate(((-2.25, 0.85), (2.55, 1.05))):
        _add_box(f"SGPlanterCore_{p_idx}", (px, py, 0.28), (1.16, 0.78, 0.56), m_granite)
        for sl_i in range(5):
            sz = 0.08 + sl_i * 0.105
            _add_box(f"SGPlanterSlat_{p_idx}_{sl_i}", (px, py, sz), (1.22, 0.84, 0.075), m_teak)
        _add_box(f"SGPlanterCap_{p_idx}", (px, py, 0.58), (1.26, 0.88, 0.04), m_granite)
        _add_cyl(f"SGTrunk_{p_idx}", (px, py, 1.65), 0.105, 2.35, m_bark, rot_deg=(-4, 5, 0))
        for f_i in range(9):
            ang = f_i * (360.0 / 9.0) + p_idx * 18.0
            rad = math.radians(ang)
            _add_box(
                f"SGFrondA_{p_idx}_{f_i}",
                (px + 0.42 * math.cos(rad), py + 0.42 * math.sin(rad), 2.74),
                (0.88, 0.18, 0.022),
                m_frond,
                rot_deg=(0, 14, ang),
            )
            _add_box(
                f"SGFrondB_{p_idx}_{f_i}",
                (px + 0.96 * math.cos(rad), py + 0.96 * math.sin(rad), 2.52),
                (0.72, 0.13, 0.018),
                m_frond,
                rot_deg=(0, 38, ang),
            )

    # ICONIC MARINA BAY SKYLINE ACROSS THE BAY (+Y, aligned straight along camera sightline x ~ -21.5 m!)
    sky_y = 20.0
    m_win_warm_sky = _mat_pbr("SkylineWinWarmSoft", (1.0, 0.74, 0.34), emission=4.6)
    m_win_cyan_sky = _mat_pbr("SkylineWinCyanSoft", (0.28, 0.78, 1.0), emission=4.2)
    for t_i, (tx, th, tw, depth) in enumerate((
        (-28.5, 9.6, 2.3, 1.8),
        (-25.0, 7.8, 1.9, 1.6),
        (-21.2, 6.8, 1.40, 1.4),  # MBS Tower 1
        (-19.1, 6.9, 1.40, 1.4),  # MBS Tower 2
        (-17.0, 6.8, 1.40, 1.4),  # MBS Tower 3
        (-13.2, 9.8, 2.2, 1.8),
        (-9.8, 7.6, 1.9, 1.6),
    )):
        _add_box(f"SGTower_{t_i}", (tx, sky_y, th * 0.5 - 0.2), (tw, depth, th), m_tower)
        wmat = m_win_warm_sky if (t_i in (2, 3, 4, 0)) else m_win_cyan_sky
        for wz in [0.9 + k * 0.85 for k in range(int(th / 0.85) - 1)]:
            _add_box(f"SGWin_{t_i}_{wz:.1f}", (tx, sky_y - depth * 0.51, wz), (tw * 0.74, 0.05, 0.15), wmat)
    # Iconic curved SkyPark boat crown bridging the 3 Marina Bay towers!
    _add_box("SGSkyParkDeck", (-19.1, sky_y, 7.05), (7.2, 1.8, 0.44), m_tower)
    _add_box("SGSkyParkGlow", (-19.1, sky_y - 0.92, 7.12), (7.0, 0.06, 0.14), m_win_warm_sky)
    _add_box("SGBayPromGlow", (-19.0, sky_y - 1.2, 0.22), (24.0, 0.12, 0.14), m_win_warm_sky)

    # Balanced dusk lighting (oblique angles so zero harsh white hotspot on foreground pavers!)
    _add_area("SGDuskKey", (1.6, -2.9, 3.2), (0.0, 0.0, 0.82), 95.0, 1.5, (1.0, 0.84, 0.66), spread_deg=76.0)
    _add_area("SGSkyFill", (-2.6, -2.0, 3.1), (0.0, 0.0, 0.72), 82.0, 2.6, (0.58, 0.78, 1.0), spread_deg=95.0)
    _add_area("SGRimSkyline", (-1.8, 2.2, 2.4), (0.0, 0.0, 0.90), 115.0, 1.2, (1.0, 0.74, 0.48), spread_deg=68.0)

    aim(cam, (2.35, -2.25, 0.94), (-0.42, 0.25, 0.72), lens=42.0)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 3.25
    cam.data.dof.aperture_fstop = 4.5
    scene.render.filepath = str(out_dir / "city_sg_marina_bay.png")
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # PANEL 2: HONG KONG CENTRAL / MID-LEVELS (SLOPED URBAN EVENING)
    # =========================================================================
    _clear_env()
    apply_pose(joints, pushrods, ready_pose)

    slope_deg = 5.5
    slope_rad = math.radians(slope_deg)
    root.location = (0.0, 0.0, 0.012)
    root.rotation_euler = (0.0, 0.0, math.radians(10.0))

    _set_gradient_world(
        [
            (0.00, (0.012, 0.014, 0.022)),
            (0.46, (0.075, 0.056, 0.062)),
            (0.60, (0.042, 0.050, 0.082)),
            (0.95, (0.010, 0.014, 0.026)),
        ],
        strength=0.95,
    )

    m_hk_conc = _make_world_paver_mat(
        "HKBrushedConcrete",
        base_dark=(0.068, 0.067, 0.065),
        base_light=(0.105, 0.103, 0.098),
        scale=1.15,
        mortar_sz=0.009,
        puddle_scale=0.68,
        wet_coat=0.55,
        min_rough=0.06,
        max_rough=0.45,
    )
    m_hk_tile = _make_world_paver_mat(
        "HKShopfrontTile",
        base_dark=(0.058, 0.074, 0.082),
        base_light=(0.092, 0.112, 0.120),
        scale=4.5,
        mortar_sz=0.016,
        puddle_scale=1.2,
        wet_coat=0.25,
        min_rough=0.25,
        max_rough=0.50,
    )
    m_shutter = _mat_pbr("HKMetalShutter", (0.14, 0.16, 0.19), metallic=0.80, roughness=0.42)
    m_shop_glass = _mat_pbr("HKShopWindow", (0.98, 0.72, 0.34), roughness=0.08, coat=0.75, emission=2.1)
    m_sign_frame = _mat_pbr("HKSignFrame", (0.03, 0.034, 0.04), metallic=0.75, roughness=0.35)
    m_sign_amber = _mat_pbr("HKSignAmber", (1.0, 0.48, 0.08), emission=5.8)
    m_sign_jade = _mat_pbr("HKSignJade", (0.06, 0.88, 0.54), emission=5.5)
    m_sign_red = _mat_pbr("HKSignRed", (1.0, 0.14, 0.10), emission=5.8)
    m_bamboo = _make_wood_or_bark_mat("HKBamboo", (0.28, 0.20, 0.07), (0.48, 0.36, 0.14), scale=14.0, bump_str=0.22)
    m_lashing = _mat_pbr("HKBambooTie", (0.02, 0.022, 0.025), roughness=0.52)
    m_granite_hk = _mat_pbr("HKGraniteStair", (0.16, 0.16, 0.17), roughness=0.42, coat=0.28)
    m_rail = _mat_pbr("HKSteelRail", (0.72, 0.76, 0.80), metallic=0.94, roughness=0.22)
    m_lamp_post = _mat_pbr("HKLampPost", (0.05, 0.06, 0.07), metallic=0.78, roughness=0.34)
    m_lamp_glow = _mat_pbr("HKLampBulb", (1.0, 0.78, 0.42), emission=20.0)
    m_bg_bldg = _mat_pbr("HKBgTower", (0.022, 0.026, 0.036), roughness=0.52)

    # Sloped 5.5 deg Mid-Levels concrete roadway (at x, surface z = +x * sin(5.5 deg))
    _add_box("HKMidLevelsRoad", (-0.5, 0.0, -0.05 - 0.5 * math.sin(slope_rad)), (20.0, 5.4, 0.10), m_hk_conc, rot_deg=(0.0, -slope_deg, 0.0))

    # Solid granite MTR exit stairs anchored deep below road surface (ZERO gap!)
    for st_i in range(6):
        sx = -1.6 - st_i * 0.34
        top_z = sx * math.sin(slope_rad) + (st_i + 1) * 0.14
        bot_z = -0.55
        full_h = max(0.25, top_z - bot_z)
        _add_box(f"HKMTRStep_{st_i}", (sx, 0.96, 0.5 * (top_z + bot_z)), (0.35, 1.32, full_h), m_granite_hk)
    _add_cyl("HKMTRRail", (-2.4, 0.32, 0.86), 0.022, 2.3, m_rail, rot_deg=(0.0, 68.0, 0.0))
    _add_cyl("HKMTRPost1", (-1.65, 0.32, 0.42), 0.020, 0.92, m_rail)
    _add_cyl("HKMTRPost2", (-3.15, 0.32, 0.82), 0.020, 0.95, m_rail)

    # Weathered tiled Hong Kong shopfront wall (+Y) with framed warm window, shelves, shutter & neon signs
    _add_box("HKShopWall", (-1.5, 1.85, 2.10), (16.0, 0.42, 4.8), m_hk_tile)
    _add_box("HKShopWindowGlow", (-0.35, 1.63, 1.15), (2.15, 0.06, 1.72), m_shop_glass)
    for mx in (-1.42, -0.35, 0.72):
        _add_box(f"HKWinMullionV_{mx}", (mx, 1.58, 1.15), (0.06, 0.08, 1.80), m_sign_frame)
    for mz in (0.28, 0.85, 1.42, 2.02):
        _add_box(f"HKWinMullionH_{mz}", (-0.35, 1.58, mz), (2.22, 0.08, 0.05), m_sign_frame)
    # Rolled corrugated metal shutter with actual horizontal ribs
    _add_box("HKShopShutterBase", (-3.15, 1.63, 1.25), (2.10, 0.08, 1.90), m_shutter)
    for rib_i in range(12):
        _add_box(f"HKShutterRib_{rib_i}", (-3.15, 1.58, 0.40 + rib_i * 0.15), (2.06, 0.03, 0.06), m_lamp_post)

    # Overhanging framed HK neon sign boxes with dark steel brackets & graphic slats
    for s_i, (sx, sy, sz, sw, sh, smat) in enumerate((
        (-1.15, 1.05, 2.52, 1.05, 0.44, m_sign_amber),
        (-3.35, 0.98, 2.75, 1.15, 0.50, m_sign_jade),
        (-5.60, 1.08, 2.42, 0.95, 0.46, m_sign_red),
    )):
        _add_box(f"HKSignFrame_{s_i}", (sx, sy, sz), (0.16, sw + 0.08, sh + 0.08), m_sign_frame)
        _add_box(f"HKSignFace_{s_i}", (sx + 0.01, sy, sz), (0.18, sw, sh), smat)
        for gy in (-0.28, 0.0, 0.28):
            _add_box(f"HKSignGlyph_{s_i}_{gy}", (sx + 0.10, sy + gy, sz), (0.02, 0.10, sh * 0.65), m_sign_frame)
        _add_cyl(f"HKSignBracket_{s_i}", (sx, sy + 0.65, sz + 0.14), 0.016, 0.85, m_sign_frame, rot_deg=(90, 0, 0))

    # Distant Mid-Levels urban apartment block closing off the uphill background horizon
    _add_box("HKBgBlock", (-11.5, 0.2, 4.2), (3.0, 9.0, 9.5), m_bg_bldg)
    for wz in (1.8, 3.0, 4.2, 5.4):
        for wy in (-2.2, -0.6, 1.0, 2.6):
            _add_box(f"HKBgWin_{wz}_{wy}", (-9.95, wy, wz), (0.06, 0.85, 0.42), m_sign_amber if int(wz + wy) % 2 == 0 else m_shop_glass)

    # Authentic multi-tier Hong Kong bamboo scaffolding clearly framing the LEFT midground (y = -1.10..-1.25)!
    for b_idx, bx in enumerate((-5.2, -3.9, -2.6, -1.3, 0.0)):
        bz = bx * math.sin(slope_rad)
        _add_cyl(f"HKBambooV_{b_idx}", (bx, -1.12, bz + 1.85), 0.044, 4.2, m_bamboo)
        for tz in (0.75, 1.55, 2.35):
            _add_cyl(f"HKTie_{b_idx}_{tz}", (bx, -1.12, bz + tz), 0.052, 0.09, m_lashing)
    for r_i, rz in enumerate((0.75, 1.55, 2.35)):
        _add_cyl(f"HKBambooH_{r_i}", (-2.6, -1.06, rz - 0.18), 0.038, 6.2, m_bamboo, rot_deg=(0.0, 90.0 - slope_deg, 0.0))
    _add_cyl("HKBambooDiag1", (-3.2, -1.04, 1.35), 0.036, 3.4, m_bamboo, rot_deg=(0.0, 52.0, 0.0))
    _add_cyl("HKBambooDiag2", (-1.8, -1.04, 1.45), 0.036, 3.4, m_bamboo, rot_deg=(0.0, -52.0, 0.0))

    # Warm Hong Kong streetlamp overhead
    _add_cyl("HKLampShaft", (-2.6, -1.42, 1.95), 0.06, 4.2, m_lamp_post)
    _add_box("HKLampHead", (-2.6, -0.92, 3.72), (0.36, 0.90, 0.12), m_lamp_post)
    _add_box("HKLampEmitter", (-2.6, -0.58, 3.64), (0.28, 0.24, 0.05), m_lamp_glow)

    _add_spot("HKStreetLampSpot", (-2.4, -0.55, 3.50), (-0.2, 0.0, 0.45), 650.0, (1.0, 0.76, 0.44), spot_deg=66.0, blend=0.65, radius=0.22)
    _add_area("HKShopBounce", (0.15, 1.46, 1.35), (0.0, -0.2, 0.72), 105.0, 1.8, (1.0, 0.80, 0.52), spread_deg=95.0)
    _add_area("HKCoolRim", (2.6, -1.6, 2.4), (0.0, 0.0, 0.80), 95.0, 1.6, (0.62, 0.80, 1.0), spread_deg=85.0)

    aim(cam, (2.68, -1.42, 1.02), (-0.50, 0.18, 0.78), lens=44.0)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 3.15
    cam.data.dof.aperture_fstop = 4.5
    scene.render.filepath = str(out_dir / "city_hk_midlevels.png")
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # PANEL 3: TOKYO SHIBUYA BACKSTREET (WET NEON NIGHT)
    # =========================================================================
    _clear_env()
    apply_pose(joints, pushrods, stride_pose)
    root.location = (0.0, -0.05, 0.0)
    root.rotation_euler = (0.0, 0.0, math.radians(-8.0))

    _set_gradient_world(
        [
            (0.00, (0.006, 0.008, 0.018)),
            (0.48, (0.028, 0.022, 0.062)),
            (0.62, (0.020, 0.034, 0.078)),
            (0.95, (0.006, 0.010, 0.022)),
        ],
        strength=0.82,
    )

    m_tyo_asphalt = _make_world_asphalt_mat("TokyoWetAsphalt", base_col=(0.016, 0.018, 0.024), puddle_scale=0.58)
    m_tenji = _mat_pbr("TokyoYellowTenji", (0.86, 0.64, 0.04), roughness=0.22, coat=0.55)
    m_curb_tyo = _mat_pbr("TokyoCurb", (0.14, 0.15, 0.17), roughness=0.40, coat=0.35)
    m_wall_tyo = _make_world_paver_mat(
        "TokyoAlleyWall",
        base_dark=(0.032, 0.036, 0.046),
        base_light=(0.054, 0.060, 0.072),
        scale=3.2,
        mortar_sz=0.015,
        puddle_scale=1.0,
        wet_coat=0.22,
        min_rough=0.32,
        max_rough=0.56,
    )
    m_vend_red = _mat_pbr("VendingRed", (0.64, 0.045, 0.045), metallic=0.22, roughness=0.24, coat=0.50)
    m_vend_wht = _mat_pbr("VendingWhite", (0.76, 0.80, 0.86), metallic=0.12, roughness=0.22, coat=0.50)
    m_vend_glow = _mat_pbr("VendingDisplayGlow", (0.90, 0.96, 1.0), emission=8.2)
    m_pole_conc = _mat_pbr("TokyoPoleConc", (0.16, 0.17, 0.18), roughness=0.66)
    m_wire = _mat_pbr("TokyoWire", (0.02, 0.02, 0.02), roughness=0.50)
    m_neon_pink = _mat_pbr("NeonMagenta", (1.0, 0.08, 0.46), emission=7.2)
    m_neon_cyan = _mat_pbr("NeonCyan", (0.06, 0.82, 1.0), emission=7.0)
    m_izakaya = _mat_pbr("IzakayaGold", (1.0, 0.62, 0.16), emission=7.8)
    m_dark_frame = _mat_pbr("TokyoDarkFrame", (0.024, 0.026, 0.032), metallic=0.70, roughness=0.35)
    m_can_cols = [
        _mat_pbr("CanRed", (0.85, 0.10, 0.10), metallic=0.5, roughness=0.25),
        _mat_pbr("CanBlue", (0.10, 0.45, 0.92), metallic=0.5, roughness=0.25),
        _mat_pbr("CanGreen", (0.12, 0.68, 0.28), metallic=0.5, roughness=0.25),
        _mat_pbr("CanGold", (0.92, 0.72, 0.12), metallic=0.5, roughness=0.25),
    ]

    # Wet Tokyo backstreet asphalt + curbs
    _add_box("TokyoRoad", (-2.0, 0.0, -0.05), (24.0, 5.0, 0.10), m_tyo_asphalt)
    _add_box("TokyoCurbRight", (-2.0, -1.85, 0.03), (24.0, 0.35, 0.06), m_curb_tyo)
    _add_box("TokyoWhiteLineL", (-2.0, 0.92, 0.001), (20.0, 0.07, 0.002), m_vend_wht)

    # Raised 14 mm Yellow Tenji Tactile Braille Strip with physical tactile ridges!
    _add_box("TokyoTenjiBase", (-1.5, 1.15, 0.007), (16.0, 0.30, 0.014), m_tenji)
    for tx_i in range(-18, 12):
        tx = tx_i * 0.24
        _add_box(f"TenjiRidgeA_{tx_i}", (tx, 1.07, 0.017), (0.18, 0.032, 0.006), m_tenji)
        _add_box(f"TenjiRidgeB_{tx_i}", (tx, 1.15, 0.017), (0.18, 0.032, 0.006), m_tenji)
        _add_box(f"TenjiRidgeC_{tx_i}", (tx, 1.23, 0.017), (0.18, 0.032, 0.006), m_tenji)

    # Tiled Tokyo backstreet flanking walls + background alley facade
    _add_box("TokyoLeftWall", (-2.0, 2.25, 2.4), (20.0, 0.40, 5.0), m_wall_tyo)
    _add_box("TokyoRightWall", (-3.0, -2.50, 2.4), (20.0, 0.40, 5.0), m_wall_tyo)
    _add_box("TokyoBgWall", (-11.5, 0.0, 2.8), (1.0, 6.0, 6.0), m_wall_tyo)

    # Two detailed illuminated Japanese beverage vending machines tucked along left wall
    for v_i, (vx, vmat) in enumerate(((-1.05, m_vend_red), (-2.20, m_vend_wht))):
        _add_box(f"TyoVendBody_{v_i}", (vx, 1.72, 0.92), (0.98, 0.64, 1.84), vmat)
        _add_box(f"TyoVendFrame_{v_i}", (vx, 1.40, 1.24), (0.88, 0.04, 0.78), m_dark_frame)
        _add_box(f"TyoVendDisplay_{v_i}", (vx, 1.385, 1.24), (0.82, 0.03, 0.72), m_vend_glow)
        for row_i, cz in enumerate((1.00, 1.22, 1.44)):
            for col_i in range(6):
                cx = vx - 0.31 + col_i * 0.124
                _add_cyl(
                    f"Can_{v_i}_{row_i}_{col_i}",
                    (cx, 1.355, cz),
                    0.028,
                    0.12,
                    m_can_cols[(row_i * 3 + col_i + v_i) % len(m_can_cols)],
                    verts=14,
                )
        _add_box(f"TyoVendChute_{v_i}", (vx, 1.39, 0.36), (0.72, 0.06, 0.24), m_dark_frame)

    # Concrete Tokyo utility pole clearly visible in left-midground with crossbars, transformer & catenary wires!
    _add_cyl("TokyoPole1", (-3.1, -0.78, 2.2), 0.12, 4.6, m_pole_conc)
    _add_box("TokyoCrossbar1", (-3.1, -0.42, 2.55), (0.09, 1.20, 0.08), m_pole_conc)
    _add_cyl("TokyoTransformer", (-3.1, -0.32, 2.15), 0.17, 0.50, m_curb_tyo)
    for wz in (2.48, 2.66):
        _add_cyl(f"TokyoWire_{wz}", (-1.2, -0.10, wz), 0.010, 10.0, m_wire, rot_deg=(0.0, 90.0, 14.0), verts=8)

    # Framed glowing Tokyo neon signs (with stylized vertical Japanese-sign slat framing) & warm izakaya lightbox
    _add_box("TyoIzakayaFrame", (-3.2, 1.25, 0.54), (0.44, 0.40, 1.08), m_dark_frame)
    _add_box("TyoIzakayaBox", (-3.2, 1.25, 0.54), (0.38, 0.42, 0.96), m_izakaya)
    _add_box("TyoNeonSign1F", (-4.8, 1.45, 2.25), (0.14, 0.86, 1.32), m_dark_frame)
    _add_box("TyoNeonSign1", (-4.78, 1.45, 2.25), (0.16, 0.78, 1.24), m_neon_pink)
    for bz in (1.90, 2.25, 2.60):
        _add_box(f"TyoNeonGlyph1_{bz}", (-4.69, 1.45, bz), (0.02, 0.54, 0.08), m_dark_frame)
    _add_box("TyoNeonSign2F", (-5.4, -1.25, 2.35), (0.14, 0.82, 1.36), m_dark_frame)
    _add_box("TyoNeonSign2", (-5.38, -1.25, 2.35), (0.16, 0.74, 1.28), m_neon_cyan)
    _add_box("TyoNeonBarBg1", (-9.8, 0.35, 2.30), (0.16, 2.80, 0.48), m_neon_cyan)
    _add_box("TyoNeonBarBg2", (-9.8, -0.45, 1.45), (0.16, 1.80, 0.40), m_neon_pink)

    _add_area("TyoVendLight", (-1.5, 1.28, 1.25), (0.0, 0.0, 0.65), 115.0, 1.4, (0.86, 0.94, 1.0), spread_deg=96.0)
    _add_area("TyoNeonPinkRim", (-3.6, 1.40, 2.20), (0.0, 0.0, 0.82), 145.0, 1.4, (1.0, 0.28, 0.62), spread_deg=82.0)
    _add_area("TyoNeonCyanRim", (-3.8, -1.55, 2.30), (0.0, 0.0, 0.80), 155.0, 1.5, (0.20, 0.86, 1.0), spread_deg=82.0)
    _add_area("TyoFrontKey", (2.6, -1.55, 2.10), (0.0, 0.0, 0.78), 75.0, 1.6, (0.94, 0.92, 0.98), spread_deg=86.0)
    _add_spot("TyoEyeTorch", (0.22, -0.05, 1.15), (1.85, 0.25, 0.0), 220.0, (0.88, 0.95, 1.0), spot_deg=32.0, blend=0.60, radius=0.04)

    aim(cam, (2.65, -1.48, 0.94), (-0.45, 0.22, 0.72), lens=44.0)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 3.10
    cam.data.dof.aperture_fstop = 4.5
    scene.render.filepath = str(out_dir / "city_tokyo_shibuya.png")
    bpy.ops.render.render(write_still=True)

    print("Rendered all 3 BLENDER CYCLES photorealistic city showcase panels cleanly!")


def _blender_main() -> None:
    if "--" in sys.argv:
        argv = sys.argv[sys.argv.index("--") + 1 :]
    else:
        argv = sys.argv[1:]
    emb_dir = Path(argv[0]).resolve()
    out_dir = Path(argv[1]).resolve()
    samples = int(argv[2]) if len(argv) >= 3 else 44
    _run_blender_city_showcase(emb_dir, out_dir, samples=samples)


if __name__ == "__main__":
    _blender_main()
