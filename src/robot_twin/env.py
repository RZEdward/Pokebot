"""Robot-neutral MuJoCo stand-balance environment for articulated humanoid MJCFs."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, ClassVar

import gymnasium as gym
import mujoco
import numpy as np
from gymnasium import spaces

from robot_twin.controllers import ankle_upright_pd_target_offsets
from robot_twin.engineering.model_bundle import MANIFEST_NAME, verify_model_bundle
from robot_twin.model_validation import validate_model

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = Path(__file__).with_name("robot_config.json")


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


class HumanoidBalanceEnv(gym.Env[np.ndarray, np.ndarray]):
    """Learn standing balance from proprioception with seeded dynamics variation.

    This task uses a position-target action interface backed by saturated finite-gain
    MuJoCo actuators. It does not claim to model a selected motor/drive train.
    """

    metadata: ClassVar[dict[str, Any]] = {"render_modes": ["human", "rgb_array"], "render_fps": 100}

    def __init__(
        self,
        config_path: Path = CONFIG_PATH,
        render_mode: str | None = None,
        episode_seconds: float | None = None,
        randomize: bool = True,
        control_mode: str = "direct",
        model_bundle: Path | None = None,
    ) -> None:
        super().__init__()
        self.model_bundle_dir: Path | None = None
        self.model_bundle_manifest: dict[str, Any] | None = None
        resolved_input = Path(model_bundle).resolve() if model_bundle is not None else Path(config_path).resolve()
        if model_bundle is not None or (resolved_input.is_dir() and (resolved_input / MANIFEST_NAME).is_file()):
            bundle_dir = resolved_input
            manifest = verify_model_bundle(bundle_dir)
            self.model_bundle_dir = bundle_dir
            self.model_bundle_manifest = manifest
            config_role = manifest["config_files"].get("robot_config")
            if not config_role:
                raise ValueError("Model bundle requires a 'robot_config' role in config_files")
            self.config_path = (bundle_dir / config_role).resolve()
            self.config = load_config(self.config_path)
            self.model_path = (bundle_dir / manifest["model_entrypoint"]).resolve()
        else:
            self.config_path = Path(config_path).resolve()
            self.config = load_config(self.config_path)
            configured_model = Path(self.config["model_path"])
            run_local_model = self.config_path.parent / configured_model
            self.model_path = (
                run_local_model.resolve()
                if run_local_model.is_file()
                else (ROOT / configured_model).resolve()
            )
        if not self.model_path.is_file():
            raise FileNotFoundError(self.model_path)
        if render_mode not in (None, "human", "rgb_array"):
            raise ValueError(f"Unsupported render mode: {render_mode}")
        self.render_mode = render_mode
        self.randomize = randomize
        if control_mode not in ("direct", "ankle_pd_residual"):
            raise ValueError(f"Unsupported control mode: {control_mode}")
        self.control_mode = control_mode
        self.baseline_settings = self.config.get(
            "evaluation_baselines", load_config(CONFIG_PATH).get("evaluation_baselines", {})
        ).get("ankle_upright_pd")
        if control_mode == "ankle_pd_residual" and self.baseline_settings is None:
            raise ValueError("ankle_pd_residual mode requires ankle_upright_pd configuration")
        self.randomization_intensity = 1.0
        self.model = mujoco.MjModel.from_xml_path(str(self.model_path))
        self.validation = validate_model(self.model, self.config)
        self.data = mujoco.MjData(self.model)
        self.dt = self.model.opt.timestep * self.config["control_decimation"]
        self.max_steps = int((episode_seconds or self.config["episode_seconds"]) / self.dt)
        self.push_settings = self.config.get("horizontal_push")
        self.push_schedule: tuple[int, int, np.ndarray] | None = None
        self.push_ticks_applied = 0
        if self.push_settings is not None:
            settings = self.push_settings
            self.push_body = self.model.body(settings["body"]).id
            self.push_probability = float(settings["probability"])
            self.push_force_range = tuple(map(float, settings["force_range_n"]))
            low_force, high_force = self.push_force_range
            time_step = self.model.opt.timestep
            duration = float(settings["duration_s"])
            earliest, latest = map(float, settings["start_range_s"])
            if not (
                self.push_body > 0
                and 0 <= self.push_probability <= 1
                and 0 < low_force <= high_force < math.inf
                and 0 <= earliest <= latest
                and 0 < duration <= self.max_steps * self.dt
                and latest + duration <= self.max_steps * self.dt
            ):
                raise ValueError("Invalid horizontal_push body, probability, force or episode timing")
            self.push_duration_ticks = max(1, round(duration / time_step))
            self.push_start_ticks = (
                math.ceil(earliest / time_step - 1e-9),
                math.floor(latest / time_step + 1e-9),
            )
            low_tick, high_tick = self.push_start_ticks
            if (
                low_tick > high_tick
                or high_tick + self.push_duration_ticks
                > self.max_steps * self.config["control_decimation"]
            ):
                raise ValueError("horizontal_push timing does not fit the physics time grid")
        if "joint_groups" in self.config:
            self.joint_names = [n for group in self.config["joint_groups"].values() for n in group]
        else:
            self.joint_names = [
                mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_JOINT, int(self.model.actuator_trnid[i, 0]))
                for i in range(self.model.nu)
            ]
        if self.model.nu != len(self.joint_names):
            raise ValueError(
                f"Model actuators ({self.model.nu}) != configured joints ({len(self.joint_names)})"
            )
        # Locate root freejoint / root body dynamically so height/pose helpers work across any embodiment.
        self._root_freejoint_id: int | None = None
        self._root_qpos_adr: int = 0
        self._root_qvel_adr: int = 0
        self._root_body_id: int = 1 if self.model.nbody > 1 else 0
        for jid in range(self.model.njnt):
            if self.model.jnt_type[jid] == mujoco.mjtJoint.mjJNT_FREE:
                self._root_freejoint_id = jid
                self._root_qpos_adr = int(self.model.jnt_qposadr[jid])
                self._root_qvel_adr = int(self.model.jnt_dofadr[jid])
                self._root_body_id = int(self.model.jnt_bodyid[jid])
                break
        self.qpos_ids: list[int] = []
        self.qvel_ids: list[int] = []
        self.joint_ranges: list[np.ndarray] = []
        for name in self.joint_names:
            jid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, name)
            if jid < 0:
                raise ValueError(f"Configured joint missing from MJCF: {name}")
            self.qpos_ids.append(int(self.model.jnt_qposadr[jid]))
            self.qvel_ids.append(int(self.model.jnt_dofadr[jid]))
            self.joint_ranges.append(self.model.jnt_range[jid].copy())
        self.torque_position_control = self.config.get("torque_position_control")
        self.actuator_targets = np.asarray(self.model.actuator_ctrlrange, dtype=np.float64)
        # Zero-angle neutral posture is not generally the midpoint of asymmetric joint limits.
        neutral_pose = self.config.get("neutral_joint_positions_rad", {})
        self.neutral_targets = np.clip(
            np.asarray([neutral_pose.get(name, 0.0) for name in self.joint_names]),
            self.actuator_targets[:, 0],
            self.actuator_targets[:, 1],
        )
        self.target_half_ranges = (self.actuator_targets[:, 1] - self.actuator_targets[:, 0]) / 2
        self.action_spans = self.target_half_ranges * 0.35
        self.root_height_offset_m = 0.0
        self.motor_speed_envelope = None
        if self.torque_position_control is not None:
            if control_mode != "direct":
                raise ValueError("Torque position control uses direct motor position actions")
            drives = self.torque_position_control["drives"]
            if set(drives) != set(self.joint_names):
                raise ValueError("Torque position control requires settings for every drive")
            self.actuator_ids = [self.model.actuator(name).id for name in self.joint_names]
            for actuator_id, name in zip(self.actuator_ids, self.joint_names, strict=True):
                if self.model.actuator_trnid[actuator_id, 0] != self.model.joint(name).id:
                    raise ValueError(f"Actuator is not attached to its declared joint: {name}")
            self.reset_key_id = self.model.key(self.torque_position_control["reset_keyframe"]).id
            self.root_height_offset_m = float(self.torque_position_control["root_height_offset_m"])
            self.neutral_targets = self.model.key_qpos[self.reset_key_id, self.qpos_ids].copy()
            self.action_spans, self.motor_kp, self.motor_kd, self.motor_feedforward = np.array(
                [
                    [drives[name][key] for name in self.joint_names]
                    for key in ("action_span_rad", "kp", "kd", "feedforward_nm")
                ],
                dtype=np.float64,
            )
            if (
                not np.all(
                    np.isfinite(
                        [self.action_spans, self.motor_kp, self.motor_kd, self.motor_feedforward]
                    )
                )
                or not np.isfinite(self.root_height_offset_m)
                or np.any(self.action_spans <= 0)
                or np.any(self.motor_kp <= 0)
                or np.any(self.motor_kd < 0)
            ):
                raise ValueError("Invalid torque position controller parameters")
            limited = np.array(
                [self.model.joint(name).limited[0] for name in self.joint_names], dtype=bool
            )
            ranges = np.asarray(self.joint_ranges)[limited]
            neutral = self.neutral_targets[limited]
            spans = self.action_spans[limited]
            if np.any(neutral - spans < ranges[:, 0]) or np.any(neutral + spans > ranges[:, 1]):
                raise ValueError("Motor target span exceeds an MJCF joint range")
            speed_keys = ("rated_speed_rad_s", "no_load_speed_rad_s")
            if any(key in drive for drive in drives.values() for key in speed_keys):
                # This controller takes output-joint speeds and torques directly.
                if not np.all(self.model.actuator_gear[self.actuator_ids] == [1., 0., 0., 0., 0., 0.]):
                    raise ValueError("Motor speed envelope requires unit output-joint transmission")
                if any(key not in drive for drive in drives.values() for key in speed_keys):
                    raise ValueError("Motor speed envelope requires both speed points for every drive")
                rated, no_load = np.asarray(
                    [[drives[name][key] for name in self.joint_names] for key in speed_keys],
                    dtype=np.float64,
                )
                if (not np.isfinite([rated, no_load]).all()
                        or np.any(rated < 0) or np.any(no_load <= rated)):
                    raise ValueError("Invalid motor speed envelope")
                self.motor_speed_envelope = (rated, no_load)
        self.action_space = spaces.Box(-1.0, 1.0, shape=(self.model.nu,), dtype=np.float32)
        # root height, body-frame gravity, global root velocity, joint position/velocity,
        # previous action. No idealized vision/audio observations are fed to policy.
        dim = 1 + 3 + 6 + 3 * self.model.nu
        self.observation_space = spaces.Box(-np.inf, np.inf, shape=(dim,), dtype=np.float32)
        self.base_mass = self.model.body_mass.copy()
        self.base_inertia = self.model.body_inertia.copy()
        self.base_friction = self.model.geom_friction.copy()
        self.base_geom_solref = self.model.geom_solref.copy()
        self.floor_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
        fall_cfg = self.config.get("fall_termination", {})
        self.fall_min_height_m = float(fall_cfg.get("min_height_m", 0.42))
        self.fall_min_upright = float(fall_cfg.get("min_upright", 0.35))
        configured_forbidden = fall_cfg.get("forbidden_ground_contact_bodies")
        if configured_forbidden is not None:
            self.fall_contact_body_ids: set[int] = {
                int(mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, name))
                for name in configured_forbidden
                if mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, name) > 0
            }
        else:
            core_tokens = ("pelvis", "torso", "head", "trunk", "chest")
            self.fall_contact_body_ids = {
                bid
                for bid in range(1, self.model.nbody)
                if any(
                    tok in (mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_BODY, bid) or "").lower()
                    for tok in core_tokens
                )
            }
        self.steps = 0
        self._last_step_unwanted_contact = False
        self.last_action = np.zeros(self.model.nu)
        self.last_randomization: dict[str, float] = {}
        self._renderer = None
        self._viewer = None
        self._render_options = mujoco.MjvOption()
        mujoco.mjv_defaultOption(self._render_options)
        self._render_options.geomgroup[3] = 0
        self._render_options.sitegroup[:] = 0

    def set_randomization_intensity(self, intensity: float) -> None:
        """Set curriculum progress in [0, 1]; zero is the nominal design case."""
        if not np.isfinite(intensity):
            raise ValueError("Randomization intensity must be finite")
        self.randomization_intensity = float(np.clip(intensity, 0.0, 1.0))

    def _sample_range(
        self, bounds: list[float], baseline: float, size: int | tuple[int, ...] | None = None
    ):
        scale = self.randomization_intensity
        low = baseline + (bounds[0] - baseline) * scale
        high = baseline + (bounds[1] - baseline) * scale
        if size is None:
            return self.np_random.uniform(low, high)
        return self.np_random.uniform(low, high, size=size)

    def reset(self, *, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        mujoco.mj_resetData(self.model, self.data)
        rng = self.np_random
        randomization = self.config["randomization"]
        if self.randomize:
            nominal_surface = self.config["surfaces"]["nominal"]
            mass_scale = float(self._sample_range(randomization["mass_scale"], 1.0))
            friction = float(
                self._sample_range(randomization["friction"], nominal_surface["friction"])
            )
            slope_x, slope_y = self._sample_range(randomization["slope_deg"], 0.0, size=2)
            redistribute = self._sample_range(
                randomization["episode_mass_redistribution_scale"],
                1.0,
                size=self.model.nbody,
            )
        else:
            mass_scale, friction, slope_x, slope_y = (
                1.0,
                self.config["surfaces"]["nominal"]["friction"],
                0.0,
                0.0,
            )
            redistribute = np.ones(self.model.nbody)
        redistribute[0] = 1.0
        redistributed_mass = self.base_mass * redistribute
        total_ratio = mass_scale * self.base_mass.sum() / max(redistributed_mass.sum(), 1e-9)
        self.model.body_mass[:] = redistributed_mass * total_ratio
        link_ratio = np.divide(
            self.model.body_mass,
            self.base_mass,
            out=np.ones_like(self.base_mass),
            where=self.base_mass > 0,
        )
        self.model.body_inertia[:] = self.base_inertia * link_ratio[:, None]
        self.model.geom_friction[:] = self.base_friction
        self.model.geom_solref[:] = self.base_geom_solref
        self.model.geom_friction[self.floor_id, 0] = friction
        compliance = (
            float(
                self._sample_range(
                    randomization["compliance_m"],
                    self.config["surfaces"]["nominal"]["compliance_m"],
                )
            )
            if self.randomize
            else self.config["surfaces"]["nominal"]["compliance_m"]
        )
        self.model.geom_solref[self.floor_id, 0] = math.sqrt(compliance / 9.81)
        self.model.opt.gravity[:] = [
            9.81 * math.sin(math.radians(slope_x)),
            -9.81 * math.sin(math.radians(slope_y)),
            -9.81 * math.cos(math.radians(slope_x)) * math.cos(math.radians(slope_y)),
        ]
        mujoco.mj_setConst(self.model, self.data)
        if self.torque_position_control is not None:
            # The ball joints and passive ankles must begin in a closed configuration.
            mujoco.mj_resetDataKeyframe(self.model, self.data, self.reset_key_id)
            self._write_motor_torque(self.neutral_targets)
        else:
            q0 = self._root_qpos_adr
            self.data.qpos[q0 : q0 + 3] = [0, 0, self.config["base_height_m"]]
            self.data.qpos[q0 + 3 : q0 + 7] = [1, 0, 0, 0]
            for qpos_id, target in zip(self.qpos_ids, self.neutral_targets, strict=True):
                self.data.qpos[qpos_id] = target
            self.data.ctrl[:] = self.neutral_targets
        if self.randomize:
            q0 = self._root_qpos_adr
            v0 = self._root_qvel_adr
            tilt = self._tilt_quat(
                rng.uniform(-0.055, 0.055) * self.randomization_intensity,
                rng.uniform(-0.055, 0.055) * self.randomization_intensity,
            )
            if self.torque_position_control is not None:
                # Preserve keyframe base orientation/position while applying rigid-body
                # initial-state perturbations (keeps closed-loop linkages intact).
                tilted = np.empty(4, dtype=np.float64)
                mujoco.mju_mulQuat(tilted, self.data.qpos[q0 + 3 : q0 + 7], tilt)
                self.data.qpos[q0 + 3 : q0 + 7] = tilted
                self.data.qpos[q0 : q0 + 2] += (
                    rng.uniform(-0.015, 0.015, size=2) * self.randomization_intensity
                )
            else:
                self.data.qpos[q0 + 3 : q0 + 7] = tilt
                self.data.qpos[q0 : q0 + 2] = (
                    rng.uniform(-0.015, 0.015, size=2) * self.randomization_intensity
                )
            if self.torque_position_control is None or self.model.neq == 0:
                perturbation = (
                    rng.uniform(-0.025, 0.025, size=self.model.nu) * self.randomization_intensity
                )
                for index, (low, high) in enumerate(self.joint_ranges):
                    qpos_id = self.qpos_ids[index]
                    if high > low:
                        margin = min(0.01, 0.02 * (high - low))
                        self.data.qpos[qpos_id] = np.clip(
                            self.data.qpos[qpos_id] + perturbation[index],
                            low + margin,
                            high - margin,
                        )
                    else:
                        self.data.qpos[qpos_id] = self.data.qpos[qpos_id] + perturbation[index]
                self.data.qvel[:] = (
                    rng.normal(0, 0.015, size=self.model.nv) * self.randomization_intensity
                )
            else:
                # Closed-loop mechanism (model.neq > 0): perturb rigid-body root velocity
                # without violating internal equality-constrained passive linkage closures.
                self.data.qvel[v0 : v0 + 6] += (
                    rng.normal(0, 0.015, size=6) * self.randomization_intensity
                )
            if self.torque_position_control is not None:
                self._write_motor_torque(self.neutral_targets)
        mujoco.mj_forward(self.model, self.data)
        self.steps = 0
        self._last_step_unwanted_contact = False
        self.last_action[:] = 0
        self.push_schedule = None
        self.push_ticks_applied = 0
        if self.push_settings is not None and rng.random() < self.push_probability:
            start = int(rng.integers(*self.push_start_ticks, endpoint=True))
            force = rng.uniform(*self.push_force_range)
            heading = rng.uniform(-math.pi, math.pi)
            horizontal = force * np.asarray([math.cos(heading), math.sin(heading)])
            self.push_schedule = (start, start + self.push_duration_ticks, horizontal)
        self.last_randomization = {
            "mass_scale": mass_scale,
            "friction": friction,
            "slope_x_deg": float(slope_x),
            "slope_y_deg": float(slope_y),
            "compliance_m": compliance,
            "randomization_intensity": self.randomization_intensity if self.randomize else 0.0,
        }
        return self._obs(), self._info(0.0)

    @staticmethod
    def _tilt_quat(roll: float, pitch: float) -> np.ndarray:
        cr, sr = math.cos(roll / 2), math.sin(roll / 2)
        cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
        return np.asarray([cr * cp, sr * cp, cr * sp, -sr * sp])

    def step(self, action: np.ndarray):
        a = np.clip(np.asarray(action, dtype=np.float64), -1, 1)
        if a.shape != (self.model.nu,) or not np.all(np.isfinite(a)):
            raise ValueError(f"Expected {self.model.nu} finite normalized actions")
        commanded_action = a
        if self.control_mode == "ankle_pd_residual":
            baseline_offsets = ankle_upright_pd_target_offsets(self, self.baseline_settings)
            residual_scale = self.baseline_settings["residual_scale"]
            target = (
                self.neutral_targets + baseline_offsets + self.action_spans * residual_scale * a
            )
            self.data.ctrl[:] = np.clip(
                target,
                self.model.actuator_ctrlrange[:, 0],
                self.model.actuator_ctrlrange[:, 1],
            )
            commanded_action = np.clip(
                (self.data.ctrl - self.neutral_targets) / self.action_spans,
                -1.0,
                1.0,
            )
        elif self.torque_position_control is None:
            self.data.ctrl[:] = self.neutral_targets + self.action_spans * commanded_action
        else:
            target = self.neutral_targets + self.action_spans * commanded_action
        decimation = self.config["control_decimation"]
        self._last_step_unwanted_contact = False
        for substep in range(decimation):
            if self.torque_position_control is not None:
                self._write_motor_torque(target)
            tick = self.steps * decimation + substep
            if (
                self.push_schedule is not None
                and self.push_schedule[0] <= tick < self.push_schedule[1]
            ):
                applied = self.data.xfrc_applied[self.push_body, :2]
                original = applied.copy()
                applied[:] = original + self.push_schedule[2]
                try:
                    mujoco.mj_step(self.model, self.data)
                finally:
                    applied[:] = original
                self.push_ticks_applied += 1
            else:
                mujoco.mj_step(self.model, self.data)
            if self._has_unwanted_ground_contact():
                self._last_step_unwanted_contact = True
        self.steps += 1
        q0 = self._root_qpos_adr
        v0 = self._root_qvel_adr
        quat = self.data.qpos[q0 + 3 : q0 + 7]
        rot = np.empty(9)
        mujoco.mju_quat2Mat(rot, quat)
        gravity_body = rot.reshape(3, 3).T @ np.asarray([0, 0, -1.0])
        height = self._root_height()
        upright = float(np.clip(-gravity_body[2], -1, 1))
        xy_speed = float(np.linalg.norm(self.data.qvel[v0 : v0 + 2]))
        action_cost = float(np.mean(commanded_action * commanded_action))
        action_smooth = float(np.mean((commanded_action - self.last_action) ** 2))
        reward = (
            1.0
            + 2.0 * upright
            + 1.2 * np.exp(-(((height - self.config["base_height_m"]) / 0.20) ** 2))
        )
        reward += 0.8 * np.exp(-((np.linalg.norm(self.data.qpos[q0 : q0 + 2]) / 0.25) ** 2))
        reward -= 0.06 * action_cost + 0.04 * action_smooth + 0.08 * min(xy_speed, 5.0)
        self.last_action[:] = commanded_action
        # Fall termination depends strictly on torso/root height, upright tilt, and
        # unwanted core-body ground contacts — never horizontal travel distance.
        fallen = self._is_fallen(height=height, upright=upright)
        if fallen:
            reward -= 2.0
        truncated = self.steps >= self.max_steps
        if self.render_mode == "human":
            self.render()
        return self._obs(), float(reward), bool(fallen), bool(truncated), self._info(float(reward))

    def _has_unwanted_ground_contact(self) -> bool:
        if self.floor_id < 0 or not self.fall_contact_body_ids:
            return False
        for i in range(self.data.ncon):
            con = self.data.contact[i]
            if con.geom1 == self.floor_id:
                other_geom = con.geom2
            elif con.geom2 == self.floor_id:
                other_geom = con.geom1
            else:
                continue
            if int(self.model.geom_bodyid[other_geom]) in self.fall_contact_body_ids:
                return True
        return False

    def _is_fallen(self, height: float | None = None, upright: float | None = None) -> bool:
        if height is None:
            height = self._root_height()
        if upright is None:
            q0 = self._root_qpos_adr
            rot = np.empty(9)
            mujoco.mju_quat2Mat(rot, self.data.qpos[q0 + 3 : q0 + 7])
            upright = float(np.clip(rot.reshape(3, 3)[2, 2], -1.0, 1.0))
        return bool(
            height < self.fall_min_height_m
            or upright < self.fall_min_upright
            or self._last_step_unwanted_contact
            or self._has_unwanted_ground_contact()
        )

    def _write_motor_torque(self, targets: np.ndarray) -> None:
        speed = self.data.qvel[self.qvel_ids]
        torque = (
            self.motor_feedforward
            + self.motor_kp * (targets - self.data.qpos[self.qpos_ids])
            - self.motor_kd * speed
        )
        lower, upper = self.actuator_targets[self.actuator_ids].T
        if self.motor_speed_envelope is not None:
            rated, no_load = self.motor_speed_envelope
            scale = np.clip((no_load - np.abs(speed)) / (no_load - rated), 0., 1.)
            lower = np.where(speed < 0, lower * scale, lower)
            upper = np.where(speed > 0, upper * scale, upper)
        self.data.ctrl[self.actuator_ids] = np.clip(torque, lower, upper)

    def _root_height(self) -> float:
        if self._root_freejoint_id is not None:
            return float(self.data.qpos[self._root_qpos_adr + 2] + self.root_height_offset_m)
        return float(self.data.xpos[self._root_body_id, 2] + self.root_height_offset_m)

    def _obs(self) -> np.ndarray:
        q0 = self._root_qpos_adr
        v0 = self._root_qvel_adr
        rot = np.empty(9)
        mujoco.mju_quat2Mat(rot, self.data.qpos[q0 + 3 : q0 + 7])
        gravity_body = rot.reshape(3, 3).T @ np.asarray([0, 0, -1.0])
        return np.concatenate(
            (
                [self._root_height()],
                gravity_body,
                self.data.qvel[v0 : v0 + 6],
                self.data.qpos[self.qpos_ids],
                self.data.qvel[self.qvel_ids],
                self.last_action,
            )
        ).astype(np.float32)

    def _info(self, reward: float) -> dict[str, Any]:
        q0 = self._root_qpos_adr
        rot = np.empty(9)
        mujoco.mju_quat2Mat(rot, self.data.qpos[q0 + 3 : q0 + 7])
        upright = float(rot.reshape(3, 3)[2, 2])
        height = self._root_height()
        unwanted_contact = bool(
            self._last_step_unwanted_contact or self._has_unwanted_ground_contact()
        )
        info = {
            "reward": reward,
            "root_position": self.data.qpos[q0 : q0 + 3].astype(float).tolist(),
            "root_height_m": height,
            "upright": upright,
            "simulation_time": float(self.data.time),
            "episode_step": self.steps,
            "joint_angles": self.data.qpos[self.qpos_ids].astype(float).tolist(),
            "randomization": self.last_randomization.copy(),
            "fall": bool(
                height < self.fall_min_height_m
                or upright < self.fall_min_upright
                or unwanted_contact
            ),
            "unwanted_ground_contact": unwanted_contact,
        }
        if self.push_settings is not None:
            info["horizontal_push"] = None
            if self.push_schedule is not None:
                start, stop, force = self.push_schedule
                time_step = self.model.opt.timestep
                info["horizontal_push"] = {
                    "start_s": start * time_step,
                    "duration_s": (stop - start) * time_step,
                    "force_xy_n": force.tolist(),
                    "applied_impulse_xy_ns": (force * time_step * self.push_ticks_applied).tolist(),
                }
        return info

    def render(self, camera_name: str = "overview"):
        if self.render_mode == "human":
            if self._viewer is None:
                from mujoco import viewer

                self._viewer = viewer.launch_passive(self.model, self.data)
            if self._viewer.is_running():
                self._viewer.sync()
            return None
        if self.render_mode == "rgb_array":
            if self._renderer is None:
                self._renderer = mujoco.Renderer(self.model, height=720, width=960)
            self._renderer.update_scene(
                self.data, camera=camera_name, scene_option=self._render_options
            )
            return self._renderer.render()
        return None

    def close(self):
        if self._viewer is not None:
            self._viewer.close()
            self._viewer = None
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None
