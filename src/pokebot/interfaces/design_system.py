"""POKEBOT OBSIDIAN SPEC v3 — Unified Industrial Hardware UI/UX Design System.

Single source of truth for visual tokens, typography, Swiss hairline grid primitives,
real locked Hitmonlee brand assets (cropped & flood-fill alpha-matted from the official
locked 2D concept & Cycles 3/4 hero render — zero cartoony SVG blobs!), shared command
bars, reliable offline copy buttons, and click-to-zoom full-resolution image lightbox.

Shared across ALL 6 Pokebot HTML surfaces:
  1. `docs/index.html`                           (`pokebot.interfaces.site_builder`)
  2. Authenticated Companion Web Cockpit         (`pokebot.interfaces.companion_web`)
  3. `docs/design/v2-metallic/visual-review.html`(`pokebot.interfaces.visual_review`)
  4. `docs/factory/physical-build-pipeline.html` (`pokebot.interfaces.pipeline_guide`)
  5. `docs/training/training-dashboard.html`     (`pokebot.interfaces.training_portal`)
  6. `flight_replay_sample.html`                 (`pokebot.os.flight_replay`)
"""

from __future__ import annotations

import base64
import html as html_lib
import io
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

__all__ = [
    "OBSIDIAN_CORE_CSS",
    "LIGHTBOX_JS",
    "COPY_JS",
    "ensure_brand_assets",
    "get_favicon_data_uri",
    "render_subportal_topbar",
]


def _flood_fill_exterior_bg(
    rgb: np.ndarray,
    *,
    thresh: int = 244,
    clear_lower_enclosed: bool = False,
) -> np.ndarray:
    """Return boolean mask of exterior near-white studio background connected to image border.

    Preserves interior white details (such as Hitmonlee's glowing ice-white U-eyes inside the dark visor!).
    When `clear_lower_enclosed=True`, also removes tiny enclosed pure-white background gaps below torso
    (e.g., between ankle pushrods and shanks) while never touching the upper visor/eyes!
    """
    h, w, _ = rgb.shape
    is_bright = (rgb[:, :, 0] >= thresh) & (rgb[:, :, 1] >= thresh) & (rgb[:, :, 2] >= thresh)
    spread = np.max(rgb, axis=2).astype(np.int16) - np.min(rgb, axis=2).astype(np.int16)
    candidate = is_bright & (spread <= 14)

    bg = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        if candidate[0, x]:
            bg[0, x] = True
            q.append((0, x))
        if candidate[h - 1, x] and not bg[h - 1, x]:
            bg[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if candidate[y, 0] and not bg[y, 0]:
            bg[y, 0] = True
            q.append((y, 0))
        if candidate[y, w - 1] and not bg[y, w - 1]:
            bg[y, w - 1] = True
            q.append((y, w - 1))

    if clear_lower_enclosed:
        # Pure studio white (RGB >= 250) below waist/hips (between pushrods & shanks, never near eyes!)
        y_lo = int(h * 0.52)
        pure_white = (rgb[y_lo:, :, 0] >= 250) & (rgb[y_lo:, :, 1] >= 250) & (rgb[y_lo:, :, 2] >= 250)
        ys, xs = np.nonzero(pure_white)
        for dy, x in zip(ys, xs):
            y = y_lo + int(dy)
            if not bg[y, x]:
                bg[y, x] = True
                q.append((y, int(x)))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not bg[ny, nx] and candidate[ny, nx]:
                bg[ny, nx] = True
                q.append((ny, nx))
    return bg


def _alpha_matte_on_obsidian(
    src_img: Image.Image,
    bg_rgb: tuple[int, int, int] = (7, 7, 8),
    *,
    thresh: int = 244,
    radial_glow: bool = False,
    clear_lower_enclosed: bool = False,
) -> Image.Image:
    """Remove exterior white studio backdrop via border flood-fill and composite cleanly onto obsidian."""
    rgb = np.asarray(src_img.convert("RGB"), dtype=np.uint8)
    bg_mask = _flood_fill_exterior_bg(rgb, thresh=thresh, clear_lower_enclosed=clear_lower_enclosed)

    # Soft 1.2px feathered alpha edge to eliminate any white fringe halo on dark canvas
    alpha_u8 = np.where(bg_mask, 0, 255).astype(np.uint8)
    alpha_im = Image.fromarray(alpha_u8, mode="L").filter(ImageFilter.GaussianBlur(radius=0.9))
    alpha = np.asarray(alpha_im, dtype=np.float32) / 255.0
    # Slight de-fringe on semi-transparent boundary pixels
    edge = (alpha > 0.02) & (alpha < 0.98)
    fg = rgb.astype(np.float32)
    fg[edge] = np.clip((fg[edge] - 255.0 * (1.0 - alpha[edge, None])) / np.maximum(alpha[edge, None], 0.25), 0.0, 255.0)

    h, w, _ = rgb.shape
    bg_arr = np.zeros((h, w, 3), dtype=np.float32)
    bg_arr[:, :, 0] = bg_rgb[0]
    bg_arr[:, :, 1] = bg_rgb[1]
    bg_arr[:, :, 2] = bg_rgb[2]

    if radial_glow:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w * 0.50, h * 0.36
        dist = np.sqrt(((xx - cx) / (w * 0.52)) ** 2 + ((yy - cy) / (h * 0.48)) ** 2)
        glow = np.clip(1.0 - dist, 0.0, 1.0) ** 2.2
        # Subtle warm satin-bronze studio rim backlight behind silhouette
        bg_arr[:, :, 0] += glow * 34.0
        bg_arr[:, :, 1] += glow * 25.0
        bg_arr[:, :, 2] += glow * 17.0

    comp = fg * alpha[:, :, None] + bg_arr * (1.0 - alpha[:, :, None])
    return Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8), mode="RGB")


def ensure_brand_assets(
    repo_root: str | Path,
    embodiment_id: str = "106_hitmonlee",
) -> dict[str, str | Path]:
    """Generate real Hitmonlee brand emblem, 64x64 base64 PNG favicon, and obsidian hero render.

    Derived directly from locked 2D artwork (`concept/front_apose_locked.png`) and Cycles 3/4
    render (`renders/s1_hero34.png`) — zero hand-drawn cartoon SVGs.
    """
    root = Path(repo_root).resolve()
    emb = root / "embodiments" / embodiment_id
    assets_dir = root / "docs" / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    mark_path = assets_dir / f"{embodiment_id}-mark.png"
    hero_path = assets_dir / f"{embodiment_id}-hero-dark.png"

    concept_src = emb / "concept" / "front_apose_locked.png"
    hero_src = emb / "renders" / "s1_hero34.png"

    favicon_uri = ""
    mark_uri = ""

    # 1. Brand Mark (256x256) + Favicon (64x64 data URI) cropped cleanly from locked 2D head/visor
    if concept_src.exists():
        if not mark_path.exists() or concept_src.stat().st_mtime > mark_path.stat().st_mtime:
            im = Image.open(concept_src).convert("RGB")
            w, h = im.size
            # Tight iconic portrait framing the bronze crown, dark smoked visor, and twin U-eyes
            crop = im.crop((int(w * 0.27), int(h * 0.075), int(w * 0.73), int(h * 0.42)))
            # Pad to exact square before alpha matting onto #0D0D0F
            side = max(crop.width, crop.height)
            sq = Image.new("RGB", (side, side), (255, 255, 255))
            sq.paste(crop, ((side - crop.width) // 2, (side - crop.height) // 2 + int(side * 0.03)))
            matted = _alpha_matte_on_obsidian(sq, bg_rgb=(13, 13, 15), thresh=236, radial_glow=True)
            mark_im = matted.resize((256, 256), Image.Resampling.LANCZOS)
            # Crisp 2px obsidian/bronze architectural frame
            draw = ImageDraw.Draw(mark_im)
            draw.rectangle([0, 0, 255, 255], outline=(46, 46, 54), width=3)
            draw.line([(0, 0), (255, 0)], fill=(200, 147, 98), width=4)
            mark_im.save(mark_path, format="PNG", optimize=True)

        mark_im = Image.open(mark_path).convert("RGB")
        # 64x64 crisp favicon data URI
        fav = mark_im.resize((64, 64), Image.Resampling.LANCZOS)
        buf_f = io.BytesIO()
        fav.save(buf_f, format="PNG", optimize=True)
        favicon_uri = "data:image/png;base64," + base64.b64encode(buf_f.getvalue()).decode("ascii")

        # 64x64 inline mark data URI for standalone portals (e.g. Companion Web / Flight Replay)
        mark_uri = favicon_uri

    # 2. Obsidian-Matted Full-Body 3/4 Hero (zero harsh white box!)
    if hero_src.exists():
        if not hero_path.exists() or hero_src.stat().st_mtime > hero_path.stat().st_mtime:
            him = Image.open(hero_src).convert("RGB")
            hw, hh = him.size
            # Trim generous side whitespace while preserving full height & claws
            hcrop = him.crop((int(hw * 0.14), int(hh * 0.02), int(hw * 0.86), int(hh * 0.99)))
            matted_hero = _alpha_matte_on_obsidian(
                hcrop, bg_rgb=(7, 7, 8), thresh=246, radial_glow=True, clear_lower_enclosed=True
            )
            # Resize neatly to ~860px height for crisp retina display without bloating file size
            target_h = 860
            target_w = int(round(matted_hero.width * target_h / matted_hero.height))
            matted_hero = matted_hero.resize((target_w, target_h), Image.Resampling.LANCZOS)
            matted_hero.save(hero_path, format="PNG", optimize=True)

    return {
        "mark_path": mark_path,
        "hero_path": hero_path,
        "favicon_uri": favicon_uri,
        "mark_uri": mark_uri,
    }


def get_favicon_data_uri(repo_root: str | Path, embodiment_id: str = "106_hitmonlee") -> str:
    """Return base64 PNG favicon URI derived from the real locked Hitmonlee mark."""
    return str(ensure_brand_assets(repo_root, embodiment_id).get("favicon_uri", ""))


OBSIDIAN_CORE_CSS = """
:root {
  --bg: #070708;
  --rail-bg: #0C0C10;
  --topbar-bg: rgba(11, 11, 15, 0.94);
  --surface: #111116;
  --surface-2: #17171E;
  --surface-3: #1E1E27;
  --rule: #1E1E26;
  --rule-strong: #30303C;
  --ink: #F2F2F5;
  --ink-2: #A6A6B4;
  --ink-3: #7D7D8E;
  --bronze: #C89362;
  --bronze-hi: #E3B88C;
  --bronze-dim: rgba(200, 147, 98, 0.13);
  --sig-ok: #2FD180;
  --sig-arm: #D4A14A;
  --sig-err: #F04F4F;
  --sig-info: #6EA8FE;
  --sig-param: #C4A5FF;
  --radius: 3px;
  --nav-h: 50px;
  --side-w: 238px;
  --toc-w: 196px;
  --sans: "Inter", "Segoe UI Variable", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --mono: "JetBrains Mono", "Cascadia Mono", "Consolas", ui-monospace, monospace;
}

* { box-sizing: border-box; scrollbar-width: thin; scrollbar-color: #30303C #070708; }
html { color-scheme: dark; }
html, body {
  margin: 0; padding: 0;
  background: var(--bg); color: var(--ink);
  font-family: var(--sans); font-size: 14.5px; line-height: 1.64;
  -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility;
}
::-webkit-scrollbar { width: 7px; height: 7px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--rule-strong); border-radius: 2px; border: 1px solid var(--bg); }
::-webkit-scrollbar-thumb:hover { background: var(--bronze); }
::-webkit-scrollbar-corner { background: var(--bg); }
a { color: var(--bronze-hi); text-decoration: none; }
a:hover { color: var(--ink); text-decoration: underline; text-underline-offset: 3px; }
strong { font-weight: 600; color: var(--ink); }

code {
  font-family: var(--mono); font-size: 12.2px;
  background: var(--surface-2); border: 1px solid var(--rule);
  padding: 1.5px 5.5px; border-radius: var(--radius); color: var(--bronze-hi);
}
pre {
  position: relative; margin: 14px 0;
  background: var(--surface); border: 1px solid var(--rule); border-radius: var(--radius);
  padding: 14px 76px 14px 16px; overflow-x: auto;
  font-family: var(--mono); font-size: 12.2px; line-height: 1.58; color: #E2E2EA;
}
pre code { background: none; border: none; padding: 0; color: inherit; font-size: inherit; }

.copy-btn {
  position: absolute; top: 8px; right: 8px;
  background: var(--surface-2); border: 1px solid var(--rule-strong);
  color: var(--ink-2); font-family: var(--mono); font-size: 10px;
  letter-spacing: 0.08em; text-transform: uppercase;
  padding: 3px 8px; border-radius: var(--radius); cursor: pointer;
}
.copy-btn:hover { color: var(--ink); border-color: var(--bronze); }

/* Human-First Editorial Typography */
.kicker {
  font-family: var(--mono); font-size: 10.5px; font-weight: 600;
  letter-spacing: 0.12em; text-transform: uppercase; color: var(--ink-3);
}
.kicker-bronze { color: var(--bronze); }
h1 {
  font-size: 32px; font-weight: 650; line-height: 1.15;
  letter-spacing: -0.03em; margin: 8px 0 12px; color: var(--ink);
}
h2 {
  font-size: 20px; font-weight: 600; letter-spacing: -0.02em;
  font-family: var(--sans); color: var(--ink); line-height: 1.25;
  margin: 48px 0 16px; padding-top: 22px; border-top: 1px solid var(--rule);
  display: flex; align-items: baseline; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  scroll-margin-top: 66px;
}
h2 .h2-idx {
  font-family: var(--mono); font-size: 11px; font-weight: 600;
  color: var(--bronze); letter-spacing: 0.08em; margin-right: 10px;
  padding: 2px 6px; background: var(--bronze-dim); border: 1px solid rgba(200,147,98,0.28);
  border-radius: var(--radius); vertical-align: 2px;
}
h3 { font-size: 15.5px; font-weight: 600; margin: 22px 0 8px; color: var(--ink); letter-spacing: -0.015em; }
.lead { font-size: 15px; color: var(--ink-2); max-width: 68ch; margin: 0 0 26px; line-height: 1.65; }
.prose { max-width: 68ch; color: var(--ink-2); margin: 0 0 16px; line-height: 1.66; }
.muted { color: var(--ink-2); }
.dim { color: var(--ink-3); }
.mono { font-family: var(--mono); font-variant-numeric: tabular-nums; }

/* Persistent 50px Command Topbar (Stepped Elevated Obsidian) */
.topbar {
  position: fixed; top: 0; left: 0; right: 0; height: var(--nav-h); z-index: 60;
  background: var(--topbar-bg); backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--rule);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 18px; gap: 14px;
}
.brand {
  display: flex; align-items: center; gap: 10px;
  color: var(--ink); text-decoration: none; white-space: nowrap;
}
.brand:hover { text-decoration: none; }
.brand-mark {
  width: 26px; height: 26px; border-radius: var(--radius);
  object-fit: cover; display: block; border: 1px solid var(--rule-strong);
}
.brand-title {
  font-family: var(--mono); font-size: 12px; font-weight: 600;
  letter-spacing: 0.10em; text-transform: uppercase; color: var(--ink);
}
.brand-sep { width: 1px; height: 14px; background: var(--rule-strong); }
.brand-ref { font-family: var(--mono); font-size: 11px; color: var(--ink-3); letter-spacing: 0.04em; }

.topbar-right { display: flex; align-items: center; gap: 10px; flex-wrap: nowrap; }
.topbar-telemetry { display: flex; align-items: center; gap: 14px; padding-right: 8px; border-right: 1px solid var(--rule); }

/* Crisp 6px Signal Dots (replaces chunky rainbow pills!) */
.sig {
  display: inline-flex; align-items: center; gap: 6px;
  font-family: var(--mono); font-size: 10.5px; font-weight: 500;
  letter-spacing: 0.06em; text-transform: uppercase; color: var(--ink-2); white-space: nowrap;
}
.sig::before {
  content: ""; width: 6px; height: 6px; border-radius: 1px;
  background: var(--ink-3); flex-shrink: 0;
}
.sig-ok { color: var(--ink); }
.sig-ok::before { background: var(--sig-ok); }
.sig-arm { color: var(--ink-2); }
.sig-arm::before { background: var(--sig-arm); }
.sig-err { color: #FF8E8E; }
.sig-err::before { background: var(--sig-err); }
.sig-bronze { color: var(--bronze-hi); }
.sig-bronze::before { background: var(--bronze); }

/* Buttons (Prominent, High-Contrast Interactive Controls) */
.btn-row { display: flex; flex-wrap: wrap; gap: 10px; margin: 16px 0 22px; }
.btn {
  display: inline-flex; align-items: center; gap: 7px;
  padding: 8px 15px; border-radius: 4px;
  font-family: var(--mono); font-size: 11.5px; font-weight: 600;
  letter-spacing: 0.05em; text-transform: uppercase;
  background: #15151E; border: 1px solid #363646;
  color: #EAEAF2; cursor: pointer; text-decoration: none; white-space: nowrap;
  transition: border-color 0.12s, background 0.12s, color 0.12s;
}
.btn:hover { background: #1F1F2C; border-color: var(--bronze); color: #FFFFFF; text-decoration: none; }
.btn-primary { background: rgba(200, 147, 98, 0.24); border-color: var(--bronze); color: #FFFFFF; }
.btn-primary:hover { background: rgba(200, 147, 98, 0.36); border-color: var(--bronze-hi); }
.btn-danger { background: rgba(240, 79, 79, 0.16); border-color: var(--sig-err); color: #FFB0B0; }
.btn-danger:hover { background: rgba(240, 79, 79, 0.28); color: #FFFFFF; }
.btn-sm { padding: 5.5px 11px; font-size: 10.5px; }

/* Flush Swiss Hairline Grids (EXPLICIT columns — zero auto-fit orphan voids!) */
.hairline-grid {
  display: grid; gap: 1px; background: var(--rule);
  border: 1px solid var(--rule); margin: 14px 0;
}
.hairline-cell { background: var(--surface); padding: 14px 16px; }
.hairline-cell-dark { background: var(--bg); padding: 14px 16px; }
.cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.cols-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.cols-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.cols-5 { grid-template-columns: repeat(5, minmax(0, 1fr)); }
.cols-6 { grid-template-columns: repeat(6, minmax(0, 1fr)); }
@media (max-width: 1100px) {
  .cols-5, .cols-6 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .cols-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 760px) {
  .cols-2, .cols-3, .cols-4, .cols-5, .cols-6 { grid-template-columns: 1fr; }
}

.stat-k { font-family: var(--mono); font-size: 10px; letter-spacing: 0.11em; text-transform: uppercase; color: var(--ink-3); }
.stat-v { font-family: var(--mono); font-size: 20px; font-weight: 600; letter-spacing: -0.02em; color: var(--ink); margin-top: 4px; font-variant-numeric: tabular-nums; }
.stat-s { font-size: 11.5px; color: var(--ink-2); margin-top: 2px; }

/* Full-Bleed Visual Stage Frames with Click-to-Lightbox (2-col balanced grid; single item spans cleanly) */
.stage-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin: 16px 0; }
.stage-grid:has(> :only-child) { grid-template-columns: minmax(0, 780px); }
@media (max-width: 820px) { .stage-grid { grid-template-columns: 1fr; } }
.stage-frame {
  margin: 0; background: var(--surface); border: 1px solid var(--rule);
  display: flex; flex-direction: column; overflow: hidden;
}
.stage-frame img, .stage-frame video {
  width: 100%; height: 260px; object-fit: cover; display: block; background: #040405;
}
.stage-frame img { cursor: zoom-in; }
.stage-frame.contain img { object-fit: contain; height: auto; max-height: 460px; padding: 0; background: var(--bg); }
.stage-frame.light-sheet img { object-fit: contain; height: auto; max-height: 520px; padding: 0; background: #FFFFFF; }
.stage-frame.tall img { height: 320px; object-fit: contain; background: var(--bg); }
.stage-frame figcaption {
  padding: 9px 12px; border-top: 1px solid var(--rule);
  display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap;
}
.stage-frame figcaption strong { font-family: var(--mono); font-size: 11px; letter-spacing: 0.04em; text-transform: uppercase; color: var(--ink); }
.stage-frame figcaption span { font-size: 11.5px; color: var(--ink-2); }

/* Precision Data Tables */
.table-wrap {
  overflow-x: auto; max-height: 520px;
  border: 1px solid var(--rule); background: var(--surface); margin: 12px 0;
}
table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
th, td { padding: 8px 11px; border-bottom: 1px solid var(--rule); text-align: left; vertical-align: top; }
th {
  background: var(--bg); color: var(--ink-3);
  font-family: var(--mono); font-size: 10px; font-weight: 600;
  text-transform: uppercase; letter-spacing: 0.10em;
  position: sticky; top: 0; z-index: 2; border-bottom: 1px solid var(--rule-strong);
}
tr:last-child td { border-bottom: none; }
tbody tr:hover td { background: var(--surface-2); }
td.num, th.num { text-align: right; font-family: var(--mono); font-variant-numeric: tabular-nums; white-space: nowrap; }
td.mono, .nowrap { white-space: nowrap; }
pre.tree-pre { line-height: 1.30; }

/* Inputs & Filter Bars (covers ALL untyped text inputs too!) */
.filter-bar { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin: 10px 0; }
input:not([type="checkbox"]):not([type="radio"]):not([type="range"]), select {
  background: var(--bg); border: 1px solid var(--rule-strong); border-radius: var(--radius);
  color: var(--ink); font-family: var(--mono); font-size: 12px; padding: 6px 10px;
}
input::placeholder { color: var(--ink-3); }
input:focus, select:focus { outline: none; border-color: var(--bronze); }

/* Collapsible Technical Details (Prominent Interactive Trigger Bars) */
details.spec-fold {
  border: 1px solid #2A2A38; background: #12121A; margin: 20px 0 14px; border-radius: 4px;
  transition: border-color 0.14s;
}
details.spec-fold:hover { border-color: var(--bronze); }
details.spec-fold summary {
  cursor: pointer; padding: 13px 16px; font-family: var(--mono); font-size: 11.5px;
  letter-spacing: 0.07em; text-transform: uppercase; color: var(--ink-2);
  display: flex; justify-content: space-between; align-items: center; gap: 12px; list-style: none;
  user-select: none;
}
details.spec-fold summary::-webkit-details-marker { display: none; }
details.spec-fold summary .fold-title { display: inline-flex; align-items: center; gap: 9px; color: var(--ink); font-weight: 600; }
details.spec-fold summary .fold-title::before {
  content: "▸"; display: inline-block; font-size: 11px; color: var(--bronze);
  transition: transform 0.14s ease;
}
details.spec-fold[open] summary .fold-title::before { transform: rotate(90deg); }
details.spec-fold[open] summary { border-bottom: 1px solid var(--rule); background: var(--surface-2); }
details.spec-fold[open] summary .fold-title { color: var(--bronze-hi); }
details.spec-fold .fold-body { padding: 14px 16px; background: var(--bg); }

/* De-Boxed Editorial Primitives (Stripe / Linear / Distill Reading Rhythm) */
.editorial-grid {
  display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 28px 36px; margin: 18px 0 28px;
}
@media (max-width: 760px) { .editorial-grid { grid-template-columns: 1fr; gap: 20px; } }
.editorial-item { padding-left: 14px; border-left: 2px solid var(--rule-strong); }
.editorial-item h3 { margin: 4px 0 6px; font-size: 15px; }
.editorial-item p { margin: 0; color: var(--ink-2); font-size: 13.8px; line-height: 1.62; }

.callout {
  background: var(--rail-bg); border: 1px solid var(--rule); border-left: 3px solid var(--bronze);
  border-radius: var(--radius); padding: 14px 18px; margin: 16px 0;
  color: var(--ink-2); font-size: 13.8px; line-height: 1.62;
}
.callout strong { color: var(--ink); }

.timeline { margin: 16px 0 28px; border-top: 1px solid var(--rule); }
.timeline-row {
  display: grid; grid-template-columns: 88px 220px 1fr auto; gap: 14px; align-items: baseline;
  padding: 12px 6px; border-bottom: 1px solid var(--rule);
}
.timeline-row:hover { background: rgba(255,255,255,0.015); }
@media (max-width: 900px) { .timeline-row { grid-template-columns: 74px 1fr; gap: 6px 12px; } }

/* Clean Horizontal Top Sub-Nav Tabs (shared by Ch 03, Ch 05, Ch 12 & Ch 13 Robotics 101) */
.subtab-bar {
  position: sticky; top: var(--nav-h); z-index: 30;
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  background: rgba(7, 7, 8, 0.96); backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--rule-strong); padding: 12px 0; margin: 0 0 28px;
}
.subtab-sep { width: 1px; height: 22px; background: var(--rule-strong); margin: 0 4px; }
.subtab-btn {
  display: inline-flex; align-items: center; gap: 7px;
  background: #14141C; border: 1px solid #2A2A38; border-radius: 4px;
  padding: 8.5px 14px; font-family: var(--sans); font-size: 12.8px; font-weight: 600;
  color: #C4C4D4; cursor: pointer; white-space: nowrap;
  transition: background 0.12s, color 0.12s, border-color 0.12s, transform 0.08s;
}
.subtab-btn:hover { background: #1D1D29; border-color: #4A4A60; color: #FFFFFF; }
.subtab-btn.active {
  background: rgba(200, 147, 98, 0.24); border-color: var(--bronze); color: #FFFFFF;
  box-shadow: inset 0 -2px 0 var(--bronze);
}
.subtab-btn .tab-dot { width: 7px; height: 7px; border-radius: 2px; background: var(--ink-3); flex-shrink: 0; }
.subtab-btn.track-a .tab-dot { background: var(--bronze); }
.subtab-btn.track-b .tab-dot { background: var(--sig-info); }
.subtab-btn.track-c .tab-dot { background: var(--sig-ok); }
.subtab-btn.mastered .tab-dot { background: var(--sig-ok); box-shadow: 0 0 6px rgba(47,209,128,0.7); }

/* Click-to-Zoom Fullscreen Lightbox */
.lightbox-backdrop {
  position: fixed; inset: 0; z-index: 120; display: none;
  background: rgba(4, 4, 5, 0.94); backdrop-filter: blur(6px);
  align-items: center; justify-content: center; flex-direction: column; padding: 28px; gap: 12px;
}
.lightbox-backdrop.open { display: flex; }
.lightbox-backdrop img { max-width: 94vw; max-height: 84vh; border: 1px solid var(--rule-strong); background: var(--bg); }
.lightbox-bar { display: flex; align-items: center; gap: 16px; font-family: var(--mono); font-size: 11px; color: var(--ink-2); }
"""


COPY_JS = """
function copyTextReliable(txt, onDone) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(txt).then(onDone).catch(() => fallbackCopy(txt, onDone));
  } else { fallbackCopy(txt, onDone); }
}
function fallbackCopy(txt, onDone) {
  const ta = document.createElement("textarea");
  ta.value = txt; ta.style.position = "fixed"; ta.style.left = "-9999px";
  document.body.appendChild(ta); ta.select();
  try { document.execCommand("copy"); onDone(); } catch (e) {}
  document.body.removeChild(ta);
}
document.querySelectorAll("pre").forEach((pre) => {
  if (pre.querySelector(".copy-btn")) return;
  const btn = document.createElement("button");
  btn.className = "copy-btn"; btn.type = "button"; btn.textContent = "COPY";
  btn.addEventListener("click", () => {
    const txt = pre.querySelector("code") ? pre.querySelector("code").innerText : pre.innerText;
    copyTextReliable(txt, () => { btn.textContent = "COPIED"; setTimeout(() => (btn.textContent = "COPY"), 1100); });
  });
  pre.appendChild(btn);
});
"""


LIGHTBOX_JS = """
(function () {
  const lb = document.createElement("div");
  lb.className = "lightbox-backdrop";
  lb.innerHTML = '<img id="lbImg" alt=""/><div class="lightbox-bar"><span id="lbCap"></span><button type="button" class="btn btn-sm" id="lbClose">ESC / CLOSE</button></div>';
  document.body.appendChild(lb);
  const lbImg = lb.querySelector("#lbImg");
  const lbCap = lb.querySelector("#lbCap");
  function closeLb() { lb.classList.remove("open"); }
  lb.addEventListener("click", (e) => { if (e.target === lb) closeLb(); });
  lb.querySelector("#lbClose").addEventListener("click", closeLb);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeLb(); });
  document.querySelectorAll(".stage-frame img, img.zoomable").forEach((img) => {
    img.addEventListener("click", (e) => {
      e.preventDefault();
      lbImg.src = img.src;
      lbCap.textContent = img.alt || "";
      lb.classList.add("open");
    });
  });
})();
"""


def render_subportal_topbar(
    title: str,
    subtitle: str,
    hub_href: str,
    mark_src: str,
    right_html: str = "",
) -> str:
    """Shared 48px Obsidian Spec command header for all standalone engineering sub-portals."""
    mark_img = f'<img class="brand-mark" src="{html_lib.escape(mark_src, quote=True)}" alt="Pokebot"/>' if mark_src else ""
    return (
        '<header class="topbar">'
        '<div style="display:flex;align-items:center;gap:10px;min-width:0;">'
        f'<a class="brand" href="{html_lib.escape(hub_href, quote=True)}">'
        f"{mark_img}"
        f'<span class="brand-title">{html_lib.escape(title)}</span>'
        '<span class="brand-sep"></span>'
        f'<span class="brand-ref">{html_lib.escape(subtitle)}</span>'
        "</a>"
        "</div>"
        '<div class="topbar-right">'
        f"{right_html}"
        f'<a class="btn btn-sm" href="{html_lib.escape(hub_href, quote=True)}">← Pokebot Hub</a>'
        "</div>"
        "</header>"
    )
