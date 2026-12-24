"""
Pokebot Production Factory — General 151-Robot MuJoCo Training, Arena, Telemetry & Out-of-Sample Demo Framework.

Works cleanly on CPU laptops (MuJoCo) while staying 1:1 compatible with future GPU scale-out
(MuJoCo MJX & Isaac Sim OpenUSD). Connects Layer 1 (MuJoCo RL Motion Policies) to Layer 2
(`src/pokebot_runtime/` Voice Wake, Monochrome Lighting, and UWB + 360° LiDAR Street Follower).
"""

from .arenas import ArenaConfig, compile_arena_xml, scan_mujoco_lidar_360
from .dashboard import generate_factory_hub_html, generate_training_dashboard_html
from .demo_runner import launch_interactive_demo, run_out_of_sample_eval
from .photoreal_arena import (
    find_blender_executable,
    render_photoreal_city_showcase,
    render_photoreal_city_showcase_cycles,
    stitch_city_showcase_sheet,
)
from .preset_arenas import build_all_preset_arenas, get_preset_blueprint, list_preset_arenas
from .scan_to_arena import (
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
from .telemetry import TrainingTelemetryLogger, stitch_tiled_video_grid
from .textures import TEXTURE_GENERATORS, default_textures_dir, ensure_arena_textures

__all__ = [
    "ArenaConfig",
    "compile_arena_xml",
    "scan_mujoco_lidar_360",
    "ArenaBlueprint",
    "CurbSpec",
    "StaircaseSpec",
    "RampSpec",
    "FrictionPatchSpec",
    "ObstacleSpec",
    "PedestrianSpec",
    "HeightfieldSpec",
    "compile_blueprint_to_mjcf",
    "step_arena_dynamics",
    "schematic_image_to_arena",
    "scan_3d_to_arena",
    "street_photo_to_arena",
    "TrainingTelemetryLogger",
    "stitch_tiled_video_grid",
    "run_out_of_sample_eval",
    "launch_interactive_demo",
    "list_preset_arenas",
    "get_preset_blueprint",
    "build_all_preset_arenas",
    "ensure_arena_textures",
    "default_textures_dir",
    "TEXTURE_GENERATORS",
    "find_blender_executable",
    "render_photoreal_city_showcase",
    "render_photoreal_city_showcase_cycles",
    "stitch_city_showcase_sheet",
    "generate_training_dashboard_html",
    "generate_factory_hub_html",
]
