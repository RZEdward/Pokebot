"""Adversarial Regression Suite Covering Every Challenger Panel P0/P1 Finding."""

from __future__ import annotations

import json
import math
import tarfile
import time
from pathlib import Path

import mujoco
import numpy as np
import pytest

from pokebot.cognition import PersistentMemoryStore, VLMBrainRouter
from pokebot.hal import (
    ControlMode,
    JointCommand,
    MuJoCoRobotHAL,
    PowerBMSState,
    STM32StatusRX,
    ankle_joint_to_pushrods,
    ankle_torque_to_pushrod_torques,
    create_hal,
    pack_dxl_sync_read_present_pos,
    pack_stm32_status,
    parse_jbd_basic_info_response,
    pushrod_torques_to_ankle_torque,
    pushrods_to_ankle_joint,
    unpack_robstride_feedback,
    unpack_stm32_status,
    verify_dxl_packet_crc,
)
from pokebot.os.ota_manager import SignedOTAManager
from pokebot.os.scheduler import MultiRateOSRunner
from pokebot.hri.audio_pipeline import AudioInputEvent, AudioInteractionFSM, MockTTSAdapter
from pokebot.autonomy.behavior_tree import PendingCommand, PriorityBehaviorTree
from pokebot.common.capabilities import CapabilityRegistry
from pokebot.control.onnx_policy import ONNXPolicyRunner, build_onboard_policy_obs, export_sb3_ppo_to_onnx
from pokebot.autonomy.sensor_fusion import CarryState, SensorFusionEngine
from pokebot.control.state_estimator import ContactSwitchedStateEstimator
from pokebot.autonomy.world_io import MultiWaveClearance
from pokebot.interfaces.companion_web import CompanionAppState, CompanionWebServer

REPO_ROOT = Path(__file__).resolve().parents[2]
EMB_DIR = REPO_ROOT / "embodiments" / "106_hitmonlee"
EMB_XML = EMB_DIR / "build" / "hitmonlee_v2_metallic_interactive.xml"


def test_adversarial_safety_priority_thermal_and_batt_beat_fall_getup() -> None:
    """Simultaneous fell + 105 C overheat + 3% battery MUST command P0 DAMPED_STOP, never FALL_GETUP!"""
    caps = CapabilityRegistry.load(EMB_DIR)
    hal = MuJoCoRobotHAL(EMB_XML)
    obs = hal.reset_stand()
    hal.set_bms_state(soc_pct=3.0, pack_voltage_v=40.5)
    hal.injected_peak_temp_override_c = 105.0
    hal.data.qpos[2] = 0.25  # Fallen
    mujoco.mj_forward(hal.model, hal.data)
    fusion = SensorFusionEngine(caps)
    bt = PriorityBehaviorTree(caps)
    st = fusion.fuse(hal.read_observation(), MultiWaveClearance(), now_s=1.0)
    dec = bt.tick(st, user_cmd=PendingCommand("adv1", "hayyaa"))
    assert dec.mode == "DAMPED_STOP", f"Expected P0 DAMPED_STOP over FALL_GETUP, got {dec.mode}"
    hal.close()


def test_adversarial_low_batt_carry_handoff_still_releases() -> None:
    """At 11% battery while carrying an object, owner pulling the object MUST still get compliant release!"""
    caps = CapabilityRegistry.load(EMB_DIR)
    hal = MuJoCoRobotHAL(EMB_XML)
    obs = hal.reset_stand()
    hal.set_bms_state(soc_pct=11.0)
    fusion = SensorFusionEngine(caps)
    bt = PriorityBehaviorTree(caps)
    st = fusion.fuse(
        hal.read_observation(),
        MultiWaveClearance(),
        now_s=1.0,
        carry=CarryState(True, "water_bottle", 0.5, pull_release_detected=True),
    )
    dec = bt.tick(st)
    assert dec.selected_skill == "compliant_handoff_release"
    hal.close()


def test_adversarial_vla_and_freewill_geofence_and_capability_blocking() -> None:
    """VLA and Free-Will commands MUST be rejected for private rooms AND when capabilities are false."""
    caps = CapabilityRegistry.load(EMB_DIR)
    hal = MuJoCoRobotHAL(EMB_XML)
    obs = hal.reset_stand()
    fusion = SensorFusionEngine(caps)
    bt = PriorityBehaviorTree(caps)
    st = fusion.fuse(obs, MultiWaveClearance(), now_s=1.0)
    d_vla_geo = bt.tick(st, vla_cmd=PendingCommand("v1", "vla_fetch", layer_origin="LAYER3_VLA", target_room="master_bedroom"))
    d_fw_geo = bt.tick(st, free_will_cmd=PendingCommand("f1", "walk_omni", layer_origin="LAYER4_FREE_WILL", target_room="bathroom"))
    d_vla_dis = bt.tick(st, vla_cmd=PendingCommand("v2", "vla_fetch", layer_origin="LAYER3_VLA"))
    assert d_vla_geo.mode == "REJECTED" and d_fw_geo.mode == "REJECTED" and d_vla_dis.mode == "REJECTED"
    hal.close()


def test_adversarial_camera_guest_403_cookie_csrf_and_xss_free_html(tmp_path: Path) -> None:
    state = CompanionAppState(EMB_DIR, memory_db=tmp_path / "sec.sqlite", owner_pin="106106", audit_log_path=tmp_path / "a.jsonl")
    srv = CompanionWebServer(state, port=0)
    try:
        # Guest camera MUST be 403!
        c_cam_g, _, _ = srv.dispatch_http("GET", "/api/camera/cam_eye_left.jpg")
        assert c_cam_g == 403

        # HTML must NOT expose hardcoded PIN or raw `innerHTML` chat injection or `window._tok`
        _, _, html_bytes = srv.dispatch_http("GET", "/")
        html_txt = html_bytes.decode("utf-8")
        assert "106106" not in html_txt
        assert "window._tok" not in html_txt
        assert "log.innerHTML" not in html_txt

        # Cookie CSRF rejected on cross-site Origin; cookie logout revokes token!
        _, _, b_log = srv.dispatch_http("POST", "/api/auth/login", {"pin": "106106"})
        tok = json.loads(b_log)["token"]
        c_csrf, _, _ = srv.dispatch_http(
            "POST", "/api/estop", {"active": False},
            headers={"Cookie": f"pokebot_session={tok}", "Origin": "https://evil.example.com"},
        )
        assert c_csrf == 403
        srv.dispatch_http("POST", "/api/auth/logout", headers={"Cookie": f"pokebot_session={tok}"})
        c_after_logout, _, _ = srv.dispatch_http("GET", "/api/camera/cam_eye_left.jpg", headers={"Cookie": f"pokebot_session={tok}"})
        assert c_after_logout == 403
    finally:
        state.close()


def test_adversarial_ota_rejects_symlinks_extra_files_and_post_exception_rollback(tmp_path: Path) -> None:
    mgr = SignedOTAManager(tmp_path / "ota", signing_secret=b"sec", expected_robot_id="106_hitmonlee")
    t1, m1 = mgr.create_signed_bundle(version="v1.0.0", robot_id="106_hitmonlee", payload_files={"ok.txt": b"1"}, out_dir=tmp_path / "b")
    st1 = mgr.stage_and_activate(t1, m1, post_check_fn=lambda _d: True)
    assert st1.active_version == "v1.0.0"

    # POST exception MUST roll back cleanly without leaving v1.1.0 active!
    t2, m2 = mgr.create_signed_bundle(version="v1.1.0", robot_id="106_hitmonlee", payload_files={"ok.txt": b"2"}, out_dir=tmp_path / "b")
    def _boom(_d: Path) -> bool:
        raise RuntimeError("POST crashed")
    st2 = mgr.stage_and_activate(t2, m2, post_check_fn=_boom)
    assert st2.rolled_back is True and st2.active_version == "v1.0.0"

    # Wrong robot_id MUST be rejected!
    t_wrong, m_wrong = mgr.create_signed_bundle(version="v1.2.0", robot_id="bulbasaur_v1", payload_files={"ok.txt": b"3"}, out_dir=tmp_path / "b")
    with pytest.raises(PermissionError, match="robot_id"):
        mgr.stage_and_activate(t_wrong, m_wrong, post_check_fn=lambda _d: True)

    # Symlink entry inside a signed tarball MUST be rejected!
    sym_tar = tmp_path / "b" / "sym.tar.gz"
    with tarfile.open(sym_tar, "w:gz") as tf:
        ti = tarfile.TarInfo("evil_link")
        ti.type = tarfile.SYMTYPE
        ti.linkname = "/etc/passwd"
        tf.addfile(ti)
    import hashlib, hmac
    from pokebot.os.ota_manager import _canonical_manifest_bytes, _sha256_file
    man = {"version": "v1.3.0", "robot_id": "106_hitmonlee", "bundle_file": sym_tar.name, "bundle_sha256": _sha256_file(sym_tar), "files_sha256": {}}
    man["signature_hmac_sha256"] = hmac.new(b"sec", _canonical_manifest_bytes(man), hashlib.sha256).hexdigest()
    sym_man = tmp_path / "b" / "sym.manifest.json"
    sym_man.write_text(json.dumps(man), encoding="utf-8")
    with pytest.raises(PermissionError, match="Disallowed link"):
        mgr.stage_and_activate(sym_tar, sym_man, post_check_fn=lambda _d: True)


def test_adversarial_l2_thread_crash_forces_l0_cmd_stale_and_emergency_stop() -> None:
    """If L2 crashes, L1 MUST stop publishing fresh commands and L0 MUST detect cmd_stale + fire emergency stop."""
    estops: list[str] = []
    stale_seen = []

    def _l0(cmd_env, is_stale):
        if is_stale:
            stale_seen.append(True)
        return True

    def _l2_crash(_obs):
        raise RuntimeError("Simulated L2 crash")

    runner = MultiRateOSRunner(
        l0_step_fn=_l0,
        l1_step_fn=lambda o, b: 1,
        l2_step_fn=_l2_crash,
        l0_emergency_stop_fn=lambda reason: estops.append(reason),
        l0_hz=200.0,
        l1_hz=50.0,
        l2_hz=20.0,
        cmd_max_age_ms=40.0,
        bt_max_age_ms=80.0,
    )
    runner.start()
    time.sleep(0.25)
    stats = runner.stop()
    assert stats.fault_reason is not None and "L2 fault" in stats.fault_reason
    assert len(estops) >= 1 and len(stale_seen) >= 1


def test_adversarial_ankle_virtual_work_and_wire_codecs_and_robstride_hal() -> None:
    """Verify virtual work `tau_v^T dq_v == tau_m^T dq_m` to machine precision + RobStrideCANHAL supervisor gate."""
    for side in ("left", "right"):
        dq_v = np.array([0.22, -0.14])
        tau_v = np.array([108.0, 72.0])
        dq_m = np.array(ankle_joint_to_pushrods(dq_v[0], dq_v[1], side=side))
        tau_m = np.array(ankle_torque_to_pushrod_torques(tau_v[0], tau_v[1], side=side))
        # Exact virtual work conservation!
        assert abs(float(tau_v @ dq_v) - float(tau_m @ dq_m)) < 1e-9
        assert abs(pushrods_to_ankle_joint(dq_m[0], dq_m[1], side=side)[0] - 0.22) < 1e-9
        assert abs(pushrod_torques_to_ankle_torque(60.0, 60.0, side=side)[0] - 108.0) < 1e-9

    # Reject wrong comm_type in RobStride RX
    with pytest.raises(ValueError, match="comm_type"):
        unpack_robstride_feedback("RS-04", (1 << 24) | 1, bytes(8))

    # DXL SyncRead + STM32 Status RX roundtrip + JBD truncated reject
    sr_pkt = pack_dxl_sync_read_present_pos([1, 2, 3, 4, 5, 6])
    assert verify_dxl_packet_crc(sr_pkt) is True
    st_rx = STM32StatusRX(9, False, True, False, False, False, 24.5, 82.0)
    assert unpack_stm32_status(pack_stm32_status(st_rx)) == st_rx
    with pytest.raises(ValueError):
        parse_jbd_basic_info_response(b"\xdd\x03\x00\x14" + bytes(20) + b"\x00\x00\x77")

    # RobStrideCANHAL via create_hal() enforces E-stop (incl. DXL Torque Enable=0 addr 64!), sign=-1 tau_ff & symmetric ankle gains
    can_hal = create_hal(EMB_DIR, hal_backend="robstride_can", hardware_enabled=True)
    can_hal.set_bms_state(precharge_ready=True, watchdog_ok=True, estop_active=False)
    ff = np.zeros(len(can_hal.joint_names), dtype=np.float64)
    rhr_i = can_hal.joint_names.index("right_hip_roll")
    ff[rhr_i] = 10.0
    can_hal.apply_command(JointCommand(mode=ControlMode.POSITION_PD, target_q_rad=can_hal.neutral_q, feedforward_tau_nm=ff))
    assert len(can_hal.last_tx_frames) == 4 and len(can_hal.last_dxl_packets) == 2
    assert can_hal._last_tau[rhr_i] == -10.0, "sign=-1 joint must invert feedforward torque!"
    can_hal.trigger_estop("bench_test")
    can_hal.apply_command(JointCommand(mode=ControlMode.POSITION_PD, target_q_rad=can_hal.neutral_q))
    assert can_hal.last_safety_action is not None and can_hal.last_safety_action.forced_mode == ControlMode.ZERO_TORQUE
    # Verify Dynamixel E-stop packets write addr=64 (Torque Enable = 0), NEVER addr=116 (Goal Position)!
    for pkt in can_hal.last_dxl_packets.values():
        assert verify_dxl_packet_crc(pkt)
        assert pkt[8] == 64 and pkt[9] == 0, "E-stop MUST disable Dynamixel hand torque (addr=64), not send Goal Position!"


def test_adversarial_onboard_policy_obs_exact_62dim_parity_and_l4_scheduler_isolation() -> None:
    """Verify build_onboard_policy_obs() matches HitmonleeWalkEnv._obs() 1:1 AND L4 crash never halts L0/L1."""
    from pokebot.sim.training.motion_suite import HitmonleeWalkEnv
    from pokebot.control.state_estimator import StateEstimate

    env = HitmonleeWalkEnv(EMB_XML, cmd_vx=0.45, cmd_yaw=0.12, randomize=False)
    env_obs, _ = env.reset(seed=0)
    hal = MuJoCoRobotHAL(EMB_XML)
    hal.reset_stand()
    obs = hal.read_observation()
    R9 = np.empty(9)
    mujoco.mju_quat2Mat(R9, env.data.qpos[3:7])
    vb = tuple(float(x) for x in (R9.reshape(3, 3).T @ env.data.qvel[0:3]))
    gt_est = StateEstimate(
        quat_wxyz=tuple(float(x) for x in env.data.qpos[3:7]),  # type: ignore[arg-type]
        roll_rad=0.0, pitch_rad=0.0, yaw_rad=0.0, upright_cos=1.0,
        root_z_m=float(env.data.qpos[2]), vel_world_mps=(0.0, 0.0, 0.0), vel_body_mps=vb,  # type: ignore[arg-type]
        left_stance=True, right_stance=True, slip_residual_mps=0.0,
        wet_floor_slip_detected=False, dual_imu_disagreement_deg=0.0,
    )
    onboard_obs = build_onboard_policy_obs(
        obs, gt_est, neutral_q=hal.neutral_q, prev_action=np.zeros(16), cmd_vx=0.45, cmd_yaw=0.12, phase_rad=0.0
    )
    assert float(np.max(np.abs(env_obs - onboard_obs))) < 1e-4, "build_onboard_policy_obs drifted from HitmonleeWalkEnv._obs()!"
    hal.close()

    # L4 crash MUST be isolated into l4_fault_reason and NEVER set critical fault_reason or stall L1/L0!
    l1_ticks = []
    def _l4_boom(_o, _b):
        raise RuntimeError("L4 cloud timeout")
    runner = MultiRateOSRunner(
        l0_step_fn=lambda c, st: True,
        l1_step_fn=lambda o, b: (l1_ticks.append(1) or 1),
        l2_step_fn=lambda o: "OK",
        l4_step_fn=_l4_boom,
        l0_hz=200.0, l1_hz=50.0, l2_hz=20.0, l4_hz=10.0,
    )
    runner.start()
    time.sleep(0.25)
    st_r = runner.stop()
    assert st_r.fault_reason is None and runner.l4_fault_reason is not None and len(l1_ticks) >= 5


def test_adversarial_logout_dos_immunity_and_guest_locomotion_blocked(tmp_path: Path) -> None:
    """Bogus logouts must NOT wipe revoked tokens; guests must get 403 on obstacle_follow/wrist_inspect/teleop_walk."""
    state = CompanionAppState(EMB_DIR, memory_db=tmp_path / "dos.sqlite", owner_pin="106106", audit_log_path=tmp_path / "a.jsonl", local_time_hhmm="14:00")
    srv = CompanionWebServer(state, port=0)
    try:
        _, _, b_log = srv.dispatch_http("POST", "/api/auth/login", {"pin": "106106"})
        tok = json.loads(b_log)["token"]
        hdrs = {"Authorization": f"Bearer {tok}"}
        srv.dispatch_http("POST", "/api/auth/logout", headers=hdrs)
        # Attempt bogus-token wipe DoS
        for i in range(50):
            assert state.auth.logout(f"owner:9999999999:fake{i}:deadbeef") is False
        # Original revoked token MUST STILL be rejected!
        c_cam, _, _ = srv.dispatch_http("GET", "/api/camera/cam_eye_left.jpg", headers=hdrs)
        assert c_cam == 403
        # Guests MUST get 403 on locomotion & wrist inspection skills!
        for skill in ("obstacle_follow", "street_follow", "wrist_inspect", "vla_grasp"):
            c_act, _, _ = srv.dispatch_http("POST", "/api/action", {"skill": skill})
            assert c_act == 403, f"Guest was not blocked on protected skill '{skill}' (got {c_act})"
    finally:
        state.close()


def test_adversarial_dynamic_walk_estimator_tilt_and_zero_dry_false_slips_and_onboard_onnx() -> None:
    """Run real 160-step dynamic ONNX walk using ONLY onboard sensors + StateEstimate: tilt RMSE <= 1.5 deg, 0 dry false slips!"""
    walk_onnx = EMB_DIR / "policies" / "walk_omni" / "policy_folded.onnx"
    export_sb3_ppo_to_onnx(EMB_DIR / "policies" / "walk_omni" / "policy.zip", EMB_DIR / "policies" / "walk_omni" / "vecnorm.pkl", walk_onnx)
    runner = ONNXPolicyRunner(walk_onnx)

    hal = MuJoCoRobotHAL(EMB_XML)
    obs = hal.reset_stand()
    est = ContactSwitchedStateEstimator()
    prev_act = np.zeros(16, dtype=np.float64)
    jmap = {n: i for i, n in enumerate(hal.joint_names)}
    from pokebot.control.onnx_policy import WALK_ACTIVE_JOINTS

    act_ids = [jmap[n] for n in WALK_ACTIVE_JOINTS]
    tilt_errs = []
    dry_slips = 0
    for step in range(160):
        se = est.update(
            dt_s=hal.control_dt_s,
            gyro_rad_s=obs.imu.gyro_rad_s,
            accel_m_s2=obs.imu.accel_m_s2,
            joint_names=obs.joints.names,
            q_rad=obs.joints.q_rad,
            qd_rad_s=obs.joints.qd_rad_s,
            left_sole_n=obs.left_sole_n,
            right_sole_n=obs.right_sole_n,
            dual_imu_disagreement_override_deg=obs.imu.dual_imu_disagreement_deg,
        )
        if se.wet_floor_slip_detected:
            dry_slips += 1
        R9 = np.empty(9)
        mujoco.mju_quat2Mat(R9, hal.data.qpos[3:7])
        gt_tilt = math.degrees(math.acos(float(np.clip(R9.reshape(3, 3)[2, 2], -1.0, 1.0))))
        est_tilt = math.degrees(math.acos(float(np.clip(se.upright_cos, -1.0, 1.0))))
        tilt_errs.append(est_tilt - gt_tilt)

        raw_obs = build_onboard_policy_obs(
            obs, se, neutral_q=hal.neutral_q, prev_action=prev_act, cmd_vx=0.45, cmd_yaw=0.0,
            phase_rad=2.0 * math.pi * 1.15 * (step * hal.control_dt_s),
        )
        act = runner.predict(raw_obs)
        assert float(np.max(np.abs(act))) <= 1.0 + 1e-6, "Graph-level ONNX output Clip(-1, 1) failed!"
        prev_act = act.astype(np.float64)
        q_tgt = hal.neutral_q.copy()
        for k, idx_j in enumerate(act_ids):
            q_tgt[idx_j] += 0.25 * float(act[k])
        obs = hal.apply_command(JointCommand(target_q_rad=q_tgt))

    tilt_rmse = float(np.sqrt(np.mean(np.square(tilt_errs))))
    assert tilt_rmse <= 1.5, f"Dynamic walk tilt RMSE violated 1.5 deg gate: {tilt_rmse:.3f} deg"
    assert dry_slips == 0, f"False dry-floor wet slip triggers during dynamic walk: {dry_slips}/160"
    hal.close()


def test_adversarial_mandarin_memory_and_water_bottle_recall(tmp_path: Path) -> None:
    mem = PersistentMemoryStore(tmp_path / "zh.sqlite")
    mem.remember_object_location("water_bottle", "study_desk")
    mem.add_episodic_memory("preference", "罗斯喜欢早上喝热咖啡")
    hits = mem.recall_episodic("早上喝咖啡", top_k=2)
    assert len(hits) >= 1 and "热咖啡" in hits[0].content
    caps = CapabilityRegistry.load(EMB_DIR)
    brain = VLMBrainRouter(caps, memory=mem)
    rep = brain.respond("Where is my water bottle?")
    assert "study_desk" in rep.reply.en
    mem.close()
