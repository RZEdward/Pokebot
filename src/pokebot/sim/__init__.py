"""Digital Twin Simulation — Photoreal Arenas, RL Training & Live Interactive Sandbox."""

from .arenas.base import ArenaConfig, compile_arena_xml, scan_mujoco_lidar_360
from .arenas.photoreal import (
    find_blender_executable,
    render_photoreal_city_showcase,
    render_photoreal_city_showcase_cycles,
    stitch_city_showcase_sheet,
)
from .arenas.presets import build_all_preset_arenas, get_preset_blueprint, list_preset_arenas
from .arenas.scan_to_arena import (
    ArenaBlueprint,
    CurbSpec,
    FrictionPatchSpec,
    HeightfieldSpec,
    ObstacleSpec,
    PedestrianSpec,
    RampSpec,
    StaircaseSpec,
    compile_blueprint_to_mjcf,
    scan_3d_to_arena,
    schematic_image_to_arena,
    step_arena_dynamics,
    street_photo_to_arena,
)
from .arenas.textures import TEXTURE_GENERATORS, default_textures_dir, ensure_arena_textures
from .sandbox_arena import SandboxController, launch_interactive_voice_arena, launch_sandbox_arena
from .training.demo_runner import launch_interactive_demo, run_out_of_sample_eval
from .training.telemetry import TrainingTelemetryLogger, stitch_tiled_video_grid

__all__ = [
    "ArenaBlueprint",
    "ArenaConfig",
    "CurbSpec",
    "FrictionPatchSpec",
    "HeightfieldSpec",
    "ObstacleSpec",
    "PedestrianSpec",
    "RampSpec",
    "SandboxController",
    "StaircaseSpec",
    "TEXTURE_GENERATORS",
    "TrainingTelemetryLogger",
    "build_all_preset_arenas",
    "compile_arena_xml",
    "compile_blueprint_to_mjcf",
    "default_textures_dir",
    "ensure_arena_textures",
    "find_blender_executable",
    "get_preset_blueprint",
    "launch_interactive_demo",
    "launch_interactive_voice_arena",
    "launch_sandbox_arena",
    "list_preset_arenas",
    "render_photoreal_city_showcase",
    "render_photoreal_city_showcase_cycles",
    "run_out_of_sample_eval",
    "scan_3d_to_arena",
    "scan_mujoco_lidar_360",
    "schematic_image_to_arena",
    "step_arena_dynamics",
    "stitch_city_showcase_sheet",
    "stitch_tiled_video_grid",
    "street_photo_to_arena",
]
