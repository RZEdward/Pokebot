"""Layer 2 Deterministic Priority Behavior Tree & Command Arbiter (`behavior_tree.py`).

Enforces a non-bypassable safety & ownership priority hierarchy across all 5 layers:
  P0: E-Stop / Watchdog / Stale Critical Sensor / Charger-Plugged Drive-Inhibit
  P1: Fall Recovery / Critical Thermal Cooldown Latch / Critical Battery (<5%)
  P2: Clear Glass Hazard Halt / Private Room Geofence Enforcement
  P3: Manual Teleop Override (with strict 250 ms dead-man switch)
  P4: Low-Battery Auto-Dock (<15%) / Carry-Object Tactile Slip Reflex
  P5: Explicit User Command (Owner vs Guest auth, Privacy, Quiet Hours, Carry-Lock, Clearance)
  P6: Layer 3 VLA Manipulation / Wrist-Inspection Task (gated by capabilities + privacy + safety)
  P7: Layer 4 Homeostatic Free-Will Idle Proposal (suppressed in quiet hours / low batt / privacy)
  P8: Safe Stand Idle (or Social Touch Reflex when safe)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum

from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.event_bus import RuntimeEventBus
from pokebot_runtime.sensor_fusion import WorldState
from pokebot_runtime.stimulus_matrix import StimulusConstraints, StimulusResponseMatrix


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
    skill_or_action: str  # e.g. "hayyaa", "wave", "walk_omni", "auto_dock", "battery_swap_park", "vla_fetch"
    layer_origin: str = "USER"  # USER | LAYER3_VLA | LAYER4_FREE_WILL
    caller_role: str = "owner"  # "owner" | "guest"
    target_room: str | None = None
    vx_mps: float = 0.0
    yaw_rps: float = 0.0


@dataclass(frozen=True)
class BTDecision:
    priority: BehaviorPriority
    mode: str  # ESTOP | DAMPED_STOP | CHARGING_INHIBIT | FALL_GETUP | GLASS_HALT | TELEOP | AUTO_DOCK | EXECUTE_FULL | EXECUTE_REDUCED | REJECTED | VLA_TASK | FREE_WILL | STAND_IDLE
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
        # P0: E-Stop, Watchdog/Stale IMU-CAN, Charger Drive-Inhibit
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

        # P1: Fall Recovery
        if c.force_mode == "FALL_GETUP":
            return BTDecision(
                BehaviorPriority.P1_FALL_CRITICAL_FAULT, "FALL_GETUP", "fall_getup", 0.0, 0.0, 0.0, 0.0,
                "Fall detected — triggering safe self-righting recovery gate.",
                "检测到跌倒，触发安全起身恢复流程。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
            )

        # P2: Clear Glass Hazard or Private Room Geofence
        if c.force_mode == "GLASS_HALT":
            return BTDecision(
                BehaviorPriority.P2_GLASS_OR_GEOFENCE_HALT, "GLASS_HALT", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                "Clear glass hazard detected by 60 GHz radar + ToF — halting safely.",
                "前方检测到透明玻璃障碍，立即安全停步。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
            )
        private_rooms = self.capabilities.private_geofence_rooms()
        req_room = (user_cmd.target_room if user_cmd and user_cmd.target_room else state.target_room)
        if req_room and req_room.lower().strip() in private_rooms:
            return BTDecision(
                BehaviorPriority.P2_GLASS_OR_GEOFENCE_HALT, "REJECTED", "stand_halt", 0.0, 0.0, 0.0, c.grip_boost_delta,
                f"Private room '{req_room}' is geofenced — refusing entry.",
                f"私密房间（{req_room}）受地理围栏保护，拒绝进入。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
                tags=("private_geofence",),
            )

        # P3: Manual Teleop Override (with strict 250 ms dead-man switch!)
        if state.teleop.active:
            if state.teleop_deadman_expired:
                return BTDecision(
                    BehaviorPriority.P3_MANUAL_TELEOP, "DAMPED_STOP", "teleop_deadman_stop", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    "Teleop dead-man switch released or >250 ms stale — halting immediately.",
                    "遥控安全开关已松开或超时（>250毫秒），立即停止。", c,
                    tags=("teleop_deadman_stop",),
                )
            vx = state.teleop.vx_mps * c.max_speed_scale
            yaw = state.teleop.yaw_rps * c.max_speed_scale
            skill = state.teleop.requested_action or "teleop_walk"
            return BTDecision(
                BehaviorPriority.P3_MANUAL_TELEOP, "TELEOP", skill, vx, yaw, c.max_speed_scale, c.grip_boost_delta,
                "Manual teleop override active (dead-man held).",
                "手动遥控接管中。", c,
                tags=("teleop",),
            )

        # P4: Low-Battery Auto-Dock (<15%) or Urgent Tactile Carry Slip Reflex
        if c.force_mode == "AUTO_DOCK":
            return BTDecision(
                BehaviorPriority.P4_AUTODOCK_OR_TACTILE_REFLEX, "AUTO_DOCK", "auto_dock_rth",
                0.35 * c.max_speed_scale, 0.0, c.max_speed_scale, c.grip_boost_delta,
                f"Battery low ({state.battery_soc_pct:.0f}%) — returning to charging dock.",
                "电量低，自动返回充电座。", c,
                denied_command_id=user_cmd.command_id if user_cmd else None,
                tags=("auto_dock",),
            )
        if state.carry.holding_object and state.carry.pull_release_detected:
            return BTDecision(
                BehaviorPriority.P4_AUTODOCK_OR_TACTILE_REFLEX, "EXECUTE_FULL", "compliant_handoff_release",
                0.0, 0.0, 0.0, 0.0,
                f"Compliant hand-off: releasing '{state.carry.object_label}'.",
                "平稳松手交接物体。", c,
                tags=("compliant_release",),
            )

        # P5: Explicit User Command (Owner vs Guest Auth + Carry Lock + Clearance Degradation)
        if user_cmd is not None:
            skill = user_cmd.skill_or_action.lower().strip()
            # Owner vs Guest authorization check
            if user_cmd.caller_role != "owner" and self.capabilities.requires_owner_auth(skill):
                return BTDecision(
                    BehaviorPriority.P5_USER_COMMAND, "REJECTED", "stand_idle", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    f"Guest caller denied protected command '{skill}' — owner authorization required.",
                    f"访客无权执行受保护指令（{skill}），需主人授权。", c,
                    denied_command_id=user_cmd.command_id,
                    tags=("guest_auth_denied",),
                )
            # Dynamic kick/jump blocked or reduced when person close / wet floor / carrying object / quiet hours / warm motors
            if skill in self.matrix.DYNAMIC_HIGH_ENERGY_SKILLS and not c.allow_dynamic_kicks_and_jumps:
                if skill == "hayyaa" and (not state.carry.holding_object) and (not state.wet_floor_detected):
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

        # P6: Layer 3 VLA Task (blocked when privacy mode cuts remote VLA or motion disallowed)
        if vla_cmd is not None:
            if not c.allow_cloud_and_vla:
                return BTDecision(
                    BehaviorPriority.P6_LAYER3_VLA_TASK, "REJECTED", "stand_idle", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    "Privacy Mode active — remote VLA task blocked.",
                    "隐私模式下已屏蔽远程VLA操作。", c,
                    denied_command_id=vla_cmd.command_id,
                    tags=("privacy_blocked_vla",),
                )
            return BTDecision(
                BehaviorPriority.P6_LAYER3_VLA_TASK, "VLA_TASK", vla_cmd.skill_or_action,
                vla_cmd.vx_mps * c.max_speed_scale, vla_cmd.yaw_rps * c.max_speed_scale,
                c.max_speed_scale, c.grip_boost_delta,
                f"Running Layer 3 VLA task '{vla_cmd.skill_or_action}' under L2 safety supervision.",
                f"在二层安全监管下执行操作任务：{vla_cmd.skill_or_action}。", c,
                tags=("vla_task",),
            )

        # P7: Layer 4 Homeostatic Free-Will Idle Proposal
        if free_will_cmd is not None:
            if not c.allow_free_roam:
                return BTDecision(
                    BehaviorPriority.P7_LAYER4_FREE_WILL, "STAND_IDLE", "stand_idle", 0.0, 0.0, 0.0, c.grip_boost_delta,
                    "Free-roam suppressed (quiet hours / low battery / geofence).",
                    "当前时段或电量状态已暂停自由巡航。", c,
                    denied_command_id=free_will_cmd.command_id,
                    tags=("free_roam_suppressed",),
                )
            return BTDecision(
                BehaviorPriority.P7_LAYER4_FREE_WILL, "FREE_WILL", free_will_cmd.skill_or_action,
                free_will_cmd.vx_mps * c.max_speed_scale, free_will_cmd.yaw_rps * c.max_speed_scale,
                c.max_speed_scale, c.grip_boost_delta,
                f"Autonomous free-will action '{free_will_cmd.skill_or_action}'.",
                f"自主活动：{free_will_cmd.skill_or_action}。", c,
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
