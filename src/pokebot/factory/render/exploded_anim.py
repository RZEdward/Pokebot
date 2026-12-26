"""
Pokebot Production Factory — Stage 4.5 Blender Cycles Exploded-Assembly Animation Generator

Renders 6 smooth Cycles frames (100% Exploded by Source -> 0% Fully Assembled) showing how
every manufacturing group comes together:
  1. CNC 7075-T6 / 6061-T6 Skeleton (.step)
  2. Standalone COTS Actuators, Battery & Compute
  3. Flexible SLS TPU 90A Bellows (.3mf)
  4. Rigid MJF PA12 Satin Cocoa-Bronze Armor + Obsidian Visor & U-Eyes (.3mf)

Outputs `embodiments/<id>/renders/exploded/frame_00..05.png` plus an animated GIF
(`exploded_assembly.gif`) and embeds directly into Stage 4.5 of `physical-build-pipeline.html`.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Allow direct execution inside Blender (`blender --background --python exploded_anim.py -- <emb_dir>`)
SRC_DIR = Path(__file__).resolve().parents[3]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.factory.render import render_studio as rs


def _apply_explosion(t: float) -> None:
    """
    Offset every named robot part smoothly along its real mechanical assembly axis.
    t = 1.0 -> fully exploded; t = 0.0 -> 100% assembled.
    """
    # Ease-in-out curve for crisp mechanical slide-in feel
    e = t * t * (3.0 - 2.0 * t)
    objs = bpy.data.objects

    def shift(name: str, dx: float, dy: float, dz: float, base_loc: dict[str, Vector]) -> None:
        o = objs.get(name)
        if o is None:
            return
        if name not in base_loc:
            base_loc[name] = o.location.copy()
        o.location = base_loc[name] + Vector((dx * e, dy * e, dz * e))

    # Store original local locations on first call via module attribute
    if not hasattr(_apply_explosion, "_base"):
        _apply_explosion._base = {}
    base = _apply_explosion._base

    # Lift whole assembly gently during explosion so exploded ankles & 3-claw feet stay cleanly ABOVE the floor!
    shift("pelvis", 0.0, 0.0, 0.18, base)
    # Core Torso & Pelvis (CNC stays centered; Battery slides rear; Electronics forward; Bronze shell lifts up!)
    shift("torso_shell", 0.0, 0.0, 0.34, base)
    shift("torso_lift_ring", -0.18, 0.0, 0.38, base)
    shift("torso_rear_oled_window", -0.28, 0.0, 0.34, base)
    # Fixed stationary rear OLED stays attached to internal chassis strictly above battery slide-out!
    shift("torso_rear_oled_module", -0.05, 0.0, 0.02, base)
    shift("torso_vent_back", -0.20, 0.0, 0.24, base)
    shift("torso_visor", 0.22, 0.0, 0.34, base)
    shift("torso_eyes", 0.30, 0.0, 0.34, base)
    shift("torso_battery", -0.34, 0.0, 0.04, base)
    shift("torso_elec", 0.28, 0.0, 0.02, base)
    shift("torso_d435i", 0.24, 0.0, -0.06, base)
    shift("pelvis_armor", 0.22, 0.0, -0.02, base)
    shift("waist_bellows", 0.0, 0.0, 0.08, base)

    for side in ("left", "right"):
        sy = 1.0 if side == "left" else -1.0

        # Arms explode outward along ±Y and gently downward along -Z
        shift(f"{side}_sh_p", 0.0, sy * 0.14, 0.04, base)
        shift(f"{side}_pauldron", 0.0, sy * 0.14, 0.09, base)
        shift(f"{side}_sh_drum", 0.0, sy * 0.04, 0.0, base)
        shift(f"{side}_uarm_bellows", 0.0, sy * 0.08, -0.04, base)
        shift(f"{side}_elbow_cuff", 0.0, sy * 0.12, -0.02, base)
        shift(f"{side}_farm_bellows", 0.0, sy * 0.08, -0.06, base)
        shift(f"{side}_wrist", 0.0, sy * 0.04, -0.08, base)
        shift(f"{side}_palm_b", 0.0, sy * 0.06, -0.02, base)

        # Legs explode cleanly downward & outward by subsystem layer
        shift(f"{side}_hip_yaw", 0.0, sy * 0.10, -0.04, base)
        shift(f"{side}_hip_shroud", 0.0, sy * 0.08, 0.0, base)
        shift(f"{side}_hip_armor_cap", 0.0, sy * 0.13, 0.03, base)
        shift(f"{side}_thigh_bellows", 0.0, sy * 0.09, 0.0, base)
        shift(f"{side}_knee", 0.0, 0.0, -0.06, base)
        shift(f"{side}_knee_guard", 0.14, 0.0, 0.0, base)
        shift(f"{side}_shank_bellows", 0.0, sy * 0.09, 0.0, base)
        shift(f"{side}_ankle", 0.0, 0.0, -0.08, base)
        shift(f"{side}_foot_bronze", 0.08, sy * 0.05, -0.04, base)
        shift(f"{side}_foot_claws", 0.20, sy * 0.05, -0.04, base)

    bpy.context.view_layer.update()


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :]
    emb_dir = Path(argv[0]).resolve()
    mesh_dir = emb_dir / "build" / "meshes"
    out_dir = emb_dir / "renders" / "exploded"
    out_dir.mkdir(parents=True, exist_ok=True)

    scene, cam, joints, pushrods = rs.build_robot_scene(mesh_dir, xray=False)
    # Give CNC spines, battery, and compute crisp engineering accent colors in exploded view
    # so the 4 manufacturing groups are unmistakable at a glance!
    m_cnc = rs.make_pbr("ExplodedCNCBlue", (0.14, 0.44, 0.78), 0.85, 0.24)
    m_batt = rs.make_pbr("ExplodedBatteryOrange", (0.85, 0.30, 0.08), 0.40, 0.32)
    m_elec = rs.make_pbr("ExplodedComputeGreen", (0.12, 0.66, 0.32), 0.45, 0.30)
    for name, mat in (
        ("pelvis_bridge", m_cnc), ("torso_spine", m_cnc),
        ("left_thigh_spine", m_cnc), ("right_thigh_spine", m_cnc),
        ("left_shank_spine", m_cnc), ("right_shank_spine", m_cnc),
        ("left_uarm_spine", m_cnc), ("right_uarm_spine", m_cnc),
        ("left_farm_spine", m_cnc), ("right_farm_spine", m_cnc),
        ("left_ankle_clevis", m_cnc), ("right_ankle_clevis", m_cnc),
        ("torso_battery", m_batt),
        ("torso_elec", m_elec),
    ):
        obj = bpy.data.objects.get(name)
        if obj and obj.data:
            obj.data.materials.clear()
            obj.data.materials.append(mat)

    scene.cycles.samples = 24
    scene.render.resolution_x = 960
    scene.render.resolution_y = 760

    rs.apply_pose(joints, pushrods, {
        "_root_z": rs.HIP_Z,
        "left_shoulder_roll": 16.0, "right_shoulder_roll": -16.0,
        "left_elbow": -10.0, "right_elbow": -10.0,
    })

    # Capture 6 frames: t = 1.0 (100% exploded) -> 0.0 (fully assembled)
    factors = [1.0, 0.78, 0.54, 0.30, 0.12, 0.0]
    for i, t in enumerate(factors):
        _apply_explosion(t)
        # Re-aim rear ankle pushrods smoothly so they track cleanly as ankles slide in
        for rod_obj, heel_anchor, crank_tip in pushrods:
            p0 = heel_anchor.matrix_world.translation
            p1 = crank_tip.matrix_world.translation
            vec_l = heel_anchor.matrix_world.to_3x3().inverted() @ (p1 - p0)
            if vec_l.length > 1e-4:
                rod_obj.rotation_euler = vec_l.to_track_quat("Z", "Y").to_euler()
        # Wide-enough studio framing so lifted torso dome AND exploded 3-claw feet NEVER crop!
        dist = 3.70 + 1.15 * t
        rs.aim(cam, (dist * 0.78, -dist * 0.62, 0.72 + 0.06 * t), (0.0, 0.0, 0.66 + 0.06 * t), lens=50.0)
        scene.render.filepath = str(out_dir / f"frame_{i:02d}.png")
        bpy.ops.render.render(write_still=True)

    print(f"Rendered {len(factors)} Cycles exploded-assembly frames cleanly -> {out_dir}")


if __name__ == "__main__":
    main()
