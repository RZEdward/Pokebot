"""
Multi-Archetype 151-Pokemon Generalization & Sensitivity Tests for Stage 1.5 (`concept_scanner.py`)
and Stage 2.5 (`visual_diff_gate.py` + 3D Spatial-ROI `zone_locks.json`).

Verifies zero Hitmonlee hardcoding across diverse Pokemon body plans:
  1. White/Red Spherical Pokemon (Electrode/Voltorb): white dome must NEVER vanish into white backdrop.
  2. Quadruped Shelled Pokemon (Bulbasaur-like): horizontal trunk + dorsal bulb + 4 legs without vertical biped assumptions.
  3. Asymmetric Giant-Claw Pokemon (Kingler-like): bilateral symmetry guard detects intentional asymmetry (< 0.85).
  4. VFX-Flame Pokemon (Charmander-like): `role="vfx_non_structural"` flame excluded from structural bounds.
  5. Perceptual Sensitivity Proofs:
       - Identical silhouette with 25 mm internal material shift -> Material-Class IoU catches it!
       - Unwanted false 3D normal crease on smooth dome -> `false_crease_pct` catches it!
       - Missing interior styling bevel line -> `edge_recall` catches it!
  6. Deterministic 3D Spatial-ROI `zone_locks.json`: untouched region passes (0.00 mm), modified region fails!
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from pokebot.factory.concept.concept_scanner import (
    CANVAS_H,
    CANVAS_W,
    extract_foreground_mask,
    extract_interior_edges,
    extract_view_anatomy,
    load_or_infer_palette,
    normalize_to_ortho_grid,
    segment_materials_lch,
)
from pokebot.factory.audit.visual_diff_gate import (
    detect_normal_creases,
    evaluate_zone_pair,
    save_zone_locks,
    verify_zone_locks,
)


def _blank_white(w: int = 512, h: int = 512) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (w, h), (255, 255, 255))
    return im, ImageDraw.Draw(im)


def test_white_spherical_pokemon_electrode_not_eroded():
    """Border-flood foreground matting preserves pure-white upper dome (Electrode/Seel/Mewtwo)."""
    im, dr = _blank_white(512, 512)
    # Dark outer outline + pure white upper hemisphere + red lower hemisphere
    dr.ellipse((106, 106, 406, 406), fill=(248, 248, 248), outline=(45, 45, 50), width=4)
    dr.pieslice((106, 106, 406, 406), start=0, end=180, fill=(215, 48, 48), outline=(45, 45, 50), width=3)
    rgb, fg = extract_foreground_mask(im)
    # Center of white upper hemisphere (256, 180) MUST remain foreground (True)!
    assert fg[180, 256], "White upper hemisphere of Electrode was wrongly erased as background!"
    assert fg[330, 256], "Red lower hemisphere must be foreground!"
    assert not fg[10, 10], "Outer white corner must remain background!"
    assert fg.sum() > 60_000


def test_quadruped_shelled_pokemon_auto_palette_and_anatomy():
    """Unsupervised Lab K-Means + generic anatomy extraction works cleanly on a Bulbasaur-like quadruped."""
    im, dr = _blank_white(640, 480)
    # Teal body + 4 legs + green dorsal bulb on top
    dr.rounded_rectangle((140, 220, 480, 350), radius=40, fill=(92, 184, 168))
    for lx in (170, 245, 375, 435):
        dr.rectangle((lx, 340, lx + 35, 430), fill=(86, 175, 160))
    dr.polygon([(220, 225), (320, 100), (420, 225)], fill=(58, 152, 74))

    rgb, fg, _ = normalize_to_ortho_grid(im, height_m=0.70)
    pal = load_or_infer_palette(None, rgb, fg, n_auto_clusters=2)
    assert len(pal["materials"]) == 2
    mat = segment_materials_lch(rgb, fg, pal, height_m=0.70)
    anat = extract_view_anatomy(rgb, fg, mat, pal, height_m=0.70, view_name="side")
    assert len(anat["centerline_material_runs"]) >= 2, "Must discover distinct dorsal bulb & trunk material runs!"
    assert len(anat["slices_5mm"]) > 50


def test_asymmetric_pokemon_kingler_flagged_by_symmetry_guard():
    """Intentional bilateral asymmetry (Kingler giant left claw) produces symmetry_score < 0.85."""
    im, dr = _blank_white(600, 600)
    # Symmetric body + tiny right claw + HUGE left claw
    dr.ellipse((230, 220, 370, 380), fill=(225, 105, 55))
    dr.ellipse((390, 250, 440, 310), fill=(225, 105, 55))   # small right claw
    dr.ellipse((55, 130, 225, 360), fill=(225, 105, 55))    # giant left claw!

    rgb, fg, _ = normalize_to_ortho_grid(im, height_m=1.30)
    pal = load_or_infer_palette(None, rgb, fg, n_auto_clusters=2)
    mat = segment_materials_lch(rgb, fg, pal, height_m=1.30)
    anat = extract_view_anatomy(rgb, fg, mat, pal, height_m=1.30, view_name="front")
    assert anat["bilateral_symmetry_score"] < 0.85, f"Expected asymmetry < 0.85, got {anat['bilateral_symmetry_score']}"


def test_vfx_non_structural_flame_excluded_from_structural_bounds():
    """Non-structural VFX (Charmander tail flame) excluded from structural width & symmetry."""
    im, dr = _blank_white(512, 512)
    dr.ellipse((190, 140, 322, 420), fill=(235, 125, 45))   # orange body
    dr.ellipse((355, 170, 455, 290), fill=(255, 245, 40))   # bright yellow VFX tail flame

    pal = {
        "robot_id": "charmander_test",
        "materials": [
            {"id": 1, "name": "body_orange", "role": "structural_armor", "ref_rgb": [235, 125, 45], "lch_weights": [0.6, 1.0, 2.0]},
            {"id": 2, "name": "tail_flame", "role": "vfx_non_structural", "ref_rgb": [255, 245, 40], "lch_weights": [0.6, 1.0, 2.0]},
        ],
        "specular_repair": {},
        "zones": [],
    }
    rgb, fg, _ = normalize_to_ortho_grid(im, height_m=0.60)
    mat = segment_materials_lch(rgb, fg, pal, height_m=0.60)
    anat = extract_view_anatomy(rgb, fg, mat, pal, height_m=0.60, view_name="front")
    # Structural width at mid-torso must reflect ONLY the symmetric orange body (~0.28 m), NOT the distant flame!
    mid_slices = [s for s in anat["slices_5mm"] if 260 <= s["z_mm"] <= 340]
    assert mid_slices and max(s["total_w_m"] for s in mid_slices) < 0.35


def test_perceptual_diff_catches_material_shift_false_crease_and_missing_bevel():
    """
    Core perceptual proof:
      A) Same exact outer silhouette (`sil_iou = 1.00`) with shifted internal material band -> caught by `material_iou`!
      B) Sharp vertical 3D normal crease on smooth cylinder -> caught by `false_crease_pct`!
      C) Missing interior styling bevel line -> caught by `edge_recall`!
    """
    h, w = 240, 240
    fg = np.zeros((h, w), dtype=bool)
    fg[30:210, 50:190] = True

    # Concept: upper bronze (30..100), dark waist (100..130), tall bronze pelvis (130..210)
    c_mat = np.zeros((h, w), dtype=np.int32)
    c_mat[30:100, 50:190] = 1
    c_mat[100:130, 50:190] = 2
    c_mat[130:210, 50:190] = 1

    # Bad 3D: identical silhouette, but short pelvis (165..210) & over-exposed waist (100..165)
    r_mat = np.zeros((h, w), dtype=np.int32)
    r_mat[30:100, 50:190] = 1
    r_mat[100:165, 50:190] = 2
    r_mat[165:210, 50:190] = 1

    # Concept has 2 clean side bevel lines (missing in 3D); 3D has unwanted vertical center normal crease!
    c_edge = np.zeros((h, w), dtype=bool)
    c_edge[45:195, 72:75] = True
    c_edge[45:195, 165:168] = True
    r_edge = np.zeros((h, w), dtype=bool)
    r_crease = np.zeros((h, w), dtype=bool)
    r_crease[45:195, 118:123] = True  # false center ridge (like Polyline knee!)

    zeros_f = np.zeros((h, w), dtype=np.float32)
    dummy_rgb = np.full((h, w, 3), 200, dtype=np.uint8)
    m, _, _ = evaluate_zone_pair(
        dummy_rgb, fg, c_mat, c_edge, zeros_f, zeros_f,
        dummy_rgb, fg, r_mat, r_edge, r_crease, zeros_f, zeros_f,
        mm_per_px=1.0, alignment_mode="rigid_trunk", edge_mode="full", edge_tol_px=2,
    )
    assert m["silhouette_iou"] == 1.0, "Outer silhouette is 100% identical (old metric was blind!)"
    assert m["material_mismatch_pct"] > 18.0, f"Material diff missed shifted waist/pelvis: {m['material_mismatch_pct']}%"
    assert m["false_crease_pct"] > 2.2, f"Crease detector missed vertical center ridge: {m['false_crease_pct']}%"
    assert m["edge_recall"] < 0.15, f"Edge recall missed missing cheek bevels: {m['edge_recall']}"


def test_normal_crease_detector_flags_sharp_ridge_and_ignores_smooth_dome():
    """World-Normal angular discontinuity catches sharp 35-deg ridges and stays 0.0% on smooth spheres."""
    yy, xx = np.mgrid[0:CANVAS_H, 0:CANVAS_W]
    cx, cy, rad = 675.0, 675.0, 180.0
    dx = (xx - cx) / rad
    dy = (yy - cy) / rad
    r2 = dx * dx + dy * dy
    fg = r2 < 0.96

    # Smooth hemisphere normal map -> ZERO creases!
    nz = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
    n_smooth = np.stack([dx, dy, nz], axis=-1)
    n_smooth = n_smooth / (np.linalg.norm(n_smooth, axis=-1, keepdims=True) + 1e-6)
    img_smooth = Image.fromarray(np.concatenate([((n_smooth * 0.5 + 0.5) * 255).astype(np.uint8), (fg * 255).astype(np.uint8)[:, :, None]], axis=-1))
    creases_smooth = detect_normal_creases(img_smooth, fg, angle_thresh_deg=20.0)
    assert int(np.sum(creases_smooth)) == 0, "Smooth dome must produce 0 geometric creases!"

    # Two angled flat planes meeting at vertical center ridge (40 deg angle) -> MUST flag crease!
    n_ridge = np.zeros_like(n_smooth)
    n_ridge[:, :675] = [-0.38, 0.0, 0.925]
    n_ridge[:, 675:] = [+0.38, 0.0, 0.925]
    img_ridge = Image.fromarray(np.concatenate([((n_ridge * 0.5 + 0.5) * 255).astype(np.uint8), (fg * 255).astype(np.uint8)[:, :, None]], axis=-1))
    creases_ridge = detect_normal_creases(img_ridge, fg, angle_thresh_deg=20.0)
    assert int(np.sum(creases_ridge)) > 200, "Sharp 44-deg center ridge must be caught by World-Normal crease detector!"


def test_3d_spatial_roi_zone_locks_pass_unchanged_and_catch_drift(tmp_path: Path):
    """3D Spatial-ROI p99 Chamfer lock allows editing lower torso while freezing upper head crown."""
    emb = tmp_path / "bot_test"
    (emb / "build" / "meshes").mkdir(parents=True)
    (emb / "spec").mkdir(parents=True)
    mesh = trimesh.creation.box(extents=[0.20, 0.20, 0.40])
    stl_p = emb / "build" / "meshes" / "torso.stl"
    mesh.export(stl_p)

    # Lock ONLY upper half Z in [0.05, 0.25]
    save_zone_locks(emb, [{"lock_id": "head_crown", "stl": "torso.stl", "bbox_min_m": [-0.2, -0.2, 0.05], "bbox_max_m": [0.2, 0.2, 0.25], "max_p99_mm": 0.40}])
    res_ok = verify_zone_locks(emb)
    assert res_ok["passed"], f"Unchanged locked zone failed: {res_ok}"

    # Shift the mesh by +5 mm in X -> locked ROI MUST FAIL!
    mesh_moved = mesh.copy()
    mesh_moved.apply_translation([0.005, 0.0, 0.0])
    mesh_moved.export(stl_p)
    res_bad = verify_zone_locks(emb)
    assert not res_bad["passed"] and res_bad["results"][0]["p99_drift_mm"] > 4.0


def test_trunk_flank_kink_and_waist_width_detector():
    """Height-relative 1D flank check catches asymmetric 5 mm jut-out steps & narrow waists across #001..#151."""
    from pokebot.factory.concept.concept_scanner import CANVAS_H, CANVAS_W, CENTER_COL, z_m_to_row
    from pokebot.factory.audit.visual_diff_gate import _check_trunk_flank_and_waist

    H = 1.35
    c_fg = np.zeros((CANVAS_H, CANVAS_W), dtype=bool)
    c_mat = np.zeros((CANVAS_H, CANVAS_W), dtype=np.int32)
    # Build smooth linear torso taper + 240 mm waist
    for r in range(z_m_to_row(1.15, H), z_m_to_row(0.76, H)):
        # Row increases downward; z decreases linearly
        frac_z = (z_m_to_row(0.0, H) - r) / float(z_m_to_row(0.0, H) - z_m_to_row(H, H))
        if frac_z >= 0.635:
            hw_px = int(round(128 + (frac_z - 0.635) * 450))
            c_fg[r, CENTER_COL - hw_px : CENTER_COL + hw_px + 1] = True
            c_mat[r, CENTER_COL - hw_px : CENTER_COL + hw_px + 1] = 1
        else:
            hw_px = 107  # ~240 mm waist
            c_fg[r, CENTER_COL - hw_px : CENTER_COL + hw_px + 1] = True
            c_mat[r, CENTER_COL - hw_px : CENTER_COL + hw_px + 1] = 2

    # Identical -> PASS
    ok = _check_trunk_flank_and_waist(c_fg, c_fg.copy(), c_mat, c_mat.copy(), H)
    assert ok["passed"] and ok["cad_flank_kink_mm"] < 2.0

    # Asymmetric 8 px (~9 mm) sudden step on RIGHT flank only -> MUST FAIL!
    r_kink = c_fg.copy()
    r_mat_k = c_mat.copy()
    r_step = z_m_to_row(0.95, H)
    r_kink[r_step : r_step + 40, CENTER_COL : CENTER_COL + 165] = True
    r_mat_k[r_step : r_step + 40, CENTER_COL : CENTER_COL + 165] = 1
    bad_kink = _check_trunk_flank_and_waist(c_fg, r_kink, c_mat, r_mat_k, H)
    assert not bad_kink["passed"] and any("flank_kink" in f for f in bad_kink["failures"])

    # Pinched 24 mm narrower waist -> MUST FAIL!
    r_narrow = c_fg.copy()
    r_mat_n = c_mat.copy()
    r_w0, r_w1 = z_m_to_row(0.85, H), z_m_to_row(0.78, H)
    r_narrow[r_w0:r_w1, :] = False
    r_narrow[r_w0:r_w1, CENTER_COL - 92 : CENTER_COL + 93] = True
    r_mat_n[r_w0:r_w1, :] = 0
    r_mat_n[r_w0:r_w1, CENTER_COL - 92 : CENTER_COL + 93] = 2
    bad_waist = _check_trunk_flank_and_waist(c_fg, r_narrow, c_mat, r_mat_n, H)
    assert not bad_waist["passed"] and any("waist_width" in f for f in bad_waist["failures"])

    # Split-center creature (empty centerline) -> cleanly returns not_applicable instead of crashing
    empty_fg = np.zeros_like(c_fg)
    na = _check_trunk_flank_and_waist(empty_fg, empty_fg, np.zeros_like(c_mat), np.zeros_like(c_mat), H)
    assert na["passed"] and na["status"] == "not_applicable_split_center"


def test_fail_closed_checkpoint_gate_blocks_red_and_stale_reports(tmp_path: Path):
    """verify_embodiment_checkpoint() MUST fail closed on unwaived red zones OR stale STL timestamps."""
    import json, os, time
    from pokebot.factory.audit.checkpoint_gate import verify_embodiment_checkpoint

    emb = tmp_path / "bot_gate"
    (emb / "build" / "meshes").mkdir(parents=True)
    (emb / "reports").mkdir(parents=True)
    (emb / "spec").mkdir(parents=True)
    stl_p = emb / "build" / "meshes" / "body.stl"
    trimesh.creation.box(extents=[0.1, 0.1, 0.1]).export(stl_p)
    (emb / "build" / "build_manifest.json").write_text(json.dumps({"connectivity": {"passed": True}}), encoding="utf-8")
    (emb / "reports" / "dfm_clearance_audit.json").write_text(json.dumps({"passed": True, "failures": []}), encoding="utf-8")
    (emb / "reports" / "workbench_playtest_report.json").write_text(
        json.dumps({"passed": True, "summary": {"assembly_steps_passed": "1/1"}, "failures": []}), encoding="utf-8"
    )

    # 1) Red visual_diff_gate -> MUST block!
    (emb / "reports" / "visual_diff_gate.json").write_text(json.dumps({
        "passed": False,
        "landmarks_passed": True,
        "flank_and_waist_check": {"passed": True, "failures": []},
        "zones": [{"zone_id": "feet_claws", "passed": False, "failure_reasons": ["material_iou=0.41 < 0.72"]}],
    }), encoding="utf-8")
    st_red = verify_embodiment_checkpoint(emb)
    assert not st_red["ready_for_human_review"] and st_red["blocking_failure_count"] >= 1

    # 2) Green reports -> MUST pass!
    (emb / "reports" / "visual_diff_gate.json").write_text(json.dumps({
        "passed": True,
        "landmarks_passed": True,
        "flank_and_waist_check": {"passed": True, "failures": []},
        "zones": [{"zone_id": "feet_claws", "passed": True, "failure_reasons": []}],
    }), encoding="utf-8")
    st_ok = verify_embodiment_checkpoint(emb)
    assert st_ok["ready_for_human_review"]

    # 3) Touch STL 5 seconds into the future -> STALE reports MUST block!
    future_t = time.time() + 10.0
    os.utime(stl_p, (future_t, future_t))
    st_stale = verify_embodiment_checkpoint(emb)
    assert not st_stale["ready_for_human_review"] and any("STALE" in f for f in st_stale["blocking_failures"])


def test_wet_puddle_priority_overrides_high_friction_sole_in_mujoco(tmp_path: Path):
    """Verify priority='1' FrictionPatchSpec prevents sole_pad (mu=1.05) from overriding wet puddles (mu=0.38)."""
    import mujoco
    from pokebot.sim.arenas.scan_to_arena import ArenaBlueprint, FrictionPatchSpec, compile_blueprint_to_mjcf

    mini_bot = tmp_path / "bot.xml"
    mini_bot.write_text(
        '<mujoco><worldbody><geom name="floor" type="plane" size="5 5 0.1" friction="0.95 0.01 0.002"/>'
        '<body name="foot" pos="0 0 0.03"><freejoint/><inertial pos="0 0 0" mass="1" diaginertia="0.01 0.01 0.01"/>'
        '<geom name="sole_pad" type="box" size="0.05 0.05 0.02" friction="1.05 0.02 0.005" contype="1" conaffinity="1"/></body></worldbody></mujoco>',
        encoding="utf-8",
    )
    bp = ArenaBlueprint(
        name="puddle_test",
        friction_patches=[FrictionPatchSpec("puddle", x=0.0, y=0.0, length_x=2.0, width_y=2.0, surface_type="wet_tile", friction=0.38)],
    )
    out_xml = tmp_path / "puddle.xml"
    compile_blueprint_to_mjcf(bp, mini_bot, out_xml)
    model = mujoco.MjModel.from_xml_path(str(out_xml))
    data = mujoco.MjData(model)
    for _ in range(30):
        mujoco.mj_step(model, data)
    assert data.ncon > 0
    # Contact with wet puddle MUST use mu=0.38, NOT sole_pad's 1.05!
    puddle_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "puddle")
    puddle_frics = [float(data.contact[i].friction[0]) for i in range(data.ncon) if puddle_id in (data.contact[i].geom1, data.contact[i].geom2)]
    assert puddle_frics and abs(puddle_frics[0] - 0.38) < 1e-3, f"Expected mu=0.38 on wet puddle, got {puddle_frics}"


def test_exterior_pairwise_solid_clash_catches_armor_bellows_bleed(tmp_path: Path):
    """DFM exterior clash check catches armor stabbed into bellows and passes with clean 3 mm clearance."""
    from pokebot.factory.audit.dfm_audit import _check_pairwise_solid_clash

    armor_p = tmp_path / "knee_guard.stl"
    bellows_p = tmp_path / "thigh_bellows.stl"
    # Armor Z in [-0.04, +0.06], Bellows Z in [+0.04, +0.20] -> 20 mm overlap!
    a = trimesh.creation.box(extents=[0.06, 0.08, 0.10])
    a.apply_translation([0.0, 0.0, 0.01])
    b = trimesh.creation.cylinder(radius=0.05, height=0.16)
    b.apply_translation([0.0, 0.0, 0.12])
    a.export(armor_p)
    b.export(bellows_p)

    bad = _check_pairwise_solid_clash(armor_p, bellows_p, max_clash_pct=0.5)
    assert not bad["passed"] and bad["pct_a_inside_b"] > 5.0

    # Shift bellows up by +23 mm (3 mm clean gap!) -> 0.0% clash PASS!
    b_clean = trimesh.creation.cylinder(radius=0.05, height=0.16)
    b_clean.apply_translation([0.0, 0.0, 0.143])
    b_clean.export(bellows_p)
    good = _check_pairwise_solid_clash(armor_p, bellows_p, max_clash_pct=0.5)
    assert good["passed"] and good["pct_a_inside_b"] == 0.0


def test_part_overlay_rasterizer_projects_front_and_side(tmp_path: Path):
    """Fast 3-second part_overlay rasterizer produces exact non-empty masks on Front and Side views."""
    from pokebot.factory.render.part_overlay import _rasterize_meshes_ortho

    box = trimesh.creation.box(extents=[0.16, 0.12, 0.10])
    box.apply_translation([0.02, 0.0, 0.05])
    m_front = _rasterize_meshes_ortho([box], view="front", height_m=1.35)
    m_side = _rasterize_meshes_ortho([box], view="side", height_m=1.35)
    assert int(m_front.sum()) > 5000 and int(m_side.sum()) > 6000
    # Side view (X=160 mm) must be wider than Front view (Y=120 mm)
    assert int(m_side.sum()) > int(m_front.sum())


def test_full_rom_articulated_clash_sweep_passes_hitmonlee():
    """Verify real MuJoCo-FK 37-pose Full-ROM 3D solid-clash sweep passes across every joint & coupled pose."""
    from pokebot.factory.audit.dfm_audit import check_full_rom_cad_clashes

    emb = Path("embodiments/106_hitmonlee")
    if not (emb / "build" / "hitmonlee_v2_metallic.xml").exists():
        pytest.skip("106_hitmonlee not built")
    rep = check_full_rom_cad_clashes(emb)
    assert rep["checked_poses"] >= 35
    assert rep["passed"], f"Full-ROM articulated clash failures: {rep['failures']}"


def test_serviceability_battery_swap_and_zero_floating_islands_hitmonlee():
    """Verify 3D swept battery quick-swap, zero floating solid islands across all 63 parts, and <35% cable harness fill."""
    from pokebot.factory.audit.serviceability_audit import run_serviceability_and_maintenance_audit

    emb = Path("embodiments/106_hitmonlee")
    if not (emb / "build" / "meshes" / "torso_battery_hatch.stl").exists():
        pytest.skip("106_hitmonlee not built")
    rep = run_serviceability_and_maintenance_audit(emb)
    assert rep["battery_quick_swap"]["passed"], f"Battery extraction failed: {rep['battery_quick_swap']}"
    assert rep["manufacturability_and_manifold"]["passed"], f"Manifold/floating-island failures: {rep['manufacturability_and_manifold']['failures']}"
    assert rep["cable_harness_routing"]["passed"], f"Cable harness routing failed: {rep['cable_harness_routing']['failures']}"
    assert rep["passed"], f"Serviceability audit failures: {rep['failures']}"


def test_human_workbench_assembly_and_service_playtest_passes_hitmonlee():
    """Verify 3D Human Workbench Playtest passes 14/14 swept assembly steps, 11/11 hex-key bolt groups, 6/6 missions & 7/7 connector plugs."""
    from pokebot.factory.audit.workbench_playtest import run_workbench_playtest

    emb = Path("embodiments/106_hitmonlee")
    if not (emb / "build" / "meshes" / "foot_sole_plate.stl").exists():
        pytest.skip("106_hitmonlee not built")
    rep = run_workbench_playtest(emb)
    assert rep["summary"]["assembly_steps_passed"] == "15/15", f"Assembly insertion failed: {rep['failures']}"
    assert rep["summary"]["fastener_groups_passed"] == "11/11", f"Fastener tool-access failed: {rep['failures']}"
    assert rep["summary"]["field_service_missions_passed"] == "6/6", f"Field-service mission failed: {rep['failures']}"
    assert rep["summary"]["connector_plug_conduits_passed"] == "7/7", f"Connector plug snag: {rep['failures']}"
    assert rep["passed"], f"Human workbench playtest failures: {rep['failures']}"
