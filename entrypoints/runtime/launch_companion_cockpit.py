"""Launch the Live Hitmonlee Companion Web Dashboard & QR Provisioning Portal.

Usage:
    conda activate pokebot
    python entrypoints/runtime/launch_companion_cockpit.py
    python entrypoints/runtime/launch_companion_cockpit.py --port 8765 --no-open
"""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch Hitmonlee Live Companion OS Web Dashboard")
    parser.add_argument("--robot", default="106_hitmonlee")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()

    from pokebot.interfaces.companion_web import CompanionAppState, CompanionWebServer

    emb = REPO_ROOT / "embodiments" / args.robot
    state = CompanionAppState(emb, persist_capabilities=True)
    server = CompanionWebServer(state, host=args.host, port=args.port)
    url = f"http://{args.host}:{args.port}"
    print(f"[COMPANION-WEB] Serving Hitmonlee #106 Companion OS Dashboard at {url} (Ctrl+C to stop)")
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.start(background=False)
    except KeyboardInterrupt:
        print("\n[COMPANION-WEB] Shutting down cleanly.")
    finally:
        server.stop()
        state.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
