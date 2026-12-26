"""Automated Repo Health, Layer DAG, Console-Script & Portal Link Gate (`tests/test_repo_health.py`).

Enforces permanent architectural hygiene across the entire Pokebot repository:
  1. Required top-level & embodiment directory layout (no empty dead legacy dirs).
  2. All JSON specs under `embodiments/hitmonlee_v2/spec/` and `config/` parse cleanly.
  3. Every Python entrypoint in `entrypoints/` parses cleanly (AST-verified).
  4. Zero `/tmp/`, `Desktop\\`, `C:\\Users\\`, or `_archive/` import leaks in active source code.
  5. Full strict Layer Import DAG:
       - `pokebot_hardware` (L0) -> NEVER `pokebot_runtime`, `pokebot_brain`, `pokebot_web`, `pokebot_os`
       - `pokebot_runtime` (L1/L2) -> NEVER `pokebot_brain`, `pokebot_web`, `pokebot_os`
       - `pokebot_brain` (L3/L4) -> NEVER `pokebot_web`, `pokebot_os`
       - `pokebot_factory` -> NEVER `pokebot_brain`, `pokebot_web`, `pokebot_os`
  6. Every console script declared in `pyproject.toml` resolves to a valid importable callable.
  7. Zero broken local relative links (`href` / `src`) inside `docs/index.html`.
"""

from __future__ import annotations

import ast
import importlib
import json
import re
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"


def _imported_top_packages(py_path: Path) -> set[str]:
    tree = ast.parse(py_path.read_text(encoding="utf-8-sig"), filename=str(py_path))
    pkgs: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                pkgs.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            pkgs.add(node.module.split(".")[0])
    return pkgs


def test_required_top_level_directories_and_clean_embodiment() -> None:
    required = [
        "config",
        "src/pokebot_factory",
        "src/pokebot_hardware",
        "src/pokebot_runtime",
        "src/pokebot_brain",
        "src/pokebot_os",
        "src/pokebot_training",
        "src/pokebot_web",
        "src/robot_twin",
        "entrypoints",
        "tools",
        "tests",
        "docs",
        "embodiments/hitmonlee_v2/spec",
        ".agents/rules",
        ".agents/workflows",
    ]
    for rel in required:
        assert (REPO_ROOT / rel).is_dir(), f"Missing required repository directory: {rel}"

    # No dead empty legacy directories inside hitmonlee_v2
    for dead in ("embodiments/hitmonlee_v2/cad", "embodiments/hitmonlee_v2/build/policies"):
        p = REPO_ROOT / dead
        if p.exists():
            assert any(p.rglob("*")), f"Dead empty legacy directory should be removed: {dead}"


def test_all_config_and_spec_jsons_are_valid() -> None:
    for folder in (REPO_ROOT / "config", REPO_ROOT / "embodiments" / "hitmonlee_v2" / "spec"):
        jsons = sorted(folder.glob("*.json"))
        assert len(jsons) >= 1, f"Expected JSON configs in {folder}"
        for jp in jsons:
            data = json.loads(jp.read_text(encoding="utf-8"))
            assert isinstance(data, (dict, list)), f"Invalid JSON root in {jp}"


def test_all_entrypoints_parse_cleanly() -> None:
    ep_dir = REPO_ROOT / "entrypoints"
    py_files = sorted(ep_dir.glob("*.py"))
    assert len(py_files) >= 8, "Expected clean entrypoint launchers in entrypoints/"
    for pf in py_files:
        ast.parse(pf.read_text(encoding="utf-8-sig"), filename=str(pf))


def test_no_tmp_desktop_user_or_archive_leaks_in_src() -> None:
    forbidden = ("/tmp/", "\\tmp\\", "Desktop\\", "C:\\Users\\", "C:/Users/", "_archive.")
    for pf in SRC_DIR.rglob("*.py"):
        if "_archive" in pf.parts or "__pycache__" in pf.parts:
            continue
        text = pf.read_text(encoding="utf-8-sig", errors="ignore")
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            for bad in forbidden:
                assert bad.lower() not in stripped.lower(), f"Forbidden leak '{bad}' found in {pf}: {stripped}"


def test_strict_full_layer_import_dag() -> None:
    """Enforce strict one-way architectural dependency DAG (including pokebot_web never importing pokebot_os)."""
    rules: dict[str, tuple[str, ...]] = {
        "pokebot_hardware": ("pokebot_factory", "pokebot_training", "pokebot_runtime", "pokebot_brain", "pokebot_web", "pokebot_os", "tools"),
        "pokebot_runtime": ("pokebot_brain", "pokebot_web", "pokebot_os", "tools"),
        "pokebot_brain": ("pokebot_web", "pokebot_os", "tools"),
        "pokebot_web": ("pokebot_os", "tools"),
        "pokebot_factory": ("pokebot_brain", "pokebot_web", "pokebot_os", "tools"),
        "pokebot_os": ("tools",),
    }
    for pkg_name, forbidden in rules.items():
        pkg_dir = SRC_DIR / pkg_name
        if not pkg_dir.exists():
            continue
        for pf in pkg_dir.rglob("*.py"):
            if "__pycache__" in pf.parts:
                continue
            pkgs = _imported_top_packages(pf)
            for bad in forbidden:
                assert bad not in pkgs, f"Layer DAG violation: {pkg_name}/{pf.name} imports {bad}!"


def test_every_top_level_package_cold_imports_cleanly_in_fresh_process() -> None:
    """Catch any hidden circular import crash by cold-importing each package in an isolated subprocess."""
    import subprocess
    import sys

    for pkg in ("pokebot_hardware", "pokebot_runtime", "pokebot_brain", "pokebot_web", "pokebot_os", "pokebot_training", "robot_twin"):
        proc = subprocess.run(
            [sys.executable, "-c", f"import {pkg}"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert proc.returncode == 0, f"Cold import failed for '{pkg}': {proc.stderr}"


def test_pyproject_console_scripts_resolve() -> None:
    raw = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    scripts = raw.get("project", {}).get("scripts", {})
    assert "pokebot" in scripts and "pokebot-factory" in scripts
    for name, target in scripts.items():
        mod_name, attr = target.split(":")
        mod = importlib.import_module(mod_name)
        fn = getattr(mod, attr, None)
        assert callable(fn), f"Console script '{name}' -> '{target}' is not callable"


def test_docs_index_has_zero_broken_relative_links() -> None:
    idx_p = REPO_ROOT / "docs" / "index.html"
    assert idx_p.exists(), "Missing docs/index.html"
    html_txt = idx_p.read_text(encoding="utf-8")
    refs = re.findall(r'(?:href|src)="([^"]+)"', html_txt)
    assert len(refs) >= 5
    for ref in refs:
        if ref.startswith(("http://", "https://", "#", "mailto:", "javascript:", "data:")):
            continue
        clean = ref.split("?", 1)[0].split("#", 1)[0]
        if not clean:
            continue
        target = (idx_p.parent / clean).resolve()
        assert target.exists(), f"Broken relative link in docs/index.html: '{ref}' -> {target}"
