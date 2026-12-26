"""Authoritative repository path resolution (`pokebot.common.paths`)."""

from __future__ import annotations

from pathlib import Path

DEFAULT_ROBOT_ID: str = "106_hitmonlee"


def repo_root() -> Path:
    """Return the Pokebot repository root directory (`.../Pokebot`)."""
    # src/pokebot/common/paths.py -> parents[3] == repo root
    return Path(__file__).resolve().parents[3]


def config_dir() -> Path:
    return repo_root() / "config"


def embodiments_dir() -> Path:
    return repo_root() / "embodiments"


def default_embodiment_dir(robot_id: str = DEFAULT_ROBOT_ID) -> Path:
    return embodiments_dir() / robot_id


def resolve_mjcf_path(embodiment_dir: str | Path, *, interactive: bool = False) -> Path:
    """Resolve the compiled MuJoCo XML for any embodiment (`build_manifest.json` -> glob fallback)."""
    import json

    emb = Path(embodiment_dir).resolve()
    build_dir = emb / "build"
    manifest = build_dir / "build_manifest.json"
    base_name = ""
    if manifest.exists():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            base_name = str(data.get("mjcf_file") or "").strip()
        except Exception:
            base_name = ""

    base_xml = (build_dir / base_name) if base_name else (build_dir / f"{emb.name}_metallic.xml")
    if not base_xml.exists():
        matches = sorted(p for p in build_dir.glob("*_metallic.xml") if not p.name.endswith("_interactive.xml"))
        if matches:
            base_xml = matches[0]

    if interactive:
        inter = base_xml.with_name(f"{base_xml.stem}_interactive.xml")
        if inter.exists():
            return inter
        matches = sorted(build_dir.glob("*_metallic_interactive.xml"))
        if matches:
            return matches[0]
        return inter
    return base_xml


def docs_dir() -> Path:
    return repo_root() / "docs"


def showcase_root_dir() -> Path:
    return repo_root() / "showcase"


def showcase_dir(robot_id: str = DEFAULT_ROBOT_ID) -> Path:
    return showcase_root_dir() / robot_id


def data_dir() -> Path:
    return repo_root() / "data"


def memory_db_path(robot_id: str = DEFAULT_ROBOT_ID) -> Path:
    p = data_dir() / "memory" / robot_id
    p.mkdir(parents=True, exist_ok=True)
    return p / "memory.sqlite"


def datasets_dir(robot_id: str = DEFAULT_ROBOT_ID) -> Path:
    p = data_dir() / "datasets" / robot_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def telemetry_dir(robot_id: str = DEFAULT_ROBOT_ID) -> Path:
    p = data_dir() / "telemetry" / robot_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def maps_dir(robot_id: str = DEFAULT_ROBOT_ID) -> Path:
    p = data_dir() / "maps" / robot_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def scans_dir() -> Path:
    p = data_dir() / "scans"
    p.mkdir(parents=True, exist_ok=True)
    return p
