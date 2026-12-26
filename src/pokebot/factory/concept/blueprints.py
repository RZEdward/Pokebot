"""
Pokebot Production Factory — Automated 2D Orthographic Engineering Blueprint Generator

Generates clean, factory-ready 3-view orthographic + isometric dimension drawings (PNG)
with standard engineering title blocks (dimensions mm, material, process, tolerance,
estimated mass, finish, STEP/STL source) for every manufactured part in any embodiment.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from PIL import Image

from pokebot.factory.accounting import MATERIAL_DENSITY_KG_M3, classify_part
from pokebot.factory.schema import load_embodiment


def _project_edges(mesh: trimesh.Trimesh, ax_i: int, ax_j: int, max_faces: int = 2500) -> tuple[np.ndarray, np.ndarray]:
    """Return sampled 2D vertex coordinates (mm) for crisp orthographic silhouette projection."""
    verts = mesh.vertices * 1000.0
    faces = mesh.faces
    if len(faces) > max_faces:
        step = max(1, len(faces) // max_faces)
        faces = faces[::step]
    pts = verts[faces]
    return pts[:, :, ax_i], pts[:, :, ax_j]


def render_part_blueprint(
    stl_path: Path,
    out_png: Path,
    robot_id: str,
    part_name: str,
    has_step: bool = True,
) -> dict[str, Any]:
    m = trimesh.load(stl_path, force="mesh")
    ext_mm = m.extents * 1000.0
    lx, ly, lz = float(ext_mm[0]), float(ext_mm[1]), float(ext_mm[2])
    mat, proc, finish, tol, supplier = classify_part(part_name)
    is_hollow_shell = mat == "PA12_MJF" and any(k in part_name for k in ("torso", "pelvis", "foot", "pauldron"))
    if is_hollow_shell or (mat == "PA12_MJF" and not m.is_watertight):
        vol_m3 = float(m.area) * 0.0028
    else:
        vol_m3 = float(abs(m.volume)) if m.is_watertight else float(m.area) * 0.003
    vol_cm3 = vol_m3 * 1e6
    mass_g = vol_m3 * MATERIAL_DENSITY_KG_M3[mat] * 1000.0

    # Center vertices at origin for clean orthographic framing
    mc = m.copy()
    mc.apply_translation(-0.5 * (mc.bounds[0] + mc.bounds[1]))

    fig = plt.figure(figsize=(11, 8.2), dpi=140, facecolor="#F8FAFC")
    gs = fig.add_gridspec(2, 2, left=0.05, right=0.96, top=0.91, bottom=0.22, wspace=0.18, hspace=0.22)

    views = [
        (gs[0, 0], "FRONT VIEW (X-Z)", 0, 2, f"X = {lx:.1f} mm", f"Z = {lz:.1f} mm"),
        (gs[0, 1], "SIDE VIEW (Y-Z)", 1, 2, f"Y = {ly:.1f} mm", f"Z = {lz:.1f} mm"),
        (gs[1, 0], "TOP VIEW (X-Y)", 0, 1, f"X = {lx:.1f} mm", f"Y = {ly:.1f} mm"),
    ]
    for slot, title, ai, aj, xlbl, ylbl in views:
        ax = fig.add_subplot(slot)
        ax.set_facecolor("#FFFFFF")
        xs, ys = _project_edges(mc, ai, aj)
        # Fast vector scatter + outline envelope
        ax.plot(xs[:, [0, 1, 2, 0]].T, ys[:, [0, 1, 2, 0]].T, color="#1E3A5F", linewidth=0.35, alpha=0.55)
        ax.set_aspect("equal", adjustable="datalim")
        ax.grid(True, linestyle="--", linewidth=0.4, color="#CBD5E1")
        ax.set_title(title, fontsize=9.5, fontweight="bold", color="#0F172A", pad=6)
        ax.set_xlabel(xlbl, fontsize=8.5, color="#334155")
        ax.set_ylabel(ylbl, fontsize=8.5, color="#334155")
        ax.tick_params(labelsize=7.5)

    # Isometric 3/4 view (panel 4)
    ax3 = fig.add_subplot(gs[1, 1], projection="3d")
    ax3.set_facecolor("#FFFFFF")
    v = mc.vertices * 1000.0
    step = max(1, len(v) // 1800)
    ax3.scatter(v[::step, 0], v[::step, 1], v[::step, 2], s=1.2, c="#0F4C81", alpha=0.65)
    ax3.set_title("ISOMETRIC 3D PREVIEW", fontsize=9.5, fontweight="bold", color="#0F172A")
    ax3.view_init(elev=22, azim=-40)
    ax3.set_box_aspect((max(lx, 1.0), max(ly, 1.0), max(lz, 1.0)))
    ax3.tick_params(labelsize=6.5)

    # Top Drawing Header & Bottom Standard Engineering Title Block
    fig.suptitle(f"POKEBOT PRODUCTION FACTORY  |  ENGINEERING DRAWING  |  {robot_id.upper()} / {part_name}",
                 fontsize=11.5, fontweight="bold", color="#0F172A", y=0.965)

    tb = fig.add_axes([0.05, 0.03, 0.91, 0.14])
    tb.set_facecolor("#FFFFFF")
    for sp in tb.spines.values():
        sp.set_edgecolor("#0F172A")
        sp.set_linewidth(1.2)
    tb.set_xticks([]); tb.set_yticks([])

    src_file = f"build/step/{part_name}.step" if has_step else f"build/meshes/{part_name}.stl"
    lines = [
        f"PART ID: {part_name}     |     ROBOT: {robot_id}     |     OVERALL ENVELOPE: {lx:.1f} x {ly:.1f} x {lz:.1f} mm",
        f"MATERIAL: {mat}     |     PROCESS: {proc}     |     FINISH: {finish}",
        f"GENERAL TOLERANCE: {tol}     |     EST. VOLUME: {vol_cm3:.1f} cm³     |     EST. MASS: {mass_g:.1f} g",
        f"RECOMMENDED SUPPLIER: {supplier}     |     MANUFACTURING CAD SOURCE: {src_file}",
    ]
    for idx, txt in enumerate(lines):
        tb.text(0.015, 0.80 - idx * 0.23, txt, fontsize=8.4, family="monospace", color="#0F172A", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=140)
    plt.close(fig)
    return {
        "part_name": part_name,
        "blueprint_png": str(out_png),
        "bbox_mm": [round(lx, 1), round(ly, 1), round(lz, 1)],
        "material": mat,
        "est_mass_g": round(mass_g, 1),
    }


def generate_blueprints(
    embodiment_dir: str | Path,
    selected_parts: list[str] | None = None,
) -> dict[str, Any]:
    """Generate 2D blueprints for key manufactured parts + a combined contact sheet index."""
    spec = load_embodiment(embodiment_dir)
    bp_dir = spec.report_dir / "blueprints"
    bp_dir.mkdir(parents=True, exist_ok=True)

    all_stls = sorted(p for p in spec.mesh_dir.glob("*.stl") if not p.stem.endswith("_full"))
    if selected_parts is not None:
        stls = [p for p in all_stls if p.stem in set(selected_parts)]
    else:
        # Pick the primary hero + structural manufacturing set cleanly (all unique non-mirrored parts)
        stls = [p for p in all_stls if not p.stem.endswith("_left") and not p.stem.endswith("_right")]
        # Always include right-side foot & pauldron hero blueprints
        for extra in ("foot_right_bronze", "foot_right_claws", "shoulder_pauldron_right"):
            ep = spec.mesh_dir / f"{extra}.stl"
            if ep.exists() and ep not in stls:
                stls.append(ep)

    results = []
    for p in stls:
        has_step = (spec.step_dir / f"{p.stem}.step").exists()
        info = render_part_blueprint(p, bp_dir / f"{p.stem}_blueprint.png", spec.robot_id, p.stem, has_step=has_step)
        results.append(info)

    # Build a crisp 3x4 contact sheet index of the top 12 key parts for instant visual inspection
    index_path = bp_dir / "blueprints_index.png"
    key_order = [
        "torso_monocoque_bronze", "torso_spine_7075", "pelvis_bridge_7075", "pelvis_armor_bronze",
        "thigh_spine_7075", "shank_spine_7075", "rs04_drum_y", "ankle_clevis",
        "foot_right_bronze", "knee_guard_bronze", "hand_palm_bronze", "visor_gloss_black",
    ]
    ordered = [r for k in key_order for r in results if r["part_name"] == k]
    if not ordered:
        ordered = results[:12]
    if ordered:
        cols = 3
        rows = (len(ordered) + cols - 1) // cols
        tw, th = 640, 480
        sheet = Image.new("RGB", (cols * tw, rows * th), (244, 246, 248))
        for idx, rec in enumerate(ordered[:12]):
            im = Image.open(rec["blueprint_png"]).resize((tw, th), Image.LANCZOS)
            sheet.paste(im, ((idx % cols) * tw, (idx // cols) * th))
        sheet.save(index_path)

    return {
        "robot_id": spec.robot_id,
        "count": len(results),
        "blueprints_dir": str(bp_dir),
        "index_sheet": str(index_path),
        "parts": results,
    }
