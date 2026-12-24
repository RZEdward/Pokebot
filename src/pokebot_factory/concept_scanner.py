"""
Pokebot Production Factory — Stage 1.5 Universal 2D Concept Anatomy & Material-Zone Scanner

Converts any robot's locked 2D orthographic concept views (`front`, `side`, `rear`) into a
machine-readable, millimeter-calibrated geometric & material contract:
  - `spec/concept_anatomy_spec.json`
  - `renders/concept_material_map.png`

Designed to generalize cleanly across ALL #001..#151 Pokemon archetypes (bipeds, quadrupeds,
spherical/limbless, winged/tailed, asymmetric, pale/white-coated, multi-color, VFX flames):
  1. Border-flood / Alpha foreground matting (never erodes white domes/eyes like Electrode/Seel).
  2. Ground-plane (Z=0) + core-trunk centerline calibrated orthographic grid (`mm/px`).
  3. Specular-aware cylindrical CIE-LCh material segmentation + EDT specular/crevice repair
     (or unsupervised Lab K-Means fallback when no `concept_palette.json` exists).
  4. Dense 5 mm vertical slices, contiguous centerline material-run landmarks (auto-discovering
     torso/waist/pelvis or any robot's vertical material transitions with zero hardcoded body parts!),
     per-zone material distributions, bilateral symmetry scoring, and cross-view Z reconciliation.
"""

from __future__ import annotations

import json
import math
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.cluster.vq import kmeans2
from skimage import color as skcolor
from skimage import filters as skfilters
from skimage import morphology as skmorph


# Calibrated standard orthographic metric canvas (1350 x 1350 px; robot height spans 1200 px)
CANVAS_W = 1350
CANVAS_H = 1350
FLOOR_ROW = 1280
ROBOT_SPAN_PX = 1200
CENTER_COL = CANVAS_W // 2


def z_m_to_row(z_m: float, height_m: float) -> int:
    """Convert physical height Z (meters above floor) to calibrated canvas pixel row."""
    px_per_m = ROBOT_SPAN_PX / max(1e-6, height_m)
    return int(round(FLOOR_ROW - z_m * px_per_m))


def row_to_z_m(row: float, height_m: float) -> float:
    """Convert calibrated canvas pixel row to physical height Z (meters above floor)."""
    px_per_m = ROBOT_SPAN_PX / max(1e-6, height_m)
    return float((FLOOR_ROW - row) / px_per_m)


def y_m_to_col(y_m: float, height_m: float) -> int:
    """Convert lateral Y (meters, +right in image) to calibrated canvas pixel column."""
    px_per_m = ROBOT_SPAN_PX / max(1e-6, height_m)
    return int(round(CENTER_COL + y_m * px_per_m))


def extract_foreground_mask(img: Image.Image, bg_tol: float = 24.0) -> tuple[np.ndarray, np.ndarray]:
    """
    Extract clean RGB array (H, W, 3) and boolean foreground mask (H, W) safely for ANY Pokemon color
    including pure white/pale bodies (Electrode, Seel, Mewtwo, white glowing eyes).
    Uses native RGBA alpha when transparent; otherwise runs border-connected flood-fill from image edges
    matching border background color, then fills enclosed interior holes.
    """
    rgba = np.asarray(img.convert("RGBA"))
    rgb = rgba[:, :, :3].copy()
    alpha = rgba[:, :, 3]
    h, w = alpha.shape

    # 1) Native alpha channel (Blender transparent RGBA renders or matted PNGs)
    border_alpha = np.concatenate([alpha[0, :], alpha[-1, :], alpha[:, 0], alpha[:, -1]])
    if float(np.mean(border_alpha < 245)) > 0.50:
        fg = alpha > 127
        # Composite onto crisp white where bg for consistent downstream ops
        rgb[~fg] = 255
        return rgb, fg

    # 2) Opaque image (e.g. studio concept PNG on white/light-gray backdrop): border flood-fill
    corners = np.vstack([
        rgb[0, :min(16, w)],
        rgb[0, max(0, w - 16):],
        rgb[-1, :min(16, w)],
        rgb[-1, max(0, w - 16):],
    ]).astype(np.float32)
    bg_rgb = np.median(corners, axis=0)
    dist = np.linalg.norm(rgb.astype(np.float32) - bg_rgb[None, None, :], axis=2)
    bg_candidate = dist <= bg_tol

    # Connected component labeling on bg_candidate; keep ONLY components touching the outer border!
    labeled, n_comp = ndimage.label(bg_candidate)
    border_ids = set(np.unique(np.concatenate([
        labeled[0, :], labeled[-1, :], labeled[:, 0], labeled[:, -1]
    ])))
    border_ids.discard(0)
    bg_mask = np.isin(labeled, list(border_ids))
    fg = ~bg_mask
    # Remove tiny 1-2 px border noise speckles and fill enclosed interior white holes (eyes/highlights)
    fg = ndimage.binary_fill_holes(fg)
    fg = skmorph.remove_small_objects(fg, max_size=32)
    rgb[~fg] = 255
    return rgb, fg


def normalize_to_ortho_grid(
    img: Image.Image,
    height_m: float,
    *,
    flip_x: bool = False,
    ground_anchor_trim_pct: float = 0.2,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """
    Register an orthographic image onto the calibrated (1350 x 1350) metric grid:
      - Z = 0 anchored cleanly to the foreground sole plane (bottom-most solid rows)
      - Z = height_m anchored to top crown
      - Horizontal center aligned to CORE-TRUNK median column (rows 20%..65% of height),
        so asymmetric arms/claws/tails do not skew the trunk centerline!
    """
    if flip_x:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    rgb, fg = extract_foreground_mask(img)
    ys, xs = np.where(fg)
    if len(ys) < 50:
        raise ValueError("Foreground mask is empty or too small to register.")

    y0 = int(np.min(ys))
    y1 = int(np.max(ys))
    # Guard against 1-pixel outlier shadow/anti-alias at top/bottom
    if ground_anchor_trim_pct > 0.0:
        row_counts = fg.sum(axis=1)
        valid_rows = np.where(row_counts >= max(3, int(0.015 * (np.max(xs) - np.min(xs) + 1))))[0]
        if len(valid_rows) > 20:
            y0 = int(valid_rows[0])
            y1 = int(valid_rows[-1])

    fg_h = max(1, y1 - y0 + 1)
    scale = ROBOT_SPAN_PX / float(fg_h)

    # Core-trunk horizontal centerline (middle vertical band 18%..62% from top -> immune to limb asymmetry)
    r_lo = y0 + int(0.18 * fg_h)
    r_hi = y0 + int(0.62 * fg_h)
    core_xs = []
    for r in range(r_lo, min(r_hi + 1, fg.shape[0])):
        cols = np.where(fg[r])[0]
        if len(cols) >= 6:
            core_xs.append(0.5 * (cols[0] + cols[-1]))
    x_center_src = float(np.median(core_xs)) if core_xs else 0.5 * (float(np.min(xs)) + float(np.max(xs)))

    # Crop padded bounding box around foreground and resize with Lanczos (RGB) & Nearest (mask)
    x0 = int(np.min(xs))
    x1 = int(np.max(xs))
    crop_rgb = Image.fromarray(rgb[y0 : y1 + 1, x0 : x1 + 1])
    crop_fg = Image.fromarray((fg[y0 : y1 + 1, x0 : x1 + 1].astype(np.uint8)) * 255)
    new_w = max(1, int(round((x1 - x0 + 1) * scale)))
    new_h = ROBOT_SPAN_PX
    rs_rgb = np.asarray(crop_rgb.resize((new_w, new_h), Image.LANCZOS))
    rs_fg = np.asarray(crop_fg.resize((new_w, new_h), Image.NEAREST)) > 127

    x_center_rs = (x_center_src - x0) * scale
    paste_x = int(round(CENTER_COL - x_center_rs))
    paste_y = FLOOR_ROW - new_h  # = 80

    out_rgb = np.full((CANVAS_H, CANVAS_W, 3), 255, dtype=np.uint8)
    out_fg = np.zeros((CANVAS_H, CANVAS_W), dtype=bool)

    # Safe clipped paste
    sx0 = max(0, -paste_x)
    sy0 = max(0, -paste_y)
    dx0 = max(0, paste_x)
    dy0 = max(0, paste_y)
    cw = min(new_w - sx0, CANVAS_W - dx0)
    ch = min(new_h - sy0, CANVAS_H - dy0)
    if cw > 0 and ch > 0:
        out_rgb[dy0 : dy0 + ch, dx0 : dx0 + cw] = rs_rgb[sy0 : sy0 + ch, sx0 : sx0 + cw]
        out_fg[dy0 : dy0 + ch, dx0 : dx0 + cw] = rs_fg[sy0 : sy0 + ch, sx0 : sx0 + cw]

    out_rgb[~out_fg] = 255
    meta = {
        "px_per_m": round(ROBOT_SPAN_PX / max(1e-6, height_m), 4),
        "mm_per_px": round((height_m * 1000.0) / ROBOT_SPAN_PX, 4),
        "floor_row": FLOOR_ROW,
        "top_row": FLOOR_ROW - ROBOT_SPAN_PX,
        "center_col": CENTER_COL,
        "src_bbox": [x0, y0, x1, y1],
        "scale": round(scale, 4),
    }
    return out_rgb, out_fg, meta


def _rgb_to_lch(rgb_u8: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Convert uint8 RGB (..., 3) to cylindrical CIE-LCh (L in [0,100], C >= 0, h in [-pi, pi])."""
    lab = skcolor.rgb2lab(rgb_u8.astype(np.float32) / 255.0)
    L = lab[..., 0]
    a = lab[..., 1]
    b = lab[..., 2]
    C = np.hypot(a, b)
    h = np.arctan2(b, a)
    return L, C, h


def load_or_infer_palette(
    palette_path: Path | None,
    sample_rgb: np.ndarray,
    sample_fg: np.ndarray,
    n_auto_clusters: int = 4,
) -> dict[str, Any]:
    """
    Load robot-declared CIE-LCh material palette (`spec/concept_palette.json`), or automatically
    cluster foreground pixels in CIE-Lab when onboarding a brand-new Pokemon without a palette file!
    """
    if palette_path is not None and palette_path.exists():
        return json.loads(palette_path.read_text(encoding="utf-8"))

    # Unsupervised Lab K-Means fallback for brand-new #001..#151 Pokemon
    fg_pixels = sample_rgb[sample_fg]
    if len(fg_pixels) > 12000:
        idx = np.linspace(0, len(fg_pixels) - 1, 12000, dtype=int)
        fg_pixels = fg_pixels[idx]
    lab = skcolor.rgb2lab(fg_pixels.astype(np.float32) / 255.0).astype(np.float32)
    k = min(n_auto_clusters, max(2, len(fg_pixels) // 500))
    rng = np.random.default_rng(42)
    init_idx = rng.choice(len(lab), size=k, replace=False)
    centroids, labels = kmeans2(lab, lab[init_idx], minit="matrix", iter=20)
    centers_rgb = np.clip(skcolor.lab2rgb(centroids.reshape(1, k, 3)).reshape(k, 3) * 255.0, 0, 255)
    # Sort clusters by pixel prevalence (primary armor = id 1)
    counts = np.bincount(labels, minlength=k)
    order = np.argsort(-counts)
    mats = []
    for new_i, old_i in enumerate(order, start=1):
        c_rgb = [int(round(v)) for v in centers_rgb[old_i]]
        c_lab = centroids[old_i]
        chroma = float(math.hypot(c_lab[1], c_lab[2]))
        w = [0.55, 1.0, 1.8] if chroma > 12.0 else [1.3, 1.0, 0.2]
        mats.append({
            "id": new_i,
            "name": f"material_{new_i}",
            "label": f"Auto Material {new_i}",
            "role": "structural_armor" if new_i == 1 else "structural_joint",
            "ref_rgb": c_rgb,
            "lch_weights": w,
            "matid_rgb": c_rgb,
            "blender_slots": [],
        })
    return {"robot_id": "auto", "materials": mats, "specular_repair": {}, "zones": []}


def segment_materials_lch(
    rgb: np.ndarray,
    fg: np.ndarray,
    palette: dict[str, Any],
    height_m: float,
) -> np.ndarray:
    """
    Classify every foreground pixel into a semantic material ID (0 = bg, 1..K = palette material)
    using specular-aware cylindrical CIE-LCh distances + EDT specular/crevice highlight repair.
    """
    h, w = fg.shape
    mat_map = np.zeros((h, w), dtype=np.int32)
    mats = palette.get("materials", [])
    if not mats or not np.any(fg):
        return mat_map

    L, C, H = _rgb_to_lch(rgb)
    fg_L = L[fg]
    fg_C = C[fg]
    fg_H = H[fg]

    # Compute per-material weighted cylindrical LCh distance on foreground pixels
    n_fg = len(fg_L)
    best_dist = np.full(n_fg, 1e9, dtype=np.float32)
    best_id = np.zeros(n_fg, dtype=np.int32)
    mat_ids = []
    mat_roles = {}

    for m in mats:
        mid = int(m["id"])
        mat_ids.append(mid)
        mat_roles[mid] = m.get("role", "structural_armor")
        ref_arr = np.array(m["ref_rgb"], dtype=np.uint8).reshape(1, 1, 3)
        rL, rC, rH = _rgb_to_lch(ref_arr)
        rL, rC, rH = float(rL[0, 0]), float(rC[0, 0]), float(rH[0, 0])
        wL, wC, wH = [float(x) for x in m.get("lch_weights", [0.8, 1.0, 1.2])]
        dL = fg_L - rL
        dC = fg_C - rC
        dh = np.abs(np.arctan2(np.sin(fg_H - rH), np.cos(fg_H - rH)))  # radians in [0, pi]
        # Scale hue error by geometric-mean chroma so achromatic dark pixels aren't distorted by noisy hue
        c_eff = np.sqrt(np.maximum(0.0, fg_C * max(rC, 2.0)))
        dist = np.sqrt((wL * dL) ** 2 + (wC * dC) ** 2 + (wH * c_eff * dh) ** 2)
        better = dist < best_dist
        best_dist[better] = dist[better]
        best_id[better] = mid

    mat_map[fg] = best_id

    # Specular-highlight & deep-crevice repair (prevents bright metallic sheen on bronze dome from
    # being misclassified as silver/white, while preserving genuine optics/emissive regions!)
    sr = palette.get("specular_repair", {})
    if sr:
        hi_L = float(sr.get("highlight_l_min", 82.0))
        hi_C = float(sr.get("highlight_c_max", 16.0))
        lo_L = float(sr.get("crevice_l_max", 14.0))
        lo_C = float(sr.get("crevice_c_max", 8.0))
        em_band = sr.get("preserve_emissive_in_band_z")

        preserve_optics = np.zeros((h, w), dtype=bool)
        if em_band and len(em_band) == 2:
            r_top = max(0, z_m_to_row(float(em_band[1]), height_m))
            r_bot = min(h, z_m_to_row(float(em_band[0]), height_m))
            preserve_optics[r_top:r_bot, :] = True

        optics_ids = [mid for mid, role in mat_roles.items() if role in ("optics_housing", "optics_emissive")]
        is_optics_px = np.isin(mat_map, optics_ids) & preserve_optics

        # Bright specular streaks on curved colored armor (exclude genuine metal_bright regions & optics)
        metal_ids = [mid for mid, role in mat_roles.items() if role == "structural_metal"]
        armor_ids = [mid for mid, role in mat_roles.items() if role == "structural_armor"]
        # Repair bright specular highlights sitting on colored armor using topological containment:
        # Any metal_bright / emissive_white connected component whose interior boundary touches
        # >= 65% armor_primary and < 10% optics_housing is a glossy specular highlight, NOT a separate part!
        # (Preserves glowing eyes inside visor_black, silver claws/forearms, and Voltorb/Electrode dual domes!)
        if armor_ids:
            bright_ids = set(metal_ids) | {mid for mid, role in mat_roles.items() if role == "optics_emissive"}
            visor_ids = {mid for mid, role in mat_roles.items() if role == "optics_housing"}
            bright_mask = np.isin(mat_map, list(bright_ids))
            armor_mask = np.isin(mat_map, armor_ids)
            visor_mask = np.isin(mat_map, list(visor_ids))
            labeled_b, n_b = ndimage.label(bright_mask)
            slices_b = ndimage.find_objects(labeled_b)
            for comp_i, sl in enumerate(slices_b, start=1):
                if sl is None:
                    continue
                r0 = max(0, sl[0].start - 3)
                r1 = min(h, sl[0].stop + 3)
                c0 = max(0, sl[1].start - 3)
                c1 = min(w, sl[1].stop + 3)
                sub_lab = labeled_b[r0:r1, c0:c1]
                comp = sub_lab == comp_i
                dil = ndimage.binary_dilation(comp, iterations=2) & (~comp) & fg[r0:r1, c0:c1]
                n_border = int(np.sum(dil))
                if n_border == 0:
                    continue
                frac_armor = float(np.sum(dil & armor_mask[r0:r1, c0:c1])) / n_border
                frac_visor = float(np.sum(dil & visor_mask[r0:r1, c0:c1])) / n_border
                mean_c = float(np.mean(C[r0:r1, c0:c1][comp]))
                if (frac_armor >= 0.50 and frac_visor < 0.10) or (frac_armor >= 0.38 and frac_visor < 0.05 and mean_c >= 4.0):
                    mat_map[r0:r1, c0:c1][comp] = armor_ids[0]

            # Repair narrow dark specular crevices (< 8 px wide) embedded strictly inside colored armor
            crevice_cand = fg & (L < lo_L) & (C < lo_C) & (~is_optics_px)
            crevice_narrow = crevice_cand & (~skmorph.opening(crevice_cand, skmorph.disk(4)))
            armor_dil = ndimage.binary_dilation(np.isin(mat_map, armor_ids), iterations=3)
            ambig = crevice_narrow & armor_dil
            confident = fg & (~ambig)
            if np.any(ambig) and np.any(confident):
                _, nearest_idx = ndimage.distance_transform_edt(~confident, return_indices=True)
                mat_map[ambig] = mat_map[nearest_idx[0][ambig], nearest_idx[1][ambig]]

        # Outside the declared optics band, reassign stray optics_housing/optics_emissive pixels to nearest structural material
        stray_optics = fg & np.isin(mat_map, optics_ids) & (~preserve_optics)
        if np.any(stray_optics):
            struct_ok = fg & (~np.isin(mat_map, optics_ids))
            if np.any(struct_ok):
                _, nearest_idx = ndimage.distance_transform_edt(~struct_ok, return_indices=True)
                mat_map[stray_optics] = mat_map[nearest_idx[0][stray_optics], nearest_idx[1][stray_optics]]

    # Light majority-filter cleanup (3x3 median on foreground removes isolated 1px anti-alias specks)
    med = ndimage.median_filter(mat_map, size=3)
    mat_map[fg] = np.where(med[fg] > 0, med[fg], mat_map[fg])
    mat_map[~fg] = 0
    return mat_map


def extract_interior_edges(
    rgb: np.ndarray,
    fg: np.ndarray,
    *,
    edge_threshold: float = 0.085,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Extract thickness-adaptive interior styling edges & smoothed gradient orientation vectors.
    Uses thickness-adaptive erosion (`min(3 px, 0.25 * dist_transform)`) so thin limbs, fingers,
    ears, wings, and claws are NEVER erased!
    Returns (edge_binary_mask, grad_unit_x, grad_unit_y).
    """
    gray = skcolor.rgb2gray(rgb).astype(np.float32)
    # Local contrast normalization (robust to global brightness/exposure shift between concept & Cycles)
    mean_local = ndimage.gaussian_filter(gray, sigma=14.0)
    std_local = np.sqrt(np.maximum(1e-4, ndimage.gaussian_filter((gray - mean_local) ** 2, sigma=14.0)))
    norm_gray = np.clip((gray - mean_local) / np.maximum(std_local, 0.06), -3.0, 3.0)
    norm_gray = (norm_gray + 3.0) / 6.0

    # Thickness-adaptive interior mask (strips exact 2 px outer silhouette rim on thick parts, 1 px on thin parts)
    dist_in = ndimage.distance_transform_edt(fg)
    adaptive_rim = np.minimum(3.0, np.maximum(1.2, 0.25 * dist_in))
    interior = fg & (dist_in >= adaptive_rim)

    # Multi-scale Sobel edge magnitude on normalized gray + mild smoothing for clean styling lines
    sm = ndimage.gaussian_filter(norm_gray, sigma=1.1)
    gx = skfilters.sobel_h(sm)
    gy = skfilters.sobel_v(sm)
    mag = np.hypot(gx, gy)
    edges = interior & (mag >= edge_threshold)
    edges = skmorph.remove_small_objects(edges, max_size=8)

    # Smoothed unit luminance gradients for surface-curvature orientation proxy
    sm_curv = ndimage.gaussian_filter(gray, sigma=3.5)
    cgx = skfilters.sobel_v(sm_curv)  # dI/dx
    cgy = skfilters.sobel_h(sm_curv)  # dI/dy
    cmag = np.hypot(cgx, cgy) + 1e-6
    return edges, (cgx / cmag).astype(np.float32), (cgy / cmag).astype(np.float32)


def extract_view_anatomy(
    rgb: np.ndarray,
    fg: np.ndarray,
    mat_map: np.ndarray,
    palette: dict[str, Any],
    height_m: float,
    view_name: str,
    slice_step_mm: float = 5.0,
) -> dict[str, Any]:
    """
    Extract dense millimeter-calibrated geometry & material transition landmarks from a single
    registered orthographic view. Completely Pokemon-agnostic (no hardcoded Hitmonlee anatomy names!).
    """
    id_to_name = {int(m["id"]): m["name"] for m in palette.get("materials", [])}
    id_to_role = {int(m["id"]): m.get("role", "structural_armor") for m in palette.get("materials", [])}
    non_struct_ids = {mid for mid, role in id_to_role.items() if role == "vfx_non_structural"}
    struct_fg = fg & (~np.isin(mat_map, list(non_struct_ids)))

    # 1) Bilateral symmetry score (crucial for asymmetric Pokemon like Kingler #099!)
    fg_mirror = np.fliplr(struct_fg)
    inter = int(np.sum(struct_fg & fg_mirror))
    union = int(np.sum(struct_fg | fg_mirror))
    sym_score = round(inter / max(1, union), 4)

    # 2) Dense vertical scan (every slice_step_mm from Z=0 to Z=height_m)
    px_per_m = ROBOT_SPAN_PX / max(1e-6, height_m)
    slices: list[dict[str, Any]] = []
    center_band_half_px = max(4, int(round(0.015 * px_per_m)))  # ±15 mm centerline strip

    n_slices = int(round((height_m * 1000.0) / slice_step_mm)) + 1
    for i in range(n_slices):
        z_mm = round(i * slice_step_mm, 1)
        z_m = z_mm / 1000.0
        row = z_m_to_row(z_m, height_m)
        if not (0 <= row < CANVAS_H):
            continue
        cols = np.where(struct_fg[row])[0]
        if len(cols) == 0:
            continue
        left_m = round((CENTER_COL - int(cols[0])) / px_per_m, 4)
        right_m = round((int(cols[-1]) - CENTER_COL) / px_per_m, 4)
        total_w_m = round((int(cols[-1]) - int(cols[0]) + 1) / px_per_m, 4)

        # Centerline dominant material ID (handles gap between legs cleanly -> 0 if hollow between legs!)
        c_strip = mat_map[row, max(0, CENTER_COL - center_band_half_px) : min(CANVAS_W, CENTER_COL + center_band_half_px + 1)]
        c_nz = c_strip[c_strip > 0]
        center_mat = int(np.bincount(c_nz).argmax()) if len(c_nz) >= max(2, len(c_strip) // 3) else 0

        # Central contiguous trunk width (contiguous foreground run containing CENTER_COL)
        trunk_w_m = 0.0
        if center_mat > 0 and struct_fg[row, CENTER_COL]:
            l_c = CENTER_COL
            while l_c > 0 and struct_fg[row, l_c - 1]:
                l_c -= 1
            r_c = CENTER_COL
            while r_c < CANVAS_W - 1 and struct_fg[row, r_c + 1]:
                r_c += 1
            trunk_w_m = round((r_c - l_c + 1) / px_per_m, 4)

        # Per-material pixel span (meters) at this Z slice
        mat_widths_m = {}
        row_mats = mat_map[row, cols]
        for mid, mname in id_to_name.items():
            cnt = int(np.sum(row_mats == mid))
            if cnt > 0:
                mat_widths_m[mname] = round(cnt / px_per_m, 4)

        slices.append({
            "z_mm": z_mm,
            "left_m": left_m,
            "right_m": right_m,
            "total_w_m": total_w_m,
            "trunk_w_m": trunk_w_m,
            "center_mat_id": center_mat,
            "center_mat": id_to_name.get(center_mat, "empty"),
            "mat_widths_m": mat_widths_m,
        })

    # 3) Contiguous centerline vertical material runs (auto-discovers torso/waist/pelvis transitions!)
    runs: list[dict[str, Any]] = []
    cur_mat = None
    run_slices: list[dict[str, Any]] = []
    for sl in slices:
        mname = sl["center_mat"]
        if mname != cur_mat:
            if cur_mat is not None and cur_mat != "empty" and len(run_slices) >= 2:
                z_bot = run_slices[0]["z_mm"]
                z_top = run_slices[-1]["z_mm"]
                runs.append({
                    "material": cur_mat,
                    "z_bot_mm": z_bot,
                    "z_top_mm": z_top,
                    "height_mm": round(z_top - z_bot, 1),
                    "max_trunk_w_mm": round(max(s["trunk_w_m"] for s in run_slices) * 1000.0, 1),
                    "min_trunk_w_mm": round(min(s["trunk_w_m"] for s in run_slices) * 1000.0, 1),
                    "trunk_profile_mm": [[s["z_mm"], round(s["trunk_w_m"] * 1000.0, 1)] for s in run_slices],
                })
            cur_mat = mname
            run_slices = [sl]
        else:
            run_slices.append(sl)
    if cur_mat is not None and cur_mat != "empty" and len(run_slices) >= 2:
        z_bot = run_slices[0]["z_mm"]
        z_top = run_slices[-1]["z_mm"]
        runs.append({
            "material": cur_mat,
            "z_bot_mm": z_bot,
            "z_top_mm": z_top,
            "height_mm": round(z_top - z_bot, 1),
            "max_trunk_w_mm": round(max(s["trunk_w_m"] for s in run_slices) * 1000.0, 1),
            "min_trunk_w_mm": round(min(s["trunk_w_m"] for s in run_slices) * 1000.0, 1),
            "trunk_profile_mm": [[s["z_mm"], round(s["trunk_w_m"] * 1000.0, 1)] for s in run_slices],
        })

    # 4) Per-zone material distribution & width stats
    zone_stats: dict[str, Any] = {}
    for zcfg in palette.get("zones", []):
        if view_name not in zcfg.get("views", ["front"]):
            continue
        zid = zcfg["zone_id"]
        z0, z1 = zcfg["z_band_m"]
        y0, y1 = zcfg["y_band_m"]
        r0 = max(0, z_m_to_row(z1, height_m))
        r1 = min(CANVAS_H, z_m_to_row(z0, height_m))
        c0 = max(0, y_m_to_col(y0, height_m))
        c1 = min(CANVAS_W, y_m_to_col(y1, height_m))
        sub_fg = struct_fg[r0:r1, c0:c1]
        sub_mat = mat_map[r0:r1, c0:c1]
        n_px = int(np.sum(sub_fg))
        ratios = {}
        if n_px > 0:
            for mid, mname in id_to_name.items():
                ratios[mname] = round(int(np.sum(sub_mat == mid)) / n_px, 4)
        # Measure horizontal width within ROI
        cols_in = np.where(np.any(sub_fg, axis=0))[0]
        roi_w_mm = round(((int(cols_in[-1]) - int(cols_in[0]) + 1) / px_per_m) * 1000.0, 1) if len(cols_in) else 0.0
        zone_stats[zid] = {
            "roi_px": [c0, r0, c1, r1],
            "fg_pixels": n_px,
            "width_mm": roi_w_mm,
            "material_ratios": ratios,
        }

    return {
        "view": view_name,
        "bilateral_symmetry_score": sym_score,
        "centerline_material_runs": runs,
        "zone_stats": zone_stats,
        "slices_5mm": slices,
    }


def _colorize_material_map(mat_map: np.ndarray, palette: dict[str, Any]) -> np.ndarray:
    """Render semantic material ID map to crisp human-readable RGB image."""
    out = np.full((mat_map.shape[0], mat_map.shape[1], 3), 245, dtype=np.uint8)
    for m in palette.get("materials", []):
        mid = int(m["id"])
        col = m.get("matid_rgb", m["ref_rgb"])
        out[mat_map == mid] = np.array(col, dtype=np.uint8)
    return out


def scan_concept_pack(embodiment_dir: str | Path, height_m: float | None = None) -> dict[str, Any]:
    """
    Stage 1.5 Entrypoint: Scan locked orthographic concept views (`front`, `side`, `rear`)
    into `spec/concept_anatomy_spec.json` + `renders/concept_material_map.png`.
    """
    emb = Path(embodiment_dir).resolve()
    spec_dir = emb / "spec"
    concept_dir = emb / "concept"
    render_dir = emb / "renders"
    render_dir.mkdir(parents=True, exist_ok=True)
    spec_dir.mkdir(parents=True, exist_ok=True)

    # Read robot height from embodiment spec if omitted
    if height_m is None:
        emb_json = spec_dir / "embodiment.json"
        if emb_json.exists():
            height_m = float(json.loads(emb_json.read_text(encoding="utf-8")).get("height_m", 1.35))
        else:
            height_m = 1.35

    front_p = concept_dir / "front_apose_locked.png"
    side_p = concept_dir / "views" / "left_profile.png"
    rear_p = concept_dir / "views" / "rear.png"
    palette_p = spec_dir / "concept_palette.json"

    if not front_p.exists():
        raise FileNotFoundError(f"Missing locked front concept image: {front_p}")

    front_rgb, front_fg, front_meta = normalize_to_ortho_grid(Image.open(front_p), height_m)
    palette = load_or_infer_palette(palette_p, front_rgb, front_fg)

    views_out: dict[str, Any] = {}
    debug_panels: list[tuple[str, np.ndarray, np.ndarray, list[dict[str, Any]]]] = []

    view_sources = [("front", front_p, front_rgb, front_fg, front_meta)]
    for vname, vp in (("side", side_p), ("rear", rear_p)):
        if vp.exists():
            v_rgb, v_fg, v_meta = normalize_to_ortho_grid(Image.open(vp), height_m)
            view_sources.append((vname, vp, v_rgb, v_fg, v_meta))

    for vname, vp, v_rgb, v_fg, v_meta in view_sources:
        mat_map = segment_materials_lch(v_rgb, v_fg, palette, height_m)
        anat = extract_view_anatomy(v_rgb, v_fg, mat_map, palette, height_m, vname)
        anat["registration"] = v_meta
        anat["source_path"] = str(vp)
        views_out[vname] = anat
        debug_panels.append((vname, v_rgb, _colorize_material_map(mat_map, palette), anat["centerline_material_runs"]))

    # Stage 1.5 Cross-View Z-Reconciliation (Front = Z-Master; compare Rear centerline runs,
    # skip Side centerline where hanging arms occlude trunk centerline!)
    cross_view_notes: list[dict[str, Any]] = []
    f_runs = views_out["front"]["centerline_material_runs"]
    for vname in ("rear",):
        if vname not in views_out:
            continue
        v_runs = views_out[vname]["centerline_material_runs"]
        # Compare matching primary armor runs closest in mid-Z
        for fr in f_runs:
            f_mid = 0.5 * (fr["z_bot_mm"] + fr["z_top_mm"])
            cands = [vr for vr in v_runs if vr["material"] == fr["material"]]
            if not cands:
                continue
            best = min(cands, key=lambda vr: abs(0.5 * (vr["z_bot_mm"] + vr["z_top_mm"]) - f_mid))
            dz_bot = round(best["z_bot_mm"] - fr["z_bot_mm"], 1)
            dz_top = round(best["z_top_mm"] - fr["z_top_mm"], 1)
            if abs(dz_bot) > 6.0 or abs(dz_top) > 6.0:
                cross_view_notes.append({
                    "view": vname,
                    "material": fr["material"],
                    "front_z_mm": [fr["z_bot_mm"], fr["z_top_mm"]],
                    "other_z_mm": [best["z_bot_mm"], best["z_top_mm"]],
                    "delta_bot_mm": dz_bot,
                    "delta_top_mm": dz_top,
                    "severity": "warn" if max(abs(dz_bot), abs(dz_top)) <= 22.0 else "concept_mismatch",
                })

    # Render crisp human-readable Material Segmentation & Z-Landmark Verification Sheet
    tw, th = 540, 540
    n_v = len(debug_panels)
    sheet = Image.new("RGB", (2 * tw + 36, n_v * (th + 40) + 56), (18, 22, 30))
    dr = ImageDraw.Draw(sheet)
    dr.text((18, 16), f"STAGE 1.5 CONCEPT ANATOMY & MATERIAL SCANNER | H = {height_m:.2f} m | {len(palette.get('materials', []))} Materials", fill=(235, 190, 140))
    for idx, (vname, v_rgb, v_col, runs) in enumerate(debug_panels):
        y_off = 52 + idx * (th + 40)
        dr.text((18, y_off), f"{vname.upper()} VIEW — Locked Concept vs. LCh Material Segmentation + Exact Millimeter Z-Runs", fill=(210, 220, 232))
        p_left = Image.fromarray(v_rgb).resize((tw, th), Image.LANCZOS)
        p_right = Image.fromarray(v_col).resize((tw, th), Image.NEAREST)
        dr_r = ImageDraw.Draw(p_right)
        for run in runs:
            for z_mm, tag in ((run["z_bot_mm"], "bot"), (run["z_top_mm"], "top")):
                r_px = int(round(z_m_to_row(z_mm / 1000.0, height_m) * (th / CANVAS_H)))
                dr_r.line([(0, r_px), (tw, r_px)], fill=(230, 50, 50), width=1)
                if tag == "top":
                    dr_r.text((8, max(2, r_px - 13)), f"{run['material']} {run['z_bot_mm']:.0f}-{run['z_top_mm']:.0f}mm (H={run['height_mm']:.0f}mm)", fill=(20, 20, 20))
        sheet.paste(p_left, (14, y_off + 24))
        sheet.paste(p_right, (tw + 22, y_off + 24))
    map_out = render_dir / "concept_material_map.png"
    sheet.save(map_out)

    spec_out = {
        "robot_id": palette.get("robot_id", emb.name),
        "schema_version": "2.0",
        "height_m": height_m,
        "material_map_png": str(map_out),
        "palette": palette,
        "bilateral_symmetry_front": views_out["front"]["bilateral_symmetry_score"],
        "cross_view_z_reconciliation": cross_view_notes,
        "views": views_out,
    }
    out_json = spec_dir / "concept_anatomy_spec.json"
    out_json.write_text(json.dumps(spec_out, indent=2), encoding="utf-8")
    return spec_out
