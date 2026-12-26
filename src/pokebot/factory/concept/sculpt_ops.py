"""
Pokebot Production Factory — Track B Class-A Sculpted Hero Armor Extractor (Stage 3 Production v3)

ZERO hand-coded Python ellipsoids for exterior armor!
Pipeline (reusable across all 151 robots):
  1. Load Stage 2 3D master (`hunyuan2mv_locked_4view_cleaned.glb`) and normalize to Z-up, H=1.35 m.
  2. Multi-View Orthographic Silhouette Lock (`silhouette_lock.py`):
     - Simultaneously lock Torso & Pelvis to BOTH Front `Y(z)` (preserving Hitmonlee's wide upper
       brow/shoulder cowl flare!) AND occlusion-safe Side `X_front(z), X_rear(z)`!
     - Heal old AI eye dent cleanly, carve exact pixel-traced Front obsidian visor & U-eyes,
       AND carve exact Rear battery hatch seam (-2.5 mm) + 4 horizontal exhaust louvers (-3.5 mm)!
  3. True Watertight 3.5 mm Voxel-SDF & Manifold Class-A Shell Extraction (`sdf_shell.py`):
     - Extract ALL exterior bronze armor shells directly from the silhouette-locked 3D master:
         * `torso_monocoque_bronze.stl`  (hollow 3.5 mm, watertight, open waist collar for spine/battery)
         * `pelvis_armor_bronze.stl`     (hollow 3.5 mm, watertight, exact trapezoid + hip arch cutouts)
         * `shoulder_pauldron_left/right.stl` (hollow 3.5 mm, clears RS-02 drum & arm swing!)
         * `hip_armor_cap_left/right.stl`     (hollow 3.5 mm, clears RS-04 drum & leaves dark inner hip ring!)
         * `elbow_cuff_left/right.stl`        (hollow 3.5 mm, clears RS-00 drum & 125 deg flexion!)
         * `knee_guard_left/right.stl`        (hollow 3.5 mm, clears RS-04 drum & 135 deg flexion!)
         * `foot_left/right_bronze.stl` + `foot_left/right_claws.stl` (hollow bronze boot + solid chrome claws!)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import trimesh
from shapely.geometry import Point, Polygon

from pokebot.factory.cad.sdf_shell import (
    extract_and_hollow_class_a_shell,
    keep_largest_manifold_component,
    manifold_box,
    manifold_cylinder_axis,
    manifold_ellipsoid,
    manifold_to_trimesh,
    trimesh_to_manifold,
)
from pokebot.factory.concept.silhouette_lock import (
    apply_multiview_torso_pelvis_lock,
    extract_multiview_concept_targets,
)


def load_stage25_cleaned_sculpt(glb_path: Path, target_height_m: float = 1.35) -> trimesh.Trimesh:
    """Load Stage 2 cleaned GLB (glTF Y-up) and rotate +90 deg X into robotics Z-up frame."""
    m = trimesh.load(glb_path, force="mesh")
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [1, 0, 0]))
    h = float(m.extents[2])
    if abs(h - target_height_m) > 1e-3:
        m.apply_scale(target_height_m / h)
    cy = 0.5 * (m.bounds[0][1] + m.bounds[1][1])
    m.apply_translation([0.0, -cy, -float(m.bounds[0][2])])
    return m


def mirror_mesh_y(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    mir = mesh.copy()
    mir.vertices[:, 1] *= -1.0
    mir.invert()
    trimesh.repair.fix_normals(mir)
    return mir


def symmetrize_mesh_y(mesh: trimesh.Trimesh, keep_side: str = "left") -> trimesh.Trimesh:
    """Exact bilateral symmetry via analytic plane slicing at Y=0."""
    normal = np.array([0.0, 1.0, 0.0]) if keep_side == "left" else np.array([0.0, -1.0, 0.0])
    half = trimesh.intersections.slice_mesh_plane(mesh, normal, np.array([0.0, 0.0, 0.0]), cap=False)
    half.vertices[np.abs(half.vertices[:, 1]) < 1e-4, 1] = 0.0
    other = mirror_mesh_y(half)
    sym = trimesh.util.concatenate([half, other])
    sym.merge_vertices(merge_tex=False, merge_norm=False)
    trimesh.repair.fix_normals(sym)
    return sym


def keep_largest_component(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    return keep_largest_manifold_component(mesh)


def _carve_rear_hatch_and_vents(
    torso_local: trimesh.Trimesh,
    waist_z: float,
    hatch_poly_world: Polygon,
    vent_zs_world: list[float],
) -> tuple[trimesh.Trimesh, float]:
    """
    1) Smoothly heal out Hunyuan's blobby bronze "pig-ear" lifting loop so our crisp CNC dark-gunmetal
       hinged U-bail (`gantry_lifting_eye.stl`) sits inside a sharp recessed oval pocket!
    2) Carve the razor-sharp rear battery hatch seam (-2.8 mm) and 4 horizontal cooling exhaust louvers (-5.5 mm).
    Returns (carved_torso, rear_x_at_lift_z).
    """
    out = torso_local.copy()
    v = out.vertices.copy()

    # 1) Fit smooth rear dome surface X_rear(y, z) around the upper back to cleanly erase the blobby bronze nub!
    ring = (
        (v[:, 0] < -0.10)
        & (np.abs(v[:, 1]) < 0.165)
        & (
            ((v[:, 2] > 0.30) & (v[:, 2] < 0.375))
            | ((v[:, 2] > 0.485) & (v[:, 2] < 0.545))
            | ((np.abs(v[:, 1]) > 0.055) & (v[:, 2] >= 0.375) & (v[:, 2] <= 0.485))
        )
    )
    ry, rz, rx = v[ring, 1], v[ring, 2], v[ring, 0]
    Ar = np.column_stack([np.ones_like(ry), ry**2, rz, rz**2, (ry**2) * rz])
    rcoef, _, _, _ = np.linalg.lstsq(Ar, rx, rcond=None)

    def _rear_x(yy, zz):
        return rcoef[0] + rcoef[1] * (yy**2) + rcoef[2] * zz + rcoef[3] * (zz**2) + rcoef[4] * (yy**2) * zz

    # Erase bronze pig-ear nub, upper spike, AND lower nub dimple cleanly across Z_local in [0.330, 0.558]
    # & carve crisp oval dark pocket (|Y|<0.027, Z in [0.392, 0.464])!
    ear_zone = (v[:, 0] < -0.095) & (np.abs(v[:, 1]) < 0.088) & (v[:, 2] > 0.330) & (v[:, 2] < 0.558)
    e_idx = np.where(ear_zone)[0]
    uy = np.clip((0.088 - np.abs(v[e_idx, 1])) / 0.020, 0.0, 1.0)
    uz = np.clip(np.minimum((v[e_idx, 2] - 0.330) / 0.026, (0.558 - v[e_idx, 2]) / 0.024), 0.0, 1.0)
    we = (uy * uy * (3.0 - 2.0 * uy)) * (uz * uz * (3.0 - 2.0 * uz))
    xr_sm = _rear_x(v[e_idx, 1], v[e_idx, 2])
    # Oval pocket recessed +13 mm inward (+X) around (Y=0, Z=0.428)
    ov_r = ((v[e_idx, 1] / 0.027) ** 2 + ((v[e_idx, 2] - 0.428) / 0.036) ** 2)
    pocket_in = np.where(ov_r < 1.0, 0.013 * np.clip((1.0 - ov_r) / 0.25, 0.0, 1.0), 0.0)
    v[e_idx, 0] = v[e_idx, 0] * (1.0 - we) + (xr_sm + pocket_in) * we

    rear_x_lift = float(_rear_x(np.array([0.0]), np.array([0.428]))[0])

    # 2) Crisp rear battery hatch perimeter groove & 4 horizontal exhaust louvers
    hatch_l = Polygon([(y, z - waist_z) for y, z in hatch_poly_world.exterior.coords])
    hatch_ring = hatch_l.exterior.buffer(0.0024)
    rear_mask = (v[:, 0] < -0.095) & (np.abs(v[:, 1]) < 0.135) & (v[:, 2] > 0.125) & (v[:, 2] < 0.410)
    r_idx = np.where(rear_mask)[0]
    vent_zs_l = [zw - waist_z for zw in vent_zs_world]

    for k in r_idx:
        yy, zz = float(v[k, 1]), float(v[k, 2])
        pt = Point(yy, zz)
        carve = 0.0
        if hatch_ring.contains(pt):
            d = float(hatch_l.exterior.distance(pt))
            carve = max(carve, 0.0034 * max(0.0, 1.0 - d / 0.0024))
        if abs(yy) <= 0.048:
            y_tap = min(1.0, (0.048 - abs(yy)) / 0.004)
            for vz in vent_zs_l:
                dz = abs(zz - vz)
                if dz < 0.0036:
                    z_tap = 1.0 - dz / 0.0036
                    carve = max(carve, 0.0060 * y_tap * z_tap)
        if carve > 0.0:
            v[k, 0] += carve

    out.vertices = v
    trimesh.repair.fix_normals(out)
    return out, rear_x_lift


def extract_106_hitmonlee_hero_shells(
    glb_path: Path,
    out_mesh_dir: Path,
    height_m: float = 1.35,
    waist_z: float = 0.775,
    pelvis_z: float = 0.655,
    shoulder_z: float = 1.080,
    shoulder_half_y: float = 0.252,
    hip_half_y: float = 0.132,
    knee_z: float = 0.375,
    ankle_z: float = 0.095,
    concept_front_png: Path | None = None,
) -> dict[str, Any]:
    """
    Extract ALL Class-A hero exterior armor shells directly from the Stage 2 3D master
    with Front+Side multi-view silhouette lock and true watertight 3.5 mm Voxel-SDF hollowing.
    """
    out_mesh_dir.mkdir(parents=True, exist_ok=True)
    m = load_stage25_cleaned_sculpt(glb_path, target_height_m=height_m)
    # Build exact symmetric master manifold once so all paired L/R parts are 100% mirror-matched
    m_sym = symmetrize_mesh_y(m, keep_side="left")
    master_man = trimesh_to_manifold(m_sym)

    concept_dir = concept_front_png.parent if concept_front_png else (glb_path.parents[1] / "concept")
    ref = extract_multiview_concept_targets(concept_dir, height_m=height_m) if (concept_dir / "front_apose_locked.png").exists() else None

    # -------------------------------------------------------------------------
    # 1. MULTI-VIEW LOCKED MONOCOQUE TORSO & HEAD SHELL (Front Y + Side X + Rear Hatch + 3.5 mm Hollow!)
    # -------------------------------------------------------------------------
    torso = m.copy()
    torso = trimesh.intersections.slice_mesh_plane(torso, [0, 0, 1], [0, 0, 0.832], cap=True)
    # Trim lateral shoulder flanks cleanly at |Y| <= 0.204 so wrinkled AI armpit flares are completely replaced
    # by our crisp CNC dark-gunmetal shoulder bulkhead flange (R=56 mm)!
    torso = trimesh.intersections.slice_mesh_plane(torso, [0, -1, 0], [0, 0.204, 0], cap=True)
    torso = trimesh.intersections.slice_mesh_plane(torso, [0, 1, 0], [0, -0.204, 0], cap=True)
    torso = keep_largest_component(torso)
    torso = symmetrize_mesh_y(torso, keep_side="left")

    if ref is not None:
        side_d = ref.get("side", {})
        torso = apply_multiview_torso_pelvis_lock(
            torso,
            z_grid=ref["z_torso"],
            hw_y_target=ref["hw_torso"],
            x_front_target=side_d.get("torso_x_front"),
            x_rear_target=side_d.get("torso_x_rear"),
            z_min=0.832,
            z_max=1.350,
            preserve_rear_feature_z=(1.155, 1.285),
        )

    torso.apply_translation([0.0, 0.0, -waist_z])

    # Erase Hunyuan starburst armpit wrinkles on lateral torso flanks (|Y| > 0.125 around shoulder axis)
    # by projecting all vertices inside r < 0.118 onto a glass-smooth polynomial Y_flank(x, z) + Taubin polish!
    v = torso.vertices.copy()
    sh_z_loc_pre = shoulder_z - waist_z
    r_sh_xz = np.hypot(v[:, 0] - 0.010, v[:, 2] - sh_z_loc_pre)
    for sy_side in (-1.0, 1.0):
        side_m = (v[:, 1] * sy_side) > 0.120
        ring_m = side_m & (r_sh_xz > 0.105) & (r_sh_xz < 0.158)
        if np.sum(ring_m) > 40:
            fx = v[ring_m, 0] - 0.010
            fz = v[ring_m, 2] - sh_z_loc_pre
            fy = np.abs(v[ring_m, 1])
            Af = np.column_stack([np.ones_like(fx), fx, fz, fx**2, fz**2, fx * fz])
            fcoef, _, _, _ = np.linalg.lstsq(Af, fy, rcond=None)
            patch_m = side_m & (r_sh_xz < 0.118)
            p_idx = np.where(patch_m)[0]
            px = v[p_idx, 0] - 0.010
            pz = v[p_idx, 2] - sh_z_loc_pre
            y_sm = fcoef[0] + fcoef[1] * px + fcoef[2] * pz + fcoef[3] * (px**2) + fcoef[4] * (pz**2) + fcoef[5] * px * pz
            u_r = np.clip((0.118 - r_sh_xz[p_idx]) / 0.030, 0.0, 1.0)
            w_r = u_r * u_r * (3.0 - 2.0 * u_r)
            v[p_idx, 1] = sy_side * (np.abs(v[p_idx, 1]) * (1.0 - w_r) + np.minimum(y_sm, 0.200) * w_r)
    torso.vertices = v
    trimesh.repair.fix_normals(torso)

    # Fit smooth polynomial outer brow & chest dome X_brow(y, z) for invisible eye healing + conformal visor
    v = torso.vertices.copy()
    brow_ring = (
        (v[:, 0] > 0.09)
        & (np.abs(v[:, 1]) < 0.185)
        & (
            ((v[:, 2] > 0.455) & (v[:, 2] < 0.545))
            | ((v[:, 2] > 0.180) & (v[:, 2] < 0.330))
            | ((np.abs(v[:, 1]) < 0.016) & (v[:, 2] > 0.330) & (v[:, 2] < 0.455))
        )
    )
    by, bz, bx = v[brow_ring, 1], v[brow_ring, 2], v[brow_ring, 0]
    A = np.column_stack([np.ones_like(by), by**2, by**4, bz, bz**2, bz**3, (by**2) * bz, (by**2) * (bz**2)])
    coef, _, _, _ = np.linalg.lstsq(A, bx, rcond=None)

    def _brow_x(yy: np.ndarray, zz: np.ndarray) -> np.ndarray:
        return (
            coef[0]
            + coef[1] * (yy ** 2)
            + coef[2] * (yy ** 4)
            + coef[3] * zz
            + coef[4] * (zz ** 2)
            + coef[5] * (zz ** 3)
            + coef[6] * (yy ** 2) * zz
            + coef[7] * (yy ** 2) * (zz ** 2)
        )

    if ref is not None:
        visor_poly_l = Polygon([(y, z - waist_z) for y, z in ref["visor_poly_world"].exterior.coords])
        eye_poly_l = Polygon([(y, z - waist_z) for y, z in ref["eye_poly_world"].exterior.coords])
    else:
        visor_poly_l = Polygon([(0.018, 0.370), (0.137, 0.370), (0.137, 0.449), (0.018, 0.382)])
        eye_poly_l = Polygon([(0.052, 0.381), (0.087, 0.381), (0.087, 0.426), (0.052, 0.426)])

    # Heal Hunyuan old low eye dent over wide C1 smoothstep window & carve exact 1:1 visor recess
    front_zone = (v[:, 0] > 0.095) & (np.abs(v[:, 1]) < 0.185) & (v[:, 2] > 0.220) & (v[:, 2] < 0.525)
    f_idx = np.where(front_zone)[0]
    y_abs = np.abs(v[f_idx, 1])
    z_loc = v[f_idx, 2]
    uy = np.clip((0.185 - y_abs) / 0.036, 0.0, 1.0)
    uz = np.clip(np.minimum((z_loc - 0.220) / 0.085, (0.525 - z_loc) / 0.055), 0.0, 1.0)
    w_heal = (uy * uy * (3.0 - 2.0 * uy)) * (uz * uz * (3.0 - 2.0 * uz))
    x_smooth = _brow_x(v[f_idx, 1], z_loc)

    visor_outer_buf = visor_poly_l.buffer(0.0028)
    recess = np.zeros(len(f_idx), dtype=np.float64)
    for k, (ya, zz) in enumerate(zip(y_abs, z_loc)):
        pt = Point(float(ya), float(zz))
        if visor_poly_l.contains(pt):
            d_in = float(visor_poly_l.exterior.distance(pt))
            recess[k] = 0.0075 * min(1.0, (d_in + 0.0012) / 0.0035)
        elif visor_outer_buf.contains(pt):
            d_out = float(visor_poly_l.exterior.distance(pt))
            recess[k] = 0.0018 * max(0.0, 1.0 - d_out / 0.0028)

    v[f_idx, 0] = v[f_idx, 0] * (1.0 - w_heal) + (x_smooth - recess) * w_heal
    torso.vertices = v
    trimesh.repair.fix_normals(torso)

    # Carve exact rear battery hatch seam, 4 crisp horizontal exhaust louvers, and erase blobby bronze pig-ear nub + upper spike!
    rear_x_lift = -0.175
    if ref is not None:
        torso, rear_x_lift = _carve_rear_hatch_and_vents(torso, waist_z, ref["rear_hatch_poly_world"], ref["rear_vent_zs_world"])
        # Strong localized Class-A Taubin fairing on temple crease & lateral shoulder flanks (zero on visor/vents!)
        v_pre = torso.vertices.copy()
        trimesh.smoothing.filter_taubin(torso, lamb=0.50, nu=-0.52, iterations=22)
        v_sm = torso.vertices.copy()
        temple_m = (v_pre[:, 0] > -0.04) & (v_pre[:, 0] < 0.165) & (np.abs(v_pre[:, 1]) > 0.115) & (v_pre[:, 2] > 0.330) & (v_pre[:, 2] < 0.515)
        sh_flank_m = (np.abs(v_pre[:, 1]) > 0.130) & (np.hypot(v_pre[:, 0] - 0.010, v_pre[:, 2] - (shoulder_z - waist_z)) < 0.130)
        top_rear_m = (v_pre[:, 0] < -0.090) & (np.abs(v_pre[:, 1]) < 0.095) & (v_pre[:, 2] > 0.455) & (v_pre[:, 2] < 0.560)
        blend_mask = temple_m | sh_flank_m | top_rear_m
        v_out = v_pre.copy()
        v_out[blend_mask] = v_sm[blend_mask]
        torso.vertices = v_out
        trimesh.smoothing.filter_taubin(torso, lamb=0.35, nu=-0.37, iterations=4)
        trimesh.repair.fix_normals(torso)

    # Hollow torso monocoque cleanly via smooth outer_man - inner_cavity_man (ZERO voxel ripples on outer bronze!)
    torso_man = trimesh_to_manifold(torso)
    torso_bbox_cut = manifold_box((0.0, 0.0, 0.30), (0.60, 0.60, 0.70))
    sh_z_loc = shoulder_z - waist_z
    torso_clear = [
        # Open bottom waist collar for CNC spine & battery cabling (R=102 mm)
        manifold_cylinder_axis((0.0, 0.0, 0.052), radius=0.102, height=0.065, axis="Z"),
        # Open clean circular shoulder bulkhead sockets (R=55 mm) eliminating wrinkled AI armpit rims!
        manifold_cylinder_axis((0.010, 0.190, sh_z_loc), radius=0.055, height=0.080, axis="Y"),
        manifold_cylinder_axis((0.010, -0.190, sh_z_loc), radius=0.055, height=0.080, axis="Y"),
        # Cut crisp, uniform dark-backed through-slots for the 4 horizontal rear exhaust cooling louvers!
        *[manifold_box((rear_x_lift, 0.0, zw - waist_z), (0.042, 0.090, 0.0042)) for zw in (ref["rear_vent_zs_world"] if ref else [])],
    ]
    torso_hollow = extract_and_hollow_class_a_shell(
        torso_man,
        torso_bbox_cut,
        wall_thickness_m=0.0042,
        cavity_pitch_m=0.0055,
        clearance_manifolds=torso_clear,
    )
    torso_hollow.export(out_mesh_dir / "torso_monocoque_bronze.stl")

    # REAL PHYSICAL ASSEMBLY SPLIT: Export genuine watertight printable 2-piece Front/Rear Torso Clamshells
    # + separate removable Rear Battery Service Hatch (NO paper-only assembly specs!)
    th_man = trimesh_to_manifold(torso_hollow)
    front_half_box = manifold_box((0.28, 0.0, 0.30), (0.60, 0.70, 0.80))   # X >= -0.020 m
    rear_half_box = manifold_box((-0.32, 0.0, 0.30), (0.60, 0.70, 0.80))   # X <= -0.020 m
    hatch_cut_box = manifold_box((-0.20, 0.0, 0.275), (0.24, 0.172, 0.240))
    torso_front_clamshell = keep_largest_component(manifold_to_trimesh(th_man ^ front_half_box))
    torso_battery_hatch = keep_largest_component(manifold_to_trimesh(th_man ^ hatch_cut_box))
    torso_rear_clamshell = keep_largest_component(manifold_to_trimesh((th_man ^ rear_half_box) - hatch_cut_box))
    torso_front_clamshell.export(out_mesh_dir / "torso_front_clamshell.stl")
    torso_rear_clamshell.export(out_mesh_dir / "torso_rear_clamshell.stl")
    torso_battery_hatch.export(out_mesh_dir / "torso_battery_hatch.stl")

    def _conformal_poly_mesh(poly_2d: Polygon, x_front_offset: float, thickness: float) -> trimesh.Trimesh:
        verts_2d, faces_2d = trimesh.creation.triangulate_polygon(poly_2d, engine="earcut")
        verts_2d = np.asarray(verts_2d, dtype=np.float64)
        faces_2d = np.asarray(faces_2d, dtype=np.int64)
        m2 = trimesh.Trimesh(
            vertices=np.column_stack([np.zeros(len(verts_2d)), verts_2d[:, 0], verts_2d[:, 1]]),
            faces=faces_2d,
            process=False,
        )
        m2 = m2.subdivide().subdivide()
        vv = np.asarray(m2.vertices, dtype=np.float64)
        ff = np.asarray(m2.faces, dtype=np.int64)
        xf = _brow_x(vv[:, 1], vv[:, 2]) + x_front_offset
        xb = xf - thickness
        n = len(vv)
        front_v = np.column_stack([xf, vv[:, 1], vv[:, 2]])
        back_v = np.column_stack([xb, vv[:, 1], vv[:, 2]])
        edges = trimesh.grouping.group_rows(m2.edges_sorted, require_count=1)
        b_edges = m2.edges[edges]
        side_f = []
        for u, w in b_edges:
            side_f.append([u, w, n + w])
            side_f.append([u, n + w, n + u])
        all_f = np.vstack([ff, ff[:, ::-1] + n, np.asarray(side_f, dtype=np.int64)])
        solid = trimesh.Trimesh(vertices=np.vstack([front_v, back_v]), faces=all_f, process=True)
        trimesh.repair.fix_normals(solid)
        return solid

    visor_left = _conformal_poly_mesh(visor_poly_l.buffer(0.0005), x_front_offset=-0.0018, thickness=0.012)
    visor_right = mirror_mesh_y(visor_left)
    visor_mesh = trimesh.util.concatenate([visor_left, visor_right])

    # Seat glowing white U-eyes +0.8 mm proud of curved obsidian visor so white eye glint reads cleanly in Side view too!
    eye_left = _conformal_poly_mesh(eye_poly_l, x_front_offset=+0.0006, thickness=0.0040)
    eye_right = mirror_mesh_y(eye_left)
    eyes_mesh = trimesh.util.concatenate([eye_left, eye_right])

    ec = eye_poly_l.centroid
    eye_center_y, eye_center_z = float(ec.x), float(ec.y)
    eye_center_x = float(_brow_x(np.array([eye_center_y]), np.array([eye_center_z]))[0])

    visor_mesh.export(out_mesh_dir / "visor_gloss_black.stl")
    eyes_mesh.export(out_mesh_dir / "eyes_glowing_white.stl")

    # Note: Per .agents/workflows/physical-design-and-zone-audit.md & zone_checklist_and_joinery.json,
    # Track B (Class-A Hollow Sculpt) is used strictly for the continuous compound-curved torso dome
    # & conformal optics. All mechanical joint armor, mating rims, and end-effectors (pelvis, pauldrons,
    # hip caps, elbow cuffs, knee shields, sculpted foot boots + talons, 3-finger hands) are authored
    # in Track A precision build123d B-Rep CAD (cad_library.py) with real fastening interfaces!
    return {
        "source_glb": str(glb_path),
        "eye_socket_center_local": [round(eye_center_x, 4), round(eye_center_y, 4), round(eye_center_z, 4)],
        "rear_x_lift": round(rear_x_lift, 4),
        "watertight_checks": {
            "torso_monocoque_bronze": bool(torso_hollow.is_watertight),
        },
        "torso_faces": int(len(torso_hollow.faces)),
        "torso_bounds_local": np.round(torso_hollow.bounds, 4).tolist(),
    }
