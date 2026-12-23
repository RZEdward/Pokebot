"""Content-verified, portable snapshots of an MJCF model and its file assets.

The bundle is a reproducible input snapshot, not a certification or training approval.
Only file-backed MJCF dependencies are bundled; unsupported file-reference patterns fail
closed so a successful bundle cannot silently omit a dependency.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import Any

from robot_twin.engineering.artifacts import load_evidence_json

SCHEMA_VERSION = 1
MANIFEST_NAME = "model_bundle.json"
_KNOWN_FILE_ELEMENTS = {"include", "mesh", "hfield", "texture", "skin"}
_ASSET_DIR_ELEMENTS = {"mesh", "hfield", "skin"}


class ModelBundleError(ValueError):
    """An MJCF dependency cannot be safely represented by this bundle format."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()


def _bundle_digest(manifest: Mapping[str, Any]) -> str:
    """Hash model identity and role semantics as well as all file contents."""
    semantic_fields = (
        "schema_version",
        "bundle_kind",
        "model_entrypoint",
        "files",
        "config_files",
        "embodiment_provenance",
        "embodiment_authority",
    )
    canonical = {key: manifest[key] for key in semantic_fields}
    return hashlib.sha256(_json_bytes(canonical)).hexdigest()


def _relative_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise ModelBundleError(f"Dependency escapes source root: {path}") from exc


def _checked_relative_name(raw: str, *, kind: str) -> PurePosixPath:
    # MuJoCo permits absolute paths and URIs; immutable portable bundles intentionally do not.
    if not raw or "\x00" in raw or "://" in raw:
        raise ModelBundleError(f"Unsupported {kind} path: {raw!r}")
    normalized = raw.replace("\\", "/")
    if normalized.startswith(("/", "//")) or (len(normalized) >= 2 and normalized[1] == ":"):
        raise ModelBundleError(f"Absolute {kind} paths are not portable: {raw!r}")
    candidate = PurePosixPath(normalized)
    if any(part in ("", ".") for part in candidate.parts):
        # `.` is harmless, but canonicalizing it simplifies the manifest.
        candidate = PurePosixPath(*(part for part in candidate.parts if part not in ("", ".")))
    if not candidate.parts or candidate.is_absolute():
        raise ModelBundleError(f"Unsafe {kind} path: {raw!r}")
    return candidate


def _compiler_settings(elements: list[ET.Element]) -> tuple[str, str]:
    """Apply expanded MJCF global compiler path settings in document order."""
    meshdir = texturedir = "."
    strip_path = False
    for element in elements:
        if element.tag.rsplit("}", 1)[-1] != "compiler":
            continue
        if "strippath" in element.attrib:
            strip_path = element.get("strippath", "false").lower() == "true"
        assetdir = element.get("assetdir")
        if assetdir is not None:
            meshdir = texturedir = assetdir
        if "meshdir" in element.attrib:
            meshdir = element.attrib["meshdir"]
        if "texturedir" in element.attrib:
            texturedir = element.attrib["texturedir"]
    if strip_path:
        raise ModelBundleError("compiler strippath=true is unsupported by portable bundles")
    dirs = []
    for label, value in (("meshdir", meshdir), ("texturedir", texturedir)):
        if "://" in value or Path(value).is_absolute() or value.startswith(("\\\\", "//")):
            raise ModelBundleError(f"Absolute/URI compiler {label} is unsupported: {value!r}")
        dirs.append(value.replace("\\", "/"))
    return dirs[0], dirs[1]


def _add_file(
    raw: str,
    *,
    base_dir: Path,
    source_root: Path,
    kind: str,
    files: dict[str, Path],
) -> Path:
    relative = _checked_relative_name(raw, kind=kind)
    candidate = (base_dir.joinpath(*relative.parts)).resolve()
    _relative_path(candidate, source_root)
    if not candidate.is_file():
        raise ModelBundleError(f"Missing {kind} dependency: {candidate}")
    rel = _relative_path(candidate, source_root)
    previous = files.get(rel)
    if previous is not None and previous != candidate:
        raise ModelBundleError(f"Conflicting dependency path: {rel}")
    files[rel] = candidate
    return candidate


def discover_dependencies(model_xml: Path, source_root: Path) -> tuple[str, dict[str, Path]]:
    """Discover XML includes and supported file-backed MJCF assets.

    Asset file paths use the effective global compiler directories after include expansion.
    Includes resolve relative to the XML file containing each include.
    """
    source_root = source_root.resolve()
    model_xml = model_xml.resolve()
    model_rel = _relative_path(model_xml, source_root)
    files: dict[str, Path] = {model_rel: model_xml}
    active: list[Path] = []
    visited: set[Path] = set()
    expanded_elements: list[ET.Element] = []

    def visit(xml_path: Path) -> None:
        xml_path = xml_path.resolve()
        if xml_path in active:
            chain = " -> ".join(path.name for path in [*active, xml_path])
            raise ModelBundleError(f"Cyclic MJCF include detected: {chain}")
        if xml_path in visited:
            raise ModelBundleError(f"MJCF include appears more than once: {xml_path}")
        _relative_path(xml_path, source_root)
        try:
            root = ET.parse(xml_path).getroot()
        except (ET.ParseError, OSError) as exc:
            raise ModelBundleError(f"Cannot parse MJCF XML {xml_path}: {exc}") from exc
        active.append(xml_path)

        def expand(element: ET.Element) -> None:
            tag = element.tag.rsplit("}", 1)[-1]
            raw_file = element.get("file")
            if tag == "include":
                if raw_file is None:
                    raise ModelBundleError(f"<include> missing file attribute in {xml_path}")
                dependency = _add_file(
                    raw_file,
                    base_dir=xml_path.parent,
                    source_root=source_root,
                    kind="include",
                    files=files,
                )
                visit(dependency)
                return
            if raw_file is not None and tag not in _KNOWN_FILE_ELEMENTS:
                raise ModelBundleError(
                    f"Unsupported file-backed MJCF element <{tag}> at {xml_path}"
                )
            # Plugin schemas may consume file resources through custom attributes.
            if (tag == "plugin" or tag.startswith("plugin/")) and any(
                key.lower() in {"file", "path", "resource", "asset"} for key in element.attrib
            ):
                raise ModelBundleError("Plugin file resources are unsupported by model bundles")
            expanded_elements.append(element)
            for child in element:
                expand(child)

        for child in root:
            expand(child)
        active.pop()
        visited.add(xml_path)

    visit(model_xml)
    meshdir, texturedir = _compiler_settings(expanded_elements)
    for element in expanded_elements:
        tag = element.tag.rsplit("}", 1)[-1]
        raw_file = element.get("file")
        if raw_file is None or tag not in _KNOWN_FILE_ELEMENTS - {"include"}:
            continue
        directory = texturedir if tag == "texture" else meshdir
        rel_dir = (
            _checked_relative_name(directory, kind=f"compiler {tag} directory")
            if directory not in ("", ".")
            else PurePosixPath()
        )
        _add_file(
            raw_file,
            base_dir=model_xml.parent.joinpath(*rel_dir.parts),
            source_root=source_root,
            kind=tag,
            files=files,
        )
    return model_rel, files


def create_model_bundle(
    model_xml: Path,
    destination: Path,
    *,
    source_root: Path | None = None,
    config_files: Mapping[str, Path] | None = None,
    provenance_files: Mapping[str, Path] | None = None,
) -> dict[str, Any]:
    """Create a new bundle directory atomically; existing destinations are never replaced."""
    model_xml = Path(model_xml).resolve()
    source_root = Path(source_root).resolve() if source_root else model_xml.parent
    destination = Path(destination).resolve()
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite model bundle: {destination}")
    model_rel, dependencies = discover_dependencies(model_xml, source_root)
    role_files: dict[str, dict[str, str]] = {"config": {}, "provenance": {}}
    extras: dict[str, Path] = {}
    for group, rows in (("config", config_files or {}), ("provenance", provenance_files or {})):
        for role, path in rows.items():
            if not role or role in role_files[group]:
                raise ModelBundleError(f"Invalid or duplicate {group} role: {role!r}")
            source = Path(path).resolve()
            rel = _relative_path(source, source_root)
            if not source.is_file():
                raise ModelBundleError(f"Missing {group} file: {source}")
            previous = extras.get(rel)
            if previous is not None and previous != source:
                raise ModelBundleError(f"Conflicting {group} path: {rel}")
            extras[rel] = source
            role_files[group][role] = rel
    dependencies.update(extras)

    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_prefix = f".{destination.name}."
    temp = Path(tempfile.mkdtemp(prefix=temp_prefix, dir=destination.parent)).resolve()
    if temp.parent != destination.parent or not temp.name.startswith(temp_prefix):
        raise ModelBundleError("Temporary bundle directory is outside its guarded parent")
    try:
        copied_hashes: dict[str, str] = {}
        for rel, source in sorted(dependencies.items()):
            target = temp.joinpath(*PurePosixPath(rel).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            source_before = sha256_file(source)
            shutil.copy2(source, target)
            copied_hash = sha256_file(target)
            source_after = sha256_file(source)
            if source_before != copied_hash or source_after != copied_hash:
                raise ModelBundleError(f"Source changed while bundling: {rel}")
            copied_hashes[rel] = copied_hash
        entries = [
            {
                "path": rel,
                "sha256": copied_hashes[rel],
                "size_bytes": temp.joinpath(*PurePosixPath(rel).parts).stat().st_size,
            }
            for rel in sorted(dependencies)
        ]
        manifest: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "bundle_kind": "mujoco_mjcf_asset_snapshot",
            "model_entrypoint": model_rel,
            "files": entries,
            "config_files": role_files["config"],
            "embodiment_provenance": role_files["provenance"],
            "embodiment_authority": "UNVERIFIED_PROVENANCE_ONLY",
            "notes": [
                "Content snapshot only; this manifest does not approve training or certify a physical embodiment.",
                "MJCF file-backed mesh, heightfield, skin, texture, and include dependencies are bundled.",
                "Unsupported/plugin file resources and absolute/escaping paths are rejected.",
            ],
        }
        manifest["bundle_digest_sha256"] = _bundle_digest(manifest)
        (temp / MANIFEST_NAME).write_bytes(_json_bytes(manifest))
        os.replace(temp, destination)
        return manifest
    except BaseException:
        if temp.parent == destination.parent and temp.name.startswith(temp_prefix):
            shutil.rmtree(temp, ignore_errors=True)
        raise


def verify_model_bundle(bundle_dir: Path, *, reject_unlisted_files: bool = True) -> dict[str, Any]:
    """Verify every bundled file and the canonical aggregate digest; raise on any mismatch."""
    bundle_dir = Path(bundle_dir).resolve()
    manifest_path = bundle_dir / MANIFEST_NAME
    try:
        manifest = load_evidence_json(manifest_path)
    except (OSError, ValueError) as exc:
        raise ModelBundleError(f"Cannot read bundle manifest: {exc}") from exc
    if not isinstance(manifest, dict):
        raise ModelBundleError("Bundle manifest root must be a JSON object")
    schema_version = manifest.get("schema_version")
    if (
        not isinstance(schema_version, int)
        or isinstance(schema_version, bool)
        or schema_version != SCHEMA_VERSION
    ):
        raise ModelBundleError(
            f"Unsupported model bundle schema: {manifest.get('schema_version')!r}"
        )
    if manifest.get("bundle_kind") != "mujoco_mjcf_asset_snapshot":
        raise ModelBundleError("Unsupported bundle kind")
    if manifest.get("embodiment_authority") != "UNVERIFIED_PROVENANCE_ONLY":
        raise ModelBundleError("Bundle authority must remain UNVERIFIED_PROVENANCE_ONLY")
    if not isinstance(manifest.get("model_entrypoint"), str):
        raise ModelBundleError("Model entrypoint must be a relative path string")
    for role_map_name in ("config_files", "embodiment_provenance"):
        if not isinstance(manifest.get(role_map_name), dict):
            raise ModelBundleError(f"{role_map_name} must be a JSON object")
    if not isinstance(manifest.get("bundle_digest_sha256"), str):
        raise ModelBundleError("Bundle aggregate digest must be a string")
    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries:
        raise ModelBundleError("Bundle manifest must list at least one file")
    seen: set[str] = set()
    expected_paths: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise ModelBundleError("Invalid file entry in bundle manifest")
        rel = _checked_relative_name(entry["path"], kind="manifest")
        rel_text = rel.as_posix()
        if rel_text in seen:
            raise ModelBundleError(f"Duplicate bundle path: {rel_text}")
        seen.add(rel_text)
        path = bundle_dir.joinpath(*rel.parts).resolve()
        _relative_path(path, bundle_dir)
        if not path.is_file():
            raise ModelBundleError(f"Missing bundled file: {rel_text}")
        digest = sha256_file(path)
        if digest != entry.get("sha256"):
            raise ModelBundleError(f"Hash mismatch for bundled file: {rel_text}")
        size = path.stat().st_size
        if size != entry.get("size_bytes"):
            raise ModelBundleError(f"Size mismatch for bundled file: {rel_text}")
        expected_paths.add(rel_text)
    manifest["files"] = sorted(entries, key=lambda row: row["path"])
    if _bundle_digest(manifest) != manifest.get("bundle_digest_sha256"):
        raise ModelBundleError("Bundle aggregate digest mismatch")
    raw_entrypoint = manifest["model_entrypoint"]
    model_entrypoint = _checked_relative_name(raw_entrypoint, kind="entrypoint").as_posix()
    if model_entrypoint not in expected_paths:
        raise ModelBundleError("Model entrypoint is not included in the bundle file list")
    for role_map_name in ("config_files", "embodiment_provenance"):
        role_map = manifest[role_map_name]
        for role, raw_path in role_map.items():
            if not isinstance(role, str) or not role or not isinstance(raw_path, str):
                raise ModelBundleError(f"Invalid role mapping in {role_map_name}")
            role_path = _checked_relative_name(raw_path, kind=role_map_name).as_posix()
            if role_path not in expected_paths:
                raise ModelBundleError(f"{role_map_name} path is not bundled: {role_path}")
    if reject_unlisted_files:
        actual_paths = {
            path.relative_to(bundle_dir).as_posix()
            for path in bundle_dir.rglob("*")
            if path.is_file() and path != manifest_path
        }
        unexpected = actual_paths - expected_paths
        if unexpected:
            raise ModelBundleError(f"Unlisted files in bundle: {sorted(unexpected)}")
    return manifest


def verify_run_model_bundle(run_dir: Path, run_manifest: Mapping[str, Any]) -> Path | None:
    """Resolve a bundled run's model after verifying its assets and runtime config."""
    run_dir = run_dir.resolve()
    bundle_dir = run_dir / "model_bundle"
    digest = run_manifest.get("model_bundle_digest_sha256")
    if digest is None and not bundle_dir.exists():
        return None
    if not isinstance(digest, str) or not digest:
        raise ModelBundleError("Bundled run is missing its recorded model bundle digest")
    if not bundle_dir.resolve().is_relative_to(run_dir):
        raise ModelBundleError("Run model bundle must be contained in the run directory")
    bundle = verify_model_bundle(bundle_dir)
    if bundle["bundle_digest_sha256"] != digest:
        raise ModelBundleError("Run model bundle digest does not match run.json")
    model = (bundle_dir / bundle["model_entrypoint"]).resolve()
    if sha256_file(model) != run_manifest.get("run_model_sha256"):
        raise ModelBundleError("Bundled model entrypoint does not match run.json")
    snapshot = run_dir / "robot_config_snapshot.json"
    try:
        if sha256_file(snapshot) != run_manifest.get("run_config_snapshot_sha256"):
            raise ModelBundleError("Runtime config snapshot does not match run.json")
        config = load_evidence_json(snapshot)
    except (OSError, ValueError) as exc:
        raise ModelBundleError(f"Cannot verify runtime config snapshot: {exc}") from exc
    expected_model = model.relative_to(run_dir).as_posix()
    if not isinstance(config, dict) or config.get("model_path") != expected_model:
        raise ModelBundleError("Runtime config does not reference the bundled model")
    return model


def checkpoint_bundle_identity(run_manifest: Mapping[str, Any]) -> dict[str, Any] | None:
    """Fields stored in the policy checkpoint to associate it with the verified run."""
    if "model_bundle_digest_sha256" not in run_manifest:
        return None
    return {
        key: run_manifest[key]
        for key in ("model_bundle_digest_sha256", "run_config_snapshot_sha256", "control_mode")
    }
