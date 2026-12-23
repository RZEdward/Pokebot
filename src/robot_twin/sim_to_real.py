"""Embodiment-agnostic sim-to-real physics & asymmetric observation realism layer.

Reusable across all 151 Pokebot embodiments (arbitrary DOF count, bipeds, quadrupeds,
fixed-waist or articulated-waist robots, QDD or micro-servo drivetrains):
  - CANLatencyBuffer: configurable 1–2 step control delay (2–4 ms at 500 Hz)
  - ThermalI2tTracker: per-actuator continuous vs peak I²t accumulation & smooth derating
  - IMUSensorModel: Gaussian gyro/accel noise + slow random-walk bias + orientation noise
  - JointImperfectionModel: backlash deadband + viscous/Coulomb drag perturbation
  - AsymmetricObsBuilder: strict separation of deployable hardware actor observations
    (real IMU + encoders + previous action + command, ZERO oracle root height or gravity)
    from privileged critic observations (true COM, height, linear vel, contacts, thermal).
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import mujoco
import numpy as np
from gymnasium import spaces


def _as_joint_array(value: float | Sequence[float] | np.ndarray, n: int, name: str) -> np.ndarray:
    arr = np.asarray(value, dtype=np.float64)
    if arr.ndim == 0:
        arr = np.full(n, float(arr), dtype=np.float64)
    elif arr.shape != (n,):
        raise ValueError(f"{name} must be a scalar or have shape ({n},), got {arr.shape}")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite values")
    return arr


def _quat_multiply(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array(
        [
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        ],
        dtype=np.float64,
    )


def _axis_angle_to_quat(rotvec: np.ndarray) -> np.ndarray:
    angle = float(np.linalg.norm(rotvec))
    if angle < 1e-12:
        q = np.array([1.0, 0.5 * rotvec[0], 0.5 * rotvec[1], 0.5 * rotvec[2]], dtype=np.float64)
        return q / np.linalg.norm(q)
    half = 0.5 * angle
    axis = rotvec / angle
    s = np.sin(half)
    return np.array([np.cos(half), axis[0] * s, axis[1] * s, axis[2] * s], dtype=np.float64)


class CANLatencyBuffer:
    """FIFO control transport delay modeling CAN 2.0B / CAN-FD + FOC loop latency.

    At 500 Hz (``control_dt_s = 0.002``), ``delay_steps = 1`` corresponds to 2 ms and
    ``delay_steps = 2`` corresponds to 4 ms. Optional ``(min_delay_steps, max_delay_steps)``
    enables per-episode latency randomization on :meth:`reset`.
    """

    def __init__(
        self,
        action_dim: int,
        delay_steps: int = 1,
        *,
        min_delay_steps: int | None = None,
        max_delay_steps: int | None = None,
        control_dt_s: float = 0.002,
    ) -> None:
        if action_dim < 1:
            raise ValueError("action_dim must be >= 1")
        if delay_steps < 0:
            raise ValueError("delay_steps must be >= 0")
        if not np.isfinite(control_dt_s) or control_dt_s <= 0.0:
            raise ValueError("control_dt_s must be finite and positive")
        if (min_delay_steps is None) != (max_delay_steps is None):
            raise ValueError("Specify both min_delay_steps and max_delay_steps, or neither")
        if min_delay_steps is not None and max_delay_steps is not None:
            if min_delay_steps < 0 or max_delay_steps < min_delay_steps:
                raise ValueError("Invalid delay randomization bounds")
        self.action_dim = int(action_dim)
        self.default_delay_steps = int(delay_steps)
        self.min_delay_steps = min_delay_steps
        self.max_delay_steps = max_delay_steps
        self.control_dt_s = float(control_dt_s)
        self._active_delay_steps = int(delay_steps)
        self._queue: deque[np.ndarray] = deque()
        self.reset()

    @property
    def active_delay_steps(self) -> int:
        return self._active_delay_steps

    @property
    def latency_ms(self) -> float:
        return self._active_delay_steps * self.control_dt_s * 1000.0

    def reset(
        self,
        initial_action: np.ndarray | None = None,
        rng: np.random.Generator | None = None,
    ) -> None:
        if self.min_delay_steps is not None and self.max_delay_steps is not None:
            if rng is not None:
                self._active_delay_steps = int(
                    rng.integers(self.min_delay_steps, self.max_delay_steps + 1)
                )
            else:
                self._active_delay_steps = self.default_delay_steps
        else:
            self._active_delay_steps = self.default_delay_steps

        if initial_action is None:
            fill = np.zeros(self.action_dim, dtype=np.float64)
        else:
            fill = np.asarray(initial_action, dtype=np.float64).copy()
            if fill.shape != (self.action_dim,) or not np.all(np.isfinite(fill)):
                raise ValueError(f"Expected finite initial_action of shape ({self.action_dim},)")

        self._queue.clear()
        for _ in range(self._active_delay_steps):
            self._queue.append(fill.copy())

    def push_and_pop(self, command: np.ndarray) -> np.ndarray:
        cmd = np.asarray(command, dtype=np.float64)
        if cmd.shape != (self.action_dim,) or not np.all(np.isfinite(cmd)):
            raise ValueError(f"Expected finite command of shape ({self.action_dim},)")
        if self._active_delay_steps == 0:
            return cmd.copy()
        self._queue.append(cmd.copy())
        return self._queue.popleft()

    step = push_and_pop


class ThermalI2tTracker:
    """Per-actuator continuous vs peak I²t thermal accumulation and smooth torque derating.

    Tracks dimensionless thermal overload state ``s >= 0`` per actuator using the
    squared torque ratio ``(|tau| / tau_continuous)^2`` (proportional to winding
    ``I^2 R`` copper loss for a fixed torque constant ``K_t``):
      - Sustained torque ``<= tau_continuous`` never trips derating and cools back to 0.
      - Peak torque bursts accumulate ``I^2 t`` thermal load.
      - Above ``derate_start`` (default 0.6), allowed torque smoothly derates via a
        C¹ cosine ramp from ``tau_peak`` down to ``tau_continuous`` at ``s >= 1.0``.
    """

    def __init__(
        self,
        continuous_torque_nm: float | Sequence[float] | np.ndarray,
        peak_torque_nm: float | Sequence[float] | np.ndarray,
        *,
        i2t_time_constant_s: float | Sequence[float] = 40.0,
        cooling_time_constant_s: float | Sequence[float] = 120.0,
        derate_start: float = 0.6,
        ambient_temp_c: float = 25.0,
        max_winding_temp_c: float = 115.0,
    ) -> None:
        cont = np.asarray(continuous_torque_nm, dtype=np.float64)
        peak = np.asarray(peak_torque_nm, dtype=np.float64)
        if cont.ndim == 0 and peak.ndim == 1:
            cont = np.full(peak.shape[0], float(cont), dtype=np.float64)
        elif peak.ndim == 0 and cont.ndim == 1:
            peak = np.full(cont.shape[0], float(peak), dtype=np.float64)
        elif cont.ndim == 0 and peak.ndim == 0:
            cont = np.array([float(cont)], dtype=np.float64)
            peak = np.array([float(peak)], dtype=np.float64)
        if cont.ndim != 1 or cont.shape != peak.shape or cont.size == 0:
            raise ValueError("continuous_torque_nm and peak_torque_nm must be matching 1D arrays")
        if not (np.all(np.isfinite(cont)) and np.all(np.isfinite(peak))):
            raise ValueError("Torque ratings must be finite")
        if np.any(cont <= 0.0) or np.any(peak < cont):
            raise ValueError("Require 0 < continuous_torque_nm <= peak_torque_nm for every actuator")
        if not (0.0 <= derate_start < 1.0):
            raise ValueError("derate_start must be in [0, 1)")
        if not (np.isfinite(ambient_temp_c) and np.isfinite(max_winding_temp_c)):
            raise ValueError("Temperature limits must be finite")
        if max_winding_temp_c <= ambient_temp_c:
            raise ValueError("max_winding_temp_c must exceed ambient_temp_c")

        self.n_actuators = int(cont.size)
        self.continuous_torque_nm = cont.copy()
        self.peak_torque_nm = peak.copy()
        self.i2t_time_constant_s = _as_joint_array(
            i2t_time_constant_s, self.n_actuators, "i2t_time_constant_s"
        )
        self.cooling_time_constant_s = _as_joint_array(
            cooling_time_constant_s, self.n_actuators, "cooling_time_constant_s"
        )
        if np.any(self.i2t_time_constant_s <= 0.0) or np.any(self.cooling_time_constant_s <= 0.0):
            raise ValueError("Thermal time constants must be strictly positive")
        self.derate_start = float(derate_start)
        self.ambient_temp_c = float(ambient_temp_c)
        self.max_winding_temp_c = float(max_winding_temp_c)
        self._i2t_state = np.zeros(self.n_actuators, dtype=np.float64)

    @classmethod
    def from_actuators_spec(
        cls,
        actuator_models: Sequence[str],
        actuators_spec: Mapping[str, Any],
        **kwargs: Any,
    ) -> ThermalI2tTracker:
        """Build a tracker directly from a Pokebot ``spec/actuators.json`` catalog."""
        catalog = actuators_spec.get("actuators", actuators_spec)
        cont = []
        peak = []
        for model_name in actuator_models:
            entry = catalog.get(model_name)
            if entry is None:
                raise KeyError(f"Actuator model {model_name!r} not found in actuators catalog")
            cont.append(float(entry["rated_torque_nm"]))
            peak.append(float(entry["peak_torque_nm"]))
        return cls(cont, peak, **kwargs)

    def reset(self, initial_state: np.ndarray | None = None) -> None:
        if initial_state is None:
            self._i2t_state.fill(0.0)
        else:
            state = _as_joint_array(initial_state, self.n_actuators, "initial_state")
            self._i2t_state[:] = np.clip(state, 0.0, 1.5)

    def derate_factors(self) -> np.ndarray:
        """Return smooth C¹ peak-headroom factor in [0, 1] (1=full peak, 0=continuous only)."""
        alpha = np.clip(
            (self._i2t_state - self.derate_start) / (1.0 - self.derate_start),
            0.0,
            1.0,
        )
        return 0.5 * (1.0 + np.cos(np.pi * alpha))

    def torque_limits_nm(self) -> np.ndarray:
        """Return current per-actuator allowed torque limits in N·m."""
        headroom = self.peak_torque_nm - self.continuous_torque_nm
        return self.continuous_torque_nm + self.derate_factors() * headroom

    def apply(self, commanded_torque_nm: np.ndarray, dt: float) -> np.ndarray:
        """Clamp commanded torques to current thermal limits and integrate I²t state."""
        if not np.isfinite(dt) or dt < 0.0:
            raise ValueError("dt must be finite and non-negative")
        cmd = _as_joint_array(commanded_torque_nm, self.n_actuators, "commanded_torque_nm")
        limits = self.torque_limits_nm()
        applied = np.clip(cmd, -limits, limits)
        if dt > 0.0:
            load_sq = (applied / self.continuous_torque_nm) ** 2
            heating = np.maximum(load_sq - 1.0, 0.0) * (dt / self.i2t_time_constant_s)
            cooling = np.maximum(1.0 - load_sq, 0.0) * (dt / self.cooling_time_constant_s)
            self._i2t_state = np.clip(self._i2t_state + heating - cooling, 0.0, 1.5)
        return applied

    def thermal_state(self) -> np.ndarray:
        """Return normalized per-actuator I²t thermal state for privileged critic obs."""
        return self._i2t_state.copy()

    def winding_temperatures_c(self) -> np.ndarray:
        """Return estimated per-actuator winding temperatures in Celsius."""
        span = self.max_winding_temp_c - self.ambient_temp_c
        return self.ambient_temp_c + span * np.clip(self._i2t_state, 0.0, 1.2)


@dataclass(frozen=True)
class IMUReading:
    """Realistic onboard IMU measurement bundle (deployable on physical hardware)."""

    gyro_rad_s: np.ndarray
    accel_m_s2: np.ndarray
    quat_wxyz: np.ndarray
    gyro_bias_rad_s: np.ndarray
    accel_bias_m_s2: np.ndarray


class IMUSensorModel:
    """MEMS IMU realism model: white noise, random-walk bias, and AHRS orientation noise."""

    def __init__(
        self,
        *,
        gyro_noise_std_rad_s: float = 0.015,
        accel_noise_std_m_s2: float = 0.08,
        gyro_bias_init_std_rad_s: float = 0.005,
        accel_bias_init_std_m_s2: float = 0.05,
        gyro_bias_rw_std_rad_s_sqrt_hz: float = 0.001,
        accel_bias_rw_std_m_s2_sqrt_hz: float = 0.005,
        orientation_noise_std_rad: float = 0.01,
        seed: int | None = None,
    ) -> None:
        stds = (
            gyro_noise_std_rad_s,
            accel_noise_std_m_s2,
            gyro_bias_init_std_rad_s,
            accel_bias_init_std_m_s2,
            gyro_bias_rw_std_rad_s_sqrt_hz,
            accel_bias_rw_std_m_s2_sqrt_hz,
            orientation_noise_std_rad,
        )
        if any(not np.isfinite(s) or s < 0.0 for s in stds):
            raise ValueError("All IMU noise/bias standard deviations must be finite and >= 0")
        self.gyro_noise_std_rad_s = float(gyro_noise_std_rad_s)
        self.accel_noise_std_m_s2 = float(accel_noise_std_m_s2)
        self.gyro_bias_init_std_rad_s = float(gyro_bias_init_std_rad_s)
        self.accel_bias_init_std_m_s2 = float(accel_bias_init_std_m_s2)
        self.gyro_bias_rw_std_rad_s_sqrt_hz = float(gyro_bias_rw_std_rad_s_sqrt_hz)
        self.accel_bias_rw_std_m_s2_sqrt_hz = float(accel_bias_rw_std_m_s2_sqrt_hz)
        self.orientation_noise_std_rad = float(orientation_noise_std_rad)
        self._rng = np.random.default_rng(seed)
        self.gyro_bias_rad_s = np.zeros(3, dtype=np.float64)
        self.accel_bias_m_s2 = np.zeros(3, dtype=np.float64)

    def reset(self, rng: np.random.Generator | None = None) -> None:
        gen = rng if rng is not None else self._rng
        self.gyro_bias_rad_s = (
            gen.normal(0.0, self.gyro_bias_init_std_rad_s, size=3)
            if self.gyro_bias_init_std_rad_s > 0.0
            else np.zeros(3, dtype=np.float64)
        )
        self.accel_bias_m_s2 = (
            gen.normal(0.0, self.accel_bias_init_std_m_s2, size=3)
            if self.accel_bias_init_std_m_s2 > 0.0
            else np.zeros(3, dtype=np.float64)
        )

    def sample(
        self,
        true_gyro_rad_s: Sequence[float] | np.ndarray,
        true_accel_m_s2: Sequence[float] | np.ndarray,
        true_quat_wxyz: Sequence[float] | np.ndarray,
        dt: float,
        *,
        rng: np.random.Generator | None = None,
    ) -> IMUReading:
        if not np.isfinite(dt) or dt < 0.0:
            raise ValueError("dt must be finite and non-negative")
        gen = rng if rng is not None else self._rng
        gyro_true = np.asarray(true_gyro_rad_s, dtype=np.float64)
        accel_true = np.asarray(true_accel_m_s2, dtype=np.float64)
        quat_true = np.asarray(true_quat_wxyz, dtype=np.float64)
        if gyro_true.shape != (3,) or accel_true.shape != (3,) or quat_true.shape != (4,):
            raise ValueError("Expected shapes gyro=(3,), accel=(3,), quat=(4,)")

        sqrt_dt = float(np.sqrt(dt))
        if sqrt_dt > 0.0:
            if self.gyro_bias_rw_std_rad_s_sqrt_hz > 0.0:
                self.gyro_bias_rad_s += gen.normal(
                    0.0, self.gyro_bias_rw_std_rad_s_sqrt_hz * sqrt_dt, size=3
                )
            if self.accel_bias_rw_std_m_s2_sqrt_hz > 0.0:
                self.accel_bias_m_s2 += gen.normal(
                    0.0, self.accel_bias_rw_std_m_s2_sqrt_hz * sqrt_dt, size=3
                )

        gyro_meas = gyro_true + self.gyro_bias_rad_s
        if self.gyro_noise_std_rad_s > 0.0:
            gyro_meas = gyro_meas + gen.normal(0.0, self.gyro_noise_std_rad_s, size=3)

        accel_meas = accel_true + self.accel_bias_m_s2
        if self.accel_noise_std_m_s2 > 0.0:
            accel_meas = accel_meas + gen.normal(0.0, self.accel_noise_std_m_s2, size=3)

        q_norm = float(np.linalg.norm(quat_true))
        if q_norm < 1e-12:
            raise ValueError("true_quat_wxyz must have non-zero norm")
        q_unit = quat_true / q_norm
        if self.orientation_noise_std_rad > 0.0:
            delta_rot = gen.normal(0.0, self.orientation_noise_std_rad, size=3)
            q_meas = _quat_multiply(q_unit, _axis_angle_to_quat(delta_rot))
            q_meas /= np.linalg.norm(q_meas)
        else:
            q_meas = q_unit.copy()
        if q_meas[0] < 0.0:
            q_meas = -q_meas

        return IMUReading(
            gyro_rad_s=gyro_meas,
            accel_m_s2=accel_meas,
            quat_wxyz=q_meas,
            gyro_bias_rad_s=self.gyro_bias_rad_s.copy(),
            accel_bias_m_s2=self.accel_bias_m_s2.copy(),
        )

    def read_from_mujoco(
        self,
        model: mujoco.MjModel,
        data: mujoco.MjData,
        dt: float,
        *,
        gyro_sensor: str = "imu_gyro",
        accel_sensor: str = "imu_accel",
        root_body_id: int | None = None,
        rng: np.random.Generator | None = None,
    ) -> IMUReading:
        """Read IMU quantities from MuJoCo sensors (or root body kinematics fallback)."""
        body_id = root_body_id if root_body_id is not None else (1 if model.nbody > 1 else 0)
        rot_world_from_body = data.xmat[body_id].reshape(3, 3)

        gyro_sid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SENSOR, gyro_sensor)
        if gyro_sid >= 0:
            adr = int(model.sensor_adr[gyro_sid])
            true_gyro = data.sensordata[adr : adr + 3].copy()
        else:
            # cvel[:3] is angular velocity in world-oriented COM frame; rotate into body frame.
            true_gyro = rot_world_from_body.T @ data.cvel[body_id, :3]

        accel_sid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SENSOR, accel_sensor)
        if accel_sid >= 0:
            adr = int(model.sensor_adr[accel_sid])
            true_accel = data.sensordata[adr : adr + 3].copy()
        else:
            # Specific force in body frame: R^T * (a_linear_world - g_world).
            lin_acc_world = data.cacc[body_id, 3:6]
            true_accel = rot_world_from_body.T @ (lin_acc_world - model.opt.gravity)

        true_quat = data.xquat[body_id].copy()
        return self.sample(true_gyro, true_accel, true_quat, dt, rng=rng)


class JointImperfectionModel:
    """Models real mechanical joint backlash deadband and viscous/Coulomb drag perturbations."""

    def __init__(
        self,
        n_joints: int,
        *,
        backlash_rad: float | Sequence[float] = 0.004,
        viscous_damping_nms_rad: float | Sequence[float] = 0.05,
        viscous_perturbation_range: tuple[float, float] = (-0.02, 0.05),
        coulomb_friction_nm: float | Sequence[float] = 0.15,
        coulomb_perturbation_range: tuple[float, float] = (-0.05, 0.15),
        stiction_vel_eps_rad_s: float = 0.05,
        seed: int | None = None,
    ) -> None:
        if n_joints < 1:
            raise ValueError("n_joints must be >= 1")
        if not np.isfinite(stiction_vel_eps_rad_s) or stiction_vel_eps_rad_s <= 0.0:
            raise ValueError("stiction_vel_eps_rad_s must be finite and positive")
        if viscous_perturbation_range[0] > viscous_perturbation_range[1]:
            raise ValueError("Invalid viscous_perturbation_range")
        if coulomb_perturbation_range[0] > coulomb_perturbation_range[1]:
            raise ValueError("Invalid coulomb_perturbation_range")

        self.n_joints = int(n_joints)
        self.backlash_rad = _as_joint_array(backlash_rad, self.n_joints, "backlash_rad")
        self.base_viscous_nms_rad = _as_joint_array(
            viscous_damping_nms_rad, self.n_joints, "viscous_damping_nms_rad"
        )
        self.base_coulomb_nm = _as_joint_array(
            coulomb_friction_nm, self.n_joints, "coulomb_friction_nm"
        )
        if (
            np.any(self.backlash_rad < 0.0)
            or np.any(self.base_viscous_nms_rad < 0.0)
            or np.any(self.base_coulomb_nm < 0.0)
        ):
            raise ValueError("Backlash, viscous damping, and Coulomb friction must be >= 0")

        self.viscous_perturbation_range = (
            float(viscous_perturbation_range[0]),
            float(viscous_perturbation_range[1]),
        )
        self.coulomb_perturbation_range = (
            float(coulomb_perturbation_range[0]),
            float(coulomb_perturbation_range[1]),
        )
        self.stiction_vel_eps_rad_s = float(stiction_vel_eps_rad_s)
        self._rng = np.random.default_rng(seed)

        self.effective_viscous_nms_rad = self.base_viscous_nms_rad.copy()
        self.effective_coulomb_nm = self.base_coulomb_nm.copy()
        # Internal gear-mesh contact position in [-half_backlash, +half_backlash].
        self.play_state_rad = np.zeros(self.n_joints, dtype=np.float64)

    def reset(
        self,
        rng: np.random.Generator | None = None,
        *,
        randomize_drag: bool = True,
    ) -> None:
        self.play_state_rad.fill(0.0)
        if not randomize_drag:
            self.effective_viscous_nms_rad = self.base_viscous_nms_rad.copy()
            self.effective_coulomb_nm = self.base_coulomb_nm.copy()
            return
        gen = rng if rng is not None else self._rng
        dv = gen.uniform(*self.viscous_perturbation_range, size=self.n_joints)
        dc = gen.uniform(*self.coulomb_perturbation_range, size=self.n_joints)
        self.effective_viscous_nms_rad = np.maximum(0.0, self.base_viscous_nms_rad + dv)
        self.effective_coulomb_nm = np.maximum(0.0, self.base_coulomb_nm + dc)

    def apply_position_deadband(self, position_error_rad: np.ndarray) -> np.ndarray:
        """Apply symmetric backlash deadband ``sign(e) * max(|e| - b/2, 0)``."""
        err = _as_joint_array(position_error_rad, self.n_joints, "position_error_rad")
        half_b = 0.5 * self.backlash_rad
        return np.sign(err) * np.maximum(np.abs(err) - half_b, 0.0)

    def drag_torque(self, joint_vel_rad_s: np.ndarray) -> np.ndarray:
        """Compute opposing viscous + smooth Coulomb friction drag torque (N·m)."""
        vel = _as_joint_array(joint_vel_rad_s, self.n_joints, "joint_vel_rad_s")
        viscous = self.effective_viscous_nms_rad * vel
        coulomb = self.effective_coulomb_nm * np.tanh(vel / self.stiction_vel_eps_rad_s)
        return viscous + coulomb

    def apply_torque(
        self,
        commanded_torque_nm: np.ndarray,
        joint_vel_rad_s: np.ndarray,
        dt: float = 0.002,
    ) -> np.ndarray:
        """Apply backlash engagement attenuation and subtract viscous/Coulomb drag."""
        if not np.isfinite(dt) or dt < 0.0:
            raise ValueError("dt must be finite and non-negative")
        cmd = _as_joint_array(commanded_torque_nm, self.n_joints, "commanded_torque_nm")
        vel = _as_joint_array(joint_vel_rad_s, self.n_joints, "joint_vel_rad_s")
        half_b = 0.5 * self.backlash_rad

        has_backlash = half_b > 0.0
        engaged = np.ones(self.n_joints, dtype=np.float64)
        if np.any(has_backlash):
            # Advance gear-mesh play from joint motion + small motor take-up along torque sign.
            torque_sign = np.sign(cmd)
            takeup_step = np.where(
                np.abs(cmd) > 1e-6,
                torque_sign * np.maximum(np.abs(vel) * dt, 0.25 * half_b),
                vel * dt,
            )
            self.play_state_rad = np.where(
                has_backlash,
                np.clip(self.play_state_rad + takeup_step, -half_b, half_b),
                0.0,
            )
            # Alignment with driving flank: 0 at opposite flank, 1 when fully engaged on driving flank.
            flank_progress = np.where(
                has_backlash & (np.abs(cmd) > 1e-6),
                (torque_sign * self.play_state_rad + half_b) / np.maximum(self.backlash_rad, 1e-12),
                1.0,
            )
            # Zero torque while strictly traversing opposite half of deadband, smooth engagement near flank.
            engaged = np.where(
                has_backlash & (np.abs(cmd) > 1e-6),
                np.clip((flank_progress - 0.5) * 2.0, 0.0, 1.0),
                1.0,
            )

        transmitted = cmd * engaged
        return transmitted - self.drag_torque(vel)


class AsymmetricObsBuilder:
    """Asymmetric Actor-Critic observation builder for sim-to-real RL deployment.

    - **Actor observation** contains ONLY deployable onboard hardware signals:
      ``[imu_gyro(3), imu_accel(3), imu_quat(4), joint_pos(N), joint_vel(N),
      prev_action(M), velocity_command(3), (optional gait_phase(2))]``.
      Strictly ZERO privileged oracle root height, world linear velocity, noiseless
      gravity, COM, contact forces, or winding thermal state.
    - **Critic observation** appends privileged simulation truth for low-variance
      value estimation:
      ``[actor_obs, root_height_m(1), true_com_m(3), true_root_lin_vel_m_s(3),
      true_root_ang_vel_rad_s(3), contact_forces_n(3*K), thermal_state(M)]``.
    """

    PRIVILEGED_FIELDS: frozenset[str] = frozenset(
        {
            "root_height_m",
            "true_com_m",
            "true_root_lin_vel_m_s",
            "true_root_ang_vel_rad_s",
            "contact_forces_n",
            "thermal_state",
            "oracle_gravity",
        }
    )

    def __init__(
        self,
        n_joints: int,
        n_actions: int | None = None,
        *,
        num_contact_bodies: int = 2,
        include_gait_phase: bool = False,
        encoder_pos_noise_std_rad: float = 0.0,
        encoder_vel_noise_std_rad_s: float = 0.0,
        seed: int | None = None,
    ) -> None:
        if n_joints < 1:
            raise ValueError("n_joints must be >= 1")
        n_act = n_joints if n_actions is None else int(n_actions)
        if n_act < 1:
            raise ValueError("n_actions must be >= 1")
        if num_contact_bodies < 0:
            raise ValueError("num_contact_bodies must be >= 0")
        if encoder_pos_noise_std_rad < 0.0 or encoder_vel_noise_std_rad_s < 0.0:
            raise ValueError("Encoder noise stds must be >= 0")

        self.n_joints = int(n_joints)
        self.n_actions = n_act
        self.num_contact_bodies = int(num_contact_bodies)
        self.include_gait_phase = bool(include_gait_phase)
        self.encoder_pos_noise_std_rad = float(encoder_pos_noise_std_rad)
        self.encoder_vel_noise_std_rad_s = float(encoder_vel_noise_std_rad_s)
        self._rng = np.random.default_rng(seed)

        self.actor_slices: dict[str, slice] = {}
        cursor = 0
        actor_layout: list[tuple[str, int]] = [
            ("imu_gyro_rad_s", 3),
            ("imu_accel_m_s2", 3),
            ("imu_quat_wxyz", 4),
            ("joint_pos_rad", self.n_joints),
            ("joint_vel_rad_s", self.n_joints),
            ("prev_action", self.n_actions),
            ("velocity_command", 3),
        ]
        if self.include_gait_phase:
            actor_layout.append(("gait_phase", 2))
        for field, width in actor_layout:
            self.actor_slices[field] = slice(cursor, cursor + width)
            cursor += width
        self.actor_dim = cursor

        self.critic_slices: dict[str, slice] = dict(self.actor_slices)
        critic_extra_layout: list[tuple[str, int]] = [
            ("root_height_m", 1),
            ("true_com_m", 3),
            ("true_root_lin_vel_m_s", 3),
            ("true_root_ang_vel_rad_s", 3),
            ("contact_forces_n", 3 * self.num_contact_bodies),
            ("thermal_state", self.n_actions),
        ]
        for field, width in critic_extra_layout:
            self.critic_slices[field] = slice(cursor, cursor + width)
            cursor += width
        self.critic_dim = cursor

        self.actor_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(self.actor_dim,), dtype=np.float32
        )
        self.critic_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(self.critic_dim,), dtype=np.float32
        )
        self.observation_space = spaces.Dict(
            {"actor": self.actor_space, "critic": self.critic_space}
        )

    def build_actor_obs(
        self,
        *,
        imu_reading: IMUReading,
        joint_pos_rad: Sequence[float] | np.ndarray,
        joint_vel_rad_s: Sequence[float] | np.ndarray,
        prev_action: Sequence[float] | np.ndarray,
        velocity_command: Sequence[float] | np.ndarray,
        gait_phase: Sequence[float] | np.ndarray | None = None,
        rng: np.random.Generator | None = None,
    ) -> np.ndarray:
        """Build deployable hardware-only actor observation vector (float32)."""
        gen = rng if rng is not None else self._rng
        q = _as_joint_array(joint_pos_rad, self.n_joints, "joint_pos_rad").copy()
        qd = _as_joint_array(joint_vel_rad_s, self.n_joints, "joint_vel_rad_s").copy()
        if self.encoder_pos_noise_std_rad > 0.0:
            q += gen.normal(0.0, self.encoder_pos_noise_std_rad, size=self.n_joints)
        if self.encoder_vel_noise_std_rad_s > 0.0:
            qd += gen.normal(0.0, self.encoder_vel_noise_std_rad_s, size=self.n_joints)
        prev_act = _as_joint_array(prev_action, self.n_actions, "prev_action")
        cmd = _as_joint_array(velocity_command, 3, "velocity_command")

        parts: list[np.ndarray] = [
            np.asarray(imu_reading.gyro_rad_s, dtype=np.float64),
            np.asarray(imu_reading.accel_m_s2, dtype=np.float64),
            np.asarray(imu_reading.quat_wxyz, dtype=np.float64),
            q,
            qd,
            prev_act,
            cmd,
        ]
        if self.include_gait_phase:
            gp = (
                np.zeros(2, dtype=np.float64)
                if gait_phase is None
                else _as_joint_array(gait_phase, 2, "gait_phase")
            )
            parts.append(gp)
        obs = np.concatenate(parts).astype(np.float32)
        if obs.shape != (self.actor_dim,):
            raise ValueError(f"Actor observation dim mismatch: {obs.shape} != ({self.actor_dim},)")
        return obs

    def build_critic_obs(
        self,
        *,
        actor_obs: np.ndarray,
        root_height_m: float,
        true_com_m: Sequence[float] | np.ndarray,
        true_root_lin_vel_m_s: Sequence[float] | np.ndarray,
        true_root_ang_vel_rad_s: Sequence[float] | np.ndarray,
        contact_forces_n: Sequence[float] | np.ndarray,
        thermal_state: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        """Build privileged critic observation vector (float32)."""
        actor = np.asarray(actor_obs, dtype=np.float64)
        if actor.shape != (self.actor_dim,):
            raise ValueError(f"actor_obs must have shape ({self.actor_dim},), got {actor.shape}")
        if not np.isfinite(root_height_m):
            raise ValueError("root_height_m must be finite")
        com = _as_joint_array(true_com_m, 3, "true_com_m")
        lin_vel = _as_joint_array(true_root_lin_vel_m_s, 3, "true_root_lin_vel_m_s")
        ang_vel = _as_joint_array(true_root_ang_vel_rad_s, 3, "true_root_ang_vel_rad_s")
        contacts = (
            np.zeros(0, dtype=np.float64)
            if self.num_contact_bodies == 0
            else _as_joint_array(
                np.asarray(contact_forces_n, dtype=np.float64).ravel(),
                3 * self.num_contact_bodies,
                "contact_forces_n",
            )
        )
        thermal = _as_joint_array(thermal_state, self.n_actions, "thermal_state")
        obs = np.concatenate(
            (actor, np.array([float(root_height_m)]), com, lin_vel, ang_vel, contacts, thermal)
        ).astype(np.float32)
        if obs.shape != (self.critic_dim,):
            raise ValueError(
                f"Critic observation dim mismatch: {obs.shape} != ({self.critic_dim},)"
            )
        return obs

    def build(
        self,
        *,
        imu_reading: IMUReading,
        joint_pos_rad: Sequence[float] | np.ndarray,
        joint_vel_rad_s: Sequence[float] | np.ndarray,
        prev_action: Sequence[float] | np.ndarray,
        velocity_command: Sequence[float] | np.ndarray,
        root_height_m: float,
        true_com_m: Sequence[float] | np.ndarray,
        true_root_lin_vel_m_s: Sequence[float] | np.ndarray,
        true_root_ang_vel_rad_s: Sequence[float] | np.ndarray,
        contact_forces_n: Sequence[float] | np.ndarray,
        thermal_state: Sequence[float] | np.ndarray,
        gait_phase: Sequence[float] | np.ndarray | None = None,
        rng: np.random.Generator | None = None,
    ) -> dict[str, np.ndarray]:
        """Build paired ``{"actor": ..., "critic": ...}`` asymmetric observations."""
        actor = self.build_actor_obs(
            imu_reading=imu_reading,
            joint_pos_rad=joint_pos_rad,
            joint_vel_rad_s=joint_vel_rad_s,
            prev_action=prev_action,
            velocity_command=velocity_command,
            gait_phase=gait_phase,
            rng=rng,
        )
        critic = self.build_critic_obs(
            actor_obs=actor,
            root_height_m=root_height_m,
            true_com_m=true_com_m,
            true_root_lin_vel_m_s=true_root_lin_vel_m_s,
            true_root_ang_vel_rad_s=true_root_ang_vel_rad_s,
            contact_forces_n=contact_forces_n,
            thermal_state=thermal_state,
        )
        return {"actor": actor, "critic": critic}


def extract_contact_forces_from_mujoco(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    contact_body_ids: Sequence[int],
    floor_geom_id: int | None = None,
) -> np.ndarray:
    """Extract net 3D world-frame ground contact forces (N) for specified body IDs."""
    n = len(contact_body_ids)
    forces = np.zeros((n, 3), dtype=np.float64)
    if n == 0:
        return forces.ravel()
    body_to_slot = {int(bid): idx for idx, bid in enumerate(contact_body_ids)}
    wrench = np.zeros(6, dtype=np.float64)
    for i in range(data.ncon):
        con = data.contact[i]
        if floor_geom_id is not None and floor_geom_id >= 0:
            if con.geom1 == floor_geom_id:
                other_body = int(model.geom_bodyid[con.geom2])
                sign = 1.0
            elif con.geom2 == floor_geom_id:
                other_body = int(model.geom_bodyid[con.geom1])
                sign = -1.0
            else:
                continue
            slot = body_to_slot.get(other_body)
            if slot is None:
                continue
        else:
            b1 = int(model.geom_bodyid[con.geom1])
            b2 = int(model.geom_bodyid[con.geom2])
            if b2 in body_to_slot:
                slot = body_to_slot[b2]
                sign = 1.0
            elif b1 in body_to_slot:
                slot = body_to_slot[b1]
                sign = -1.0
            else:
                continue
        mujoco.mj_contactForce(model, data, i, wrench)
        frame = np.asarray(con.frame, dtype=np.float64).reshape(3, 3)
        # con.frame rows are [normal, tangent1, tangent2]; wrench[:3] is in contact frame.
        world_force = frame.T @ (sign * wrench[:3])
        forces[slot] += world_force
    return forces.ravel()
