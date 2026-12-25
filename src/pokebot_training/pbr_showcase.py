"""Tier 1A — High-Craft PBR Metallic Studio Styling for Live 60 FPS MuJoCo Showcase & Demos.

Upgrades MuJoCo OpenGL3 materials, lighting, shadows, and studio backdrop on interactive/demo
XMLs (`*_interactive.xml` and showcase renders) so Hitmonlee V2 displays rich satin-bronze
specular sheen, crisp gunmetal CNC joints, deep carbon bellows, glowing emissive AMOLED eyes,
and grounded dark-slate reflections at 60 FPS — WITHOUT touching physics, inertia, contacts,
or slowing headless RL training.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image


def ensure_showcase_textures(tex_dir: str | Path) -> dict[str, Path]:
    """Generate deterministic brushed-bronze, dark-carbon, and dark-slate studio textures."""
    out = Path(tex_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    # 1. Subtle brushed satin-bronze micro-grain (multiplicative tint stays warm & metallic)
    p_bronze = out / "pbr_satin_bronze.png"
    if not p_bronze.exists():
        rng = np.random.default_rng(1061)
        h, w = 256, 256
        # Horizontal fine brushed metal streaks + micro metallic sparkle
        row_streak = rng.normal(0.0, 4.5, (h, 1)).astype(np.float32)
        col_mod = np.sin(np.linspace(0, 6.0 * np.pi, w, dtype=np.float32))[None, :] * 2.2
        fine = rng.normal(0.0, 3.0, (h, w)).astype(np.float32)
        base = 228.0 + row_streak + col_mod + fine
        rgb = np.stack(
            [
                np.clip(base * 0.50, 0, 255),
                np.clip(base * 0.31, 0, 255),
                np.clip(base * 0.20, 0, 255),
            ],
            axis=-1,
        ).astype(np.uint8)
        Image.fromarray(rgb, mode="RGB").save(p_bronze)
    paths["bronze"] = p_bronze

    # 2. Dark studio reflective slate floor with subtle architectural grid lines
    p_slate = out / "pbr_studio_slate.png"
    if not p_slate.exists():
        rng = np.random.default_rng(1062)
        h, w = 512, 512
        noise = rng.normal(0.0, 3.2, (h, w)).astype(np.float32)
        base = 34.0 + noise
        rgb = np.stack([base * 0.94, base * 1.00, base * 1.12], axis=-1)
        # Subtle matte studio tile seams
        for idx in range(0, h, 128):
            rgb[idx : idx + 2, :, :] = [54.0, 62.0, 74.0]
            rgb[:, idx : idx + 2, :] = [54.0, 62.0, 74.0]
        Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB").save(p_slate)
    paths["slate"] = p_slate

    return paths


def apply_pbr_showcase_styling(
    root: ET.Element,
    *,
    tex_dir: str | Path,
    override_floor_and_sky: bool = True,
) -> None:
    """Apply High-Craft PBR OpenGL3 material, shadow, and 3-point studio lighting in-place."""
    tex_paths = ensure_showcase_textures(tex_dir)

    # 1. Visual quality: crisp 4K shadow map, 8x MSAA offscreen, rich studio headlight
    vis = root.find("visual")
    if vis is None:
        vis = ET.SubElement(root, "visual")

    qual = vis.find("quality")
    if qual is None:
        qual = ET.SubElement(vis, "quality")
    qual.set("shadowsize", "4096")
    qual.set("offsamples", "8")

    hl = vis.find("headlight")
    if hl is None:
        hl = ET.SubElement(vis, "headlight")
    hl.set("ambient", "0.24 0.25 0.28")
    hl.set("diffuse", "0.52 0.50 0.48")
    hl.set("specular", "0.42 0.40 0.38")

    # 2. Asset materials: real Blinn-Phong metallic specular + shininess + subtle reflectance
    asset = root.find("asset")
    if asset is None:
        asset = ET.SubElement(root, "asset")

    # Add brushed bronze texture once
    existing_tex = {t.get("name"): t for t in asset.findall("texture") if t.get("name")}
    if "pbr_bronze_tex" not in existing_tex:
        ET.SubElement(
            asset,
            "texture",
            {
                "name": "pbr_bronze_tex",
                "type": "2d",
                "file": tex_paths["bronze"].as_posix(),
            },
        )
    if override_floor_and_sky:
        if "pbr_slate_tex" not in existing_tex:
            ET.SubElement(
                asset,
                "texture",
                {
                    "name": "pbr_slate_tex",
                    "type": "2d",
                    "file": tex_paths["slate"].as_posix(),
                },
            )
        # Sleek dark charcoal studio cyclorama skybox (makes satin-bronze + glowing AMOLED eyes pop!)
        for t in asset.findall("texture"):
            if t.get("type") == "skybox":
                t.set("rgb1", "0.09 0.11 0.16")
                t.set("rgb2", "0.18 0.21 0.27")
        rgba_el = vis.find("rgba")
        if rgba_el is None:
            rgba_el = ET.SubElement(vis, "rgba")
        rgba_el.set("haze", "0.10 0.12 0.17 1")

    # Upgrade core robot materials to high-craft anodized satin-bronze metallic studio shaders
    mat_upgrades: dict[str, dict[str, str]] = {
        "bronze": {
            "rgba": "0.33 0.185 0.118 1",
            "metallic": "0.86",
            "roughness": "0.24",
            "specular": "0.94",
            "shininess": "0.74",
            "reflectance": "0.18",
        },
        "gunmetal": {
            "rgba": "0.11 0.125 0.145 1",
            "metallic": "0.88",
            "roughness": "0.22",
            "specular": "0.86",
            "shininess": "0.76",
            "reflectance": "0.14",
        },
        "bellows": {
            "rgba": "0.10 0.098 0.096 1",
            "metallic": "0.35",
            "roughness": "0.42",
            "specular": "0.40",
            "shininess": "0.38",
            "reflectance": "0.05",
        },
        "silver_bellows": {
            "rgba": "0.14 0.132 0.128 1",
            "metallic": "0.48",
            "roughness": "0.34",
            "specular": "0.48",
            "shininess": "0.44",
            "reflectance": "0.07",
        },
        "chrome": {
            "rgba": "0.60 0.64 0.70 1",
            "metallic": "0.96",
            "roughness": "0.14",
            "specular": "1.0",
            "shininess": "0.92",
            "reflectance": "0.36",
        },
        "visor_black": {
            "rgba": "0.015 0.018 0.025 1",
            "metallic": "0.25",
            "roughness": "0.05",
            "specular": "0.95",
            "shininess": "0.94",
            "reflectance": "0.28",
        },
        "eye_white": {
            "rgba": "0.96 0.98 1.0 1",
            "emission": "1.0",
            "specular": "0.2",
            "shininess": "0.2",
            "roughness": "0.06",
        },
    }

    for mat in asset.findall("material"):
        mname = mat.get("name", "")
        if mname in mat_upgrades:
            # Remove stale procedural texture attr if switching to pure anodized metallic shader
            if "texture" not in mat_upgrades[mname]:
                for stale in ("texture", "texuniform", "texrepeat"):
                    mat.attrib.pop(stale, None)
            for k, v in mat_upgrades[mname].items():
                mat.set(k, v)
        elif override_floor_and_sky and mname == "floor_grid":
            mat.set("texture", "pbr_slate_tex")
            mat.set("texrepeat", "16 16")
            mat.set("texuniform", "true")
            mat.set("reflectance", "0.20")
            mat.set("specular", "0.45")
            mat.set("shininess", "0.55")

    # 3. Studio 3-point + cool rim lighting in worldbody (only if default 2-light setup)
    wb = root.find("worldbody")
    if wb is not None and override_floor_and_sky:
        for old_l in list(wb.findall("light")):
            wb.remove(old_l)
        studio_lights = [
            # Warm key softbox (front-right-high) with crisp shadow
            {
                "name": "studio_key",
                "pos": "2.6 -2.2 3.6",
                "dir": "-0.55 0.45 -0.70",
                "diffuse": "0.92 0.86 0.78",
                "specular": "0.75 0.70 0.64",
                "ambient": "0.06 0.06 0.07",
                "castshadow": "true",
            },
            # Cool fill softbox (front-left)
            {
                "name": "studio_fill",
                "pos": "-1.8 2.6 2.8",
                "dir": "0.45 -0.60 -0.60",
                "diffuse": "0.42 0.48 0.58",
                "specular": "0.35 0.42 0.52",
                "castshadow": "false",
            },
            # Crisp back-rim kicker (outlines satin-bronze shoulders & silhouette!)
            {
                "name": "studio_rim",
                "pos": "-2.4 -1.4 2.6",
                "dir": "0.72 0.36 -0.58",
                "diffuse": "0.58 0.68 0.84",
                "specular": "0.72 0.78 0.90",
                "castshadow": "false",
            },
        ]
        # Insert lights at top of worldbody
        for idx, lspec in enumerate(studio_lights):
            wb.insert(idx, ET.Element("light", lspec))
