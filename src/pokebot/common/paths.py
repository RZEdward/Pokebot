"""Authoritative repository path resolution (`pokebot.common.paths`)."""

from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    """Return the Pokebot repository root directory (`.../Pokebot`)."""
    # src/pokebot/common/paths.py -> parents[3] == repo root
    return Path(__file__).resolve().parents[3]


def config_dir() -> Path:
    return repo_root() / "config"


def embodiments_dir() -> Path:
    return repo_root() / "embodiments"


def default_embodiment_dir(robot_id: str = "hitmonlee_v2") -> Path:
    return embodiments_dir() / robot_id


def docs_dir() -> Path:
    return repo_root() / "docs"
