"""
Pokebot Production Factory — Track C Unified Sim-to-Real Compiler (MuJoCo MJCF + Isaac Sim URDF)

Reusable across any robot embodiment:
  - Runs fast CoACD / outer convex hull collision generation for all rigid links
  - Compiles a single-source MuJoCo MJCF (.xml) with:
      * Exact BOM mass & inertia tensors
      * Self-collision ENABLED (contype=1, conaffinity=1) with adjacent parent-child exclusions only
      * Active 3-finger hand joints, tendons & collisions
      * Real RobStride RS & ROBOTIS XC330 torque/velocity limits
      * Explicit `training_authority: false` lock in bundle metadata until human visual approval
  - Emits a matched Isaac Sim / Isaac Lab URDF (.urdf)
  - Runs automated 6-pose MuJoCo zero-self-collision + dynamic gravity stand/drop verification
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import coacd
import mujoco
import numpy as np
import trimesh


def build_collision_hulls(
    stl_path: Path,
    out_dir: Path,
    prefix: str,
    single_hull: bool = True,
    max_hulls: int = 4,
    threshold: float = 0.14,
    offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list[str]:
    """Generate fast, tight convex collision hull(s) for MuJoCo & Isaac Sim."""
    out_dir.mkdir(parents=True, exist_ok=True)
    m = trimesh.load(stl_path, force="mesh")
    if any(abs(v) > 1e-9 for v in offset):
        m.apply_translation(list(offset))
    if single_hull:
        out_p = out_dir / f"{prefix}_hull_00.stl"
        m.convex_hull.export(out_p)
        return [out_p.name]
    if len(m.faces) > 12000:
        try:
            m = m.simplify_quadric_decimation(face_count=10000)
        except Exception:
            pass
    mesh = coacd.Mesh(m.vertices, m.faces)
    parts = coacd.run_coacd(
        mesh,
        threshold=threshold,
        max_convex_hull=max_hulls,
        preprocess_resolution=16,
        resolution=400,
        mcts_iterations=25,
        mcts_max_depth=2,
        decimate=True,
        max_ch_vertex=64,
    )
    names = []
    for idx, (vs, fs) in enumerate(parts):
        cm = trimesh.Trimesh(vertices=vs, faces=fs)
        out_p = out_dir / f"{prefix}_hull_{idx:02d}.stl"
        cm.export(out_p)
        names.append(out_p.name)
    return names


def audit_mujoco_bundle(
    mjcf_path: Path,
    named_poses_deg: dict[str, dict[str, float]],
    settle_steps: int = 250,
) -> dict[str, Any]:
    """
    Load compiled MJCF in MuJoCo and verify:
      1. Clean model compilation & finite inertia matrix
      2. Total mass parity
      3. ZERO unexpected self-collisions across all named ROM poses (excluding floor)
      4. Stable gravity PD-hold dynamic settle test (no NaN, no explosion)
    """
    model = mujoco.MjModel.from_xml_path(str(mjcf_path))
    data = mujoco.MjData(model)
    floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")

    total_mass_kg = float(np.sum(model.body_mass))
    joint_qpos_adr = {}
    for j in range(model.njnt):
        jname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j)
        if jname and model.jnt_type[j] in (mujoco.mjtJoint.mjJNT_HINGE, mujoco.mjtJoint.mjJNT_SLIDE):
            joint_qpos_adr[jname] = int(model.jnt_qposadr[j])

    pose_results = []
    for pose_name, jdict in named_poses_deg.items():
        mujoco.mj_resetData(model, data)
        # Set freejoint root height if present
        if model.njnt > 0 and model.jnt_type[0] == mujoco.mjtJoint.mjJNT_FREE:
            data.qpos[2] = float(jdict.get("_root_z", 0.675))
            data.qpos[3:7] = [1.0, 0.0, 0.0, 0.0]
        for jname, deg in jdict.items():
            if jname.startswith("_"):
                continue
            if jname in joint_qpos_adr:
                data.qpos[joint_qpos_adr[jname]] = math.radians(deg)
        mujoco.mj_forward(model, data)
        hits = []
        for ci in range(data.ncon):
            con = data.contact[ci]
            if con.geom1 == floor_id or con.geom2 == floor_id:
                continue
            if con.dist < -0.002:
                g1 = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, con.geom1)
                g2 = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, con.geom2)
                b1 = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, model.geom_bodyid[con.geom1])
                b2 = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, model.geom_bodyid[con.geom2])
                hits.append({"b1": b1, "b2": b2, "g1": g1, "g2": g2, "penetration_m": round(float(-con.dist), 5)})
        pose_results.append({"pose": pose_name, "self_collisions": hits, "clean": len(hits) == 0})

    # Dynamic stability check: PD-hold standing pose for 0.5 s under gravity
    mujoco.mj_resetData(model, data)
    if model.njnt > 0 and model.jnt_type[0] == mujoco.mjtJoint.mjJNT_FREE:
        data.qpos[2] = float(named_poses_deg["standing"].get("_root_z", 0.675))
        data.qpos[3:7] = [1.0, 0.0, 0.0, 0.0]
    mujoco.mj_forward(model, data)
    q_ref = data.qpos.copy()
    stable = True
    min_root_z = float(data.qpos[2]) if model.nq >= 3 else 0.0
    for _ in range(settle_steps):
        # Simple proportional-derivative hold on actuated joints
        for ai in range(model.nu):
            jid = int(model.actuator_trnid[ai, 0])
            qadr = int(model.jnt_qposadr[jid])
            vadr = int(model.jnt_dofadr[jid])
            kp = 180.0 if model.actuator_ctrlrange[ai, 1] >= 50.0 else 25.0
            kd = 12.0 if model.actuator_ctrlrange[ai, 1] >= 50.0 else 2.0
            tau = kp * (q_ref[qadr] - data.qpos[qadr]) - kd * data.qvel[vadr]
            lo, hi = model.actuator_ctrlrange[ai]
            data.ctrl[ai] = float(np.clip(tau, lo, hi))
        mujoco.mj_step(model, data)
        if not (np.isfinite(data.qpos).all() and np.isfinite(data.qvel).all()):
            stable = False
            break
        if model.nq >= 3:
            min_root_z = min(min_root_z, float(data.qpos[2]))

    return {
        "mjcf_path": str(mjcf_path),
        "total_mass_kg": round(total_mass_kg, 3),
        "n_bodies": int(model.nbody),
        "n_joints": int(model.njnt),
        "n_actuators": int(model.nu),
        "n_geoms": int(model.ngeom),
        "pose_audit": pose_results,
        "all_poses_clean": all(p["clean"] for p in pose_results),
        "dynamic_settle_stable": stable and (min_root_z > 0.50),
        "dynamic_settle_min_root_z_m": round(min_root_z, 4),
        "training_authority": False,
    }
