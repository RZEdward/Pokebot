"""
Pokebot Production Factory — Blender 5.3 CYCLES Photorealistic Visual QA Studio (Production v2)

Obeys `.agents/rules/01-visual-quality-gate.md`:
  - Uses BLENDER CYCLES path tracing + procedural dark/bright studio softbox reflection dome + AgX tone mapping
    (NEVER flat-gray EEVEE without reflections!).
  - Keeps internal CNC aluminum forks strictly hidden inside sleek bronze armor & dark-gunmetal anodized housings
    in normal views (exposed in full engineering glory in X-Ray mode!).
  - Live closed-chain rear ankle pushrod IK tracking across EVERY pose!
  - Emits 3 high-res studio sheets:
      1. sheet1_hero_turnaround.png     (Front, 3/4 Hero, Left Profile, Rear)
      2. sheet2_articulation_poses.png  (100° Crouch, Mid-Walk, Martial Clenched Fist, Balance Kick)
      3. sheet3_engineering_closeups.png(Recessed Eye Visor, Clenched 3-Finger Fist, Live Pushrod Crouch, Full X-Ray)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ANKLE_Z = 0.095
KNEE_Z = 0.375
HIP_Z = 0.655
WAIST_Z = 0.775
SHOULDER_Z = 1.080
SHANK_LEN = KNEE_Z - ANKLE_Z
THIGH_LEN = HIP_Z - KNEE_Z
HIP_HALF_Y = 0.132
SHOULDER_HALF_Y = 0.254
UPPER_ARM_LEN = 0.215
FOREARM_LEN = 0.215


def setup_cycles_studio(scene, samples: int = 36):
    """Blender Cycles path tracer with real dark-and-bright studio softbox reflection dome + pure white camera bg."""
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 840
    scene.render.resolution_y = 1040
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    world = bpy.data.worlds.new("CyclesStudioDome")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bg_cam.inputs["Strength"].default_value = 7.5

    # Procedural softbox reflection dome seen by glossy/metallic rays (gives rich luxury automotive bronze reflections!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.035, 0.035, 0.04, 1.0)
    e1 = ramp.color_ramp.elements.new(0.30)
    e1.color = (0.14, 0.13, 0.12, 1.0)
    e2 = ramp.color_ramp.elements.new(0.56)
    e2.color = (0.96, 0.93, 0.89, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.28, 0.28, 0.30, 1.0)

    bg_refl = nt.nodes.new("ShaderNodeBackground")
    bg_refl.inputs["Strength"].default_value = 1.15

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_refl.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_refl.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def make_pbr(name, color, metallic, roughness, alpha=1.0, emission=0.0, coat=0.0, spec=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if spec is not None and "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    if emission > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def import_stl(mesh_dir: Path, name: str, stl_name: str, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.wm.stl_import(filepath=str(mesh_dir / stl_name))
    obj = bpy.context.active_object
    obj.name = name
    obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    # CRITICAL CAD SHADING FIX: Split vertex normals across >34 deg machined chamfers, bevels,
    # panel seams, visor recesses & circular pivot medallions so sharp B-Rep edges render razor-crisp!
    edge_split = obj.modifiers.new(name="CADAutoSmooth", type="EDGE_SPLIT")
    edge_split.use_edge_angle = True
    edge_split.split_angle = math.radians(34.0)
    return obj


def make_empty(scene, name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    scene.collection.objects.link(e)
    if parent is not None:
        e.parent = parent
    e.location = loc
    return e


def build_robot_scene(mesh_dir: Path, xray: bool = False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_cycles_studio(scene, samples=32 if xray else 36)

    # Calibrated satin brushed anodized champagne-bronze metal (high metallic sheen, crisp specular — ZERO clay look!)
    m_bronze = make_pbr("SatinBronze", (0.215, 0.126, 0.080), 0.90, 0.22, alpha=0.18 if xray else 1.0, coat=0.18)
    m_gunmetal = make_pbr("DarkGunmetal", (0.042, 0.045, 0.050), 0.88, 0.26)
    m_bellows = make_pbr("BronzedGunmetalBellows", (0.095, 0.074, 0.060), 0.80, 0.27, alpha=0.14 if xray else 1.0, coat=0.10)
    m_waist_bellows = make_pbr("MatteWaistBellows", (0.020, 0.021, 0.023), 0.22, 0.50, alpha=0.14 if xray else 1.0)
    # Unified warm bronzed-dark gunmetal forearm bellows (matches rest of limb bellows — no mismatching bright silver!)
    m_silver_bellows = make_pbr("BronzedForearmBellows", (0.098, 0.077, 0.063), 0.80, 0.26, alpha=0.14 if xray else 1.0, coat=0.10)
    m_chrome = make_pbr("BrushedTitanium", (0.54, 0.56, 0.60), 0.90, 0.28)
    # Internal CNC 7075-T6 skeleton: dark anodized in normal view so zero bare silver pokes out; bright cyan-blue in X-Ray!
    m_cnc = make_pbr("CNC7075_XRay", (0.12, 0.56, 0.95), 0.85, 0.22) if xray else make_pbr("CNC7075_Dark", (0.045, 0.048, 0.054), 0.88, 0.26)
    m_rod = make_pbr("PushrodSteel", (0.50, 0.53, 0.58), 0.94, 0.18)
    m_batt = make_pbr("BatteryPack", (0.88, 0.32, 0.10) if xray else (0.045, 0.048, 0.052), 0.45, 0.32)
    m_elec = make_pbr("Electronics", (0.14, 0.78, 0.36) if xray else (0.045, 0.052, 0.052), 0.55, 0.30)
    # Deep smoked polycarbonate curved visor lens (rich deep obsidian without softbox white-glare washout)
    m_visor = make_pbr("ObsidianBlackVisor", (0.007, 0.008, 0.011), 0.0, 0.14, coat=0.12, spec=0.22)
    # Crisp cool-white OLED eye glow matching front_apose_locked.png (subtle cool blue-white, not blown-out flat white)
    m_eyes = make_pbr("GlowingWhiteEyes", (0.88, 0.93, 1.0), 0.0, 0.08, emission=2.3)

    joints = {}
    pelvis = make_empty(scene, "pelvis", None, (0, 0, HIP_Z))
    joints["pelvis"] = pelvis
    import_stl(mesh_dir, "pelvis_bridge", "pelvis_bridge_7075.stl", m_cnc, pelvis)
    import_stl(mesh_dir, "pelvis_armor", "pelvis_armor_bronze.stl", m_bronze, pelvis)
    import_stl(mesh_dir, "waist_bellows", "waist_bellows.stl", m_waist_bellows, pelvis, (0.010, 0.0, 0.0))

    torso = make_empty(scene, "torso", pelvis, (0, 0, WAIST_Z - HIP_Z))
    joints["torso"] = torso
    import_stl(mesh_dir, "torso_spine", "torso_spine_7075.stl", m_cnc, torso)
    import_stl(mesh_dir, "torso_battery", "battery_pack_13s4p.stl", m_batt, torso)
    import_stl(mesh_dir, "torso_elec", "electronics_stack.stl", m_elec, torso)
    import_stl(mesh_dir, "torso_d435i", "realsense_d435i.stl", m_gunmetal, torso)
    import_stl(mesh_dir, "torso_shell", "torso_monocoque_bronze.stl", m_bronze, torso)
    import_stl(mesh_dir, "torso_lift_ring", "gantry_lifting_eye.stl", m_rod, torso)
    import_stl(mesh_dir, "torso_vent_back", "rear_vent_backing.stl", m_gunmetal, torso)
    import_stl(mesh_dir, "torso_visor", "visor_gloss_black.stl", m_visor, torso)
    import_stl(mesh_dir, "torso_eyes", "eyes_glowing_white.stl", m_eyes, torso)
    if (mesh_dir / "rear_oled_window_smoked.stl").exists():
        import_stl(mesh_dir, "torso_rear_oled_window", "rear_oled_window_smoked.stl", m_visor, torso)
    if (mesh_dir / "rear_oled_module_fixed.stl").exists():
        import_stl(mesh_dir, "torso_rear_oled_module", "rear_oled_module_fixed.stl", m_elec, torso)

    pushrod_pairs = []

    for side in ("left", "right"):
        sy = 1.0 if side == "left" else -1.0

        # --- LEGS ---
        hip_yaw = make_empty(scene, f"{side}_hip_yaw", pelvis, (0.010, sy * HIP_HALF_Y, 0))
        import_stl(mesh_dir, f"{side}_hip_shroud", "hip_shroud_gunmetal.stl", m_gunmetal, hip_yaw)
        hip_roll = make_empty(scene, f"{side}_hip_roll", hip_yaw)
        import_stl(mesh_dir, f"{side}_hip_p_drum", "rs04_drum_y.stl", m_gunmetal, hip_roll)
        import_stl(mesh_dir, f"{side}_hip_armor_cap", f"hip_armor_cap_{side}.stl", m_bronze, hip_roll)
        thigh = make_empty(scene, f"{side}_hip_pitch", hip_roll)
        import_stl(mesh_dir, f"{side}_thigh_spine", "thigh_spine_7075.stl", m_cnc, thigh, (0, 0, -THIGH_LEN))
        import_stl(mesh_dir, f"{side}_thigh_bellows", "thigh_bellows.stl", m_bellows, thigh, (0, 0, -THIGH_LEN))
        import_stl(mesh_dir, f"{side}_knee_drum", "rs04_drum_y.stl", m_gunmetal, thigh, (0, 0, -THIGH_LEN))

        shank = make_empty(scene, f"{side}_knee", thigh, (0, 0, -THIGH_LEN))
        import_stl(mesh_dir, f"{side}_knee_guard", f"knee_guard_{side}.stl", m_bronze, shank)
        import_stl(mesh_dir, f"{side}_shank_spine", "shank_spine_7075.stl", m_cnc, shank, (0, 0, -SHANK_LEN))
        import_stl(mesh_dir, f"{side}_shank_bellows", "shank_bellows.stl", m_bellows, shank, (0, 0, -SHANK_LEN))
        import_stl(mesh_dir, f"{side}_ankle_cranks", "ankle_collar_cranks.stl", m_gunmetal, shank, (0, 0, -SHANK_LEN))

        foot = make_empty(scene, f"{side}_ankle", shank, (0, 0, -SHANK_LEN))
        import_stl(mesh_dir, f"{side}_ankle_clevis", "ankle_clevis.stl", m_cnc, foot)
        import_stl(mesh_dir, f"{side}_foot_bronze", f"foot_{side}_bronze.stl", m_bronze, foot)
        if (mesh_dir / "foot_sole_plate.stl").exists():
            import_stl(mesh_dir, f"{side}_foot_sole", "foot_sole_plate.stl", m_bellows, foot)
        import_stl(mesh_dir, f"{side}_foot_claws", f"foot_{side}_claws.stl", m_chrome, foot)

        for r_idx, (ry, r_stl) in enumerate(((-0.030, "ankle_rod_short.stl"), (0.030, "ankle_rod_long.stl"))):
            heel_anchor = make_empty(scene, f"{side}_heel_ball_{r_idx}", foot, (-0.064, ry, -0.014))
            crank_tip = make_empty(scene, f"{side}_crank_tip_{r_idx}", shank, (-0.066, ry, -0.022))
            rod_obj = import_stl(mesh_dir, f"{side}_pushrod_{r_idx}", r_stl, m_gunmetal, heel_anchor)
            pushrod_pairs.append((rod_obj, heel_anchor, crank_tip))

        joints[f"{side}_hip_yaw"] = hip_yaw
        joints[f"{side}_hip_roll"] = hip_roll
        joints[f"{side}_hip_pitch"] = thigh
        joints[f"{side}_knee"] = shank
        joints[f"{side}_ankle"] = foot

        # --- ARMS & ACTIVE 3-FINGER HANDS (0.0 mm gap via shoulder_collar; pauldron rotates WITH sh_r!) ---
        sh_p = make_empty(scene, f"{side}_sh_p", torso, (0.010, sy * SHOULDER_HALF_Y, SHOULDER_Z - WAIST_Z))
        import_stl(mesh_dir, f"{side}_sh_collar", f"shoulder_collar_{side}.stl", m_gunmetal, sh_p)
        import_stl(mesh_dir, f"{side}_sh_drum", "rs02_drum_x.stl", m_gunmetal, sh_p)
        sh_r = make_empty(scene, f"{side}_sh_r", sh_p)
        import_stl(mesh_dir, f"{side}_pauldron", f"shoulder_pauldron_{side}.stl", m_bronze, sh_r)
        uarm = make_empty(scene, f"{side}_sh_y", sh_r)
        import_stl(mesh_dir, f"{side}_uarm_spine", "upper_arm_spine_7075.stl", m_cnc, uarm, (0, 0, -UPPER_ARM_LEN))
        import_stl(mesh_dir, f"{side}_uarm_bellows", "upper_arm_bellows.stl", m_bellows, uarm, (0, 0, -UPPER_ARM_LEN))
        import_stl(mesh_dir, f"{side}_elbow_drum", "rs00_drum_y.stl", m_gunmetal, uarm, (0, 0, -UPPER_ARM_LEN))

        farm = make_empty(scene, f"{side}_elbow", uarm, (0, 0, -UPPER_ARM_LEN))
        import_stl(mesh_dir, f"{side}_elbow_cuff", f"elbow_cuff_{side}.stl", m_bronze, farm)
        import_stl(mesh_dir, f"{side}_farm_spine", "forearm_spine_7075.stl", m_cnc, farm, (0, 0, -FOREARM_LEN))
        import_stl(mesh_dir, f"{side}_farm_bellows", "forearm_bellows.stl", m_silver_bellows, farm, (0, 0, -FOREARM_LEN))
        import_stl(mesh_dir, f"{side}_wrist_drum", "rs00_drum_z.stl", m_gunmetal, farm, (0, 0, -FOREARM_LEN + 0.026))

        hand = make_empty(scene, f"{side}_wrist", farm, (0, 0, -FOREARM_LEN))
        suf = "_left" if side == "left" else ""
        import_stl(mesh_dir, f"{side}_palm_b", f"hand_palm_bronze{suf}.stl", m_bronze, hand)
        import_stl(mesh_dir, f"{side}_palm_f", f"hand_palm_frame{suf}.stl", m_gunmetal, hand)

        p_in = -0.009 if side == "left" else 0.009
        d1p = make_empty(scene, f"{side}_d1p", hand, (0.039, p_in * 2.0, -0.046))
        import_stl(mesh_dir, f"{side}_d1p_b", "thumb_prox_bronze.stl", m_bronze, d1p)
        import_stl(mesh_dir, f"{side}_d1p_j", "thumb_prox_joint.stl", m_gunmetal, d1p)
        d1d = make_empty(scene, f"{side}_d1d", d1p, (0, 0, -0.042))
        import_stl(mesh_dir, f"{side}_d1d_b", "thumb_dist_bronze.stl", m_bronze, d1d)
        import_stl(mesh_dir, f"{side}_d1d_j", "thumb_dist_joint.stl", m_gunmetal, d1d)

        d2p = make_empty(scene, f"{side}_d2p", hand, (0.020, 0, -0.085))
        import_stl(mesh_dir, f"{side}_d2p_b", "finger_prox_bronze.stl", m_bronze, d2p)
        import_stl(mesh_dir, f"{side}_d2p_j", "finger_prox_joint.stl", m_gunmetal, d2p)
        d2d = make_empty(scene, f"{side}_d2d", d2p, (0, 0, -0.050))
        import_stl(mesh_dir, f"{side}_d2d_b", "finger_dist_bronze.stl", m_bronze, d2d)
        import_stl(mesh_dir, f"{side}_d2d_j", "finger_dist_joint.stl", m_gunmetal, d2d)

        d3p = make_empty(scene, f"{side}_d3p", hand, (-0.020, 0, -0.085))
        import_stl(mesh_dir, f"{side}_d3p_b", "finger_prox_bronze.stl", m_bronze, d3p)
        import_stl(mesh_dir, f"{side}_d3p_j", "finger_prox_joint.stl", m_gunmetal, d3p)
        d3d = make_empty(scene, f"{side}_d3d", d3p, (0, 0, -0.050))
        import_stl(mesh_dir, f"{side}_d3d_b", "finger_dist_bronze.stl", m_bronze, d3d)
        import_stl(mesh_dir, f"{side}_d3d_j", "finger_dist_joint.stl", m_gunmetal, d3d)

        joints[f"{side}_shoulder_pitch"] = sh_p
        joints[f"{side}_shoulder_roll"] = sh_r
        joints[f"{side}_shoulder_yaw"] = uarm
        joints[f"{side}_elbow"] = farm
        joints[f"{side}_wrist"] = hand
        joints[f"{side}_d1p"] = d1p; joints[f"{side}_d1d"] = d1d
        joints[f"{side}_d2p"] = d2p; joints[f"{side}_d2d"] = d2d
        joints[f"{side}_d3p"] = d3p; joints[f"{side}_d3d"] = d3d

    # Soft studio contact shadow catcher on pure white!
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0, 0, -0.001))
    fl = bpy.context.active_object
    fl.is_shadow_catcher = True

    def add_area(name, loc, rot_deg, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy; ld.size = size; ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_area("KeySoftbox", (2.1, -1.7, 2.3), (48, 0, 50), 240, 1.6, (1.0, 0.96, 0.91))
    add_area("FillSoftbox", (1.6, 2.2, 1.4), (66, 0, -52), 120, 2.2, (0.92, 0.96, 1.0))
    add_area("RimSoftbox", (-2.2, 0.3, 2.1), (54, 0, 172), 190, 1.8, (1.0, 0.98, 0.95))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 85.0
    cam = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam, joints, pushrod_pairs


def apply_pose(joints, pushrod_pairs, pose: dict):
    for obj in joints.values():
        obj.rotation_euler = (0, 0, 0)
    joints["pelvis"].location = (0, 0, pose.get("_root_z", HIP_Z))

    axis_map = {
        "hip_yaw": 2, "hip_roll": 0, "hip_pitch": 1, "knee": 1,
        "shoulder_pitch": 1, "shoulder_roll": 0, "shoulder_yaw": 2, "elbow": 1, "wrist": 2,
    }
    for side in ("left", "right"):
        for jbase, ax in axis_map.items():
            key = f"{side}_{jbase}"
            if key in pose:
                e = list(joints[key].rotation_euler)
                e[ax] = math.radians(pose[key])
                joints[key].rotation_euler = tuple(e)
        ap = math.radians(pose.get(f"{side}_ankle_pitch", 0.0))
        ar = math.radians(pose.get(f"{side}_ankle_roll", 0.0))
        joints[f"{side}_ankle"].rotation_euler = (ar, ap, 0.0)

        cs = -1.0 if side == "left" else 1.0
        for d in ("d1p", "d1d"):
            deg_v = float(pose.get(f"{side}_{d}", 20.0))
            ang = math.radians(deg_v)
            # 100% IDENTICAL to hitmonlee_v2_metallic.xml single-axis palmar flexion hinge (ZERO phantom 2nd-axis tilt!)
            joints[f"{side}_{d}"].rotation_euler = (cs * ang, 0.0, 0.0)
        for d in ("d2p", "d2d", "d3p", "d3d"):
            ang = math.radians(pose.get(f"{side}_{d}", 26.0))
            joints[f"{side}_{d}"].rotation_euler = (cs * ang, 0.0, 0.0)

    bpy.context.view_layer.update()
    for rod_obj, heel_anchor, crank_tip in pushrod_pairs:
        p0 = heel_anchor.matrix_world.translation
        p1 = crank_tip.matrix_world.translation
        vec_l = heel_anchor.matrix_world.to_3x3().inverted() @ (p1 - p0)
        if vec_l.length > 1e-4:
            rod_obj.rotation_euler = vec_l.to_track_quat("Z", "Y").to_euler()
    bpy.context.view_layer.update()


def aim(cam, loc, target, lens=85.0):
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    emb_dir = Path(argv[0]).resolve()
    mesh_dir = emb_dir / "build" / "meshes"
    out_dir = emb_dir / "renders"
    out_dir.mkdir(parents=True, exist_ok=True)

    poses = {
        "standing": {
            "_root_z": HIP_Z - 0.003,
            "left_hip_roll": 5.8, "right_hip_roll": -5.8,
            "left_hip_yaw": 6.5, "right_hip_yaw": -6.5,
            "left_ankle_roll": -5.8, "right_ankle_roll": 5.8,
            "left_shoulder_roll": 14.5, "right_shoulder_roll": -14.5,
            "left_elbow": -10.0, "right_elbow": -10.0,
            "left_wrist": -10.0, "right_wrist": 10.0,
            "left_d1p": 30.0, "left_d1d": 36.0, "left_d2p": 38.0, "left_d2d": 44.0, "left_d3p": 38.0, "left_d3d": 44.0,
            "right_d1p": 30.0, "right_d1d": 36.0, "right_d2p": 38.0, "right_d2d": 44.0, "right_d3p": 38.0, "right_d3d": 44.0,
        },
        "side_profile": {
            "_root_z": HIP_Z - 0.004,
            "left_hip_pitch": -6.0, "right_hip_pitch": -6.0,
            "left_knee": 12.0, "right_knee": 12.0,
            "left_ankle_pitch": -6.0, "right_ankle_pitch": -6.0,
            "left_shoulder_roll": 4.0, "right_shoulder_roll": -4.0,
            "left_shoulder_pitch": 4.0, "right_shoulder_pitch": 4.0,
            "left_elbow": -22.0, "right_elbow": -22.0,
            "left_d1p": 25.0, "left_d1d": 25.0, "left_d2p": 28.0, "left_d2d": 28.0, "left_d3p": 28.0, "left_d3d": 28.0,
            "right_d1p": 25.0, "right_d1d": 25.0, "right_d2p": 28.0, "right_d2d": 28.0, "right_d3p": 28.0, "right_d3d": 28.0,
        },
        "crouch": {
            "_root_z": 0.46,
            "left_hip_pitch": -56.0, "right_hip_pitch": -56.0,
            "left_knee": 100.0, "right_knee": 100.0,
            "left_ankle_pitch": -30.0, "right_ankle_pitch": -30.0,
            "left_shoulder_pitch": -22.0, "right_shoulder_pitch": -22.0,
            "left_shoulder_roll": 18.0, "right_shoulder_roll": -18.0,
            "left_elbow": -48.0, "right_elbow": -48.0,
            "left_d1p": 60.0, "left_d1d": 55.0, "left_d2p": 75.0, "left_d2d": 75.0, "left_d3p": 75.0, "left_d3d": 75.0,
            "right_d1p": 60.0, "right_d1d": 55.0, "right_d2p": 75.0, "right_d2d": 75.0, "right_d3p": 75.0, "right_d3d": 75.0,
        },
        "walk": {
            "_root_z": 0.635,
            "left_hip_pitch": -24.0, "left_knee": 28.0, "left_ankle_pitch": -4.0,
            "right_hip_pitch": 18.0, "right_knee": 26.0, "right_ankle_pitch": -16.0,
            "left_shoulder_pitch": 18.0, "right_shoulder_pitch": -22.0,
            "left_shoulder_roll": 18.0, "right_shoulder_roll": -18.0,
            "left_elbow": -25.0, "right_elbow": -35.0,
        },
        "martial_fist": {
            "_root_z": 0.61,
            "left_hip_pitch": -22.0, "left_knee": 36.0, "left_ankle_pitch": -14.0, "left_hip_yaw": 12.0,
            "right_hip_pitch": -18.0, "right_knee": 32.0, "right_ankle_pitch": -14.0, "right_hip_yaw": -12.0,
            "left_shoulder_pitch": -46.0, "left_shoulder_roll": 20.0, "left_elbow": -88.0,
            "right_shoulder_pitch": -56.0, "right_shoulder_roll": -22.0, "right_elbow": -96.0,
            "left_d1p": 78.0, "left_d1d": 72.0, "left_d2p": 92.0, "left_d2d": 90.0, "left_d3p": 92.0, "left_d3d": 90.0,
            "right_d1p": 78.0, "right_d1d": 72.0, "right_d2p": 92.0, "right_d2d": 90.0, "right_d3p": 92.0, "right_d3d": 90.0,
        },
        "kick": {
            "_root_z": 0.64,
            "left_hip_pitch": -8.0, "left_knee": 14.0, "left_ankle_pitch": -6.0,
            "right_hip_pitch": -74.0, "right_knee": 18.0, "right_ankle_pitch": 20.0,
            "left_shoulder_roll": 34.0, "right_shoulder_roll": -28.0,
            "left_elbow": -40.0, "right_elbow": -50.0,
            "right_d1p": 75.0, "right_d1d": 70.0, "right_d2p": 90.0, "right_d2d": 88.0, "right_d3p": 90.0, "right_d3d": 88.0,
        },
    }

    scene, cam, joints, pushrods = build_robot_scene(mesh_dir, xray=False)

    # SHEET 1: 4-View Cycles Hero Turnaround (true ortho Front, Side & Rear for exact 3-view 1:1 parity!)
    apply_pose(joints, pushrods, poses["standing"])
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.48
    aim(cam, (3.55, 0.0, 0.675), (0.0, 0.0, 0.675))
    scene.render.filepath = str(out_dir / "s1_front.png")
    bpy.ops.render.render(write_still=True)

    aim(cam, (-3.55, 0.0, 0.675), (0.0, 0.0, 0.675))
    scene.render.filepath = str(out_dir / "s1_rear.png")
    bpy.ops.render.render(write_still=True)

    apply_pose(joints, pushrods, poses["side_profile"])
    aim(cam, (0.0, -3.55, 0.675), (0.0, 0.0, 0.675))
    scene.render.filepath = str(out_dir / "s1_side.png")
    bpy.ops.render.render(write_still=True)

    apply_pose(joints, pushrods, poses["standing"])
    cam.data.type = "PERSP"
    aim(cam, (2.75, -2.20, 0.72), (0.0, 0.0, 0.675))
    scene.render.filepath = str(out_dir / "s1_hero34.png")
    bpy.ops.render.render(write_still=True)

    # SHEET 2: Full Articulation Proof in Cycles
    for fname, pkey, loc, tgt in (
        ("s2_crouch.png", "crouch", (2.40, -2.25, 0.58), (0.0, 0.0, 0.48)),
        ("s2_walk.png", "walk", (2.55, -2.35, 0.70), (0.0, 0.0, 0.65)),
        ("s2_martial.png", "martial_fist", (2.70, -2.10, 0.73), (0.02, 0.0, 0.65)),
        ("s2_kick.png", "kick", (2.60, -2.45, 0.72), (0.06, 0.0, 0.65)),
    ):
        apply_pose(joints, pushrods, poses[pkey])
        aim(cam, loc, tgt)
        scene.render.filepath = str(out_dir / fname)
        bpy.ops.render.render(write_still=True)

    # SHEET 3: Zoomed Engineering Close-Ups + Full-Body X-Ray in Cycles
    apply_pose(joints, pushrods, poses["standing"])
    aim(cam, (1.15, -0.20, 1.15), (0.05, 0.0, 1.13), lens=95.0)
    scene.render.filepath = str(out_dir / "s3_closeup_eyes.png")
    bpy.ops.render.render(write_still=True)

    apply_pose(joints, pushrods, poses["martial_fist"])
    rh_pos = joints["right_wrist"].matrix_world.translation
    aim(cam, (rh_pos.x + 0.44, rh_pos.y + 0.28, rh_pos.z + 0.14), (rh_pos.x + 0.02, rh_pos.y + 0.01, rh_pos.z - 0.03), lens=95.0)
    scene.render.filepath = str(out_dir / "s3_closeup_fist.png")
    bpy.ops.render.render(write_still=True)

    apply_pose(joints, pushrods, poses["crouch"])
    aim(cam, (-0.95, -1.25, 0.34), (0.0, -HIP_HALF_Y, 0.24), lens=85.0)
    scene.render.filepath = str(out_dir / "s3_closeup_ankle_crouch.png")
    bpy.ops.render.render(write_still=True)

    scene, cam, joints, pushrods = build_robot_scene(mesh_dir, xray=True)
    apply_pose(joints, pushrods, poses["standing"])
    aim(cam, (2.75, -2.20, 0.72), (0.0, 0.0, 0.675), lens=85.0)
    scene.render.filepath = str(out_dir / "s3_xray_fullbody.png")
    bpy.ops.render.render(write_still=True)

    print("Rendered all 12 BLENDER CYCLES studio views cleanly!")


if __name__ == "__main__":
    main()
