"""Tests for B3 Layer 2 Full Sense -> Stimulus -> Response Matrix & Priority Behavior Tree (CP3)."""

from __future__ import annotations

from pathlib import Path

from pokebot_hardware import MuJoCoRobotHAL
from pokebot_runtime.behavior_tree import BehaviorPriority, PendingCommand, PriorityBehaviorTree
from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.sensor_fusion import CarryState, SensorFusionEngine, SensorTimestamps, TeleopInput
from pokebot_runtime.world_io import MultiWaveClearance, TactileFingerSample

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"
EMB_XML = EMB_DIR / "build" / "hitmonlee_v2_metallic_interactive.xml"


def _make_stack():
    caps = CapabilityRegistry.load(EMB_DIR)
    hal = MuJoCoRobotHAL(EMB_XML)
    obs = hal.reset_stand()
    return caps, hal, obs, SensorFusionEngine(caps), PriorityBehaviorTree(caps)


def test_p0_estop_and_charger_preempt_everything() -> None:
    caps, hal, obs, fusion, bt = _make_stack()
    hal.trigger_estop("test")
    st = fusion.fuse(hal.read_observation(), MultiWaveClearance(), now_s=1.0)
    dec = bt.tick(st, user_cmd=PendingCommand("1", "wave"))
    assert dec.priority == BehaviorPriority.P0_ESTOP_WATCHDOG_CHARGER
    assert dec.mode == "ESTOP"

    hal.clear_estop()
    hal.set_bms_state(charger_connected=True)
    st_chg = fusion.fuse(hal.read_observation(), MultiWaveClearance(), now_s=1.1)
    dec_chg = bt.tick(st_chg, user_cmd=PendingCommand("2", "walk_omni"))
    assert dec_chg.mode == "CHARGING_INHIBIT"


def test_clear_glass_balcony_and_private_room_geofence() -> None:
    caps, hal, obs, fusion, bt = _make_stack()
    st_g = fusion.fuse(obs, MultiWaveClearance(lidar_front_m=3.2, mmwave_front_m=0.85, glass_tof_front_m=0.82), now_s=1.0)
    dec_g = bt.tick(st_g, user_cmd=PendingCommand("g1", "walk_omni", vx_mps=0.5))
    assert dec_g.mode == "GLASS_HALT"

    st_ok = fusion.fuse(obs, MultiWaveClearance(), now_s=1.1)
    dec_r = bt.tick(st_ok, user_cmd=PendingCommand("r1", "walk_omni", target_room="master_bedroom"))
    assert dec_r.mode == "REJECTED" and "private_geofence" in dec_r.tags


def test_carry_slip_boost_kick_lock_and_compliant_release() -> None:
    caps, hal, obs, fusion, bt = _make_stack()
    slip = TactileFingerSample("right_index", normal_force_n=3.5, shear_force_n=2.4, vibration_rms=0.1, surface_temp_c=20.0, compliance_mm_per_n=0.05)
    st = fusion.fuse(obs, MultiWaveClearance(), now_s=2.0, tactile_samples=(slip,), carry=CarryState(True, "mug", 0.4))
    dec = bt.tick(st, user_cmd=PendingCommand("k1", "hayyaa"))
    assert dec.mode == "REJECTED"
    assert dec.grip_boost_delta >= 0.15

    st_rel = fusion.fuse(obs, MultiWaveClearance(), now_s=2.5, carry=CarryState(True, "mug", 0.4, pull_release_detected=True))
    dec_rel = bt.tick(st_rel)
    assert dec_rel.selected_skill == "compliant_handoff_release"


def test_teleop_deadman_guest_auth_quiet_hours_and_sg_humidity() -> None:
    caps, hal, obs, fusion, bt = _make_stack()

    # Teleop dead-man held vs expired (>250 ms)
    st_t = fusion.fuse(obs, MultiWaveClearance(), now_s=3.0, teleop=TeleopInput(True, True, vx_mps=0.5, last_packet_s=2.9))
    assert bt.tick(st_t).mode == "TELEOP"
    st_t_exp = fusion.fuse(obs, MultiWaveClearance(), now_s=3.4, teleop=TeleopInput(True, True, vx_mps=0.5, last_packet_s=2.9))
    assert bt.tick(st_t_exp).mode == "DAMPED_STOP"

    # Guest allowed wave, denied hayyaa
    st_nom = fusion.fuse(obs, MultiWaveClearance(), now_s=4.0)
    assert bt.tick(st_nom, user_cmd=PendingCommand("g1", "wave", caller_role="guest")).mode == "EXECUTE_FULL"
    assert bt.tick(st_nom, user_cmd=PendingCommand("g2", "hayyaa", caller_role="guest")).mode == "REJECTED"

    # Quiet hours suppresses free will & lowers volume; SG humidity inhibits intake fans
    st_qh = fusion.fuse(obs, MultiWaveClearance(), now_s=5.0, local_time_hhmm="23:10", internal_rh_pct=90.0, ambient_temp_c=33.0)
    dec_qh = bt.tick(st_qh, free_will_cmd=PendingCommand("fw", "walk_omni", layer_origin="LAYER4_FREE_WILL"))
    assert dec_qh.mode == "STAND_IDLE"
    assert dec_qh.constraints.speaker_volume_scale <= 0.4
    assert dec_qh.constraints.intake_fans_enabled is False


def test_stale_imu_triggers_p0_damped_stop() -> None:
    caps, hal, obs, fusion, bt = _make_stack()
    st = fusion.fuse(
        obs,
        MultiWaveClearance(),
        now_s=10.0,
        timestamps=SensorTimestamps(imu_s=9.80, can_joints_s=10.0, lidar_s=10.0, mmwave_s=10.0, bms_s=10.0, uwb_s=10.0, camera_s=10.0),
    )
    dec = bt.tick(st, user_cmd=PendingCommand("s1", "wave"))
    assert dec.priority == BehaviorPriority.P0_ESTOP_WATCHDOG_CHARGER
    assert dec.mode == "DAMPED_STOP"
