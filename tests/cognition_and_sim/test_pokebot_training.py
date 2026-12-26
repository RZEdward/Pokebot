"""Unit & integration tests for `pokebot.sim` (Composable Arenas, 360-deg mj_ray LiDAR, Telemetry, Dashboard & Hub)."""

from __future__ import annotations

import sys
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from pokebot.sim.arenas.base import ArenaConfig, compile_arena_xml, scan_mujoco_lidar_360
from pokebot.interfaces.site_builder import generate_factory_hub_html, generate_training_dashboard_html
from pokebot.sim.arenas.presets import get_preset_blueprint, list_preset_arenas
from pokebot.sim.arenas.scan_to_arena import compile_blueprint_to_mjcf, step_arena_dynamics
from pokebot.sim.training.telemetry import TrainingTelemetryLogger, stitch_tiled_video_grid


MINIMAL_ROBOT_XML = """<mujoco model="mini_test_bot">
  <worldbody>
    <geom name="floor" type="plane" size="20 20 0.1" friction="0.95 0.01 0.002"/>
    <body name="torso" pos="0 0 0.7">
      <freejoint/>
      <inertial pos="0 0 0" mass="10.0" diaginertia="0.1 0.1 0.1"/>
      <geom name="torso_box" type="box" size="0.12 0.12 0.20"/>
    </body>
  </worldbody>
</mujoco>
"""


def test_compile_all_four_arenas_and_step_in_mujoco(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")

    for atype in ("flat_track", "wet_tile_curb", "sidewalk_obstacles", "push_arena"):
        out_xml = tmp_path / "arenas" / f"{atype}.xml"
        meta = compile_arena_xml(base_xml, out_xml, ArenaConfig(arena_type=atype, seed=123))
        assert out_xml.exists()
        model = mujoco.MjModel.from_xml_path(str(out_xml))
        data = mujoco.MjData(model)
        mujoco.mj_step(model, data)
        if atype == "sidewalk_obstacles":
            assert len(meta["obstacles"]) >= 3
            assert mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "uwb_target_beacon") >= 0


def test_native_mujoco_lidar_detects_placed_obstacle(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")
    out_xml = tmp_path / "obs.xml"
    # Inject a deterministic cylinder obstacle right ahead at x = 2.0 m, y = 0.0 m (radius 0.25 m -> surface at 1.75 m)
    compile_arena_xml(base_xml, out_xml, ArenaConfig(arena_type="flat_track", seed=1))
    txt = out_xml.read_text(encoding="utf-8").replace(
        "</worldbody>",
        '  <geom name="test_pillar" type="cylinder" pos="2.0 0.0 0.8" size="0.25 0.8" contype="1" conaffinity="1"/>\n</worldbody>',
    )
    out_xml.write_text(txt, encoding="utf-8")

    model = mujoco.MjModel.from_xml_path(str(out_xml))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    angles, ranges = scan_mujoco_lidar_360(model, data, body_name="torso", n_rays=36, max_range_m=6.0)
    assert len(angles) == 36
    # Forward ray (angle == 0) must detect the cylinder face at ~1.75 m!
    fwd_idx = int(np.argmin(np.abs(angles)))
    assert 1.65 <= ranges[fwd_idx] <= 1.85, f"Expected ~1.75m forward LiDAR hit, got {ranges[fwd_idx]:.3f}m"


def test_telemetry_logger_and_2x2_tiled_grid_video(tmp_path: Path):
    logger = TrainingTelemetryLogger(tmp_path / "logs", run_name="unit_ppo")
    logger.log(0, {"reward": 12.5, "vx_m_s": 0.05})
    logger.log(10000, {"reward": 88.2, "vx_m_s": 0.42})
    logger.close()
    assert logger.jsonl_path.exists() and len(logger.jsonl_path.read_text().splitlines()) == 2

    dummy_frames = [np.full((120, 160, 3), 60 + 20 * i, dtype=np.uint8) for i in range(4)]
    mp4 = stitch_tiled_video_grid(
        [(f"Sim {k}", dummy_frames) for k in range(4)],
        tmp_path / "grid.mp4",
        cols=2,
        tile_size=(160, 120),
        fps=10,
    )
    assert mp4.exists() and mp4.stat().st_size > 500


def test_dashboard_and_central_factory_hub_generation(tmp_path: Path):
    repo_root = tmp_path
    emb = repo_root / "embodiments" / "106_hitmonlee"
    (emb / "reports").mkdir(parents=True)
    (emb / "renders").mkdir(parents=True)
    td = generate_training_dashboard_html(emb, repo_root / "docs" / "training" / "training-dashboard.html")
    hub = generate_factory_hub_html(repo_root, embodiment_id="106_hitmonlee")
    assert td.exists() and "Out-of-Sample" in td.read_text(encoding="utf-8")
    assert hub.exists() and "151-Robot Production Factory Hub" in hub.read_text(encoding="utf-8")


def test_all_seven_foundation_and_city_preset_arenas_compile_and_step(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")
    presets = list_preset_arenas()
    assert len(presets) == 7
    for meta in presets:
        bp = get_preset_blueprint(meta["id"])
        out_xml = tmp_path / "presets" / f"{meta['id']}.xml"
        compile_blueprint_to_mjcf(bp, base_xml, out_xml)
        model = mujoco.MjModel.from_xml_path(str(out_xml))
        data = mujoco.MjData(model)
        step_arena_dynamics(model, data, bp, t_s=2.0)
        mujoco.mj_step(model, data)
