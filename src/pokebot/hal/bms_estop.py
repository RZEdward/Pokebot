"""Layer 0 BMS, Thermal Cooldown Hysteresis, Regen OVP, Dual-IMU & Watchdog Supervisor (`bms_estop.py`).

Enforces physical electrical, sensor & thermal safety invariants before ANY torque reaches actuators:
  1. Hardware/RF E-Stop (<10 ms cut -> ZERO_TORQUE)
  2. 500 ms Precharge Interlock (blocks torque until bus capacitors precharged)
  3. 54.6 V Weipu Charger-Plugged Drive-Inhibit (blocks walking/standing torque -> 0.0 Nm)
  4. STM32 50 ms Watchdog Heartbeat (fail-closed on timeout OR backward clock jump), stale IMU,
     offline CAN nodes, or excessive dual-IMU disagreement (>10 deg after lever-arm comp) -> DAMPED_STOP
  5. Thermal Cooldown Hysteresis (85 C derate -> 100 C cutoff latch -> refuses restart until < 72 C!)
  6. Critical BMS Low-Voltage / SoC (< 5% or < 41.5 V) -> controlled DAMPED_STOP
  7. 57.0 V Regenerative Braking OVP Chopper Fault (clamps torque to 35% & alerts)
"""

from __future__ import annotations

from dataclasses import dataclass

from pokebot.hal.interface import ControlMode, PowerBMSState


@dataclass(frozen=True)
class SafetyAction:
    allow_torque: bool
    forced_mode: ControlMode | None
    torque_scale: float
    speed_scale: float
    fault_codes: tuple[str, ...]
    operator_message: str


class BMSEstopSupervisor:
    """Deterministic Layer 0 electrical, thermal & watchdog safety gate."""

    def __init__(
        self,
        *,
        watchdog_timeout_s: float = 0.050,
        regen_ovp_v: float = 57.0,
        low_voltage_cutoff_v: float = 41.5,
        thermal_derate_c: float = 85.0,
        thermal_cutoff_c: float = 100.0,
        thermal_resume_c: float = 72.0,
        dual_imu_fault_deg: float = 10.0,
        require_watchdog_kick: bool = False,
    ) -> None:
        self.watchdog_timeout_s = float(watchdog_timeout_s)
        self.regen_ovp_v = float(regen_ovp_v)
        self.low_voltage_cutoff_v = float(low_voltage_cutoff_v)
        self.thermal_derate_c = float(thermal_derate_c)
        self.thermal_cutoff_c = float(thermal_cutoff_c)
        self.thermal_resume_c = float(thermal_resume_c)
        self.dual_imu_fault_deg = float(dual_imu_fault_deg)
        self.require_watchdog_kick = bool(require_watchdog_kick)
        self.thermal_latched_stop: bool = False
        self._last_heartbeat_s: float | None = None

    def kick_watchdog(self, now_s: float) -> None:
        self._last_heartbeat_s = float(now_s)

    def evaluate(
        self,
        bms: PowerBMSState,
        *,
        peak_motor_temp_c: float,
        now_s: float,
        imu_age_s: float = 0.0,
        imu_max_age_s: float = 0.050,
        dual_imu_disagreement_deg: float = 0.0,
        offline_joint_count: int = 0,
    ) -> SafetyAction:
        faults: list[str] = []

        # 1. Hard / RF E-Stop (<10 ms zero-torque cut)
        if bms.estop_active:
            return SafetyAction(
                allow_torque=False,
                forced_mode=ControlMode.ZERO_TORQUE,
                torque_scale=0.0,
                speed_scale=0.0,
                fault_codes=("ESTOP_ACTIVE",),
                operator_message="E-STOP active — bus torque cut to 0 Nm.",
            )

        # 2. Precharge interlock
        if not bms.precharge_ready:
            return SafetyAction(
                allow_torque=False,
                forced_mode=ControlMode.ZERO_TORQUE,
                torque_scale=0.0,
                speed_scale=0.0,
                fault_codes=("PRECHARGE_NOT_READY",),
                operator_message="500 ms precharge interlock active — holding zero torque.",
            )

        # 3. Hardware charger-plugged drive-inhibit (54.6 V Weipu SP21 connector -> 0.0 Nm!)
        if bms.charger_connected:
            return SafetyAction(
                allow_torque=False,
                forced_mode=ControlMode.DAMPED_STOP,
                torque_scale=0.0,
                speed_scale=0.0,
                fault_codes=("CHARGER_DRIVE_INHIBIT",),
                operator_message="Weipu 54.6 V charger plugged in — drive inhibited (0 Nm).",
            )

        # 4. STM32 50 ms control watchdog (fail-closed on timeout, backward clock, or un-kicked when required)
        if self._last_heartbeat_s is None:
            hb_expired = self.require_watchdog_kick
        else:
            dt_hb = float(now_s) - self._last_heartbeat_s
            hb_expired = (dt_hb > self.watchdog_timeout_s) or (dt_hb < -1e-6)

        wd_stale = (not bms.watchdog_ok) or hb_expired
        if wd_stale or imu_age_s > imu_max_age_s or imu_age_s < -1e-6:
            code = "WATCHDOG_TIMEOUT" if wd_stale else "IMU_STALE_TIMEOUT"
            return SafetyAction(
                allow_torque=False,
                forced_mode=ControlMode.DAMPED_STOP,
                torque_scale=0.30,
                speed_scale=0.0,
                fault_codes=(code,),
                operator_message=f"{code} (>50 ms) — entering viscous DAMPED_STOP.",
            )

        # 4b. Offline CAN/DXL node or dual-IMU disagreement fault
        if offline_joint_count > 0 or dual_imu_disagreement_deg > self.dual_imu_fault_deg:
            code = "CAN_NODE_OFFLINE" if offline_joint_count > 0 else "DUAL_IMU_DISAGREEMENT"
            return SafetyAction(
                allow_torque=False,
                forced_mode=ControlMode.DAMPED_STOP,
                torque_scale=0.25,
                speed_scale=0.0,
                fault_codes=(code,),
                operator_message=f"{code} (offline={offline_joint_count}, imu_delta={dual_imu_disagreement_deg:.1f} deg) — DAMPED_STOP.",
            )

        # 5. Thermal cutoff hysteresis latch (100 C stop -> refuses restart until < 72 C!)
        if peak_motor_temp_c >= self.thermal_cutoff_c:
            self.thermal_latched_stop = True
        elif self.thermal_latched_stop and peak_motor_temp_c <= self.thermal_resume_c:
            self.thermal_latched_stop = False

        if self.thermal_latched_stop:
            return SafetyAction(
                allow_torque=False,
                forced_mode=ControlMode.DAMPED_STOP,
                torque_scale=0.25,
                speed_scale=0.0,
                fault_codes=("THERMAL_COOLDOWN_LATCH",),
                operator_message=(
                    f"Thermal cutoff latch active ({peak_motor_temp_c:.1f} C) — "
                    f"refusing restart until cooled below {self.thermal_resume_c:.0f} C."
                ),
            )

        # 6. Critical BMS low-voltage / empty battery
        if bms.pack_voltage_v < self.low_voltage_cutoff_v or bms.soc_pct < 5.0:
            return SafetyAction(
                allow_torque=False,
                forced_mode=ControlMode.DAMPED_STOP,
                torque_scale=0.35,
                speed_scale=0.0,
                fault_codes=("BMS_CRITICAL_LOW_VOLTAGE",),
                operator_message=f"Critical BMS low voltage ({bms.pack_voltage_v:.1f} V / {bms.soc_pct:.0f}%).",
            )

        # 7. Graceful derating conditions (Regen OVP > 57 V, Thermal >= 85 C, Low Battery < 15%)
        torque_scale = 1.0
        speed_scale = 1.0
        if bms.regen_ovp_fault or bms.pack_voltage_v >= self.regen_ovp_v:
            faults.append("REGEN_OVP_CHOPPER_ACTIVE")
            torque_scale = min(torque_scale, 0.35)
            speed_scale = min(speed_scale, 0.40)

        if peak_motor_temp_c >= self.thermal_derate_c:
            faults.append("THERMAL_DERATE_85C")
            torque_scale = min(torque_scale, 0.55)
            speed_scale = min(speed_scale, 0.50)

        if bms.soc_pct < 15.0:
            faults.append("LOW_BATTERY_DERATE")
            speed_scale = min(speed_scale, 0.50)

        msg = "Nominal L0 bus & thermal state." if not faults else f"Derated ({', '.join(faults)})."
        return SafetyAction(
            allow_torque=True,
            forced_mode=None,
            torque_scale=round(torque_scale, 3),
            speed_scale=round(speed_scale, 3),
            fault_codes=tuple(faults),
            operator_message=msg,
        )
