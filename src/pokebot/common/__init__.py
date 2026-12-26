"""Layer 0-Base — Shared Paths, OS Configuration, Capability Flags & Typed Event Bus."""

from .capabilities import CapabilityDisabledError, CapabilityEntry, CapabilityRegistry
from .config import default_config_path, load_os_config
from .event_bus import FlightRecorder, RuntimeEvent, RuntimeEventBus
from .paths import config_dir, default_embodiment_dir, docs_dir, embodiments_dir, repo_root, showcase_dir, showcase_root_dir

__all__ = [
    "CapabilityDisabledError",
    "CapabilityEntry",
    "CapabilityRegistry",
    "FlightRecorder",
    "RuntimeEvent",
    "RuntimeEventBus",
    "config_dir",
    "default_config_path",
    "default_embodiment_dir",
    "docs_dir",
    "embodiments_dir",
    "load_os_config",
    "repo_root",
    "showcase_dir",
    "showcase_root_dir",
]
