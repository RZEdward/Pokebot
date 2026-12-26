"""
Pokebot Production Factory — Fast 5-Second Single-Part Front & Side Concept Overlay Tool (`part_overlay.py`)

Eliminates slow 20-minute blind full-body rebuild loops! Given ANY `build123d` Part(s) positioned in
robot world coordinates, rasterizes their exact orthographic Front (Y-Z) and Side (X-Z) silhouettes
directly onto calibrated crops of `front_apose_locked.png` and `turnaround_4view_locked.png` in ~2 seconds,
reporting exact Part IoU and saving a crisp 3-panel diagnostic PNG (Concept | 50/50 Overlay | Red/Green Diff).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import trimesh
from PIL import Image, ImageDraw

from pokebot.factory.concept.concept_scanner import (
    CANVAS_H,
    CANVAS_W,
    CENTER_COL,
    FLOOR_ROW,
    ROBOT_SPAN_PX,
    normalize_to_ortho_grid,
    y_m_to_col,
    z_m_to_row,
)


def _rasterize_meshes_ortho(
    meshes: list[trimesh.Trimesh],
    view: str,
    height_m: float = 1.35,
    x_center_m: float = 0.0,
) -> np.ndarray:
    """
    Fast, exact orthographic silhouette rasterizer of 3D world-space meshes onto the canonical
    1350x1350 grid (`view='front'` projects Y->col, Z->row; `view='side'` projects X->col, Z->row).
    """
    mask = np.zeros((CANVAS_H, CANVAS_W), dtype=bool)
    px_per_m = ROBOT_SPAN_PX / float(height_m)

    for m in meshes:
        if len(m.faces) == 0:
            continue
        verts = np.asarray(m.vertices, dtype=np.float64)
        faces = np.asarray(m.faces, dtype=np.int32)
        if view == "front":
            # Front view looking from +X toward -X: robot +Y (left) maps to right side of image (`CENTER_COL + y*px`)
            # Wait: in front_apose_locked.png, +Y and -Y are symmetric; convention: col = CENTER_COL + y * px_per_m
            u = CENTER_COL + verts[:, 1] * px_per_m
        elif view == "side":
            # Side profile in turnaround_4view_locked Panel 2 faces LEFT (-col = +X)!
            u = CENTER_COL - (verts[:, 0] - x_center_m) * px_per_m
        else:
            raise ValueError(f"Unsupported view '{view}'")
        v = FLOOR_ROW - verts[:, 2] * px_per_m

        # Rasterize every projected triangle using PIL ImageDraw (fast, exact C polygon fill!)
        pil_m = Image.new("L", (CANVAS_W, CANVAS_H), 0)
        dr = ImageDraw.Draw(pil_m)
        uv = np.stack([u, v], axis=-1)
        for tri in uv[faces]:
            pts = [(float(tri[0, 0]), float(tri[0, 1])),
                   (float(tri[1, 0]), float(tri[1, 1])),
                   (float(tri[2, 0]), float(tri[2, 1]))]
            dr.polygon(pts, fill=255)
        mask |= (np.asarray(pil_m) > 127)
    return mask


def render_part_concept_overlay(
    embodiment_dir: str | Path,
    world_meshes: list[tuple[trimesh.Trimesh, tuple[int, int, int]]],
    *,
    view: str = "front",
    z_band_m: tuple[float, float] = (0.0, 0.20),
    u_band_m: tuple[float, float] = (-0.35, 0.35),
    out_png: str | Path,
    title: str = "Part Overlay",
    height_m: float = 1.35,
) -> dict[str, Any]:
    """
    Overlay 3D world-space CAD meshes directly on top of the locked 2D Front or Side concept crop
    and compute exact local Silhouette IoU in ~2 seconds!
    """
    emb = Path(embodiment_dir).resolve()
    if view == "front":
        c_img = Image.open(emb / "concept" / "front_apose_locked.png").convert("RGB")
        c_rgb, c_fg, _ = normalize_to_ortho_grid(c_img, height_m)
        x_ctr_m = 0.0
    elif view == "side":
        t4 = Image.open(emb / "concept" / "turnaround_4view_locked.png").convert("RGB")
        tw, th = t4.size
        side_crop = t4.crop((int(tw * 0.25), 0, int(tw * 0.50), th))
        c_rgb, c_fg, _ = normalize_to_ortho_grid(side_crop, height_m)
        # Align X=0 to the concept side ankle/leg vertical centerline at Z=0.22 m
        r_ref = z_m_to_row(0.22, height_m)
        xs = np.where(c_fg[r_ref])[0]
        ank_col = 0.5 * (xs[0] + xs[-1]) if len(xs) else CENTER_COL
        # Shift concept horizontally so ankle centerline sits right at CENTER_COL
        shift_px = int(round(CENTER_COL - ank_col))
        c_rgb = np.roll(c_rgb, shift_px, axis=1)
        c_fg = np.roll(c_fg, shift_px, axis=1)
        x_ctr_m = 0.0
    else:
        raise ValueError(f"Unsupported view '{view}'")

    # Rasterize combined CAD mask + colored CAD preview
    cad_mask = np.zeros((CANVAS_H, CANVAS_W), dtype=bool)
    cad_rgb = np.full((CANVAS_H, CANVAS_W, 3), 255, dtype=np.uint8)
    for m, col_rgb in world_meshes:
        mm = _rasterize_meshes_ortho([m], view=view, height_m=height_m, x_center_m=x_ctr_m)
        cad_mask |= mm
        cad_rgb[mm] = col_rgb

    # Crop ROI
    r0 = max(0, z_m_to_row(z_band_m[1], height_m))
    r1 = min(CANVAS_H, z_m_to_row(z_band_m[0], height_m))
    px_per_m = ROBOT_SPAN_PX / float(height_m)
    if view == "front":
        c0 = max(0, int(round(CENTER_COL + u_band_m[0] * px_per_m)))
        c1 = min(CANVAS_W, int(round(CENTER_COL + u_band_m[1] * px_per_m)))
    else:
        # In side view facing left, u_band_m=(x_min, x_max) maps to [CENTER_COL - x_max*px .. CENTER_COL - x_min*px]
        c0 = max(0, int(round(CENTER_COL - u_band_m[1] * px_per_m)))
        c1 = min(CANVAS_W, int(round(CENTER_COL - u_band_m[0] * px_per_m)))

    sub_c = c_rgb[r0:r1, c0:c1]
    sub_cfg = c_fg[r0:r1, c0:c1]
    sub_rfg = cad_mask[r0:r1, c0:c1]
    sub_r = cad_rgb[r0:r1, c0:c1]

    inter = int(np.sum(sub_cfg & sub_rfg))
    union = int(np.sum(sub_cfg | sub_rfg))
    iou = round(inter / max(1, union), 4)

    # Panel 2: 50/50 blend (concept + cyan/red CAD tint)
    blend = (0.55 * sub_c.astype(np.float32) + 0.45 * sub_r.astype(np.float32)).astype(np.uint8)
    # Panel 3: crisp silhouette diff (GREEN=Match, ORANGE=Missing Concept, PURPLE=Extra CAD)
    diff = np.full_like(sub_c, 245)
    diff[sub_cfg & sub_rfg] = (46, 168, 92)
    diff[sub_cfg & (~sub_rfg)] = (235, 138, 32)
    diff[sub_rfg & (~sub_cfg)] = (195, 60, 210)

    # Stitch crisp 3-panel strip
    tile_h = 360
    sh, sw = sub_c.shape[:2]
    tile_w = max(180, int(round(sw * tile_h / max(1, sh))))
    pad, hdr = 12, 42
    canvas = Image.new("RGB", (3 * tile_w + 4 * pad, tile_h + hdr + 2 * pad), (16, 20, 28))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad, 10), f"{title} ({view.upper()})  |  Local Sil IoU = {iou:.3f}  |  GREEN=Match  ORANGE=Missing Concept  PURPLE=Extra CAD", fill=(235, 192, 142))
    for i, arr in enumerate((sub_c, blend, diff)):
        im = Image.fromarray(arr).resize((tile_w, tile_h), Image.LANCZOS if i < 2 else Image.NEAREST)
        canvas.paste(im, (pad + i * (tile_w + pad), hdr + pad))

    out_p = Path(out_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_p)
    return {"view": view, "iou": iou, "out_png": str(out_p)}
