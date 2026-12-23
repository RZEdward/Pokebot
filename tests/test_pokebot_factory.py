"""End-to-end automated verification tests for the Pokebot 151-Robot Production Factory."""

from __future__ import annotations

import json
from pathlib import Path

import mujoco
import pytest

from pokebot_factory.accounting import classify_part, generate_accounting_pack
from pokebot_factory.cad_library import (
    ROBSTRIDE_CATALOG,
    make_active_3finger_hand_parts,
    make_cnc_box_spine,
    make_robstride_drum,
)
from pokebot_factory.schema import load_embodiment
from robot_twin.isaac_export import validate_urdf

ROOT = Path(__file__).resolve().parents[1]
HITMONLEE_DIR = ROOT / "embodiments" / "hitmonlee_v2"


def test_load_hitmonlee_v2_embodiment_schema():
    spec = load_embodiment(HITMONLEE_DIR)
    assert spec.robot_id == "hitmonlee_v2"
    assert spec.height_m == pytest.approx(1.35, abs=0.01)
    assert spec.kinematics["total_active_dof"] == 30


def test_cad_library_generates_valid_solids():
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
    assert classify_part("rs04_drum_y")[0] == "6061-T6"
    assert classify_part("thigh_bellows")[0] == "TPU_90A_SLS"
    assert classify_part("torso_monocoque_bronze")[0] == "PA12_MJF"
    assert classify_part("visor_gloss_black")[0] == "PC_GLOSS"


def test_compiled_hitmonlee_v2_mjcf_and_urdf_verified():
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
    assert (HITMONLEE_DIR / "reports" / "order_bom.csv").exists()
    assert (HITMONLEE_DIR / "reports" / "order_manifest.json").exists()
    for sheet in (
        "sheet1_hero_turnaround.png",
        "sheet2_articulation_poses.png",
        "sheet3_engineering_closeups.png",
    ):
        assert (HITMONLEE_DIR / "renders" / sheet).exists(), f"Missing visual sheet: {sheet}"
