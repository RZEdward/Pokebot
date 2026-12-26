"""HAL Backend Factory (`src/pokebot/hal/factory.py`).

Enables zero-code-change swapping between `hal_backend="mujoco"` and
`hal_backend="robstride_can"` from `spec/capabilities.json` across L1–L4,
`pokebot app`, `pokebot bench`, and `entrypoints/runtime/run_bench_bringup.py`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pokebot.common.paths import resolve_mjcf_path
from pokebot.hal.interface import RobotHAL
from pokebot.hal.mujoco_hal import MuJoCoRobotHAL
from pokebot.hal.robstride_can import CANChannelConfig, RobStrideCANHAL


def create_hal(
    embodiment_dir: str | Path,
    *,
    hal_backend: str = "mujoco",
    hardware_enabled: bool = False,
    mjcf_path: str | Path | None = None,
    external_watchdog: bool = False,
) -> RobotHAL:
    """Instantiate the configured L0 `RobotHAL` cleanly from embodiment spec."""
    emb = Path(embodiment_dir).resolve()
    backend = str(hal_backend).strip().lower()
    if backend == "mujoco":
        xml = Path(mjcf_path).resolve() if mjcf_path else resolve_mjcf_path(emb, interactive=True)
        return MuJoCoRobotHAL(xml, external_watchdog=external_watchdog)
    if backend == "robstride_can":
        mm_path = emb / "spec" / "motor_map.json"
        raw: dict[str, Any] = json.loads(mm_path.read_text(encoding="utf-8"))
        joint_names = tuple(str(j["joint_name"]) for j in raw.get("joints", []))
        buses = raw.get("buses", {})
        cfg = CANChannelConfig(
            dxl_left_hand_port=str(buses.get("dxl_left_hand", {}).get("port", "/dev/ttyUSB0")),
            dxl_right_hand_port=str(buses.get("dxl_right_hand", {}).get("port", "/dev/ttyUSB1")),
        )
        return RobStrideCANHAL(
            joint_names,
            hardware_enabled=hardware_enabled,
            motor_map_path=mm_path,
            config=cfg,
            external_watchdog=external_watchdog,
        )
    raise ValueError(f"Unknown hal_backend: {hal_backend!r} (expected 'mujoco' or 'robstride_can')")
