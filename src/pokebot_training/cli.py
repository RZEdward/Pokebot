"""CLI entrypoint for `pokebot_training` (Arenas, Scan-to-Arena, Out-of-Sample Eval, Live Demo & Dashboards)."""

from __future__ import annotations

import argparse
from pathlib import Path

from .arenas import ArenaConfig, compile_arena_xml
from .dashboard import generate_factory_hub_html, generate_training_dashboard_html
from .demo_runner import launch_interactive_demo, run_out_of_sample_eval
from .interactive_voice_arena import launch_interactive_voice_arena
from .photoreal_arena import render_photoreal_city_showcase
from .preset_arenas import build_all_preset_arenas
from .programmed_actions_sim import run_programmed_actions_showcase
from .scan_to_arena import (
    compile_blueprint_to_mjcf,
    scan_3d_to_arena,
    schematic_image_to_arena,
    street_photo_to_arena,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pokebot-training", description="Pokebot MuJoCo Training, Arena & Demo CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_eval = sub.add_parser("eval-oos", help="Run 4-arena out-of-sample evaluation & render 2x2 parallel MP4 grid")
    p_eval.add_argument("embodiment_dir", type=Path)
    p_eval.add_argument("--duration", type=float, default=8.0)
    p_eval.add_argument("--no-video", action="store_true")

    p_demo = sub.add_parser("demo", help="Launch interactive native mujoco.viewer on an unseen arena with saved policy")
    p_demo.add_argument("embodiment_dir", type=Path)
    p_demo.add_argument("--arena", default="sidewalk_obstacles", choices=("flat_track", "wet_tile_curb", "sidewalk_obstacles", "push_arena"))
    p_demo.add_argument("--seed", type=int, default=777)

    p_dash = sub.add_parser("dashboard", help="Build training-dashboard.html and central docs/index.html hub")
    p_dash.add_argument("embodiment_dir", type=Path)

    p_arena = sub.add_parser("compile-arena", help="Compile a standalone arena XML wrapping a robot MJCF")
    p_arena.add_argument("robot_mjcf", type=Path)
    p_arena.add_argument("out_xml", type=Path)
    p_arena.add_argument("--arena", default="sidewalk_obstacles")
    p_arena.add_argument("--seed", type=int, default=42)

    p_bp = sub.add_parser("blueprint-to-arena", help="Compile a declarative ArenaBlueprint JSON into a MuJoCo XML")
    p_bp.add_argument("blueprint_json", type=Path)
    p_bp.add_argument("robot_mjcf", type=Path)
    p_bp.add_argument("out_xml", type=Path)

    p_sch = sub.add_parser("schematic-to-arena", help="Convert a 2D top-down schematic PNG into a MuJoCo arena")
    p_sch.add_argument("image_path", type=Path)
    p_sch.add_argument("--mpp", type=float, required=True, help="Meters per pixel calibration")
    p_sch.add_argument("--out-dir", type=Path, required=True)
    p_sch.add_argument("--robot-mjcf", type=Path, default=None)
    p_sch.add_argument("--name", default="schematic_arena")

    p_s3d = sub.add_parser("scan3d-to-arena", help="Convert a 3D LiDAR/Polycam scan (.ply/.obj/.stl/.glb) into a MuJoCo arena")
    p_s3d.add_argument("scan_path", type=Path)
    p_s3d.add_argument("--out-dir", type=Path, required=True)
    p_s3d.add_argument("--robot-mjcf", type=Path, default=None)
    p_s3d.add_argument("--name", default="scan_3d_arena")
    p_s3d.add_argument("--grid-res", type=float, default=0.04)

    p_pho = sub.add_parser("photo-to-arena", help="Convert a street photo into a parametric sidewalk MuJoCo arena proxy")
    p_pho.add_argument("photo_path", type=Path)
    p_pho.add_argument("--out-dir", type=Path, required=True)
    p_pho.add_argument("--robot-mjcf", type=Path, default=None)
    p_pho.add_argument("--name", default="street_photo_arena")
    p_pho.add_argument("--preset", default="singapore_sidewalk", choices=("singapore_sidewalk", "hk_arcade", "tokyo_alley"))

    p_pre = sub.add_parser("build-presets", help="Compile all 7 Foundation + Singapore/HK/Tokyo/Dojo preset arenas & render gallery")
    p_pre.add_argument("embodiment_dir", type=Path)
    p_pre.add_argument("--gallery", type=Path, default=None, help="Output path for 3D gallery PNG")

    p_city = sub.add_parser("render-photoreal-cities", help="Render 3-panel Blender Cycles Photorealistic City Showcase (SG/HK/Tokyo)")
    p_city.add_argument("embodiment_dir", type=Path)
    p_city.add_argument("--out", type=Path, default=None, help="Output path for stitched hero PNG")
    p_city.add_argument("--samples", type=int, default=44)

    p_prog = sub.add_parser("programmed-actions", help="Run Checkpoint 1 Pillar 5 Programmed Actions showcase & safety proofs")
    p_prog.add_argument("embodiment_dir", type=Path)
    p_prog.add_argument("--no-video", action="store_true")

    p_va = sub.add_parser("voice-arena", help="Launch live 60 FPS 3D MuJoCo arena + hands-free bilingual EN/ZH voice console")
    p_va.add_argument("embodiment_dir", type=Path)
    p_va.add_argument("--arena", default="default")
    p_va.add_argument("--lang", default="bilingual", choices=("en", "zh", "bilingual", "auto"))
    p_va.add_argument("--no-mic", action="store_true", help="Disable live microphone STT (mic is ON by default!)")
    p_va.add_argument("--mic", action="store_true", help="(Deprecated — mic is now ON by default)")
    p_va.add_argument("--whisper-model", default="auto", help="Whisper model size: auto, tiny, base, small")
    p_va.add_argument("--no-tts", action="store_true", help="Disable spoken laptop TTS audio output")
    p_va.add_argument("--full-mesh", action="store_true", help="Use raw 2.17M-tri CAD meshes instead of fast LOD meshes")

    args = parser.parse_args(argv)
    if args.cmd == "eval-oos":
        emb = args.embodiment_dir.resolve()
        rep = run_out_of_sample_eval(emb, duration_s=args.duration, render_videos=not args.no_video)
        repo_root = emb.parents[1]
        generate_training_dashboard_html(emb, repo_root / "docs" / "training" / "training-dashboard.html")
        generate_factory_hub_html(repo_root, embodiment_id=emb.name)
        print(f"[OOS Eval] all_passed={rep['all_passed']} | grid={rep['grid_video_rel']}")
        return 0

    if args.cmd == "demo":
        launch_interactive_demo(args.embodiment_dir, arena_type=args.arena, seed=args.seed)
        return 0

    if args.cmd == "dashboard":
        emb = args.embodiment_dir.resolve()
        repo_root = emb.parents[1]
        td = generate_training_dashboard_html(emb, repo_root / "docs" / "training" / "training-dashboard.html")
        hub = generate_factory_hub_html(repo_root, embodiment_id=emb.name)
        print(f"[Dashboard] Built {td} and {hub}")
        return 0

    if args.cmd == "compile-arena":
        meta = compile_arena_xml(args.robot_mjcf, args.out_xml, ArenaConfig(arena_type=args.arena, seed=args.seed))
        print(f"[Arena] Compiled {meta['arena_xml']} ({meta['arena_type']}, obstacles={len(meta['obstacles'])})")
        return 0

    if args.cmd == "blueprint-to-arena":
        meta = compile_blueprint_to_mjcf(args.blueprint_json, args.robot_mjcf, args.out_xml)
        print(f"[Blueprint] Compiled {meta['arena_xml']} (obs={meta['obstacles_count']}, peds={meta['pedestrians_count']})")
        return 0

    if args.cmd == "schematic-to-arena":
        res = schematic_image_to_arena(
            args.image_path,
            args.mpp,
            out_dir=args.out_dir,
            robot_mjcf_path=args.robot_mjcf,
            arena_name=args.name,
        )
        print(f"[Schematic] Blueprint={res['blueprint_json']} | XML={res['arena_xml']} | PNG={res['verification_png']}")
        return 0

    if args.cmd == "scan3d-to-arena":
        res = scan_3d_to_arena(
            args.scan_path,
            out_dir=args.out_dir,
            robot_mjcf_path=args.robot_mjcf,
            arena_name=args.name,
            grid_resolution_m=args.grid_res,
        )
        print(f"[Scan3D] Blueprint={res['blueprint_json']} | HField={res['hfield_png']} | XML={res['arena_xml']}")
        return 0

    if args.cmd == "photo-to-arena":
        res = street_photo_to_arena(
            args.photo_path,
            out_dir=args.out_dir,
            robot_mjcf_path=args.robot_mjcf,
            arena_name=args.name,
            city_preset=args.preset,
        )
        print(f"[PhotoProxy] Blueprint={res['blueprint_json']} | XML={res['arena_xml']} | PNG={res['verification_png']}")
        return 0

    if args.cmd == "build-presets":
        emb = args.embodiment_dir.resolve()
        repo_root = emb.parents[1]
        gal = args.gallery or (repo_root / "docs" / "training" / "arenas_gallery.png")
        built = build_all_preset_arenas(emb, render_gallery_path=gal)
        generate_training_dashboard_html(emb, repo_root / "docs" / "training" / "training-dashboard.html")
        generate_factory_hub_html(repo_root, embodiment_id=emb.name)
        print(f"[Presets] Built {len(built)} arenas + gallery={gal}")
        return 0

    if args.cmd == "render-photoreal-cities":
        emb = args.embodiment_dir.resolve()
        repo_root = emb.parents[1]
        out_p = args.out or (repo_root / "docs" / "training" / "city_arenas_photoreal_cycles.png")
        res = render_photoreal_city_showcase(emb, out_p, samples=args.samples)
        generate_training_dashboard_html(emb, repo_root / "docs" / "training" / "training-dashboard.html")
        generate_factory_hub_html(repo_root, embodiment_id=emb.name)
        print(f"[PhotorealCity] Rendered {res['showcase_png']} (samples={res['samples']})")
        return 0

    if args.cmd == "programmed-actions":
        emb = args.embodiment_dir.resolve()
        repo_root = emb.parents[1]
        res = run_programmed_actions_showcase(emb, render_video=not args.no_video)
        generate_training_dashboard_html(emb, repo_root / "docs" / "training" / "training-dashboard.html")
        generate_factory_hub_html(repo_root, embodiment_id=emb.name)
        print(f"[ProgrammedActions] passed={res['passed']} summary={res['summary']}")
        return 0 if res["passed"] else 1

    if args.cmd == "voice-arena":
        launch_interactive_voice_arena(
            args.embodiment_dir,
            arena=args.arena,
            language=args.lang,
            enable_mic=not args.no_mic,
            enable_tts=not args.no_tts,
            whisper_model=args.whisper_model,
            use_lod=not args.full_mesh,
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
