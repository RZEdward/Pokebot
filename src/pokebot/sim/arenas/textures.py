"""
Procedural High-Resolution 2D PBR-Style Texture Generator for MuJoCo City & Foundation Arenas (`textures.py`).

Generates crisp, tileable & prop-specific 512x512 RGB PNG textures (zero external downloads,
100% deterministic, fast CPU generation) saved into `docs/training/textures/` (or any target directory)
so live MuJoCo viewers and `arenas_gallery.png` look like authentic real-world streets & martial dojos
while preserving 500 Hz CPU physics speed.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _tileable_fbm(size: int, octaves: int = 4, base_freq: int = 4, seed: int = 42) -> np.ndarray:
    """Generate a seamless tileable fractional Brownian motion field in [0, 1]."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    total_amp = 0.0
    for k in range(octaves):
        freq = max(2, base_freq * (2 ** k))
        grid = rng.random((freq, freq), dtype=np.float32)
        # Tile-safe bilinear upsampling via periodic padding + PIL resize
        pad = np.pad(grid, ((0, 1), (0, 1)), mode="wrap")
        ys = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
        xs = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
        y0 = np.floor(ys).astype(np.int32)
        x0 = np.floor(xs).astype(np.int32)
        fy = (ys - y0)[:, None]
        fx = (xs - x0)[None, :]
        # Smoothstep interpolation for organic grain
        sy = fy * fy * (3.0 - 2.0 * fy)
        sx = fx * fx * (3.0 - 2.0 * fx)
        v00 = pad[y0[:, None], x0[None, :]]
        v10 = pad[y0[:, None] + 1, x0[None, :]]
        v01 = pad[y0[:, None], x0[None, :] + 1]
        v11 = pad[y0[:, None] + 1, x0[None, :] + 1]
        interp = (v00 * (1 - sx) + v01 * sx) * (1 - sy) + (v10 * (1 - sx) + v11 * sx) * sy
        acc += interp * amp
        total_amp += amp
        amp *= 0.5
    out = acc / max(total_amp, 1e-6)
    return np.clip(out, 0.0, 1.0)


def _to_u8_rgb(arr: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), mode="RGB")


def _gen_asphalt_dry_track(size: int = 512) -> Image.Image:
    n1 = _tileable_fbm(size, octaves=5, base_freq=8, seed=101)
    n2 = _tileable_fbm(size, octaves=3, base_freq=32, seed=102)
    rng = np.random.default_rng(103)
    speck = rng.normal(0.0, 7.5, (size, size)).astype(np.float32)
    base = 48.0 + 24.0 * n1 + 14.0 * n2 + speck
    rgb = np.stack([base * 0.98, base * 1.00, base * 1.05], axis=-1)
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    # Subtle calibrated track lane borders & metric tick marks
    dr.rectangle([0, 0, size, 12], fill=(215, 220, 226))
    dr.rectangle([0, size - 12, size, size], fill=(215, 220, 226))
    for x in range(16, size, 64):
        dr.rectangle([x, size // 2 - 4, x + 28, size // 2 + 4], fill=(224, 184, 92))
    return img


def _gen_studio_balance_grid(size: int = 512) -> Image.Image:
    n1 = _tileable_fbm(size, octaves=4, base_freq=6, seed=111)
    base = 28.0 + 14.0 * n1
    rgb = np.stack([base * 0.90, base * 1.02, base * 1.24], axis=-1)
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    step = size // 8
    for i in range(0, size, step):
        col = (68, 98, 134) if (i % (step * 2) == 0) else (44, 62, 86)
        w = 2 if (i % (step * 2) == 0) else 1
        dr.line([(i, 0), (i, size)], fill=col, width=w)
        dr.line([(0, i), (size, i)], fill=col, width=w)
    # Subtle concentric balance target reticle
    c = size // 2
    for r, col in ((size // 3, (96, 152, 206)), (size // 5, (232, 174, 102)), (size // 12, (240, 194, 120))):
        dr.ellipse([c - r, c - r, c + r, c + r], outline=col, width=3)
    dr.rectangle([4, 4, size - 5, size - 5], outline=(112, 168, 220), width=4)
    return img


def _gen_slate_paver_sg(size: int = 512) -> Image.Image:
    """Singapore Marina Bay matte architectural dark basalt/slate rectangular pavers (mu=0.82 promenade)."""
    n_grain = _tileable_fbm(size, octaves=5, base_freq=8, seed=201)
    n_var = _tileable_fbm(size, octaves=3, base_freq=3, seed=202)
    rng = np.random.default_rng(203)
    rows, cols = 8, 4
    rh, cw = size // rows, size // cols
    tile_tone = np.zeros((size, size), dtype=np.float32)
    grout = np.zeros((size, size), dtype=bool)
    for r in range(rows):
        offset = (cw // 2) if (r % 2 == 1) else 0
        y0, y1 = r * rh, (r + 1) * rh
        grout[y0 : y0 + 4, :] = True
        for c in range(cols + 1):
            x0 = (c * cw + offset) % size
            tone = float(rng.uniform(-9.0, 11.0))
            for dx in range(cw):
                xx = (x0 + dx) % size
                tile_tone[y0:y1, xx] = tone
            for g in range(4):
                grout[y0:y1, (x0 + g) % size] = True

    base = 64.0 + tile_tone + 20.0 * n_grain + 8.0 * (n_var - 0.5)
    rgb = np.stack([base * 0.94, base * 0.98, base * 1.06], axis=-1)
    # Recessed mortar joints
    rgb[grout] = np.array([26.0, 29.0, 34.0], dtype=np.float32)
    return _to_u8_rgb(rgb)


def _gen_puddle_mirror(size: int = 512) -> Image.Image:
    """Glossy monsoon puddle with subtle sky/neon reflections and ripple rings."""
    n1 = _tileable_fbm(size, octaves=4, base_freq=4, seed=211)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    nx = (xx - size * 0.5) / (size * 0.5)
    ny = (yy - size * 0.5) / (size * 0.5)
    rad = np.sqrt(nx * nx + ny * ny)
    ripples = 0.5 + 0.5 * np.sin(rad * 28.0 + n1 * 4.0)
    sky_grad = 0.5 + 0.5 * (ny * 0.6 + nx * 0.4)
    r = 26.0 + 38.0 * sky_grad + 28.0 * n1 + 10.0 * ripples
    g = 58.0 + 54.0 * sky_grad + 34.0 * n1 + 14.0 * ripples
    b = 92.0 + 68.0 * sky_grad + 40.0 * n1 + 18.0 * ripples
    # Slightly darker edge rim blending into wet slate
    edge = np.clip((rad - 0.72) / 0.35, 0.0, 1.0)
    rgb = np.stack([r, g, b], axis=-1) * (1.0 - 0.45 * edge[:, :, None])
    return _to_u8_rgb(rgb)


def _gen_wet_tile_check(size: int = 512) -> Image.Image:
    """Glazed wet outdoor ceramic plaza tiles (low-friction wet-tile patch)."""
    n1 = _tileable_fbm(size, octaves=4, base_freq=6, seed=221)
    rng = np.random.default_rng(222)
    grid_n = 8
    step = size // grid_n
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    for r in range(grid_n):
        for c in range(grid_n):
            y0, y1 = r * step, (r + 1) * step
            x0, x1 = c * step, (c + 1) * step
            alt = 10.0 if ((r + c) % 2 == 0) else -6.0
            jitter = float(rng.uniform(-5.0, 5.0))
            rgb[y0:y1, x0:x1, 0] = 44.0 + alt + jitter
            rgb[y0:y1, x0:x1, 1] = 88.0 + alt + jitter
            rgb[y0:y1, x0:x1, 2] = 128.0 + alt * 1.2 + jitter
    # Diagonal specular wet sheen
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    sheen = np.exp(-(((xx + yy) - 0.95) ** 2) / 0.055) * 48.0 + 24.0 * n1
    rgb[:, :, 0] += sheen * 0.75
    rgb[:, :, 1] += sheen * 0.92
    rgb[:, :, 2] += sheen * 1.15
    # Crisp grout grid
    for k in range(grid_n):
        pos = k * step
        rgb[pos : pos + 3, :, :] = [20.0, 32.0, 44.0]
        rgb[:, pos : pos + 3, :] = [20.0, 32.0, 44.0]
    return _to_u8_rgb(rgb)


def _gen_asphalt_city_dark(size: int = 512) -> Image.Image:
    """Clean dry matte dark-charcoal urban asphalt with subtle alley edge markings (mu=0.90-0.95)."""
    n1 = _tileable_fbm(size, octaves=5, base_freq=10, seed=301)
    n2 = _tileable_fbm(size, octaves=3, base_freq=28, seed=304)
    rng = np.random.default_rng(303)
    speck = rng.normal(0.0, 7.0, (size, size)).astype(np.float32)
    base = 44.0 + 20.0 * n1 + 10.0 * n2 + speck
    rgb = np.stack([base * 0.98, base * 1.00, base * 1.04], axis=-1)
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    # Crisp Japanese/urban alley side white edge line
    dr.rectangle([0, 14, size, 24], fill=(168, 174, 182))
    dr.rectangle([0, size - 24, size, size - 14], fill=(168, 174, 182))
    return img


def _gen_asphalt_wet_tokyo(size: int = 512) -> Image.Image:
    """Glossy rain-slicked neon-sheen asphalt strictly for low-friction wet strips (mu=0.40-0.44)."""
    n1 = _tileable_fbm(size, octaves=5, base_freq=10, seed=301)
    n_wet = _tileable_fbm(size, octaves=3, base_freq=3, seed=302)
    rng = np.random.default_rng(303)
    speck = rng.normal(0.0, 5.5, (size, size)).astype(np.float32)
    base = 24.0 + 18.0 * n1 + speck
    rgb = np.stack([base * 0.94, base * 0.98, base * 1.12], axis=-1)
    # Neon magenta + cyan reflections strictly on wet low-friction patch
    cyan_mask = np.clip((n_wet - 0.50) * 3.0, 0.0, 1.0)
    pink_mask = np.clip((0.46 - n_wet) * 2.8, 0.0, 1.0)
    rgb[:, :, 0] += pink_mask * 54.0 + cyan_mask * 12.0
    rgb[:, :, 1] += pink_mask * 18.0 + cyan_mask * 56.0
    rgb[:, :, 2] += pink_mask * 44.0 + cyan_mask * 82.0
    return _to_u8_rgb(rgb)


def _gen_tactile_yellow_tenji(size: int = 512) -> Image.Image:
    """Authentic Japanese yellow Tenji braille tactile paving blocks (raised domes & bars)."""
    n1 = _tileable_fbm(size, octaves=3, base_freq=8, seed=311)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    rgb[:, :, 0] = 228.0 + 18.0 * n1
    rgb[:, :, 1] = 182.0 + 16.0 * n1
    rgb[:, :, 2] = 22.0 + 10.0 * n1
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    # 2x2 tile grid with 4x4 raised tactile blister dots per tile
    half = size // 2
    for tr in range(2):
        for tc in range(2):
            x0, y0 = tc * half, tr * half
            dr.rectangle([x0, y0, x0 + half - 1, y0 + half - 1], outline=(146, 114, 18), width=4)
            step = half // 4
            for r in range(4):
                for c in range(4):
                    cx = x0 + c * step + step // 2
                    cy = y0 + r * step + step // 2
                    rad = step // 3
                    # Drop shadow + bright top dome
                    dr.ellipse([cx - rad + 3, cy - rad + 4, cx + rad + 3, cy + rad + 4], fill=(142, 108, 14))
                    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(248, 212, 56), outline=(188, 146, 22), width=2)
                    dr.ellipse([cx - rad // 2, cy - rad // 2, cx, cy], fill=(255, 236, 130))
    return img


def _gen_concrete_hk_slope(size: int = 512) -> Image.Image:
    """Weathered Hong Kong Mid-Levels brushed concrete with expansion joints & grooved traction."""
    n1 = _tileable_fbm(size, octaves=5, base_freq=6, seed=401)
    n2 = _tileable_fbm(size, octaves=3, base_freq=24, seed=402)
    yy, _ = np.mgrid[0:size, 0:size]
    grooves = 6.0 * np.sin((yy / float(size)) * 64.0 * math.pi)
    base = 104.0 + 34.0 * n1 + 14.0 * n2 + grooves
    rgb = np.stack([base * 1.00, base * 0.99, base * 0.96], axis=-1)
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    # Expansion joints
    for pos in (0, size // 2):
        dr.rectangle([pos, 0, pos + 4, size], fill=(56, 58, 60))
        dr.rectangle([0, pos, size, pos + 4], fill=(56, 58, 60))
    # Subtle HK yellow curb warning paint along edge
    dr.rectangle([0, size - 22, size, size], fill=(214, 174, 48))
    return img


def _gen_shopfront_hk_facade(size: int = 512) -> Image.Image:
    """Hong Kong Central weathered tiled shopfront with lit windows, metal shutter & glowing signs."""
    base_sz = 512
    n1 = _tileable_fbm(base_sz, octaves=4, base_freq=8, seed=411)
    base = 62.0 + 24.0 * n1
    rgb = np.stack([base * 0.94, base * 0.98, base * 1.05], axis=-1)
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    # Subtle architectural ceramic mosaic tiles across facade
    for x in range(0, base_sz, 16):
        dr.line([(x, 0), (x, base_sz)], fill=(46, 50, 56), width=1)
    for y in range(0, base_sz, 16):
        dr.line([(0, y), (base_sz, y)], fill=(46, 50, 56), width=1)
    # Upper glowing shop signage fascia bar (warm amber & jade HK aesthetic)
    dr.rectangle([12, 22, base_sz - 12, 118], fill=(20, 32, 42), outline=(180, 146, 84), width=4)
    dr.rectangle([28, 40, 232, 100], fill=(238, 162, 54))
    dr.rectangle([254, 40, 482, 100], fill=(38, 178, 142))
    # Decorative geometric storefront typography blocks inside signs
    for x in range(44, 220, 28):
        dr.rectangle([x, 52, x + 16, 88], fill=(54, 24, 12))
    for x in range(270, 468, 32):
        dr.rectangle([x, 52, x + 18, 88], fill=(232, 250, 244))
    # Warm glowing shop window (left bay)
    dr.rectangle([24, 146, 258, 452], fill=(226, 192, 128), outline=(36, 40, 46), width=8)
    for shelf_y in (235, 315, 390):
        dr.rectangle([32, shelf_y, 250, shelf_y + 10], fill=(92, 70, 44))
    # Rolled corrugated metal shutter (right bay)
    dr.rectangle([282, 146, 488, 452], fill=(92, 98, 108), outline=(34, 38, 44), width=6)
    for sy in range(158, 446, 14):
        dr.line([(288, sy), (482, sy)], fill=(64, 68, 76), width=3)
        dr.line([(288, sy + 3), (482, sy + 3)], fill=(122, 128, 138), width=2)
    # Concrete base plinth
    dr.rectangle([0, 458, base_sz, base_sz], fill=(52, 56, 62))
    return img if size == base_sz else img.resize((size, size), Image.Resampling.LANCZOS)


def _gen_bamboo_scaffolding(size: int = 512) -> Image.Image:
    """Golden-tan Hong Kong bamboo pole texture with segmented internode rings & black ties."""
    n1 = _tileable_fbm(size, octaves=4, base_freq=8, seed=421)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    grain = 12.0 * np.sin((xx / float(size)) * 90.0 * math.pi)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    rgb[:, :, 0] = 178.0 + 26.0 * n1 + grain * 0.5
    rgb[:, :, 1] = 146.0 + 22.0 * n1 + grain * 0.4
    rgb[:, :, 2] = 74.0 + 16.0 * n1 + grain * 0.2
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    for y in range(64, size, 128):
        dr.rectangle([0, y - 5, size, y + 5], fill=(112, 86, 40))
        dr.rectangle([0, y - 2, size, y + 1], fill=(214, 186, 112))
    # Black nylon scaffolding lashing band
    dr.rectangle([0, size // 2 - 14, size, size // 2 + 14], fill=(26, 28, 32))
    for dy in (-8, 0, 8):
        dr.line([(0, size // 2 + dy), (size, size // 2 + dy)], fill=(54, 58, 66), width=2)
    return img


def _gen_vending_machine(size: int = 512, *, body_rgb: tuple[int, int, int], seed: int) -> Image.Image:
    """Authentic Tokyo illuminated beverage vending machine front texture."""
    base_sz = 512
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (base_sz, base_sz), body_rgb)
    dr = ImageDraw.Draw(img)
    # Subtle metallic side bevels
    dark = tuple(max(0, c - 45) for c in body_rgb)
    light = tuple(min(255, c + 30) for c in body_rgb)
    dr.rectangle([0, 0, 18, base_sz], fill=dark)
    dr.rectangle([base_sz - 18, 0, base_sz, base_sz], fill=dark)
    dr.rectangle([18, 0, 26, base_sz], fill=light)
    # Illuminated top glass beverage showcase window
    dr.rectangle([38, 36, base_sz - 38, 286], fill=(238, 246, 255), outline=(42, 48, 56), width=8)
    can_colors = [
        (220, 42, 42), (38, 138, 224), (48, 178, 86), (242, 186, 36),
        (240, 240, 245), (146, 82, 42), (228, 112, 42), (42, 186, 178),
    ]
    for row in range(3):
        sy = 54 + row * 74
        dr.rectangle([48, sy + 50, base_sz - 48, sy + 64], fill=(208, 218, 232))
        for col in range(8):
            cx = 58 + col * 48
            ccol = can_colors[int(rng.integers(0, len(can_colors)))]
            dr.rectangle([cx, sy + 6, cx + 32, sy + 50], fill=ccol, outline=(60, 64, 72), width=2)
            dr.rectangle([cx + 4, sy + 12, cx + 10, sy + 44], fill=(255, 255, 255))
            # Illuminated selection button under each drink
            btn_col = (242, 92, 68) if (row == 2 and col < 3) else (62, 168, 242)
            dr.rectangle([cx + 4, sy + 53, cx + 28, sy + 61], fill=btn_col)
    # Coin slot, IC-card reader & digital display
    dr.rectangle([320, 308, base_sz - 44, 372], fill=(28, 34, 42), outline=(140, 148, 160), width=3)
    dr.rectangle([334, 322, 396, 354], fill=(46, 214, 152))
    dr.ellipse([416, 324, 448, 356], fill=(180, 188, 198), outline=(72, 78, 86), width=3)
    # Glowing brand banner
    dr.rectangle([42, 308, 304, 372], fill=(248, 250, 255), outline=dark, width=4)
    dr.rectangle([62, 324, 284, 356], fill=(214, 46, 46) if body_rgb[0] < 200 else (38, 128, 216))
    # Lower push-flap dispenser chute
    dr.rectangle([48, 396, base_sz - 48, 476], fill=(24, 28, 34), outline=(112, 118, 128), width=5)
    dr.rectangle([60, 408, base_sz - 60, 444], fill=(44, 50, 58))
    return img if size == base_sz else img.resize((size, size), Image.Resampling.LANCZOS)


def _gen_tatami_weave(size: int = 512) -> Image.Image:
    """Authentic Japanese woven igusa-rush tatami mat with dark indigo heri cloth borders."""
    n1 = _tileable_fbm(size, octaves=4, base_freq=8, seed=501)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    # Fine horizontal rush-straw weave
    weave = 9.0 * np.sin((yy / float(size)) * 220.0 * math.pi) + 4.0 * np.sin((xx / float(size)) * 32.0 * math.pi)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    rgb[:, :, 0] = 178.0 + 22.0 * n1 + weave
    rgb[:, :, 1] = 158.0 + 20.0 * n1 + weave * 0.9
    rgb[:, :, 2] = 98.0 + 16.0 * n1 + weave * 0.6
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    # Dark indigo-charcoal traditional tatami heri cloth borders
    border = 18
    dr.rectangle([0, 0, size, border], fill=(28, 34, 50))
    dr.rectangle([0, size - border, size, size], fill=(28, 34, 50))
    dr.rectangle([0, size // 2 - 9, size, size // 2 + 9], fill=(28, 34, 50))
    # Subtle gold diamond stitch pattern inside border
    for x in range(12, size, 24):
        dr.rectangle([x, 6, x + 6, 12], fill=(166, 134, 68))
        dr.rectangle([x, size // 2 - 3, x + 6, size // 2 + 3], fill=(166, 134, 68))
    return img


def _gen_dojo_lacquer_red(size: int = 512) -> Image.Image:
    """Deep vermilion-crimson temple pillar lacquer with subtle wood grain and bronze-gold collar."""
    n1 = _tileable_fbm(size, octaves=4, base_freq=6, seed=511)
    _, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    grain = 8.0 * np.sin((xx / float(size)) * 42.0 * math.pi + n1 * 3.0)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    rgb[:, :, 0] = 148.0 + 26.0 * n1 + grain
    rgb[:, :, 1] = 28.0 + 12.0 * n1 + grain * 0.3
    rgb[:, :, 2] = 24.0 + 10.0 * n1 + grain * 0.2
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    # Decorative brushed-gold & ebony temple collar bands
    dr.rectangle([0, 0, size, 24], fill=(26, 22, 24))
    dr.rectangle([0, 24, size, 34], fill=(208, 166, 76))
    dr.rectangle([0, size - 34, size, size - 24], fill=(208, 166, 76))
    dr.rectangle([0, size - 24, size, size], fill=(26, 22, 24))
    return img


def _gen_granite_curb(size: int = 512) -> Image.Image:
    n1 = _tileable_fbm(size, octaves=5, base_freq=10, seed=601)
    rng = np.random.default_rng(602)
    speck = rng.normal(0.0, 14.0, (size, size)).astype(np.float32)
    base = 128.0 + 32.0 * n1 + speck
    rgb = np.stack([base * 1.00, base * 1.01, base * 1.03], axis=-1)
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    for x in (0, size // 2):
        dr.rectangle([x, 0, x + 4, size], fill=(66, 70, 74))
    return img


def _gen_tropical_grass(size: int = 512) -> Image.Image:
    n1 = _tileable_fbm(size, octaves=5, base_freq=12, seed=611)
    rng = np.random.default_rng(612)
    blades = rng.normal(0.0, 12.0, (size, size)).astype(np.float32)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    rgb[:, :, 0] = 36.0 + 28.0 * n1 + blades * 0.5
    rgb[:, :, 1] = 88.0 + 52.0 * n1 + blades
    rgb[:, :, 2] = 32.0 + 24.0 * n1 + blades * 0.4
    return _to_u8_rgb(rgb)


def _gen_gravel_aggregate(size: int = 512) -> Image.Image:
    n1 = _tileable_fbm(size, octaves=5, base_freq=16, seed=621)
    rng = np.random.default_rng(622)
    pebbles = rng.normal(0.0, 22.0, (size, size)).astype(np.float32)
    base = 122.0 + 44.0 * n1 + pebbles
    rgb = np.stack([base * 1.04, base * 0.99, base * 0.92], axis=-1)
    return _to_u8_rgb(rgb)


def _gen_wood_planter(size: int = 512) -> Image.Image:
    """Architectural teak slatted planter box texture."""
    n1 = _tileable_fbm(size, octaves=4, base_freq=8, seed=631)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    grain = 10.0 * np.sin((xx / float(size)) * 18.0 * math.pi + n1 * 4.0)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    rgb[:, :, 0] = 124.0 + 28.0 * n1 + grain
    rgb[:, :, 1] = 82.0 + 20.0 * n1 + grain * 0.7
    rgb[:, :, 2] = 48.0 + 14.0 * n1 + grain * 0.4
    img = _to_u8_rgb(rgb)
    dr = ImageDraw.Draw(img)
    for y in range(0, size, 64):
        dr.rectangle([0, y, size, y + 6], fill=(34, 22, 14))
    return img


def _gen_palm_bark(size: int = 512) -> Image.Image:
    n1 = _tileable_fbm(size, octaves=4, base_freq=8, seed=641)
    yy, _ = np.mgrid[0:size, 0:size].astype(np.float32)
    rings = 16.0 * np.sin((yy / float(size)) * 36.0 * math.pi + n1 * 2.0)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    rgb[:, :, 0] = 98.0 + 22.0 * n1 + rings
    rgb[:, :, 1] = 78.0 + 18.0 * n1 + rings * 0.8
    rgb[:, :, 2] = 56.0 + 14.0 * n1 + rings * 0.6
    return _to_u8_rgb(rgb)


def _gen_izakaya_sign(size: int = 512) -> Image.Image:
    """Warm glowing Japanese backstreet wooden lightbox sign."""
    base_sz = 512
    img = Image.new("RGB", (base_sz, base_sz), (42, 26, 18))
    dr = ImageDraw.Draw(img)
    dr.rectangle([28, 28, base_sz - 28, base_sz - 28], fill=(248, 214, 146), outline=(146, 54, 28), width=10)
    # Iconic red lantern crest + stylized vertical ink strokes
    dr.ellipse([166, 62, 346, 212], fill=(208, 44, 34))
    for y in (242, 304, 366, 424):
        dr.rectangle([136, y, 376, y + 26], fill=(32, 20, 16))
    dr.rectangle([240, 232, 272, 462], fill=(32, 20, 16))
    out = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    return out if size == base_sz else out.resize((size, size), Image.Resampling.LANCZOS)


TEXTURE_GENERATORS: dict[str, Callable[[int], Image.Image]] = {
    "asphalt_dry_track": _gen_asphalt_dry_track,
    "studio_balance_grid": _gen_studio_balance_grid,
    "slate_paver_sg": _gen_slate_paver_sg,
    "puddle_mirror": _gen_puddle_mirror,
    "wet_tile_check": _gen_wet_tile_check,
    "asphalt_city_dark": _gen_asphalt_city_dark,
    "asphalt_wet_tokyo": _gen_asphalt_wet_tokyo,
    "tactile_yellow_tenji": _gen_tactile_yellow_tenji,
    "concrete_hk_slope": _gen_concrete_hk_slope,
    "shopfront_hk_facade": _gen_shopfront_hk_facade,
    "bamboo_scaffolding": _gen_bamboo_scaffolding,
    "vending_red_jp": lambda sz: _gen_vending_machine(sz, body_rgb=(196, 38, 38), seed=321),
    "vending_white_jp": lambda sz: _gen_vending_machine(sz, body_rgb=(226, 232, 240), seed=322),
    "tatami_weave": _gen_tatami_weave,
    "dojo_lacquer_red": _gen_dojo_lacquer_red,
    "granite_curb": _gen_granite_curb,
    "tropical_grass": _gen_tropical_grass,
    "gravel_aggregate": _gen_gravel_aggregate,
    "wood_planter": _gen_wood_planter,
    "palm_bark": _gen_palm_bark,
    "izakaya_sign": _gen_izakaya_sign,
}


def default_textures_dir() -> Path:
    """Return `<repo_root>/docs/training/textures`."""
    from pokebot.common.paths import docs_dir
    return docs_dir() / "training" / "textures"


def ensure_arena_textures(
    out_dir: str | Path | None = None,
    *,
    size: int = 512,
    force: bool = False,
) -> dict[str, Path]:
    """
    Generate all procedural 2D PBR-style PNG textures if missing (or when `force=True`).
    Returns a mapping `{texture_key: absolute_png_path}`.
    """
    target_dir = Path(out_dir).resolve() if out_dir is not None else default_textures_dir().resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for key, fn in TEXTURE_GENERATORS.items():
        p = target_dir / f"{key}.png"
        if force or not p.exists():
            img = fn(size)
            img.save(p, format="PNG")
        paths[key] = p
    return paths
