"""Tests for B2 Layer 0 HAL: MuJoCo HAL, RobStride CAN-FD Codec, Boot POST, BMS/Thermal/Watchdog."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from pokebot_hardware import (
    BMSEstopSupervisor,
    ControlMode,
    JointCommand,
    MuJoCoRobotHAL,
    PowerBMSState,
    RobStrideCANHAL,
    pack_mit_command,
    unpack_mit_feedback,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_XML = REPO_ROOT / "embodiments" / "hitmonlee_v2" / "build" / "hitmonlee_v2_metallic_interactive.xml"


def test_mujoco_hal_boot_post_pass_and_missing_node_abort() -> None:
    hal = MuJoCoRobotHAL(EMB_XML)
    post = hal.run_boot_post()
    assert post.passed is True
    assert post.drive_inhibited is False
    assert len(hal.joint_names) == 34

    # Fault injection: unplug left_knee CAN node -> Boot POST MUST abort!
    hal.inject_offline_joint("left_knee", offline=True)
    post_bad = hal.run_boot_post()
    assert post_bad.passed is False
    assert any((not c.passed) and c.name == "actuators_34dof_ping" for c in post_bad.checks)


def test_charger_drive_inhibit_and_estop_cut() -> None:
    hal = MuJoCoRobotHAL(EMB_XML)
    hal.reset_stand()
    hal.set_bms_state(charger_connected=True)
    obs = hal.apply_command(JointCommand(target_q_rad=hal.neutral_q))
    assert hal.last_safety_action is not None
    assert "CHARGER_DRIVE_INHIBIT" in hal.last_safety_action.fault_codes
    assert hal.last_safety_action.allow_torque is False

    # Clear charger, hit E-stop -> ZERO_TORQUE
    hal.set_bms_state(charger_connected=False)
    hal.trigger_estop("rf_button")
    obs2 = hal.apply_command(JointCommand(target_q_rad=hal.neutral_q))
    assert hal.last_safety_action.forced_mode == ControlMode.ZERO_TORQUE
    assert float(np.max(np.abs(obs2.joints.tau_nm))) == 0.0


def test_thermal_cooldown_hysteresis_regen_ovp_and_watchdog() -> None:
    sup = BMSEstopSupervisor()
    sup.kick_watchdog(1.00)

    # 86 C -> derated
    s1 = sup.evaluate(PowerBMSState(), peak_motor_temp_c=86.0, now_s=1.02)
    assert s1.allow_torque is True and "THERMAL_DERATE_85C" in s1.fault_codes and s1.torque_scale < 0.6

    # 101 C -> latched HARD STOP; stays latched at 80 C until cooled <= 72 C!
    s2 = sup.evaluate(PowerBMSState(), peak_motor_temp_c=101.0, now_s=1.03)
    assert s2.allow_torque is False and "THERMAL_COOLDOWN_LATCH" in s2.fault_codes
    s3 = sup.evaluate(PowerBMSState(), peak_motor_temp_c=80.0, now_s=1.04)
    assert s3.allow_torque is False and "THERMAL_COOLDOWN_LATCH" in s3.fault_codes
    s4 = sup.evaluate(PowerBMSState(), peak_motor_temp_c=71.0, now_s=1.045)
    assert s4.allow_torque is True

    # 57.5 V regen OVP -> torque clamped
    s_ovp = sup.evaluate(PowerBMSState(pack_voltage_v=57.5), peak_motor_temp_c=40.0, now_s=1.046)
    assert "REGEN_OVP_CHOPPER_ACTIVE" in s_ovp.fault_codes and s_ovp.torque_scale <= 0.35

    # > 50 ms watchdog stall -> viscous DAMPED_STOP
    s_wd = sup.evaluate(PowerBMSState(), peak_motor_temp_c=40.0, now_s=1.12)
    assert s_wd.forced_mode == ControlMode.DAMPED_STOP and "WATCHDOG_TIMEOUT" in s_wd.fault_codes


def test_robstride_can_fail_closed_and_mit_codec() -> None:
    with pytest.raises(PermissionError, match="BLOCKED"):
        RobStrideCANHAL(("left_knee",), hardware_enabled=False)

    frame = pack_mit_command(p_rad=1.25, v_rad_s=-2.5, kp=250.0, kd=2.5, tau_nm=18.0)
    assert len(frame) == 8
    # Build synthetic feedback frame (p=1.25, v=-2.5, t=18.0, temp=42.5 C -> 425)
    p_u = int(round((1.25 + 12.5) * 65535 / 25.0))
    v_u = int(round((-2.5 + 44.0) * 4095 / 88.0))
    t_u = int(round((18.0 + 120.0) * 4095 / 240.0))
    fb = bytes([(p_u >> 8) & 0xFF, p_u & 0xFF, (v_u >> 4) & 0xFF, ((v_u & 0xF) << 4) | ((t_u >> 8) & 0xF), t_u & 0xFF, 0, 0x01, 0xA9])
    p, v, t, temp = unpack_mit_feedback(fb)
    assert abs(p - 1.25) < 0.01
    assert abs(v - (-2.5)) < 0.05
    assert abs(t - 18.0) < 0.1
    assert abs(temp - 42.5) < 0.2
