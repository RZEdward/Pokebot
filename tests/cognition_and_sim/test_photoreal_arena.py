"""
Unit & MuJoCo integration tests for Photorealistic City Arenas, 2D PBR Textures & Textured Scan/Photo Import.

Covers:
  1. Procedural 2D PBR texture generation (`ensure_arena_textures`)
  2. All 7 PBR-textured MuJoCo preset arenas (1:1 friction-matched textures, valid XML, live MuJoCo step & render)
  3. Upgraded `scan_3d_to_arena()` preserving leveled decimated visual mesh + embedded `.glb`/`.obj` texture over `<hfield>`
  4. Upgraded `street_photo_to_arena()` projecting perspective-rectified ground texture + horizon backdrop into MuJoCo XML
  5. Photorealistic Cycles showcase sheet stitcher (`stitch_city_showcase_sheet`) & dashboard two-tier integration
"""

from __future__ import annotations

import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np
import trimesh
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from pokebot.interfaces.site_builder import generate_factory_hub_html, generate_training_dashboard_html
from pokebot.sim.arenas.photoreal import stitch_city_showcase_sheet
from pokebot.sim.arenas.presets import get_preset_blueprint, list_preset_arenas
from pokebot.sim.arenas.scan_to_arena import (
    compile_blueprint_to_mjcf,
    scan_3d_to_arena,
    step_arena_dynamics,
    street_photo_to_arena,
)
from pokebot.sim.arenas.textures import TEXTURE_GENERATORS, ensure_arena_textures


MINIMAL_ROBOT_XML = """<mujoco model="mini_photoreal_bot">
  <compiler angle="radian"/>
  <visual>
    <global offwidth="640" offheight="360"/>
  </visual>
  <worldbody>
    <light pos="2 -2 4" dir="-0.4 0.4 -0.8" diffuse="0.8 0.8 0.8"/>
    <geom name="floor" type="plane" size="25 25 0.1" friction="0.95 0.01 0.002"/>
    <body name="torso" pos="0 0 0.72">
      <freejoint/>
      <inertial pos="0 0 0" mass="12.0" diaginertia="0.12 0.12 0.12"/>
      <geom name="torso_box" type="box" size="0.12 0.12 0.22"/>
    </body>
  </worldbody>
</mujoco>
"""


def test_procedural_pbr_texture_generation(tmp_path: Path):
    tex_dir = tmp_path / "textures"
    paths = ensure_arena_textures(tex_dir, size=128)
    assert set(paths.keys()) == set(TEXTURE_GENERATORS.keys())
    assert len(paths) >= 18

    for key, p in paths.items():
        assert p.exists(), f"Missing generated texture: {key}"
        arr = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)
        assert arr.shape == (128, 128, 3)
        assert float(arr.std()) > 5.0, f"Texture '{key}' appears flat/blank (std={arr.std():.2f})"


def test_textured_preset_arenas_compile_respect_friction_parity_and_render(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")
    tex_dir = tmp_path / "textures"
    ensure_arena_textures(tex_dir, size=128)

    for meta in list_preset_arenas():
        pid = meta["id"]
        bp = get_preset_blueprint(pid, textures_dir=tex_dir)

        # Enforce ZERO "liar terrain" guardrail: wet puddle/wet-tile textures ONLY on low-friction pads!
        for fp in bp.friction_patches:
            mu_s, _, _ = fp.resolved_friction()
            if fp.texture_path and any(k in Path(fp.texture_path).name for k in ("puddle", "wet_tile", "asphalt_wet")):
                assert mu_s <= 0.45, f"Liar terrain detected in {pid}.{fp.name}: wet texture with mu={mu_s}"

        out_xml = tmp_path / "arenas" / f"{pid}.xml"
        comp = compile_blueprint_to_mjcf(bp, base_xml, out_xml)
        assert comp["textures_added"] >= 2, f"Expected 2D textures wired into {pid}"
        assert comp["materials_added"] >= 2, f"Expected textured materials wired into {pid}"

        # Confirm real <texture type="2d"> and <material texture="..."> in compiled XML
        root = ET.parse(out_xml).getroot()
        tex2d = root.findall(".//asset/texture[@type='2d']")
        assert len(tex2d) >= 2

        model = mujoco.MjModel.from_xml_path(str(out_xml))
        data = mujoco.MjData(model)
        step_arena_dynamics(model, data, bp, t_s=1.0)
        mujoco.mj_step(model, data)

        # Verify offscreen renderer produces a non-blank textured frame
        ren = mujoco.Renderer(model, height=180, width=320)
        ren.update_scene(data, camera="arena_birdseye")
        frame = ren.render()
        ren.close()
        assert frame.shape == (180, 320, 3)
        assert float(frame.std()) > 8.0


def test_scan_3d_preserves_embedded_texture_and_leveled_visual_mesh_over_hfield(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")

    # Build a textured 3D ground slab + curb + bollard and export as .glb with embedded PBR texture!
    grid_x = np.linspace(-1.5, 4.5, 16)
    grid_y = np.linspace(-1.5, 1.5, 10)
    xx, yy = np.meshgrid(grid_x, grid_y)
    zz = np.where((xx >= 1.0) & (xx <= 2.5), 0.04, 0.0)
    verts = np.column_stack([xx.ravel(), yy.ravel(), zz.ravel()])
    uvs = np.column_stack([
        (xx.ravel() - grid_x.min()) / (grid_x.max() - grid_x.min()),
        (yy.ravel() - grid_y.min()) / (grid_y.max() - grid_y.min()),
    ])
    ny, nx = xx.shape
    faces = []
    for r in range(ny - 1):
        for c in range(nx - 1):
            i0 = r * nx + c
            i1 = i0 + 1
            i2 = i0 + nx
            i3 = i2 + 1
            faces.append([i0, i1, i3])
            faces.append([i0, i3, i2])

    # Create a distinctive checkerboard pavement texture embedded inside the .glb
    tex_arr = np.zeros((128, 128, 3), dtype=np.uint8)
    for r in range(8):
        for c in range(8):
            col = (210, 140, 60) if (r + c) % 2 == 0 else (45, 72, 118)
            tex_arr[r * 16 : (r + 1) * 16, c * 16 : (c + 1) * 16] = col
    tex_img = Image.fromarray(tex_arr, mode="RGB")

    mat = trimesh.visual.material.PBRMaterial(baseColorTexture=tex_img)
    visual = trimesh.visual.TextureVisuals(uv=uvs, material=mat)
    mesh = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces, dtype=np.int64), visual=visual)

    # Tilt slightly like an iPhone LiDAR capture
    tf = trimesh.transformations.rotation_matrix(math.radians(5.0), [0.0, 1.0, 0.0])
    tf[2, 3] = 0.65
    mesh.apply_transform(tf)

    scan_glb = tmp_path / "textured_sidewalk.glb"
    mesh.export(scan_glb)

    out_dir = tmp_path / "scan_glb_out"
    res = scan_3d_to_arena(
        scan_glb,
        out_dir=out_dir,
        robot_mjcf_path=base_xml,
        arena_name="polycam_textured",
        grid_resolution_m=0.08,
        max_visual_faces=20_000,
        render_preview=False,
    )

    assert res["visual_mesh_obj"] is not None and Path(res["visual_mesh_obj"]).exists()
    assert res["visual_mesh_texture_png"] is not None and Path(res["visual_mesh_texture_png"]).exists()
    assert 0 < res["visual_mesh_faces"] <= 20_000
    assert Path(res["hfield_png"]).exists()
    assert Path(res["arena_xml"]).exists()

    # Compiled XML must contain BOTH collision <hfield> AND non-colliding visual <mesh> + 2D texture
    root = ET.parse(res["arena_xml"]).getroot()
    assert root.find(".//asset/hfield") is not None
    assert root.find(".//asset/mesh[@name='arena_scan_visual_mesh']") is not None
    assert root.find(".//asset/texture[@type='2d']") is not None
    vis_geom = root.find(".//worldbody/geom[@name='arena_scan_visual_geom']")
    assert vis_geom is not None and vis_geom.get("contype") == "0"

    model = mujoco.MjModel.from_xml_path(res["arena_xml"])
    data = mujoco.MjData(model)
    assert model.nhfield == 1
    for _ in range(10):
        mujoco.mj_step(model, data)


def test_street_photo_projects_rectified_ground_texture_and_backdrop(tmp_path: Path):
    base_xml = tmp_path / "mini_bot.xml"
    base_xml.write_text(MINIMAL_ROBOT_XML, encoding="utf-8")

    # Synthesize a realistic colored Tokyo/Singapore street photo with striped crosswalk & neon sky
    w, h = 320, 240
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:120, :, :] = (40, 70, 120)
    arr[40:95, 70:140, :] = (235, 90, 150)  # neon sign in backdrop
    arr[45:95, 190:255, :] = (50, 210, 240)
    arr[120:, :, :] = (36, 40, 46)
    arr[120:, 60:260, :] = (128, 134, 142)
    # Yellow tactile line + wet reflection patch on lower pavement
    arr[135:235, 75:92, :] = (232, 192, 34)
    arr[155:215, 125:205, :] = (230, 236, 244)
    arr[55:190, 222:234, :] = (22, 24, 28)

    photo_p = tmp_path / "shibuya_street.png"
    Image.fromarray(arr).save(photo_p)

    res = street_photo_to_arena(
        photo_p,
        out_dir=tmp_path / "photo_tex_out",
        robot_mjcf_path=base_xml,
        arena_name="shibuya_photo",
        city_preset="tokyo_alley",
        render_preview=False,
    )

    assert Path(res["ground_texture_png"]).exists()
    assert Path(res["backdrop_png"]).exists()
    g_arr = np.asarray(Image.open(res["ground_texture_png"]).convert("RGB"), dtype=np.float32)
    b_arr = np.asarray(Image.open(res["backdrop_png"]).convert("RGB"), dtype=np.float32)
    assert g_arr.shape == (512, 512, 3) and float(g_arr.std()) > 10.0
    assert b_arr.shape == (320, 512, 3) and float(b_arr.std()) > 10.0

    # Verify both ground texture and backdrop plane are wired into the MuJoCo XML
    root = ET.parse(res["arena_xml"]).getroot()
    assert root.find(".//worldbody/geom[@name='photo_rectified_ground']") is not None
    assert root.find(".//worldbody/geom[@name='photo_street_backdrop']") is not None
    assert len(root.findall(".//asset/texture[@type='2d']")) >= 2

    model = mujoco.MjModel.from_xml_path(res["arena_xml"])
    data = mujoco.MjData(model)
    for _ in range(10):
        mujoco.mj_step(model, data)


def test_photoreal_city_stitcher_and_two_tier_dashboard(tmp_path: Path):
    # Create 3 synthetic rendered panels and stitch into a crisp hero sheet
    rdir = tmp_path / "panels"
    rdir.mkdir()
    for fname, col in (
        ("city_sg_marina_bay.png", (30, 68, 112)),
        ("city_hk_midlevels.png", (118, 76, 46)),
        ("city_tokyo_shibuya.png", (74, 34, 96)),
    ):
        Image.new("RGB", (440, 380), col).save(rdir / fname)

    stitched = stitch_city_showcase_sheet(rdir, tmp_path / "docs" / "training" / "city_arenas_photoreal_cycles.png", target_width=1200)
    assert stitched.exists()
    im = Image.open(stitched)
    assert im.size[0] == 1200 and im.size[1] > 300

    # Also drop a dummy arenas_gallery.png and verify both dashboard & hub showcase both tiers clearly
    Image.new("RGB", (600, 320), (24, 32, 46)).save(tmp_path / "docs" / "training" / "arenas_gallery.png")
    emb = tmp_path / "embodiments" / "106_hitmonlee"
    (emb / "reports").mkdir(parents=True)
    (emb / "renders").mkdir(parents=True)

    td = generate_training_dashboard_html(emb, tmp_path / "docs" / "training" / "training-dashboard.html")
    hub = generate_factory_hub_html(tmp_path, embodiment_id="106_hitmonlee")
    td_txt = td.read_text(encoding="utf-8")
    hub_txt = hub.read_text(encoding="utf-8")
    assert "city_arenas_photoreal_cycles.png" in td_txt
    assert "arenas_gallery.png" in td_txt
    assert "Two-Tier" in td_txt and "Photorealistic Cycles Hero Replay" in td_txt
    assert "city_arenas_photoreal_cycles.png" in hub_txt
    assert "arenas_gallery.png" in hub_txt
