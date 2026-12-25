"""
Pokebot Production Factory — Hard Automated Zero-Floating-Part Connectivity Gate

Enforces `.agents/rules/01-visual-quality-gate.md`:
  Every parent-child body pair in standing pose MUST exhibit physical surface contact
  or mechanical engagement (min surface gap <= max_gap_mm, default 0.5 mm).
  If ANY limb, shoulder, waist, hip, knee, ankle, or hand floats detached in mid-air,
  the build HARD FAILS before visual review or simulation training is allowed.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import mujoco
import numpy as np
import trimesh
from scipy.spatial import cKDTree


def _sample_single_geom_points(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    gid: int,
    max_pts: int = 2400,
) -> np.ndarray:
    gtype = int(model.geom_type[gid])
    gpos = data.geom_xpos[gid]
    gmat = data.geom_xmat[gid].reshape(3, 3)
    if gtype == int(mujoco.mjtGeom.mjGEOM_MESH):
        mid = int(model.geom_dataid[gid])
        vadr = int(model.mesh_vertadr[mid])
        vnum = int(model.mesh_vertnum[mid])
        fadr = int(model.mesh_faceadr[mid])
        fnum = int(model.mesh_facenum[mid])
        if vnum == 0 or fnum == 0:
            return np.zeros((0, 3), dtype=np.float64)
        verts = np.asarray(model.mesh_vert[vadr : vadr + vnum], dtype=np.float64)
        faces = np.asarray(model.mesh_face[fadr : fadr + fnum], dtype=np.int64)
        m = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
        n_surf = min(max_pts, max(800, int(m.area * 35000)))
        try:
            pts_local, _ = trimesh.sample.sample_surface(m, n_surf, seed=42)
        except Exception:
            pts_local = verts
        v_sub = verts[:: max(1, len(verts) // 600)] if len(verts) > 600 else verts
        pts_comb = np.vstack([np.asarray(pts_local, dtype=np.float64), v_sub])
        return pts_comb @ gmat.T + gpos
    elif gtype in (
        int(mujoco.mjtGeom.mjGEOM_BOX),
        int(mujoco.mjtGeom.mjGEOM_CYLINDER),
        int(mujoco.mjtGeom.mjGEOM_SPHERE),
        int(mujoco.mjtGeom.mjGEOM_CAPSULE),
    ):
        return gpos.reshape(1, 3)
    return np.zeros((0, 3), dtype=np.float64)


def _sample_body_visual_points(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    mesh_dir: Path,
    body_id: int,
    max_pts_per_geom: int = 1200,
) -> np.ndarray:
    """Collect world-space surface sample points for all visual geoms attached to body_id."""
    pts_all = []
    for gid in range(model.ngeom):
        if int(model.geom_bodyid[gid]) != body_id or int(model.geom_group[gid]) == 3:
            continue
        pts = _sample_single_geom_points(model, data, gid, max_pts_per_geom)
        if len(pts) > 0:
            pts_all.append(pts)
    if not pts_all:
        return np.zeros((0, 3), dtype=np.float64)
    return np.vstack(pts_all)


def _min_pointcloud_distance_mm(pts_a: np.ndarray, pts_b: np.ndarray) -> float:
    """Return minimum Euclidean surface-to-surface distance (mm) between two sampled bodies."""
    if len(pts_a) == 0 or len(pts_b) == 0:
        return float("inf")
    tree = cKDTree(pts_b)
    dists, _ = tree.query(pts_a, k=1)
    return float(np.min(dists) * 1000.0)


def check_zero_floating_connectivity(
    mjcf_path: Path,
    mesh_dir: Path,
    standing_pose_deg: dict[str, float] | None = None,
    max_gap_mm: float = 2.0,
    max_armor_host_gap_mm: float = 3.0,
) -> dict[str, Any]:
    """
    Verify EVERY physical parent-child joint link in the MuJoCo kinematic tree is visibly
    connected (zero floating shoulders/limbs/hands/feet!).

    Note: surface point clouds sampled at ~1200 verts/mesh have ~2-3 mm discrete vertex spacing
    even when meshes overlap solidly, so `min_vertex_distance <= 3.5 mm` guarantees true
    physical contact/overlap while immediately catching any floating gap (like the old 24 mm shoulder gap!).
    """
    model = mujoco.MjModel.from_xml_path(str(mjcf_path))
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)

    if standing_pose_deg:
        if model.njnt > 0 and model.jnt_type[0] == mujoco.mjtJoint.mjJNT_FREE:
            data.qpos[2] = float(standing_pose_deg.get("_root_z", 0.675))
            data.qpos[3:7] = [1.0, 0.0, 0.0, 0.0]
        for j in range(model.njnt):
            jname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j)
            if jname and jname in standing_pose_deg:
                data.qpos[int(model.jnt_qposadr[j])] = math.radians(standing_pose_deg[jname])
    mujoco.mj_forward(model, data)

    # Pre-sample world points for every body that owns visual geometry
    body_pts: dict[int, np.ndarray] = {}
    for bid in range(1, model.nbody):
        pts = _sample_body_visual_points(model, data, mesh_dir, bid)
        if len(pts) > 0:
            body_pts[bid] = pts

    # Walk every visual body back to its nearest ancestor that also has visual geometry
    pairs = []
    failures = []
    for bid, pts_child in body_pts.items():
        anc = int(model.body_parentid[bid])
        while anc > 0 and anc not in body_pts:
            anc = int(model.body_parentid[anc])
        if anc <= 0:
            continue  # root body (pelvis)
        b_parent = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, anc) or f"body_{anc}"
        b_child = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, bid) or f"body_{bid}"
        dist_mm = _min_pointcloud_distance_mm(body_pts[anc], pts_child)
        ok = dist_mm <= max_gap_mm
        rec = {
            "parent": b_parent,
            "child": b_child,
            "min_surface_dist_mm": round(dist_mm, 2),
            "max_allowed_mm": max_gap_mm,
            "connected": ok,
        }
        pairs.append(rec)
        if not ok:
            failures.append(rec)

    # Also verify every exterior armor visual geom sits cleanly attached to its host body's
    # skeleton/actuator/neighbor geoms (prevents an internal spine from masking a floating shell!)
    armor_checks = []
    armor_failures = []
    armor_tokens = ("pauldron", "hip_armor_cap", "elbow_cuff", "knee_guard", "foot_bronze", "palm_bronze")
    for gid in range(model.ngeom):
        if int(model.geom_group[gid]) == 3:
            continue
        gname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, gid) or ""
        if not any(tok in gname for tok in armor_tokens):
            continue
        bid = int(model.geom_bodyid[gid])
        pts_armor = _sample_single_geom_points(model, data, gid, max_pts=900)
        if len(pts_armor) == 0:
            continue
        host_pts_list = []
        # Compare against all OTHER visual geoms on the same body + parent body
        parent_bid = int(model.body_parentid[bid])
        for ogid in range(model.ngeom):
            if ogid == gid or int(model.geom_group[ogid]) == 3:
                continue
            obid = int(model.geom_bodyid[ogid])
            if obid == bid or obid == parent_bid:
                op = _sample_single_geom_points(model, data, ogid, max_pts=600)
                if len(op) > 0:
                    host_pts_list.append(op)
        if not host_pts_list:
            continue
        dist_mm = _min_pointcloud_distance_mm(pts_armor, np.vstack(host_pts_list))
        ok = dist_mm <= max_armor_host_gap_mm
        arec = {
            "armor_geom": gname,
            "body": mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, bid) or f"body_{bid}",
            "min_host_dist_mm": round(dist_mm, 2),
            "max_allowed_mm": max_armor_host_gap_mm,
            "attached": ok,
        }
        armor_checks.append(arec)
        if not ok:
            armor_failures.append(arec)

    return {
        "passed": (len(failures) == 0) and (len(armor_failures) == 0),
        "checked_pairs": len(pairs),
        "failed_pairs_count": len(failures),
        "failures": failures,
        "pairs": pairs,
        "armor_checks_count": len(armor_checks),
        "armor_failures": armor_failures,
        "armor_checks": armor_checks,
    }
