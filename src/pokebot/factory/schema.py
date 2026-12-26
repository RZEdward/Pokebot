"""Typed embodiment specification loader & validator for any Pokebot robot."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


REQUIRED_SPECS = (
    "kinematics.json",
    "actuators.json",
    "power_thermal_comms.json",
    "materials.json",
    "bom_cost_mass.json",
    "risk_register.json",
)


@dataclass(frozen=True)
class EmbodimentSpec:
    root: Path
    robot_id: str
    kinematics: dict[str, Any]
    actuators: dict[str, Any]
    power_thermal_comms: dict[str, Any]
    materials: dict[str, Any]
    bom_cost_mass: dict[str, Any]
    risk_register: dict[str, Any]

    @property
    def spec_dir(self) -> Path:
        return self.root / "spec"

    @property
    def build_dir(self) -> Path:
        return self.root / "build"

    @property
    def step_dir(self) -> Path:
        return self.build_dir / "step"

    @property
    def mesh_dir(self) -> Path:
        return self.build_dir / "meshes"

    @property
    def collision_dir(self) -> Path:
        return self.build_dir / "collision"

    @property
    def render_dir(self) -> Path:
        return self.root / "renders"

    @property
    def report_dir(self) -> Path:
        return self.root / "reports"

    @property
    def sculpt_dir(self) -> Path:
        return self.root / "sculpt"

    @property
    def concept_dir(self) -> Path:
        return self.root / "concept"

    @property
    def height_m(self) -> float:
        return float(self.kinematics.get("height_m", 1.35))


def load_embodiment(embodiment_dir: str | Path) -> EmbodimentSpec:
    root = Path(embodiment_dir).resolve()
    spec_dir = root / "spec"
    missing = [name for name in REQUIRED_SPECS if not (spec_dir / name).exists()]
    if missing:
        raise FileNotFoundError(f"Embodiment {root.name} missing required specs: {missing}")

    data = {
        name.replace(".json", ""): json.loads((spec_dir / name).read_text(encoding="utf-8"))
        for name in REQUIRED_SPECS
    }
    return EmbodimentSpec(
        root=root,
        robot_id=root.name,
        kinematics=data["kinematics"],
        actuators=data["actuators"],
        power_thermal_comms=data["power_thermal_comms"],
        materials=data["materials"],
        bom_cost_mass=data["bom_cost_mass"],
        risk_register=data["risk_register"],
    )
