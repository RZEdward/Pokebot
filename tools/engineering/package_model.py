"""Create and verify a portable MJCF model asset bundle."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from robot_twin.engineering.model_bundle import (
    create_model_bundle,
    verify_model_bundle,
)


def _role_paths(values: list[str], parser: argparse.ArgumentParser) -> dict[str, Path]:
    result = {}
    for value in values:
        role, separator, raw_path = value.partition("=")
        if not separator or not role or not raw_path or role in result:
            parser.error(f"Expected unique ROLE=PATH value, got {value!r}")
        result[role] = Path(raw_path).resolve()
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    create = subparsers.add_parser("create", help="Create a new content snapshot directory")
    create.add_argument("--model", type=Path, required=True)
    create.add_argument("--destination", type=Path, required=True)
    create.add_argument(
        "--source-root", type=Path, help="Containment root; defaults to model directory"
    )
    create.add_argument("--config", action="append", default=[], metavar="ROLE=PATH")
    create.add_argument("--provenance", action="append", default=[], metavar="ROLE=PATH")
    verify = subparsers.add_parser("verify", help="Verify an existing bundle")
    verify.add_argument("bundle", type=Path)
    args = parser.parse_args()
    if args.command == "create":
        manifest = create_model_bundle(
            args.model,
            args.destination,
            source_root=args.source_root,
            config_files=_role_paths(args.config, parser),
            provenance_files=_role_paths(args.provenance, parser),
        )
        print(json.dumps(manifest, indent=2))
    else:
        manifest = verify_model_bundle(args.bundle)
        print(
            json.dumps(
                {"verified": True, "bundle_digest_sha256": manifest["bundle_digest_sha256"]},
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
