"""
Pokebot Production Factory — Blender 5.3 Photorealistic Visual QA Studio (Full-Body + Live Closed-Chain IK)

Run via Blender headless:
  blender --background --python src/pokebot_factory/render_studio.py -- <embodiment_dir>

Emits 3 studio-lit photorealistic visual approval sheets into <embodiment_dir>/renders/:
  1. sheet1_hero_turnaround.png     — Front, 3/4 Hero, Left Profile, Rear (verifying corrected eyes, rear hatch, lifting eye)
  2. sheet2_articulation_poses.png  — Deep Crouch 102°, Mid-Walk, Martial-Arts Guard w/ Tight Clenched Fist, Balance Kick
  3. sheet3_engineering_closeups.png— Official Eye Visor Close-Up, Open vs. Tight Clenched 3-Finger Hand, Knee & Live Rear Pushrod Ankle, Full-Body X-Ray CNC Skeleton
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ANKLE_Z = 0.095
KNEE_Z = 0.375
HIP_Z = 0.675
WAIST_Z = 0.770
SHOULDER_Z = 1.065
SHANK_LEN = KNEE_Z - ANKLE_Z
THIGH_LEN = HIP_Z - KNEE_Z
HIP_HALF_Y = 0.130
SHOULDER_HALF_Y = 0.258
UPPER_ARM_LEN = 0.215
FOREARM_LEN = 0.220


def make_pbr(name, color, metallic, roughness, alpha=1.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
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
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1100

    world = bpy.data.worlds.new("Studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.94, 0.94, 0.95, 1.0)
    bg.inputs[1].default_value = 0.92

    # Rich Nintendo-meets-Boston-Dynamics PBR materials
    m_bronze = make_pbr("SatinBronze", (0.35, 0.215, 0.13), 0.82, 0.27, alpha=0.18 if xray else 1.0)
    m_gunmetal = make_pbr("DarkGunmetal", (0.07, 0.078, 0.092), 0.90, 0.24)
    m_bellows = make_pbr("CharcoalBellows", (0.042, 0.045, 0.052), 0.36, 0.38, alpha=0.14 if xray else 1.0)
    m_chrome = make_pbr("BrushedChrome", (0.86, 0.88, 0.91), 0.98, 0.12)
    m_cnc = make_pbr("CNC7075", (0.14, 0.58, 0.94) if xray else (0.65, 0.70, 0.75), 0.90, 0.22)
    m_batt = make_pbr("BatteryPack", (0.85, 0.32, 0.12) if xray else (0.12, 0.13, 0.15), 0.45, 0.35)
    m_elec = make_pbr("Electronics", (0.18, 0.75, 0.38) if xray else (0.10, 0.15, 0.12), 0.55, 0.30)
    m_visor = make_pbr("GlossBlackVisor", (0.01, 0.01, 0.014), 0.15, 0.04)
    m_eyes = make_pbr("GlowingWhiteEyes", (0.98, 0.99, 1.0), 0.0, 0.10, emission=2.6)

    joints = {}
    pelvis = make_empty(scene, "pelvis", None, (0, 0, HIP_Z))
    joints["pelvis"] = pelvis
    import_stl(mesh_dir, "pelvis_bridge", "pelvis_bridge_7075.stl", m_cnc, pelvis)
    import_stl(mesh_dir, "pelvis_armor", "pelvis_armor_bronze.stl", m_bronze, pelvis)
    import_stl(mesh_dir, "waist_bellows", "waist_bellows.stl", m_bellows, pelvis)

    torso = make_empty(scene, "torso", pelvis, (0, 0, WAIST_Z - HIP_Z))
    joints["torso"] = torso
    import_stl(mesh_dir, "torso_spine", "torso_spine_7075.stl", m_cnc, torso)
    import_stl(mesh_dir, "torso_battery", "battery_pack_13s4p.stl", m_batt, torso)
    import_stl(mesh_dir, "torso_elec", "electronics_stack.stl", m_elec, torso)
    import_stl(mesh_dir, "torso_lift", "gantry_lifting_eye.stl", m_chrome, torso)
    import_stl(mesh_dir, "torso_d435i", "realsense_d435i.stl", m_gunmetal, torso)
    import_stl(mesh_dir, "torso_louvers", "rear_cooling_louvers.stl", m_gunmetal, torso)
    import_stl(mesh_dir, "torso_shell", "torso_monocoque_bronze.stl", m_bronze, torso)
    import_stl(mesh_dir, "torso_visor", "visor_gloss_black.stl", m_visor, torso)
    import_stl(mesh_dir, "torso_eyes", "eyes_glowing_white.stl", m_eyes, torso)
    import_stl(mesh_dir, "torso_pupils", "eyes_camera_pupils.stl", m_visor, torso)
    import_stl(mesh_dir, "torso_cam_win", "d435i_optical_window.stl", m_visor, torso)

    # Track live pushrod endpoints for dynamic closed-chain IK in EVERY pose!
    pushrod_pairs = []

    for side in ("left", "right"):
        sy = 1.0 if side == "left" else -1.0

        # --- LEGS ---
        hip_yaw = make_empty(scene, f"{side}_hip_yaw", pelvis, (0, sy * HIP_HALF_Y, 0))
        import_stl(mesh_dir, f"{side}_hip_r_drum", "rs03_drum_x.stl", m_gunmetal, hip_yaw)
        hip_roll = make_empty(scene, f"{side}_hip_roll", hip_yaw)
        import_stl(mesh_dir, f"{side}_hip_p_drum", "rs04_drum_y.stl", m_gunmetal, hip_roll)
        thigh = make_empty(scene, f"{side}_hip_pitch", hip_roll)
        import_stl(mesh_dir, f"{side}_thigh_spine", "thigh_spine_7075.stl", m_cnc, thigh, (0, 0, -THIGH_LEN))
        import_stl(mesh_dir, f"{side}_thigh_bellows", "thigh_bellows.stl", m_bellows, thigh, (0, 0, -THIGH_LEN))
        import_stl(mesh_dir, f"{side}_knee_drum", "rs04_drum_y.stl", m_gunmetal, thigh, (0, 0, -THIGH_LEN))

        shank = make_empty(scene, f"{side}_knee", thigh, (0, 0, -THIGH_LEN))
        import_stl(mesh_dir, f"{side}_knee_guard", "knee_guard_bronze.stl", m_bronze, shank)
        import_stl(mesh_dir, f"{side}_shank_spine", "shank_spine_7075.stl", m_cnc, shank, (0, 0, -SHANK_LEN))
        import_stl(mesh_dir, f"{side}_shank_bellows", "shank_bellows.stl", m_bellows, shank, (0, 0, -SHANK_LEN))
        import_stl(mesh_dir, f"{side}_ankle_cranks", "ankle_collar_cranks.stl", m_gunmetal, shank, (0, 0, -SHANK_LEN))

        foot = make_empty(scene, f"{side}_ankle", shank, (0, 0, -SHANK_LEN))
        import_stl(mesh_dir, f"{side}_ankle_clevis", "ankle_clevis.stl", m_cnc, foot)
        import_stl(mesh_dir, f"{side}_foot_bronze", f"foot_{side}_bronze.stl", m_bronze, foot)
        import_stl(mesh_dir, f"{side}_foot_claws", f"foot_{side}_claws.stl", m_chrome, foot)

        # Live closed-chain rear pushrods (pinned to heel ball on foot & aimed straight at shank crank tip!)
        for r_idx, (ry, zc, r_stl) in enumerate(((-0.032, 0.145, "ankle_rod_short.stl"), (0.032, 0.190, "ankle_rod_long.stl"))):
            heel_anchor = make_empty(scene, f"{side}_heel_ball_{r_idx}", foot, (-0.052, ry, -0.005))
            crank_tip = make_empty(scene, f"{side}_crank_tip_{r_idx}", shank, (-0.052, ry, zc - SHANK_LEN))
            rod_obj = import_stl(mesh_dir, f"{side}_pushrod_{r_idx}", r_stl, m_cnc, heel_anchor)
            pushrod_pairs.append((rod_obj, heel_anchor, crank_tip))

        joints[f"{side}_hip_yaw"] = hip_yaw
        joints[f"{side}_hip_roll"] = hip_roll
        joints[f"{side}_hip_pitch"] = thigh
        joints[f"{side}_knee"] = shank
        joints[f"{side}_ankle"] = foot

        # --- ARMS & ACTIVE 3-FINGER HANDS ---
        sh_p = make_empty(scene, f"{side}_sh_p", torso, (0, sy * SHOULDER_HALF_Y, SHOULDER_Z - WAIST_Z))
        import_stl(mesh_dir, f"{side}_sh_drum", "rs02_drum_y.stl", m_gunmetal, sh_p)
        import_stl(mesh_dir, f"{side}_pauldron", f"shoulder_pauldron_{side}.stl", m_bronze, sh_p)
        sh_r = make_empty(scene, f"{side}_sh_r", sh_p)
        uarm = make_empty(scene, f"{side}_sh_y", sh_r)
        import_stl(mesh_dir, f"{side}_uarm_spine", "upper_arm_spine_7075.stl", m_cnc, uarm, (0, 0, -UPPER_ARM_LEN))
        import_stl(mesh_dir, f"{side}_uarm_bellows", "upper_arm_bellows.stl", m_bellows, uarm, (0, 0, -UPPER_ARM_LEN))
        import_stl(mesh_dir, f"{side}_elbow_drum", "rs00_drum_y.stl", m_gunmetal, uarm, (0, 0, -UPPER_ARM_LEN))

        farm = make_empty(scene, f"{side}_elbow", uarm, (0, 0, -UPPER_ARM_LEN))
        import_stl(mesh_dir, f"{side}_elbow_cuff", "elbow_cuff_bronze.stl", m_bronze, farm)
        import_stl(mesh_dir, f"{side}_farm_spine", "forearm_spine_7075.stl", m_cnc, farm, (0, 0, -FOREARM_LEN))
        import_stl(mesh_dir, f"{side}_farm_bellows", "forearm_bellows.stl", m_bellows, farm, (0, 0, -FOREARM_LEN))
        import_stl(mesh_dir, f"{side}_wrist_drum", "rs00_drum_z.stl", m_gunmetal, farm, (0, 0, -FOREARM_LEN))

        hand = make_empty(scene, f"{side}_wrist", farm, (0, 0, -FOREARM_LEN))
        suf = "_left" if side == "left" else ""
        import_stl(mesh_dir, f"{side}_palm_b", f"hand_palm_bronze{suf}.stl", m_bronze, hand)
        import_stl(mesh_dir, f"{side}_palm_f", f"hand_palm_frame{suf}.stl", m_gunmetal, hand)

        p_in = -0.008 if side == "left" else 0.008
        d1p = make_empty(scene, f"{side}_d1p", hand, (0.034, p_in, -0.054))
        import_stl(mesh_dir, f"{side}_d1p_b", "thumb_prox_bronze.stl", m_bronze, d1p)
        import_stl(mesh_dir, f"{side}_d1p_j", "thumb_prox_joint.stl", m_gunmetal, d1p)
        d1d = make_empty(scene, f"{side}_d1d", d1p, (0, 0, -0.034))
        import_stl(mesh_dir, f"{side}_d1d_b", "thumb_dist_bronze.stl", m_bronze, d1d)
        import_stl(mesh_dir, f"{side}_d1d_j", "thumb_dist_joint.stl", m_gunmetal, d1d)

        d2p = make_empty(scene, f"{side}_d2p", hand, (0.016, 0, -0.078))
        import_stl(mesh_dir, f"{side}_d2p_b", "finger_prox_bronze.stl", m_bronze, d2p)
        import_stl(mesh_dir, f"{side}_d2p_j", "finger_prox_joint.stl", m_gunmetal, d2p)
        d2d = make_empty(scene, f"{side}_d2d", d2p, (0, 0, -0.042))
        import_stl(mesh_dir, f"{side}_d2d_b", "finger_dist_bronze.stl", m_bronze, d2d)
        import_stl(mesh_dir, f"{side}_d2d_j", "finger_dist_joint.stl", m_gunmetal, d2d)

        d3p = make_empty(scene, f"{side}_d3p", hand, (-0.018, 0, -0.078))
        import_stl(mesh_dir, f"{side}_d3p_b", "finger_prox_bronze.stl", m_bronze, d3p)
        import_stl(mesh_dir, f"{side}_d3p_j", "finger_prox_joint.stl", m_gunmetal, d3p)
        d3d = make_empty(scene, f"{side}_d3d", d3p, (0, 0, -0.042))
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

    # Studio floor
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0, 0, -0.001))
    fl = bpy.context.active_object
    fl.data.materials.append(make_pbr("StudioFloor", (0.93, 0.93, 0.94), 0.0, 0.85))

    # 3-point crisp studio product lighting
    def add_area(name, loc, rot_deg, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy; ld.size = size; ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_area("Key", (2.0, -1.8, 2.2), (50, 0, 48), 260, 1.8, (1.0, 0.96, 0.91))
    add_area("Fill", (1.6, 2.0, 1.4), (68, 0, -52), 140, 2.2, (0.90, 0.94, 1.0))
    add_area("Rim", (-2.2, 0.4, 2.1), (56, 0, 170), 220, 2.0, (1.0, 0.98, 0.95))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 85.0
    cam = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam, joints, pushrod_pairs


def apply_pose(joints, pushrod_pairs, pose: dict):
    # Reset all joints to neutral
    for k, obj in joints.items():
        obj.rotation_euler = (0, 0, 0)
    joints["pelvis"].location = (0, 0, pose.get("_root_z", HIP_Z))

    # Map pose keys cleanly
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
        # Ankle has pitch (Y) & roll (X)
        ap = math.radians(pose.get(f"{side}_ankle_pitch", 0.0))
        ar = math.radians(pose.get(f"{side}_ankle_roll", 0.0))
        joints[f"{side}_ankle"].rotation_euler = (ar, ap, 0.0)

        # Active 3-finger curl (right curls +X, left curls -X; thumb curls -Y!)
        cs = -1.0 if side == "left" else 1.0
        for d in ("d1p", "d1d"):
            ang = math.radians(pose.get(f"{side}_{d}", 12.0))
            joints[f"{side}_{d}"].rotation_euler = (cs * ang * 0.35, -ang, 0.0)
        for d in ("d2p", "d2d", "d3p", "d3d"):
            ang = math.radians(pose.get(f"{side}_{d}", 14.0))
            joints[f"{side}_{d}"].rotation_euler = (cs * ang, 0.0, 0.0)

    # Update depsgraph so live closed-chain rear ankle pushrods aim EXACTLY from heel ball -> shank crank tip!
    bpy.context.view_layer.update()
    for rod_obj, heel_anchor, crank_tip in pushrod_pairs:
        p0 = heel_anchor.matrix_world.translation
        p1 = crank_tip.matrix_world.translation
        vec_w = p1 - p0
        # Convert world vector into heel_anchor local frame so rod aligns its +Z axis with vec_local!
        rot_inv = heel_anchor.matrix_world.to_3x3().inverted()
        vec_l = rot_inv @ vec_w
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
            "_root_z": HIP_Z,
            "left_shoulder_roll": 14.0, "right_shoulder_roll": -14.0,
            "left_elbow": -14.0, "right_elbow": -14.0,
            "left_d1p": 18.0, "left_d1d": 22.0, "left_d2p": 22.0, "left_d2d": 28.0, "left_d3p": 22.0, "left_d3d": 28.0,
            "right_d1p": 18.0, "right_d1d": 22.0, "right_d2p": 22.0, "right_d2d": 28.0, "right_d3p": 22.0, "right_d3d": 28.0,
        },
        "crouch": {
            "_root_z": 0.48,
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
            "_root_z": 0.65,
            "left_hip_pitch": -24.0, "left_knee": 28.0, "left_ankle_pitch": -4.0,
            "right_hip_pitch": 18.0, "right_knee": 26.0, "right_ankle_pitch": -16.0,
            "left_shoulder_pitch": 18.0, "right_shoulder_pitch": -22.0,
            "left_shoulder_roll": 14.0, "right_shoulder_roll": -14.0,
            "left_elbow": -25.0, "right_elbow": -35.0,
        },
        "martial_fist": {
            "_root_z": 0.62,
            "left_hip_pitch": -22.0, "left_knee": 36.0, "left_ankle_pitch": -14.0, "left_hip_yaw": 12.0,
            "right_hip_pitch": -18.0, "right_knee": 32.0, "right_ankle_pitch": -14.0, "right_hip_yaw": -12.0,
            "left_shoulder_pitch": -46.0, "left_shoulder_roll": 20.0, "left_elbow": -88.0,
            "right_shoulder_pitch": -56.0, "right_shoulder_roll": -22.0, "right_elbow": -96.0,
            "left_d1p": 78.0, "left_d1d": 72.0, "left_d2p": 92.0, "left_d2d": 90.0, "left_d3p": 92.0, "left_d3d": 90.0,
            "right_d1p": 78.0, "right_d1d": 72.0, "right_d2p": 92.0, "right_d2d": 90.0, "right_d3p": 92.0, "right_d3d": 90.0,
        },
        "kick": {
            "_root_z": 0.66,
            "left_hip_pitch": -8.0, "left_knee": 14.0, "left_ankle_pitch": -6.0,
            "right_hip_pitch": -74.0, "right_knee": 18.0, "right_ankle_pitch": 20.0,
            "left_shoulder_roll": 34.0, "right_shoulder_roll": -28.0,
            "left_elbow": -40.0, "right_elbow": -50.0,
            "right_d1p": 75.0, "right_d1d": 70.0, "right_d2p": 90.0, "right_d2d": 88.0, "right_d3p": 90.0, "right_d3d": 88.0,
        },
    }

    scene, cam, joints, pushrods = build_robot_scene(mesh_dir, xray=False)

    # --- SHEET 1: 4-View Hero Turnaround (Front, 3/4, Side, Rear — full head-to-claw framing!) ---
    apply_pose(joints, pushrods, poses["standing"])
    for fname, loc in (
        ("s1_front.png", (3.55, 0.0, 0.70)),
        ("s1_hero34.png", (2.75, -2.20, 0.74)),
        ("s1_side.png", (0.0, -3.55, 0.70)),
        ("s1_rear.png", (-3.55, 0.0, 0.70)),
    ):
        aim(cam, loc, (0.0, 0.0, 0.675))
        scene.render.filepath = str(out_dir / fname)
        bpy.ops.render.render(write_still=True)

    # --- SHEET 2: Full Articulation Proof (Crouch, Walk, Martial Fist, Kick) ---
    for fname, pkey, loc, tgt in (
        ("s2_crouch.png", "crouch", (2.40, -2.25, 0.60), (0.0, 0.0, 0.48)),
        ("s2_walk.png", "walk", (2.55, -2.35, 0.72), (0.0, 0.0, 0.66)),
        ("s2_martial.png", "martial_fist", (2.70, -2.10, 0.75), (0.02, 0.0, 0.66)),
        ("s2_kick.png", "kick", (2.60, -2.45, 0.74), (0.06, 0.0, 0.66)),
    ):
        apply_pose(joints, pushrods, poses[pkey])
        aim(cam, loc, tgt)
        scene.render.filepath = str(out_dir / fname)
        bpy.ops.render.render(write_still=True)

    # --- SHEET 3: Zoomed Engineering Close-Ups (Face/Eyes, Clenched Fist, Knee/Ankle Pushrods, X-Ray Full Body) ---
    # 3a) Face & Official Hitmonlee Eyes Close-Up
    apply_pose(joints, pushrods, poses["standing"])
    aim(cam, (1.18, -0.22, 1.15), (0.05, 0.0, 1.13), lens=95.0)
    scene.render.filepath = str(out_dir / "s3_closeup_eyes.png")
    bpy.ops.render.render(write_still=True)

    # 3b) Right Hand Tight Clenched Fist Close-Up (palm-side 3/4 view showing all 3 articulated curled digits!)
    apply_pose(joints, pushrods, poses["martial_fist"])
    rh_pos = joints["right_wrist"].matrix_world.translation
    aim(cam, (rh_pos.x + 0.44, rh_pos.y + 0.28, rh_pos.z + 0.14), (rh_pos.x + 0.02, rh_pos.y + 0.01, rh_pos.z - 0.03), lens=95.0)
    scene.render.filepath = str(out_dir / "s3_closeup_fist.png")
    bpy.ops.render.render(write_still=True)

    # 3c) Right Knee + Live Closed-Chain Rear Pushrod Ankle in 100 deg Crouch!
    apply_pose(joints, pushrods, poses["crouch"])
    aim(cam, (-0.95, -1.25, 0.34), (0.0, -HIP_HALF_Y, 0.24), lens=85.0)
    scene.render.filepath = str(out_dir / "s3_closeup_ankle_crouch.png")
    bpy.ops.render.render(write_still=True)

    # 3d) Full-Body X-Ray CNC Skeleton + Internal Battery/Jetson/OVP Packaging
    scene, cam, joints, pushrods = build_robot_scene(mesh_dir, xray=True)
    apply_pose(joints, pushrods, poses["standing"])
    aim(cam, (2.75, -2.20, 0.74), (0.0, 0.0, 0.675), lens=85.0)
    scene.render.filepath = str(out_dir / "s3_xray_fullbody.png")
    bpy.ops.render.render(write_still=True)

    print("Rendered all 12 studio views cleanly!")


if __name__ == "__main__":
    main()
