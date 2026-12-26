"""OS-Wide Configuration Loader (`src/pokebot/common/config.py`).

Lives cleanly in `pokebot.common` (shared downward across all layers without introducing any
`pokebot.interfaces.companion_web <-> pokebot.os` circular dependency!). Loads `config/default_os_config.json`.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

_DEFAULTS: dict[str, Any] = {
    "schema_version": "1.0.0",
    "default_robot_id": "106_hitmonlee",
    "scheduler": {
        "l0_hz": 500,
        "l1_hz": 50,
        "l2_hz": 20,
        "l3_vla_hz": 10,
        "l4_brain_hz": 2,
        "l0_command_max_age_ms": 60.0,
        "l2_bt_max_age_ms": 250.0,
        "l0_jitter_warn_ms": 2.0,
        "l0_jitter_fail_ms": 5.0,
    },
    "telemetry": {
        "sse_hz": 10,
        "flight_ring_seconds": 30,
        "flight_log_hz": 100,
        "radar_sectors": 16,
        "logs_root": "logs",
        "demos_root": "data/demos",
    },
    "security": {
        "default_owner_pin": "106106",
        "session_ttl_seconds": 43200,
        "max_failed_pin_attempts": 5,
        "lockout_base_seconds": 15,
        "audit_log_rel": "logs/security_audit/companion_auth.jsonl",
    },
    "ota": {
        "releases_root": "data/ota_releases",
        "max_boot_failures_before_rollback": 2,
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def default_config_path() -> Path:
    from pokebot.common.paths import config_dir
    return config_dir() / "default_os_config.json"


def load_os_config(config_path: str | Path | None = None) -> dict[str, Any]:
    p = Path(config_path).resolve() if config_path else default_config_path()
    if p.exists():
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return _deep_merge(_DEFAULTS, raw)
        except Exception:
            pass
    return copy.deepcopy(_DEFAULTS)
