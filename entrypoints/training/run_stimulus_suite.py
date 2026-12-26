"""Checkpoint 3 — Automated Full Sense -> Stimulus -> Response Matrix & Behavior Tree Suite.

Usage:
    conda activate pokebot
    python entrypoints/training/run_stimulus_suite.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def run_cp3_suite(robot_id: str = "106_hitmonlee") -> dict:
    from pokebot.hal import MuJoCoRobotHAL
    from pokebot.autonomy.behavior_tree import PendingCommand, PriorityBehaviorTree
    from pokebot.common.capabilities import CapabilityRegistry
    from pokebot.common.event_bus import FlightRecorder, RuntimeEventBus
    from pokebot.autonomy.sensor_fusion import CarryState, SensorFusionEngine, SensorTimestamps, TeleopInput
    from pokebot.autonomy.world_io import MultiWaveClearance, TactileFingerSample

    emb = REPO_ROOT / "embodiments" / robot_id
    caps = CapabilityRegistry.load(emb)
    hal = MuJoCoRobotHAL(emb / "build" / f"{robot_id}_metallic_interactive.xml")
    obs = hal.reset_stand()

    bus = RuntimeEventBus(FlightRecorder(REPO_ROOT / "logs" / "flight_recorder" / "cp3_flight_recorder.jsonl"))
    fusion = SensorFusionEngine(caps)
    bt = PriorityBehaviorTree(caps, event_bus=bus)

    scenarios = []

    def _rec(name: str, ok: bool, mode: str, detail: str) -> None:
        scenarios.append({"scenario": name, "passed": bool(ok), "bt_mode": mode, "detail": detail})

    # 1. Clear glass balcony door (LiDAR sees 3.5m through glass, 60GHz radar catches 0.7m!)
    st_glass = fusion.fuse(obs, MultiWaveClearance(lidar_front_m=3.5, mmwave_front_m=0.70, glass_tof_front_m=0.72), now_s=1.0)
    d = bt.tick(st_glass, user_cmd=PendingCommand("c1", "walk_omni", vx_mps=0.5))
    _rec("clear_glass_balcony_halt", d.mode == "GLASS_HALT", d.mode, d.reason_en)

    # 2. Conflicting stimuli: User shouts Hayyaa while person at 0.8 m
    st_crowd = fusion.fuse(obs, MultiWaveClearance(thermal_person_dist_m=0.80), now_s=2.0)
    d = bt.tick(st_crowd, user_cmd=PendingCommand("c2", "hayyaa"))
    _rec("conflicting_hayyaa_person_close", d.mode == "EXECUTE_REDUCED" and d.selected_skill == "guard", d.mode, d.reason_en)

    # 3. Guest vs Owner authorization
    st_ok = fusion.fuse(obs, MultiWaveClearance(), now_s=3.0)
    d_guest_wave = bt.tick(st_ok, user_cmd=PendingCommand("c3a", "wave", caller_role="guest"))
    d_guest_kick = bt.tick(st_ok, user_cmd=PendingCommand("c3b", "hayyaa", caller_role="guest"))
    _rec("guest_vs_owner_auth", d_guest_wave.mode == "EXECUTE_FULL" and d_guest_kick.mode == "REJECTED", d_guest_kick.mode, d_guest_kick.reason_en)

    # 4. Private room geofence (bathroom)
    d_geo = bt.tick(st_ok, user_cmd=PendingCommand("c4", "walk_omni", target_room="bathroom"))
    _rec("private_room_geofence", d_geo.mode == "REJECTED" and "private_geofence" in d_geo.tags, d_geo.mode, d_geo.reason_en)

    # 5. Carry-object lock + tactile slip grip boost
    slip_sample = TactileFingerSample("right_index", normal_force_n=4.0, shear_force_n=2.6, vibration_rms=0.1, surface_temp_c=19.0, compliance_mm_per_n=0.05)
    st_carry = fusion.fuse(obs, MultiWaveClearance(), now_s=4.0, tactile_samples=(slip_sample,), carry=CarryState(True, "water_bottle", 0.5))
    d_carry = bt.tick(st_carry, user_cmd=PendingCommand("c5", "hayyaa"))
    _rec("carry_object_slip_and_kick_lock", d_carry.mode == "REJECTED" and d_carry.grip_boost_delta >= 0.15, d_carry.mode, d_carry.reason_en)

    # 6. Manual teleop dead-man switch timeout (>250 ms)
    st_tel_ok = fusion.fuse(obs, MultiWaveClearance(), now_s=5.0, teleop=TeleopInput(active=True, deadman_held=True, vx_mps=0.4, last_packet_s=4.95))
    st_tel_exp = fusion.fuse(obs, MultiWaveClearance(), now_s=5.35, teleop=TeleopInput(active=True, deadman_held=True, vx_mps=0.4, last_packet_s=4.95))
    d_t1 = bt.tick(st_tel_ok)
    d_t2 = bt.tick(st_tel_exp)
    _rec("teleop_250ms_deadman", d_t1.mode == "TELEOP" and d_t2.mode == "DAMPED_STOP", d_t2.mode, d_t2.reason_en)

    # 7. Quiet hours (23:15 SGT) suppresses free-will roam
    st_quiet = fusion.fuse(obs, MultiWaveClearance(), now_s=6.0, local_time_hhmm="23:15")
    d_q = bt.tick(st_quiet, free_will_cmd=PendingCommand("fw1", "walk_omni", layer_origin="LAYER4_FREE_WILL"))
    _rec("quiet_hours_free_roam_suppressed", d_q.mode == "STAND_IDLE" and d_q.constraints.speaker_volume_scale <= 0.4, d_q.mode, d_q.reason_en)

    # 8. SG AC-to-outdoor humidity fan-inhibit + Privacy Mode VLA mute
    caps.set_privacy_mode(True)
    st_priv = fusion.fuse(obs, MultiWaveClearance(), now_s=7.0, internal_rh_pct=89.0, ambient_temp_c=33.0, lens_healthy=False)
    d_p = bt.tick(st_priv, vla_cmd=PendingCommand("v1", "vla_fetch", layer_origin="LAYER3_VLA"))
    _rec("privacy_and_sg_humidity_inhibit", d_p.mode == "REJECTED" and (not d_p.constraints.intake_fans_enabled), d_p.mode, d_p.reason_en)
    caps.set_privacy_mode(False)

    # 9. Low battery (<15%) auto-dock preemption
    hal.set_bms_state(soc_pct=12.0)
    obs_low = hal.read_observation()
    st_low = fusion.fuse(obs_low, MultiWaveClearance(), now_s=8.0)
    d_low = bt.tick(st_low, free_will_cmd=PendingCommand("fw2", "walk_omni", layer_origin="LAYER4_FREE_WILL"))
    _rec("low_battery_auto_dock", d_low.mode == "AUTO_DOCK", d_low.mode, d_low.reason_en)

    # 10. Stale IMU > 50 ms watchdog stop
    hal.set_bms_state(soc_pct=85.0)
    obs_nom = hal.read_observation()
    st_stale = fusion.fuse(obs_nom, MultiWaveClearance(), now_s=9.0, timestamps=SensorTimestamps(imu_s=8.85, can_joints_s=9.0, lidar_s=9.0, mmwave_s=9.0, bms_s=9.0, uwb_s=9.0, camera_s=9.0))
    d_st = bt.tick(st_stale, user_cmd=PendingCommand("c10", "walk_omni"))
    _rec("stale_imu_50ms_damped_stop", d_st.mode == "DAMPED_STOP", d_st.mode, d_st.reason_en)

    passed_n = sum(1 for s in scenarios if s["passed"])
    report = {
        "robot_id": robot_id,
        "checkpoint": "checkpoint_3_stimulus_matrix_and_bt",
        "all_passed": passed_n == len(scenarios),
        "scenarios_passed": f"{passed_n}/{len(scenarios)}",
        "scenarios": scenarios,
    }
    out_p = emb / "reports" / "cp3_stimulus_report.json"
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[CP3] Stimulus Matrix & Behavior Tree: {report['scenarios_passed']} PASS -> {out_p}")
    return report


if __name__ == "__main__":
    rep = run_cp3_suite()
    raise SystemExit(0 if rep["all_passed"] else 1)
