"""
Pokebot Production Factory — Stage 2.5 Multi-Signal Perceptual Visual Diff Gate & 3D Zone Locks

Replaces blind silhouette-only IoU with 4 lighting-robust, human-aligned verification signals
comparing any robot's locked 2D orthographic concept (`spec/concept_anatomy_spec.json`) against
ground-truth Blender RGBA Ortho passes (`MatID`, `World-Normal`, `Matte-Clay`) + Cycles renders:

  1. Material-Class IoU & Mismatch % (3D Ground-Truth MatID vs 2D LCh Segmentation)
     -> Immediately catches exposed waist gaps, short pelvis armor, skeletal dark-gapped fingers!
  2. World-Normal Geometric Crease Detector + Matte-Clay Interior Edge Precision/Recall/Chamfer
     -> Catches missing styling features (BLUE: lost torso cheek bevels) AND unwanted false 3D
        creases (RED: vertical Polyline ridge down the knees), with ZERO Cycles specular noise!
  3. Surface-Curvature Gradient Orientation Cosine (`curvature_cos`, Concept vs Matte-Clay)
     -> Catches flat-vs-curved dome curvature mismatches!
  4. Pixel-Exact Vertical Material-Run Landmarks + Deviation Ledger (`spec/concept_deviations.json`)
     + Deterministic 3D Spatial-ROI `p99` Chamfer Regression Locks (`spec/zone_locks.json`)!

Outputs:
  - `reports/visual_diff_gate.json`
  - `renders/diff_sheets/zone_<id>_diff.png` (high-res 4-panel per-zone diagnostic strips)
  - `renders/concept_vs_3d_diff_sheet.png`   (full-body Front diagnostic sheet)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import color as skcolor
from skimage import morphology as skmorph

from pokebot.factory.concept.concept_scanner import (
    CANVAS_H,
    CANVAS_W,
    CENTER_COL,
    FLOOR_ROW,
    ROBOT_SPAN_PX,
    extract_interior_edges,
    extract_view_anatomy,
    load_or_infer_palette,
    normalize_to_ortho_grid,
    segment_materials_lch,
    y_m_to_col,
    z_m_to_row,
)


def decode_matid_rgba(img: Image.Image, palette: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    """Decode a 1-sample unlit Blender RGBA Material-ID image into exact (mat_id_map, fg_mask)."""
    rgba = np.asarray(img.convert("RGBA"))
    if rgba.shape[:2] != (CANVAS_H, CANVAS_W):
        img = img.resize((CANVAS_W, CANVAS_H), Image.NEAREST)
        rgba = np.asarray(img.convert("RGBA"))
    rgb = rgba[:, :, :3].astype(np.float32)
    fg = rgba[:, :, 3] > 127
    mat_map = np.zeros((CANVAS_H, CANVAS_W), dtype=np.int32)
    mats = palette.get("materials", [])
    if not mats or not np.any(fg):
        return mat_map, fg

    fg_rgb = rgb[fg]
    # Auto-detect whether Blender rendered Raw (linear 1:1) or Standard (sRGB-encoded) MatID colors
    def _lin_to_srgb255(c255: np.ndarray) -> np.ndarray:
        x = np.clip(c255 / 255.0, 0.0, 1.0)
        y = np.where(x <= 0.0031308, 12.92 * x, 1.055 * (x ** (1.0 / 2.4)) - 0.055)
        return y * 255.0

    refs_raw = [np.array(m.get("matid_rgb", m["ref_rgb"]), dtype=np.float32) for m in mats]
    refs_srgb = [_lin_to_srgb255(r) for r in refs_raw]
    mids = [int(m["id"]) for m in mats]

    def _assign(refs: list[np.ndarray]) -> tuple[np.ndarray, float]:
        best_d = np.full(len(fg_rgb), 1e9, dtype=np.float32)
        best_id = np.zeros(len(fg_rgb), dtype=np.int32)
        for mid, ref in zip(mids, refs):
            d = np.linalg.norm(fg_rgb - ref[None, :], axis=1)
            better = d < best_d
            best_d[better] = d[better]
            best_id[better] = mid
        return best_id, float(np.median(best_d))

    id_raw, med_raw = _assign(refs_raw)
    id_srgb, med_srgb = _assign(refs_srgb)
    mat_map[fg] = id_raw if med_raw <= med_srgb else id_srgb
    return mat_map, fg


def detect_normal_creases(
    normal_img: Image.Image,
    fg_mask: np.ndarray,
    *,
    angle_thresh_deg: float = 20.0,
) -> np.ndarray:
    """
    Detect true 3D geometric sharp creases/ridges directly from Blender's Raw World-Normal pass
    (`arccos(n_a · n_b) > angle_thresh_deg`). 100% immune to Cycles metallic specular reflections!
    """
    rgba = np.asarray(normal_img.convert("RGBA"))
    if rgba.shape[:2] != (CANVAS_H, CANVAS_W):
        normal_img = normal_img.resize((CANVAS_W, CANVAS_H), Image.NEAREST)
        rgba = np.asarray(normal_img.convert("RGBA"))
    n = (rgba[:, :, :3].astype(np.float32) / 255.0) * 2.0 - 1.0
    norm = np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
    n = n / norm

    # Thickness-adaptive interior mask so outer silhouette rim is excluded
    dist_in = ndimage.distance_transform_edt(fg_mask)
    adaptive_rim = np.minimum(3.0, np.maximum(1.5, 0.25 * dist_in))
    interior = fg_mask & (dist_in >= adaptive_rim)

    # Compare normal across 2-px horizontal & vertical steps
    cos_x = np.ones((CANVAS_H, CANVAS_W), dtype=np.float32)
    cos_y = np.ones((CANVAS_H, CANVAS_W), dtype=np.float32)
    cos_x[:, 1:-1] = np.clip(np.sum(n[:, :-2] * n[:, 2:], axis=2), -1.0, 1.0)
    cos_y[1:-1, :] = np.clip(np.sum(n[:-2, :] * n[2:, :], axis=2), -1.0, 1.0)
    ang_deg = np.degrees(np.arccos(np.minimum(cos_x, cos_y)))
    creases = interior & (ang_deg >= angle_thresh_deg)
    creases = skmorph.remove_small_objects(creases, max_size=6)
    return creases


def _align_roi_translation(
    fg_ref: np.ndarray,
    fg_cur: np.ndarray,
    max_shift_px: int,
    step_px: int = 2,
) -> tuple[int, int]:
    """Find bounded 2D integer shift (dy, dx) of fg_cur maximizing IoU with fg_ref."""
    if max_shift_px <= 0 or not np.any(fg_ref) or not np.any(fg_cur):
        return (0, 0)
    best_iou = -1.0
    best_shift = (0, 0)
    h, w = fg_ref.shape
    for dy in range(-max_shift_px, max_shift_px + 1, step_px):
        for dx in range(-max_shift_px, max_shift_px + 1, step_px):
            shifted = ndimage.shift(fg_cur, shift=(dy, dx), order=0, mode="constant", cval=False)
            inter = int(np.sum(fg_ref & shifted))
            union = int(np.sum(fg_ref | shifted))
            iou = inter / max(1, union)
            if iou > best_iou:
                best_iou = iou
                best_shift = (dy, dx)
    # Fine ±1 px refinement
    by, bx = best_shift
    for dy in range(max(-max_shift_px, by - 1), min(max_shift_px, by + 1) + 1):
        for dx in range(max(-max_shift_px, bx - 1), min(max_shift_px, bx + 1) + 1):
            shifted = ndimage.shift(fg_cur, shift=(dy, dx), order=0, mode="constant", cval=False)
            inter = int(np.sum(fg_ref & shifted))
            union = int(np.sum(fg_ref | shifted))
            iou = inter / max(1, union)
            if iou > best_iou:
                best_iou = iou
                best_shift = (dy, dx)
    return best_shift


def _shift_arr(arr: np.ndarray, dy: int, dx: int, cval: Any = 0) -> np.ndarray:
    if dy == 0 and dx == 0:
        return arr
    if arr.ndim == 3:
        out = np.empty_like(arr)
        for ch in range(arr.shape[2]):
            out[:, :, ch] = ndimage.shift(arr[:, :, ch], shift=(dy, dx), order=0, mode="constant", cval=cval)
        return out
    return ndimage.shift(arr, shift=(dy, dx), order=0, mode="constant", cval=cval)


def evaluate_zone_pair(
    c_rgb: np.ndarray,
    c_fg: np.ndarray,
    c_mat: np.ndarray,
    c_edge: np.ndarray,
    c_gx: np.ndarray,
    c_gy: np.ndarray,
    r_rgb: np.ndarray,
    r_fg: np.ndarray,
    r_mat: np.ndarray,
    r_edge: np.ndarray,
    r_crease: np.ndarray,
    r_gx: np.ndarray,
    r_gy: np.ndarray,
    *,
    mm_per_px: float,
    alignment_mode: str = "rigid_trunk",
    edge_mode: str = "full",
    edge_tol_px: int = 3,
) -> tuple[dict[str, Any], np.ndarray, np.ndarray]:
    """
    Evaluate one cropped ROI zone across all 4 perceptual signals and synthesize:
      - `mat_diff_vis` (RGB): Dark Green = matching material, RED = wrong material, Orange = silhouette diff
      - `edge_diff_vis` (RGB): Green = matching edge, BLUE = missing concept line, RED = unwanted false 3D crease/edge
    """
    max_shift = 2 if alignment_mode == "rigid_trunk" else int(round(25.0 / max(0.5, mm_per_px)))
    dy, dx = _align_roi_translation(c_fg, r_fg, max_shift_px=max_shift, step_px=3 if max_shift > 4 else 1)
    drift_mm = round(math.hypot(dy, dx) * mm_per_px, 1)

    r_fg_s = _shift_arr(r_fg, dy, dx, cval=False)
    r_mat_s = _shift_arr(r_mat, dy, dx, cval=0)
    r_edge_s = _shift_arr(r_edge, dy, dx, cval=False)
    r_crease_s = _shift_arr(r_crease, dy, dx, cval=False)
    r_gx_s = _shift_arr(r_gx, dy, dx, cval=0.0)
    r_gy_s = _shift_arr(r_gy, dy, dx, cval=0.0)

    # 1) Silhouette IoU & Material-Class IoU
    sil_inter = int(np.sum(c_fg & r_fg_s))
    sil_union = int(np.sum(c_fg | r_fg_s))
    sil_iou = round(sil_inter / max(1, sil_union), 4)

    overlap = c_fg & r_fg_s
    mat_agree = overlap & (c_mat == r_mat_s)
    mat_wrong = overlap & (c_mat != r_mat_s)
    mat_accuracy = round(int(np.sum(mat_agree)) / max(1, int(np.sum(overlap))), 4)
    mat_mismatch_pct = round(100.0 * int(np.sum(mat_wrong)) / max(1, int(np.sum(overlap))), 2)

    # Per-class IoU weighted by concept pixel share (catches minority-class collapse like pelvis or eyes!)
    per_class_iou: dict[int, float] = {}
    weighted_iou_num = 0.0
    weighted_iou_den = 0.0
    for mid in sorted(set(np.unique(c_mat[c_fg])).union(set(np.unique(r_mat_s[r_fg_s])))):
        mid = int(mid)
        if mid == 0:
            continue
        cm = c_mat == mid
        rm = r_mat_s == mid
        c_cnt = int(np.sum(cm))
        inter_m = int(np.sum(cm & rm))
        union_m = int(np.sum(cm | rm))
        if union_m < 15:
            continue
        ciou = inter_m / union_m
        per_class_iou[mid] = round(ciou, 4)
        w = max(c_cnt, int(np.sum(rm)))
        weighted_iou_num += ciou * w
        weighted_iou_den += w
    mat_iou = round(weighted_iou_num / max(1.0, weighted_iou_den), 4)

    # 2) Interior Styling-Edge Recall / Precision / Chamfer + True Normal-Crease False-Positive Rate
    # Union MatID class boundaries into 3D edges so coplanar optics/emissive features (e.g. OLED U-eyes
    # seated flush on a curved visor, invisible on white Matte-Clay) score cleanly in edge_recall!
    mat_bnd = np.zeros_like(r_edge_s)
    mat_bnd[:-1, :] |= (r_mat_s[:-1, :] != r_mat_s[1:, :]) & r_fg_s[:-1, :] & r_fg_s[1:, :]
    mat_bnd[:, :-1] |= (r_mat_s[:, :-1] != r_mat_s[:, 1:]) & r_fg_s[:, :-1] & r_fg_s[:, 1:]
    r_comb_edge = r_edge_s | r_crease_s | mat_bnd
    c_dil = ndimage.binary_dilation(c_edge, iterations=edge_tol_px)
    r_dil = ndimage.binary_dilation(r_comb_edge, iterations=edge_tol_px)

    n_c_edge = int(np.sum(c_edge))
    n_r_edge = int(np.sum(r_comb_edge))
    edge_recall = round(int(np.sum(c_edge & r_dil)) / max(1, n_c_edge), 4) if n_c_edge > 0 else 1.0
    edge_precision = round(int(np.sum(r_comb_edge & c_dil)) / max(1, n_r_edge), 4) if n_r_edge > 0 else 1.0
    edge_f1 = round(2.0 * edge_recall * edge_precision / max(1e-6, edge_recall + edge_precision), 4)

    # False sharp 3D geometric creases on smooth armor shells (exclude corrugated joint_dark bellows
    # from both numerator & denominator so bellows ribs never dilute or inflate armor crease %)
    armor_surface = r_fg_s & (r_mat_s != 2)
    denom_surf = armor_surface if np.any(armor_surface) else r_fg_s
    false_creases = r_crease_s & denom_surf & (~c_dil)
    false_crease_pct = round(100.0 * int(np.sum(false_creases)) / max(1, int(np.sum(denom_surf))), 3)

    # Bidirectional Edge Chamfer & p95 Hausdorff (mm) — catches thin-protrusion shifts!
    chamfer_mm = 0.0
    hausdorff_p95_mm = 0.0
    if n_c_edge > 5 and n_r_edge > 5:
        dt_r = ndimage.distance_transform_edt(~r_comb_edge)
        dt_c = ndimage.distance_transform_edt(~c_edge)
        d_c2r = dt_r[c_edge] * mm_per_px
        d_r2c = dt_c[r_comb_edge] * mm_per_px
        chamfer_mm = round(float(0.5 * (np.mean(d_c2r) + np.mean(d_r2c))), 2)
        hausdorff_p95_mm = round(float(max(np.percentile(d_c2r, 95), np.percentile(d_r2c, 95))), 2)

    # 3) Surface-Curvature Gradient Orientation Cosine (Concept vs Matte-Clay inside overlap)
    cos_map = c_gx * r_gx_s + c_gy * r_gy_s
    curvature_cos = round(float(np.mean(cos_map[overlap])), 4) if np.any(overlap) else 0.0

    # Synthesize crisp diagnostic visualizations
    h, w = c_fg.shape
    mat_vis = np.full((h, w, 3), 240, dtype=np.uint8)
    mat_vis[mat_agree] = (44, 150, 88)     # Green = matching material
    mat_vis[c_fg & (~r_fg_s)] = (235, 165, 40)  # Amber = missing 3D silhouette (concept present)
    mat_vis[r_fg_s & (~c_fg)] = (190, 95, 220)  # Purple = extra 3D silhouette overhang
    mat_vis[mat_wrong] = (230, 42, 42)     # BRIGHT RED = wrong material class!

    edge_vis = np.full((h, w, 3), 245, dtype=np.uint8)
    edge_vis[overlap] = (224, 228, 234)
    matched_e = (c_edge & r_dil) | (r_comb_edge & c_dil)
    missing_e = c_edge & (~r_dil)
    false_e = (r_comb_edge & (~c_dil)) | false_creases
    edge_vis[ndimage.binary_dilation(matched_e, iterations=1)] = (40, 168, 86)  # Green = matched styling line
    edge_vis[ndimage.binary_dilation(missing_e, iterations=1)] = (35, 105, 235) # BLUE = missing concept bevel/seam
    edge_vis[ndimage.binary_dilation(false_e, iterations=1)] = (235, 38, 38)    # RED = unwanted false 3D crease/edge

    metrics = {
        "alignment_mode": alignment_mode,
        "edge_mode": edge_mode,
        "local_shift_px": [int(dy), int(dx)],
        "global_placement_drift_mm": drift_mm,
        "silhouette_iou": sil_iou,
        "material_iou": mat_iou,
        "material_accuracy": mat_accuracy,
        "material_mismatch_pct": mat_mismatch_pct,
        "per_class_iou": per_class_iou,
        "edge_recall": edge_recall,
        "edge_precision": edge_precision,
        "edge_f1": edge_f1,
        "false_crease_pct": false_crease_pct,
        "edge_chamfer_mm": chamfer_mm,
        "edge_hausdorff_p95_mm": hausdorff_p95_mm,
        "curvature_cos": curvature_cos,
    }
    return metrics, mat_vis, edge_vis


def _render_4panel_strip(
    title: str,
    subtitle: str,
    p_concept: np.ndarray,
    p_3d: np.ndarray,
    p_mat: np.ndarray,
    p_edge: np.ndarray,
    out_path: Path,
    tile_h: int = 380,
) -> None:
    """Save a crisp high-res 4-panel per-zone visual diagnostic strip."""
    h, w = p_concept.shape[:2]
    scale = tile_h / max(1, h)
    tile_w = max(160, min(520, int(round(w * scale))))
    pad = 12
    hdr = 54
    sub_hdr = 22
    canvas = Image.new("RGB", (4 * tile_w + 5 * pad, tile_h + hdr + sub_hdr + pad), (18, 22, 30))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad, 10), title, fill=(235, 188, 138))
    dr.text((pad, 30), subtitle, fill=(205, 218, 234))

    labels = [
        "1. Locked 2D Concept",
        "2. Compiled 3D Render",
        "3. Material Diff (RED=Wrong Mat)",
        "4. Edge/Crease (BLUE=Missing, RED=False)",
    ]
    for i, (lbl, arr) in enumerate(zip(labels, (p_concept, p_3d, p_mat, p_edge))):
        x0 = pad + i * (tile_w + pad)
        dr.text((x0 + 2, hdr + 2), lbl, fill=(190, 202, 218))
        im = Image.fromarray(arr).resize((tile_w, tile_h), Image.LANCZOS if i < 2 else Image.NEAREST)
        canvas.paste(im, (x0, hdr + sub_hdr))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def run_visual_diff_gate(embodiment_dir: str | Path) -> dict[str, Any]:
    """
    Stage 2.5 Entrypoint: Compare locked 2D Concept against Blender Ground-Truth Ortho Passes
    (MatID + World-Normal + Matte-Clay) + Cycles beauty render across full body & all declared zones.
    Writes `reports/visual_diff_gate.json`, per-zone 4-panel diff PNGs, and `renders/concept_vs_3d_diff_sheet.png`.
    """
    emb = Path(embodiment_dir).resolve()
    spec_dir = emb / "spec"
    render_dir = emb / "renders"
    ortho_dir = render_dir / "ortho_passes"
    diff_dir = render_dir / "diff_sheets"
    diff_dir.mkdir(parents=True, exist_ok=True)

    anat_p = spec_dir / "concept_anatomy_spec.json"
    if not anat_p.exists():
        from pokebot.factory.concept.concept_scanner import scan_concept_pack
        anat_spec = scan_concept_pack(emb)
    else:
        anat_spec = json.loads(anat_p.read_text(encoding="utf-8"))

    height_m = float(anat_spec.get("height_m", 1.35))
    mm_per_px = (height_m * 1000.0) / ROBOT_SPAN_PX
    palette = anat_spec["palette"]

    # Load Front concept & calibrated Blender Ground-Truth Front passes
    c_front_p = emb / "concept" / "front_apose_locked.png"
    r_matid_p = ortho_dir / "ortho_front_matid.png"
    r_norm_p = ortho_dir / "ortho_front_normal.png"
    r_clay_p = ortho_dir / "ortho_front_clay.png"
    r_beauty_p = render_dir / "s1_front.png"

    for req in (c_front_p, r_matid_p, r_norm_p, r_clay_p):
        if not req.exists():
            raise FileNotFoundError(f"Missing required visual diff input: {req}")

    c_rgb, c_fg, _ = normalize_to_ortho_grid(Image.open(c_front_p), height_m)
    c_mat = segment_materials_lch(c_rgb, c_fg, palette, height_m)
    c_edge, c_gx, c_gy = extract_interior_edges(c_rgb, c_fg)

    r_mat, r_fg = decode_matid_rgba(Image.open(r_matid_p), palette)
    r_crease = detect_normal_creases(Image.open(r_norm_p), r_fg, angle_thresh_deg=20.0)
    r_clay_rgba = np.asarray(Image.open(r_clay_p).convert("RGBA").resize((CANVAS_W, CANVAS_H), Image.LANCZOS))
    r_clay_rgb = r_clay_rgba[:, :, :3].copy()
    r_clay_rgb[~r_fg] = 255
    r_edge, r_gx, r_gy = extract_interior_edges(r_clay_rgb, r_fg, edge_threshold=0.075)

    # Register Cycles beauty render (for Panel 2 visual display only — metrics use MatID/Normal/Clay!)
    if r_beauty_p.exists():
        r_disp_rgb, _, _ = normalize_to_ortho_grid(Image.open(r_beauty_p), height_m)
    else:
        r_disp_rgb = r_clay_rgb

    # 1) Compare Centerline Vertical Material-Run Landmarks (Concept Front vs 3D Ground-Truth MatID Front!)
    c_anat = extract_view_anatomy(c_rgb, c_fg, c_mat, palette, height_m, "front")
    r_anat = extract_view_anatomy(r_clay_rgb, r_fg, r_mat, palette, height_m, "front")

    landmark_diffs: list[dict[str, Any]] = []
    for cr in c_anat["centerline_material_runs"]:
        c_mid = 0.5 * (cr["z_bot_mm"] + cr["z_top_mm"])
        cands = [rr for rr in r_anat["centerline_material_runs"] if rr["material"] == cr["material"]]
        if not cands:
            landmark_diffs.append({
                "material": cr["material"],
                "concept_z_mm": [cr["z_bot_mm"], cr["z_top_mm"]],
                "cad_z_mm": None,
                "height_err_mm": -cr["height_mm"],
                "passed": False,
            })
            continue
        best = min(cands, key=lambda rr: abs(0.5 * (rr["z_bot_mm"] + rr["z_top_mm"]) - c_mid))
        dz_bot = round(best["z_bot_mm"] - cr["z_bot_mm"], 1)
        dz_top = round(best["z_top_mm"] - cr["z_top_mm"], 1)
        dh = round(best["height_mm"] - cr["height_mm"], 1)
        ok = abs(dz_bot) <= 12.0 and abs(dz_top) <= 12.0 and abs(dh) <= 14.0
        landmark_diffs.append({
            "material": cr["material"],
            "concept_z_mm": [cr["z_bot_mm"], cr["z_top_mm"]],
            "cad_z_mm": [best["z_bot_mm"], best["z_top_mm"]],
            "concept_h_mm": cr["height_mm"],
            "cad_h_mm": best["height_mm"],
            "delta_bot_mm": dz_bot,
            "delta_top_mm": dz_top,
            "height_err_mm": dh,
            "passed": ok,
        })

    # 1b) Trunk Flank Smoothness (d2y/dz2 kink detector) & Waist-to-Torso Width Parity Check!
    # Catches subtle 3-4 mm armpit-to-hip flank steps & pinched narrow waists that global IoU misses!
    flank_check = _check_trunk_flank_and_waist(c_fg, r_fg, c_mat, r_mat, height_m)

    # 2) Full-Body Front Evaluation + 4-Panel Diagnostic Sheet
    full_m, full_mat_vis, full_edge_vis = evaluate_zone_pair(
        c_rgb, c_fg, c_mat, c_edge, c_gx, c_gy,
        r_disp_rgb, r_fg, r_mat, r_edge, r_crease, r_gx, r_gy,
        mm_per_px=mm_per_px, alignment_mode="rigid_trunk", edge_mode="full", edge_tol_px=4,
    )
    # Crop tight around robot body for full-body poster readability
    ys_f, xs_f = np.where(c_fg | r_fg)
    fy0, fy1 = max(0, int(np.min(ys_f)) - 20), min(CANVAS_H, int(np.max(ys_f)) + 20)
    fx0, fx1 = max(0, int(np.min(xs_f)) - 20), min(CANVAS_W, int(np.max(xs_f)) + 20)
    full_sheet_p = render_dir / "concept_vs_3d_diff_sheet.png"
    _render_4panel_strip(
        f"STAGE 2.5 VISUAL DIFF GATE (FRONT) | Sil IoU={full_m['silhouette_iou']:.3f} | Mat IoU={full_m['material_iou']:.3f} | Mat Mismatch={full_m['material_mismatch_pct']:.1f}%",
        f"Edge Recall={full_m['edge_recall']:.3f} | Edge Prec={full_m['edge_precision']:.3f} | False 3D Creases={full_m['false_crease_pct']:.2f}% | Chamfer={full_m['edge_chamfer_mm']:.1f} mm | CurvCos={full_m['curvature_cos']:.3f}",
        c_rgb[fy0:fy1, fx0:fx1],
        r_disp_rgb[fy0:fy1, fx0:fx1],
        full_mat_vis[fy0:fy1, fx0:fx1],
        full_edge_vis[fy0:fy1, fx0:fx1],
        full_sheet_p,
        tile_h=680,
    )

    # 3) Per-Zone High-Res Diagnostic Evaluation
    zone_results: list[dict[str, Any]] = []
    failing_zones: list[str] = []
    for zcfg in palette.get("zones", []):
        if "front" not in zcfg.get("views", ["front"]):
            continue
        zid = zcfg["zone_id"]
        z0, z1 = zcfg["z_band_m"]
        y0, y1 = zcfg["y_band_m"]
        r0 = max(0, z_m_to_row(z1, height_m) - 10)
        r1 = min(CANVAS_H, z_m_to_row(z0, height_m) + 10)
        c0 = max(0, y_m_to_col(y0, height_m) - 10)
        c1 = min(CANVAS_W, y_m_to_col(y1, height_m) + 10)

        zm, z_mat_vis, z_edge_vis = evaluate_zone_pair(
            c_rgb[r0:r1, c0:c1], c_fg[r0:r1, c0:c1], c_mat[r0:r1, c0:c1],
            c_edge[r0:r1, c0:c1], c_gx[r0:r1, c0:c1], c_gy[r0:r1, c0:c1],
            r_disp_rgb[r0:r1, c0:c1], r_fg[r0:r1, c0:c1], r_mat[r0:r1, c0:c1],
            r_edge[r0:r1, c0:c1], r_crease[r0:r1, c0:c1], r_gx[r0:r1, c0:c1], r_gy[r0:r1, c0:c1],
            mm_per_px=mm_per_px,
            alignment_mode=zcfg.get("alignment_mode", "rigid_trunk"),
            edge_mode=zcfg.get("edge_mode", "full"),
            edge_tol_px=3,
        )

        # Zone pass thresholds calibrated to real human perception
        reasons: list[str] = []
        min_mat_iou = 0.72 if zcfg.get("perspective_floor_zone") else 0.76
        if zm["material_iou"] < min_mat_iou:
            reasons.append(f"material_iou={zm['material_iou']:.3f} < {min_mat_iou}")
        if zm["material_mismatch_pct"] > 18.0:
            reasons.append(f"material_mismatch={zm['material_mismatch_pct']:.1f}% > 18%")
        if zcfg.get("edge_mode", "full") == "full":
            if zm["false_crease_pct"] > 2.2:
                reasons.append(f"false_3d_creases={zm['false_crease_pct']:.2f}% > 2.2%")
            if zm["edge_recall"] < 0.45:
                reasons.append(f"missing_concept_edges (recall={zm['edge_recall']:.3f} < 0.45)")
        if zcfg.get("alignment_mode") == "articulated" and zm["global_placement_drift_mm"] > 24.0:
            reasons.append(f"global_drift={zm['global_placement_drift_mm']:.1f} mm > 24 mm")

        z_passed = len(reasons) == 0
        if not z_passed:
            failing_zones.append(zid)

        z_png = diff_dir / f"zone_{zid}_diff.png"
        _render_4panel_strip(
            f"ZONE: {zcfg['label']} ({zid})  |  {'PASS' if z_passed else 'FAIL'}",
            f"MatIoU={zm['material_iou']:.3f} | Mismatch={zm['material_mismatch_pct']:.1f}% | EdgeRec={zm['edge_recall']:.3f} | FalseCrease={zm['false_crease_pct']:.2f}% | Drift={zm['global_placement_drift_mm']:.1f}mm | Curv={zm['curvature_cos']:.3f}",
            c_rgb[r0:r1, c0:c1],
            r_disp_rgb[r0:r1, c0:c1],
            z_mat_vis,
            z_edge_vis,
            z_png,
            tile_h=340,
        )
        zone_results.append({
            "zone_id": zid,
            "label": zcfg["label"],
            "passed": z_passed,
            "failure_reasons": reasons,
            "diff_png": str(z_png),
            **zm,
        })

    landmarks_passed = all(ld["passed"] for ld in landmark_diffs)
    flank_passed = bool(flank_check["passed"])
    overall_passed = bool(len(failing_zones) == 0 and landmarks_passed and flank_passed)
    report = {
        "robot_id": anat_spec.get("robot_id", emb.name),
        "passed": overall_passed,
        "failing_zones": failing_zones,
        "landmarks_passed": landmarks_passed,
        "flank_and_waist_check": flank_check,
        "full_body_front": full_m,
        "centerline_landmark_diffs": landmark_diffs,
        "zones": zone_results,
        "full_diff_sheet_png": str(full_sheet_p),
    }
    out_p = emb / "reports" / "visual_diff_gate.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


# ---------------------------------------------------------------------------
# Deterministic 3D Spatial-ROI `p99` Chamfer Regression Locks (`zone_locks.json`)
# ---------------------------------------------------------------------------

def _sample_stl_in_bbox(stl_path: Path, bbox_min: list[float], bbox_max: list[float], n_pts: int = 1200) -> np.ndarray:
    mesh = trimesh.load(stl_path, force="mesh")
    pts, face_idx = trimesh.sample.sample_surface(mesh, max(n_pts * 5, 10000), seed=42)
    bmin = np.array(bbox_min, dtype=np.float64)
    bmax = np.array(bbox_max, dtype=np.float64)
    in_roi = np.all((pts >= bmin) & (pts <= bmax), axis=1)
    # Keep exterior-facing surface points (immune to internal DFM hollowing/wall-thinning!)
    if len(mesh.face_normals) > 0:
        ctr = np.array([0.0, 0.0, 0.5 * (bmin[2] + bmax[2])], dtype=np.float64)
        radial = pts - ctr
        outward = np.sum(mesh.face_normals[face_idx] * radial, axis=1) > 0.0
        if int(np.sum(in_roi & outward)) >= 40:
            in_roi = in_roi & outward
    sel = pts[in_roi]
    if len(sel) > n_pts:
        idx = np.linspace(0, len(sel) - 1, n_pts, dtype=int)
        sel = sel[idx]
    return sel.astype(np.float32)


def save_zone_locks(
    embodiment_dir: str | Path,
    lock_specs: list[dict[str, Any]],
) -> Path:
    """
    Freeze deterministic 3D Spatial-ROI exterior point clouds for approved zones so subsequent edits
    to other zones or internal DFM pocketing can NEVER silently regress a locked exterior surface!
    """
    emb = Path(embodiment_dir).resolve()
    mesh_dir = emb / "build" / "meshes"
    ref_dir = emb / "spec" / "zone_locks_ref"
    ref_dir.mkdir(parents=True, exist_ok=True)

    entries = []
    for ls in lock_specs:
        lid = ls["lock_id"]
        stl_p = mesh_dir / ls["stl"]
        pts = _sample_stl_in_bbox(stl_p, ls["bbox_min_m"], ls["bbox_max_m"])
        npz_rel = f"spec/zone_locks_ref/{lid}.npz"
        np.savez_compressed(emb / npz_rel, points=pts)
        entries.append({
            "lock_id": lid,
            "stl": ls["stl"],
            "bbox_min_m": ls["bbox_min_m"],
            "bbox_max_m": ls["bbox_max_m"],
            "max_p99_mm": float(ls.get("max_p99_mm", 0.40)),
            "point_count": int(len(pts)),
            "ref_npz": npz_rel,
        })
    lock_json = emb / "spec" / "zone_locks.json"
    lock_json.write_text(json.dumps({"robot_id": emb.name, "locks": entries}, indent=2), encoding="utf-8")
    return lock_json


def verify_zone_locks(embodiment_dir: str | Path) -> dict[str, Any]:
    """Verify every locked 3D Spatial-ROI has exact point-to-surface p99 drift <= max_p99_mm (0.40 mm)."""
    emb = Path(embodiment_dir).resolve()
    lock_json = emb / "spec" / "zone_locks.json"
    if not lock_json.exists():
        return {"passed": True, "checked": 0, "results": [], "failures": []}
    cfg = json.loads(lock_json.read_text(encoding="utf-8"))
    mesh_dir = emb / "build" / "meshes"
    results = []
    failures = []
    for entry in cfg.get("locks", []):
        lid = entry["lock_id"]
        ref_pts = np.load(emb / entry["ref_npz"])["points"]
        cur_mesh = trimesh.load(mesh_dir / entry["stl"], force="mesh")
        if len(ref_pts) == 0 or len(cur_mesh.faces) == 0:
            p99_mm = 999.0
        else:
            # Exact continuous point-to-triangle-surface distance (0.000 mm on untouched surface regardless of mesh tessellation!)
            _, dists, _ = trimesh.proximity.closest_point(cur_mesh, ref_pts)
            p99_mm = round(float(np.percentile(dists, 99)) * 1000.0, 3)
        lim = float(entry.get("max_p99_mm", 0.40))
        ok = p99_mm <= lim
        if not ok:
            failures.append(f"LOCKED ZONE REGRESSION '{lid}': p99 drift = {p99_mm} mm > {lim} mm")
        results.append({"lock_id": lid, "stl": entry["stl"], "p99_drift_mm": p99_mm, "max_p99_mm": lim, "passed": ok})
    return {"passed": len(failures) == 0, "checked": len(results), "results": results, "failures": failures}


def _trunk_flank_edges_mm(fg: np.ndarray, height_m: float, z_vals_m: list[float]) -> tuple[np.ndarray, np.ndarray]:
    """Measure LEFT and RIGHT contiguous central trunk outer edges (in mm from centerline) separately."""
    mm_per_px = (height_m * 1000.0) / float(ROBOT_SPAN_PX)
    left_mm, right_mm = [], []
    for zm in z_vals_m:
        r = max(0, min(CANVAS_H - 1, z_m_to_row(zm, height_m)))
        row = fg[r]
        if not row[CENTER_COL]:
            left_mm.append(float("nan"))
            right_mm.append(float("nan"))
            continue
        c_l = CENTER_COL
        while c_l > 0 and row[c_l - 1]:
            c_l -= 1
        c_r = CENTER_COL
        while c_r < CANVAS_W - 1 and row[c_r + 1]:
            c_r += 1
        left_mm.append((CENTER_COL - c_l) * mm_per_px)
        right_mm.append((c_r - CENTER_COL) * mm_per_px)
    return np.array(left_mm, dtype=np.float64), np.array(right_mm, dtype=np.float64)


def _check_trunk_flank_and_waist(
    c_fg: np.ndarray,
    r_fg: np.ndarray,
    c_mat: np.ndarray,
    r_mat: np.ndarray,
    height_m: float,
) -> dict[str, Any]:
    """
    Height-relative 1D silhouette flank discontinuity detector (checks LEFT & RIGHT flanks separately
    so asymmetry cannot hide) + waist-bellows vs lower-torso width parity check across #001..#151.
    Gracefully marks `not_applicable` on split-center morphologies (e.g. Magneton/Dugtrio).
    """
    kink_tol_mm = max(1.5, round(height_m * 1000.0 * 0.0026, 2))   # 0.26% H (~3.5 mm at 1.35 m)
    width_tol_mm = max(6.0, round(height_m * 1000.0 * 0.0120, 1))  # 1.20% H (~16.2 mm at 1.35 m)

    zs_flank = [height_m * frac for frac in np.linspace(0.655, 0.735, 13)]
    # Scan armor_primary only along lower-to-mid torso flank (below armpit/shoulder collar!)
    c_armor = c_fg & (c_mat == 1)
    r_armor = r_fg & (r_mat == 1)
    c_l, c_r = _trunk_flank_edges_mm(c_armor if np.any(c_armor) else c_fg, height_m, zs_flank)
    r_l, r_r = _trunk_flank_edges_mm(r_armor if np.any(r_armor) else r_fg, height_m, zs_flank)
    valid = np.isfinite(c_l) & np.isfinite(r_l) & np.isfinite(c_r) & np.isfinite(r_r)
    if int(np.sum(valid)) < 5:
        return {
            "passed": True,
            "status": "not_applicable_split_center",
            "failures": [],
        }

    concept_kink_mm = round(float(max(np.max(np.abs(np.diff(c_l[valid], n=2))), np.max(np.abs(np.diff(c_r[valid], n=2))))), 2)
    cad_kink_mm = round(float(max(np.max(np.abs(np.diff(r_l[valid], n=2))), np.max(np.abs(np.diff(r_r[valid], n=2))))), 2)

    zs_waist = [height_m * frac for frac in (0.595, 0.605, 0.615, 0.625)]
    zs_tbot = [height_m * frac for frac in (0.645, 0.655, 0.665)]
    c_wl, c_wr = _trunk_flank_edges_mm(c_fg, height_m, zs_waist)
    r_wl, r_wr = _trunk_flank_edges_mm(r_fg, height_m, zs_waist)
    c_tl, c_tr = _trunk_flank_edges_mm(c_fg, height_m, zs_tbot)
    r_tl, r_tr = _trunk_flank_edges_mm(r_fg, height_m, zs_tbot)

    c_waist_w = round(float(np.nanmedian(c_wl + c_wr)), 1)
    r_waist_w = round(float(np.nanmedian(r_wl + r_wr)), 1)
    c_tbot_w = round(float(np.nanmedian(c_tl + c_tr)), 1)
    r_tbot_w = round(float(np.nanmedian(r_tl + r_tr)), 1)

    failures: list[str] = []
    if cad_kink_mm > concept_kink_mm + kink_tol_mm:
        failures.append(f"torso_flank_kink={cad_kink_mm}mm > concept({concept_kink_mm}mm)+{kink_tol_mm}mm")
    if np.isfinite(c_waist_w) and np.isfinite(r_waist_w) and abs(r_waist_w - c_waist_w) > width_tol_mm:
        failures.append(f"waist_width_err={r_waist_w - c_waist_w:+.1f}mm (cad={r_waist_w} vs concept={c_waist_w}, tol={width_tol_mm}mm)")
    if np.isfinite(c_tbot_w) and np.isfinite(r_tbot_w) and abs(r_tbot_w - c_tbot_w) > width_tol_mm:
        failures.append(f"torso_bottom_width_err={r_tbot_w - c_tbot_w:+.1f}mm (cad={r_tbot_w} vs concept={c_tbot_w}, tol={width_tol_mm}mm)")

    return {
        "passed": len(failures) == 0,
        "status": "checked",
        "kink_tol_mm": kink_tol_mm,
        "width_tol_mm": width_tol_mm,
        "concept_flank_kink_mm": concept_kink_mm,
        "cad_flank_kink_mm": cad_kink_mm,
        "concept_waist_width_mm": c_waist_w,
        "cad_waist_width_mm": r_waist_w,
        "concept_torso_bottom_width_mm": c_tbot_w,
        "cad_torso_bottom_width_mm": r_tbot_w,
        "failures": failures,
    }
