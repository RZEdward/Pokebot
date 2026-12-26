"""Cryptographically Verified SHA-256 + HMAC OTA Bundle Staging & Atomic Rollback (`ota_manager.py`).

Hardened security & transactional lifecycle:
  1. `create_signed_bundle()`: Packages files into `.tar.gz` + canonical `manifest.json` with
     per-file SHA-256 digests and an HMAC-SHA256 signature (cleans up temp build dir cleanly).
  2. `verify_bundle()`: Verifies HMAC-SHA256 signature, bundle SHA-256, `version` allowlist
     (`^[A-Za-z0-9._-]+$`), and optional `expected_robot_id` binding.
  3. `stage_and_activate()`:
     - Rejects symlinks, hardlinks, device/FIFO entries, Windows drive letters, backslashes,
       leading slashes, and `..` traversal before extraction.
     - Extracts ONLY regular files into a fresh isolated temp staging directory (`_stage_<uuid>`)
       so an existing / LKG release directory is NEVER corrupted in place.
     - Rejects any unmanifested extra files inside the archive and verifies every file's SHA-256.
     - Wraps `post_check_fn(stage_dir)` in `try/except`: if Boot POST returns `False` OR raises
       an exception, atomically rolls back to `last_known_good` with `os.fsync()` state swap!
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import shutil
import tarfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from pokebot.common.config import load_os_config

_VALID_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _canonical_manifest_bytes(manifest: dict) -> bytes:
    clean = {k: v for k, v in manifest.items() if k != "signature_hmac_sha256"}
    return json.dumps(clean, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _validate_safe_rel_path(rel_name: str) -> Path:
    if not rel_name or rel_name.startswith(("/", "\\")) or ":" in rel_name or "\\" in rel_name:
        raise PermissionError(f"Unsafe path in OTA archive/manifest: {rel_name!r}")
    p = Path(rel_name)
    if p.is_absolute() or any(part in ("", ".", "..") for part in p.parts):
        raise PermissionError(f"Unsafe path traversal in OTA archive/manifest: {rel_name!r}")
    return p


def _ensure_confined(base_dir: Path, target: Path) -> Path:
    resolved_base = base_dir.resolve()
    resolved_target = target.resolve()
    try:
        resolved_target.relative_to(resolved_base)
    except ValueError as exc:
        raise PermissionError(f"OTA extraction escaped staging root: {target}") from exc
    return resolved_target


@dataclass(frozen=True)
class OTAReleaseState:
    active_version: str
    last_known_good_version: str | None
    boot_fail_count: int
    rolled_back: bool
    detail: str


class SignedOTAManager:
    """Atomic OTA bundle verifier, isolated stager, and POST-gated rollback manager."""

    def __init__(
        self,
        releases_root: str | Path,
        *,
        signing_secret: bytes,
        expected_robot_id: str | None = None,
        max_boot_failures: int | None = None,
    ) -> None:
        cfg = load_os_config().get("ota", {})
        self.root = Path(releases_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self._secret = bytes(signing_secret)
        self._expected_robot_id = expected_robot_id
        self.max_boot_failures = int(
            max_boot_failures if max_boot_failures is not None else cfg.get("max_boot_failures_before_rollback", 2)
        )
        self._state_path = self.root / "ota_state.json"

    def _read_state(self) -> dict:
        if not self._state_path.exists():
            return {"active_version": "base_v1", "last_known_good_version": "base_v1", "boot_fail_count": 0}
        return json.loads(self._state_path.read_text(encoding="utf-8"))

    def _write_state_atomic(self, state: dict) -> None:
        tmp = self._state_path.with_name(f".ota_state_{uuid.uuid4().hex}.tmp")
        data = json.dumps(state, indent=2).encode("utf-8")
        with tmp.open("wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self._state_path)

    def create_signed_bundle(
        self,
        *,
        version: str,
        robot_id: str,
        payload_files: dict[str, bytes],
        out_dir: str | Path,
    ) -> tuple[Path, Path]:
        if not _VALID_VERSION_RE.match(version):
            raise ValueError(f"Invalid OTA version identifier: {version!r}")
        out = Path(out_dir).resolve()
        out.mkdir(parents=True, exist_ok=True)
        tar_p = out / f"{robot_id}_{version}.tar.gz"
        file_hashes: dict[str, str] = {}
        stage_tmp = out / f"_build_{version}_{uuid.uuid4().hex[:8]}"
        stage_tmp.mkdir(parents=True, exist_ok=True)
        try:
            with tarfile.open(tar_p, "w:gz") as tf:
                for rel, content in sorted(payload_files.items()):
                    safe_rel = _validate_safe_rel_path(rel)
                    fp = _ensure_confined(stage_tmp, stage_tmp / safe_rel)
                    fp.parent.mkdir(parents=True, exist_ok=True)
                    fp.write_bytes(content)
                    norm_rel = safe_rel.as_posix()
                    file_hashes[norm_rel] = _sha256_file(fp)
                    tf.add(fp, arcname=norm_rel)
        finally:
            shutil.rmtree(stage_tmp, ignore_errors=True)

        manifest = {
            "version": version,
            "robot_id": robot_id,
            "bundle_file": tar_p.name,
            "bundle_sha256": _sha256_file(tar_p),
            "files_sha256": file_hashes,
            "created_at": time.time(),
        }
        sig = hmac.new(self._secret, _canonical_manifest_bytes(manifest), hashlib.sha256).hexdigest()
        manifest["signature_hmac_sha256"] = sig
        man_p = out / f"{robot_id}_{version}.manifest.json"
        man_p.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return tar_p, man_p

    def verify_bundle(
        self,
        tar_path: str | Path,
        manifest_path: str | Path,
        *,
        expected_robot_id: str | None = None,
    ) -> dict:
        tar_p = Path(tar_path).resolve()
        man_p = Path(manifest_path).resolve()
        manifest = json.loads(man_p.read_text(encoding="utf-8"))
        rx_sig = str(manifest.get("signature_hmac_sha256", ""))
        calc_sig = hmac.new(self._secret, _canonical_manifest_bytes(manifest), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(rx_sig, calc_sig):
            raise PermissionError("OTA manifest HMAC-SHA256 signature verification FAILED!")
        ver = str(manifest.get("version", ""))
        if not _VALID_VERSION_RE.match(ver):
            raise PermissionError(f"Unsafe OTA version string: {ver!r}")
        req_robot = expected_robot_id or self._expected_robot_id
        if req_robot and str(manifest.get("robot_id", "")) != req_robot:
            raise PermissionError(
                f"OTA robot_id mismatch: bundle is for '{manifest.get('robot_id')}', expected '{req_robot}'."
            )
        if _sha256_file(tar_p) != manifest.get("bundle_sha256"):
            raise ValueError("OTA bundle SHA-256 digest mismatch (tampered archive)!")
        return manifest

    def stage_and_activate(
        self,
        tar_path: str | Path,
        manifest_path: str | Path,
        *,
        post_check_fn: Callable[[Path], bool],
        expected_robot_id: str | None = None,
    ) -> OTAReleaseState:
        manifest = self.verify_bundle(tar_path, manifest_path, expected_robot_id=expected_robot_id)
        ver = str(manifest["version"])
        expected_files: dict[str, str] = {}
        for k, v in manifest.get("files_sha256", {}).items():
            expected_files[_validate_safe_rel_path(str(k)).as_posix()] = str(v)

        releases_root = self.root / "releases"
        releases_root.mkdir(parents=True, exist_ok=True)
        stage_dir = releases_root / f"_stage_{ver}_{uuid.uuid4().hex[:8]}"
        stage_dir.mkdir(parents=True, exist_ok=False)

        extracted_files: set[str] = set()
        try:
            with tarfile.open(tar_path, "r:gz") as tf:
                for member in tf.getmembers():
                    if member.issym() or member.islnk() or member.isdev() or member.isfifo():
                        raise PermissionError(f"Disallowed link/device entry in OTA archive: {member.name!r}")
                    if member.isdir():
                        continue
                    if not member.isreg():
                        raise PermissionError(f"Unsupported non-regular tar entry: {member.name!r}")
                    safe_rel = _validate_safe_rel_path(member.name)
                    norm_rel = safe_rel.as_posix()
                    if norm_rel not in expected_files:
                        raise PermissionError(f"Unmanifested extra file in OTA archive: {norm_rel!r}")
                    dst = _ensure_confined(stage_dir, stage_dir / safe_rel)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    src_f = tf.extractfile(member)
                    if src_f is None:
                        raise ValueError(f"Unable to read OTA archive member: {norm_rel!r}")
                    with src_f, dst.open("wb") as out_f:
                        shutil.copyfileobj(src_f, out_f)
                    extracted_files.add(norm_rel)

            if extracted_files != set(expected_files.keys()):
                missing = sorted(set(expected_files.keys()) - extracted_files)
                raise ValueError(f"Missing manifested OTA files: {missing}")

            for rel_name, expected_sha in expected_files.items():
                fp = _ensure_confined(stage_dir, stage_dir / rel_name)
                if not fp.exists() or _sha256_file(fp) != expected_sha:
                    raise ValueError(f"Extracted OTA file SHA-256 mismatch: {rel_name}")

            st = self._read_state()
            prev_active = str(st.get("active_version", "base_v1"))
            lkg = str(st.get("last_known_good_version") or prev_active)

            # Run Boot POST on the isolated staged release BEFORE touching any LKG release dir!
            post_ok = False
            post_err = ""
            try:
                post_ok = bool(post_check_fn(stage_dir))
            except Exception as exc:
                post_ok = False
                post_err = f" ({type(exc).__name__}: {exc})"

            if post_ok:
                final_dir = releases_root / ver
                if final_dir.exists():
                    backup_dir = releases_root / f"_prev_{ver}_{uuid.uuid4().hex[:6]}"
                    final_dir.rename(backup_dir)
                    try:
                        stage_dir.rename(final_dir)
                    finally:
                        shutil.rmtree(backup_dir, ignore_errors=True)
                else:
                    stage_dir.rename(final_dir)
                st["last_known_good_version"] = ver
                st["active_version"] = ver
                st["boot_fail_count"] = 0
                self._write_state_atomic(st)
                return OTAReleaseState(ver, ver, 0, False, f"OTA '{ver}' verified, activated & marked LKG.")

            shutil.rmtree(stage_dir, ignore_errors=True)
            st["last_known_good_version"] = lkg
            st["boot_fail_count"] = int(st.get("boot_fail_count", 0)) + 1
            st["active_version"] = lkg
            self._write_state_atomic(st)
            return OTAReleaseState(
                active_version=lkg,
                last_known_good_version=lkg,
                boot_fail_count=st["boot_fail_count"],
                rolled_back=True,
                detail=f"OTA '{ver}' failed Boot POST{post_err} — atomically rolled back to LKG '{lkg}'.",
            )
        except Exception:
            shutil.rmtree(stage_dir, ignore_errors=True)
            raise
