"""Sprint S2 Tests: Real MJCF Dual-IMU & 8 Sole FSRs, 34-DOF Motor Map, Wire Codecs & Signed OTA."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import mujoco
import numpy as np
import pytest

from pokebot_hardware import (
    JointCommand,
    MuJoCoRobotHAL,
    ankle_joint_to_pushrods,
    build_jbd_basic_info_query,
    encode_jbd_basic_info_response,
    pack_dxl_sync_write_goal_pos,
    pack_robstride_mit,
    pack_stm32_heartbeat,
    parse_jbd_basic_info_response,
    pushrods_to_ankle_joint,
    STM32Heartbeat,
    unpack_robstride_feedback,
    unpack_stm32_heartbeat,
    verify_dxl_packet_crc,
)
from pokebot_os.ota_manager import SignedOTAManager

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"
EMB_XML = EMB_DIR / "build" / "hitmonlee_v2_metallic_interactive.xml"


def test_mujoco_hal_reads_real_dual_imu_and_8_sole_touch_sensors() -> None:
    hal = MuJoCoRobotHAL(EMB_XML)
    hal.reset_stand()
    # Step 15 frames so feet settle under gravity onto real MJCF touch sensors
    for _ in range(15):
        obs = hal.apply_command(JointCommand(target_q_rad=hal.neutral_q))
    # Real MJCF accelerometer reads ~9.81 m/s^2 gravity reaction (not hardcoded!)
    accel_mag = float(np.linalg.norm(obs.imu.accel_m_s2))
    assert 6.0 <= accel_mag <= 14.0, f"Unexpected real IMU accel magnitude: {accel_mag}"
    assert "backup_accel" in obs.extra and "backup_gyro" in obs.extra
    # All 8 sole touch sensors sum close to 38.955 kg * 9.81 = ~382 N!
    total_sole_n = sum(obs.left_sole_n) + sum(obs.right_sole_n)
    assert 200.0 <= total_sole_n <= 600.0, f"Expected real 8-sensor sole GRF ~382 N, got {total_sole_n}"


def test_motor_map_matches_all_34_mjcf_joints_1_to_1() -> None:
    mmap = json.loads((EMB_DIR / "spec" / "motor_map.json").read_text(encoding="utf-8"))
    assert mmap["total_actuators"] == 34 and len(mmap["joints"]) == 34
    m = mujoco.MjModel.from_xml_path(str(EMB_XML))
    mjcf_joints = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, int(m.actuator_trnid[i, 0])) for i in range(m.nu)]
    map_joints = [j["joint_name"] for j in mmap["joints"]]
    assert map_joints == mjcf_joints


def test_all_four_hardware_wire_codecs_roundtrip() -> None:
    # 1. Per-model RobStride 29-bit MIT CAN-FD + 2x2 Ankle Jacobian
    for model, tmax in (("RS-04", 120.0), ("RS-03", 60.0), ("RS-02", 17.0), ("RS-00", 14.0)):
        arb_id, payload = pack_robstride_mit(model, node_id=3, p_rad=0.45, v_rad_s=-1.2, kp=100.0, kd=2.0, tau_nm=tmax * 0.25)
        assert len(payload) == 8 and (arb_id & 0xFF) == 3
    fb_arb = (2 << 24) | (2 << 22) | (0 << 16) | (4 << 8) | 0xFD
    fb_data = struct.pack(">HHHH", 32768, 32768, 32768, 415)  # 0 rad, 0 rad/s, 0 Nm, 41.5 C
    fb = unpack_robstride_feedback("RS-04", fb_arb, fb_data)
    assert fb.node_id == 4 and abs(fb.temp_c - 41.5) < 0.2 and abs(fb.p_rad) < 0.01

    for side in ("left", "right"):
        m1, m2 = ankle_joint_to_pushrods(0.22, -0.14, side=side)
        p_rec, r_rec = pushrods_to_ankle_joint(m1, m2, side=side)
        assert abs(p_rec - 0.22) < 1e-6 and abs(r_rec - (-0.14)) < 1e-6

    # 2. Dynamixel Protocol 2.0 SyncWrite + CRC-16/IBM + byte stuffing
    pkt = pack_dxl_sync_write_goal_pos({1: 2048, 2: 1024, 6: 3500})
    assert verify_dxl_packet_crc(pkt) is True
    bad_pkt = pkt[:-1] + bytes([pkt[-1] ^ 0xFF])
    assert verify_dxl_packet_crc(bad_pkt) is False

    # 3. JBD 200A 13S BMS UART query & response checksum validation
    assert build_jbd_basic_info_query() == bytes([0xDD, 0xA5, 0x03, 0x00, 0xFF, 0xFD, 0x77])
    resp = encode_jbd_basic_info_response(pack_voltage_v=52.4, pack_current_a=-12.5, soc_pct=84, protection_flags=0x0001)
    parsed = parse_jbd_basic_info_response(resp)
    assert parsed.pack_voltage_v == 52.4 and parsed.pack_current_a == -12.5 and parsed.soc_pct == 84.0
    assert parsed.ovp_fault is True and len(parsed.ntc_temps_c) == 4

    # 4. STM32G4 16-byte 50 ms Watchdog Heartbeat + CRC-16/CCITT
    hb = STM32Heartbeat(seq=42, flags=0x0005, monotonic_ms=123456, l0_health=1, fan_pwm=180)
    raw_hb = pack_stm32_heartbeat(hb)
    assert len(raw_hb) == 16 and unpack_stm32_heartbeat(raw_hb) == hb
    with pytest.raises(ValueError, match="CRC"):
        unpack_stm32_heartbeat(raw_hb[:5] + bytes([raw_hb[5] ^ 0x01]) + raw_hb[6:])


def test_signed_ota_tamper_rejection_and_post_failure_rollback(tmp_path: Path) -> None:
    mgr = SignedOTAManager(tmp_path / "ota", signing_secret=b"hitmonlee-106-release-key")
    tar_p, man_p = mgr.create_signed_bundle(
        version="v2.1.0",
        robot_id="hitmonlee_v2",
        payload_files={"capabilities.json": b'{"ok": true}', "policy.bin": b"weights-v21"},
        out_dir=tmp_path / "bundles",
    )

    # Good POST -> activates and updates LKG
    st_ok = mgr.stage_and_activate(tar_p, man_p, post_check_fn=lambda _d: True)
    assert st_ok.active_version == "v2.1.0" and st_ok.rolled_back is False

    # Bad POST on v2.2.0 -> atomically rolls back to v2.1.0!
    tar2, man2 = mgr.create_signed_bundle(
        version="v2.2.0-bad",
        robot_id="hitmonlee_v2",
        payload_files={"capabilities.json": b'{"broken": true}'},
        out_dir=tmp_path / "bundles",
    )
    st_rb = mgr.stage_and_activate(tar2, man2, post_check_fn=lambda _d: False)
    assert st_rb.rolled_back is True and st_rb.active_version == "v2.1.0"

    # Tampered archive MUST be rejected by SHA-256 check!
    tar2.write_bytes(tar2.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="SHA-256"):
        mgr.stage_and_activate(tar2, man2, post_check_fn=lambda _d: True)
