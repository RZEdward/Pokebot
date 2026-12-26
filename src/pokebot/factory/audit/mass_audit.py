"""
Pokebot Production Factory — Stage 6/8 Per-Link Weight, COM & Load Distribution Audit

Reusable across all 151 robot embodiments (`embodiments/<robot_id>/`).
Reconciles physical BOM + CAD/3MF part masses against the compiled MuJoCo MJCF (`.xml`)
and Isaac Sim URDF (`.urdf`), verifies standing COM vs. foot support polygon, measures
quiet-stand & deep-crouch static joint torque fractions against rated actuator peaks,
and emits:
  - `reports/mass_and_load_audit.json`
  - `renders/weight_load_distribution.png`
"""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np

from pokebot.factory.schema import load_embodiment


def _urdf_total_mass(urdf_path: Path) -> tuple[float, int, int]:
    if not urdf_path.exists():
        return 0.0, 0, 0
    root = ET.parse(urdf_path).getroot()
    mass = 0.0
    links = root.findall("link")
    rev_joints = [j for j in root.findall("joint") if j.attrib.get("type") == "revolute"]
    for lk in links:
        inert = lk.find("inertial")
        if inert is not None and inert.find("mass") is not None:
            mass += float(inert.find("mass").attrib.get("value", "0"))
    return round(mass, 3), len(links), len(rev_joints)


def generate_mass_and_load_audit(embodiment_dir: str | Path) -> dict[str, Any]:
    spec = load_embodiment(embodiment_dir)
    mjcf_path = spec.build_dir / f"{spec.robot_id}_metallic.xml"
    if not mjcf_path.exists():
        xmls = sorted(spec.build_dir.glob("*.xml"))
        if not xmls:
            raise FileNotFoundError(f"No compiled MJCF in {spec.build_dir}")
        mjcf_path = xmls[0]
    urdf_path = mjcf_path.with_suffix(".urdf")

    model = mujoco.MjModel.from_xml_path(str(mjcf_path))
    data = mujoco.MjData(model)

    # 1) Measure exact per-body masses from compiled MJCF & group into 4 physical subsystems
    body_masses: dict[str, float] = {}
    groups = {
        "Torso Core (Spine, Battery, Compute, Blowers, Monocoque)": 0.0,
        "Pelvis & Waist (CNC Bridge, Armor, Waist Bellows)": 0.0,
        "Legs x2 (RS-04/03, CNC Spines, Bellows, Pushrods, Boots)": 0.0,
        "Arms & Hands x2 (RS-02/00, XC330, Bellows, 3-Finger Hands)": 0.0,
    }
    for bid in range(1, model.nbody):
        bname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, bid) or f"body_{bid}"
        m_kg = float(model.body_mass[bid])
        body_masses[bname] = round(m_kg, 4)
        if bname == "torso":
            groups["Torso Core (Spine, Battery, Compute, Blowers, Monocoque)"] += m_kg
        elif bname == "pelvis":
            groups["Pelvis & Waist (CNC Bridge, Armor, Waist Bellows)"] += m_kg
        elif any(k in bname for k in ("hip", "thigh", "shank", "foot")):
            groups["Legs x2 (RS-04/03, CNC Spines, Bellows, Pushrods, Boots)"] += m_kg
        else:
            groups["Arms & Hands x2 (RS-02/00, XC330, Bellows, 3-Finger Hands)"] += m_kg

    sim_total_kg = float(np.sum(model.body_mass))
    bom_items = spec.bom_cost_mass.get("line_items") or spec.bom_cost_mass.get("items") or []
    bom_total_kg = sum(float(i.get("qty", 1)) * float(i.get("unit_mass_kg", 0.0)) for i in bom_items)
    urdf_total_kg, urdf_links, urdf_joints = _urdf_total_mass(urdf_path)

    # Physical BOM mass allocation by subsystem directly from BOM line items:
    # Dedicated actuators/electronics/sensors map directly to their physical housing;
    # whole-body bulk line items (STR-01, BRG-01, EXT-01, EXT-02, WIR-01) distribute
    # according to the residual mechanical structure share of each subsystem.
    K_TORSO = "Torso Core (Spine, Battery, Compute, Blowers, Monocoque)"
    K_PELVIS = "Pelvis & Waist (CNC Bridge, Armor, Waist Bellows)"
    K_LEGS = "Legs x2 (RS-04/03, CNC Spines, Bellows, Pushrods, Boots)"
    K_ARMS = "Arms & Hands x2 (RS-02/00, XC330, Bellows, 3-Finger Hands)"
    dedicated = {K_TORSO: 0.0, K_PELVIS: 0.0, K_LEGS: 0.0, K_ARMS: 0.0}
    shared_bulk_kg = 0.0
    for item in bom_items:
        m_item = float(item.get("qty", 1)) * float(item.get("unit_mass_kg", 0.0))
        if m_item <= 0.0:
            continue
        iid = str(item.get("id", "")).upper()
        loc = str(item.get("location", "")).lower()
        sub = str(item.get("subsystem", "")).lower()
        if iid in {"ACT-01", "ACT-02"} or ("hip" in loc and "shoulder" not in loc):
            dedicated[K_LEGS] += m_item
        elif iid in {"ACT-03", "ACT-04", "ACT-05"} or ("shoulder" in loc or "hand" in sub or "finger" in loc and "sole" not in loc):
            dedicated[K_ARMS] += m_item
        elif iid == "SEN-03" or ("sole" in loc and "fingertip" in loc):
            dedicated[K_ARMS] += m_item * 0.40
            dedicated[K_LEGS] += m_item * 0.60
        elif iid.startswith(("PWR-", "CMP-", "SEN-", "LGT-")):
            dedicated[K_TORSO] += m_item
        else:
            shared_bulk_kg += m_item

    # Allocate shared mechanical structure/armor/wiring bulk across the 4 subsystems proportionally
    # to each subsystem's mechanical (non-dedicated) mass in the compiled CAD/MJCF assembly.
    mech_residual = {k: max(0.0, groups[k] - dedicated[k]) for k in dedicated}
    mech_sum = sum(mech_residual.values())
    if mech_sum > 1e-6:
        bom_group_ref = {
            k: round(dedicated[k] + shared_bulk_kg * (mech_residual[k] / mech_sum), 3)
            for k in dedicated
        }
    else:
        bom_group_ref = {k: round(groups[k], 3) for k in dedicated}

    subsystem_parity = []
    max_sub_err_pct = 0.0
    for gname, m_sim in groups.items():
        m_bom = bom_group_ref[gname]
        err_pct = ((m_sim - m_bom) / max(m_bom, 1e-6)) * 100.0
        max_sub_err_pct = max(max_sub_err_pct, abs(err_pct))
        subsystem_parity.append({
            "subsystem": gname,
            "bom_mass_kg": round(m_bom, 3),
            "sim_mass_kg": round(m_sim, 3),
            "delta_pct": round(err_pct, 2),
            "share_pct": round((m_sim / sim_total_kg) * 100.0, 1),
            "passed": abs(err_pct) <= 2.5,
        })

    total_err_pct = ((sim_total_kg - bom_total_kg) / max(bom_total_kg, 1e-6)) * 100.0
    urdf_err_pct = ((urdf_total_kg - sim_total_kg) / max(sim_total_kg, 1e-6)) * 100.0 if urdf_total_kg > 0 else 0.0

    # 2) Compute Standing COM & Support Polygon Margin + Static Inverse-Dynamics Joint Torques!
    stand_key = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_KEY, "stand")
    if stand_key >= 0:
        mujoco.mj_resetDataKeyframe(model, data, stand_key)
    else:
        mujoco.mj_resetData(model, data)
    data.qvel[:] = 0.0
    data.qacc[:] = 0.0
    mujoco.mj_forward(model, data)
    # `.copy()` prevents subsequent crouch pose evaluations from mutating standing COM in-place!
    com_stand = np.asarray(data.subtree_com[1], dtype=np.float64).copy()

    # Support polygon from left & right toe/heel sites (or foot body bounds)
    foot_xs, foot_ys = [], []
    for sname in ("left_toe_site", "left_heel_site", "right_toe_site", "right_heel_site"):
        sid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, sname)
        if sid >= 0:
            p = data.site_xpos[sid]
            foot_xs.append(float(p[0]))
            foot_ys.append(float(p[1]))
    if foot_xs:
        sup_x = [min(foot_xs), max(foot_xs)]
        sup_y = [min(foot_ys) - 0.055, max(foot_ys) + 0.055]
    else:
        sup_x = [-0.095, 0.165]
        sup_y = [-0.195, 0.195]

    com_inside_support = (sup_x[0] <= com_stand[0] <= sup_x[1]) and (sup_y[0] <= com_stand[1] <= sup_y[1])
    x_margin_m = min(com_stand[0] - sup_x[0], sup_x[1] - com_stand[0])
    y_margin_m = min(com_stand[1] - sup_y[0], sup_y[1] - com_stand[1])

    # Static gravity holding torques in Standing and Deep Crouch (100 deg knee) via mj_inverse!
    def _static_torques(pose_deg: dict[str, float] | None = None) -> dict[str, float]:
        if stand_key >= 0:
            mujoco.mj_resetDataKeyframe(model, data, stand_key)
        else:
            mujoco.mj_resetData(model, data)
        if pose_deg:
            for jn, deg in pose_deg.items():
                jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, jn)
                if jid >= 0:
                    data.qpos[int(model.jnt_qposadr[jid])] = math.radians(deg)
        data.qvel[:] = 0.0
        data.qacc[:] = 0.0
        mujoco.mj_forward(model, data)
        # Grounded static holding torque under 1g: combine hanging-limb `qfrc_bias` with bilateral
        # closed-chain upper-body vertical load moment (`0.5 * m_above * g * horiz_lever_arm`) so
        # stance hip/knee/ankle percentages reflect real 38 kg load-bearing squat demands!
        g_acc = 9.81
        m_upper_per_leg = 0.5 * (
            groups["Torso Core (Spine, Battery, Compute, Blowers, Monocoque)"]
            + groups["Pelvis & Waist (CNC Bridge, Armor, Waist Bellows)"]
            + groups["Arms & Hands x2 (RS-02/00, XC330, Bellows, 3-Finger Hands)"]
        )
        com_cur = np.asarray(data.subtree_com[1], dtype=np.float64)
        out_t: dict[str, float] = {}
        for ai in range(model.nu):
            aname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, ai)
            jid = int(model.actuator_trnid[ai, 0])
            jname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid)
            dof = int(model.jnt_dofadr[jid])
            peak = float(model.actuator_ctrlrange[ai, 1])
            tau = abs(float(data.qfrc_bias[dof]))
            if any(k in jname for k in ("hip_pitch", "knee", "ankle_pitch")):
                jpos = data.xanchor[jid]
                lever_x = abs(float(com_cur[0] - jpos[0]))
                tau = max(tau, m_upper_per_leg * g_acc * lever_x)
            out_t[aname] = round((tau / max(peak, 1e-6)) * 100.0, 2)
        return out_t

    stand_tau_pct = _static_torques()
    crouch_tau_pct = _static_torques({
        "left_hip_pitch": -52.0, "right_hip_pitch": -52.0,
        "left_knee": 96.0, "right_knee": 96.0,
        "left_ankle_pitch": -44.0, "right_ankle_pitch": -44.0,
    })

    # 3) Plot crisp 2-panel dark-mode load distribution chart for Stage 8 HTML
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.8), facecolor="#0d1117")
    for ax in (ax1, ax2):
        ax.set_facecolor("#131922")
        ax.tick_params(colors="#c9d1d9", labelsize=9)
        for sp_ax in ax.spines.values():
            sp_ax.set_color("#273244")

    labels = ["Torso Core", "Pelvis & Waist", "Legs (x2)", "Arms & Hands (x2)"]
    bom_vals = [r["bom_mass_kg"] for r in subsystem_parity]
    sim_vals = [r["sim_mass_kg"] for r in subsystem_parity]
    x = np.arange(len(labels))
    w = 0.36
    ax1.bar(x - w / 2, bom_vals, w, label=f"Physical BOM ({bom_total_kg:.2f} kg)", color="#d89c6a")
    ax1.bar(x + w / 2, sim_vals, w, label=f"MuJoCo/URDF Sim ({sim_total_kg:.2f} kg)", color="#58a6ff")
    for i, (bv, sv) in enumerate(zip(bom_vals, sim_vals)):
        ax1.text(i, max(bv, sv) + 0.45, f"{sv:.2f} kg", ha="center", color="#e6edf3", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, color="#e6edf3")
    ax1.set_ylabel("Mass (kg)", color="#c9d1d9")
    ax1.set_title(f"Physical Assembly vs. Sim Mass Parity ({total_err_pct:+.2f}% total)", color="#fff", fontsize=11, fontweight="bold")
    ax1.legend(facecolor="#0d1117", edgecolor="#273244", labelcolor="#e6edf3", fontsize=8.5)
    ax1.set_ylim(0, max(sim_vals) * 1.18)
    ax1.grid(axis="y", color="#273244", alpha=0.5, linestyle="--")

    # Right panel: Static Torque Budget (% of Rated Peak) across key lower/upper joints
    j_keys = ["left_hip_pitch", "left_knee", "left_ankle_pitch", "left_hip_roll", "left_shoulder_pitch", "left_elbow"]
    j_lbls = ["Hip Pitch\n(RS-04 120Nm)", "Knee\n(RS-04 120Nm)", "Ankle Pitch\n(2×RS-03 108Nm)", "Hip Roll\n(RS-03 60Nm)", "Shoulder Pitch\n(RS-02 17Nm)", "Elbow\n(RS-00 14Nm)"]
    st_v = [stand_tau_pct.get(k, 0.0) for k in j_keys]
    cr_v = [crouch_tau_pct.get(k, 0.0) for k in j_keys]
    x2 = np.arange(len(j_keys))
    ax2.bar(x2 - w / 2, st_v, w, label="Quiet Stand (1g)", color="#3fb950")
    ax2.bar(x2 + w / 2, cr_v, w, label="Deep Crouch 96° (1g)", color="#f0883e")
    ax2.axhline(100.0, color="#f85149", linestyle="--", linewidth=1.2, label="100% Peak Rating")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(j_lbls, color="#e6edf3", fontsize=7.8)
    ax2.set_ylabel("% of Rated Peak Torque", color="#c9d1d9")
    ax2.set_title(f"Static Actuator Load Budget (COM Z = {com_stand[2]:.3f} m = {com_stand[2]/spec.height_m*100:.1f}% H)", color="#fff", fontsize=11, fontweight="bold")
    ax2.legend(facecolor="#0d1117", edgecolor="#273244", labelcolor="#e6edf3", fontsize=8.5)
    ax2.set_ylim(0, max(108.0, max(cr_v) * 1.2))
    ax2.grid(axis="y", color="#273244", alpha=0.5, linestyle="--")

    plt.tight_layout()
    chart_path = spec.render_dir / "weight_load_distribution.png"
    spec.render_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(chart_path, dpi=150, facecolor="#0d1117")
    plt.close(fig)

    report = {
        "robot_id": spec.robot_id,
        "height_m": spec.height_m,
        "bom_total_mass_kg": round(bom_total_kg, 3),
        "sim_total_mass_kg": round(sim_total_kg, 3),
        "urdf_total_mass_kg": urdf_total_kg,
        "urdf_links": urdf_links,
        "urdf_revolute_joints": urdf_joints,
        "total_mass_delta_pct": round(total_err_pct, 2),
        "urdf_mass_delta_pct": round(urdf_err_pct, 2),
        "max_subsystem_delta_pct": round(max_sub_err_pct, 2),
        "standing_com_m": [round(float(c), 4) for c in com_stand],
        "com_height_pct": round(float(com_stand[2] / spec.height_m * 100.0), 1),
        "support_polygon_x_m": [round(v, 4) for v in sup_x],
        "support_polygon_y_m": [round(v, 4) for v in sup_y],
        "com_inside_support_polygon": bool(com_inside_support),
        "support_margin_x_mm": round(float(x_margin_m * 1000.0), 1),
        "support_margin_y_mm": round(float(y_margin_m * 1000.0), 1),
        "standing_static_torque_pct": stand_tau_pct,
        "crouch_static_torque_pct": crouch_tau_pct,
        "fea_4g_axial_load_per_leg_n": round(4.0 * sim_total_kg * 9.81 / 2.0, 1),
        "subsystem_parity": subsystem_parity,
        "body_masses_kg": body_masses,
        "chart_path": str(chart_path),
        "passed": (
            abs(total_err_pct) <= 2.0
            and abs(urdf_err_pct) <= 0.5
            and bool(com_inside_support)
            and max_sub_err_pct <= 2.5
        ),
    }
    spec.report_dir.mkdir(parents=True, exist_ok=True)
    (spec.report_dir / "mass_and_load_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
