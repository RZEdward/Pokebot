"""
Pokebot Production Factory — Low-Light "Hitmonlee, Activate" Cinematic Video Renderer

Renders a moody, path-traced Blender 5.3 Cycles 16:9 hero activation sequence
(`reports/videos/hitmonlee_activate_lowlight.mp4`) synchronized with the real
synthesized `assets/audio/hitmonlee_activate_cry.wav` audio track:

  - 0.00..0.85 s  STANDBY: Dark wet-slate architectural rim light, eyes dim,
                  subtle warm breathing shoulder-port standby hairline.
  - 0.85..2.05 s  ACTIVATING: Voice trigger ("Hitmonlee, Activate" / "飞腿郎，激活")
                  fires `hitmonlee_activate_cry.wav` as OLED U-eyes ignite crisp
                  cool-white and monochrome ice-white COB halos cascade top-down
                  (eyes -> shoulder ports -> hip arches -> concentric knee pivots)
                  while Hitmonlee transitions smoothly into his athletic ready stance.
  - 2.05..4.50 s  ACTIVE: Confident low-light hero orbital reveal with live wet-slate
                  reflections.

Run via Python:
  python -m pokebot_factory.render_activate_video embodiments/hitmonlee_v2
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path


def _smoothstep(x: float) -> float:
    u = max(0.0, min(1.0, float(x)))
    return u * u * (3.0 - 2.0 * u)


def _run_blender_frames(emb_dir: Path, frames_dir: Path, *, fps: int = 16, duration_s: float = 4.2, samples: int = 12) -> None:
    import bpy
    from mathutils import Vector

    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    from render_studio import (
        SHOULDER_Z,
        WAIST_Z,
        aim,
        apply_pose,
        build_robot_scene,
    )

    mesh_dir = emb_dir / "build" / "meshes"
    frames_dir.mkdir(parents=True, exist_ok=True)

    scene, cam, joints, pushrods = build_robot_scene(mesh_dir, xray=False)

    # Fast, clean, denoised 16:9 HD Cycles night studio
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.volume_bounces = 0
    scene.cycles.sample_clamp_indirect = 8.0
    scene.render.resolution_x = 960
    scene.render.resolution_y = 544
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.05

    # Remove daytime lights & white catcher
    for obj in list(scene.objects):
        if obj.type == "LIGHT" or getattr(obj, "is_shadow_catcher", False):
            bpy.data.objects.remove(obj, do_unlink=True)

    # 1. Dark architectural wet-slate reflective floor
    bpy.ops.mesh.primitive_plane_add(size=48.0, location=(0.0, 0.0, -0.001))
    floor_obj = bpy.context.active_object
    floor_obj.name = "DarkSlateFloor"
    m_floor = bpy.data.materials.new("DarkWetSlate")
    m_floor.use_nodes = True
    fnt = m_floor.node_tree
    f_bsdf = fnt.nodes["Principled BSDF"]
    f_bsdf.inputs["Base Color"].default_value = (0.015, 0.018, 0.024, 1.0)
    f_bsdf.inputs["Metallic"].default_value = 0.04
    if "Specular IOR Level" in f_bsdf.inputs:
        f_bsdf.inputs["Specular IOR Level"].default_value = 0.58
    if "Coat Weight" in f_bsdf.inputs:
        f_bsdf.inputs["Coat Weight"].default_value = 0.38
        f_bsdf.inputs["Coat Roughness"].default_value = 0.10

    tc = fnt.nodes.new("ShaderNodeTexCoord")
    noise_r = fnt.nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 18.0
    noise_r.inputs["Detail"].default_value = 6.0
    noise_r.inputs["Roughness"].default_value = 0.60
    map_r = fnt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.25
    map_r.inputs["From Max"].default_value = 0.78
    map_r.inputs["To Min"].default_value = 0.14
    map_r.inputs["To Max"].default_value = 0.34
    fnt.links.new(tc.outputs["Object"], noise_r.inputs["Vector"])
    fnt.links.new(noise_r.outputs["Fac"], map_r.inputs["Value"])
    fnt.links.new(map_r.outputs["Result"], f_bsdf.inputs["Roughness"])
    floor_obj.data.materials.append(m_floor)

    # 2. Dark night studio reflection dome
    world = bpy.data.worlds.new("CyclesLowLightActivateVideo")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    w_tc = wnt.nodes.new("ShaderNodeTexCoord")
    w_sep = wnt.nodes.new("ShaderNodeSeparateXYZ")

    cam_ramp = wnt.nodes.new("ShaderNodeValToRGB")
    cam_ramp.color_ramp.elements[0].position = 0.0
    cam_ramp.color_ramp.elements[0].color = (0.006, 0.009, 0.014, 1.0)
    e_mid = cam_ramp.color_ramp.elements.new(0.45)
    e_mid.color = (0.013, 0.018, 0.028, 1.0)
    cam_ramp.color_ramp.elements[1].position = 0.90
    cam_ramp.color_ramp.elements[1].color = (0.005, 0.007, 0.012, 1.0)
    bg_cam = wnt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 0.0

    refl_ramp = wnt.nodes.new("ShaderNodeValToRGB")
    refl_ramp.color_ramp.elements[0].position = 0.0
    refl_ramp.color_ramp.elements[0].color = (0.006, 0.008, 0.012, 1.0)
    r1 = refl_ramp.color_ramp.elements.new(0.38)
    r1.color = (0.04, 0.048, 0.062, 1.0)
    r2 = refl_ramp.color_ramp.elements.new(0.56)
    r2.color = (0.44, 0.46, 0.52, 1.0)
    refl_ramp.color_ramp.elements[1].position = 0.90
    refl_ramp.color_ramp.elements[1].color = (0.04, 0.05, 0.07, 1.0)
    bg_refl = wnt.nodes.new("ShaderNodeBackground")
    bg_refl.inputs["Strength"].default_value = 0.0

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

    # 3. Sculpted low-light rim & subtle grazing key lights
    def add_area(name, loc, target, energy, size, color, spread_deg: float = 80.0):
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

    key_light = add_area("NightGrazingKey", (2.3, -1.7, 2.3), (0.0, 0.0, 0.78), 0.0, 1.1, (1.0, 0.92, 0.84), spread_deg=82.0)
    rim_left = add_area("MoonRimLeft", (-2.1, 1.8, 2.7), (0.0, 0.0, 0.92), 0.0, 0.90, (0.72, 0.85, 1.0), spread_deg=68.0)
    rim_right = add_area("MoonRimRight", (-1.9, -2.0, 2.4), (0.0, 0.0, 0.88), 0.0, 0.90, (0.80, 0.90, 1.0), spread_deg=72.0)

    # 4. Separate cascading COB LED diffuser materials + dynamic OLED U-eye material
    def make_led_mat(name: str, color: tuple[float, float, float], strength: float):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
        return mat, bsdf

    m_sh, b_sh = make_led_mat("LedShoulderCascade", (1.0, 0.62, 0.22), 0.35)
    m_hip, b_hip = make_led_mat("LedHipCascade", (0.74, 0.89, 1.0), 0.0)
    m_knee, b_knee = make_led_mat("LedKneeCascade", (0.74, 0.89, 1.0), 0.0)
    m_eye, eye_bsdf = make_led_mat("EyeOLEDActivate", (0.02, 0.025, 0.035), 0.0)

    # Bind our dynamic OLED material directly onto `torso_eyes` so eyes start 100% DARK asleep in STANDBY
    # AND capture original vertex Z coordinates so eyelids smoothly peel open + blink like living AMOLED eyes!
    eye_meshes = []
    for obj in scene.objects:
        nm = obj.name.lower()
        if ("torso_eyes" in nm or "eyes_glowing" in nm or "eye_left" in nm or "eye_right" in nm) and "lift" not in nm:
            if obj.type == "MESH":
                obj.data.materials.clear()
                obj.data.materials.append(m_eye)
                orig_z = [float(v.co.z) for v in obj.data.vertices]
                if orig_z:
                    zc = 0.5 * (min(orig_z) + max(orig_z))
                    eye_meshes.append((obj, zc, orig_z))

    # Subtle recessed visor point light so glowing eyes cast real soft bounce onto the smoked brow lip
    ld_visor = bpy.data.lights.new("VisorEyeGlowBounce", type="POINT")
    ld_visor.color = (0.82, 0.93, 1.0)
    ld_visor.shadow_soft_size = 0.035
    ld_visor.energy = 0.0
    o_visor = bpy.data.objects.new("VisorEyeGlowBounce", ld_visor)
    scene.collection.objects.link(o_visor)
    o_visor.parent = joints["torso"]
    o_visor.location = (0.215, 0.0, 0.395)

    def add_torus_ring(name: str, parent, loc, rot_deg, major_r: float, minor_r: float, mat):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=72, minor_segments=18, major_radius=major_r, minor_radius=minor_r, location=(0, 0, 0)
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

    sh_z_loc = SHOULDER_Z - WAIST_Z
    for side, sy in (("left", 1.0), ("right", -1.0)):
        add_torus_ring(f"led_sh_{side}", joints["torso"], (0.010, sy * 0.2070, sh_z_loc), (90.0, 0.0, 0.0), 0.0520, 0.00120, m_sh)

    arch_profile = [
        (10.0, 0.0800), (22.0, 0.0915), (35.0, 0.1035), (48.0, 0.1128),
        (64.0, 0.1122), (90.0, 0.1110), (116.0, 0.1122), (132.0, 0.1128),
        (145.0, 0.1045), (158.0, 0.0930), (170.0, 0.0825),
    ]
    for side, sy in (("left", 1.0), ("right", -1.0)):
        pts = [(0.010 + 0.0608 * math.cos(math.radians(a)), sy * y_abs, -0.010 + 0.0608 * math.sin(math.radians(a))) for a, y_abs in arch_profile]
        add_spline_tube(f"led_hip_{side}", joints["pelvis"], pts, 0.00110, m_hip)

    for side in ("left", "right"):
        shank = joints[f"{side}_knee"]
        for flank, fy in (("outer", 1.0), ("inner", -1.0)):
            add_torus_ring(f"led_knee_{side}_{flank}", shank, (0.0, fy * 0.0401, -0.002), (90.0, 0.0, 0.0), 0.02825, 0.00105, m_knee)

    n_frames = max(2, int(round(fps * duration_s)))
    for i in range(n_frames):
        t = i / float(fps)

        # Smooth activation timeline (STANDBY 0..0.85s -> ACTIVATING 0.85..2.05s -> ACTIVE 2.05..4.20s)
        u_eye = _smoothstep((t - 0.85) / 0.55)
        u_sh = _smoothstep((t - 1.02) / 0.48)
        u_hip = _smoothstep((t - 1.24) / 0.48)
        u_knee = _smoothstep((t - 1.46) / 0.48)
        u_pose = _smoothstep((t - 0.95) / 1.05)

        # Living AMOLED eyelid aperture: closed sleeping slit -> peels open like a real eye -> crisp life blink @ 2.35s!
        blink = 1.0
        if 2.22 <= t <= 2.48:
            blink = min(1.0, max(0.10, abs(t - 2.35) / 0.13))
        lid_open = (0.06 + 0.94 * u_eye) * blink
        for e_obj, zc, orig_z in eye_meshes:
            for v, oz in zip(e_obj.data.vertices, orig_z):
                v.co.z = zc + (oz - zc) * lid_open
            e_obj.data.update()

        # Subtle surge peak during wake-up sweep (0.0 in complete darkness -> blazing AMOLED white!)
        eye_surge = math.exp(-((t - 1.22) / 0.22) ** 2) * 5.5
        eye_str = (9.2 * u_eye + eye_surge * u_eye) * (0.30 + 0.70 * blink)
        if eye_bsdf is not None:
            eye_bsdf.inputs["Emission Color"].default_value = (0.88, 0.95, 1.0, 1.0)
            eye_bsdf.inputs["Emission Strength"].default_value = eye_str
            eye_bsdf.inputs["Base Color"].default_value = (
                0.01 + 0.91 * u_eye,
                0.01 + 0.93 * u_eye,
                0.01 + 0.96 * u_eye,
                1.0,
            )
        ld_visor.energy = (1.15 * u_eye + 0.45 * eye_surge * 0.25 * u_eye) * (0.30 + 0.70 * blink)

        # Complete pitch darkness before t=0.85s (tiny faint amber standby breath on shoulders only)
        u_env = _smoothstep((t - 0.90) / 1.15)
        bg_cam.inputs["Strength"].default_value = 0.45 * u_env
        bg_refl.inputs["Strength"].default_value = 0.16 * u_env
        key_light.data.energy = 24.0 * u_env
        rim_left.data.energy = 68.0 * u_env
        rim_right.data.energy = 46.0 * u_env

        breath = 0.06 + 0.08 * (0.5 * (1.0 + math.sin(2.0 * math.pi * 0.55 * t)))
        sh_col = (
            (1.0 - u_sh) * 1.00 + u_sh * 0.74,
            (1.0 - u_sh) * 0.62 + u_sh * 0.89,
            (1.0 - u_sh) * 0.22 + u_sh * 1.00,
            1.0,
        )
        sh_surge = math.exp(-((t - 1.40) / 0.24) ** 2) * 3.5
        b_sh.inputs["Base Color"].default_value = sh_col
        b_sh.inputs["Emission Color"].default_value = sh_col
        b_sh.inputs["Emission Strength"].default_value = (1.0 - u_sh) * breath + u_sh * (8.2 + sh_surge)

        hip_surge = math.exp(-((t - 1.62) / 0.24) ** 2) * 2.8
        b_hip.inputs["Emission Strength"].default_value = u_hip * (7.6 + hip_surge)

        knee_surge = math.exp(-((t - 1.84) / 0.24) ** 2) * 2.8
        b_knee.inputs["Emission Strength"].default_value = u_knee * (7.6 + knee_surge)

        # Snap cleanly from relaxed pitch-dark standby -> REAL STAGGERED ORTHODOX BOXING GUARD STANCE!
        # Left lead foot lifts & steps forward (+16 cm staggered stride), right rear foot anchors back &
        # turns out (-18 deg), mini crouch/flex, lead left jab fist forward & rear right fist tight on cheek!
        step_lift = math.sin(math.pi * u_pose) ** 1.6
        apply_pose(
            joints,
            pushrods,
            {
                "left_hip_yaw": -8.0 * u_pose,
                "left_hip_roll": +2.5 * u_pose,
                "left_hip_pitch": -28.0 * u_pose - 14.0 * step_lift,
                "left_knee": +32.0 * u_pose + 22.0 * step_lift,
                "left_ankle_pitch": -4.0 * u_pose - 6.0 * step_lift,
                "right_hip_yaw": -19.0 * u_pose,
                "right_hip_roll": -2.5 * u_pose,
                "right_hip_pitch": -2.0 * u_pose,
                "right_knee": +23.0 * u_pose,
                "right_ankle_pitch": -20.5 * u_pose,
                "left_shoulder_roll": 10.0 + 5.0 * u_pose,
                "right_shoulder_roll": -(10.0 + 4.0 * u_pose),
                "left_shoulder_pitch": -4.0 - 68.0 * u_pose,
                "right_shoulder_pitch": -4.0 - 56.0 * u_pose,
                "left_shoulder_yaw": -26.0 * u_pose,
                "right_shoulder_yaw": +30.0 * u_pose,
                "left_elbow": -6.0 - 82.0 * u_pose,
                "right_elbow": -6.0 - 100.0 * u_pose,
                "left_digit1_prox": 10.0 + 70.0 * u_pose,
                "left_digit2_prox": 10.0 + 76.0 * u_pose,
                "left_digit3_prox": 10.0 + 78.0 * u_pose,
                "right_digit1_prox": 10.0 + 70.0 * u_pose,
                "right_digit2_prox": 10.0 + 76.0 * u_pose,
                "right_digit3_prox": 10.0 + 78.0 * u_pose,
            },
        )

        # Smooth cinematic hero camera: starts FULL-BODY head-to-claws reflected on wet slate,
        # then smoothly pushes in & arcs toward upper torso & glowing U-eyes with generous crown headroom!
        u_cam = _smoothstep(t / duration_s)
        az_deg = -32.0 + 24.0 * u_cam
        dist = 3.45 - 0.80 * u_cam
        cam_z = 0.82 + 0.14 * u_cam
        tgt_z = 0.69 + 0.14 * u_cam
        cx = dist * math.cos(math.radians(az_deg))
        cy = dist * math.sin(math.radians(az_deg))
        aim(cam, (cx, cy, cam_z), (0.0, 0.0, tgt_z), lens=38.0)

        scene.render.filepath = str(frames_dir / f"frame_{i:04d}.png")
        bpy.ops.render.render(write_still=True)


def compose_activate_mp4(emb_dir: Path, frames_dir: Path, *, fps: int = 16) -> tuple[Path, Path]:
    """Overlay crisp cinematic captions, encode H.264 MP4, and mux `hitmonlee_activate_cry.wav` at t=0.85s."""
    import imageio.v2 as imageio
    import imageio_ffmpeg
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        raise FileNotFoundError(f"No rendered frames found in {frames_dir}")

    def _font(sz: int, bold: bool = False):
        cands = [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"] if bold else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
        for c in cands:
            if Path(c).exists():
                try:
                    return ImageFont.truetype(c, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    f_badge = _font(15, bold=True)
    f_sub = _font(19, bold=True)

    vid_dir = emb_dir / "reports" / "videos"
    vid_dir.mkdir(parents=True, exist_ok=True)
    silent_mp4 = vid_dir / "_tmp_activate_silent.mp4"
    final_mp4 = vid_dir / "hitmonlee_activate_lowlight.mp4"
    keyframe_png = vid_dir / "hitmonlee_activate_lowlight_strip.png"

    keyframes: list[Image.Image] = []
    pick_indices = [4, int(len(frames) * 0.28), int(len(frames) * 0.48), len(frames) - 4]

    with imageio.get_writer(str(silent_mp4), fps=fps, codec="libx264", quality=8, macro_block_size=16) as writer:
        for idx, fp in enumerate(frames):
            t = idx / float(fps)
            im = Image.open(fp).convert("RGBA")
            ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(ov)

            # Sleek translucent top-left telemetry pill
            if t < 0.85:
                st_txt, st_col = "STANDBY  •  COMPLETE DARKNESS", (245, 178, 92, 235)
            elif t < 2.05:
                st_txt, st_col = "ACTIVATING  •  LIVING EYES + HALO CASCADE", (165, 224, 255, 245)
            else:
                st_txt, st_col = "ACTIVE  •  MARTIAL GUARD STANCE ONLINE", (126, 236, 178, 245)

            dr.rounded_rectangle([(18, 16), (430, 48)], radius=8, fill=(10, 14, 22, 175), outline=(54, 70, 94, 170))
            dr.text((32, 23), st_txt, fill=st_col, font=f_badge)

            # Subtle bottom voice prompt caption when Ross says "Hitmonlee, Activate"
            if 0.65 <= t <= 2.75:
                cap = 'VOICE: "Hitmonlee, Activate"   |   LGT-01 Monochrome Wake Sequence'
                dr.rounded_rectangle([(18, im.height - 54), (im.width - 18, im.height - 16)], radius=8, fill=(10, 14, 22, 185), outline=(60, 82, 112, 175))
                dr.text((34, im.height - 46), cap, fill=(232, 242, 255, 245), font=f_sub)

            comp = Image.alpha_composite(im, ov).convert("RGB")
            writer.append_data(np.asarray(comp))
            if idx in pick_indices:
                keyframes.append(comp.copy())

    # Save 4-frame progression strip so we can visually inspect STANDBY -> IGNITE -> CASCADE -> ACTIVE!
    if keyframes:
        tw, th = 480, 272
        strip = Image.new("RGB", (tw * len(keyframes), th), (10, 13, 18))
        for k_i, kf in enumerate(keyframes):
            strip.paste(kf.resize((tw, th), Image.Resampling.LANCZOS), (k_i * tw, 0))
        strip.save(keyframe_png)

    # Mux synthesized `hitmonlee_activate_cry.wav` cleanly at t = 0.85 s (850 ms delay)!
    vid_dur = len(frames) / float(fps)
    wav_path = emb_dir / "assets" / "audio" / "hitmonlee_activate_cry.wav"
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    if wav_path.exists():
        cmd = [
            ffmpeg_exe,
            "-y",
            "-i", str(silent_mp4),
            "-i", str(wav_path),
            "-filter_complex", f"[1:a]adelay=850|850,apad=whole_dur={vid_dur:.3f}[aud]",
            "-map", "0:v:0",
            "-map", "[aud]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-t", f"{vid_dur:.3f}",
            "-movflags", "+faststart",
            str(final_mp4),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        silent_mp4.unlink(missing_ok=True)
    else:
        silent_mp4.replace(final_mp4)

    shutil.rmtree(frames_dir, ignore_errors=True)
    return final_mp4, keyframe_png


def _find_blender_exe() -> Path:
    for cand in (
        Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"),
    ):
        if cand.exists():
            return cand
    found = shutil.which("blender")
    if found:
        return Path(found)
    raise FileNotFoundError("Blender executable not found on PATH or standard install dirs.")


def render_activate_lowlight_video(embodiment_dir: str | Path, *, fps: int = 16, duration_s: float = 4.2, samples: int = 12) -> tuple[Path, Path]:
    emb = Path(embodiment_dir).resolve()
    frames_dir = emb / "renders" / "_tmp_activate_frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    bl = _find_blender_exe()
    cmd = [
        str(bl),
        "--background",
        "--python-exit-code", "1",
        "--python", str(Path(__file__).resolve()),
        "--",
        str(emb),
        str(frames_dir),
        str(fps),
        str(duration_s),
        str(samples),
    ]
    subprocess.run(cmd, check=True)
    return compose_activate_mp4(emb, frames_dir, fps=fps)


if __name__ == "__main__":
    if "--" in sys.argv:
        idx = sys.argv.index("--")
        a = sys.argv[idx + 1 :]
        _run_blender_frames(
            Path(a[0]).resolve(),
            Path(a[1]).resolve(),
            fps=int(a[2]) if len(a) > 2 else 16,
            duration_s=float(a[3]) if len(a) > 3 else 4.2,
            samples=int(a[4]) if len(a) > 4 else 12,
        )
    else:
        target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("embodiments/hitmonlee_v2")
        mp4, strip = render_activate_lowlight_video(target)
        print("ACTIVATION VIDEO READY:", mp4, strip)
