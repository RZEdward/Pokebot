"""Fail-Closed Capability Registry & Atomic Config Rollback (`capabilities.py`).

Single source of truth governing which subsystems across Layers L0 -> L4 are active right now
vs. safely armed and inactive until GPU checkpoints, local GGUF LLMs, VLA endpoints, 5G SIM,
or physical RobStride CAN hardware are connected.

Also provides atomic `active` / `last_known_good` config persistence and automatic rollback
if a newly applied configuration fails boot POST or validation checks.
"""

from __future__ import annotations

import copy
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CapabilityEntry:
    name: str
    enabled: bool
    requires: str
    description: str


class CapabilityDisabledError(PermissionError):
    """Raised when caller invokes a gated capability that is currently inactive (`enabled: false`)."""


class CapabilityRegistry:
    """Fail-closed feature-flag & owner-policy manager with atomic rollback."""

    def __init__(self, config_path: str | Path, data: dict[str, Any]) -> None:
        self.config_path = Path(config_path).resolve()
        self._data: dict[str, Any] = copy.deepcopy(data)

    @classmethod
    def load(cls, embodiment_dir_or_file: str | Path) -> "CapabilityRegistry":
        p = Path(embodiment_dir_or_file).resolve()
        cfg_path = p if p.is_file() else (p / "spec" / "capabilities.json")
        if not cfg_path.exists():
            raise FileNotFoundError(f"Missing fail-closed capabilities config: {cfg_path}")
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        cls._validate_schema(raw)
        return cls(cfg_path, raw)

    @staticmethod
    def _validate_schema(raw: dict[str, Any]) -> None:
        if not isinstance(raw, dict):
            raise ValueError("capabilities.json root must be a JSON object")
        for key in ("robot_id", "hal_backend", "capabilities", "safety_and_owner_policy"):
            if key not in raw:
                raise ValueError(f"Missing required key '{key}' in capabilities.json")
        if raw["hal_backend"] not in ("mujoco", "robstride_can", "mock"):
            raise ValueError(f"Unsupported hal_backend: {raw['hal_backend']}")
        if not isinstance(raw["capabilities"], dict):
            raise ValueError("'capabilities' must be a mapping")
        for cname, entry in raw["capabilities"].items():
            if not isinstance(entry, dict) or not isinstance(entry.get("enabled"), bool):
                raise ValueError(f"Capability '{cname}' must specify boolean 'enabled'")

    @property
    def robot_id(self) -> str:
        return str(self._data["robot_id"])

    @property
    def hal_backend(self) -> str:
        return str(self._data["hal_backend"])

    @property
    def config_revision(self) -> int:
        return int(self._data.get("config_revision", 1))

    @property
    def policy(self) -> dict[str, Any]:
        return self._data["safety_and_owner_policy"]

    @property
    def privacy_mode(self) -> bool:
        return bool(self.policy.get("privacy_mode", False))

    def set_privacy_mode(self, enabled: bool) -> None:
        self.policy["privacy_mode"] = bool(enabled)

    def is_enabled(self, capability_name: str) -> bool:
        """Fail-closed lookup: unknown capabilities ALWAYS return False."""
        entry = self._data["capabilities"].get(capability_name)
        if not isinstance(entry, dict):
            return False
        # Privacy mode hard-blocks cloud VLM, live web research, and remote VLA streaming!
        if self.privacy_mode and capability_name in (
            "l4_cloud_vlm_api",
            "l4_live_web_research",
            "l3_vla_remote_endpoint",
        ):
            return False
        return bool(entry.get("enabled", False))

    def require(self, capability_name: str) -> None:
        """Raise `CapabilityDisabledError` if `capability_name` is inactive or blocked by privacy mode."""
        if not self.is_enabled(capability_name):
            entry = self._data["capabilities"].get(capability_name, {})
            req = entry.get("requires", "unknown_requirement")
            reason = "privacy_mode is ACTIVE" if self.privacy_mode else f"requires '{req}'"
            raise CapabilityDisabledError(
                f"Capability '{capability_name}' is INACTIVE ({reason}). "
                "Enable it explicitly in spec/capabilities.json once prerequisites are ready."
            )

    def set_enabled(self, capability_name: str, enabled: bool) -> None:
        if capability_name not in self._data["capabilities"]:
            raise KeyError(f"Unknown capability: {capability_name}")
        self._data["capabilities"][capability_name]["enabled"] = bool(enabled)

    def list_capabilities(self) -> list[CapabilityEntry]:
        out: list[CapabilityEntry] = []
        for name, entry in self._data["capabilities"].items():
            out.append(
                CapabilityEntry(
                    name=name,
                    enabled=self.is_enabled(name),
                    requires=str(entry.get("requires", "")),
                    description=str(entry.get("description", "")),
                )
            )
        return out

    def requires_owner_auth(self, action_or_op: str) -> bool:
        key = action_or_op.lower().strip()
        if key.startswith("vla_") or key.startswith("teleop"):
            return True
        protected = {str(x).lower() for x in self.policy.get("owner_auth_required_for", [])}
        return key in protected

    def private_geofence_rooms(self) -> set[str]:
        return {str(r).lower().strip() for r in self.policy.get("private_geofence_rooms", [])}

    def staleness_limit_s(self, sensor_group: str) -> float:
        limits = self.policy.get("sensor_staleness_max_s", {})
        return float(limits.get(sensor_group, 0.5))

    def is_quiet_hours(self, hhmm_24h: str) -> bool:
        """Return True if `hhmm_24h` (e.g., '23:15') falls inside quiet hours window."""
        if not bool(self.policy.get("quiet_hours_enabled", False)):
            return False

        def _to_min(s: str) -> int:
            h, m = s.strip().split(":")
            return int(h) * 60 + int(m)

        cur = _to_min(hhmm_24h)
        start = _to_min(str(self.policy.get("quiet_hours_start_hhmm", "22:30")))
        end = _to_min(str(self.policy.get("quiet_hours_end_hhmm", "07:30")))
        if start <= end:
            return start <= cur < end
        # Overnight wrap (e.g. 22:30 -> 07:30)
        return cur >= start or cur < end

    def to_dict(self) -> dict[str, Any]:
        return copy.deepcopy(self._data)

    # ------------------------------------------------------------------
    # Atomic OTA / Config Save & Last-Known-Good Rollback
    # ------------------------------------------------------------------
    @property
    def lkg_path(self) -> Path:
        return self.config_path.with_name(f"{self.config_path.stem}.last_known_good.json")

    def mark_last_known_good(self) -> Path:
        """Snapshot current verified config as `last_known_good` after boot POST passes."""
        self._validate_schema(self._data)
        tmp = self.lkg_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.lkg_path)
        return self.lkg_path

    def save_atomic(self, *, bump_revision: bool = True) -> Path:
        """Validate & atomically write updated capabilities.json (preserving LKG backup if absent)."""
        self._validate_schema(self._data)
        if not self.lkg_path.exists() and self.config_path.exists():
            shutil.copy2(self.config_path, self.lkg_path)
        if bump_revision:
            self._data["config_revision"] = self.config_revision + 1
        tmp = self.config_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.config_path)
        return self.config_path

    def rollback_to_last_known_good(self) -> bool:
        """Atomically restore `last_known_good` config if an OTA update or bad edit fails POST."""
        if not self.lkg_path.exists():
            return False
        raw = json.loads(self.lkg_path.read_text(encoding="utf-8"))
        self._validate_schema(raw)
        tmp = self.config_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.config_path)
        self._data = raw
        return True
