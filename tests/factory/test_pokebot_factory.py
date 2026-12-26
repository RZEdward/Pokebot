"""End-to-end automated verification tests for the Pokebot 151-Robot Production Factory."""

from __future__ import annotations

import json
from pathlib import Path

import mujoco
import pytest

from pokebot.factory.accounting import classify_part, generate_accounting_pack
from pokebot.factory.schema import load_embodiment
from pokebot.factory.export.isaac_usd import validate_urdf

ROOT = Path(__file__).resolve().parents[2]
HITMONLEE_DIR = ROOT / "embodiments" / "106_hitmonlee"


def test_load_106_hitmonlee_embodiment_schema():
    spec = load_embodiment(HITMONLEE_DIR)
    assert spec.robot_id == "106_hitmonlee"
    assert spec.height_m == pytest.approx(1.35, abs=0.01)
    assert spec.kinematics["total_active_dof"] == 34


def test_cad_library_generates_valid_solids():
    pytest.importorskip("build123d")
    from pokebot.factory.cad.cad_library import (
        ROBSTRIDE_CATALOG,
        make_active_3finger_hand_parts,
        make_cnc_box_spine,
        make_robstride_drum,
    )

    for model in ("RS-04", "RS-03", "RS-02", "RS-00"):
        assert model in ROBSTRIDE_CATALOG
        drum = make_robstride_drum(model, axis="Y")
        assert drum.volume > 0.0
    spine = make_cnc_box_spine(0.28)
    assert spine.volume > 0.0
    hand = make_active_3finger_hand_parts()
    assert len(hand) == 10
    for name, part in hand.items():
        assert part.volume > 0.0, f"Empty hand part: {name}"


def test_classify_part_routes_cnc_mjf_tpu_cleanly():
    assert classify_part("thigh_spine_7075")[0] == "7075-T6"
    assert classify_part("ankle_collar_cranks")[0] == "6061-T6"
    assert classify_part("rs04_drum_y")[0] == "COTS_REF"
    assert classify_part("thigh_bellows")[0] == "TPU_90A_SLS"
    assert classify_part("torso_monocoque_bronze")[0] == "PA12_MJF"
    assert classify_part("visor_gloss_black")[0] == "PC_GLOSS"
    # Regression guard: emissive eye lenses must never match 'eye' -> 17-4PH_SS!
    assert classify_part("eyes_white_emissive")[0] == "PC_GLOSS"
    assert classify_part("torso_lift_eye_ring")[0] == "17-4PH_SS"


def test_compiled_106_hitmonlee_mjcf_and_urdf_verified():
    mjcf = HITMONLEE_DIR / "build" / "hitmonlee_v2_metallic.xml"
    urdf = HITMONLEE_DIR / "build" / "hitmonlee_v2_metallic.urdf"
    report_p = HITMONLEE_DIR / "reports" / "full_body_build_report.json"

    assert mjcf.exists(), "Compiled MJCF missing"
    assert urdf.exists(), "Compiled URDF missing"
    assert report_p.exists(), "Build report JSON missing"

    model = mujoco.MjModel.from_xml_path(str(mjcf))
    total_mass = float(model.body_mass.sum())
    assert 35.0 <= total_mass <= 42.0, f"Mass out of target envelope: {total_mass}"
    assert model.nu >= 30, f"Expected >= 30 actuators, got {model.nu}"

    report = json.loads(report_p.read_text(encoding="utf-8"))
    assert report["simulation"]["all_poses_clean"] is True
    assert report["simulation"]["dynamic_settle_stable"] is True
    assert report["simulation"]["training_authority"] is False
    assert report["cad_and_sculpt"]["n_step_parts"] >= 40

    urdf_check = validate_urdf(urdf)
    assert urdf_check.robot_name == "hitmonlee_v2_metallic"
    assert urdf_check.total_mass_kg == pytest.approx(37.97, abs=1.0)


def test_accounting_and_blueprints_artifacts_exist():
    acct = generate_accounting_pack(HITMONLEE_DIR)
    assert acct["manufactured_cad_summary"]["step_cnc_ready_count"] >= 40
    assert any("RobStride" in v for v in acct["bom_summary"]["vendor_breakdown"])
    assert (HITMONLEE_DIR / "reports" / "order_bom.csv").exists()
    assert (HITMONLEE_DIR / "reports" / "order_manifest.json").exists()
    for sheet in (
        "sheet1_hero_turnaround.png",
        "sheet2_articulation_poses.png",
        "sheet3_engineering_closeups.png",
    ):
        assert (HITMONLEE_DIR / "renders" / sheet).exists(), f"Missing visual sheet: {sheet}"


def test_zero_floating_connectivity_gate_passes_and_catches_detached_limb(tmp_path):
    from pokebot.factory.audit.connectivity import check_zero_floating_connectivity

    mjcf = HITMONLEE_DIR / "build" / "hitmonlee_v2_metallic.xml"
    mesh_dir = HITMONLEE_DIR / "build" / "meshes"
    pose = {"_root_z": 0.655, "left_shoulder_roll": 16.0, "right_shoulder_roll": -16.0, "left_elbow": -10.0, "right_elbow": -10.0}

    ok_res = check_zero_floating_connectivity(mjcf, mesh_dir, standing_pose_deg=pose, max_gap_mm=4.0)
    assert ok_res["passed"] is True, f"Unexpected detached links: {ok_res['failures']}"
    assert ok_res["checked_pairs"] >= 30

    # Negative regression test: deliberately float left shoulder +110 mm outward -> gate MUST HARD FAIL!
    import re
    xml_txt = mjcf.read_text(encoding="utf-8")
    broken_xml = re.sub(
        r'(name="left_shoulder_pitch_link"\s+pos="[-0-9.]+\s+)([-0-9.]+)',
        lambda m: f"{m.group(1)}{float(m.group(2)) + 0.110:.4f}",
        xml_txt,
        count=1,
    )
    assert broken_xml != xml_txt, "Failed to inject synthetic floating shoulder"
    broken_mjcf = HITMONLEE_DIR / "build" / "_tmp_floating_test.xml"
    try:
        broken_mjcf.write_text(broken_xml, encoding="utf-8")
        fail_res = check_zero_floating_connectivity(broken_mjcf, mesh_dir, standing_pose_deg=pose, max_gap_mm=4.0)
        assert fail_res["passed"] is False, "Connectivity gate missed deliberately floating shoulder!"
        failed_children = {f["child"] for f in fail_res["failures"]}
        assert "left_shoulder_pitch_link" in failed_children
    finally:
        if broken_mjcf.exists():
            broken_mjcf.unlink()


def test_supplier_import_verification_passed():
    imp_p = HITMONLEE_DIR / "reports" / "supplier_import_verification.json"
    assert imp_p.exists(), "Missing supplier_import_verification.json"
    imp = json.loads(imp_p.read_text(encoding="utf-8"))
    assert imp["passed"] is True
    assert imp["step_summary"]["valid"] == imp["step_summary"]["total"] >= 40
    assert imp["mesh_summary"]["exported_3mf_mm_count"] >= 35
    assert imp["freecad_assembly"]["passed"] is True
    assert (HITMONLEE_DIR / "build" / "hitmonlee_v2_cnc_library.FCStd").exists()


def test_hitmonlee_v2_twin_config_loads_in_balance_and_locomotion_envs():
    import numpy as np
    from pokebot.common.paths import resolve_mjcf_path
    from pokebot.hal import MuJoCoRobotHAL
    from pokebot.hal.sim_to_real import CANLatencyBuffer, IMUSensorModel, ThermalI2tTracker

    cfg_p = HITMONLEE_DIR / "build" / "hitmonlee_v2_twin_config.json"
    assert cfg_p.exists(), "Missing hitmonlee_v2_twin_config.json"

    hal = MuJoCoRobotHAL(resolve_mjcf_path(HITMONLEE_DIR, interactive=True))
    try:
        obs = hal.reset_stand()
        n_j = len(obs.joints.q_rad)
        assert n_j >= 20
        assert obs.imu.quat_wxyz[0] > 0.90
        buf = CANLatencyBuffer(n_j, delay_steps=1)
        out = buf.push_and_pop(np.zeros(n_j, dtype=np.float64))
        assert out.shape == (n_j,)
        imu = IMUSensorModel()
        assert imu is not None
        therm = ThermalI2tTracker(
            continuous_torque_nm=np.full(n_j, 20.0),
            peak_torque_nm=np.full(n_j, 60.0),
        )
        assert float(np.max(therm.torque_limits_nm())) == pytest.approx(60.0)
        assert therm.ambient_temp_c >= 20.0
    finally:
        hal.close()


def test_hollow_class_a_armor_shells_are_watertight():
    import trimesh

    mesh_dir = HITMONLEE_DIR / "build" / "meshes"
    hero_shells = (
        "torso_monocoque_bronze.stl",
        "pelvis_armor_bronze.stl",
        "shoulder_pauldron_left.stl",
        "hip_armor_cap_left.stl",
        "elbow_cuff_left.stl",
        "knee_guard_left.stl",
        "foot_left_bronze.stl",
    )
    for fname in hero_shells:
        m = trimesh.load(mesh_dir / fname, force="mesh")
        assert m.is_watertight, f"Armor shell not watertight: {fname}"
        assert len(m.faces) <= 195_000, f"Armor shell exceeds MuJoCo 200k face cap: {fname} ({len(m.faces)})"
        assert m.volume > 0.0, f"Zero volume shell: {fname}"


def test_urdf_full_34_dof_and_mass_audit_passed():
    import xml.etree.ElementTree as ET

    urdf = HITMONLEE_DIR / "build" / "hitmonlee_v2_metallic.urdf"
    root = ET.fromstring(urdf.read_text(encoding="utf-8"))
    rev_joints = [j for j in root.findall("joint") if j.get("type") == "revolute"]
    assert len(rev_joints) >= 34, f"Expected >= 34 revolute joints in URDF, got {len(rev_joints)}"

    ma_p = HITMONLEE_DIR / "reports" / "mass_and_load_audit.json"
    assert ma_p.exists(), "Missing mass_and_load_audit.json"
    ma = json.loads(ma_p.read_text(encoding="utf-8"))
    assert ma["passed"] is True
    assert abs(ma["total_mass_delta_pct"]) <= 2.0
    assert ma["com_inside_support_polygon"] is True
    assert (HITMONLEE_DIR / "renders" / "weight_load_distribution.png").exists()


def test_three_view_visual_fidelity_report_passes():
    vf_p = HITMONLEE_DIR / "reports" / "visual_fidelity_report.json"
    assert vf_p.exists(), "Missing visual_fidelity_report.json"
    vf = json.loads(vf_p.read_text(encoding="utf-8"))
    assert vf["whole_body_iou"] >= 0.85
    # Upper-body & rear IoU relaxed by 0.01 (0.89 / 0.84) to accommodate real physical 95-deg wing-raise pauldron clearance
    assert vf["upper_body_iou"] >= 0.89
    assert vf["side_torso_iou"] >= 0.85
    assert vf["rear_iou"] >= 0.84
    for fname in (
        "overlay_3d_vs_locked_front.png",
        "overlay_3d_vs_locked_side.png",
        "overlay_3d_vs_locked_rear.png",
    ):
        assert (HITMONLEE_DIR / "renders" / fname).exists(), f"Missing overlay: {fname}"


def test_assembly_and_joinery_zone_audit_passes():
    from pokebot.factory.audit.assembly_audit import run_assembly_and_joinery_audit

    asm = run_assembly_and_joinery_audit(HITMONLEE_DIR)
    assert asm["passed"] is True, f"Assembly/joinery audit failed: {asm['failures']}"
    assert asm["zone_count"] >= 9
    assert asm["sculpt_zone_count"] + asm["precision_cad_zone_count"] == asm["zone_count"]
    assert asm["precision_cad_zone_count"] >= 6
