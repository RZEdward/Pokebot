"""
Pokebot Production Factory — Stage 2 Cloud 3D Sculptor Bridge (Hunyuan3D-2mv / 2.1)

Loads HF_TOKEN safely from local `.env` or environment variables and calls
`tencent/Hunyuan3D-2mv` with any embodiment's 4 locked orthographic views
(`concept/views/{front,rear,left_profile,right_profile}.png`) to generate a
high-resolution 3D sculpted `.glb` master into `sculpt/`.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any

from gradio_client import Client, handle_file

from pokebot.factory.schema import load_embodiment


def load_hf_token(repo_root: Path | None = None) -> str | None:
    if os.environ.get("HF_TOKEN"):
        return os.environ["HF_TOKEN"].strip()
    from pokebot.common.paths import repo_root as _repo_root
    root = repo_root or _repo_root()
    env_file = root / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "HF_TOKEN":
                return v.strip().strip('"').strip("'")
    return None


def sculpt_from_locked_views(
    embodiment_dir: str | Path,
    out_name: str = "hunyuan2mv_locked_4view.glb",
    octree_resolution: int = 384,
    steps: int = 10,
    seed: int = 42,
    space: str = "tencent/Hunyuan3D-2mv",
    with_texture: bool = False,
) -> dict[str, Any]:
    spec = load_embodiment(embodiment_dir)
    vdir = spec.concept_dir / "views"
    required = ("front.png", "rear.png", "left_profile.png", "right_profile.png")
    missing = [f for f in required if not (vdir / f).exists()]
    if missing:
        raise FileNotFoundError(f"Missing locked orthographic views in {vdir}: {missing}")

    token = load_hf_token()
    spec.sculpt_dir.mkdir(parents=True, exist_ok=True)
    client = Client(space, token=token, verbose=False)
    api = "/generation_all" if with_texture else "/shape_generation"

    kwargs: dict[str, Any] = dict(
        image=None,
        mv_image_front=handle_file(str(vdir / "front.png")),
        mv_image_back=handle_file(str(vdir / "rear.png")),
        mv_image_left=handle_file(str(vdir / "left_profile.png")),
        mv_image_right=handle_file(str(vdir / "right_profile.png")),
        steps=steps,
        guidance_scale=5.5,
        seed=seed,
        octree_resolution=octree_resolution,
        check_box_rembg=True,
        num_chunks=8000,
        randomize_seed=False,
        api_name=api,
    )
    if space == "tencent/Hunyuan3D-2mv":
        kwargs["caption"] = ""

    res = client.predict(**kwargs)
    saved: list[str] = []
    for idx, item in enumerate(res):
        p = item if isinstance(item, str) else (item.get("value") or item.get("path") if isinstance(item, dict) else None)
        if p and Path(p).exists() and Path(p).suffix.lower() in (".glb", ".obj", ".stl"):
            dst = spec.sculpt_dir / (out_name if idx == 0 else f"{Path(out_name).stem}_tex{Path(p).suffix}")
            shutil.copy2(p, dst)
            saved.append(str(dst))

    if not saved:
        raise RuntimeError(f"No 3D mesh file returned by {space}: {res}")
    return {"space": space, "api": api, "saved_files": saved, "octree_resolution": octree_resolution}
