"""Layer 2 Full Sense -> Stimulus -> Response Matrix (`stimulus_matrix.py`).

Deterministic rule engine mapping EVERY physical sensor modality & operational policy on
Hitmonlee V2 to concrete safety constraints, reflex triggers, reduced-motion policies, and
bilingual/lighting/OLED feedback.

STRICT SAFETY PRIORITY ORDER for `force_mode`:
  0: ESTOP
  1: CHARGING_INHIBIT
  2: DAMPED_STOP (watchdog, stale IMU/CAN/BMS/dual-range, 100 C thermal latch, <5% critical batt, dual-IMU fault)
  3: FALL_GETUP (NEVER preempts 100 C thermal cutoff or <5% critical battery!)
  4: GLASS_HALT (NEVER preempts DAMPED_STOP or FALL_GETUP!)
  5: AUTO_DOCK (<15% battery)
"""

from __future__ import annotations

from dataclasses import dataclass, field

from pokebot.common.capabilities import CapabilityRegistry
from pokebot.autonomy.sensor_fusion import WorldState

_FORCE_MODE_RANK: dict[str, int] = {
    "ESTOP": 0,
    "CHARGING_INHIBIT": 1,
    "DAMPED_STOP": 2,
    "FALL_GETUP": 3,
    "GLASS_HALT": 4,
    "AUTO_DOCK": 5,
}


def _escalate_force_mode(current: str | None, candidate: str) -> str:
    if current is None:
        return candidate
    if _FORCE_MODE_RANK.get(candidate, 99) < _FORCE_MODE_RANK.get(current, 99):
        return candidate
    return current


@dataclass(frozen=True)
class StimulusRuleHit:
    stimulus_id: str
    sense_source: str
    severity: str  # INFO | WARN | CRITICAL
    action_taken: str
    reason_en: str
    reason_zh: str


@dataclass(frozen=True)
class StimulusConstraints:
    """Aggregated hard safety constraints produced by evaluating all senses simultaneously."""

    allow_motion: bool
    allow_dynamic_kicks_and_jumps: bool
    allow_free_roam: bool
    allow_camera_and_mic_recording: bool
    allow_cloud_and_vla: bool
    max_speed_scale: float
    speaker_volume_scale: float
    oled_brightness_scale: float
    intake_fans_enabled: bool
    grip_boost_delta: float
    suggest_torch: bool
    force_mode: str | None
    social_reflex_action: str | None
    hits: tuple[StimulusRuleHit, ...] = field(default_factory=tuple)


class StimulusResponseMatrix:
    """Evaluates EVERY sensor input in `WorldState` and outputs deterministic constraints."""

    DYNAMIC_HIGH_ENERGY_SKILLS = frozenset({"hayyaa", "flat_jump", "box_jump", "siuuu_spin", "dojo_combat"})

    def __init__(self, capabilities: CapabilityRegistry) -> None:
        self.capabilities = capabilities
        self._thermal_latched: bool = False

    def evaluate(self, state: WorldState) -> StimulusConstraints:
        hits: list[StimulusRuleHit] = []
        allow_motion = True
        allow_dynamic = True
        allow_free_roam = True
        allow_rec = True
        allow_cloud = True
        speed_scale = 1.0
        vol_scale = 1.0
        oled_scale = 1.0
        fans_on = not state.intake_fan_inhibit
        grip_boost = 0.0
        force_mode: str | None = None
        social_reflex: str | None = None

        # 1. E-Stop (Rank 0)
        if state.estop_active:
            allow_motion = False
            allow_dynamic = False
            allow_free_roam = False
            speed_scale = 0.0
            force_mode = _escalate_force_mode(force_mode, "ESTOP")
            hits.append(
                StimulusRuleHit(
                    "estop_active", "IDEC+RF_ESTOP", "CRITICAL", "ZERO_TORQUE",
                    "E-Stop active — all actuators cut.", "急停已触发，全部关节断电。",
                )
            )

        # 2. Charger-plugged hardware drive-inhibit (Rank 1)
        if state.charger_connected:
            allow_motion = False
            allow_dynamic = False
            allow_free_roam = False
            speed_scale = 0.0
            force_mode = _escalate_force_mode(force_mode, "CHARGING_INHIBIT")
            hits.append(
                StimulusRuleHit(
                    "charger_drive_inhibit", "WEIPU_54V6_CHARGER", "WARN", "CHARGING_INHIBIT",
                    "Charger connected — walking/standing drive inhibited.",
                    "正在充电，禁止移动。",
                )
            )

        # 3. Watchdog, stale critical sensors (IMU / CAN / BMS / dual LiDAR+mmWave), dual-IMU fault, or offline joints (Rank 2)
        dual_range_lost = ("lidar" in state.stale_sensors) and ("mmwave" in state.stale_sensors)
        crit_stale = (
            (not state.watchdog_ok)
            or ("imu" in state.stale_sensors)
            or ("can_joints" in state.stale_sensors)
            or ("bms" in state.stale_sensors)
            or dual_range_lost
            or (state.dual_imu_disagreement_deg > 10.0)
            or (state.offline_joint_count > 0)
        )
        if crit_stale:
            allow_motion = False
            allow_dynamic = False
            allow_free_roam = False
            speed_scale = 0.0
            force_mode = _escalate_force_mode(force_mode, "DAMPED_STOP")
            hits.append(
                StimulusRuleHit(
                    "critical_sensor_stale_or_watchdog", "STM32_WD+IMU+CAN+BMS", "CRITICAL", "DAMPED_STOP",
                    f"Critical loop/sensor fault ({', '.join(state.stale_sensors) or 'watchdog/dual_imu'}) -> damped stop.",
                    "关键传感器或看门狗故障，进入阻尼停机。",
                )
            )
        elif ("lidar" in state.stale_sensors) or ("mmwave" in state.stale_sensors):
            allow_dynamic = False
            speed_scale = min(speed_scale, 0.35)
            hits.append(
                StimulusRuleHit(
                    "single_range_sensor_stale", "LIDAR/MMWAVE", "WARN", "CAP_SPEED_35PCT",
                    "One range modality stale — capping speed to 35% and locking dynamic skills.",
                    "单路测距传感器超时，已限速35%并锁定动态动作。",
                )
            )

        # 4. Thermal 85 C derate / 100 C cutoff latch (Rank 2 — preempts FALL_GETUP!) + 57 V Regen OVP
        if state.peak_motor_temp_c >= 100.0:
            self._thermal_latched = True
        elif self._thermal_latched and state.peak_motor_temp_c <= 72.0:
            self._thermal_latched = False

        if self._thermal_latched:
            allow_motion = False
            allow_dynamic = False
            allow_free_roam = False
            speed_scale = 0.0
            force_mode = _escalate_force_mode(force_mode, "DAMPED_STOP")
            hits.append(
                StimulusRuleHit(
                    "thermal_cutoff_100c", "ROBSTRIDE_I2T", "CRITICAL", "THERMAL_COOLDOWN_LATCH",
                    f"Motor overheat latch ({state.peak_motor_temp_c:.1f} C) — cooling below 72 C required.",
                    "电机过热保护已锁定，请等待降温至72度以下。",
                )
            )
        elif state.peak_motor_temp_c >= 85.0:
            allow_dynamic = False
            speed_scale = min(speed_scale, 0.50)
            hits.append(
                StimulusRuleHit(
                    "thermal_derate_85c", "ROBSTRIDE_I2T", "WARN", "DERATE_50PCT",
                    f"Motor warm ({state.peak_motor_temp_c:.1f} C) — speed 50%, dynamic kicks locked.",
                    "电机温度偏高，已降速并暂停剧烈动作。",
                )
            )

        if state.regen_ovp_fault:
            allow_dynamic = False
            speed_scale = min(speed_scale, 0.40)
            hits.append(
                StimulusRuleHit(
                    "regen_ovp_57v", "BMS_OVP_CHOPPER", "WARN", "CLAMP_REGEN",
                    f"Regen OVP active ({state.pack_voltage_v:.1f} V) — clamping braking torque.",
                    "回充过压保护启动，已限制制动扭矩。",
                )
            )

        # 5. Critical Battery (<5% or <41.5 V, Rank 2 — preempts FALL_GETUP & GLASS_HALT!) / Low Battery (<15%, Rank 5)
        if state.battery_soc_pct < 5.0 or state.pack_voltage_v < 41.5:
            allow_motion = False
            allow_dynamic = False
            allow_free_roam = False
            speed_scale = 0.0
            force_mode = _escalate_force_mode(force_mode, "DAMPED_STOP")
            hits.append(
                StimulusRuleHit(
                    "battery_critical_5pct", "JBD_200A_BMS", "CRITICAL", "DAMPED_STOP",
                    f"Critical battery ({state.battery_soc_pct:.0f}%) — entering damped park.",
                    "电量严重不足，已进入安全停机。",
                )
            )
        elif state.battery_soc_pct < 15.0 and not state.charger_connected:
            allow_dynamic = False
            allow_free_roam = False
            speed_scale = min(speed_scale, 0.50)
            force_mode = _escalate_force_mode(force_mode, "AUTO_DOCK")
            hits.append(
                StimulusRuleHit(
                    "low_battery_auto_dock", "JBD_200A_BMS", "WARN", "AUTO_DOCK_RTH",
                    f"Low battery ({state.battery_soc_pct:.0f}%) — aborting roam and returning to charging dock.",
                    "电量低于15%，正在返回充电座。",
                )
            )

        # 6. Fall detection (Rank 3 — NEVER overrides thermal 100 C or <5% battery!)
        if state.fell_detected:
            allow_dynamic = False
            allow_free_roam = False
            speed_scale = 0.0
            force_mode = _escalate_force_mode(force_mode, "FALL_GETUP")
            hits.append(
                StimulusRuleHit(
                    "fall_detected", "DUAL_IMU+SOLE_FSR", "CRITICAL", "FALL_GETUP",
                    f"Fall detected (z={state.root_z_m:.2f}m, tilt={state.tilt_deg:.0f} deg) -> safe self-righting.",
                    "检测到跌倒，准备安全起身。",
                )
            )

        # 7. Clear Glass Balcony / Door Hazard (Rank 4)
        if state.glass_hazard:
            allow_motion = False
            allow_dynamic = False
            speed_scale = 0.0
            force_mode = _escalate_force_mode(force_mode, "GLASS_HALT")
            hits.append(
                StimulusRuleHit(
                    "clear_glass_hazard", "60GHZ_MMWAVE+VL53L8CX", "CRITICAL", "HALT_GLASS",
                    "Clear glass wall/door detected ahead by 60 GHz radar & ToF — halting.",
                    "毫米波雷达检测到前方透明玻璃，已立即驻停。",
                )
            )

        # 8. Human proximity / tight clearance
        min_human_or_front = min(state.clearances.fused_front_m, state.clearances.thermal_person_dist_m)
        if min_human_or_front < 1.0:
            allow_dynamic = False
            speed_scale = min(speed_scale, 0.45 if min_human_or_front >= 0.55 else 0.0)
            if min_human_or_front < 0.55:
                allow_motion = False
            hits.append(
                StimulusRuleHit(
                    "human_or_obstacle_close", "LIDAR+FLIR_THERMAL", "WARN", "LOCK_KICKS_CAP_SPEED",
                    f"Person/obstacle at {min_human_or_front:.2f} m — kicks/jumps locked, polite personal-space cap.",
                    f"前方{min_human_or_front:.1f}米内有人或障碍物，已锁定踢腿并限速。",
                )
            )

        # 9. Wet floor / low-friction tile
        if state.wet_floor_detected:
            allow_dynamic = False
            speed_scale = min(speed_scale, 0.55)
            hits.append(
                StimulusRuleHit(
                    "wet_floor_slip", "SOLE_COP+FLOOR_DEPTH", "WARN", "WET_GAIT_CAP",
                    "Wet/low-friction floor detected — locking jumps/spins and capping gait speed.",
                    "检测到湿滑地面，已锁定跳跃并降低步速。",
                )
            )

        # 10. SG AC-to-Outdoor Humidity / Unhealthy Camera Lens
        if state.intake_fan_inhibit:
            fans_on = False
            hits.append(
                StimulusRuleHit(
                    "sg_humidity_fan_inhibit", "SHT40_CLIMATE", "WARN", "FANS_INHIBITED_ANTIFOG",
                    f"High tropical humidity ({state.internal_rh_pct:.0f}% RH) — intake fans inhibited, anti-fog ON.",
                    "热带高湿环境，已暂停进气风扇并开启防雾加热。",
                )
            )
        if (not state.lens_healthy) or ("camera" in state.stale_sensors):
            hits.append(
                StimulusRuleHit(
                    "lens_unhealthy", "VISION_HEALTH_MONITOR", "WARN", "BLOCK_VISUAL_TRIGGERS",
                    "Camera lens fogged/stale — ignoring uncorroborated visual triggers, relying on LiDAR/radar.",
                    "镜头起雾或超时，已屏蔽纯视觉触发，改用雷达避障。",
                )
            )

        # 11. Carry-Object & Tactile Slip / Compliant Hand-Off
        if state.carry.holding_object:
            allow_dynamic = False
            speed_scale = min(speed_scale, 0.65)
            if state.any_finger_slip:
                grip_boost = max(0.15, state.recommended_grip_boost)
                hits.append(
                    StimulusRuleHit(
                        "tactile_object_slip", "6X_TACTILE_FINGERTIPS", "WARN", "GRIP_BOOST",
                        f"Slip detected on '{state.carry.object_label}' — boosting grip +{grip_boost:.2f}.",
                        "指尖检测到物体打滑，已自动增强握力。",
                    )
                )
            if state.carry.pull_release_detected:
                hits.append(
                    StimulusRuleHit(
                        "compliant_handoff_release", "6X_TACTILE_FINGERTIPS", "INFO", "RELEASE_OBJECT",
                        f"Gentle pull detected — releasing '{state.carry.object_label}' compliantly.",
                        "检测到轻拉交接，已平稳松手。",
                    )
                )

        # 12. Private Room Geofence
        private_rooms = self.capabilities.private_geofence_rooms()
        if (state.target_room and state.target_room in private_rooms) or (state.current_room in private_rooms):
            allow_rec = False
            allow_free_roam = False
            if state.target_room and state.target_room in private_rooms:
                allow_motion = False
                speed_scale = 0.0
                hits.append(
                    StimulusRuleHit(
                        "private_room_geofence", "APARTMENT_GEOFENCE", "WARN", "DENY_ENTRY",
                        f"Private room '{state.target_room}' is geofenced — refusing entry.",
                        f"私密房间（{state.target_room}）已设地理围栏，拒绝进入。",
                    )
                )

        # 13. Privacy Mode (hard camera/mic/cloud/VLA cut)
        if state.privacy_mode:
            allow_rec = False
            allow_cloud = False
            hits.append(
                StimulusRuleHit(
                    "privacy_mode_active", "OWNER_PRIVACY_SWITCH", "INFO", "HARD_MUTE_CAM_MIC_CLOUD",
                    "Privacy Mode active — cameras, microphone, cloud APIs, and VLA streams muted.",
                    "隐私模式已开启，摄像头、麦克风及云端流已全部静音。",
                )
            )

        # 14. Quiet Hours (22:30–07:30 SGT)
        if state.quiet_hours_active:
            allow_free_roam = False
            allow_dynamic = False
            speed_scale = min(speed_scale, 0.50)
            vol_scale = 0.35
            oled_scale = 0.30
            hits.append(
                StimulusRuleHit(
                    "quiet_hours_profile", "LOCAL_CLOCK_SGT", "INFO", "SUPPRESS_ROAM_LOW_VOL",
                    f"Quiet Hours ({state.local_time_hhmm}) — free-roam paused, OLED dimmed, low volume.",
                    "夜间静音时段，暂停自由巡航，调低音量与屏幕亮度。",
                )
            )

        # 15. Social & Ambient Cues (Touch Pads & Low-Lux Torch)
        if state.body_touch_pad and allow_motion and force_mode is None:
            key = state.body_touch_pad.lower()
            if "crown" in key or "head" in key:
                social_reflex = "uwu"
            elif "shoulder" in key or "palm" in key:
                social_reflex = "wave"
            if social_reflex:
                hits.append(
                    StimulusRuleHit(
                        f"touch_{key}", "PA12_CAP_TOUCH", "INFO", f"SOCIAL_{social_reflex.upper()}",
                        f"Body touch '{key}' -> friendly '{social_reflex}'.",
                        f"检测到轻触，回应{social_reflex}动作。",
                    )
                )

        if state.suggest_torch:
            hits.append(
                StimulusRuleHit(
                    "dark_environment_lux", "VEML7700_LUX", "INFO", "SUGGEST_5W_TORCH",
                    f"Low light ({state.ambient_lux:.1f} lux) — 5 W TIR torch recommended.",
                    "环境较暗，建议开启5瓦手电筒。",
                )
            )

        return StimulusConstraints(
            allow_motion=allow_motion,
            allow_dynamic_kicks_and_jumps=allow_dynamic,
            allow_free_roam=allow_free_roam,
            allow_camera_and_mic_recording=allow_rec,
            allow_cloud_and_vla=allow_cloud,
            max_speed_scale=round(speed_scale, 3),
            speaker_volume_scale=round(vol_scale, 3),
            oled_brightness_scale=round(oled_scale, 3),
            intake_fans_enabled=fans_on,
            grip_boost_delta=round(grip_boost, 3),
            suggest_torch=bool(state.suggest_torch),
            force_mode=force_mode,
            social_reflex_action=social_reflex,
            hits=tuple(hits),
        )
