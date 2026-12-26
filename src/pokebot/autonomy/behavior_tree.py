"""Layer 2 Deterministic Priority Behavior Tree & Command Arbiter (`behavior_tree.py`).

Enforces a non-bypassable safety & ownership priority hierarchy across all 5 layers:
  P0: E-Stop / Watchdog / Stale Critical Sensor / Charger-Plugged Drive-Inhibit / Thermal 100C / Batt <5%
  P1: Fall Recovery
  P2: Clear Glass Hazard Halt / Private Room Geofence Enforcement (ALL command origins: User, VLA, Free-Will!)
  P3: Manual Teleop Override (capability-gated, owner-auth-checked, strict 250 ms dead-man switch)
  P4: Compliant Object Hand-Off Release / Low-Battery Auto-Dock (<15%)
  P5: Explicit User Command (Owner vs Guest auth, Privacy, Quiet Hours, Carry-Lock, Clearance & Motion Gate)
  P6: Layer 3 VLA Manipulation / Wrist-Inspection Task (gated by `l3_vla_remote_endpoint` + privacy + safety)
  P7: Layer 4 Homeostatic Free-Will Idle Proposal (gated by `l4_autonomous_free_will` + quiet hours + safety)
  P8: Safe Stand Idle (or Social Touch Reflex when safe)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum

from pokebot.common.capabilities import CapabilityRegistry
from pokebot.common.event_bus import RuntimeEventBus
from pokebot.autonomy.sensor_fusion import WorldState
from pokebot.autonomy.stimulus_matrix import StimulusConstraints, StimulusResponseMatrix


class BehaviorPriority(IntEnum):
    P0_ESTOP_WATCHDOG_CHARGER = 0
    P1_FALL_CRITICAL_FAULT = 1
    P2_GLASS_OR_GEOFENCE_HALT = 2
    P3_MANUAL_TELEOP = 3
    P4_AUTODOCK_OR_TACTILE_REFLEX = 4
    P5_USER_COMMAND = 5
    P6_LAYER3_VLA_TASK = 6
    P7_LAYER4_FREE_WILL = 7
    P8_STAND_IDLE = 8


@dataclass(frozen=True)
class PendingCommand:
    """Incoming command from Voice, Dashboard, Controller, Layer 3 VLA, or Layer 4 Free Will."""

    command_id: str
    skill_or_action: str
    layer_origin: str = "USER"  # USER | LAYER3_VLA | LAYER4_FREE_WILL
    caller_role: str = "owner"  # "owner" | "guest"
    target_room: str | None = None
    vx_mps: float = 0.0
    yaw_rps: float = 0.0


@dataclass(frozen=True)
class BTDecision:
    priority: BehaviorPriority
    mode: str
    selected_skill: str
    vx_mps: float
    yaw_rps: float
    speed_scale: float
    grip_boost_delta: float
    reason_en: str
    reason_zh: str
    constraints: StimulusConstraints
    denied_command_id: str | None = None
    tags: tuple[str, ...] = field(default_factory=tuple)


class PriorityBehaviorTree:
    """Deterministic Layer 2 safety & autonomy arbiter."""

    STATIONARY_SAFE_SKILLS = frozenset({"stand_idle", "stand_halt", "damped_stop", "zero_torque", "charging_park", "report_battery", "torch_on", "torch_off", "compliant_handoff_release"})

    def __init__(
        self,
        capabilities: CapabilityRegistry,
        *,
        matrix: StimulusResponseMatrix | None = None,
        event_bus: RuntimeEventBus | None = None,
    ) -> None:
        self.capabilities = capabilities
        self.matrix = matrix or StimulusResponseMatrix(capabilities)
        self.event_bus = event_bus

    def tick(
        self,
        state: WorldState,
        *,
        user_cmd: PendingCommand | None = None,
        vla_cmd: PendingCommand | None = None,
        free_will_cmd: PendingCommand | None = None,
    ) -> BTDecision:
        c = self.matrix.evaluate(state)
        dec = self._arbitrate(state, c, user_cmd=user_cmd, vla_cmd=vla_cmd, free_will_cmd=free_will_cmd)
        if self.event_bus is not None:
            sev = "CRITICAL" if dec.priority <= BehaviorPriority.P2_GLASS_OR_GEOFENCE_HALT else "INFO"
            self.event_bus.publish(
                "l2.bt_decision",
                source="behavior_tree",
                severity=sev,
                payload={
                    "priority": dec.priority.name,
                    "mode": dec.mode,
                    "skill": dec.selected_skill,
                    "speed_scale": dec.speed_scale,
                    "hits": [h.stimulus_id for h in c.hits],
                },
                timestamp_s=state.timestamp_s,
            )
        return dec

    def _arbitrate(
        self,
        state: WorldState,
        c: StimulusConstraints,
        *,
        user_cmd: PendingCommand | None,
        vla_cmd: PendingCommand | None,
        free_will_cmd: PendingCommand | None,
    ) -> BTDecision:
        # P0: E-Stop, Charger Drive-Inhibit, Watchdog/Stale Sensor, Thermal 100C Latch, Batt <5%
        if c.force_mode == "ESTOP":
            return BTDecision(
                BehaviorPriority.P0_ESTOP_WATCHDOG_CHARGER, "ESTOP", "zero_torque", 0.0, 0.0, 0.0, 0.0,
                "E-Stop active — cutting all actuator torque.", "急停生效，全部关节断电。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
            )
        if c.force_mode == "CHARGING_INHIBIT":
            return BTDecision(
                BehaviorPriority.P0_ESTOP_WATCHDOG_CHARGER, "CHARGING_INHIBIT", "charging_park", 0.0, 0.0, 0.0, 0.0,
                "Charger plugged in — motion commands inhibited.", "充电器已连接，禁止移动。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
            )
        if c.force_mode == "DAMPED_STOP":
            return BTDecision(
                BehaviorPriority.P0_ESTOP_WATCHDOG_CHARGER, "DAMPED_STOP", "damped_stop", 0.0, 0.0, 0.0, 0.0,
                "Safety latch (watchdog/stale sensor/thermal 100C/batt <5%) -> damped stop.",
                "安全保护触发（看门狗/过热/低电），进入阻尼停机。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
            )

        # P1: Fall Recovery (only reached when NOT thermally latched & NOT <5% battery!)
        if c.force_mode == "FALL_GETUP":
            return BTDecision(
                BehaviorPriority.P1_FALL_CRITICAL_FAULT, "FALL_GETUP", "fall_getup", 0.0, 0.0, 0.0, 0.0,
                "Fall detected — triggering safe self-righting recovery gate.",
                "检测到跌倒，触发安全起身恢复流程。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
            )

        # P2: Clear Glass Hazard OR Private Room Geofence across ALL command origins (User, State, VLA, Free-Will!)
        if c.force_mode == "GLASS_HALT":
            return BTDecision(
                BehaviorPriority.P2_GLASS_OR_GEOFENCE_HALT, "GLASS_HALT", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                "Clear glass hazard detected by 60 GHz radar + ToF — halting safely.",
                "前方检测到透明玻璃障碍，立即安全停步。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
            )
        private_rooms = self.capabilities.private_geofence_rooms()
        # Check active target_room from world state or user_cmd at P2 (VLA/Free-Will checked at their own layers so disabled P7 never preempts P3/P4/P5!)
        for src_cmd, room in (
            (user_cmd, user_cmd.target_room if user_cmd else None),
            (None, state.target_room),
        ):
            if room and room.lower().strip() in private_rooms:
                return BTDecision(
                    BehaviorPriority.P2_GLASS_OR_GEOFENCE_HALT, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"Private room '{room}' is geofenced — refusing entry.",
                    f"私密房间（{room}）受地理围栏保护，拒绝进入。", c,
                    denied_command_id=src_cmd.command_id if src_cmd else None,
                    tags=("private_geofence",),
                )

        # P3: Manual Teleop Override (capability-gated, strictly owner-only, strict 250 ms dead-man switch!)
        if state.teleop.active:
            if not self.capabilities.is_enabled("l2_manual_teleop_override"):
                return BTDecision(
                    BehaviorPriority.P3_MANUAL_TELEOP, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    "Manual teleop disabled (`l2_manual_teleop_override: false`).",
                    "手动遥控功能未启用。", c,
                    tags=("teleop_disabled",),
                )
            if state.teleop_deadman_expired:
                return BTDecision(
                    BehaviorPriority.P3_MANUAL_TELEOP, "DAMPED_STOP", "teleop_deadman_stop", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    "Teleop dead-man switch released or >250 ms stale — halting immediately.",
                    "遥控安全开关已松开或超时（>250毫秒），立即停止。", c,
                    tags=("teleop_deadman_stop",),
                )
            req_skill = (state.teleop.requested_action or "teleop_walk").lower().strip()
            if state.teleop.caller_role != "owner":
                return BTDecision(
                    BehaviorPriority.P3_MANUAL_TELEOP, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"Teleop caller denied protected skill '{req_skill}' — owner auth required.",
                    "遥控无权执行受保护动作。", c,
                    tags=("teleop_auth_denied",),
                )
            if (req_skill in self.matrix.DYNAMIC_HIGH_ENERGY_SKILLS and not c.allow_dynamic_kicks_and_jumps) or (
                not c.allow_motion and req_skill not in self.STATIONARY_SAFE_SKILLS
            ):
                return BTDecision(
                    BehaviorPriority.P3_MANUAL_TELEOP, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"Teleop action '{req_skill}' blocked by active safety/proximity/carry constraint.",
                    "安全约束已阻止当前遥控动作。", c,
                    tags=("teleop_safety_blocked",),
                )
            vx = state.teleop.vx_mps * c.max_speed_scale
            yaw = state.teleop.yaw_rps * c.max_speed_scale
            return BTDecision(
                BehaviorPriority.P3_MANUAL_TELEOP, "TELEOP", req_skill, vx, yaw, c.max_speed_scale, c.grip_boost_delta,
                "Manual teleop override active (dead-man held).",
                "手动遥控接管中。", c,
                tags=("teleop",),
            )

        # P4: Compliant Object Hand-Off Release FIRST (so owner can ALWAYS retrieve object even at <15% battery!)
        if state.carry.holding_object and state.carry.pull_release_detected:
            return BTDecision(
                BehaviorPriority.P4_AUTODOCK_OR_TACTILE_REFLEX, "EXECUTE_FULL", "compliant_handoff_release",
                0.0, 0.0, 0.0, 0.0,
                f"Compliant hand-off: releasing '{state.carry.object_label}'.",
                "平稳松手交接物体。", c,
                tags=("compliant_release",),
            )
        if c.force_mode == "AUTO_DOCK":
            return BTDecision(
                BehaviorPriority.P4_AUTODOCK_OR_TACTILE_REFLEX, "AUTO_DOCK", "auto_dock_rth",
                0.35 * c.max_speed_scale, 0.0, c.max_speed_scale, c.grip_boost_delta,
                f"Battery low ({state.battery_soc_pct:.0f}%) — returning to charging dock.",
                "电量低，自动返回充电座。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
                tags=("auto_dock",),
            )

        # P5: Explicit User Command (Owner vs Guest Auth + Motion Gate + Carry Lock + Clearance Degradation)
        if user_cmd is not None:
            skill = user_cmd.skill_or_action.lower().strip()
            if user_cmd.caller_role != "owner" and self.capabilities.requires_owner_auth(skill):
                return BTDecision(
                    BehaviorPriority.P5_USER_COMMAND, "REJECTED", "stand_idle", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"Guest caller denied protected command '{skill}' — owner authorization required.",
                    f"访客无权执行受保护指令（{skill}），需主人授权。", c,
                    denied_command_id=user_cmd.command_id,
                    tags=("guest_auth_denied",),
                )
            if skill == "wrist_inspect" and not c.allow_camera_and_mic_recording:
                return BTDecision(
                    BehaviorPriority.P5_USER_COMMAND, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    "Camera inspection blocked in private geofenced room or Privacy Mode.",
                    "私密房间或隐私模式下禁止相机检测。", c,
                    denied_command_id=user_cmd.command_id,
                    tags=("camera_geofence_blocked",),
                )
            if (not c.allow_motion) and (skill not in self.STATIONARY_SAFE_SKILLS):
                return BTDecision(
                    BehaviorPriority.P5_USER_COMMAND, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"Motion blocked by close proximity/safety constraint — rejecting '{skill}'.",
                    f"近距离或安全约束已锁定移动，拒绝执行 {skill}。", c,
                    denied_command_id=user_cmd.command_id,
                    tags=("motion_blocked",),
                )
            if skill in self.matrix.DYNAMIC_HIGH_ENERGY_SKILLS and not c.allow_dynamic_kicks_and_jumps:
                if (
                    skill == "hayyaa"
                    and c.allow_motion
                    and c.max_speed_scale > 0.0
                    and (not state.carry.holding_object)
                    and (not state.wet_floor_detected)
                    and (not state.quiet_hours_active)
                    and state.peak_motor_temp_c < 90.0
                ):
                    return BTDecision(
                        BehaviorPriority.P5_USER_COMMAND, "EXECUTE_REDUCED", "guard", 0.0, 0.0, c.max_speed_scale, c.grip_boost_delta,
                        "Tight space/safety constraint — degrading 'hayyaa' to compact martial guard.",
                        "受安全约束，哈呀飞腿降级为紧凑防御架势。", c,
                        tags=("degraded_reduced",),
                    )
                return BTDecision(
                    BehaviorPriority.P5_USER_COMMAND, "REJECTED", "stand_idle", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"High-energy skill '{skill}' locked by active safety/carry/wet/quiet constraint.",
                    f"当前安全或持物约束已锁定高动态动作（{skill}）。", c,
                    denied_command_id=user_cmd.command_id,
                    tags=("dynamic_locked",),
                )
            return BTDecision(
                BehaviorPriority.P5_USER_COMMAND, "EXECUTE_FULL", skill,
                user_cmd.vx_mps * c.max_speed_scale, user_cmd.yaw_rps * c.max_speed_scale,
                c.max_speed_scale, c.grip_boost_delta,
                f"Executing user command '{skill}'.",
                f"正在执行指令：{skill}。", c,
                tags=("user_command",),
            )

        # P6: Layer 3 VLA Task (fail-closed on geofence + capability + privacy + motion/dynamic gates)
        if vla_cmd is not None:
            vskill = vla_cmd.skill_or_action.lower().strip()
            if vla_cmd.target_room and vla_cmd.target_room.lower().strip() in private_rooms:
                return BTDecision(
                    BehaviorPriority.P2_GLASS_OR_GEOFENCE_HALT, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"Private room '{vla_cmd.target_room}' is geofenced — refusing VLA entry.",
                    f"私密房间（{vla_cmd.target_room}）受地理围栏保护，拒绝VLA进入。", c,
                    denied_command_id=vla_cmd.command_id,
                    tags=("private_geofence",),
                )
            if (not c.allow_cloud_and_vla) or (not self.capabilities.is_enabled("l3_vla_remote_endpoint")):
                return BTDecision(
                    BehaviorPriority.P6_LAYER3_VLA_TASK, "REJECTED", "stand_idle", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    "Layer 3 VLA blocked (privacy mode or `l3_vla_remote_endpoint: false`).",
                    "隐私模式或未启用远程VLA，已屏蔽操作任务。", c,
                    denied_command_id=vla_cmd.command_id,
                    tags=("vla_gated",),
                )
            if (not c.allow_motion) or (vskill in self.matrix.DYNAMIC_HIGH_ENERGY_SKILLS and not c.allow_dynamic_kicks_and_jumps):
                return BTDecision(
                    BehaviorPriority.P6_LAYER3_VLA_TASK, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"Layer 3 VLA task '{vskill}' blocked by L2 safety constraint.",
                    "二层安全约束已阻止当前VLA任务。", c,
                    denied_command_id=vla_cmd.command_id,
                    tags=("vla_safety_blocked",),
                )
            return BTDecision(
                BehaviorPriority.P6_LAYER3_VLA_TASK, "VLA_TASK", vskill,
                vla_cmd.vx_mps * c.max_speed_scale, vla_cmd.yaw_rps * c.max_speed_scale,
                c.max_speed_scale, c.grip_boost_delta,
                f"Running Layer 3 VLA task '{vskill}' under L2 safety supervision.",
                f"在二层安全监管下执行操作任务：{vskill}。", c,
                tags=("vla_task",),
            )

        # P7: Layer 4 Homeostatic Free-Will Idle Proposal (fail-closed on geofence + capability + safety + quiet hours)
        if free_will_cmd is not None:
            fskill = free_will_cmd.skill_or_action.lower().strip()
            if free_will_cmd.target_room and free_will_cmd.target_room.lower().strip() in private_rooms:
                return BTDecision(
                    BehaviorPriority.P2_GLASS_OR_GEOFENCE_HALT, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"Private room '{free_will_cmd.target_room}' is geofenced — refusing free-will entry.",
                    f"私密房间（{free_will_cmd.target_room}）受地理围栏保护，拒绝自由巡航进入。", c,
                    denied_command_id=free_will_cmd.command_id,
                    tags=("private_geofence",),
                )
            if (
                (not self.capabilities.is_enabled("l4_autonomous_free_will"))
                or (not c.allow_free_roam)
                or (not c.allow_motion)
                or (fskill in self.matrix.DYNAMIC_HIGH_ENERGY_SKILLS and not c.allow_dynamic_kicks_and_jumps)
            ):
                return BTDecision(
                    BehaviorPriority.P7_LAYER4_FREE_WILL, "STAND_IDLE", "stand_idle", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    "Free-roam suppressed (disabled / quiet hours / low battery / safety / geofence).",
                    "当前状态已暂停自由巡航。", c,
                    denied_command_id=free_will_cmd.command_id,
                    tags=("free_roam_suppressed",),
                )
            return BTDecision(
                BehaviorPriority.P7_LAYER4_FREE_WILL, "FREE_WILL", fskill,
                free_will_cmd.vx_mps * c.max_speed_scale, free_will_cmd.yaw_rps * c.max_speed_scale,
                c.max_speed_scale, c.grip_boost_delta,
                f"Autonomous free-will action '{fskill}'.",
                f"自主活动：{fskill}。", c,
                tags=("free_will",),
            )

        # P8: Safe Social Touch Reflex or Stand Idle
        if c.social_reflex_action:
            return BTDecision(
                BehaviorPriority.P8_STAND_IDLE, "EXECUTE_FULL", c.social_reflex_action, 0.0, 0.0, c.max_speed_scale, c.grip_boost_delta,
                f"Friendly touch reflex -> '{c.social_reflex_action}'.",
                f"轻触互动反馈：{c.social_reflex_action}。", c,
                tags=("social_touch_reflex",),
            )

        return BTDecision(
            BehaviorPriority.P8_STAND_IDLE, "STAND_IDLE", "stand_idle", 0.0, 0.0, c.max_speed_scale, c.grip_boost_delta,
            "Nominal stand idle.", "待机站立。", c,
        )
