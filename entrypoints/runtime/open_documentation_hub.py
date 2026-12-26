"""Refresh and open the single central Pokebot documentation hub (`docs/pokebot.html`).

Usage:
    conda activate pokebot
    python entrypoints/runtime/open_documentation_hub.py
    python entrypoints/runtime/open_documentation_hub.py --no-open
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

from pokebot.interfaces.site_builder import generate_factory_hub_html


def main() -> int:
    parser = argparse.ArgumentParser(description="Refresh and open the central docs/pokebot.html hub")
    parser.add_argument("--robot", default="106_hitmonlee")
    parser.add_argument("--no-open", action="store_true", help="Refresh docs/pokebot.html without launching browser")
    args = parser.parse_args()

    hub = generate_factory_hub_html(REPO_ROOT, embodiment_id=args.robot)
    print(f"[Hub] Refreshed central documentation hub -> {hub}")
    if not args.no_open:
        webbrowser.open(hub.as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
