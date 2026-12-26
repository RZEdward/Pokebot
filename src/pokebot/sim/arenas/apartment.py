"""Realistic Multi-Room Singapore Apartment MuJoCo Arena (`apartment_arena.py`).

Provides a clean multi-room residential arena for Checkpoint 4 chaining & Owner Playtest:
  - `living_room` (origin `(0, 0)`, sofa, coffee table, rug)
  - `study_desk` (`(2.8, 1.4)`, desk + bottle/mug target for wrist-cam inspection)
  - `kitchen` (`(3.4, -1.6)`, counter + doorway passage)
  - `charging_dock` (`(-1.6, 1.4)`, 54.6 V Weipu docking bay pad)
  - `balcony_glass_door` (`(4.6, 0.0)`, translucent glass pane — tests 60 GHz mmWave + ToF halt!)
  - `bathroom` (`(-1.6, -1.8)`, wet tile `mu=0.40` + PRIVATE GEOFENCE)
  - `master_bedroom` (`(0.8, 3.0)`, PRIVATE GEOFENCE)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pokebot.sim.training.cp2_envs import build_pbr_arena_xml


@dataclass(frozen=True)
class ApartmentRoom:
    room_id: str
    center_xy: tuple[float, float]
    is_private_geofence: bool = False
    is_wet_floor: bool = False
    description: str = ""


SG_APARTMENT_ROOMS: dict[str, ApartmentRoom] = {
    "living_room": ApartmentRoom("living_room", (0.0, 0.0), False, False, "Main open lounge, sofa & coffee table."),
    "hallway": ApartmentRoom("hallway", (1.6, 0.0), False, False, "Central corridor linking lounge, study & kitchen."),
    "study_desk": ApartmentRoom("study_desk", (2.8, 1.4), False, False, "Ross's workstation desk & object inspection table."),
    "kitchen": ApartmentRoom("kitchen", (3.4, -1.6), False, False, "Kitchen counter & water bottle pickup zone."),
    "charging_dock": ApartmentRoom("charging_dock", (-1.6, 1.4), False, False, "Home 54.6 V charging dock & kneeling swap bay."),
    "balcony_glass_door": ApartmentRoom("balcony_glass_door", (4.4, 0.0), False, False, "Clear sliding glass door overlooking Marina Bay."),
    "bathroom": ApartmentRoom("bathroom", (-1.6, -1.8), True, True, "Geofenced private bathroom with wet tiles (mu=0.40)."),
    "master_bedroom": ApartmentRoom("master_bedroom", (0.8, 3.0), True, False, "Geofenced private bedroom."),
}


def _sg_apartment_world_xml() -> str:
    return """
    <!-- Living Room Rug & Sofa -->
    <geom name="apt_living_rug" type="box" pos="0.4 0.0 0.002" size="1.3 1.0 0.002" rgba="0.24 0.27 0.34 1" contype="0" conaffinity="0"/>
    <geom name="apt_sofa_base" type="box" pos="-0.3 -1.75 0.22" size="0.95 0.42 0.22" rgba="0.28 0.31 0.37 1"/>
    <geom name="apt_sofa_back" type="box" pos="-0.3 -2.08 0.52" size="0.95 0.10 0.30" rgba="0.24 0.27 0.33 1"/>

    <!-- Study Desk & Inspection Water Bottle -->
    <geom name="apt_study_desk" type="box" pos="2.95 1.75 0.37" size="0.72 0.38 0.37" rgba="0.46 0.34 0.24 1"/>
    <geom name="apt_bottle_target" type="cylinder" pos="2.80 1.52 0.84" size="0.038 0.10" rgba="0.20 0.72 0.90 0.9"/>

    <!-- Kitchen Counter & Doorway Frame -->
    <geom name="apt_kitchen_counter" type="box" pos="3.75 -1.95 0.44" size="0.85 0.36 0.44" rgba="0.82 0.84 0.88 1"/>
    <geom name="apt_door_jamb_l" type="box" pos="1.75 0.82 1.05" size="0.08 0.08 1.05" rgba="0.72 0.74 0.78 1"/>
    <geom name="apt_door_jamb_r" type="box" pos="1.75 -0.82 1.05" size="0.08 0.08 1.05" rgba="0.72 0.74 0.78 1"/>

    <!-- Charging Dock Pad (54.6V Weipu Home Bay) -->
    <geom name="apt_charging_pad" type="box" pos="-1.60 1.40 0.008" size="0.42 0.42 0.008" rgba="0.16 0.62 0.40 1" contype="0" conaffinity="0"/>
    <geom name="apt_charging_tower" type="box" pos="-2.05 1.40 0.35" size="0.08 0.24 0.35" rgba="0.15 0.18 0.24 1"/>

    <!-- Clear Glass Balcony Sliding Door (LiDAR see-through hazard; 60 GHz mmWave + ToF catches it!) -->
    <geom name="apt_balcony_glass" type="box" pos="4.65 0.0 1.10" size="0.015 1.60 1.10" rgba="0.65 0.86 0.96 0.22"/>

    <!-- Geofenced Wet Bathroom Tile Patch (mu=0.40) -->
    <geom name="apt_bathroom_wet_tile" type="box" pos="-1.60 -1.80 0.004" size="0.85 0.75 0.004" rgba="0.32 0.56 0.74 0.85" friction="0.40 0.01 0.002" priority="1"/>
    <geom name="apt_bedroom_partition" type="box" pos="0.80 2.45 1.05" size="1.10 0.06 1.05" rgba="0.58 0.60 0.66 1"/>
    """


def build_sg_apartment_arena_xml(embodiment_dir: str | Path) -> Path:
    """Compile and return the Tier 1A PBR Multi-Room Singapore Apartment MJCF arena."""
    from pokebot.common.paths import resolve_mjcf_path

    emb = Path(embodiment_dir).resolve()
    base_xml = resolve_mjcf_path(emb, interactive=True)
    if not base_xml.exists():
        from pokebot.sim.arenas.mesh_lod import ensure_interactive_lod_xml

        base_xml = ensure_interactive_lod_xml(resolve_mjcf_path(emb, interactive=False))
    out_xml = emb / "build" / "arenas" / "cp4_sg_apartment_arena.xml"
    return build_pbr_arena_xml(base_xml, out_xml, extra_world_xml=_sg_apartment_world_xml())
