"""
Pokebot Production Factory — Stage 3/7 Automated Multi-View Orthographic Visual Fidelity QA

Reusable across all 151 robot embodiments (`embodiments/<robot_id>/`).
Computes objective 3-view orthographic silhouette parity between locked concept views and
compiled 3D Blender Cycles renders:
  - Front (`concept/front_apose_locked.png` vs `renders/s1_front.png`) -> `overlay_3d_vs_locked_front.png`
  - Side  (`concept/views/left_profile.png` vs `renders/s1_side.png`)  -> `overlay_3d_vs_locked_side.png`
  - Rear  (`concept/views/rear.png`         vs `renders/s1_rear.png`)  -> `overlay_3d_vs_locked_rear.png`
Also computes **Unoccluded Torso-Only Side IoU** (top 40% torso band) so side-profile torso
depth is mathematically verified independently of arm pose.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from pokebot.factory.schema import load_embodiment


def _normalize_front_canvas(
    img: Image.Image,
    target_h: int = 920,
    canvas_w: int = 760,
    canvas_h: int = 1020,
    flip_x: bool = False,
) -> tuple[Image.Image, np.ndarray]:
    """Crop foreground tightly using corner background median and paste centered on pure white."""
    rgb = img.convert("RGB")
    if flip_x:
        rgb = rgb.transpose(Image.FLIP_LEFT_RIGHT)
    arr = np.asarray(rgb, dtype=np.float32)
    corners = np.concatenate(
        [
            arr[:16, :16].reshape(-1, 3),
            arr[:16, -16:].reshape(-1, 3),
            arr[-16:, :16].reshape(-1, 3),
            arr[-16:, -16:].reshape(-1, 3),
        ],
        axis=0,
    )
    bg = np.median(corners, axis=0)
    fg = np.linalg.norm(arr - bg, axis=2) > 18.0
    ys, xs = np.where(fg)
    if len(ys) == 0:
        raise ValueError("No foreground robot pixels detected in render.")
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())

    clean = arr.copy()
    clean[~fg] = 255.0
    crop = Image.fromarray(np.clip(clean[y0 : y1 + 1, x0 : x1 + 1], 0, 255).astype(np.uint8))
    scale = target_h / float(y1 - y0 + 1)
    nw = max(1, int(round(crop.width * scale)))
    resized = crop.resize((nw, target_h), Image.LANCZOS)

    canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    ox = (canvas_w - nw) // 2
    oy = (canvas_h - target_h) // 2
    canvas.paste(resized, (ox, oy))

    carr = np.asarray(canvas, dtype=np.float32)
    cmask = np.linalg.norm(carr - 255.0, axis=2) > 18.0
    return canvas, cmask


def _iou(m1: np.ndarray, m2: np.ndarray) -> float:
    u = int(np.sum(m1 | m2))
    return float(np.sum(m1 & m2)) / float(u) if u > 0 else 0.0


def _make_3panel_overlay(
    c_img: Image.Image,
    r_img: Image.Image,
    title_l: str,
    title_m: str,
    title_r: str,
    out_png: Path,
) -> None:
    blend = Image.blend(c_img, r_img, 0.5)
    pad = 24
    hdr = 52
    w, h = c_img.size
    sheet = Image.new("RGB", (w * 3 + pad * 4, h + hdr + pad * 2), (248, 250, 252))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([0, 0, sheet.width, hdr], fill=(15, 23, 42))
    draw.text((pad, 18), title_l, fill=(226, 232, 240))
    draw.text((w + pad * 2, 18), title_m, fill=(134, 239, 172))
    draw.text((w * 2 + pad * 3, 18), title_r, fill=(147, 197, 253))
    sheet.paste(c_img, (pad, hdr + pad))
    sheet.paste(blend, (w + pad * 2, hdr + pad))
    sheet.paste(r_img, (w * 2 + pad * 3, hdr + pad))
    sheet.save(out_png)


def generate_concept_overlay(
    embodiment_dir: str | Path,
    min_iou_gate: float = 0.85,
) -> dict[str, Any]:
    """Generate 3-view orthographic visual fidelity overlays and JSON metrics for any embodiment."""
    spec = load_embodiment(embodiment_dir)
    concept_front = spec.concept_dir / "front_apose_locked.png"
    render_front = spec.render_dir / "s1_front.png"
    if not concept_front.exists() or not render_front.exists():
        raise FileNotFoundError(f"Need {concept_front} and {render_front} for orthographic QA.")

    # 1) FRONT OVERLAY
    cf_img, cf_mask = _normalize_front_canvas(Image.open(concept_front))
    rf_img, rf_mask = _normalize_front_canvas(Image.open(render_front))
    whole_iou = _iou(cf_mask, rf_mask)
    mid_y = cf_mask.shape[0] // 2
    upper_iou = _iou(cf_mask[:mid_y, :], rf_mask[:mid_y, :])
    lower_iou = _iou(cf_mask[mid_y:, :], rf_mask[mid_y:, :])
    front_out = spec.render_dir / "overlay_3d_vs_locked_front.png"
    _make_3panel_overlay(
        cf_img,
        rf_img,
        "1. Locked Concept Front (front_apose_locked.png)",
        f"2. 50/50 Front Overlay (Whole={whole_iou:.3f} | Upper={upper_iou:.3f} | Lower={lower_iou:.3f})",
        "3. Compiled 3D Cycles Digital Twin (Ortho Front)",
        front_out,
    )

    # 2) SIDE PROFILE OVERLAY (auto-check flip so both face the same direction!)
    side_whole_iou = None
    side_torso_iou = None
    side_out = spec.render_dir / "overlay_3d_vs_locked_side.png"
    concept_side = spec.concept_dir / "views" / "left_profile.png"
    render_side = spec.render_dir / "s1_side.png"
    if concept_side.exists() and render_side.exists():
        cs_img, cs_mask = _normalize_front_canvas(Image.open(concept_side))
        rs_img_a, rs_mask_a = _normalize_front_canvas(Image.open(render_side), flip_x=False)
        rs_img_b, rs_mask_b = _normalize_front_canvas(Image.open(render_side), flip_x=True)
        if _iou(cs_mask, rs_mask_b) > _iou(cs_mask, rs_mask_a):
            rs_img, rs_mask = rs_img_b, rs_mask_b
        else:
            rs_img, rs_mask = rs_img_a, rs_mask_a
        side_whole_iou = _iou(cs_mask, rs_mask)
        # Top 38% of body (Z = 0.84..1.35 m -> torso dome depth check!)
        torso_cut = int(round(50 + 0.38 * 920))
        side_torso_iou = _iou(cs_mask[:torso_cut, :], rs_mask[:torso_cut, :])
        _make_3panel_overlay(
            cs_img,
            rs_img,
            "1. Locked Concept Side (views/left_profile.png)",
            f"2. 50/50 Side Overlay (Whole={side_whole_iou:.3f} | Torso-Depth={side_torso_iou:.3f})",
            "3. Compiled 3D Cycles Digital Twin (Ortho Side)",
            side_out,
        )

    # 3) REAR OVERLAY
    rear_iou = None
    rear_out = spec.render_dir / "overlay_3d_vs_locked_rear.png"
    concept_rear = spec.concept_dir / "views" / "rear.png"
    render_rear = spec.render_dir / "s1_rear.png"
    if concept_rear.exists() and render_rear.exists():
        cr_img, cr_mask = _normalize_front_canvas(Image.open(concept_rear))
        rr_img, rr_mask = _normalize_front_canvas(Image.open(render_rear))
        rear_iou = _iou(cr_mask, rr_mask)
        _make_3panel_overlay(
            cr_img,
            rr_img,
            "1. Locked Concept Rear (views/rear.png)",
            f"2. 50/50 Rear Overlay (Rear IoU={rear_iou:.3f})",
            "3. Compiled 3D Cycles Digital Twin (Ortho Rear)",
            rear_out,
        )

    report = {
        "robot_id": spec.robot_id,
        "concept_front": str(concept_front),
        "compiled_front": str(render_front),
        "overlay_png": str(front_out),
        "overlay_side_png": str(side_out) if side_whole_iou is not None else None,
        "overlay_rear_png": str(rear_out) if rear_iou is not None else None,
        "whole_body_iou": round(whole_iou, 4),
        "upper_body_iou": round(upper_iou, 4),
        "lower_body_iou": round(lower_iou, 4),
        "side_whole_iou": round(side_whole_iou, 4) if side_whole_iou is not None else None,
        "side_torso_iou": round(side_torso_iou, 4) if side_torso_iou is not None else None,
        "rear_iou": round(rear_iou, 4) if rear_iou is not None else None,
        "min_iou_gate": min_iou_gate,
        "passed": bool(
            whole_iou >= min_iou_gate
            and upper_iou >= 0.90
            and lower_iou >= 0.75
            and (side_torso_iou is None or side_torso_iou >= 0.88)
            and (side_whole_iou is None or side_whole_iou >= 0.80)
            and (rear_iou is None or rear_iou >= 0.86)
        ),
    }
    spec.report_dir.mkdir(parents=True, exist_ok=True)
    (spec.report_dir / "visual_fidelity_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def run_exploded_animation(embodiment_dir: str | Path, blender_exe: Path) -> Path:
    """Render the 6-frame Blender Cycles exploded-to-assembled manufacturing animation."""
    emb = Path(embodiment_dir).resolve()
    script = Path(__file__).resolve().parents[1] / "render" / "exploded_anim.py"
    cmd = [str(blender_exe), "--background", "--python-exit-code", "1", "--python", str(script), "--", str(emb)]
    subprocess.run(cmd, check=True)
    return emb / "renders" / "exploded"
