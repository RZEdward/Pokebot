"""
Pokebot Production Factory — Generic Per-Zone Zoomed Visual Audit Generator

Reusable across all 151 Pokémon embodiments (`spec/zone_checklist_and_joinery.json`).
Renders crisp Cycles zoomed close-ups of every anatomical zone side-by-side against the locked
concept crop and stitches:
  - Per-zone inspection strips: `renders/zones/zone_<zone_id>.png`
  - Master full-body zone audit poster: `renders/zone_audit_sheet.png`
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageOps

from pokebot.factory.schema import load_embodiment


def _concept_view_path(concept_dir: Path, ref_view: str) -> Path:
    candidates = {
        "front": [concept_dir / "front_apose_locked.png", concept_dir / "views" / "front.png"],
        "rear": [concept_dir / "views" / "rear.png", concept_dir / "turnaround_4view_locked.png"],
        "side": [concept_dir / "views" / "left_profile.png", concept_dir / "views" / "right_profile.png", concept_dir / "front_apose_locked.png"],
    }
    for p in candidates.get(ref_view, candidates["front"]):
        if p.exists():
            return p
    return concept_dir / "front_apose_locked.png"


def _crop_concept_square(img_path: Path, uv_box: list[float], size: int) -> Image.Image:
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    u0, v0, u1, v1 = [float(x) for x in uv_box]
    x0 = max(0, min(w - 1, int(round(u0 * w))))
    y0 = max(0, min(h - 1, int(round(v0 * h))))
    x1 = max(x0 + 2, min(w, int(round(u1 * w))))
    y1 = max(y0 + 2, min(h, int(round(v1 * h))))
    crop = im.crop((x0, y0, x1, y1))
    return ImageOps.pad(crop, (size, size), method=Image.LANCZOS, color=(255, 255, 255))


def run_zone_visual_audit(
    embodiment_dir: str | Path,
    blender_exe: Path,
    *,
    samples: int = 20,
    tile_px: int = 560,
) -> dict[str, Any]:
    spec = load_embodiment(embodiment_dir)
    spec_path = spec.spec_dir / "zone_checklist_and_joinery.json"
    if not spec_path.exists():
        raise FileNotFoundError(f"Missing {spec_path}")
    cfg = json.loads(spec_path.read_text(encoding="utf-8"))
    zones = cfg["zones"]

    zones_dir = spec.render_dir / "zones"
    zones_dir.mkdir(parents=True, exist_ok=True)
    for old in zones_dir.glob("*.png"):
        old.unlink()

    worker = Path(__file__).resolve().parents[1] / "render" / "render_zones_blender.py"
    cmd = [
        str(blender_exe),
        "--background",
        "--python-exit-code",
        "1",
        "--python",
        str(worker),
        "--",
        str(spec.root.resolve()),
        str(samples),
        str(tile_px),
    ]
    subprocess.run(cmd, check=True)

    zone_strips: list[tuple[str, Path, Image.Image]] = []
    hdr_h = 54
    pad = 8

    for z in zones:
        zid = z["zone_id"]
        label = z.get("label", zid)
        track = z.get("modeling_track", "")
        track_tag = "B-REP CAD" if track == "precision_brep_cad" else "CLASS-A SCULPT"
        fasten = z.get("fastening_method", "")
        if len(fasten) > 125:
            fasten = fasten[:122] + "..."

        ref_path = _concept_view_path(spec.concept_dir, z.get("concept_ref_view", "front"))
        uv = z.get("concept_crop_uv", [0.1, 0.1, 0.9, 0.9])
        p_concept = _crop_concept_square(ref_path, uv, tile_px)

        views = z.get("cam_views", ["front", "three_quarter"])[:2]
        raw_imgs = []
        for v_idx, vname in enumerate(views):
            rp = zones_dir / f"raw_{zid}_{v_idx}_{vname}.png"
            if rp.exists():
                raw_imgs.append((vname, Image.open(rp).convert("RGB").resize((tile_px, tile_px), Image.LANCZOS)))

        cols = [
            (f"1. Locked Concept ({z.get('concept_ref_view', 'front')})", p_concept),
            *[(f"{i+2}. Compiled 3D Zoom ({vn})", im) for i, (vn, im) in enumerate(raw_imgs)],
        ]
        strip_w = len(cols) * tile_px + (len(cols) + 1) * pad
        strip_h = hdr_h + 24 + tile_px + pad
        strip = Image.new("RGB", (strip_w, strip_h), (18, 22, 30))
        dr = ImageDraw.Draw(strip)
        dr.rectangle([(0, 0), (strip_w, hdr_h)], fill=(22, 28, 38))
        badge_col = (88, 166, 255) if track == "precision_brep_cad" else (216, 156, 106)
        dr.text((pad + 6, 8), f"{label}   [{track_tag}]", fill=badge_col)
        dr.text((pad + 6, 29), f"Joinery: {fasten}", fill=(195, 206, 220))

        for i, (cap, im) in enumerate(cols):
            x = pad + i * (tile_px + pad)
            dr.text((x + 6, hdr_h + 4), cap, fill=(224, 184, 140))
            strip.paste(im, (x, hdr_h + 24))

        out_strip = zones_dir / f"zone_{zid}.png"
        strip.save(out_strip)
        zone_strips.append((zid, out_strip, strip))

    # Stitch master vertical poster (scaled cleanly to 1800 px wide)
    master_w = max(im.width for _, _, im in zone_strips)
    master_h = sum(im.height + 10 for _, _, im in zone_strips) + 10
    poster = Image.new("RGB", (master_w, master_h), (12, 16, 22))
    y = 10
    for _, _, im in zone_strips:
        poster.paste(im, (0, y))
        y += im.height + 10
    poster_path = spec.render_dir / "zone_audit_sheet.png"
    target_w = 1680
    poster.resize((target_w, int(round(poster.height * target_w / poster.width))), Image.LANCZOS).save(poster_path)

    return {
        "robot_id": spec.robot_id,
        "zone_count": len(zone_strips),
        "poster_path": str(poster_path),
        "zone_images": {zid: str(p) for zid, p, _ in zone_strips},
    }
