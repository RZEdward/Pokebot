"""Unified Pokebot Companion OS & Factory CLI (`pokebot`).

Usage:
    pokebot hub [--no-open]
    pokebot app [--port 8765] [--no-open]
    pokebot playtest [--robot hitmonlee_v2]
    pokebot bench [--robot hitmonlee_v2]
    pokebot cp3 [--robot hitmonlee_v2]
    pokebot cp4 [--robot hitmonlee_v2]
    pokebot verify-cp2 [--robot hitmonlee_v2]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pokebot", description="Pokebot 151-Robot Factory & 5-Layer Humanoid OS CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_hub = sub.add_parser("hub", help="Refresh all 4 HTML portals & open docs/index.html")
    p_hub.add_argument("--robot", default="hitmonlee_v2")
    p_hub.add_argument("--no-open", action="store_true")

    p_app = sub.add_parser("app", help="Launch live Hitmonlee Companion Web Cockpit")
    p_app.add_argument("--robot", default="hitmonlee_v2")
    p_app.add_argument("--host", default="127.0.0.1")
    p_app.add_argument("--port", type=int, default=8765)
    p_app.add_argument("--no-open", action="store_true")

    p_play = sub.add_parser("playtest", help="Run the full physics-backed Owner Day-in-the-Life Playtest")
    p_play.add_argument("--robot", default="hitmonlee_v2")

    p_bench = sub.add_parser("bench", help="Run Day-1 Boot POST & single-joint gantry bring-up")
    p_bench.add_argument("--robot", default="hitmonlee_v2")

    p_cp2 = sub.add_parser("verify-cp2", help="Fast honest verification of all 9 un-cheated CP2 RL envs")
    p_cp2.add_argument("--robot", default="hitmonlee_v2")

    args = parser.parse_args(argv)
    root = _repo_root()
    emb = root / "embodiments" / args.robot

    if args.cmd == "hub":
        import webbrowser

        from pokebot_training.dashboard import generate_factory_hub_html, generate_training_dashboard_html

        generate_training_dashboard_html(emb, root / "docs" / "training" / "training-dashboard.html")
        hub = generate_factory_hub_html(root, args.robot)
        print(f"[pokebot] Refreshed hub -> {hub}")
        if not args.no_open:
            webbrowser.open(hub.as_uri())
        return 0

    if args.cmd == "app":
        import webbrowser

        from pokebot_web import CompanionAppState, CompanionWebServer

        state = CompanionAppState(emb)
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
        from pokebot_os.owner_playtest import run_owner_playtest

        rep = run_owner_playtest(emb)
        print(f"[pokebot] Owner Playtest: {rep['scenarios_passed']} PASS")
        return 0 if rep["all_passed"] else 1

    if args.cmd == "bench":
        from pokebot_hardware import MuJoCoRobotHAL

        hal = MuJoCoRobotHAL(emb / "build" / f"{args.robot}_metallic_interactive.xml")
        post = hal.run_boot_post()
        print(f"[pokebot] Boot POST: {post.summary}")
        hal.close()
        return 0 if post.passed else 1

    if args.cmd == "verify-cp2":
        from pokebot_training.checkpoint2_rl import verify_checkpoint2_framework

        rep = verify_checkpoint2_framework(emb, record_passed_videos=False)
        print(f"[pokebot] CP2 Ready: {rep['framework_ready_count']} | Strict PASS: {rep['skills_passed']}")
        return 0 if rep["framework_ready_all"] else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
