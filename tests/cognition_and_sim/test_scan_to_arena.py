"""
Comprehensive unit & MuJoCo integration tests for `pokebot.sim.arenas.scan_to_arena`.

Covers all 4 conversion paths:
  1. Declarative `ArenaBlueprint` (curb + stairs + ramp + friction patches + obstacles + moving pedestrian + UWB path)
  2. 2D Schematic / Floorplan PNG -> Blueprint JSON + MuJoCo XML + 2-panel verification PNG
  3. 3D Street Scan mesh (`.ply` tilted by 7.5 deg with ramp + 3 cm curb + 2 bollards) -> leveled `<hfield>` + obstacles
  4. Real Street Photo Layout Proxy (with & without metric `depth_estimator` hook) -> parametric sidewalk MuJoCo arena
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import mujoco
import numpy as np
import trimesh
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from pokebot.sim.arenas.scan_to_arena import (
    ArenaBlueprint,
    CurbSpec,
    FrictionPatchSpec,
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


MINIMAL_ROBOT_XML = """<mujoco model="mini_scan_bot">
  <compiler angle="radian"/>
  <worldbody>
    <geom name="floor" type="plane" size="25 25 0.1" friction="0.95 0.01 0.002"/>
    <body name="torso" pos="0 0 0.72">
      <freejoint/>
      <inertial pos="0 0 0" mass="12.0" diaginertia="0.12 0.12 0.12"/>
      <geom name="torso_box" type="box" size="0.12 0.12 0.22"/>
    </body>
  </worldbody>
</mujoco>
"""


def test_path1_declarative_blueprint_stairs_puddle_moving_pedestrian(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")

    bp = ArenaBlueprint(
        name="downtown_stress_test",
        floor_friction=0.92,
        curbs=[CurbSpec(name="entry_curb", x=1.5, y=0.0, length_x=0.8, width_y=2.0, height_z=0.03)],
        stairs=[StaircaseSpec(name="plaza_stairs", start_x=3.0, start_y=1.6, n_steps=4, tread_m=0.30, riser_m=0.12, width_m=1.4)],
        ramps=[RampSpec(name="access_ramp", x=3.6, y=-1.6, length_m=1.8, width_m=1.2, slope_deg=5.0)],
        friction_patches=[
            FrictionPatchSpec(name="rain_puddle", x=2.4, y=0.0, length_x=1.4, width_y=1.2, surface_type="wet_tile", friction=0.40),
            FrictionPatchSpec(name="side_grass", x=5.0, y=2.5, length_x=2.0, width_y=1.0, surface_type="grass"),
        ],
        obstacles=[
            ObstacleSpec(name="steel_bollard", x=2.8, y=-0.6, shape="cylinder", radius_m=0.14, height_z=0.95, kind="bollard"),
            ObstacleSpec(name="cafe_table_01", x=4.8, y=0.6, shape="box", length_x=0.9, width_y=0.7, height_z=0.78, yaw_deg=25.0, kind="cafe_table"),
        ],
        pedestrians=[
            PedestrianSpec(name="ped_commuter_01", waypoints_xy=[(3.5, -1.2), (3.5, 1.2)], speed_m_s=1.2, ping_pong=True),
        ],
        uwb_waypoints_xy=[(2.0, 0.0), (5.5, 0.2), (7.5, -0.3)],
    )

    # Round-trip JSON persistence
    json_path = bp.save_json(tmp_path / "blueprint.json")
    bp_loaded = ArenaBlueprint.load_json(json_path)
    assert bp_loaded.name == bp.name
    assert len(bp_loaded.stairs) == 1 and bp_loaded.stairs[0].n_steps == 4
    assert len(bp_loaded.pedestrians) == 1
    assert len(bp_loaded.uwb_waypoints_xy) == 3

    out_xml = tmp_path / "arenas" / "downtown.xml"
    meta = compile_blueprint_to_mjcf(json_path, base_xml, out_xml)
    assert out_xml.exists()
    assert meta["stair_steps_count"] == 4
    assert meta["friction_patches_count"] == 2
    assert meta["pedestrians_count"] == 1
    assert meta["uwb_waypoints_count"] == 3

    model = mujoco.MjModel.from_xml_path(str(out_xml))
    data = mujoco.MjData(model)

    # Verify wet puddle friction and stair step geoms exist in compiled MuJoCo model
    puddle_gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "rain_puddle")
    assert puddle_gid >= 0
    assert abs(float(model.geom_friction[puddle_gid, 0]) - 0.40) < 1e-3

    step0_gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "plaza_stairs_step_00")
    step3_gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "plaza_stairs_step_03")
    assert step0_gid >= 0 and step3_gid >= 0
    assert float(model.geom_size[step3_gid, 2]) > float(model.geom_size[step0_gid, 2]) * 3.5

    # Verify moving mocap pedestrian + UWB beacon advance smoothly along trajectories during mj_step
    pos_t0 = step_arena_dynamics(model, data, bp_loaded, t_s=0.0)
    mujoco.mj_step(model, data)
    pos_t1 = step_arena_dynamics(model, data, bp_loaded, t_s=1.0)
    for _ in range(10):
        mujoco.mj_step(model, data)

    assert abs(pos_t0["ped_commuter_01"][1] - (-1.2)) < 1e-3
    assert abs(pos_t1["ped_commuter_01"][1] - 0.0) < 1e-3
    assert pos_t1["uwb_target_beacon"][0] > pos_t0["uwb_target_beacon"][0] + 0.5


def test_path2_schematic_image_to_arena_and_mujoco_step(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")

    # Draw synthetic top-down street schematic (320x200 px at 0.04 m/px -> 12.8 m x 8.0 m)
    w, h = 320, 200
    img = Image.new("RGB", (w, h), (242, 244, 246))
    dr = ImageDraw.Draw(img)

    # Top horizontal dark wall & L-shaped corner wall
    dr.rectangle([(20, 14), (295, 28)], fill=(25, 28, 32))
    dr.rectangle([(20, 170), (295, 184)], fill=(25, 28, 32))
    dr.rectangle([(280, 110), (295, 184)], fill=(25, 28, 32))

    # Circular dark bollard (radius ~8 px -> ~0.32 m)
    dr.ellipse([(140 - 8, 95 - 8), (140 + 8, 95 + 8)], fill=(20, 22, 26))

    # Rotated/oriented rectangular planter box
    dr.polygon([(205, 52), (240, 62), (234, 80), (199, 70)], fill=(30, 32, 36))

    # Blue/cyan wet-tile puddle patch
    dr.rectangle([(155, 110), (215, 152)], fill=(45, 165, 235))

    # Green spawn marker + 2 UWB waypoint dots
    dr.ellipse([(45 - 6, 100 - 6), (45 + 6, 100 + 6)], fill=(30, 210, 65))
    dr.ellipse([(135 - 5, 130 - 5), (135 + 5, 130 + 5)], fill=(30, 210, 65))
    dr.ellipse([(245 - 5, 100 - 5), (245 + 5, 100 + 5)], fill=(30, 210, 65))

    schem_png = tmp_path / "street_schematic.png"
    img.save(schem_png)

    out_dir = tmp_path / "schem_out"
    res = schematic_image_to_arena(
        schem_png,
        meters_per_pixel=0.04,
        out_dir=out_dir,
        robot_mjcf_path=base_xml,
        arena_name="orchard_schematic",
    )

    bp: ArenaBlueprint = res["blueprint"]
    assert Path(res["blueprint_json"]).exists()
    assert Path(res["arena_xml"]).exists()
    assert Path(res["verification_png"]).exists()

    # Check extracted geometry types
    shapes = {ob.shape for ob in bp.obstacles}
    assert "cylinder" in shapes, f"Expected circular bollard in {bp.obstacles}"
    assert "box" in shapes, f"Expected wall/planter boxes in {bp.obstacles}"
    assert len(bp.friction_patches) >= 1
    assert abs(bp.friction_patches[0].resolved_friction()[0] - 0.40) < 1e-3
    assert len(bp.uwb_waypoints_xy) == 2

    # Compile & step cleanly in MuJoCo
    model = mujoco.MjModel.from_xml_path(res["arena_xml"])
    data = mujoco.MjData(model)
    assert mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "uwb_target_beacon") >= 0
    for _ in range(20):
        mujoco.mj_step(model, data)


def test_path3_3d_street_scan_levels_ground_exports_hfield_and_bollards(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")

    # Synthesize a 3D street scan mesh:
    #   - Flat sidewalk slab (8.0 m x 4.0 m at z = 0)
    #   - 3 cm curb block (x in [1.0, 2.2], y in [-1.5, 1.5], top at z = 0.03 m)
    #   - Sloped ramp (x in [2.6, 4.4], y in [-1.2, 1.2], rising up to ~0.14 m)
    #   - 2 vertical bollards (radius 0.16 m, height 1.05 m)
    ground = trimesh.creation.box(extents=[8.0, 4.0, 0.04])
    ground.apply_translation([2.5, 0.0, -0.02])  # top face at z = 0.0

    curb = trimesh.creation.box(extents=[1.2, 3.0, 0.03])
    curb.apply_translation([1.6, 0.0, 0.015])  # top face at z = 0.03 m

    # Wedge ramp rising linearly from z=0 at x=2.6 to z=0.14 at x=4.4
    ramp_verts = np.array([
        [2.6, -1.1, 0.0],
        [4.4, -1.1, 0.0],
        [4.4, -1.1, 0.14],
        [2.6,  1.1, 0.0],
        [4.4,  1.1, 0.0],
        [4.4,  1.1, 0.14],
    ], dtype=np.float64)
    ramp_faces = np.array([
        [0, 1, 2], [3, 5, 4],
        [0, 2, 5], [0, 5, 3],  # top sloped face
        [1, 4, 5], [1, 5, 2],  # vertical back face
        [0, 3, 4], [0, 4, 1],  # bottom face
    ], dtype=np.int64)
    ramp = trimesh.Trimesh(vertices=ramp_verts, faces=ramp_faces)

    bollard_1 = trimesh.creation.cylinder(radius=0.16, height=1.05, sections=24)
    bollard_1.apply_translation([3.0, 1.45, 0.525])

    bollard_2 = trimesh.creation.cylinder(radius=0.16, height=1.05, sections=24)
    bollard_2.apply_translation([5.2, -1.25, 0.525])

    scene_mesh = trimesh.util.concatenate([ground, curb, ramp, bollard_1, bollard_2])

    # Intentionally tilt the raw scan by 7.5 deg around Y and shift Z by +1.4 m (like handheld iPhone LiDAR!)
    tilt_tf = trimesh.transformations.rotation_matrix(math.radians(7.5), [0.0, 1.0, 0.0])
    tilt_tf[2, 3] = 1.40
    scene_mesh.apply_transform(tilt_tf)

    scan_ply = tmp_path / "tilted_sidewalk_scan.ply"
    scene_mesh.export(scan_ply)

    out_dir = tmp_path / "scan3d_out"
    res = scan_3d_to_arena(
        scan_ply,
        out_dir=out_dir,
        robot_mjcf_path=base_xml,
        arena_name="lidar_sidewalk",
        grid_resolution_m=0.05,
    )

    bp: ArenaBlueprint = res["blueprint"]
    assert Path(res["blueprint_json"]).exists()
    assert Path(res["hfield_png"]).exists()
    assert Path(res["arena_xml"]).exists()
    assert Path(res["preview_png"]).exists()

    # Ground plane auto-leveling recovered the 7.5 deg tilt cleanly
    assert abs(res["plane_fit"]["ground_tilt_deg"] - 7.5) < 1.5, f"Unexpected plane fit: {res['plane_fit']}"

    # Heightfield captures curb + ramp without tall bollards
    assert bp.heightfield is not None
    assert 0.10 <= bp.heightfield.max_height_m <= 0.185

    # Clustered the 2 vertical bollards cleanly
    assert len(bp.obstacles) == 2, f"Expected 2 bollards, got {bp.obstacles}"
    for ob in bp.obstacles:
        assert ob.height_z >= 0.85

    # Load into MuJoCo, verify <hfield> exists & raycasts non-zero terrain, and step physics!
    model = mujoco.MjModel.from_xml_path(res["arena_xml"])
    data = mujoco.MjData(model)
    assert model.nhfield == 1
    mujoco.mj_forward(model, data)
    # Raycast downward across the heightfield to confirm real non-flat elevation in MuJoCo physics
    gid = np.zeros(1, dtype=np.int32)
    sample_z = []
    for sx in np.linspace(bp.bounds_xy[0] + 0.4, bp.bounds_xy[1] - 0.4, 9):
        dist = mujoco.mj_ray(
            model, data,
            np.array([float(sx), 0.0, 2.0], dtype=np.float64),
            np.array([0.0, 0.0, -1.0], dtype=np.float64),
            None, 1, -1, gid,
        )
        if dist >= 0.0:
            sample_z.append(2.0 - float(dist))
    assert sample_z and max(sample_z) >= 0.08, f"Expected elevated ramp/curb on MuJoCo <hfield>, got {sample_z}"
    for _ in range(20):
        mujoco.mj_step(model, data)


def test_path4_street_photo_proxy_and_depth_hook(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")

    # Synthesize a perspective rainy sidewalk photo (320x240)
    w, h = 320, 240
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    # Sky / upper arcade
    arr[:120, :, :] = (175, 188, 200)
    # Sidewalk bright central pavement in lower half + dark building edges on far left/right
    arr[120:, :, :] = (38, 42, 48)
    arr[120:, 65:255, :] = (135, 138, 142)
    # Bright specular wet reflections on pavement
    arr[150:220, 105:195, :] = (232, 236, 242)
    # 2 dark vertical lamppost/bollard columns in mid-frame
    arr[55:195, 92:104, :] = (22, 24, 28)
    arr[60:175, 224:238, :] = (24, 26, 30)

    photo_png = tmp_path / "singapore_rainy_sidewalk.png"
    Image.fromarray(arr).save(photo_png)

    out_dir = tmp_path / "photo_out"
    res = street_photo_to_arena(
        photo_png,
        out_dir=out_dir,
        robot_mjcf_path=base_xml,
        arena_name="sg_rainy_proxy",
        city_preset="singapore_sidewalk",
    )

    bp: ArenaBlueprint = res["blueprint"]
    assert Path(res["blueprint_json"]).exists()
    assert Path(res["arena_xml"]).exists()
    assert Path(res["verification_png"]).exists()
    assert res["analysis"]["detected_poles_count"] >= 2
    assert res["analysis"]["wet_specular_fraction"] >= 0.15
    assert len(bp.friction_patches) >= 1
    assert any("Monocular proxy mode" in n for n in bp.notes)

    model = mujoco.MjModel.from_xml_path(res["arena_xml"])
    data = mujoco.MjData(model)
    for _ in range(15):
        mujoco.mj_step(model, data)

    # Also test optional Depth-Anything / Metric3D upgrade hook
    def fake_metric_depth(rgb_img: np.ndarray) -> np.ndarray:
        return np.full(rgb_img.shape[:2], 4.25, dtype=np.float32)

    res_depth = street_photo_to_arena(
        photo_png,
        out_dir=tmp_path / "photo_depth_out",
        robot_mjcf_path=base_xml,
        arena_name="sg_metric_depth",
        depth_estimator=fake_metric_depth,
        render_preview=False,
    )
    assert res_depth["analysis"]["used_metric_depth"] is True
    assert any("Metric depth supplied" in n for n in res_depth["blueprint"].notes)
    assert all(abs(ob.x - 4.25) < 0.05 for ob in res_depth["blueprint"].obstacles)
