"""Automated Repo Health, Strict Layer DAG, Cold-Import & Portal Link Gate (`tests/test_repo_health.py`).

Enforces permanent architectural hygiene across the unified `src/pokebot/` repository:
  1. Required top-level, `src/pokebot/*`, and embodiment directory layout (zero dead legacy dirs).
  2. All JSON specs under `embodiments/106_hitmonlee/spec/` and `config/` parse cleanly.
  3. Every Python entrypoint in `entrypoints/` parses cleanly (AST-verified).
  4. Zero `/tmp/`, `Desktop\\`, `C:\\Users\\`, or `_archive/` leaks across `src/`, `entrypoints/`, `tools/`.
  5. Zero stale `pokebot_*` package names or mangled `src/pokebot.<subpkg>` strings in active code/rules/README.
  6. Airtight Layer Import DAG across `pokebot.*` (catches `import`, `from`, relative imports, `__import__`, and `importlib.import_module`!):
       - `common` (L0-Base) -> ZERO sibling `pokebot.*` imports
       - `factory` (Standalone Physical CAD/Build) -> only `common` (ZERO `sim`/`hal`/`hri`/`control`/`autonomy`/`cognition`/`interfaces`/`os`!)
       - `hal` (L0) -> only `common`
       - `hri` (I/O) -> only `common`
       - `control` (L1) -> only `common`, `hal`, `hri`
       - `autonomy` (L2) -> only `common`, `hal`, `hri`, `control`
       - `cognition` (L3/L4) -> only `common`, `hal`, `hri`, `control`, `autonomy`
       - `sim` (Digital Twin/Arenas/RL/Sandbox) -> NEVER `interfaces`, `os`
       - `interfaces` (Web/Docs/Portals) -> NEVER `os`
       - `os` (Top Spine/CLI) -> NEVER `tools`
  7. Cold-subprocess import test for EVERY `pokebot.*` subpackage + critical deep submodules.
  8. Every console script declared in `pyproject.toml` resolves to a valid importable callable + version parity.
  9. Zero broken local relative links (`href` / `src` / `poster`) inside `docs/pokebot.html`.
"""

from __future__ import annotations

import ast
import importlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
POKEBOT_DIR = SRC_DIR / "pokebot"


def _add_ref(refs: set[str], mod_name: str) -> None:
    parts = mod_name.split(".")
    if not parts or not parts[0]:
        return
    refs.add(parts[0])
    if parts[0] == "pokebot" and len(parts) >= 2:
        refs.add(f"pokebot.{parts[1]}")


def _imported_pokebot_subpackages(py_path: Path) -> set[str]:
    """Return ALL top-level and `pokebot.<subpkg>` refs including relative imports, `__import__`, and `importlib`."""
    tree = ast.parse(py_path.read_text(encoding="utf-8-sig"), filename=str(py_path))
    refs: set[str] = set()
    rel_parts = list(py_path.relative_to(SRC_DIR).with_suffix("").parts)
    if rel_parts and rel_parts[-1] == "__init__":
        pkg_parts = rel_parts[:-1]
    else:
        pkg_parts = rel_parts[:-1]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                _add_ref(refs, alias.name)
        elif isinstance(node, ast.ImportFrom):
            resolved = ""
            if node.level and node.level > 0:
                base = pkg_parts[: len(pkg_parts) - (node.level - 1)]
                resolved = ".".join(base + ([node.module] if node.module else []))
                _add_ref(refs, resolved)
            elif node.module:
                resolved = node.module
                _add_ref(refs, resolved)
            if resolved == "pokebot":
                for alias in node.names:
                    if alias.name != "*":
                        _add_ref(refs, f"pokebot.{alias.name}")
        elif isinstance(node, ast.Call):
            fn = node.func
            is_dyn = (isinstance(fn, ast.Name) and fn.id == "__import__") or (
                isinstance(fn, ast.Attribute) and fn.attr == "import_module"
            )
            if is_dyn and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                _add_ref(refs, node.args[0].value)
    return refs


def test_required_top_level_directories_and_clean_embodiment() -> None:
    required = [
        "config",
        "data/memory/106_hitmonlee",
        "data/datasets/106_hitmonlee",
        "data/telemetry/106_hitmonlee",
        "data/maps/106_hitmonlee",
        "data/scans",
        "src/pokebot/common",
        "src/pokebot/hal",
        "src/pokebot/hri",
        "src/pokebot/control",
        "src/pokebot/autonomy",
        "src/pokebot/cognition",
        "src/pokebot/os",
        "src/pokebot/sim/arenas",
        "src/pokebot/sim/training",
        "src/pokebot/factory/concept",
        "src/pokebot/factory/cad",
        "src/pokebot/factory/render",
        "src/pokebot/factory/audit",
        "src/pokebot/factory/export",
        "src/pokebot/interfaces",
        "entrypoints/runtime",
        "entrypoints/training",
        "entrypoints/factory",
        "entrypoints/qa",
        "tools/training",
        "tools/telemetry",
        "tools/learning",
        "tests/repo_health",
        "tests/factory",
        "tests/hal_and_os",
        "tests/control_and_autonomy",
        "tests/cognition_and_sim",
        "tests/learning",
        "docs/architecture",
        "embodiments/106_hitmonlee/spec",
        "showcase/106_hitmonlee",
        ".agents/rules",
        ".agents/workflows",
    ]
    for rel in required:
        assert (REPO_ROOT / rel).is_dir(), f"Missing required repository directory: {rel}"

    assert (REPO_ROOT / "docs" / "architecture" / "repository-health.md").is_file()
    assert (REPO_ROOT / "docs" / "architecture" / "vision-and-architecture.md").is_file()

    # Enforce strict Pokedex-prefixed embodiment naming (NNN_<pokemon_name>, e.g. 106_hitmonlee)
    emb_dirs = [p for p in (REPO_ROOT / "embodiments").iterdir() if p.is_dir()]
    assert emb_dirs, "Expected at least one embodiment directory"
    for ed in emb_dirs:
        assert re.fullmatch(r"\d{3}_[a-z0-9_]+", ed.name), f"Embodiment dir must follow NNN_<name>: {ed.name}"
        assert "_v2" not in ed.name, f"Version suffix forbidden on active embodiment ID: {ed.name}"
        assert not (ed / "irl_demos").exists(), f"Redundant irl_demos/ forbidden inside {ed} (use root showcase/{ed.name}/05_irl_demos/)"
        assert not (ed / "showcase").exists(), f"showcase/ must live at repo root showcase/{ed.name}/, not inside {ed}"
        assert not (ed / "_archive").exists(), f"_archive/ forbidden inside active embodiment {ed} (move to root _archive/)"

    # Enforce clean directory roots & approved subfolder allowlists
    docs_root_files = {p.name for p in (REPO_ROOT / "docs").iterdir() if p.is_file()}
    assert docs_root_files <= {"pokebot.html", "README.md"}, f"Unexpected loose files in docs/ root: {docs_root_files}"
    docs_root_dirs = {p.name for p in (REPO_ROOT / "docs").iterdir() if p.is_dir()}
    assert docs_root_dirs <= {"architecture", "assets", "decisions", "factory", "hardware", "learning", "training"}, (
        f"Unexpected subfolder in docs/: {docs_root_dirs}"
    )
    assert not any(d.startswith("_") for d in docs_root_dirs), f"Underscore-prefixed dir forbidden in docs/: {docs_root_dirs}"

    data_root_files = {p.name for p in (REPO_ROOT / "data").iterdir() if p.is_file()}
    assert data_root_files <= {"README.md"}, f"Unexpected loose files in data/ root: {data_root_files}"
    data_root_dirs = {p.name for p in (REPO_ROOT / "data").iterdir() if p.is_dir()}
    assert data_root_dirs == {"datasets", "maps", "memory", "scans", "telemetry"}, (
        f"Unexpected data/ domain folders: {data_root_dirs}"
    )
    for per_robot_domain in ("datasets", "maps", "memory", "telemetry"):
        dom_dir = REPO_ROOT / "data" / per_robot_domain
        loose_dom = [p.name for p in dom_dir.iterdir() if p.is_file()]
        assert not loose_dom, f"Loose files in data/{per_robot_domain}/ must be partitioned under <robot_id>/: {loose_dom}"
        for sub in dom_dir.iterdir():
            if sub.is_dir():
                assert re.fullmatch(r"\d{3}_[a-z0-9_]+", sub.name), (
                    f"data/{per_robot_domain}/ subfolder must match NNN_<robot_name>: {sub.name}"
                )

    approved_subfolders = {
        "entrypoints": {"runtime", "training", "factory", "qa"},
        "tools": {"training", "telemetry", "learning"},
        "tests": {"repo_health", "factory", "hal_and_os", "control_and_autonomy", "cognition_and_sim", "learning"},
    }
    for structured_root, allowed_dirs in approved_subfolders.items():
        loose = [p.name for p in (REPO_ROOT / structured_root).iterdir() if p.is_file() and p.name != "README.md"]
        assert not loose, f"Unexpected loose files in {structured_root}/ root (must live in domain subfolders): {loose}"
        actual_dirs = {p.name for p in (REPO_ROOT / structured_root).iterdir() if p.is_dir() and p.name != "__pycache__"}
        assert actual_dirs <= allowed_dirs, f"Unapproved subfolders in {structured_root}/: {actual_dirs - allowed_dirs}"

    # Enforce strict <robot_id>__<env>__<renderer>__<subject>.<ext> naming across root showcase/<robot_id>/
    allowed_sc_dirs = {"01_hero_renders", "02_programmed_actions", "03_rl_and_replays", "04_sandbox_and_interfaces", "05_irl_demos"}
    sc_base = REPO_ROOT / "showcase"
    assert sc_base.is_dir(), "Missing root showcase/ directory"
    for sc_root in [p for p in sc_base.iterdir() if p.is_dir()]:
        assert re.fullmatch(r"\d{3}_[a-z0-9_]+", sc_root.name), f"showcase/ subfolder must match NNN_<name>: {sc_root.name}"
        sc_dirs = {p.name for p in sc_root.iterdir() if p.is_dir()}
        assert sc_dirs <= allowed_sc_dirs, f"Unapproved showcase subfolders in {sc_root}: {sc_dirs - allowed_sc_dirs}"
        for media in sc_root.rglob("*"):
            if media.is_file() and media.suffix.lower() in (".png", ".jpg", ".mp4", ".webm"):
                parts = media.stem.split("__")
                assert len(parts) == 4 and parts[0] == sc_root.name, (
                    f"Showcase media must match <robot_id>__<env>__<renderer>__<subject>.<ext>: {media.name}"
                )

    for dead in (
        "src/pokebot_hardware",
        "src/pokebot_runtime",
        "src/pokebot_brain",
        "src/pokebot_web",
        "src/pokebot_os",
        "src/pokebot_factory",
        "src/pokebot_training",
        "src/robot_twin",
        "src/hitmonlee_sim.egg-info",
        "embodiments/hitmonlee_v2",
    ):
        assert not (REPO_ROOT / dead).exists(), f"Dead legacy directory should be removed: {dead}"


def test_all_config_and_spec_jsons_are_valid() -> None:
    for folder in (REPO_ROOT / "config", REPO_ROOT / "embodiments" / "106_hitmonlee" / "spec"):
        jsons = sorted(folder.glob("*.json"))
        assert len(jsons) >= 1, f"Expected JSON configs in {folder}"
        for jp in jsons:
            data = json.loads(jp.read_text(encoding="utf-8"))
            assert isinstance(data, (dict, list)), f"Invalid JSON root in {jp}"


def test_all_entrypoints_parse_cleanly() -> None:
    verb_pat = re.compile(r"^(?:launch|open|run|verify|render|export|train|benchmark)_[a-z0-9_]+\.py$")
    ep_dir = REPO_ROOT / "entrypoints"
    py_files = sorted(p for p in ep_dir.rglob("*.py") if "__pycache__" not in p.parts)
    assert len(py_files) >= 12, "Expected categorized entrypoint launchers in entrypoints/<domain>/"
    for pf in py_files:
        assert verb_pat.match(pf.name), f"Entrypoint must follow <verb>_<target>.py: {pf}"
        ast.parse(pf.read_text(encoding="utf-8-sig"), filename=str(pf))

    tools_dir = REPO_ROOT / "tools"
    tool_files = sorted(p for p in tools_dir.rglob("*.py") if "__pycache__" not in p.parts)
    assert len(tool_files) >= 4, "Expected categorized engineering utilities in tools/<domain>/"
    for pf in tool_files:
        assert verb_pat.match(pf.name), f"Tool script must follow <verb>_<target>.py: {pf}"
        ast.parse(pf.read_text(encoding="utf-8-sig"), filename=str(pf))


def test_no_tmp_desktop_user_or_archive_leaks() -> None:
    forbidden = ("/tmp/", "\\tmp\\", "Desktop\\", "C:\\Users\\", "C:/Users/", "embodiments/hitmonlee_v2", "embodiments\\hitmonlee_v2")
    for folder in (SRC_DIR, REPO_ROOT / "entrypoints", REPO_ROOT / "tools", REPO_ROOT / "tests"):
        if not folder.exists():
            continue
        for pf in folder.rglob("*.py"):
            if "_archive" in pf.parts or "__pycache__" in pf.parts or pf.name == "test_repo_health.py":
                continue
            text = pf.read_text(encoding="utf-8-sig", errors="ignore")
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                for bad in forbidden:
                    assert bad.lower() not in stripped.lower(), f"Forbidden leak '{bad}' found in {pf}: {stripped}"
                assert not re.search(r"""["'/\\]_archive["'/\\]""", stripped), (
                    f"Active code/tests must not reference _archive/: {pf}: {stripped}"
                )


def test_no_stale_legacy_package_names_or_mangled_paths() -> None:
    legacy_pat = re.compile(r"\bpokebot_(?:hardware|runtime|brain|web|os|factory|training)\b")
    mangled_pat = re.compile(r"\bpokebot\.[a-z_]+/")
    targets: list[Path] = []
    for folder in (SRC_DIR / "pokebot", REPO_ROOT / "entrypoints", REPO_ROOT / "tools", REPO_ROOT / ".agents"):
        if folder.exists():
            targets.extend(p for p in folder.rglob("*") if p.is_file() and p.suffix in (".py", ".md") and "__pycache__" not in p.parts)
    for active_doc in (
        REPO_ROOT / "README.md",
        REPO_ROOT / "AGENTS.md",
        REPO_ROOT / "docs" / "architecture/vision-and-architecture.md",
        REPO_ROOT / "docs" / "factory" / "README.md",
        REPO_ROOT / "docs" / "factory" / "physical-build-pipeline.md",
    ):
        if active_doc.exists():
            targets.append(active_doc)
    for p in targets:
        txt = p.read_text(encoding="utf-8-sig", errors="ignore")
        assert not legacy_pat.search(txt), f"Stale legacy pokebot_* name found in {p}"
        assert not mangled_pat.search(txt), f"Mangled pokebot.<subpkg>/ path found in {p}"


def test_strict_full_layer_import_dag() -> None:
    """Enforce airtight one-way dependency DAG across `src/pokebot/` (zero cycles, zero __import__ bypasses)."""
    rules: dict[str, tuple[str, ...]] = {
        "common": (
            "pokebot.hal", "pokebot.hri", "pokebot.control", "pokebot.autonomy",
            "pokebot.cognition", "pokebot.sim", "pokebot.factory", "pokebot.interfaces", "pokebot.os", "tools",
        ),
        "factory": (
            "pokebot.hal", "pokebot.hri", "pokebot.control", "pokebot.autonomy",
            "pokebot.cognition", "pokebot.sim", "pokebot.interfaces", "pokebot.os", "tools",
        ),
        "hal": (
            "pokebot.hri", "pokebot.control", "pokebot.autonomy",
            "pokebot.cognition", "pokebot.sim", "pokebot.factory", "pokebot.interfaces", "pokebot.os", "tools",
        ),
        "hri": (
            "pokebot.hal", "pokebot.control", "pokebot.autonomy",
            "pokebot.cognition", "pokebot.sim", "pokebot.factory", "pokebot.interfaces", "pokebot.os", "tools",
        ),
        "control": (
            "pokebot.autonomy", "pokebot.cognition", "pokebot.sim", "pokebot.factory",
            "pokebot.interfaces", "pokebot.os", "tools",
        ),
        "autonomy": (
            "pokebot.cognition", "pokebot.sim", "pokebot.factory",
            "pokebot.interfaces", "pokebot.os", "tools",
        ),
        "cognition": (
            "pokebot.sim", "pokebot.factory", "pokebot.interfaces", "pokebot.os", "tools",
        ),
        "sim": (
            "pokebot.interfaces", "pokebot.os", "tools",
        ),
        "interfaces": (
            "pokebot.os", "tools",
        ),
        "os": (
            "tools",
        ),
    }
    for subpkg, forbidden in rules.items():
        sub_dir = POKEBOT_DIR / subpkg
        assert sub_dir.is_dir(), f"Missing subpackage src/pokebot/{subpkg}"
        for pf in sub_dir.rglob("*.py"):
            if "__pycache__" in pf.parts:
                continue
            refs = _imported_pokebot_subpackages(pf)
            for bad in forbidden:
                assert bad not in refs, f"Layer DAG violation: pokebot/{subpkg}/{pf.name} imports {bad}!"


def test_every_top_level_package_cold_imports_cleanly_in_fresh_process() -> None:
    """Catch any hidden circular import crash by cold-importing every `pokebot.*` subpackage & key CLI/module."""
    packages = (
        "pokebot",
        "pokebot.common",
        "pokebot.hal",
        "pokebot.hal.sim_to_real",
        "pokebot.hri",
        "pokebot.control",
        "pokebot.autonomy",
        "pokebot.cognition",
        "pokebot.sim",
        "pokebot.sim.sandbox_arena",
        "pokebot.sim.arenas.photoreal",
        "pokebot.sim.training.cli",
        "pokebot.factory",
        "pokebot.factory.cli",
        "pokebot.factory.export.isaac_usd",
        "pokebot.interfaces",
        "pokebot.interfaces.site_builder",
        "pokebot.os",
        "pokebot.os.cli",
    )
    for pkg in packages:
        proc = subprocess.run(
            [sys.executable, "-c", f"import {pkg}"],
            capture_output=True,
            text=True,
            timeout=25,
        )
        assert proc.returncode == 0, f"Cold import failed for '{pkg}': {proc.stderr}"


def test_pyproject_console_scripts_and_version_parity() -> None:
    import pokebot

    raw = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert raw["project"]["version"] == pokebot.__version__
    scripts = raw.get("project", {}).get("scripts", {})
    assert "pokebot" in scripts and "pokebot-factory" in scripts and "pokebot-training" in scripts
    for name, target in scripts.items():
        mod_name, attr = target.split(":")
        mod = importlib.import_module(mod_name)
        fn = getattr(mod, attr, None)
        assert callable(fn), f"Console script '{name}' -> '{target}' is not callable"


def test_docs_pokebot_has_zero_broken_relative_links() -> None:
    idx_p = REPO_ROOT / "docs" / "pokebot.html"
    assert idx_p.exists(), "Missing docs/pokebot.html"
    html_txt = idx_p.read_text(encoding="utf-8")
    refs = re.findall(r'(?:href|src|poster)="([^"]+)"', html_txt)
    assert len(refs) >= 5
    for ref in refs:
        if ref.startswith(("http://", "https://", "#", "mailto:", "javascript:", "data:")):
            continue
        clean = ref.split("?", 1)[0].split("#", 1)[0]
        if not clean:
            continue
        target = (idx_p.parent / clean).resolve()
        assert target.exists(), f"Broken relative link in docs/pokebot.html: '{ref}' -> {target}"
