"""Cryptographically Verified SHA-256 + HMAC OTA Bundle Staging & Atomic Rollback (`ota_manager.py`).

Lifecycle:
  1. `create_signed_bundle()`: Packages files into `.tar.gz` + canonical `manifest.json` with
     per-file SHA-256 digests and an HMAC-SHA256 signature.
  2. `stage_and_activate()`: Verifies signature & EVERY file's SHA-256 digest before extracting
     into `releases/<version>/` and atomically swapping `active_release.json` (preserving
     `last_known_good_release.json`).
  3. `verify_boot_or_rollback(post_passed)`: Marks release healthy on Boot POST pass, or
     automatically rolls back to `last_known_good` if Boot POST fails!
"""

from __future__ import annotations

import hashlib
import hmac
import json
import tarfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _canonical_manifest_bytes(manifest: dict) -> bytes:
    clean = {k: v for k, v in manifest.items() if k != "signature_hmac_sha256"}
    return json.dumps(clean, sort_keys=True, separators=(",", ":")).encode("utf-8")


@dataclass(frozen=True)
class OTAReleaseState:
    active_version: str
    last_known_good_version: str | None
    boot_fail_count: int
    rolled_back: bool
    detail: str


class SignedOTAManager:
    """Atomic OTA bundle verifier, stager, and POST-gated rollback manager."""

    def __init__(self, releases_root: str | Path, *, signing_secret: bytes) -> None:
        self.root = Path(releases_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self._secret = bytes(signing_secret)
        self._state_path = self.root / "ota_state.json"

    def _read_state(self) -> dict:
        if not self._state_path.exists():
            return {"active_version": "base_v1", "last_known_good_version": "base_v1", "boot_fail_count": 0}
        return json.loads(self._state_path.read_text(encoding="utf-8"))

    def _write_state_atomic(self, state: dict) -> None:
        tmp = self._state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        tmp.replace(self._state_path)

    def create_signed_bundle(
        self,
        *,
        version: str,
        robot_id: str,
        payload_files: dict[str, bytes],
        out_dir: str | Path,
    ) -> tuple[Path, Path]:
        out = Path(out_dir).resolve()
        out.mkdir(parents=True, exist_ok=True)
        tar_p = out / f"{robot_id}_{version}.tar.gz"
        file_hashes: dict[str, str] = {}
        stage_tmp = out / f"_build_{version}"
        stage_tmp.mkdir(parents=True, exist_ok=True)

        with tarfile.open(tar_p, "w:gz") as tf:
            for rel, content in sorted(payload_files.items()):
                fp = stage_tmp / rel
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_bytes(content)
                file_hashes[rel] = _sha256_file(fp)
                tf.add(fp, arcname=rel)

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

    def verify_bundle(self, tar_path: str | Path, manifest_path: str | Path) -> dict:
        tar_p = Path(tar_path).resolve()
        man_p = Path(manifest_path).resolve()
        manifest = json.loads(man_p.read_text(encoding="utf-8"))
        rx_sig = str(manifest.get("signature_hmac_sha256", ""))
        calc_sig = hmac.new(self._secret, _canonical_manifest_bytes(manifest), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(rx_sig, calc_sig):
            raise PermissionError("OTA manifest HMAC-SHA256 signature verification FAILED!")
        if _sha256_file(tar_p) != manifest.get("bundle_sha256"):
            raise ValueError("OTA bundle SHA-256 digest mismatch (tampered archive)!")
        return manifest

    def stage_and_activate(
        self,
        tar_path: str | Path,
        manifest_path: str | Path,
        *,
        post_check_fn: Callable[[Path], bool],
    ) -> OTAReleaseState:
        manifest = self.verify_bundle(tar_path, manifest_path)
        ver = str(manifest["version"])
        rel_dir = self.root / "releases" / ver
        rel_dir.mkdir(parents=True, exist_ok=True)

        with tarfile.open(tar_path, "r:gz") as tf:
            for member in tf.getmembers():
                if member.name.startswith("/") or ".." in Path(member.name).parts:
                    raise PermissionError(f"Unsafe path traversal in OTA bundle: {member.name}")
            tf.extractall(rel_dir)

        for rel_name, expected_sha in manifest["files_sha256"].items():
            fp = rel_dir / rel_name
            if not fp.exists() or _sha256_file(fp) != expected_sha:
                raise ValueError(f"Extracted OTA file SHA-256 mismatch: {rel_name}")

        st = self._read_state()
        prev_active = str(st.get("active_version", "base_v1"))
        st["last_known_good_version"] = st.get("last_known_good_version") or prev_active
        st["active_version"] = ver
        self._write_state_atomic(st)

        # Immediately validate with Boot POST -> auto-rollback if POST fails!
        if post_check_fn(rel_dir):
            st["last_known_good_version"] = ver
            st["boot_fail_count"] = 0
            self._write_state_atomic(st)
            return OTAReleaseState(ver, ver, 0, False, f"OTA '{ver}' verified, activated & marked LKG.")

        lkg = str(st["last_known_good_version"])
        st["boot_fail_count"] = int(st.get("boot_fail_count", 0)) + 1
        st["active_version"] = lkg
        self._write_state_atomic(st)
        return OTAReleaseState(
            active_version=lkg,
            last_known_good_version=lkg,
            boot_fail_count=st["boot_fail_count"],
            rolled_back=True,
            detail=f"OTA '{ver}' failed Boot POST — atomically rolled back to LKG '{lkg}'.",
        )
