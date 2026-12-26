"""Export a minimal, self-contained Cloud GPU Training Pack for RunPod / Lambda / Vast.ai.

Usage:
    conda activate pokebot
    python entrypoints/training/export_gpu_training_pack.py
    python entrypoints/training/export_gpu_training_pack.py --out embodiments/106_hitmonlee/reports/106_hitmonlee_gpu_pack.zip
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def export_gpu_pack(robot_id: str, out_zip: Path) -> Path:
    from pokebot.sim.training.checkpoint2_rl import require_checkpoint1_training_authority
    from pokebot.sim.training.cp2_envs import ALL_CP2_SKILLS, ensure_cp2_arena_xml

    emb = (REPO_ROOT / "embodiments" / robot_id).resolve()
    require_checkpoint1_training_authority(emb)

    # Ensure all 9 un-cheated arena XMLs exist before packaging
    for sid in ALL_CP2_SKILLS:
        ensure_cp2_arena_xml(sid, emb)

    include_globs = [
        "pyproject.toml",
        "environment.yml",
        "tools/training/train_cp2_gpu.py",
        "entrypoints/training/run_rl_framework_verify.py",
        "docs/training/cloud-gpu-rl-guide.md",
        "src/pokebot/__init__.py",
        "src/pokebot/common/*.py",
        "src/pokebot/hal/*.py",
        "src/pokebot/hri/*.py",
        "src/pokebot/control/*.py",
        "src/pokebot/autonomy/*.py",
        "src/pokebot/cognition/*.py",
        "src/pokebot/sim/**/*.py",
        "src/pokebot/factory/__init__.py",
        "src/pokebot/factory/render/__init__.py",
        "src/pokebot/factory/render/render_studio.py",
        "src/pokebot/factory/render/render_mujoco_cycles.py",
        "src/pokebot/factory/export/isaac_usd.py",
        f"embodiments/{robot_id}/spec/*.json",
        f"embodiments/{robot_id}/build/build_manifest.json",
        f"embodiments/{robot_id}/build/{robot_id}_metallic.xml",
        f"embodiments/{robot_id}/build/{robot_id}_metallic_interactive.xml",
        f"embodiments/{robot_id}/build/arenas/cp2_*.xml",
        f"embodiments/{robot_id}/build/meshes_vis_lod/*.obj",
        f"embodiments/{robot_id}/build/collision/*.stl",
        f"embodiments/{robot_id}/build/textures_pbr/*.png",
        f"embodiments/{robot_id}/policies/*/policy.zip",
        f"embodiments/{robot_id}/policies/*/vecnorm.pkl",
    ]

    files_to_pack: set[Path] = set()
    optional_globs = {f"embodiments/{robot_id}/policies/*/policy.zip", f"embodiments/{robot_id}/policies/*/vecnorm.pkl"}
    for pattern in include_globs:
        matched = [p.resolve() for p in REPO_ROOT.glob(pattern) if p.is_file()]
        if not matched and pattern not in optional_globs:
            raise FileNotFoundError(f"GPU pack required glob matched 0 files: {pattern}")
        files_to_pack.update(matched)

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(files_to_pack):
            zf.write(f, arcname=f.relative_to(REPO_ROOT).as_posix())

    size_mb = out_zip.stat().st_size / (1024 * 1024)
    print(f"[GPU-PACK] Exported {len(files_to_pack)} files ({size_mb:.1f} MB) -> {out_zip}")
    print("[GPU-PACK] On your Cloud GPU box (RTX 4090 / A100), run:")
    print("  unzip 106_hitmonlee_gpu_pack.zip -d pokebot && cd pokebot")
    print("  pip install mujoco gymnasium stable-baselines3 torch trimesh imageio pillow")
    print("  python tools/training/train_cp2_gpu.py --skill all --n-envs 32 --steps 2000000 --device cuda")
    return out_zip


def main() -> int:
    parser = argparse.ArgumentParser(description="Export self-contained Cloud GPU RL training archive")
    parser.add_argument("--robot", default="106_hitmonlee")
    parser.add_argument(
        "--out",
        default=None,
        help="Output zip path (default: embodiments/<robot>/reports/<robot>_gpu_pack.zip)",
    )
    args = parser.parse_args()
    out_zip = (
        Path(args.out).resolve()
        if args.out
        else (REPO_ROOT / "embodiments" / args.robot / "reports" / f"{args.robot}_gpu_pack.zip")
    )
    export_gpu_pack(args.robot, out_zip)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
