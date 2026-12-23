"""
Pokebot Production Factory — Track B Sculpted Hero Armor Extractor & Cleaner

Reusable across any robot embodiment sculpted via Hunyuan3D / TRELLIS / Rodin.
Takes a raw high-res sculpted .glb master, normalizes it into the robotics coordinate
frame (+X forward, +Y left, +Z up, sole at Z=0), enforces exact bilateral Y-mirror
symmetry, and extracts clean, link-bound hero armor shells with smooth material splits.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import trimesh


def load_normalized_sculpt(glb_path: Path, target_height_m: float = 1.35) -> trimesh.Trimesh:
    """
    Load a Hunyuan3D/TRELLIS GLB (Y-up, front +Z) and normalize cleanly to robotics frame:
      +X = forward, +Y = left, +Z = up, sole at Z = 0, total height = target_height_m.
    """
    m = trimesh.load(glb_path, force="mesh")
    # Y-up (+Z front) -> +90 deg X makes +Z up and -Y front -> +90 deg Z makes +X front and +Y left!
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    h = float(m.extents[2])
    m.apply_scale(target_height_m / h)
    cx = 0.5 * (m.bounds[0][0] + m.bounds[1][0])
    cy = 0.5 * (m.bounds[0][1] + m.bounds[1][1])
    m.apply_translation([-cx, -cy, -float(m.bounds[0][2])])
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1]))
    # Re-center X, Y gently after rotation
    cx2 = 0.5 * (m.bounds[0][0] + m.bounds[1][0])
    cy2 = 0.5 * (m.bounds[0][1] + m.bounds[1][1])
    m.apply_translation([-cx2, -cy2, -float(m.bounds[0][2])])
    return m


def mirror_mesh_y(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Exact mirror across the X-Z plane (Y -> -Y) with properly inverted face winding."""
    mir = mesh.copy()
    mir.vertices[:, 1] *= -1.0
    mir.invert()  # flip face normals back to outward after reflection
    return mir


def symmetrize_mesh_y(mesh: trimesh.Trimesh, keep_side: str = "left") -> trimesh.Trimesh:
    """Force 100.0% bilateral symmetry via exact analytic plane slicing at Y=0 (zero centerline zipper bumps!)."""
    normal = np.array([0.0, 1.0, 0.0]) if keep_side == "left" else np.array([0.0, -1.0, 0.0])
    half = trimesh.intersections.slice_mesh_plane(mesh, normal, np.array([0.0, 0.0, 0.0]), cap=False)
    # Snap tiny floating-point drift on the exact Y=0 cut boundary cleanly onto 0.0
    half.vertices[np.abs(half.vertices[:, 1]) < 1e-4, 1] = 0.0
    other = mirror_mesh_y(half)
    sym = trimesh.util.concatenate([half, other])
    sym.merge_vertices(merge_tex=False, merge_norm=False)
    trimesh.repair.fix_normals(sym)
    return sym


def keep_largest_component(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    comps = mesh.split(only_watertight=False)
    if not comps:
        return mesh
    return max(comps, key=lambda c: len(c.faces))


def extract_hitmonlee_v2_hero_shells(
    glb_path: Path,
    out_mesh_dir: Path,
    height_m: float = 1.35,
    waist_z: float = 0.770,
    pelvis_z: float = 0.675,
    shoulder_z: float = 1.070,
    shoulder_half_y: float = 0.255,
    ankle_z: float = 0.095,
) -> dict[str, Any]:
    """
    Extract, exact-symmetrize, and cleanly smooth all Track B hero sculpted armor shells for Hitmonlee V2:
      1. Monocoque Torso & Head Shell (with AI eyes smoothed flush so our precision Nintendo visor sits clean!)
      2. Sculpted Pelvis Armor Shell (symmetrized, clean hip-drum clearance cutouts)
      3. Sculpted Hemispherical Shoulder Pauldrons (L & R, exact mirror!)
      4. Sculpted Armored 3-Claw Feet (L & R, exact mirror, razor-clean bronze armor vs brushed-chrome claws!)
    """
    out_mesh_dir.mkdir(parents=True, exist_ok=True)
    m = load_normalized_sculpt(glb_path, target_height_m=height_m)

    # -------------------------------------------------------------------------
    # 1. MONOCOQUE TORSO & HEAD SHELL (torso-local frame: origin at Z = waist_z)
    # -------------------------------------------------------------------------
    # Use clean analytic plane slices (no jagged stairstep triangles at shoulders or waist!)
    torso = m.copy()
    torso = trimesh.intersections.slice_mesh_plane(torso, [0, 0, 1], [0, 0, 0.778], cap=True)
    torso = trimesh.intersections.slice_mesh_plane(torso, [0, -1, 0], [0, 0.214, 0], cap=True)
    torso = trimesh.intersections.slice_mesh_plane(torso, [0, 1, 0], [0, -0.214, 0], cap=True)
    torso = keep_largest_component(torso)
    torso = symmetrize_mesh_y(torso, keep_side="left")
    torso.apply_translation([0.0, 0.0, -waist_z])

    # CRITICAL VISUAL TOUCH-UP (Ross's eye feedback!):
    # Smooth out the AI-sculpted eye indentation completely across the whole brow/cheek zone
    # so our precision Nintendo-accurate build123d visor sits on automotive Class-A smooth bronze!
    verts = torso.vertices.copy()
    brow_ring = (
        (verts[:, 0] > 0.08)
        & (np.abs(verts[:, 1]) < 0.175)
        & (
            ((verts[:, 2] > 0.455) & (verts[:, 2] < 0.515))
            | ((verts[:, 2] > 0.270) & (verts[:, 2] < 0.330))
            | ((np.abs(verts[:, 1]) > 0.138) & (verts[:, 2] > 0.330) & (verts[:, 2] < 0.455))
        )
    )
    by, bz, bx = verts[brow_ring, 1], verts[brow_ring, 2], verts[brow_ring, 0]
    A = np.column_stack([np.ones_like(by), by**2, bz, bz**2, (by**2) * bz])
    coef, _, _, _ = np.linalg.lstsq(A, bx, rcond=None)

    eye_patch = (verts[:, 0] > 0.06) & (np.abs(verts[:, 1]) < 0.148) & (verts[:, 2] > 0.320) & (verts[:, 2] < 0.468)
    py, pz = verts[eye_patch, 1], verts[eye_patch, 2]
    x_smooth = coef[0] + coef[1] * (py**2) + coef[2] * pz + coef[3] * (pz**2) + coef[4] * (py**2) * pz
    wy = np.clip((0.148 - np.abs(py)) / 0.028, 0.0, 1.0)
    wz = np.clip(np.minimum(pz - 0.320, 0.468 - pz) / 0.026, 0.0, 1.0)
    w = (wy * wz) ** 0.75
    verts[eye_patch, 0] = (1.0 - w) * verts[eye_patch, 0] + w * x_smooth
    torso.vertices = verts
    # Smooth entire dome lightly so specular reflections across brow & centerline are Class-A clean
    trimesh.smoothing.filter_humphrey(torso, alpha=0.18, beta=0.55, iterations=8)
    front_x_at_eyes = float(coef[0] + coef[2] * 0.395 + coef[3] * (0.395**2))

    # Measure exact curved rear torso surface X at louver height (Z=0.140) and lifting-eye height (Z=0.430)
    def rear_x_at_z(z_val: float) -> float:
        band = torso.vertices[(np.abs(torso.vertices[:, 1]) < 0.045) & (np.abs(torso.vertices[:, 2] - z_val) < 0.025)]
        return float(np.min(band[:, 0])) if len(band) else float(torso.bounds[0][0])

    rear_x_louvers = rear_x_at_z(0.145)
    rear_x_lift = rear_x_at_z(0.425)

    torso_path = out_mesh_dir / "torso_monocoque_bronze.stl"
    torso.export(torso_path)

    # -------------------------------------------------------------------------
    # 2. SCULPTED PELVIS ARMOR SHELL (clean analytic slices — ZERO torn leg flaps!)
    # -------------------------------------------------------------------------
    pelvis = m.copy()
    pelvis = trimesh.intersections.slice_mesh_plane(pelvis, [0, 0, 1], [0, 0, 0.585], cap=True)
    pelvis = trimesh.intersections.slice_mesh_plane(pelvis, [0, 0, -1], [0, 0, 0.742], cap=True)
    # Clean planar side arches at Y = ±0.092 m so dark-gunmetal RS hip drums sit proud with ZERO ragged flaps!
    pelvis = trimesh.intersections.slice_mesh_plane(pelvis, [0, -1, 0], [0, 0.094, 0], cap=True)
    pelvis = trimesh.intersections.slice_mesh_plane(pelvis, [0, 1, 0], [0, -0.094, 0], cap=True)
    pelvis = keep_largest_component(pelvis)
    pelvis = symmetrize_mesh_y(pelvis, keep_side="left")
    pelvis.apply_translation([0.0, 0.0, -pelvis_z])
    trimesh.smoothing.filter_humphrey(pelvis, alpha=0.15, beta=0.5, iterations=5)
    pelvis_path = out_mesh_dir / "pelvis_armor_bronze.stl"
    pelvis.export(pelvis_path)

    # -------------------------------------------------------------------------
    # 3. SCULPTED SHOULDER PAULDRONS (clean analytic slices & smooth bevels!)
    # -------------------------------------------------------------------------
    tc = m.triangles_center
    mask_pauldron = (tc[:, 1] >= 0.214) & (tc[:, 1] <= 0.350) & (tc[:, 2] >= 0.985) & (tc[:, 2] <= 1.155)
    pauldron_l = keep_largest_component(m.submesh([mask_pauldron], append=True))
    pauldron_l = trimesh.intersections.slice_mesh_plane(pauldron_l, [0, 1, 0], [0, 0.218, 0], cap=True)
    pauldron_l = trimesh.intersections.slice_mesh_plane(pauldron_l, [0, 0, 1], [0, 0, 1.005], cap=True)
    trimesh.smoothing.filter_humphrey(pauldron_l, alpha=0.16, beta=0.5, iterations=5)
    pc = pauldron_l.centroid
    pauldron_l.apply_translation([-float(pc[0]), -shoulder_half_y + 0.008, -shoulder_z + 0.006])
    pauldron_r = mirror_mesh_y(pauldron_l)
    pauldron_l.export(out_mesh_dir / "shoulder_pauldron_left.stl")
    pauldron_r.export(out_mesh_dir / "shoulder_pauldron_right.stl")

    # -------------------------------------------------------------------------
    # 4. SCULPTED ARMORED 3-CLAW FEET (L & R, exact mirror, razor-clean claw split!)
    # -------------------------------------------------------------------------
    mask_foot_r = (tc[:, 1] < -0.02) & (tc[:, 2] <= 0.104)
    foot_r = keep_largest_component(m.submesh([mask_foot_r], append=True))
    top_v = foot_r.vertices[foot_r.vertices[:, 2] > 0.088]
    ankle_cx = float(np.mean(top_v[:, 0]))
    ankle_cy = float(np.mean(top_v[:, 1]))
    sole_z = float(foot_r.bounds[0][2])
    foot_r.apply_translation([-ankle_cx, -ankle_cy, -sole_z - ankle_z])
    # Cleanly clip sole flat at Z = -ankle_z + 0.002 so foot sits 100% flush on floor!
    fv = foot_r.vertices.copy()
    fv[fv[:, 2] < -ankle_z + 0.001, 2] = -ankle_z
    foot_r.vertices = fv

    # Clean claw split using smooth curved plane (trimesh.intersections.slice_mesh_plane)
    # Wait: slicing with an analytic plane or smooth radial surface removes sawtooth triangle edges!
    # Slice foot cleanly along front angled plane separating the 3 chrome claws from the bronze toe brow!
    # Plane: X - 0.32 * (Z + 0.065) = 0.114 -> cleanly slices all 3 protruding claws at a razor-straight bevel!
    n_plane = np.array([1.0, 0.0, -0.35])
    n_plane /= np.linalg.norm(n_plane)
    p_plane = np.array([0.114, 0.0, -0.065])

    foot_r_bronze = trimesh.intersections.slice_mesh_plane(foot_r, -n_plane, p_plane, cap=True)
    foot_r_claws = trimesh.intersections.slice_mesh_plane(foot_r, n_plane, p_plane, cap=True)
    # Exact mirror for Left Foot (100% symmetry!)
    foot_l = mirror_mesh_y(foot_r)
    foot_l_bronze = mirror_mesh_y(foot_r_bronze)
    foot_l_claws = mirror_mesh_y(foot_r_claws)

    foot_r.export(out_mesh_dir / "foot_right_full.stl")
    foot_l.export(out_mesh_dir / "foot_left_full.stl")
    foot_r_bronze.export(out_mesh_dir / "foot_right_bronze.stl")
    foot_r_claws.export(out_mesh_dir / "foot_right_claws.stl")
    foot_l_bronze.export(out_mesh_dir / "foot_left_bronze.stl")
    foot_l_claws.export(out_mesh_dir / "foot_left_claws.stl")

    return {
        "front_x_at_eyes_m": round(front_x_at_eyes, 4),
        "rear_x_louvers_m": round(rear_x_louvers, 4),
        "rear_x_lift_m": round(rear_x_lift, 4),
        "torso_faces": len(torso.faces),
        "pelvis_faces": len(pelvis.faces),
        "pauldron_faces": len(pauldron_l.faces),
        "foot_faces": len(foot_r.faces),
        "torso_bounds_local": np.round(torso.bounds, 4).tolist(),
        "pelvis_bounds_local": np.round(pelvis.bounds, 4).tolist(),
        "foot_bounds_local": np.round(foot_r.bounds, 4).tolist(),
    }
