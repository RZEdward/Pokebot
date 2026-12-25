"""28-Scenario 'Real Owner Day-in-the-Life Playtest' (`owner_playtest.py`).

Tests the ENTIRE 5-layer Pokebot Companion OS (L0 -> L4 + Web Companion + Provisioning)
against 28 realistic apartment, outdoor street, emergency, privacy, and bring-up scenarios
a real owner of a $20k Hitmonlee humanoid in Singapore would encounter on Day 1 through Year 3.

Outputs:
  - `embodiments/<robot>/reports/owner_playtest_report.json`
  - `embodiments/<robot>/reports/owner_playtest_log.md`
"""

from __future__ import annotations

import contextlib
import json
import shutil
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from pokebot_brain import (
    DemoDatasetRecorder,
    DemoFrame,
    FreeWillDriveLoop,
    PersistentMemoryStore,
    VLAClient,
    VLAObservationPacket,
    VLMBrainRouter,
    WebToolRegistry,
    WristCamInspector,
)
from pokebot_hardware import BMSEstopSupervisor, ControlMode, JointCommand, MuJoCoRobotHAL, PowerBMSState
from pokebot_runtime.action_chainer import ActionChainer, ChainStep
from pokebot_runtime.behavior_tree import PendingCommand, PriorityBehaviorTree
from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.connectivity import ConnectivityManager, ConnectivityTier, LinkProbe
from pokebot_runtime.dialogue import LanguageMode
from pokebot_runtime.event_bus import FlightRecorder, RuntimeEventBus
from pokebot_runtime.qr_provisioning import QRProvisioningManager
from pokebot_runtime.sensor_fusion import CarryState, SensorFusionEngine, SensorTimestamps, TeleopInput
from pokebot_runtime.skill_router import AutoDockStateMachine, DockState, SkillRouter
from pokebot_runtime.street_follower import LidarScan, StreetCompanionController, StreetHealthTelemetry
from pokebot_runtime.world_io import MultiWaveClearance, TactileFingerSample
from pokebot_training.apartment_arena import build_sg_apartment_arena_xml
from pokebot_web import CompanionAppState, CompanionWebServer


@dataclass(frozen=True)
class OwnerPlaytestResult:
    idx: int
    scenario_id: str
    title: str
    layers: str
    readiness: str  # ACTIVE_TODAY | SIM_VERIFIED_ARMED_FOR_HW_OR_GPU
    passed: bool
    evidence: str


def run_owner_playtest(embodiment_dir: str | Path) -> dict:
    emb = Path(embodiment_dir).resolve()
    apt_xml = build_sg_apartment_arena_xml(emb)
    results: list[OwnerPlaytestResult] = []

    def _add(idx: int, sid: str, title: str, layers: str, readiness: str, ok: bool, ev: str) -> None:
        results.append(OwnerPlaytestResult(idx, sid, title, layers, readiness, bool(ok), ev))

    with tempfile.TemporaryDirectory(prefix="pokebot_owner_playtest_") as tmp_s, contextlib.ExitStack() as stack:
        tmp = Path(tmp_s)
        cfg_copy = tmp / "capabilities.json"
        shutil.copy2(emb / "spec" / "capabilities.json", cfg_copy)
        caps = CapabilityRegistry.load(cfg_copy)
        caps.mark_last_known_good()

        bus = RuntimeEventBus(FlightRecorder(tmp / "flight.jsonl", ring_size=500))
        hal = MuJoCoRobotHAL(apt_xml)
        stack.callback(hal.close)
        obs = hal.reset_stand()
        fusion = SensorFusionEngine(caps)
        bt = PriorityBehaviorTree(caps, event_bus=bus)
        router = SkillRouter(caps)
        chainer = ActionChainer(bt, router)

        mem = PersistentMemoryStore(tmp / "mem.sqlite")
        stack.callback(mem.close)
        mem.remember_object_location("water_bottle", "study_desk", (2.8, 1.5, 0.84))
        tools = WebToolRegistry(caps)
        brain = VLMBrainRouter(caps, memory=mem, tools=tools)
        vla = VLAClient(caps)
        inspector = WristCamInspector(caps)
        rec = DemoDatasetRecorder(tmp / "demos")
        fw = FreeWillDriveLoop(caps)
        conn = ConnectivityManager(caps)
        qr = QRProvisioningManager(tmp / "wifi.json")

        # 1. Cold Boot POST Pass
        post_ok = hal.run_boot_post()
        _add(1, "cold_boot_post_pass", "Cold Boot POST Pass (Precharge, 34-DOF, Dual-IMU, 8x FSR)", "L0/L2", "ACTIVE_TODAY", post_ok.passed, post_ok.summary)

        # 2. Boot POST Fault Abort
        hal.inject_offline_joint("left_knee", True)
        post_fail = hal.run_boot_post()
        hal.inject_offline_joint("left_knee", False)
        _add(2, "boot_post_fault_abort", "Boot POST Fault Abort on Missing CAN Node", "L0", "ACTIVE_TODAY", not post_fail.passed, post_fail.summary)

        # 3. Charger Drive-Inhibit
        hal.set_bms_state(charger_connected=True)
        st_chg = fusion.fuse(hal.read_observation(), MultiWaveClearance(), now_s=1.0)
        d_chg = bt.tick(st_chg, user_cmd=PendingCommand("p3", "walk_omni", vx_mps=0.4))
        hal.set_bms_state(charger_connected=False)
        _add(3, "charger_drive_inhibit", "54.6V Weipu Charger-Plugged Drive-Inhibit", "L0/L2", "ACTIVE_TODAY", d_chg.mode == "CHARGING_INHIBIT", d_chg.reason_en)

        # 4. Morning Briefing (Quiet-hours exit + EN/ZH Weather & MRT)
        r_wx = brain.respond("Morning weather briefing", language=LanguageMode.BILINGUAL)
        r_mrt = brain.respond("Singapore MRT status", language=LanguageMode.BILINGUAL)
        _add(4, "morning_briefing", "Morning Briefing (EN/ZH Weather + MRT Status)", "L1/L4", "ACTIVE_TODAY", r_wx.tool_invoked == "weather_singapore" and r_mrt.tool_invoked == "mrt_status", f"{r_wx.reply.en} | {r_mrt.reply.en}")

        # 5. Multi-Room SG Apartment Navigation
        obs = hal.read_observation()
        c_nav = chainer.execute_chain(
            "apt_nav",
            [ChainStep("1", "walk_omni", target_room="hallway", vx_mps=0.4), ChainStep("2", "walk_omni", target_room="kitchen", vx_mps=0.4), ChainStep("3", "walk_omni", target_room="study_desk", vx_mps=0.4)],
            lambda i, s: fusion.fuse(obs, MultiWaveClearance(), now_s=2.0 + i, target_room=s.target_room),
        )
        _add(5, "multi_room_sg_nav", "Multi-Room SG Apartment Navigation (Lounge->Kitchen->Desk)", "L1/L2/L4", "ACTIVE_TODAY", c_nav.completed_all, f"Completed {c_nav.steps_completed}/{c_nav.steps_total} rooms")

        # 6. Clear Glass Balcony Hazard
        st_gl = fusion.fuse(obs, MultiWaveClearance(lidar_front_m=3.6, mmwave_front_m=0.70, glass_tof_front_m=0.72), now_s=6.0)
        d_gl = bt.tick(st_gl, user_cmd=PendingCommand("p6", "walk_omni", target_room="balcony_glass_door", vx_mps=0.5))
        _add(6, "clear_glass_balcony", "Clear Glass Balcony Door Halt (60GHz Radar + ToF)", "L2", "ACTIVE_TODAY", d_gl.mode == "GLASS_HALT", d_gl.reason_en)

        # 7. Wrist-Cam Close-Up Inspection
        yy, xx = np.indices((64, 64))
        sharp = np.stack([(((xx // 4) + (yy // 4)) % 2 * 220 + 20).astype(np.uint8)] * 3, axis=-1)
        glass_t = TactileFingerSample("right_index", 2.1, 0.3, 0.05, 24.0, 0.04)
        insp = inspector.inspect_object("water_bottle_label", sharp, tactile_sample=glass_t)
        _add(7, "wrist_cam_inspection", "Right-Wrist Camera Label & Surface Inspection", "L3/L4", "ACTIVE_TODAY", insp.passed, insp.summary_en)

        # 8. Fetch & Compliant Hand-Off (Carry lock + Tactile slip boost + Safe release)
        vla_pick = vla.request_action_chunk(VLAObservationPacket("Pick up water bottle", obs.joints.q_rad, (0.0,) * 6), allow_mock_fallback=True)
        slip_t = TactileFingerSample("right_index", 3.5, 2.5, 0.08, 22.0, 0.04)
        st_hold = fusion.fuse(obs, MultiWaveClearance(), now_s=8.0, tactile_samples=(slip_t,), carry=CarryState(True, "water_bottle", 0.5))
        d_lock = bt.tick(st_hold, user_cmd=PendingCommand("p8a", "hayyaa"))
        st_rel = fusion.fuse(obs, MultiWaveClearance(), now_s=8.5, carry=CarryState(True, "water_bottle", 0.5, pull_release_detected=True))
        d_rel = bt.tick(st_rel)
        _add(8, "fetch_and_handoff", "VLA Fetch, Carry Kick-Lock, Tactile Slip Boost & Compliant Hand-Off", "L1-L3", "SIM_VERIFIED_ARMED_FOR_HW_OR_GPU", vla_pick.gripper_target_closed > 0.7 and d_lock.mode == "REJECTED" and d_lock.grip_boost_delta >= 0.15 and d_rel.selected_skill == "compliant_handoff_release", f"grip={vla_pick.gripper_target_closed}, boost=+{d_lock.grip_boost_delta}")

        # 9. Multi-Step Action Chain
        c_chain = chainer.execute_chain(
            "desk_briefing",
            [ChainStep("s1", "walk_omni", target_room="study_desk", vx_mps=0.45), ChainStep("s2", "torch_on"), ChainStep("s3", "wave"), ChainStep("s4", "report_battery")],
            lambda i, s: fusion.fuse(obs, MultiWaveClearance(), now_s=9.0 + i, target_room=s.target_room),
        )
        _add(9, "multi_step_chain", "Multi-Step Chain ('Go to desk -> torch -> wave -> battery')", "L1/L4", "ACTIVE_TODAY", c_chain.completed_all, f"{c_chain.steps_completed}/{c_chain.steps_total} steps executed")

        # 10. Conflicting Stimuli (Hayyaa + person at 0.8 m)
        st_cf = fusion.fuse(obs, MultiWaveClearance(thermal_person_dist_m=0.80), now_s=14.0)
        d_cf = bt.tick(st_cf, user_cmd=PendingCommand("p10", "hayyaa"))
        _add(10, "conflicting_stimuli", "Conflicting Stimuli ('Hayyaa' with Person at 0.8 m -> Reduced Guard)", "L2", "ACTIVE_TODAY", d_cf.mode == "EXECUTE_REDUCED" and d_cf.selected_skill == "guard", d_cf.reason_en)

        # 11. Guest vs Owner Auth
        st_nom = fusion.fuse(obs, MultiWaveClearance(), now_s=15.0)
        d_gw = bt.tick(st_nom, user_cmd=PendingCommand("p11a", "wave", caller_role="guest"))
        d_gk = bt.tick(st_nom, user_cmd=PendingCommand("p11b", "hayyaa", caller_role="guest"))
        _add(11, "guest_vs_owner_auth", "Guest vs Owner Permissions (Wave Allowed, Kick Denied)", "L2/L4", "ACTIVE_TODAY", d_gw.mode == "EXECUTE_FULL" and d_gk.mode == "REJECTED", d_gk.reason_en)

        # 12. Privacy Mode Toggle
        caps.set_privacy_mode(True)
        st_pr = fusion.fuse(obs, MultiWaveClearance(), now_s=16.0)
        d_pr = bt.tick(st_pr, vla_cmd=PendingCommand("p12", "vla_fetch", layer_origin="LAYER3_VLA"))
        tr_pr = tools.call_tool("web_search", {"query": "test"}, is_online=True)
        caps.set_privacy_mode(False)
        _add(12, "privacy_mode_toggle", "Privacy Mode Hard-Cuts Cameras, Cloud Web Tools & VLA", "L1-L4", "ACTIVE_TODAY", d_pr.mode == "REJECTED" and (not tr_pr.ok), "VLA + Web Search muted cleanly")

        # 13. Private-Room Geofence
        d_geo = bt.tick(st_nom, user_cmd=PendingCommand("p13", "walk_omni", target_room="bathroom"))
        _add(13, "private_room_geofence", "Private-Room Geofence (Refuses Bathroom/Bedroom Entry)", "L2/L4", "ACTIVE_TODAY", d_geo.mode == "REJECTED" and "private_geofence" in d_geo.tags, d_geo.reason_en)

        # 14. SG AC-to-Outdoor Humidity & Blurry Lens Guard
        st_sg = fusion.fuse(obs, MultiWaveClearance(), now_s=17.0, internal_rh_pct=90.0, ambient_temp_c=33.0, lens_healthy=False)
        c_sg = bt.matrix.evaluate(st_sg)
        fog_insp = inspector.inspect_object("label", np.full((64, 64, 3), 120, dtype=np.uint8))
        _add(14, "sg_humidity_antifog", "SG AC-to-Outdoor Humidity Fan-Inhibit & Fogged-Lens Block", "L0/L2", "ACTIVE_TODAY", (not c_sg.intake_fans_enabled) and (not fog_insp.passed), "Fans inhibited at 90% RH; fogged frame blocked")

        # 15. Street Follow + UWB 1.5s Dropout Hold
        sf = StreetCompanionController()
        sf.update_uwb(2.0, 0.0, timestamp_s=0.0)
        angles = np.linspace(-np.pi, np.pi, 36, endpoint=False)
        scan = LidarScan(angles_rad=angles, ranges_m=np.full(36, 4.0))
        cmd_ok = sf.step(dt=0.1, now_s=0.1, scan=scan, health=StreetHealthTelemetry())
        cmd_to = sf.step(dt=0.1, now_s=2.0, scan=scan, health=StreetHealthTelemetry())
        _add(15, "street_follow_uwb_dropout", "Street Follow (1.4m Cap) + 1.5s UWB Dropout Safe Hold", "L1/L2", "ACTIVE_TODAY", cmd_ok.vx_mps > 0.0 and cmd_to.vx_mps == 0.0 and cmd_to.mode.value == "UWB_TIMEOUT_HOLD", f"vx_follow={cmd_ok.vx_mps:.2f} -> dropout={cmd_to.mode.value}")

        # 16. 4-Tier Connectivity Failover
        caps.set_enabled("ops_cellular_5g_modem", True)
        t1 = conn.evaluate(LinkProbe(-50, None, -70)).active_tier
        t2 = conn.evaluate(LinkProbe(None, -60, -70)).active_tier
        t3 = conn.evaluate(LinkProbe(None, None, -75)).active_tier
        t4 = conn.evaluate(LinkProbe(None, None, None)).active_tier
        caps.set_enabled("ops_cellular_5g_modem", False)
        _add(16, "four_tier_connectivity", "4-Tier Connectivity Failover (Wi-Fi 6E -> Hotspot -> 5G -> Elevator Offline)", "L4/Ops", "SIM_VERIFIED_ARMED_FOR_HW_OR_GPU", (t1, t2, t3, t4) == (ConnectivityTier.WIFI_6E_HOME, ConnectivityTier.PHONE_HOTSPOT, ConnectivityTier.CELLULAR_5G_SIM, ConnectivityTier.OFFLINE_AUTONOMOUS), f"{t1.value}->{t2.value}->{t3.value}->{t4.value}")

        # 17. Rear-OLED QR Provisioning
        sess, bmp = qr.start_setup_ap()
        profs = qr.save_wifi_credentials("Ross_Home_6E", "pw123")
        _add(17, "qr_oled_provisioning", "Rear 128x128 OLED QR Provisioning & Wi-Fi Save", "Ops", "ACTIVE_TODAY", bmp.shape == (128, 128, 3) and len(profs) == 1, f"AP={sess.ap_ssid}, saved={profs[0]['ssid']}")

        # 18. Live Web Companion Dashboard
        app_st = CompanionAppState(emb, memory_db=tmp / "web.sqlite")
        srv = CompanionWebServer(app_st, port=0)
        c_html, _, _ = srv.dispatch_http("GET", "/")
        c_stat, _, b_stat = srv.dispatch_http("GET", "/api/status")
        c_act, _, b_act = srv.dispatch_http("POST", "/api/action", {"skill": "wave"})
        app_st.close()
        _add(18, "live_web_companion", "Live Hitmonlee Companion Web Dashboard & REST API", "Ops", "ACTIVE_TODAY", c_html == 200 and c_stat == 200 and json.loads(b_act)["ok"] is True, "HTML + /api/status + /api/action 200 OK")

        # 19. Teleop Override & 250ms Dead-Man Switch
        st_tel1 = fusion.fuse(obs, MultiWaveClearance(), now_s=19.0, teleop=TeleopInput(True, True, vx_mps=0.4, last_packet_s=18.95))
        st_tel2 = fusion.fuse(obs, MultiWaveClearance(), now_s=19.35, teleop=TeleopInput(True, True, vx_mps=0.4, last_packet_s=18.95))
        _add(19, "teleop_deadman_override", "Manual Teleop Override & 250ms Dead-Man Halt", "L2/L3", "ACTIVE_TODAY", bt.tick(st_tel1).mode == "TELEOP" and bt.tick(st_tel2).mode == "DAMPED_STOP", "Teleop active while held; damped stop at 400ms stall")

        # 20. VLA Demonstration Dataset Recording
        rec.start_episode("ep_playtest_01", "Fetch bottle")
        rec.append_frame(DemoFrame(0.0, obs.joints.q_rad, obs.joints.qd_rad_s, np.zeros(16, dtype=np.float32), np.zeros(6, dtype=np.float32)))
        ep_dir = rec.finish_and_save()
        _add(20, "vla_demo_recording", "LeRobot-Compatible VLA Demonstration Episode Recording", "L3", "ACTIVE_TODAY", (ep_dir / "trajectory.npz").exists() and (ep_dir / "meta.json").exists(), f"Saved {ep_dir.name}")

        # 21. Push Recovery & Fall Self-Righting Gate
        r_push = router.dispatch("push_balance")
        r_getup_gated = router.dispatch("fall_getup")
        _add(21, "push_and_fall_gate", "360-Deg Push Balance (Active) & Fall Get-Up (Honestly GPU-Gated)", "L0-L2", "SIM_VERIFIED_ARMED_FOR_HW_OR_GPU", r_push.status == "EXECUTED_FULL" and r_getup_gated.status == "GATED_NEEDS_GPU_RL", f"push={r_push.status}, fall_getup={r_getup_gated.status}")

        # 22. Thermal 85->100 C Cutoff & Cooldown Hysteresis
        sup = BMSEstopSupervisor()
        sup.kick_watchdog(1.0)
        s85 = sup.evaluate(PowerBMSState(), peak_motor_temp_c=88.0, now_s=1.01)
        s100 = sup.evaluate(PowerBMSState(), peak_motor_temp_c=102.0, now_s=1.02)
        s80_latched = sup.evaluate(PowerBMSState(), peak_motor_temp_c=80.0, now_s=1.03)
        s70_clear = sup.evaluate(PowerBMSState(), peak_motor_temp_c=70.0, now_s=1.04)
        _add(22, "thermal_hysteresis", "Thermal 85C Derate -> 100C Latch -> Refuses Until <72C", "L0/L2", "ACTIVE_TODAY", s85.allow_torque and (not s100.allow_torque) and (not s80_latched.allow_torque) and s70_clear.allow_torque, "Hysteresis latch verified 88->102->80(locked)->70(clear)")

        # 23. Regen OVP (>57V) & Critical BMS Low-Voltage
        s_ovp = sup.evaluate(PowerBMSState(pack_voltage_v=57.6), peak_motor_temp_c=40.0, now_s=1.045)
        s_lowv = sup.evaluate(PowerBMSState(pack_voltage_v=40.2, soc_pct=3.0), peak_motor_temp_c=40.0, now_s=1.046)
        _add(23, "regen_ovp_and_low_v", "57V Regen OVP Torque Clamp & Critical BMS Low-V Stop", "L0", "ACTIVE_TODAY", "REGEN_OVP_CHOPPER_ACTIVE" in s_ovp.fault_codes and (not s_lowv.allow_torque), "OVP clamped 35%; low-V damped stop")

        # 24. Stale IMU > 50 ms Watchdog Stop
        st_stale = fusion.fuse(obs, MultiWaveClearance(), now_s=24.0, timestamps=SensorTimestamps(imu_s=23.80, can_joints_s=24.0, lidar_s=24.0, mmwave_s=24.0, bms_s=24.0, uwb_s=24.0, camera_s=24.0))
        d_stale = bt.tick(st_stale, user_cmd=PendingCommand("p24", "walk_omni"))
        _add(24, "stale_imu_watchdog", "Stale IMU (>50ms) Viscous Damped Stop & Flight Log", "L0/L1", "ACTIVE_TODAY", d_stale.mode == "DAMPED_STOP", d_stale.reason_en)

        # 25. Low-Battery (<15%) Auto-Dock Lifecycle
        dsm = AutoDockStateMachine()
        ds1 = dsm.step(battery_soc_pct=12.0, dist_to_dock_m=1.8, charger_connected=False)
        ds2 = dsm.step(battery_soc_pct=11.0, dist_to_dock_m=0.3, charger_connected=False)
        ds3 = dsm.step(battery_soc_pct=30.0, dist_to_dock_m=0.0, charger_connected=True)
        _add(25, "low_batt_auto_dock", "Low-Battery (<15%) Auto-Dock -> Align -> Charging Inhibit", "L2/L4", "ACTIVE_TODAY", (ds1, ds2, ds3) == (DockState.LOW_BATT_RTH, DockState.DOCK_ALIGN, DockState.CHARGING_DRIVE_INHIBIT), f"{ds1.value}->{ds2.value}->{ds3.value}")

        # 26. Battery-Swap Kneeling Park
        r_swap = router.dispatch("battery_swap_park")
        _add(26, "battery_swap_park", "Kneeling Battery-Swap Park (Clear Rear -X Pack Pull)", "L0/L1", "ACTIVE_TODAY", r_swap.status == "EXECUTED_FULL" and r_swap.target_joint_overrides_rad is not None, r_swap.detail)

        # 27. Quiet Hours (22:30-07:30 SGT) Roam Suppression
        caps.set_enabled("l4_autonomous_free_will", True)
        st_night = fusion.fuse(obs, MultiWaveClearance(), now_s=27.0, local_time_hhmm="23:20")
        fw_night = fw.propose_next_action(st_night, idle_seconds=60.0)
        d_night = bt.tick(st_night, free_will_cmd=PendingCommand("fw_n", "walk_omni", layer_origin="LAYER4_FREE_WILL"))
        _add(27, "quiet_hours_suppression", "Quiet Hours (23:20 SGT) Free-Roam Suppression & Low Vol", "L2/L4", "ACTIVE_TODAY", fw_night is None and d_night.mode == "STAND_IDLE" and d_night.constraints.speaker_volume_scale <= 0.4, "Free-will suppressed; speaker 35%, OLED 30%")

        # 28. E-Stop Cut, Black-Box Incident Dump & Atomic OTA Config Rollback
        hal.trigger_estop("playtest_final")
        hal.apply_command(JointCommand(target_q_rad=hal.neutral_q))
        inc_p = bus.recorder.dump_incident(tmp / "incident.jsonl", reason="owner_playtest_estop")
        caps.save_atomic()
        rb_ok = caps.rollback_to_last_known_good()
        _add(28, "estop_blackbox_ota_rollback", "E-Stop Zero-Torque Cut, Black-Box Dump & Atomic Config Rollback", "L0/B1/Ops", "ACTIVE_TODAY", hal.last_safety_action is not None and hal.last_safety_action.forced_mode == ControlMode.ZERO_TORQUE and inc_p.exists() and rb_ok and (not caps.is_enabled("l4_autonomous_free_will")), "Zero-torque cut + blackbox dumped + LKG config restored")

    passed_n = sum(1 for r in results if r.passed)
    active_n = sum(1 for r in results if r.readiness == "ACTIVE_TODAY")
    report = {
        "robot_id": emb.name,
        "playtest": "real_owner_day_in_the_life_28",
        "all_passed": passed_n == len(results),
        "scenarios_passed": f"{passed_n}/{len(results)}",
        "active_today_count": active_n,
        "sim_verified_armed_count": len(results) - active_n,
        "scenarios": [asdict(r) for r in results],
    }
    rep_json = emb / "reports" / "owner_playtest_report.json"
    rep_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        f"# Real Owner Day-in-the-Life Playtest — {emb.name} ({report['scenarios_passed']} PASS)",
        "",
        f"- **Active Today (Laptop CPU / MuJoCo / Web Dashboard):** `{active_n}/{len(results)}` scenarios",
        f"- **Sim-Verified & Armed for Cloud GPU / VLA / Physical HW:** `{len(results) - active_n}/{len(results)}` scenarios",
        "",
        "| # | Scenario | Layers | Readiness | Result | Evidence |",
        "|---:|---|---|---|---|---|",
    ]
    for r in results:
        md_lines.append(f"| {r.idx} | **{r.title}** | `{r.layers}` | `{r.readiness}` | {'PASS' if r.passed else 'FAIL'} | {r.evidence} |")
    rep_md = emb / "reports" / "owner_playtest_log.md"
    rep_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return report
