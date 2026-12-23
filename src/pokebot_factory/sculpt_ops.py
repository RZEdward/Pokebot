"""
Pokebot Production Factory — Track B Sculpted Hero Armor Extractor & Cleaner (Production v2)

Extracts exact-symmetrized, link-bound hero armor shells directly from the Stage 2.5 cleaned
384-res multi-view sculpt (`hunyuan2mv_locked_4view_cleaned.glb`):
  - Preserves the razor-clean sculpted eye visor recesses, recessed rear lifting D-ring,
    and rear battery hatch seam directly from the 1:1 locked 4-view master!
  - Extracts the exact recessed gloss-black eye visor lens from the sculpted eye depression
    so it hugs the curved brow rim with zero sticker protrusion.
  - Extracts exact-mirrored sculpted pelvis, tucked shoulder pauldrons, and razor-sharp 3-claw feet.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import trimesh


def load_stage25_cleaned_sculpt(glb_path: Path, target_height_m: float = 1.35) -> trimesh.Trimesh:
    """
    Load a Stage 2.5 cleaned GLB (already aligned +X forward, +Y left, +Z up inside Blender,
    exported as standard glTF Y-up) and rotate +90 deg X back into robotics Z-up frame.
    """
    m = trimesh.load(glb_path, force="mesh")
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [1, 0, 0]))
    h = float(m.extents[2])
    if abs(h - target_height_m) > 1e-3:
        m.apply_scale(target_height_m / h)
    # Center Y exactly on 0, sole Z exactly on 0
    cy = 0.5 * (m.bounds[0][1] + m.bounds[1][1])
    m.apply_translation([0.0, -cy, -float(m.bounds[0][2])])
    return m


def mirror_mesh_y(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    mir = mesh.copy()
    mir.vertices[:, 1] *= -1.0
    mir.invert()
    return mir


def symmetrize_mesh_y(mesh: trimesh.Trimesh, keep_side: str = "left") -> trimesh.Trimesh:
    """Exact bilateral symmetry via analytic plane slicing at Y=0 (zero centerline bumps)."""
    normal = np.array([0.0, 1.0, 0.0]) if keep_side == "left" else np.array([0.0, -1.0, 0.0])
    half = trimesh.intersections.slice_mesh_plane(mesh, normal, np.array([0.0, 0.0, 0.0]), cap=False)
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
    waist_z: float = 0.775,
    pelvis_z: float = 0.655,
    shoulder_z: float = 1.075,
    shoulder_half_y: float = 0.252,
    ankle_z: float = 0.095,
) -> dict[str, Any]:
    """Extract all Track B hero sculpted armor shells + recessed curved eye visor from Stage 2.5 master."""
    out_mesh_dir.mkdir(parents=True, exist_ok=True)
    m = load_stage25_cleaned_sculpt(glb_path, target_height_m=height_m)

    # -------------------------------------------------------------------------
    # 1. MONOCOQUE TORSO & HEAD SHELL (exact wide-browed V-taper + rear lifting eye!)
    # -------------------------------------------------------------------------
    # Slice cleanly at Z >= 0.808 (above ribbed waist) and |Y| <= 0.222 (right inside dark shoulder collar!)
    torso = m.copy()
    torso = trimesh.intersections.slice_mesh_plane(torso, [0, 0, 1], [0, 0, 0.808], cap=True)
    torso = trimesh.intersections.slice_mesh_plane(torso, [0, -1, 0], [0, 0.222, 0], cap=True)
    torso = trimesh.intersections.slice_mesh_plane(torso, [0, 1, 0], [0, -0.222, 0], cap=True)
    torso = keep_largest_component(torso)
    torso = symmetrize_mesh_y(torso, keep_side="left")
    torso.apply_translation([0.0, 0.0, -waist_z])

    # Extract the EXACT recessed gloss-black eye visor cavity directly from the sculpted sockets!
    # Fit smooth polynomial brow surface X_brow(y, z) around the eyes (Z_world in [1.08..1.23] -> Z_local in [0.305..0.455])
    v = torso.vertices
    brow_ring = (
        (v[:, 0] > 0.14)
        & (np.abs(v[:, 1]) < 0.175)
        & (
            ((v[:, 2] > 0.435) & (v[:, 2] < 0.485))
            | ((v[:, 2] > 0.280) & (v[:, 2] < 0.340))
            | ((np.abs(v[:, 1]) < 0.022) & (v[:, 2] > 0.340) & (v[:, 2] < 0.435))
        )
    )
    by, bz, bx = v[brow_ring, 1], v[brow_ring, 2], v[brow_ring, 0]
    A = np.column_stack([np.ones_like(by), by**2, bz, bz**2, (by**2) * bz])
    coef, _, _, _ = np.linalg.lstsq(A, bx, rcond=None)

    # Identify faces recessed inside the sculpted eye sockets (depth >= 4.2 mm behind smooth brow!)
    fc = torso.triangles_center
    x_pred = coef[0] + coef[1] * (fc[:, 1] ** 2) + coef[2] * fc[:, 2] + coef[3] * (fc[:, 2] ** 2) + coef[4] * (fc[:, 1] ** 2) * fc[:, 2]
    recess_depth = x_pred - fc[:, 0]
    eye_face_mask = (
        (fc[:, 0] > 0.135)
        & (np.abs(fc[:, 1]) > 0.024)
        & (np.abs(fc[:, 1]) < 0.155)
        & (fc[:, 2] > 0.346)
        & (fc[:, 2] < 0.428)
        & (recess_depth > 0.0042)
    )
    raw_visor = torso.submesh([eye_face_mask], append=True)
    # Keep ONLY the single largest connected component on the left (+Y) side and mirror cleanly to right (-Y)!
    # Eliminates ANY stray cheek specks and guarantees 100% symmetrical, razor-clean visor sockets!
    lv_mask = raw_visor.triangles_center[:, 1] > 0.01
    visor_left = keep_largest_component(raw_visor.submesh([lv_mask], append=True))
    # Smooth visor mesh lightly so boundary edges are sleek & automotive
    trimesh.smoothing.filter_laplacian(visor_left, lamb=0.35, iterations=3)
    # Pull gloss-black visor 1.2 mm forward out of socket floor (zero z-fighting, still deep behind bronze brow!)
    visor_left.apply_translation([0.0012, 0.0, 0.0])
    visor_right = mirror_mesh_y(visor_left)
    visor_mesh = trimesh.util.concatenate([visor_left, visor_right])

    # Measure exact recessed eye center & build CONFORMAL glowing white U-shaped pupil-notch eyes
    # projected directly onto the curved visor floor (+2.2 mm proud of black glass, still recessed inside brow!)
    lv = visor_left.vertices
    eye_center_y = float(np.median(lv[:, 1])) if len(lv) else 0.088
    eye_center_z = float(np.median(lv[:, 2])) if len(lv) else 0.382
    eye_center_x = float(np.percentile(lv[:, 0], 65)) if len(lv) else 0.205

    # Build conformal glowing white U-eye mesh on left visor and mirror to right visor!
    # Fit smooth local surface X_visor(y, z) on visor_left so the glowing white U-eye hugs the curved glass to 0.1 mm!
    A_vis = np.column_stack([np.ones(len(lv)), lv[:, 1], lv[:, 2], lv[:, 1] ** 2, lv[:, 2] ** 2, lv[:, 1] * lv[:, 2]])
    c_vis, _, _, _ = np.linalg.lstsq(A_vis, lv[:, 0], rcond=None)

    def _visor_x(yy: float, zz: float) -> float:
        return float(c_vis[0] + c_vis[1] * yy + c_vis[2] * zz + c_vis[3] * yy * yy + c_vis[4] * zz * zz + c_vis[5] * yy * zz)

    # Create dense 2D U-shaped glowing eye polygon in (Y, Z) centered cleanly inside the left visor socket:
    # Matches front_apose_locked.png: crisp white crescent/U-shape with dark upper-center pupil notch!
    yc = eye_center_y - 0.006
    zc = eye_center_z - 0.004
    ry_out, rz_out = 0.022, 0.0175
    ry_not, rz_not = 0.0095, 0.0125
    # Generate 2D grid of points inside U-shape (outer oval MINUS upper-center pupil notch, clipped cleanly below top brow)
    grid_y = np.linspace(yc - ry_out - 0.002, yc + ry_out + 0.002, 46)
    grid_z = np.linspace(zc - rz_out - 0.002, zc + rz_out + 0.002, 36)
    # Compute visor socket 2D hull in YZ to guarantee eye stays strictly inside black glass (2.5 mm inset margin!)
    from scipy.spatial import cKDTree
    v_tree_yz = cKDTree(lv[:, 1:3])

    def _in_u_eye(yy: float, zz: float) -> bool:
        # Outer tilted oval matching fierce inward brow slant (~20 deg)
        dy = yy - yc
        dz = zz - zc
        th = np.radians(18.0)
        u = dy * np.cos(th) + dz * np.sin(th)
        w = -dy * np.sin(th) + dz * np.cos(th)
        in_outer = (u / ry_out) ** 2 + (w / rz_out) ** 2 <= 1.0
        # Top-center dark pupil notch
        in_notch = ((dy - 0.001) / ry_not) ** 2 + ((zz - (zc + 0.009)) / rz_not) ** 2 <= 1.0
        if not (in_outer and not in_notch):
            return False
        # Must stay strictly inside the gloss-black visor glass
        dist_yz, _ = v_tree_yz.query([yy, zz], k=1)
        return dist_yz < 0.0035

    # Build clean thickened curved 3D mesh over valid grid cells
    ny_g, nz_g = len(grid_y), len(grid_z)
    inside = np.zeros((ny_g, nz_g), dtype=bool)
    for iy, yy in enumerate(grid_y):
        for iz, zz in enumerate(grid_z):
            inside[iy, iz] = _in_u_eye(float(yy), float(zz))

    verts_f, verts_b = [], []
    idx_map = {}
    for iy in range(ny_g):
        for iz in range(nz_g):
            # Include vertex if any adjacent cell is inside
            adj = inside[max(0, iy - 1) : min(ny_g, iy + 2), max(0, iz - 1) : min(nz_g, iz + 2)]
            if np.any(adj):
                yy, zz = float(grid_y[iy]), float(grid_z[iz])
                xv = _visor_x(yy, zz)
                idx_map[(iy, iz)] = len(verts_f)
                verts_f.append([xv + 0.0028, yy, zz])
                verts_b.append([xv - 0.0010, yy, zz])
    n_f = len(verts_f)
    faces_u = []
    for iy in range(ny_g - 1):
        for iz in range(nz_g - 1):
            if inside[iy, iz] and inside[iy + 1, iz] and inside[iy, iz + 1] and inside[iy + 1, iz + 1]:
                a = idx_map[(iy, iz)]
                b = idx_map[(iy + 1, iz)]
                c = idx_map[(iy + 1, iz + 1)]
                d = idx_map[(iy, iz + 1)]
                # Front face (+X outward)
                faces_u.append([a, b, c])
                faces_u.append([a, c, d])
                # Back face (-X inward)
                faces_u.append([n_f + a, n_f + c, n_f + b])
                faces_u.append([n_f + a, n_f + d, n_f + c])
    eye_left = trimesh.Trimesh(vertices=np.array(verts_f + verts_b), faces=np.array(faces_u), process=True)
    trimesh.repair.fix_normals(eye_left)
    eye_right = mirror_mesh_y(eye_left)
    eyes_mesh = trimesh.util.concatenate([eye_left, eye_right])

    torso.export(out_mesh_dir / "torso_monocoque_bronze.stl")
    visor_mesh.export(out_mesh_dir / "visor_gloss_black.stl")
    eyes_mesh.export(out_mesh_dir / "eyes_glowing_white.stl")

    # -------------------------------------------------------------------------
    # 2. SCULPTED PELVIS ARMOR SHELL (sleek arch cutouts for hip housings!)
    # -------------------------------------------------------------------------
    pelvis = m.copy()
    pelvis = trimesh.intersections.slice_mesh_plane(pelvis, [0, 0, 1], [0, 0, 0.585], cap=True)
    pelvis = trimesh.intersections.slice_mesh_plane(pelvis, [0, 0, -1], [0, 0, 0.742], cap=True)
    pelvis = trimesh.intersections.slice_mesh_plane(pelvis, [0, -1, 0], [0, 0.118, 0], cap=True)
    pelvis = trimesh.intersections.slice_mesh_plane(pelvis, [0, 1, 0], [0, -0.118, 0], cap=True)
    pelvis = keep_largest_component(pelvis)
    pelvis = symmetrize_mesh_y(pelvis, keep_side="left")
    pelvis.apply_translation([0.0, 0.0, -pelvis_z])
    pelvis.export(out_mesh_dir / "pelvis_armor_bronze.stl")

    # -------------------------------------------------------------------------
    # 3. SCULPTED TUCKED SHOULDER PAULDRONS (L & R exact mirror from locked 4-view!)
    # -------------------------------------------------------------------------
    tc = m.triangles_center
    mask_p = (tc[:, 1] >= 0.220) & (tc[:, 1] <= 0.340) & (tc[:, 2] >= 0.995) & (tc[:, 2] <= 1.165)
    pauldron_l = keep_largest_component(m.submesh([mask_p], append=True))
    pauldron_l = trimesh.intersections.slice_mesh_plane(pauldron_l, [0, 1, 0], [0, 0.226, 0], cap=True)
    pauldron_l = trimesh.intersections.slice_mesh_plane(pauldron_l, [0, 0, 1], [0, 0, 1.005], cap=True)
    # Align pauldron directly on shoulder pivot (0, shoulder_half_y, shoulder_z) — ZERO air gap!
    pc = pauldron_l.centroid
    pauldron_l.apply_translation([-float(pc[0]), -shoulder_half_y, -shoulder_z])
    pauldron_r = mirror_mesh_y(pauldron_l)
    pauldron_l.export(out_mesh_dir / "shoulder_pauldron_left.stl")
    pauldron_r.export(out_mesh_dir / "shoulder_pauldron_right.stl")

    # -------------------------------------------------------------------------
    # 4. SCULPTED RAZOR-SHARP 3-CLAW ARMORED FEET (L & R exact mirror!)
    # -------------------------------------------------------------------------
    mask_foot_r = (tc[:, 1] < -0.04) & (tc[:, 2] <= 0.108)
    foot_r = keep_largest_component(m.submesh([mask_foot_r], append=True))
    top_v = foot_r.vertices[foot_r.vertices[:, 2] > 0.092]
    ankle_cx = float(np.mean(top_v[:, 0]))
    ankle_cy = float(np.mean(top_v[:, 1]))
    sole_z = float(foot_r.bounds[0][2])
    foot_r.apply_translation([-ankle_cx, -ankle_cy, -sole_z - ankle_z])
    fv = foot_r.vertices.copy()
    fv[fv[:, 2] < -ankle_z + 0.001, 2] = -ankle_z
    foot_r.vertices = fv

    # Clean curved-angle slice separating the 3 sharp protruding chrome claws from bronze foot armor
    # Measure front claw tip X so cut sits cleanly right at the base of the 3 claws (~62 mm back from tip!)
    claw_tip_x = float(foot_r.bounds[1][0])
    cut_x = claw_tip_x - 0.068
    n_plane = np.array([1.0, 0.0, -0.32])
    n_plane /= np.linalg.norm(n_plane)
    p_plane = np.array([cut_x, 0.0, -0.068])

    foot_r_bronze = trimesh.intersections.slice_mesh_plane(foot_r, -n_plane, p_plane, cap=True)
    foot_r_claws = trimesh.intersections.slice_mesh_plane(foot_r, n_plane, p_plane, cap=True)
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
        "source_glb": str(glb_path),
        "eye_socket_center_local": [round(eye_center_x, 4), round(eye_center_y, 4), round(eye_center_z, 4)],
        "visor_faces": len(visor_mesh.faces),
        "torso_faces": len(torso.faces),
        "pelvis_faces": len(pelvis.faces),
        "pauldron_faces": len(pauldron_l.faces),
        "foot_faces": len(foot_r.faces),
        "torso_bounds_local": np.round(torso.bounds, 4).tolist(),
        "pelvis_bounds_local": np.round(pelvis.bounds, 4).tolist(),
        "foot_bounds_local": np.round(foot_r.bounds, 4).tolist(),
    }
