"""
Pokebot Production Factory — Blender 5.3 CYCLES Low-Light / Night Showcase Renderer

Renders the 3-panel luxury monochrome lighting & dual-mode eye showcase for any embodiment
(reusing `build_robot_scene` + `EDGE_SPLIT 34 deg` from `render_studio.py` without modifying
daytime renders or compiled CAD/MJCF artifacts):
  - Panel 1 (`s4_night_activate.png`): 3/4 Hero Low-Light "Hitmonlee, Activate"
      Glowing cool-white OLED U-eyes inside the 6.2 mm recessed smoked visor sockets +
      subtle recessed ice-white hairline halos inside shoulder ports, pelvis hip arches,
      and concentric knee pivot grooves.
  - Panel 2 (`s4_night_torch.png`): 3/4 Hero Low-Light "Hitmonlee, Torch"
      Darker night studio with twin hidden 5 W TIR spotlights emerging from the dark pupil
      notches inside the eye sockets, casting real Cycles spotlight cones onto a dark
      reflective wet-slate studio floor ahead of Hitmonlee.
  - Panel 3 (`s4_night_rear.png`): Rear 3/4 Low-Light Telemetry View
      Shows the 4 rear CNC exhaust louvers softly backlit from deep inside the plenum in
      refined warm champagne-amber telemetry glow, plus rear shoulder-port & knee halos.

Run via Blender:
  blender --background --python-exit-code 1 --python src/pokebot/factory/render/render_lowlight.py -- embodiments/106_hitmonlee

Stitch via Python:
  python -c "from pathlib import Path; from pokebot.factory.render.render_lowlight import stitch_lowlight_sheet; stitch_lowlight_sheet(Path('embodiments/106_hitmonlee/renders'))"
"""

from __future__ import annotations

import math
import sys
from pathlib import Path


def stitch_lowlight_sheet(render_dir: Path) -> Path:
    """Stitch the 3 high-res Cycles night panels into `sheet4_lowlight_lighting.png` with sleek dark headers."""
    from PIL import Image, ImageDraw, ImageFont

    panels = [
        ("s4_night_activate.png", '1. "HITMONLEE, ACTIVATE"  —  OLED U-Eyes & Recessed Monochrome Halos', (186, 224, 255)),
        ("s4_night_torch.png", '2. "HITMONLEE, TORCH"  —  Dual 5W TIR Pupil Spotlights on Wet Slate', (232, 244, 255)),
        ("s4_night_rear.png", "3. REAR TELEMETRY  —  Backlit 4-Slot CNC Louvers & Joint Halos", (255, 206, 152)),
    ]
    imgs = [Image.open(render_dir / fn).convert("RGB") for fn, _, _ in panels]
    pw, ph = imgs[0].size
    pad = 18
    hdr_h = 56
    title_h = 66
    sheet_w = pw * 3 + pad * 4
    sheet_h = title_h + hdr_h + ph + pad * 2
    sheet = Image.new("RGB", (sheet_w, sheet_h), (10, 13, 18))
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

    f_main = _load_font(26, bold=True)
    f_sub = _load_font(17, bold=False)
    f_panel = _load_font(18, bold=True)

    # Top banner
    draw.rectangle([0, 0, sheet_w, title_h], fill=(14, 18, 26))
    draw.line([(0, title_h - 1), (sheet_w, title_h - 1)], fill=(42, 52, 68), width=2)
    draw.text(
        (pad + 6, 16),
        "HITMONLEE V2 METALLIC  |  LOW-LIGHT ACTIVATION, DUAL 5W TIR TORCH & TELEMETRY SHOWCASE",
        fill=(238, 243, 248),
        font=f_main,
    )
    draw.text(
        (sheet_w - 690, 22),
        "Blender 5.3 Cycles  •  Hidden Recessed COB Diffusers  •  100% Monochrome Luxury Spec",
        fill=(148, 163, 184),
        font=f_sub,
    )

    for i, ((_, label, color), im) in enumerate(zip(panels, imgs)):
        x0 = pad + i * (pw + pad)
        y_hdr = title_h + pad // 2
        y_img = title_h + hdr_h
        draw.rectangle([x0, y_hdr, x0 + pw, y_img - 4], fill=(18, 23, 33))
        draw.rectangle([x0, y_hdr, x0 + pw, y_img - 4], outline=(38, 48, 64), width=1)
        draw.text((x0 + 16, y_hdr + 12), label, fill=color, font=f_panel)
        sheet.paste(im, (x0, y_img))
        draw.rectangle([x0, y_img, x0 + pw - 1, y_img + ph - 1], outline=(36, 46, 60), width=1)

    target_w = 2400
    target_h = int(round(sheet_h * (target_w / float(sheet_w))))
    out_path = render_dir / "sheet4_lowlight_lighting.png"
    sheet.resize((target_w, target_h), Image.LANCZOS).save(out_path)
    return out_path


def _run_blender_lowlight(emb_dir: Path) -> None:
    import bpy
    from mathutils import Vector

    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    from render_studio import (
        HIP_Z,
        SHOULDER_Z,
        WAIST_Z,
        aim,
        apply_pose,
        build_robot_scene,
    )

    mesh_dir = emb_dir / "build" / "meshes"
    out_dir = emb_dir / "renders"
    out_dir.mkdir(parents=True, exist_ok=True)

    scene, cam, joints, pushrods = build_robot_scene(mesh_dir, xray=False)

    # High-res Cycles configuration (single-scatter volumes for clean, noise-free torch cones!)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 1.6
    scene.cycles.sample_clamp_indirect = 8.0
    scene.render.resolution_x = 920
    scene.render.resolution_y = 1080
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0

    # Remove bright daytime studio lights and white shadow catcher
    for obj in list(scene.objects):
        if obj.type == "LIGHT" or getattr(obj, "is_shadow_catcher", False):
            bpy.data.objects.remove(obj, do_unlink=True)

    # --- 1. Dark Architectural Wet-Slate / Basalt Reflective Floor (48m seamless horizon!) ---
    bpy.ops.mesh.primitive_plane_add(size=48.0, location=(0.0, 0.0, -0.001))
    floor_obj = bpy.context.active_object
    floor_obj.name = "DarkSlateFloor"
    m_floor = bpy.data.materials.new("DarkWetSlate")
    m_floor.use_nodes = True
    fnt = m_floor.node_tree
    f_bsdf = fnt.nodes["Principled BSDF"]
    f_bsdf.inputs["Base Color"].default_value = (0.016, 0.019, 0.025, 1.0)
    f_bsdf.inputs["Metallic"].default_value = 0.03
    if "Specular IOR Level" in f_bsdf.inputs:
        f_bsdf.inputs["Specular IOR Level"].default_value = 0.56
    if "Coat Weight" in f_bsdf.inputs:
        f_bsdf.inputs["Coat Weight"].default_value = 0.34
        f_bsdf.inputs["Coat Roughness"].default_value = 0.11

    # Subtle micro-textured dark wet-asphalt/slate roughness + faint wet sheen variation
    tc = fnt.nodes.new("ShaderNodeTexCoord")
    noise_r = fnt.nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 18.0
    noise_r.inputs["Detail"].default_value = 7.0
    noise_r.inputs["Roughness"].default_value = 0.60
    map_r = fnt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.25
    map_r.inputs["From Max"].default_value = 0.78
    map_r.inputs["To Min"].default_value = 0.15
    map_r.inputs["To Max"].default_value = 0.36

    noise_b = fnt.nodes.new("ShaderNodeTexNoise")
    noise_b.inputs["Scale"].default_value = 65.0
    noise_b.inputs["Detail"].default_value = 5.0
    bump = fnt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.040
    bump.inputs["Distance"].default_value = 0.003

    fnt.links.new(tc.outputs["Object"], noise_r.inputs["Vector"])
    fnt.links.new(noise_r.outputs["Fac"], map_r.inputs["Value"])
    fnt.links.new(map_r.outputs["Result"], f_bsdf.inputs["Roughness"])
    fnt.links.new(tc.outputs["Object"], noise_b.inputs["Vector"])
    fnt.links.new(noise_b.outputs["Fac"], bump.inputs["Height"])
    fnt.links.new(bump.outputs["Normal"], f_bsdf.inputs["Normal"])
    floor_obj.data.materials.append(m_floor)

    # --- 2. Dark Dusk / Night Studio Reflection Dome (world shader with live exposure controls) ---
    world = bpy.data.worlds.new("CyclesLowLightStudio")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()

    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    w_tc = wnt.nodes.new("ShaderNodeTexCoord")
    w_sep = wnt.nodes.new("ShaderNodeSeparateXYZ")

    # Camera backdrop: subtle dark charcoal-slate vignette gradient (never flat dead black, never washed gray)
    cam_ramp = wnt.nodes.new("ShaderNodeValToRGB")
    cam_ramp.color_ramp.elements[0].position = 0.0
    cam_ramp.color_ramp.elements[0].color = (0.008, 0.011, 0.017, 1.0)
    e_mid = cam_ramp.color_ramp.elements.new(0.45)
    e_mid.color = (0.016, 0.022, 0.032, 1.0)
    cam_ramp.color_ramp.elements[1].position = 0.90
    cam_ramp.color_ramp.elements[1].color = (0.006, 0.009, 0.015, 1.0)

    bg_cam = wnt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 0.85

    # Glossy reflection dome: crisp dark-studio softbox rim bands so cocoa-bronze gleams cleanly at night!
    refl_ramp = wnt.nodes.new("ShaderNodeValToRGB")
    refl_ramp.color_ramp.elements[0].position = 0.0
    refl_ramp.color_ramp.elements[0].color = (0.008, 0.010, 0.014, 1.0)
    r1 = refl_ramp.color_ramp.elements.new(0.36)
    r1.color = (0.045, 0.052, 0.068, 1.0)
    r2 = refl_ramp.color_ramp.elements.new(0.56)
    r2.color = (0.48, 0.50, 0.56, 1.0)
    r3 = refl_ramp.color_ramp.elements.new(0.68)
    r3.color = (0.14, 0.13, 0.14, 1.0)
    refl_ramp.color_ramp.elements[1].position = 0.90
    refl_ramp.color_ramp.elements[1].color = (0.05, 0.06, 0.08, 1.0)

    bg_refl = wnt.nodes.new("ShaderNodeBackground")
    bg_refl.inputs["Strength"].default_value = 0.24

    lp = wnt.nodes.new("ShaderNodeLightPath")
    w_mix = wnt.nodes.new("ShaderNodeMixShader")
    wnt.links.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])
    wnt.links.new(w_sep.outputs["Z"], cam_ramp.inputs["Fac"])
    wnt.links.new(cam_ramp.outputs["Color"], bg_cam.inputs["Color"])
    wnt.links.new(w_sep.outputs["Z"], refl_ramp.inputs["Fac"])
    wnt.links.new(refl_ramp.outputs["Color"], bg_refl.inputs["Color"])
    wnt.links.new(lp.outputs["Is Camera Ray"], w_mix.inputs["Fac"])
    wnt.links.new(bg_refl.outputs["Background"], w_mix.inputs[1])
    wnt.links.new(bg_cam.outputs["Background"], w_mix.inputs[2])
    wnt.links.new(w_mix.outputs["Shader"], w_out.inputs["Surface"])

    # --- 3. Sculpted Low-Light Architectural Rim & Subtle Grazing Key Lights ---
    def add_area(name, loc, target, energy, size, color, spread_deg: float = 120.0):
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
        return lo

    # Tight directional studio rim strips (spread 68..85 deg) trace crisp luxury specular highlights on satin bronze
    # & brushed-titanium claws WITHOUT casting a distracting white softbox rectangle onto the dark foreground floor!
    key_light = add_area("NightGrazingKey", (2.3, -1.7, 2.3), (0.0, 0.0, 0.78), 30.0, 1.1, (1.0, 0.92, 0.84), spread_deg=82.0)
    rim_cool_l = add_area("MoonRimLeft", (-2.1, 1.8, 2.7), (0.0, 0.0, 0.92), 85.0, 0.90, (0.72, 0.85, 1.0), spread_deg=68.0)
    rim_cool_r = add_area("MoonRimRight", (-1.9, -2.0, 2.4), (0.0, 0.0, 0.88), 58.0, 0.90, (0.80, 0.90, 1.0), spread_deg=72.0)
    rear_key = add_area("RearGrazingKey", (-2.3, 1.6, 2.3), (0.0, 0.0, 0.82), 0.0, 1.1, (0.96, 0.91, 0.86), spread_deg=80.0)

    # --- 4. Luxury Monochrome Recessed COB LED Diffuser Materials ---
    def make_led_mat(name: str, color: tuple[float, float, float], strength: float):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
        return mat

    # Crisp ice-white hairline COB silicone diffuser (100% monochrome luxury — NEVER cheap RGB or orange waist leak!)
    m_led_halo = make_led_mat("RecessedIceWhiteHalo", (0.74, 0.89, 1.0), 6.8)
    # Crisp ice-white backlit telemetry inside the 4 rear CNC exhaust louvers (100% Monochrome Luxury Spec!)
    m_led_louver = make_led_mat("RearLouverTelemetryWhite", (0.82, 0.92, 1.0), 3.6)
    # High-output 5 W TIR pupil torch emitter lens (hidden dark smoked when OFF, blazing daylight in Torch Mode!)
    m_tir_lens = make_led_mat("EyeTIRTorchEmitter", (0.94, 0.97, 1.0), 0.0)

    # Helper: create smooth torus ring parented cleanly to any joint
    def add_torus_ring(name: str, parent, loc, rot_deg, major_r: float, minor_r: float, mat):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=72,
            minor_segments=18,
            major_radius=major_r,
            minor_radius=minor_r,
            location=(0, 0, 0),
        )
        obj = bpy.context.active_object
        obj.name = name
        obj.parent = parent
        obj.location = loc
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        for p in obj.data.polygons:
            p.use_smooth = True
        obj.data.materials.append(mat)
        return obj

    # Helper: create smooth 3D spline diffuser tube (for exact conformal pelvis hip arches!)
    def add_spline_tube(name: str, parent, pts, radius: float, mat):
        curve_data = bpy.data.curves.new(name, type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.resolution_u = 20
        curve_data.bevel_depth = radius
        curve_data.bevel_resolution = 6
        curve_data.use_fill_caps = True
        spline = curve_data.splines.new(type="NURBS")
        spline.points.add(len(pts) - 1)
        for idx, (x, y, z) in enumerate(pts):
            spline.points[idx].co = (x, y, z, 1.0)
        spline.use_endpoint_u = True
        spline.order_u = min(4, len(pts))
        obj = bpy.data.objects.new(name, curve_data)
        scene.collection.objects.link(obj)
        obj.parent = parent
        obj.data.materials.append(mat)
        return obj

    sh_z_loc = SHOULDER_Z - WAIST_Z  # 0.305 m

    # A) Flush recessed torso shoulder port inner collars (seated cleanly inside the dark rotary shoulder socket!)
    for side, sy in (("left", 1.0), ("right", -1.0)):
        add_torus_ring(
            f"led_shoulder_port_{side}",
            joints["torso"],
            loc=(0.010, sy * 0.2070, sh_z_loc),
            rot_deg=(90.0, 0.0, 0.0),
            major_r=0.0520,
            minor_r=0.00120,
            mat=m_led_halo,
        )

    # B) Pelvis hip arch rims (crisp unbroken 2.2 mm hairline tracing the exact bronze hip arch lip into the shadow gap!)
    arch_profile = [
        (10.0, 0.0800),
        (22.0, 0.0915),
        (35.0, 0.1035),
        (48.0, 0.1128),
        (64.0, 0.1122),
        (90.0, 0.1110),
        (116.0, 0.1122),
        (132.0, 0.1128),
        (145.0, 0.1045),
        (158.0, 0.0930),
        (170.0, 0.0825),
    ]
    r_hip_led = 0.0608
    for side, sy in (("left", 1.0), ("right", -1.0)):
        pts = [
            (
                0.010 + r_hip_led * math.cos(math.radians(ang)),
                sy * y_abs,
                -0.010 + r_hip_led * math.sin(math.radians(ang)),
            )
            for ang, y_abs in arch_profile
        ]
        add_spline_tube(f"led_pelvis_hip_arch_{side}", joints["pelvis"], pts, radius=0.00110, mat=m_led_halo)

    # C) Concentric knee pivot grooves (razor-crisp 2.0 mm hairline seated dead inside ankle_collar_cranks groove!)
    for side in ("left", "right"):
        shank = joints[f"{side}_knee"]
        for flank, fy in (("outer", 1.0), ("inner", -1.0)):
            add_torus_ring(
                f"led_knee_pivot_{side}_{flank}",
                shank,
                loc=(0.0, fy * 0.0401, -0.002),
                rot_deg=(90.0, 0.0, 0.0),
                major_r=0.02825,
                minor_r=0.00105,
                mat=m_led_halo,
            )

    # D) Rear 4 CNC cooling louver telemetry backlight (extra-wide 110 mm diffuser seated deep inside rear plenum
    #    so oblique 45-deg rear 3/4 camera rays see 100% seamless unbroken warm-amber glow across all 4 slots!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    louver_diff = bpy.context.active_object
    louver_diff.name = "led_rear_louver_diffuser"
    louver_diff.parent = joints["torso"]
    louver_diff.location = (-0.150, 0.0, 0.193)
    louver_diff.rotation_euler = (0.0, math.radians(-13.5), 0.0)
    louver_diff.scale = (0.004, 0.112, 0.064)
    louver_diff.data.materials.append(m_led_louver)

    # Soft recessed plenum bounce light behind the 4 louver slots so louver bevels catch real warm-amber glow!
    ld_louver = bpy.data.lights.new("RearLouverPlenumLight", type="AREA")
    ld_louver.shape = "RECTANGLE"
    ld_louver.size = 0.080
    ld_louver.size_y = 0.056
    ld_louver.energy = 2.4
    ld_louver.color = (1.0, 0.54, 0.16)
    lo_louver = bpy.data.objects.new("RearLouverPlenumLight", ld_louver)
    scene.collection.objects.link(lo_louver)
    lo_louver.parent = joints["torso"]
    lo_louver.location = (-0.154, 0.0, 0.193)
    lo_louver.rotation_euler = (0.0, math.radians(-90.0 - 13.5), 0.0)

    # E) Dual-Mode Eye Controls + Recessed Pupil 5 W TIR Spotlights
    eye_mat = bpy.data.materials["GlowingWhiteEyes"]
    eye_bsdf = eye_mat.node_tree.nodes["Principled BSDF"]

    # Two tiny recessed circular TIR lens discs seated strictly inside the dark top-center eye pupil notches!
    tir_discs = []
    torch_spots = []
    for side, sy in (("left", 1.0), ("right", -1.0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.0038, depth=0.0020, location=(0, 0, 0))
        disc = bpy.context.active_object
        disc.name = f"eye_tir_emitter_{side}"
        disc.parent = joints["torso"]
        # Flush on visor floor inside the dark top-center pupil slit (Y=±0.0719, Z=0.4035, X=0.1740)
        disc.location = (0.1742, sy * 0.0719, 0.4035)
        disc.rotation_euler = (0.0, math.radians(90.0), math.radians(sy * 14.0))
        for p in disc.data.polygons:
            p.use_smooth = True
        disc.data.materials.append(m_tir_lens)
        disc.hide_render = True
        tir_discs.append(disc)

        # Real Cycles 5W TIR forward spotlight emerging cleanly from each pupil notch!
        sd = bpy.data.lights.new(f"TorchSpot_{side}", type="SPOT")
        sd.energy = 0.0
        sd.color = (0.93, 0.97, 1.0)
        sd.spot_size = math.radians(24.0)
        sd.spot_blend = 0.45
        sd.shadow_soft_size = 0.007
        so = bpy.data.objects.new(f"TorchSpot_{side}", sd)
        scene.collection.objects.link(so)
        so.parent = joints["torso"]
        so.location = (0.181, sy * 0.0719, 0.4035)
        # Aim forward (+X) and pitched down ~38 deg so BOTH bright TIR spotlight pools land cleanly inside the lower-right wet slate!
        aim_dir = Vector((0.785, sy * 0.022, -0.619)).normalized()
        so.rotation_euler = aim_dir.to_track_quat("-Z", "Y").to_euler()
        torch_spots.append(so)

    # Subtle localized volumetric night-mist box ahead of Hitmonlee (active ONLY in Torch Mode for real TIR beam cones!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.65, 0.0, 0.68))
    vol_box = bpy.context.active_object
    vol_box.name = "TorchAtmosphereVolume"
    vol_box.scale = (3.20, 2.80, 1.44)
    m_vol = bpy.data.materials.new("NightMistVolume")
    m_vol.use_nodes = True
    vnt = m_vol.node_tree
    vnt.nodes.clear()
    v_out = vnt.nodes.new("ShaderNodeOutputMaterial")
    v_scat = vnt.nodes.new("ShaderNodeVolumeScatter")
    v_scat.inputs["Color"].default_value = (0.86, 0.93, 1.0, 1.0)
    v_scat.inputs["Density"].default_value = 0.017
    v_scat.inputs["Anisotropy"].default_value = 0.74
    vnt.links.new(v_scat.outputs["Volume"], v_out.inputs["Volume"])
    vol_box.data.materials.append(m_vol)
    vol_box.hide_render = True

    # Standing hero pose (matches Round 7 standing pose 1:1!)
    standing_pose = {
        "_root_z": HIP_Z - 0.003,
        "left_hip_roll": 5.8,
        "right_hip_roll": -5.8,
        "left_hip_yaw": 6.5,
        "right_hip_yaw": -6.5,
        "left_ankle_roll": -5.8,
        "right_ankle_roll": 5.8,
        "left_shoulder_roll": 15.5,
        "right_shoulder_roll": -15.5,
        "left_elbow": -10.0,
        "right_elbow": -10.0,
        "left_wrist": -32.0,
        "right_wrist": 32.0,
        "left_d1p": 42.0, "left_d1d": 44.0, "left_d2p": 42.0, "left_d2d": 46.0, "left_d3p": 42.0, "left_d3d": 46.0,
        "right_d1p": 42.0, "right_d1d": 44.0, "right_d2p": 42.0, "right_d2d": 46.0, "right_d3p": 42.0, "right_d3d": 46.0,
    }
    apply_pose(joints, pushrods, standing_pose)

    # =========================================================================
    # PANEL 1: "HITMONLEE, ACTIVATE" — 3/4 Hero Low-Light
    # =========================================================================
    bg_cam.inputs["Strength"].default_value = 0.90
    bg_refl.inputs["Strength"].default_value = 0.28
    key_light.data.energy = 32.0
    rim_cool_l.data.energy = 82.0
    rim_cool_r.data.energy = 54.0
    rear_key.data.energy = 0.0

    # Crisp cool-white OLED U-eyes + luxury monochrome hairline halos ON
    eye_bsdf.inputs["Base Color"].default_value = (0.86, 0.94, 1.0, 1.0)
    eye_bsdf.inputs["Emission Color"].default_value = (0.84, 0.93, 1.0, 1.0)
    eye_bsdf.inputs["Emission Strength"].default_value = 7.8
    m_led_halo.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.8
    m_tir_lens.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    for d in tir_discs:
        d.hide_render = True
    for s in torch_spots:
        s.data.energy = 0.0
    vol_box.hide_render = True

    cam.data.type = "PERSP"
    aim(cam, (2.55, -2.02, 0.80), (0.02, 0.0, 0.65), lens=72.0)
    scene.render.filepath = str(out_dir / "s4_night_activate.png")
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # PANEL 2: "HITMONLEE, TORCH" — Darker Night + Dual 5W TIR Pupil Spotlights
    # =========================================================================
    bg_cam.inputs["Strength"].default_value = 0.28
    bg_refl.inputs["Strength"].default_value = 0.22
    key_light.data.energy = 14.0
    rim_cool_l.data.energy = 68.0
    rim_cool_r.data.energy = 44.0
    rear_key.data.energy = 0.0

    # Standby dimmed U-eyes so the twin blazing TIR pupil emitters & forward floor pools steal the show!
    eye_bsdf.inputs["Emission Strength"].default_value = 1.5
    m_led_halo.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5.8
    m_tir_lens.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 65.0
    for d in tir_discs:
        d.hide_render = False
    for s in torch_spots:
        s.data.energy = 580.0
    vol_box.hide_render = False

    # Dramatic 3/4 framing showing crisp rim-lit Hitmonlee + BOTH glowing TIR beams landing completely inside the wet slate ahead!
    aim(cam, (2.78, -2.90, 1.06), (0.52, 0.02, 0.49), lens=48.0)
    scene.render.filepath = str(out_dir / "s4_night_torch.png")
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # PANEL 3: REAR 3/4 TELEMETRY — Backlit 4-Slot CNC Louvers & Joint Halos
    # =========================================================================
    bg_cam.inputs["Strength"].default_value = 0.85
    bg_refl.inputs["Strength"].default_value = 0.30
    key_light.data.energy = 18.0
    rim_cool_l.data.energy = 62.0
    rim_cool_r.data.energy = 78.0
    rear_key.data.energy = 38.0

    eye_bsdf.inputs["Emission Strength"].default_value = 6.0
    m_led_halo.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.8
    m_led_louver.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5.2
    lo_louver.data.energy = 2.6
    for d in tir_discs:
        d.hide_render = True
    for s in torch_spots:
        s.data.energy = 0.0
    vol_box.hide_render = True

    aim(cam, (-2.42, -1.88, 0.84), (0.0, 0.0, 0.66), lens=72.0)
    scene.render.filepath = str(out_dir / "s4_night_rear.png")
    bpy.ops.render.render(write_still=True)

    print("Rendered all 3 BLENDER CYCLES low-light/night showcase panels cleanly!")


def main() -> None:
    if "--" in sys.argv:
        argv = sys.argv[sys.argv.index("--") + 1 :]
    else:
        argv = sys.argv[1:]
    emb_dir = Path(argv[0]).resolve()
    _run_blender_lowlight(emb_dir)


if __name__ == "__main__":
    main()
