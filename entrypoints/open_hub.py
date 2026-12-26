"""Refresh all 4 Pokebot HTML portals and open the central docs/index.html hub in your browser.

Usage:
    conda activate pokebot
    python entrypoints/open_hub.py
    python entrypoints/open_hub.py --no-open
"""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pokebot.interfaces.pipeline_guide import generate_pipeline_html
from pokebot.interfaces.site_builder import generate_factory_hub_html
from pokebot.interfaces.training_portal import generate_training_dashboard_html
from pokebot.interfaces.visual_review import generate_visual_review_html


def main() -> int:
    parser = argparse.ArgumentParser(description="Refresh all 4 HTML portals and open docs/index.html")
    parser.add_argument("--robot", default="hitmonlee_v2")
    parser.add_argument("--no-open", action="store_true", help="Refresh HTMLs without launching browser")
    args = parser.parse_args()

    emb = REPO_ROOT / "embodiments" / args.robot
    generate_visual_review_html(emb, extra_out_html=REPO_ROOT / "docs" / "design" / "v2-metallic" / "visual-review.html")
    generate_pipeline_html(emb, REPO_ROOT / "docs" / "factory" / "physical-build-pipeline.html")
    generate_training_dashboard_html(emb, REPO_ROOT / "docs" / "training" / "training-dashboard.html")
    hub = generate_factory_hub_html(REPO_ROOT, embodiment_id=emb.name)
    print(f"[Hub] Refreshed all 4 portals -> {hub}")
    if not args.no_open:
        webbrowser.open(hub.as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
