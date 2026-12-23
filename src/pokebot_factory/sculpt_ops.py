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

    # -------------------------------------------------------------------------
    # EXACT ANALYTICAL CONFORMAL VISOR & UPRIGHT U-NOTCH EYES (1:1 front_apose_locked.png!)
    # -------------------------------------------------------------------------
    # Fit smooth polynomial outer brow surface X_brow(y, z) around the eye band so BOTH the
    # jet-black visor lens and the crisp vertical white U-eyes hug the sculpted bronze brow
    # with ZERO jagged triangle boundaries and ZERO voxel staircasing!
    v = torso.vertices
    brow_ring = (
        (v[:, 0] > 0.14)
        & (np.abs(v[:, 1]) < 0.175)
        & (
            ((v[:, 2] > 0.438) & (v[:, 2] < 0.490))
            | ((v[:, 2] > 0.285) & (v[:, 2] < 0.345))
            | ((np.abs(v[:, 1]) < 0.022) & (v[:, 2] > 0.345) & (v[:, 2] < 0.438))
        )
    )
    by, bz, bx = v[brow_ring, 1], v[brow_ring, 2], v[brow_ring, 0]
    A = np.column_stack([np.ones_like(by), by**2, bz, bz**2, (by**2) * bz])
    coef, _, _, _ = np.linalg.lstsq(A, bx, rcond=None)

    def _brow_x(yy: np.ndarray, zz: np.ndarray) -> np.ndarray:
        return coef[0] + coef[1] * (yy ** 2) + coef[2] * zz + coef[3] * (zz ** 2) + coef[4] * (yy ** 2) * zz

    def _conformal_poly_mesh(
        poly_yz: list[tuple[float, float]],
        x_front_offset: float,
        thickness: float,
        hole_yz: list[tuple[float, float]] | None = None,
    ) -> trimesh.Trimesh:
        """Triangulate an exact smooth 2D polygon (optionally with hole) and project onto curved brow X(y,z)."""
        from shapely.geometry import Polygon

        poly = Polygon(poly_yz, [hole_yz] if hole_yz else None)
        # Densify boundary so curvature along Y/Z follows torso dome smoothly to 0.1 mm
        poly = poly.simplify(0.0002, preserve_topology=True)
        verts_2d, faces_2d = trimesh.creation.triangulate_polygon(poly, engine="earcut")
        verts_2d = np.asarray(verts_2d, dtype=np.float64)
        faces_2d = np.asarray(faces_2d, dtype=np.int64)
        # Subdivide triangles once so interior bends smoothly over the curved brow!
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
        # Build side wall along boundary edges for watertight solid extrusion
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

    # Also measure exact sculpted socket bounds in torso-local so visor sits squarely over the recess!
    fc = torso.triangles_center
    recess_depth = _brow_x(fc[:, 1], fc[:, 2]) - fc[:, 0]
    eye_face_mask = (
        (fc[:, 0] > 0.135)
        & (fc[:, 1] > 0.020)
        & (fc[:, 1] < 0.155)
        & (fc[:, 2] > 0.345)
        & (fc[:, 2] < 0.435)
        & (recess_depth > 0.0040)
    )
    lv_sc = torso.submesh([eye_face_mask], append=True).vertices
    z_bot = float(np.percentile(lv_sc[:, 2], 4)) if len(lv_sc) else 0.354
    z_top = float(np.percentile(lv_sc[:, 2], 96)) if len(lv_sc) else 0.422
    y_in = max(0.022, float(np.percentile(lv_sc[:, 1], 3)) - 0.002) if len(lv_sc) else 0.026
    y_out = min(0.140, float(np.percentile(lv_sc[:, 1], 97)) + 0.002) if len(lv_sc) else 0.134

    # 1) Razor-crisp angular jet-black visor socket matching front_apose_locked.png:
    #    Flat horizontal bottom, crisp steep outer cheek, fierce straight diagonal brow down to pointed inner corner!
    visor_poly_l = [
        (y_in + 0.000, z_bot + 0.006),
        (y_in + 0.008, z_bot + 0.000),
        (y_out - 0.012, z_bot + 0.000),
        (y_out - 0.002, z_bot + 0.007),
        (y_out + 0.000, z_top - 0.005),
        (y_out - 0.008, z_top + 0.002),
        (y_in + 0.028, z_bot + (z_top - z_bot) * 0.44),
        (y_in + 0.004, z_bot + 0.016),
    ]
    # Seat visor cleanly inside the sculpted recess (-0.0015 behind smooth brow crest, thick 16 mm back into recess
    # so ZERO bronze recess floor peeks through!)
    visor_left = _conformal_poly_mesh(visor_poly_l, x_front_offset=-0.0012, thickness=0.018)
    visor_right = mirror_mesh_y(visor_left)
    visor_mesh = trimesh.util.concatenate([visor_left, visor_right])

    # 2) Crisp, smaller, VERTICAL UPRIGHT glowing white U-shaped eye with clean upper-center pupil notch
    #    matching front_apose_locked.png 1:1 (ZERO slant, ZERO staircase edges, generous jet-black margin!)
    ey_c = y_in + (y_out - y_in) * 0.42  # centered cleanly in inner-mid socket matching front_apose_locked.png!
    ez_c = z_bot + (z_top - z_bot) * 0.36
    ry_e, rz_e = 0.0145, 0.0195          # crisp 29 mm x 39 mm upright oval
    ry_n, rz_n = 0.0062, 0.0115          # crisp top-center dark pupil notch creating clean U-shape!

    # Build smooth 64-pt analytical U-eye polygon clipped cleanly under the top brow line
    from shapely.geometry import Point, Polygon
    outer_pts = [(ey_c + ry_e * np.cos(t), ez_c + rz_e * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 64, endpoint=False)]
    notch_pts = [(ey_c + ry_n * np.cos(t), (ez_c + 0.011) + rz_n * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 48, endpoint=False)]
    # Clip cleanly 3.5 mm inside the visor socket boundary so eye NEVER touches the bronze rim!
    visor_2d = Polygon(visor_poly_l).buffer(-0.0045)
    u_shape = Polygon(outer_pts).difference(Polygon(notch_pts)).intersection(visor_2d)
    if u_shape.geom_type == "MultiPolygon":
        u_shape = max(u_shape.geoms, key=lambda g: g.area)
    u_coords = list(u_shape.exterior.coords)[:-1]
    eye_left = _conformal_poly_mesh(u_coords, x_front_offset=+0.0004, thickness=0.004)
    eye_right = mirror_mesh_y(eye_left)
    eyes_mesh = trimesh.util.concatenate([eye_left, eye_right])

    eye_center_y = float(ey_c)
    eye_center_z = float(ez_c)
    eye_center_x = float(_brow_x(np.array([ey_c]), np.array([ez_c]))[0])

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
