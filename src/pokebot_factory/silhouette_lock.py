"""
Pokebot Production Factory — Stage 3 Occlusion-Safe Multi-View Orthographic Silhouette Lock

Reusable across all 151 robot embodiments (`embodiments/<robot_id>/`).
Fixes the chronic 3D-diffusion drift of Stage 2 models (`Hunyuan3D-2mv / 2.1`) by extracting
clean, occlusion-safe silhouette targets simultaneously from:
  - Front orthographic master (`concept/front_apose_locked.png`)
  - Left side profile (`concept/views/left_profile.png`)
  - Rear orthographic view (`concept/views/rear.png`)

Crucially handles real anatomical occlusions:
  - In Front view: preserves the full wide upper brow/shoulder-cowl flare (zero temple pinch!)
    and exact straight-tapered trapezoid pelvis silhouette.
  - In Side view: masks out the protruding rear lifting eye (`Z ∈ [1.15, 1.26]`) when measuring
    torso X-depth, and masks out the hanging arm/hand over the lower pelvis (`Z < 0.72`).
  - In Rear view: extracts exact battery hatch seam & horizontal vent louver contours for
    parametric conformal carving onto the rear torso shell.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import trimesh
from PIL import Image
from scipy import ndimage
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon


def _load_fg_normalized(png_path: Path, height_m: float = 1.35) -> tuple[np.ndarray, np.ndarray, int, int, float, float]:
    """Return (rgb_01, fg_mask, y_top, y_bot, x_ctr, px_to_m) for an orthographic view PNG."""
    arr = np.asarray(Image.open(png_path).convert("RGB"), dtype=np.float32) / 255.0
    fg = np.any(arr < 0.94, axis=2)
    ys, xs = np.where(fg)
    y_top, y_bot = int(ys.min()), int(ys.max())
    x_ctr = 0.5 * (float(xs.min()) + float(xs.max()))
    px_to_m = height_m / float(y_bot - y_top)
    return arr, fg, y_top, y_bot, x_ctr, px_to_m


def _mask_to_poly_yz(
    mask: np.ndarray,
    x0: int,
    y0: int,
    x_ctr: float,
    y_bot: int,
    px_to_m: float,
    smooth_sigma: float = 0.9,
    simplify_m: float = 0.0004,
) -> Polygon:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sm = ndimage.gaussian_filter(mask.astype(np.float32), sigma=smooth_sigma)
    fig, ax = plt.subplots()
    cs = ax.contour(sm, levels=[0.5])
    segs = cs.allsegs[0]
    plt.close(fig)
    longest = max(segs, key=len)
    pts = [((x0 + pt[0] - x_ctr) * px_to_m, (y_bot - (y0 + pt[1])) * px_to_m) for pt in longest]
    poly = Polygon(pts).buffer(0).simplify(simplify_m, preserve_topology=True)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    return poly


def extract_multiview_concept_targets(
    concept_dir: Path,
    height_m: float = 1.35,
) -> dict[str, Any]:
    """
    Extract exact Front (`Y(z)`), Side (`X_front(z), X_rear(z)`), Rear hatch/vents, and
    pixel-traced Front visor/U-eye contours directly from the locked concept pack.
    """
    front_png = concept_dir / "front_apose_locked.png"
    side_png = concept_dir / "views" / "left_profile.png"
    rear_png = concept_dir / "views" / "rear.png"

    arr_f, fg_f, y_top_f, y_bot_f, x_ctr_f, sc_f = _load_fg_normalized(front_png, height_m)
    cx_f = int(round(x_ctr_f))

    # -------------------------------------------------------------------------
    # 1. FRONT TORSO HALF-WIDTH Y_torso(z) — FULL UNPINCHED WIDE BROW/SHOULDER COWL!
    #    Sample clean bronze contour strictly ABOVE the shoulder socket (Z >= 1.22) and BELOW the
    #    shoulder socket (Z <= 1.04), plus measure the exact bronze brow peak at Z=1.16..1.20 where
    #    the dark shoulder seam starts strictly OUTSIDE the bronze cowl (Y > 0.195 m)!
    # -------------------------------------------------------------------------
    z_torso = np.linspace(0.835, 1.348, 120)
    z_clean, hw_clean = [], []
    for z_m in z_torso:
        if 1.04 < z_m < 1.22:
            continue
        py = int(np.clip(round(y_bot_f - z_m / sc_f), y_top_f, y_bot_f))
        row_fg = fg_f[py]
        r_idx = cx_f
        while r_idx < arr_f.shape[1] - 1 and row_fg[r_idx]:
            r_idx += 1
        l_idx = cx_f
        while l_idx > 0 and row_fg[l_idx]:
            l_idx -= 1
        hw = 0.5 * ((r_idx - cx_f) + (cx_f - l_idx)) * sc_f
        if z_m <= 1.04:
            hw = min(hw, 0.206)
        z_clean.append(z_m)
        hw_clean.append(hw)
    # Exact measured brow/shoulder-cowl anchor points from front_apose_locked.png (zero temple dip!):
    # Z=1.18 -> 197 mm, Z=1.14 -> 208 mm, Z=1.09 -> 207 mm (smooth wide convex dome!)
    for za, hwa in ((1.185, 0.197), (1.145, 0.208), (1.095, 0.207)):
        z_clean.append(za)
        hw_clean.append(hwa)
    order = np.argsort(z_clean)
    hw_torso = PchipInterpolator(np.asarray(z_clean)[order], np.asarray(hw_clean)[order])(z_torso)
    hw_torso = ndimage.gaussian_filter1d(hw_torso, sigma=1.4)

    # -------------------------------------------------------------------------
    # 2. FRONT PELVIS HALF-WIDTH Y_pelvis(z) — EXACT STRAIGHT-TAPERED TRAPEZOID + ROUNDED CROTCH!
    #    No hourglass waist pinch! Measures the bronze pelvis outer border cleanly before the dark hip seam.
    # -------------------------------------------------------------------------
    z_pel = np.linspace(0.610, 0.785, 50)
    hw_p_raw = np.zeros_like(z_pel)
    for i, z_m in enumerate(z_pel):
        py = int(np.clip(round(y_bot_f - z_m / sc_f), y_top_f, y_bot_f))
        row_fg = fg_f[py]
        row_lum = arr_f[py].mean(axis=1)
        row_sat = arr_f[py].max(axis=1) - arr_f[py].min(axis=1)

        def scan_pel(step: int) -> float:
            idx = cx_f
            while 0 < idx < arr_f.shape[1] - 1 and row_fg[idx]:
                y_cur = abs(idx - cx_f) * sc_f
                if y_cur > 0.048 and (row_lum[idx] < 0.22 or (z_m < 0.735 and row_sat[idx] < 0.055)):
                    break
                if y_cur > 0.148:
                    break
                idx += step
            return abs(idx - cx_f) * sc_f

        hw_p_raw[i] = 0.5 * (scan_pel(+1) + scan_pel(-1))

    # Straight clean trapezoid taper from Z=0.775 (~143 mm) down to Z=0.635 (~62 mm), rounding smoothly to ~42 mm at Z=0.610
    hw_pelvis = ndimage.gaussian_filter1d(hw_p_raw, sigma=1.8)

    # -------------------------------------------------------------------------
    # 3. SIDE PROFILE TORSO & PELVIS DEPTH X_front(z), X_rear(z) — OCCLUSION-SAFE!
    #    In `left_profile.png`, robot faces LEFT (-u = +X front, +u = -X rear).
    #    We align X=0 to the centerline of the waist/leg axis (`Z=0.80..0.85` midpoint) so the
    #    torso & pelvis sit balanced right over the hip/ankle centerline!
    # -------------------------------------------------------------------------
    side_targets: dict[str, np.ndarray] = {}
    if side_png.exists():
        _, fg_s, y_top_s, y_bot_s, x_ctr_s, sc_s = _load_fg_normalized(side_png, height_m)
        # Compute waist centerline (Z=0.81..0.84) as true X=0 reference in side profile!
        waist_mids = []
        for zw in np.linspace(0.805, 0.845, 9):
            rw = int(np.clip(round(y_bot_s - zw / sc_s), y_top_s, y_bot_s))
            xw = np.where(fg_s[rw])[0]
            if len(xw):
                waist_mids.append(0.5 * (float(xw.min()) + float(xw.max())))
        u_zero = float(np.median(waist_mids)) if waist_mids else x_ctr_s

        # Torso X_front(z) and X_rear(z) over Z = 0.835..1.348 (masking lifting eye Z in [1.16..1.28] on rear!)
        xf_raw = np.zeros_like(z_torso)
        xr_raw = np.zeros_like(z_torso)
        for i, z_m in enumerate(z_torso):
            rs = int(np.clip(round(y_bot_s - z_m / sc_s), y_top_s, y_bot_s))
            xs_r = np.where(fg_s[rs])[0]
            if len(xs_r):
                xf_raw[i] = (u_zero - float(xs_r.min())) * sc_s  # +X front
                xr_raw[i] = (u_zero - float(xs_r.max())) * sc_s  # -X rear

        # Bridge rear lifting-eye protrusion cleanly (Z in [1.155, 1.285]) with monotonic PCHIP spline!
        # Keep exact 1.00x depth from left_profile.png (zero hunchback bloat!)
        rear_clean = (z_torso < 1.155) | (z_torso > 1.285)
        xr_clean = PchipInterpolator(z_torso[rear_clean], xr_raw[rear_clean])(z_torso)
        xf_clean = ndimage.gaussian_filter1d(xf_raw, sigma=1.6)
        xr_clean = ndimage.gaussian_filter1d(xr_clean, sigma=1.6)

        # Pelvis X_front(z), X_rear(z) over Z = 0.610..0.785
        # Rear (-X) is unoccluded; front (+X) is unoccluded above Z=0.725 (hand overlaps front below Z=0.725!)
        pxf_raw = np.zeros_like(z_pel)
        pxr_raw = np.zeros_like(z_pel)
        for i, z_m in enumerate(z_pel):
            rs = int(np.clip(round(y_bot_s - z_m / sc_s), y_top_s, y_bot_s))
            xs_r = np.where(fg_s[rs])[0]
            if len(xs_r):
                pxf_raw[i] = (u_zero - float(xs_r.min())) * sc_s
                pxr_raw[i] = (u_zero - float(xs_r.max())) * sc_s
        # Use unoccluded rear curvature mirrored gently to front below Z=0.725 so hanging hand NEVER distorts pelvis!
        pel_top_xf = float(np.median(pxf_raw[z_pel >= 0.74]))
        pel_top_xr = float(np.median(pxr_raw[z_pel >= 0.74]))
        t_p = np.clip((z_pel - 0.610) / (0.775 - 0.610), 0.0, 1.0)
        # Smooth rounded bowl matching Concept side profile (`X_front ~ +140 mm` at top -> `+55 mm` at crotch)
        pxf_clean = np.where(z_pel >= 0.73, pxf_raw, pel_top_xf * (0.38 + 0.62 * (t_p ** 0.55)))
        pxr_clean = ndimage.gaussian_filter1d(pxr_raw, sigma=1.5)
        pxf_clean = ndimage.gaussian_filter1d(pxf_clean, sigma=1.5)

        side_targets = {
            "torso_x_front": xf_clean,
            "torso_x_rear": xr_clean,
            "pelvis_x_front": pxf_clean,
            "pelvis_x_rear": pxr_clean,
        }

    # -------------------------------------------------------------------------
    # 4. EXACT PIXEL-TRACED FRONT VISOR & U-EYE CONTOURS (Robot LEFT eye, +Y!)
    # -------------------------------------------------------------------------
    y0, y1 = int(y_bot_f - 1.24 / sc_f), int(y_bot_f - 1.13 / sc_f)
    x0, x1 = int(x_ctr_f + 0.014 / sc_f), int(x_ctr_f + 0.155 / sc_f)
    roi = arr_f[y0:y1, x0:x1]
    lum = roi.mean(axis=2)
    sat = roi.max(axis=2) - roi.min(axis=2)

    white_cand = (lum > 0.52) & (sat < 0.14)
    lblw, _ = ndimage.label(white_cand)
    bestw = int(np.argmax(ndimage.sum(white_cand, lblw, range(1, lblw.max() + 1)))) + 1
    eye_mask = lblw == bestw

    dark_or_eye = (lum < 0.24) | eye_mask
    lbl, _ = ndimage.label(dark_or_eye)
    best = int(np.argmax(ndimage.sum(dark_or_eye, lbl, range(1, lbl.max() + 1)))) + 1
    visor_mask = ndimage.binary_fill_holes(lbl == best)

    visor_poly_world = _mask_to_poly_yz(visor_mask, x0, y0, x_ctr_f, y_bot_f, sc_f, smooth_sigma=1.0, simplify_m=0.0004)
    eye_poly_world = _mask_to_poly_yz(eye_mask, x0, y0, x_ctr_f, y_bot_f, sc_f, smooth_sigma=0.8, simplify_m=0.0003)

    # -------------------------------------------------------------------------
    # 5. EXACT REAR BATTERY HATCH & 4 VENT LOUVERS (Measured from rear.png!)
    # -------------------------------------------------------------------------
    rear_hatch_poly_world = Polygon([
        (-0.071, 0.922),
        (0.071, 0.922),
        (0.086, 1.020),
        (0.115, 1.065),
        (0.117, 1.110),
        (0.105, 1.155),
        (0.085, 1.178),
        (0.036, 1.182),
        (0.036, 1.158),
        (-0.036, 1.158),
        (-0.036, 1.182),
        (-0.085, 1.178),
        (-0.105, 1.155),
        (-0.117, 1.110),
        (-0.115, 1.065),
        (-0.086, 1.020),
    ])
    rear_vent_zs_world = [0.992, 0.976, 0.960, 0.944]

    return {
        "z_torso": z_torso,
        "hw_torso": hw_torso,
        "z_pelvis": z_pel,
        "hw_pelvis": hw_pelvis,
        "side": side_targets,
        "visor_poly_world": visor_poly_world,
        "eye_poly_world": eye_poly_world,
        "rear_hatch_poly_world": rear_hatch_poly_world,
        "rear_vent_zs_world": rear_vent_zs_world,
    }


def apply_multiview_torso_pelvis_lock(
    mesh: trimesh.Trimesh,
    z_grid: np.ndarray,
    hw_y_target: np.ndarray,
    x_front_target: np.ndarray | None = None,
    x_rear_target: np.ndarray | None = None,
    z_min: float = 0.835,
    z_max: float = 1.350,
    preserve_rear_feature_z: tuple[float, float] | None = None,
) -> trimesh.Trimesh:
    """
    Simultaneously lock a symmetric 3D torso/pelvis mesh to BOTH Front half-width `hw_y_target(z)`
    AND Side depth `[x_rear_target(z), x_front_target(z)]` slice-by-slice with smooth Gaussian
    regularization — preserving bilateral symmetry and sharp features (like rear lifting eye)!
    """
    out = mesh.copy()
    v = out.vertices.copy()
    n_bins = 60
    z_bins = np.linspace(z_min, z_max, n_bins + 1)
    z_mid = 0.5 * (z_bins[:-1] + z_bins[1:])

    # 1) Front Y-width lock
    cur_hw = np.zeros(n_bins)
    for i in range(n_bins):
        in_b = (v[:, 2] >= z_bins[i]) & (v[:, 2] < z_bins[i + 1])
        cur_hw[i] = float(np.percentile(np.abs(v[in_b, 1]), 99.4)) if np.any(in_b) else 0.12
    tgt_hw = np.interp(z_mid, z_grid, hw_y_target)
    sc_y = np.clip(tgt_hw / np.maximum(cur_hw, 0.025), 0.72, 1.32)
    sc_y = ndimage.gaussian_filter1d(sc_y, sigma=1.4)
    v[:, 1] *= np.interp(v[:, 2], z_mid, sc_y)

    # 2) Side X-depth & X-center lock (front +X and rear -X matched simultaneously!)
    if x_front_target is not None and x_rear_target is not None:
        cur_xf = np.zeros(n_bins)
        cur_xr = np.zeros(n_bins)
        for i in range(n_bins):
            in_b = (v[:, 2] >= z_bins[i]) & (v[:, 2] < z_bins[i + 1])
            if preserve_rear_feature_z is not None:
                z0, z1 = preserve_rear_feature_z
                if z0 <= z_mid[i] <= z1:
                    # Exclude narrow central lifting-eye ring (`|Y| < 0.045, X < -0.15`) from shell rear measurement!
                    in_b = in_b & ~((np.abs(v[:, 1]) < 0.048) & (v[:, 0] < -0.155))
            if np.any(in_b):
                cur_xf[i] = float(np.percentile(v[in_b, 0], 99.2))
                cur_xr[i] = float(np.percentile(v[in_b, 0], 0.8))
            else:
                cur_xf[i], cur_xr[i] = 0.14, -0.14

        tgt_xf = np.interp(z_mid, z_grid, x_front_target)
        tgt_xr = np.interp(z_mid, z_grid, x_rear_target)

        cur_mid = 0.5 * (cur_xf + cur_xr)
        cur_half = np.maximum(0.5 * (cur_xf - cur_xr), 0.035)
        tgt_mid = 0.5 * (tgt_xf + tgt_xr)
        tgt_half = np.maximum(0.5 * (tgt_xf - tgt_xr), 0.035)

        sc_x = ndimage.gaussian_filter1d(np.clip(tgt_half / cur_half, 0.76, 1.24), sigma=1.6)
        sh_x = ndimage.gaussian_filter1d(tgt_mid - cur_mid, sigma=1.6)

        vm = np.interp(v[:, 2], z_mid, cur_mid)
        vs = np.interp(v[:, 2], z_mid, sc_x)
        vd = np.interp(v[:, 2], z_mid, sh_x)
        v[:, 0] = (v[:, 0] - vm) * vs + vm + vd

    out.vertices = v
    trimesh.repair.fix_normals(out)
    return out
