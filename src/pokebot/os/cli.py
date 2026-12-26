"""Unified Pokebot Companion OS & Factory CLI (`pokebot`).

Usage:
    pokebot hub [--no-open]
    pokebot sandbox [--arena sg_apartment] [--no-mic]
    pokebot app [--port 8765] [--no-open]
    pokebot playtest [--robot hitmonlee_v2]
    pokebot bench [--robot hitmonlee_v2]
    pokebot verify-cp2 [--robot hitmonlee_v2]
    pokebot replay-flight --npz <path> --out <html_path>
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _repo_root() -> Path:
    from pokebot.common.paths import repo_root

    return repo_root()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pokebot",
        description="Pokebot 151-Robot Factory & 5-Layer Humanoid OS CLI",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_hub = sub.add_parser("hub", help="Refresh 11-chapter docs/index.html & HTML portals")
    p_hub.add_argument("--robot", default="hitmonlee_v2")
    p_hub.add_argument("--no-open", action="store_true")

    p_sb = sub.add_parser("sandbox", help="Launch live 60 FPS Full-Stack 3D MuJoCo Sandbox Arena")
    p_sb.add_argument("--robot", default="hitmonlee_v2")
    p_sb.add_argument("--arena", default="sg_apartment")
    p_sb.add_argument("--lang", default="bilingual", choices=("en", "zh", "bilingual", "auto"))
    p_sb.add_argument("--no-mic", action="store_true")
    p_sb.add_argument("--no-tts", action="store_true")
    p_sb.add_argument("--whisper-model", default="auto")
    p_sb.add_argument("--full-mesh", action="store_true")
    p_sb.add_argument("--qwen", action="store_true", help="Enable local Ollama Qwen 2.5 brain for this session")

    p_app = sub.add_parser("app", help="Launch live Hitmonlee Companion Web Cockpit")
    p_app.add_argument("--robot", default="hitmonlee_v2")
    p_app.add_argument("--host", default="127.0.0.1")
    p_app.add_argument("--port", type=int, default=8765)
    p_app.add_argument("--no-open", action="store_true")

    p_play = sub.add_parser("playtest", help="Run the 32-scenario physics-backed Owner Day-in-the-Life Playtest")
    p_play.add_argument("--robot", default="hitmonlee_v2")

    p_bench = sub.add_parser("bench", help="Run Day-1 Boot POST & single-joint gantry bring-up (honors hal_backend)")
    p_bench.add_argument("--robot", default="hitmonlee_v2")

    p_cp2 = sub.add_parser("verify-cp2", help="Fast honest verification of all 9 un-cheated CP2 RL envs")
    p_cp2.add_argument("--robot", default="hitmonlee_v2")

    p_rep = sub.add_parser("replay-flight", help="Render standalone HTML black-box flight replay from .npz")
    p_rep.add_argument("--npz", required=True)
    p_rep.add_argument("--out", required=True)

    args = parser.parse_args(argv)
    root = _repo_root()

    if args.cmd == "replay-flight":
        from pokebot.os.flight_replay import build_flight_replay_html

        out = build_flight_replay_html(args.npz, args.out)
        print(f"[pokebot] Flight replay HTML -> {out}")
        return 0

    emb = root / "embodiments" / args.robot

    if args.cmd == "sandbox":
        from pokebot.sim.sandbox_arena import launch_sandbox_arena

        launch_sandbox_arena(
            emb,
            arena=args.arena,
            language=args.lang,
            enable_mic=not args.no_mic,
            enable_tts=not args.no_tts,
            whisper_model=args.whisper_model,
            use_lod=not args.full_mesh,
            enable_local_qwen=(True if args.qwen else None),
        )
        return 0

    if args.cmd == "hub":
        import webbrowser

        from pokebot.interfaces.pipeline_guide import generate_pipeline_html
        from pokebot.interfaces.site_builder import generate_factory_hub_html
        from pokebot.interfaces.training_portal import generate_training_dashboard_html
        from pokebot.interfaces.visual_review import generate_visual_review_html

        generate_visual_review_html(emb, extra_out_html=root / "docs" / "design" / "v2-metallic" / "visual-review.html")
        generate_pipeline_html(emb, root / "docs" / "factory" / "physical-build-pipeline.html")
        generate_training_dashboard_html(emb, root / "docs" / "training" / "training-dashboard.html")
        hub = generate_factory_hub_html(root, embodiment_id=args.robot)
        print(f"[pokebot] Refreshed all 4 portals -> {hub}")
        if not args.no_open:
            webbrowser.open(hub.as_uri())
        return 0

    if args.cmd == "app":
        import webbrowser

        from pokebot.interfaces.companion_web import CompanionAppState, CompanionWebServer

        state = CompanionAppState(emb, persist_capabilities=True)
        srv = CompanionWebServer(state, host=args.host, port=args.port)
        url = f"http://{args.host}:{args.port}"
        print(f"[pokebot] Companion Cockpit live at {url}")
        if not args.no_open:
            webbrowser.open(url)
        try:
            srv.start(background=False)
        except KeyboardInterrupt:
            pass
        finally:
            srv.stop()
            state.close()
        return 0

    if args.cmd == "playtest":
        from pokebot.os.owner_playtest import run_owner_playtest

        rep = run_owner_playtest(emb)
        print(f"[pokebot] Owner Playtest: {rep['scenarios_passed']} PASS")
        return 0 if rep["all_passed"] else 1

    if args.cmd == "bench":
        from pokebot.common.capabilities import CapabilityRegistry
        from pokebot.hal import ControlMode, JointCommand, create_hal

        caps = CapabilityRegistry.load(emb)
        hal = create_hal(
            emb,
            hal_backend=caps.hal_backend,
            hardware_enabled=caps.is_enabled("l0_robstride_can_hw"),
        )
        post = hal.run_boot_post()
        print(f"[pokebot] HAL={hal.backend_name} | Boot POST: {post.summary}")
        if post.passed and not post.drive_inhibited:
            q_tgt = hal.neutral_q.copy()
            hal.apply_command(JointCommand(mode=ControlMode.POSITION_PD, target_q_rad=q_tgt))
            caps.mark_last_known_good()
        hal.close()
        return 0 if post.passed else 1

    if args.cmd == "verify-cp2":
        from pokebot.sim.training.checkpoint2_rl import verify_checkpoint2_framework

        rep = verify_checkpoint2_framework(emb, record_passed_videos=False)
        print(f"[pokebot] CP2 Ready: {rep['framework_ready_count']} | Strict PASS: {rep['skills_passed']}")
        return 0 if rep["framework_ready_all"] else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
