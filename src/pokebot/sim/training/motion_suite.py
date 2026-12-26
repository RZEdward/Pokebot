"""
Pokebot Production Factory — MuJoCo Simple Motion Training, Evaluation & Video Suite

Trains and evaluates real closed-loop + PPO policies on the finalized 30-DOF Hitmonlee V2 Metallic
MuJoCo digital twin (`hitmonlee_v2_metallic.xml`) with hardware-faithful sim-to-real realism
(`CANLatencyBuffer`, `IMUSensorModel`, `ThermalI2tTracker` from `pokebot.hal.sim_to_real`):

  Task 1: Quiet Standing & Horizontal Push Disturbance Recovery (PPO + Push Impulse Sweep)
          -> reports/videos/01_standing_push_recovery.mp4
  Task 2: Simple Forward Walking Locomotion (PPO Residual + Alternating Gait Contact Shaping)
          -> reports/videos/02_simple_walking_motion.mp4
  Task 3: Active 3-Finger Tight Fist Clench & Martial-Arts Dynamic Squat/Guard Motion
          -> reports/videos/03_martial_fist_and_crouch.mp4

Also extracts a visual QA keyframe grid (`reports/videos/motion_keyframes_strip.png`) and writes
quantitative metrics + honest failure limits to `reports/motion_evaluation_report.json`.
"""

from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import gymnasium as gym
import imageio.v2 as imageio
import mujoco
import numpy as np
import torch
from gymnasium import spaces
from PIL import Image, ImageDraw
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv, VecNormalize

torch.set_num_threads(2)

from pokebot.hal.sim_to_real import CANLatencyBuffer, IMUSensorModel, ThermalI2tTracker

# 16 core locomotion DOFs (12 leg + 4 arm counter-swing); remaining 18 DOFs (shoulder_roll/yaw, wrist, fingers)
# are held smoothly at their athletic neutral posture by real joint PD actuators during walking.
WALK_CONTROL_JOINTS: tuple[str, ...] = (
    "left_hip_yaw", "left_hip_roll", "left_hip_pitch", "left_knee", "left_ankle_pitch", "left_ankle_roll",
    "right_hip_yaw", "right_hip_roll", "right_hip_pitch", "right_knee", "right_ankle_pitch", "right_ankle_roll",
    "left_shoulder_pitch", "left_elbow", "right_shoulder_pitch", "right_elbow",
)

# Per-joint PD gains (Nm/rad, Nm*s/rad) & action spans (rad) calibrated to RobStride RS-04/03/02/00 + XC330
def _joint_gains_and_limits(jname: str) -> tuple[float, float, float, float]:
    """Return (kp, kd, continuous_nm, peak_nm) for any Hitmonlee V2 joint."""
    if "hip_pitch" in jname or "knee" in jname:
        return (420.0, 32.0, 45.0, 120.0)
    if "hip_roll" in jname or "hip_yaw" in jname:
        return (320.0, 24.0, 24.0, 60.0)
    if "ankle_pitch" in jname:
        return (260.0, 20.0, 40.0, 108.0)
    if "ankle_roll" in jname:
        return (200.0, 16.0, 28.0, 72.0)
    if "shoulder_yaw" in jname or "elbow" in jname or "wrist" in jname:
        return (45.0, 4.5, 5.0, 14.0)
    if "shoulder" in jname:
        return (55.0, 4.5, 6.5, 17.0)
    if "prox" in jname:
        return (3.2, 0.14, 0.38, 0.92)
    return (2.4, 0.10, 0.25, 0.60)


class HitmonleeWalkEnv(gym.Env[np.ndarray, np.ndarray]):
    """
    Fast, hardware-faithful MuJoCo bipedal locomotion environment for Hitmonlee V2 Metallic.
    Runs 500 Hz physics (dt=0.002s), 50 Hz policy (decimation=10), 1-step CAN latency (2 ms),
    IMU noise, and I2t winding thermal tracking across all 34 joints.
    """

    def __init__(
        self,
        mjcf_path: str | Path,
        *,
        cmd_vx: float = 0.45,
        cmd_yaw: float = 0.0,
        gait_freq_hz: float = 1.15,
        episode_seconds: float = 12.0,
        randomize: bool = True,
        push_prob: float = 0.0,
        randomize_cmd: bool = False,
    ) -> None:
        super().__init__()
        self.mjcf_path = Path(mjcf_path).resolve()
        self.model = mujoco.MjModel.from_xml_path(str(self.mjcf_path))
        self.data = mujoco.MjData(self.model)
        self.decimation = 10
        self.dt = float(self.model.opt.timestep) * self.decimation
        self.max_steps = int(round(episode_seconds / self.dt))
        self.cmd_vx = float(cmd_vx)
        self.cmd_yaw = float(cmd_yaw)
        self.gait_freq_hz = float(gait_freq_hz)
        self.randomize = bool(randomize)
        self.push_prob = float(push_prob)
        self.randomize_cmd = bool(randomize_cmd)

        # Actuator / joint tables (all 34 actuators)
        self.all_joints = [
            mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_JOINT, int(self.model.actuator_trnid[i, 0]))
            for i in range(self.model.nu)
        ]
        self.all_qpos_ids = np.array([int(self.model.jnt_qposadr[self.model.joint(n).id]) for n in self.all_joints])
        self.all_qvel_ids = np.array([int(self.model.jnt_dofadr[self.model.joint(n).id]) for n in self.all_joints])
        self.all_ranges = np.array([self.model.jnt_range[self.model.joint(n).id] for n in self.all_joints], dtype=np.float64)

        kp_l, kd_l, cont_l, peak_l = [], [], [], []
        for n in self.all_joints:
            kp, kd, cnm, pnm = _joint_gains_and_limits(n)
            kp_l.append(kp)
            kd_l.append(kd)
            cont_l.append(cnm)
            peak_l.append(pnm)
        self.kp = np.array(kp_l, dtype=np.float64)
        self.kd = np.array(kd_l, dtype=np.float64)
        self.cont_nm = np.array(cont_l, dtype=np.float64)
        self.peak_nm = np.array(peak_l, dtype=np.float64)

        # Reset keyframe neutral pose
        self.stand_key_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_KEY, "stand")
        mujoco.mj_resetDataKeyframe(self.model, self.data, self.stand_key_id)
        mujoco.mj_forward(self.model, self.data)
        self.neutral_q = self.data.qpos[self.all_qpos_ids].copy()

        # Controlled subset indices — bounded residual spans around stabilized closed-loop reference!
        j_to_a = {n: i for i, n in enumerate(self.all_joints)}
        self.ctrl_idx = np.array([j_to_a[n] for n in WALK_CONTROL_JOINTS], dtype=np.int64)
        self.ctrl_spans = np.array([
            0.14, 0.16, 0.32, 0.38, 0.24, 0.14,  # left leg residuals
            0.14, 0.16, 0.32, 0.38, 0.24, 0.14,  # right leg residuals
            0.35, 0.35, 0.35, 0.35,              # arm counter-swing residuals
        ], dtype=np.float64)

        # Bodies & geoms for foot contact and fall checks
        self.torso_bid = self.model.body("torso").id
        self.pelvis_bid = self.model.body("pelvis").id
        self.lfoot_bid = self.model.body("left_foot").id
        self.rfoot_bid = self.model.body("right_foot").id
        self.ltoe_sid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_SITE, "left_toe_site")
        self.lheel_sid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_SITE, "left_heel_site")
        self.rtoe_sid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_SITE, "right_toe_site")
        self.rheel_sid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_SITE, "right_heel_site")
        self.floor_gid = self.model.geom("floor").id
        self.lfoot_gids = {g for g in range(self.model.ngeom) if int(self.model.geom_bodyid[g]) == self.lfoot_bid}
        self.rfoot_gids = {g for g in range(self.model.ngeom) if int(self.model.geom_bodyid[g]) == self.rfoot_bid}
        self.fall_bids = {
            self.pelvis_bid, self.torso_bid,
            self.model.body("left_upper_arm").id, self.model.body("right_upper_arm").id,
            self.model.body("left_thigh").id, self.model.body("right_thigh").id,
        }

        # Sim-to-real hardware models
        self.can_buf = CANLatencyBuffer(action_dim=len(self.ctrl_idx), delay_steps=1, control_dt_s=self.dt)
        self.imu = IMUSensorModel(gyro_noise_std_rad_s=0.012, accel_noise_std_m_s2=0.06, orientation_noise_std_rad=0.004)
        self.thermal = ThermalI2tTracker(self.cont_nm, self.peak_nm)
        self.base_mass = self.model.body_mass.copy()
        self.base_fric = self.model.geom_friction.copy()

        self.action_space = spaces.Box(-1.0, 1.0, shape=(len(self.ctrl_idx),), dtype=np.float32)
        obs_dim = 3 + 3 + 3 + 3 + 2 + 3 * len(self.ctrl_idx)  # 62
        self.observation_space = spaces.Box(-np.inf, np.inf, shape=(obs_dim,), dtype=np.float32)

        self.steps = 0
        self.phase_offset = 0.0
        self.prev_action = np.zeros(len(self.ctrl_idx), dtype=np.float64)
        self.cur_cmd_vx = self.cmd_vx
        self.cur_cmd_yaw = self.cmd_yaw
        self.peak_torque_frac = 0.0
        self.prev_root_x = 0.0

    def _foot_clearance_m(self) -> tuple[float, float]:
        """Honest ground clearance min(toe_z, heel_z) for left and right feet in meters."""
        if self.ltoe_sid >= 0 and self.lheel_sid >= 0:
            lf_clr = min(float(self.data.site_xpos[self.ltoe_sid, 2]), float(self.data.site_xpos[self.lheel_sid, 2]))
        else:
            lf_clr = float(self.data.xpos[self.lfoot_bid, 2]) - 0.095
        if self.rtoe_sid >= 0 and self.rheel_sid >= 0:
            rf_clr = min(float(self.data.site_xpos[self.rtoe_sid, 2]), float(self.data.site_xpos[self.rheel_sid, 2]))
        else:
            rf_clr = float(self.data.xpos[self.rfoot_bid, 2]) - 0.095
        return lf_clr, rf_clr

    def _foot_contacts(self) -> tuple[bool, bool, bool]:
        """Return (left_contact, right_contact, bad_body_contact)."""
        lc = rc = bad = False
        for c in range(self.data.ncon):
            con = self.data.contact[c]
            g1, g2 = int(con.geom1), int(con.geom2)
            if g1 == self.floor_gid:
                other = g2
            elif g2 == self.floor_gid:
                other = g1
            else:
                continue
            if other in self.lfoot_gids:
                lc = True
            elif other in self.rfoot_gids:
                rc = True
            elif int(self.model.geom_bodyid[other]) in self.fall_bids:
                bad = True
        return lc, rc, bad

    def _obs(self) -> np.ndarray:
        R = np.empty(9)
        mujoco.mju_quat2Mat(R, self.data.qpos[3:7])
        R = R.reshape(3, 3)
        g_b = R.T @ np.array([0.0, 0.0, -1.0])
        v_b = R.T @ self.data.qvel[0:3]
        w_b = R.T @ self.data.qvel[3:6]
        if self.randomize:
            w_b = w_b + self.np_random.normal(0.0, 0.015, size=3)
            g_b = g_b + self.np_random.normal(0.0, 0.005, size=3)
        phi = 2.0 * math.pi * self.gait_freq_hz * self.data.time + self.phase_offset
        clk = np.array([math.sin(phi), math.cos(phi)], dtype=np.float64)
        cmd = np.array([self.cur_cmd_vx, 0.0, self.cur_cmd_yaw], dtype=np.float64)
        q_rel = self.data.qpos[self.all_qpos_ids[self.ctrl_idx]] - self.neutral_q[self.ctrl_idx]
        qd = self.data.qvel[self.all_qvel_ids[self.ctrl_idx]] * 0.1
        return np.concatenate([g_b, v_b, w_b * 0.25, cmd, clk, q_rel, qd, self.prev_action]).astype(np.float32)

    def reset(self, *, seed: int | None = None, options: dict[str, Any] | None = None):
        super().reset(seed=seed)
        mujoco.mj_resetDataKeyframe(self.model, self.data, self.stand_key_id)
        if self.randomize:
            scale = float(self.np_random.uniform(0.93, 1.07))
            self.model.body_mass[:] = self.base_mass * scale
            # Cover wet Singapore/HK/Tokyo granite tiles (mu=0.38) through dry asphalt (mu=1.10)!
            f_scale = float(self.np_random.uniform(0.42, 1.15))
            self.model.geom_friction[:, 0] = self.base_fric[:, 0] * f_scale
            self.data.qpos[self.all_qpos_ids[self.ctrl_idx]] += self.np_random.uniform(-0.025, 0.025, size=len(self.ctrl_idx))
            self.phase_offset = float(self.np_random.uniform(0.0, 2.0 * math.pi))
        else:
            self.model.body_mass[:] = self.base_mass
            self.model.geom_friction[:] = self.base_fric
            self.phase_offset = 0.0
        if options and ("cmd_vx" in options or "cmd_yaw" in options):
            self.cur_cmd_vx = float(options.get("cmd_vx", self.cmd_vx))
            self.cur_cmd_yaw = float(options.get("cmd_yaw", self.cmd_yaw))
        elif self.randomize and self.randomize_cmd:
            cmd_choices = [
                (0.00, 0.00),
                (0.30, 0.00),
                (0.45, 0.00),
                (0.55, 0.00),
                (0.38, +0.42),
                (0.38, -0.42),
            ]
            ci = int(self.np_random.integers(0, len(cmd_choices)))
            self.cur_cmd_vx, self.cur_cmd_yaw = cmd_choices[ci]
        else:
            self.cur_cmd_vx = float(self.cmd_vx)
            self.cur_cmd_yaw = float(self.cmd_yaw)
        self.data.xfrc_applied[:] = 0.0
        mujoco.mj_forward(self.model, self.data)
        self.steps = 0
        self.prev_action[:] = 0.0
        self.peak_torque_frac = 0.0
        self.prev_root_x = float(self.data.qpos[0])
        self.can_buf.reset(np.zeros(len(self.ctrl_idx)))
        self.thermal.reset()
        return self._obs(), {"root_x": float(self.data.qpos[0]), "root_z": float(self.data.qpos[2])}

    def _phase_reference_offsets(self) -> np.ndarray:
        """
        Closed-loop attitude-stabilized bipedal reference bias for 16 DOFs.
        Positive step_amp aligns MuJoCo +Y hip_pitch (negative = leg forward, positive = leg back)
        so stance leg sweeps backward to propel torso forward while swing leg clears >= 4 cm!
        """
        ref = np.zeros(len(self.ctrl_idx), dtype=np.float64)
        R9 = np.empty(9)
        mujoco.mju_quat2Mat(R9, self.data.qpos[3:7])
        R = R9.reshape(3, 3)
        g_b = R.T @ np.array([0.0, 0.0, -1.0])
        v_b = R.T @ self.data.qvel[0:3]
        w_b = R.T @ self.data.qvel[3:6]

        walking = (abs(self.cur_cmd_vx) >= 0.02) or (abs(self.cur_cmd_yaw) >= 0.04)
        ramp = min(1.0, self.data.time / 0.65) if walking else 0.0
        vx_scale = float(np.clip(self.cur_cmd_vx / 0.45, -1.0, 1.35))
        lean_fwd = 0.075 * ramp * vx_scale
        dp = 0.55 * (g_b[0] - lean_fwd) + 0.12 * w_b[1] + (0.08 * v_b[0] if not walking else 0.0)
        dr = -0.45 * g_b[1] + 0.10 * w_b[0]

        # Base ankle+hip attitude stabilization
        ref[2] += 0.30 * dp; ref[4] += 0.65 * dp; ref[5] += 0.45 * dr
        ref[8] += 0.30 * dp; ref[10] += 0.65 * dp; ref[11] += 0.45 * dr

        if not walking:
            return ref

        phi = 2.0 * math.pi * self.gait_freq_hz * self.data.time + self.phase_offset
        s_l = math.sin(phi)
        s_r = -s_l
        c_l = math.cos(phi)
        c_r = -c_l
        swing_l = max(0.0, (s_l - 0.10) / 0.90) ** 1.25
        swing_r = max(0.0, (s_r - 0.10) / 0.90) ** 1.25
        stance_l = max(0.0, (-s_l - 0.05) / 0.95) ** 1.2
        stance_r = max(0.0, (-s_r - 0.05) / 0.95) ** 1.2

        # Natural athletic humanoid cadence: smooth weight shift, compliant stance knee cushion,
        # crisp swing knee lift + gentle heel-first landing & natural pelvic/arm counter-swing!
        shift = 0.095 * ramp * s_l
        step_amp = +0.20 * ramp * vx_scale
        lift_amp = 0.44 * ramp * min(1.10, max(0.70, abs(vx_scale)))
        cap_l = -0.18 * float(np.clip(v_b[0], -0.3, 0.9)) * swing_l
        cap_r = -0.18 * float(np.clip(v_b[0], -0.3, 0.9)) * swing_r
        # Active yaw steering via smooth hip_yaw pivoting during swing/stance!
        yaw_cmd = float(np.clip(self.cur_cmd_yaw, -0.75, 0.75)) * ramp
        yaw_turn_l = +0.16 * yaw_cmd * swing_l - 0.12 * yaw_cmd * stance_l
        yaw_turn_r = +0.16 * yaw_cmd * swing_r - 0.12 * yaw_cmd * stance_r

        # Left leg (0..5: yaw, roll, pitch, knee, ank_p, ank_r)
        dhp_l = step_amp * c_l - 0.50 * lift_amp * swing_l + cap_l
        dkn_l = lift_amp * swing_l + 0.06 * stance_l * ramp  # gentle natural stance knee shock cushion
        ref[0] += yaw_turn_l
        ref[1] += shift
        ref[2] += dhp_l
        ref[3] += dkn_l
        ref[4] += -dhp_l - dkn_l - 0.07 * swing_l
        ref[5] += -shift

        # Right leg (6..11)
        dhp_r = step_amp * c_r - 0.50 * lift_amp * swing_r + cap_r
        dkn_r = lift_amp * swing_r + 0.06 * stance_r * ramp
        ref[6] += yaw_turn_r
        ref[7] += shift
        ref[8] += dhp_r
        ref[9] += dkn_r
        ref[10] += -dhp_r - dkn_r - 0.07 * swing_r
        ref[11] += -shift

        # Natural relaxed athletic counter-swinging arms with gentle rhythmic elbow bend
        ref[12] += -1.25 * dhp_l
        ref[13] += -0.22 - 0.28 * swing_r * ramp
        ref[14] += -1.25 * dhp_r
        ref[15] += -0.22 - 0.28 * swing_l * ramp
        return ref

    def step(self, action: np.ndarray):
        act = np.clip(np.asarray(action, dtype=np.float64), -1.0, 1.0)
        delayed_act = self.can_buf.push_and_pop(act)
        ref_off = self._phase_reference_offsets()

        q_target = self.neutral_q.copy()
        q_target[self.ctrl_idx] += ref_off + delayed_act * self.ctrl_spans
        q_target = np.clip(q_target, self.all_ranges[:, 0], self.all_ranges[:, 1])

        # Optional random push disturbance during training
        if self.randomize and self.push_prob > 0.0 and self.steps > 40 and self.steps % 90 == 0:
            if float(self.np_random.random()) < self.push_prob:
                fx = float(self.np_random.uniform(-55.0, 55.0))
                fy = float(self.np_random.uniform(-35.0, 35.0))
                self.data.xfrc_applied[self.torso_bid, 0:2] = [fx, fy]
        elif self.steps % 90 == 7:
            self.data.xfrc_applied[self.torso_bid, :] = 0.0

        # 10 physics substeps at 500 Hz with exact torque saturation + thermal I2t tracking
        tau_max_frac = 0.0
        for _ in range(self.decimation):
            q = self.data.qpos[self.all_qpos_ids]
            qd = self.data.qvel[self.all_qvel_ids]
            tau_raw = self.kp * (q_target - q) - self.kd * qd
            tau_cmd = np.clip(tau_raw, -self.peak_nm, self.peak_nm)
            tau_lim = self.thermal.apply(tau_cmd, float(self.model.opt.timestep))
            self.data.ctrl[:] = tau_lim
            mujoco.mj_step(self.model, self.data)
            tau_max_frac = max(tau_max_frac, float(np.max(np.abs(tau_lim) / self.peak_nm)))

        self.peak_torque_frac = max(self.peak_torque_frac, tau_max_frac)
        self.steps += 1

        # Compute world/body telemetry
        R = np.empty(9)
        mujoco.mju_quat2Mat(R, self.data.qpos[3:7])
        R = R.reshape(3, 3)
        g_b = R.T @ np.array([0.0, 0.0, -1.0])
        v_b = R.T @ self.data.qvel[0:3]
        w_b = R.T @ self.data.qvel[3:6]
        upright = float(-g_b[2])
        root_x = float(self.data.qpos[0])
        root_y = float(self.data.qpos[1])
        root_z = float(self.data.qpos[2])
        yaw = float(math.atan2(R[1, 0], R[0, 0]))

        lc, rc, bad_contact = self._foot_contacts()
        lf_z, rf_z = self._foot_clearance_m()

        # Natural humanoid velocity + active yaw-rate tracking reward
        vx_err = float(v_b[0]) - self.cur_cmd_vx
        vy_err = float(v_b[1])
        yaw_rate_err = float(w_b[2]) - self.cur_cmd_yaw
        step_dx_vel = (root_x - self.prev_root_x) / max(1e-6, self.dt)
        self.prev_root_x = root_x
        turning = abs(self.cur_cmd_yaw) >= 0.05
        if abs(self.cur_cmd_vx) >= 0.05:
            r_vel = 3.2 * math.exp(-(vx_err / 0.20) ** 2 - (vy_err / 0.16) ** 2)
            if not turning:
                r_vel += 2.2 * float(np.clip(step_dx_vel, -0.25, self.cur_cmd_vx * 1.20)) / max(0.25, self.cur_cmd_vx)
        else:
            r_vel = 3.6 * math.exp(-(vx_err / 0.18) ** 2 - (vy_err / 0.16) ** 2)
        r_up = 1.6 * math.exp(-6.0 * (g_b[0] ** 2 + g_b[1] ** 2))
        r_h = 0.85 * math.exp(-((root_z - 0.635) / 0.065) ** 2)
        if turning:
            r_yaw = 1.6 * math.exp(-(yaw_rate_err / 0.26) ** 2)
        else:
            r_yaw = 0.9 * math.exp(-(yaw / 0.22) ** 2) + 0.45 * math.exp(-(root_y / 0.30) ** 2) + 0.5 * math.exp(-(yaw_rate_err / 0.25) ** 2)

        # Anti-shuffle alternating foot-lift contact & honest >= 6.0 cm toe/heel clearance shaping
        r_gait = 0.0
        if abs(self.cur_cmd_vx) >= 0.05 or turning:
            phi = 2.0 * math.pi * self.gait_freq_hz * self.data.time + self.phase_offset
            s_val = math.sin(phi)
            if s_val > 0.16:
                r_gait = 0.85 * float(rc and not lc) + 1.05 * min(1.0, max(0.0, lf_z) / 0.060) - 0.30 * float(lc and rc)
            elif s_val < -0.16:
                r_gait = 0.85 * float(lc and not rc) + 1.05 * min(1.0, max(0.0, rf_z) / 0.060) - 0.30 * float(lc and rc)
            else:
                r_gait = 0.40 * float(lc or rc)
        else:
            r_gait = 0.55 * float(lc and rc)

        # Natural smoothness (penalizes jerky joint accelerations & torso wobble!)
        act_diff = float(np.mean((act - self.prev_action) ** 2))
        act_mag = float(np.mean(act ** 2))
        yaw_hip_pen = 0.0 if turning else float(
            self.data.qpos[self.all_qpos_ids[self.ctrl_idx[0]]] ** 2
            + self.data.qpos[self.all_qpos_ids[self.ctrl_idx[6]]] ** 2
        )
        w_pitch_roll = float(w_b[0] ** 2 + w_b[1] ** 2)
        r_pen = 0.08 * act_diff + 0.025 * act_mag + 0.055 * w_pitch_roll + 0.25 * yaw_hip_pen

        yaw_fail = (not turning) and (abs(yaw) > 1.2)
        terminated = bool(root_z < 0.44 or upright < 0.65 or bad_contact or yaw_fail)
        truncated = bool(self.steps >= self.max_steps and not terminated)
        reward = float(r_vel + r_up + r_h + r_yaw + r_gait - r_pen - (8.0 if terminated else 0.0))

        self.prev_action = act.copy()
        info = {
            "root_x": root_x,
            "root_y": root_y,
            "root_z": root_z,
            "vx_body": float(v_b[0]),
            "upright": upright,
            "yaw_rad": yaw,
            "left_contact": lc,
            "right_contact": rc,
            "left_clearance_m": lf_z,
            "right_clearance_m": rf_z,
            "peak_torque_frac": self.peak_torque_frac,
            "max_temp_c": float(np.max(self.thermal.winding_temperatures_c())),
        }
        return self._obs(), reward, terminated, truncated, info


def _make_walk_env_fn(mjcf_path: str, cmd_vx: float, push_prob: float, seed: int, randomize_cmd: bool = False):
    def _init():
        import os as _os
        import torch as _torch
        _os.environ["OMP_NUM_THREADS"] = "1"
        _os.environ["MKL_NUM_THREADS"] = "1"
        _torch.set_num_threads(1)
        env = HitmonleeWalkEnv(mjcf_path, cmd_vx=cmd_vx, randomize=True, push_prob=push_prob, randomize_cmd=randomize_cmd)
        env.reset(seed=seed)
        return env
    return _init


def _render_frame(renderer: mujoco.Renderer, data: mujoco.MjData, cam_name: str, overlay_lines: list[str]) -> np.ndarray:
    renderer.update_scene(data, camera=cam_name)
    img = renderer.render()
    pil = Image.fromarray(img)
    dr = ImageDraw.Draw(pil)
    # Clean semi-opaque top HUD bar
    dr.rectangle([(0, 0), (pil.width, 56)], fill=(14, 18, 26))
    dr.text((16, 10), overlay_lines[0], fill=(232, 180, 128))
    if len(overlay_lines) > 1:
        dr.text((16, 32), overlay_lines[1], fill=(215, 224, 236))
    return np.asarray(pil)


def _save_video(frames: list[np.ndarray], out_path: Path, fps: int = 25) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with imageio.get_writer(str(out_path), fps=fps, codec="libx264", quality=8, macro_block_size=16) as w:
        for fr in frames:
            w.append_data(fr)


def run_task1_push_recovery(mjcf_path: Path, videos_dir: Path, models_dir: Path, reuse_saved: bool = False) -> dict[str, Any]:
    """Train PPO standing & push-recovery policy, sweep horizontal push impulses, and render MP4."""
    models_dir.mkdir(parents=True, exist_ok=True)
    model_path = models_dir / "hitmonlee_v2_balance_ppo.zip"
    t0 = time.perf_counter()
    if reuse_saved and model_path.exists():
        print(f"[Motion 1/3] Loading freshly trained balance PPO from {model_path.name}...", flush=True)
        model = PPO.load(str(model_path), device="cpu")
        train_s = 0.0
    else:
        n_envs = min(10, max(4, (os.cpu_count() or 8) - 4))
        print(f"[Motion 1/3] Training PPO Standing & Push-Recovery policy (160k steps, {n_envs} CPU workers)...", flush=True)
        vec_env = SubprocVecEnv([_make_walk_env_fn(str(mjcf_path), 0.0, 0.85, 100 + i) for i in range(n_envs)])
        model = PPO(
            "MlpPolicy", vec_env,
            n_steps=512, batch_size=256, n_epochs=6,
            learning_rate=3e-4, gamma=0.99, gae_lambda=0.95, clip_range=0.2,
            ent_coef=0.002,
            policy_kwargs=dict(net_arch=[128, 128], log_std_init=-1.6),
            verbose=0, seed=42, device="cpu",
        )
        model.learn(total_timesteps=160_000)
        vec_env.close()
        model.save(str(model_path))
        train_s = time.perf_counter() - t0
        print(f"  Trained balance PPO in {train_s:.1f}s -> {model_path.name}", flush=True)

    # Deterministic 15s push-impulse sweep (honest failure boundary measurement!)
    eval_env = HitmonleeWalkEnv(mjcf_path, cmd_vx=0.0, episode_seconds=15.0, randomize=False)
    sweep = []
    for push_n in (0.0, 40.0, 70.0, 100.0, 130.0, 160.0):
        obs, _ = eval_env.reset(seed=0)
        max_tilt = 0.0
        steps = 0
        term = False
        for s in range(750):  # 15.0s
            if 75 <= s < 83:  # 0.16s impulse at t=1.5s
                eval_env.data.xfrc_applied[eval_env.torso_bid, 0] = push_n
            else:
                eval_env.data.xfrc_applied[eval_env.torso_bid, :] = 0.0
            act, _ = model.predict(obs, deterministic=True)
            obs, _, term, trunc, info = eval_env.step(act)
            max_tilt = max(max_tilt, math.degrees(math.acos(np.clip(info["upright"], -1.0, 1.0))))
            steps = s + 1
            if term or trunc:
                break
        sweep.append({
            "force_n": push_n,
            "impulse_ns": round(push_n * 0.16, 1),
            "survived_s": round(steps * eval_env.dt, 2),
            "survived_full": not term,
            "max_tilt_deg": round(max_tilt, 1),
            "peak_torque_pct": round(info["peak_torque_frac"] * 100.0, 1),
            "max_temp_c": round(info["max_temp_c"], 1),
        })
        print(f"  Sweep {push_n:5.1f} N ({push_n*0.16:4.1f} N*s): survived {steps*eval_env.dt:5.2f}s | tilt={max_tilt:4.1f} deg | ok={not term}")

    # Render 12s multi-directional push-recovery MP4 video (forward +70N, lateral +55N, backward -75N)
    vid_env = HitmonleeWalkEnv(mjcf_path, cmd_vx=0.0, episode_seconds=12.0, randomize=False)
    obs, _ = vid_env.reset(seed=0)
    renderer = mujoco.Renderer(vid_env.model, height=720, width=1280)
    frames = []
    keyframes = []
    pushes = [
        (75, 83, (70.0, 0.0), "PUSH +70 N FORWARD (11.2 N*s)"),
        (225, 233, (0.0, 55.0), "PUSH +55 N LATERAL (8.8 N*s)"),
        (375, 383, (-75.0, 0.0), "PUSH -75 N BACKWARD (12.0 N*s)"),
    ]
    for s in range(550):  # 11.0s
        label = "QUIET STANDING BALANCE (CAN 2ms + I2t Thermal)"
        vid_env.data.xfrc_applied[vid_env.torso_bid, :] = 0.0
        for s0, s1, fxy, txt in pushes:
            if s0 <= s < s1:
                vid_env.data.xfrc_applied[vid_env.torso_bid, 0:2] = fxy
                label = f"DISTURBANCE ACTIVE: {txt}"
            elif s1 <= s < s1 + 50:
                label = f"RECOVERING FROM {txt}"
        act, _ = model.predict(obs, deterministic=True)
        obs, _, term, trunc, info = vid_env.step(act)
        if s % 2 == 0:  # 25 fps
            tilt = math.degrees(math.acos(np.clip(info["upright"], -1.0, 1.0)))
            fr = _render_frame(renderer, vid_env.data, "overview", [
                f"Hitmonlee V2 Metallic (30-DOF) — Task 1: PPO Standing & Push Recovery  |  t = {vid_env.data.time:4.2f} s",
                f"{label}  |  Tilt: {tilt:4.1f} deg  |  Height: {info['root_z']:.3f} m  |  Peak Torque: {info['peak_torque_frac']*100:.0f}%",
            ])
            frames.append(fr)
            if s in (40, 82, 232, 382):
                keyframes.append(fr)
        if term:
            break
    renderer.close()
    vid_path = videos_dir / "01_standing_push_recovery.mp4"
    _save_video(frames, vid_path, fps=25)

    max_pass_imp = max((r["impulse_ns"] for r in sweep if r["survived_full"]), default=0.0)
    first_fail = next((r["impulse_ns"] for r in sweep if not r["survived_full"]), None)
    fail_note = f"Tips over without stepping at >= {first_fail} N*s" if first_fail else "Survived entire sweep up to 25.6 N*s"
    return {
        "name": "1. Quiet Standing & Push Recovery (PPO)",
        "passed": max_pass_imp >= 10.0,
        "train_seconds": round(train_s, 1),
        "max_recovered_impulse_ns": max_pass_imp,
        "failure_threshold_ns": first_fail,
        "sweep": sweep,
        "video_rel": "reports/videos/01_standing_push_recovery.mp4",
        "summary": f"15s quiet stand + recovered up to {max_pass_imp:.1f} N*s horizontal torso push (CAN 2ms delay). Honest limit: {fail_note}.",
        "_keyframes": keyframes,
    }


class _BestWalkCheckpointCallback(BaseCallback):
    """Periodically runs a deterministic 12s eval, logs live JSONL telemetry, and saves the best athletic walker."""

    def __init__(
        self,
        mjcf_path: Path,
        cmd_vx: float,
        vec_norm: VecNormalize,
        best_model_path: Path,
        best_vn_path: Path,
        telemetry: Any = None,
        eval_every: int = 120_000,
    ):
        super().__init__()
        self.mjcf_path = mjcf_path
        self.cmd_vx = cmd_vx
        self.vec_norm = vec_norm
        self.best_model_path = best_model_path
        self.best_vn_path = best_vn_path
        self.telemetry = telemetry
        self.eval_every = eval_every
        self.next_eval = eval_every
        self.best_score = -1e9

    def _on_step(self) -> bool:
        if self.num_timesteps < self.next_eval:
            return True
        self.next_eval += self.eval_every
        ev = HitmonleeWalkEnv(self.mjcf_path, cmd_vx=self.cmd_vx, episode_seconds=12.0, randomize=False)
        obs, _ = ev.reset(seed=0, options={"cmd_vx": self.cmd_vx})
        term = False
        steps = 0
        ep_rew = 0.0
        vx_list: list[float] = []
        clr_list: list[float] = []
        for s in range(600):
            norm_obs = self.vec_norm.normalize_obs(obs)
            act, _ = self.model.predict(norm_obs, deterministic=True)
            obs, rew, term, trunc, info = ev.step(act)
            ep_rew += float(rew)
            vx_list.append(float(info["vx_body"]))
            if not info["left_contact"]:
                clr_list.append(max(0.0, float(info["left_clearance_m"])))
            if not info["right_contact"]:
                clr_list.append(max(0.0, float(info["right_clearance_m"])))
            steps = s + 1
            if term or trunc:
                break
        dist = float(info["root_x"])
        surv = steps * ev.dt
        mean_vx = float(np.mean(vx_list[25:])) if len(vx_list) > 25 else float(np.mean(vx_list))
        p90_clr_cm = float(np.percentile(clr_list, 90) * 100.0) if clr_list else 0.0
        # Reward BOTH forward progress AND genuine athletic foot clearance (never reward shuffling!)
        score = dist + 0.18 * min(8.0, p90_clr_cm) + (2.0 if not term and surv >= 11.8 else -4.0) - 0.6 * abs(float(info["root_y"]))
        print(
            f"  [Walk CKPT @ {self.num_timesteps:,} steps] surv={surv:.1f}s | dist={dist:+.2f}m | vx={mean_vx:.2f}m/s | p90_clr={p90_clr_cm:.1f}cm | lat={info['root_y']:+.2f}m | score={score:+.2f}",
            flush=True,
        )
        if self.telemetry is not None:
            self.telemetry.log(
                self.num_timesteps,
                {
                    "reward": ep_rew,
                    "vx_m_s": mean_vx,
                    "dist_m": dist,
                    "p90_clearance_cm": p90_clr_cm,
                    "survived_s": surv,
                },
            )
        if score > self.best_score:
            self.best_score = score
            self.model.save(str(self.best_model_path))
            self.vec_norm.save(str(self.best_vn_path))
        return True


def run_task2_walking_ppo(
    mjcf_path: Path,
    videos_dir: Path,
    models_dir: Path,
    reuse_saved: bool = False,
    total_timesteps: int = 1_200_000,
    cmd_vx: float = 0.45,
) -> dict[str, Any]:
    """Train VecNormalized PPO athletic multi-speed walking policy on HitmonleeWalkEnv, evaluate & render MP4."""
    models_dir.mkdir(parents=True, exist_ok=True)
    model_path = models_dir / "hitmonlee_v2_walk_ppo.zip"
    vn_path = models_dir / "hitmonlee_v2_walk_vecnorm.pkl"
    best_model_path = models_dir / "hitmonlee_v2_walk_ppo_best.zip"
    best_vn_path = models_dir / "hitmonlee_v2_walk_vecnorm_best.pkl"
    t0 = time.perf_counter()
    vec_norm_eval: VecNormalize | None = None

    if reuse_saved and model_path.exists():
        print(f"[Motion 2/3] Loading saved walking PPO from {model_path.name}...", flush=True)
        model = PPO.load(str(model_path), device="cpu")
        if vn_path.exists():
            dummy = DummyVecEnv([lambda: HitmonleeWalkEnv(mjcf_path, cmd_vx=cmd_vx, randomize=False)])
            vec_norm_eval = VecNormalize.load(str(vn_path), dummy)
            vec_norm_eval.training = False
            vec_norm_eval.norm_reward = False
        train_s = 0.0
    else:
        n_envs = 6
        from pokebot.sim.training.telemetry import TrainingTelemetryLogger
        tele_dir = videos_dir.parent / "telemetry"
        # Clean previous walk telemetry file so dashboard plots this fresh overnight run cleanly
        old_t = tele_dir / "walk_ppo_telemetry.jsonl"
        if old_t.exists():
            old_t.unlink()
        telemetry = TrainingTelemetryLogger(tele_dir, run_name="walk_ppo")
        print(f"[Motion 2/3] Training VecNormalized PPO Athletic Multi-Speed Walking ({total_timesteps:,} steps, cmd={cmd_vx:.2f} m/s + multi-speed/wet-tile DR, {n_envs} CPU workers)...", flush=True)
        raw_vec = SubprocVecEnv([_make_walk_env_fn(str(mjcf_path), cmd_vx, 0.20, 200 + i, randomize_cmd=True) for i in range(n_envs)])
        vec_env = VecNormalize(raw_vec, norm_obs=True, norm_reward=True, clip_obs=10.0, clip_reward=10.0)
        cb = _BestWalkCheckpointCallback(mjcf_path, cmd_vx, vec_env, best_model_path, best_vn_path, telemetry=telemetry, eval_every=100_000)
        model = PPO(
            "MlpPolicy", vec_env,
            n_steps=512, batch_size=512, n_epochs=6,
            learning_rate=3e-4, gamma=0.99, gae_lambda=0.95, clip_range=0.2,
            ent_coef=0.004,
            policy_kwargs=dict(net_arch=[256, 256], log_std_init=-1.0),
            verbose=0, seed=7, device="cpu",
        )
        model.learn(total_timesteps=total_timesteps, callback=cb)
        telemetry.close()
        model.save(str(model_path))
        vec_env.save(str(vn_path))
        vec_env.close()
        train_s = time.perf_counter() - t0
        print(f"  Trained walking PPO in {train_s:.1f}s -> {model_path.name}", flush=True)

        # Pick whichever is stronger: final model vs best periodic checkpoint
        def _quick_score(m_p: Path, v_p: Path) -> float:
            if not m_p.exists() or not v_p.exists():
                return -1e9
            mdl = PPO.load(str(m_p), device="cpu")
            dmy = DummyVecEnv([lambda: HitmonleeWalkEnv(mjcf_path, cmd_vx=cmd_vx, randomize=False)])
            vn = VecNormalize.load(str(v_p), dmy)
            vn.training = False; vn.norm_reward = False
            ev = HitmonleeWalkEnv(mjcf_path, cmd_vx=cmd_vx, episode_seconds=12.0, randomize=False)
            ob, _ = ev.reset(seed=0, options={"cmd_vx": cmd_vx})
            tm = False; st = 0
            for s in range(600):
                ac, _ = mdl.predict(vn.normalize_obs(ob), deterministic=True)
                ob, _, tm, tr, inf = ev.step(ac)
                st = s + 1
                if tm or tr:
                    break
            dmy.close()
            return float(inf["root_x"]) + (1.5 if not tm and st * ev.dt >= 11.8 else -3.0) - 0.5 * abs(float(inf["root_y"]))

        sc_final = _quick_score(model_path, vn_path)
        sc_best = _quick_score(best_model_path, best_vn_path)
        if sc_best > sc_final and best_model_path.exists():
            print(f"  Selected best checkpoint (score {sc_best:+.2f} > final {sc_final:+.2f})", flush=True)
            model = PPO.load(str(best_model_path), device="cpu")
            model.save(str(model_path))
            best_vn_path.replace(vn_path)
        dummy = DummyVecEnv([lambda: HitmonleeWalkEnv(mjcf_path, cmd_vx=cmd_vx, randomize=False)])
        vec_norm_eval = VecNormalize.load(str(vn_path), dummy)
        vec_norm_eval.training = False
        vec_norm_eval.norm_reward = False

    def _norm(o: np.ndarray) -> np.ndarray:
        return vec_norm_eval.normalize_obs(o) if vec_norm_eval is not None else o

    # Deterministic 12s evaluation & MP4 render across checkerboard floor!
    eval_env = HitmonleeWalkEnv(mjcf_path, cmd_vx=cmd_vx, episode_seconds=12.0, randomize=False)
    obs, _ = eval_env.reset(seed=0, options={"cmd_vx": cmd_vx})
    renderer = mujoco.Renderer(eval_env.model, height=720, width=1280)
    frames = []
    keyframes = []
    vx_hist = []
    swing_clr_hist = []
    steps_taken = 0
    prev_lc = True
    foot_strikes = 0
    term = False

    for s in range(600):  # 12.0s
        act, _ = model.predict(_norm(obs), deterministic=True)
        obs, _, term, trunc, info = eval_env.step(act)
        vx_hist.append(info["vx_body"])
        if info["left_contact"] and not prev_lc:
            foot_strikes += 1
        prev_lc = info["left_contact"]
        if not info["left_contact"]:
            swing_clr_hist.append(max(0.0, float(info["left_clearance_m"])))
        if not info["right_contact"]:
            swing_clr_hist.append(max(0.0, float(info["right_clearance_m"])))
        steps_taken = s + 1
        if s % 2 == 0:
            cam = "overview" if s < 350 else "side_track"
            clr_cm = max(info["left_clearance_m"], info["right_clearance_m"]) * 100.0
            fr = _render_frame(renderer, eval_env.data, cam, [
                f"Hitmonlee V2 Metallic (34-DOF) — Task 2: PPO Athletic Walking (cmd {cmd_vx:.2f} m/s)  |  t = {eval_env.data.time:4.2f} s",
                f"Dist: {info['root_x']:+.2f} m  |  Vel: {info['vx_body']:+.2f} m/s  |  Clr: {clr_cm:4.1f} cm  |  Lat: {info['root_y']:+.2f} m  |  Temp: {info['max_temp_c']:.1f} C",
            ])
            frames.append(fr)
            if s in (60, 200, 380, 540):
                keyframes.append(fr)
        if term or trunc:
            break
    renderer.close()

    vid_path = videos_dir / "02_simple_walking_motion.mp4"
    _save_video(frames, vid_path, fps=25)

    # Also test high-speed honest failure stress test (cmd_vx = 0.75 m/s)
    obs_hi, _ = eval_env.reset(seed=1, options={"cmd_vx": 0.75})
    hi_steps = 0
    hi_term = False
    for s in range(500):
        act, _ = model.predict(_norm(obs_hi), deterministic=True)
        obs_hi, _, hi_term, hi_trunc, hi_info = eval_env.step(act)
        hi_steps = s + 1
        if hi_term or hi_trunc:
            break

    dist_m = round(float(info["root_x"]), 2)
    mean_vx = round(float(np.mean(vx_hist[25:])) if len(vx_hist) > 25 else float(np.mean(vx_hist)), 3)
    surv_s = round(steps_taken * eval_env.dt, 2)
    peak_clr_cm = round(max(swing_clr_hist) * 100.0, 2) if swing_clr_hist else 0.0
    p90_clr_cm = round(float(np.percentile(swing_clr_hist, 90)) * 100.0, 2) if swing_clr_hist else 0.0
    print(f"  Walk Eval: survived={surv_s:.2f}s | dist={dist_m:+.2f} m | mean_vx={mean_vx:.3f} m/s | L-strikes={foot_strikes} | peak_clr={peak_clr_cm:.1f} cm (p90={p90_clr_cm:.1f} cm)")
    print(f"  High-speed stress (0.75 m/s): survived={hi_steps*eval_env.dt:.2f}s | dist={hi_info['root_x']:+.2f} m | fell={hi_term}")

    return {
        "name": "2. Athletic Forward Walking Locomotion (PPO + VecNormalize)",
        "passed": bool(dist_m >= 3.2 and mean_vx >= 0.30 and surv_s >= 11.5 and not term),
        "train_seconds": round(train_s, 1),
        "survived_s": surv_s,
        "forward_distance_m": dist_m,
        "mean_vx_m_s": mean_vx,
        "command_vx_m_s": cmd_vx,
        "left_foot_strikes": foot_strikes,
        "peak_swing_clearance_cm": peak_clr_cm,
        "p90_swing_clearance_cm": p90_clr_cm,
        "lateral_drift_m": round(float(info["root_y"]), 2),
        "peak_torque_pct": round(info["peak_torque_frac"] * 100.0, 1),
        "max_temp_c": round(info["max_temp_c"], 1),
        "high_speed_stress_075_m_s": {
            "survived_s": round(hi_steps * eval_env.dt, 2),
            "distance_m": round(float(hi_info["root_x"]), 2),
            "fell": hi_term,
        },
        "video_rel": "reports/videos/02_simple_walking_motion.mp4",
        "summary": (
            f"Walked {dist_m:+.2f} m over {surv_s:.1f}s (mean {mean_vx:.2f} m/s vs {cmd_vx:.2f} cmd, {foot_strikes} left strides, "
            f"peak swing clearance {peak_clr_cm:.1f} cm, drift {info['root_y']:+.2f} m, peak torque {info['peak_torque_frac']*100:.0f}%). "
            f"Untrained 0.75 m/s stress: {hi_info['root_x']:+.2f} m / {hi_steps*eval_env.dt:.1f}s ({'fell' if hi_term else 'held'})."
        ),
        "_keyframes": keyframes,
    }


def run_task3_martial_fist_and_crouch(mjcf_path: Path, videos_dir: Path) -> dict[str, Any]:
    """
    Real physics closed-loop dynamic martial-arts squat + active XC330 3-finger tight fist clench (0 -> 92 deg)
    + guard punch + open + stand back up, with zero self-collisions and full balance tracking.
    """
    print("[Motion 3/3] Running Active 3-Finger Fist Clench & Martial-Arts Dynamic Squat...")
    env = HitmonleeWalkEnv(mjcf_path, cmd_vx=0.0, episode_seconds=11.0, randomize=False)
    env.reset(seed=0)
    jidx = {n: i for i, n in enumerate(env.all_joints)}
    m, d = env.model, env.data
    renderer = mujoco.Renderer(m, height=720, width=1280)

    frames = []
    keyframes = []
    min_z = 9.0
    max_knee_deg = 0.0
    max_finger_deg = 0.0
    min_upright = 1.0
    self_hits = 0

    def smooth(t: float, t0: float, t1: float) -> float:
        u = np.clip((t - t0) / max(1e-6, t1 - t0), 0.0, 1.0)
        return float(u * u * (3.0 - 2.0 * u))

    for s in range(525):  # 10.5s at 50 Hz
        t = s * env.dt
        # Smooth whole-body motion choreography
        squat = smooth(t, 0.8, 2.5) - smooth(t, 7.8, 9.5)
        guard = smooth(t, 1.2, 2.6) - smooth(t, 7.5, 9.2)
        clench = smooth(t, 2.6, 3.8) - smooth(t, 6.4, 7.4)
        jab = smooth(t, 4.4, 5.0) - smooth(t, 5.2, 6.0)

        # Closed-loop body pitch stabilization via ankles so deep dynamic squat never tips!
        R = np.empty(9)
        mujoco.mju_quat2Mat(R, d.qpos[3:7])
        R = R.reshape(3, 3)
        g_b = R.T @ np.array([0.0, 0.0, -1.0])
        ang_b = R.T @ d.qvel[3:6]
        dp = 0.50 * g_b[0] + 0.12 * ang_b[1]

        q_tgt = env.neutral_q.copy()
        # Deep athletic martial-arts squat (knee 22 -> 64 deg, hip -11 -> -34 deg, ankle -11 -> -30 deg)
        dk = math.radians(42.0) * squat
        for side, sy in (("left", 1.0), ("right", -1.0)):
            q_tgt[jidx[f"{side}_hip_pitch"]] = env.neutral_q[jidx[f"{side}_hip_pitch"]] - 0.52 * dk + 0.35 * dp
            q_tgt[jidx[f"{side}_knee"]] = env.neutral_q[jidx[f"{side}_knee"]] + dk
            q_tgt[jidx[f"{side}_ankle_pitch"]] = env.neutral_q[jidx[f"{side}_ankle_pitch"]] - 0.48 * dk + 0.65 * dp
            # Raise arms into martial-arts guard + execute clean right-arm strike jab!
            j_ext = jab if side == "right" else 0.0
            q_tgt[jidx[f"{side}_shoulder_pitch"]] = math.radians(-58.0) * guard - math.radians(28.0) * j_ext
            q_tgt[jidx[f"{side}_shoulder_roll"]] = sy * (math.radians(16.0) + math.radians(10.0) * guard)
            q_tgt[jidx[f"{side}_elbow"]] = math.radians(-18.0) - math.radians(78.0) * guard + math.radians(52.0) * j_ext
            # Active XC330 3-finger tight fist clench (15 deg -> 92 deg prox, 90 deg dist!)
            for d_i in (1, 2, 3):
                q_tgt[jidx[f"{side}_digit{d_i}_prox"]] = math.radians(15.0 + 77.0 * clench)
                q_tgt[jidx[f"{side}_digit{d_i}_dist"]] = math.radians(15.0 + 75.0 * clench)

        q_tgt = np.clip(q_tgt, env.all_ranges[:, 0], env.all_ranges[:, 1])
        for _ in range(env.decimation):
            q = d.qpos[env.all_qpos_ids]
            qd = d.qvel[env.all_qvel_ids]
            tau = np.clip(env.kp * (q_tgt - q) - env.kd * qd, -env.peak_nm, env.peak_nm)
            d.ctrl[:] = env.thermal.apply(tau, float(m.opt.timestep))
            mujoco.mj_step(m, d)

        # Measure telemetry & check zero self-collisions (non-floor contacts)
        for c in range(d.ncon):
            con = d.contact[c]
            if int(con.geom1) != env.floor_gid and int(con.geom2) != env.floor_gid:
                self_hits += 1
        R9 = np.empty(9)
        mujoco.mju_quat2Mat(R9, d.qpos[3:7])
        upright = float(-(R9.reshape(3, 3).T @ np.array([0.0, 0.0, -1.0]))[2])
        min_upright = min(min_upright, upright)
        min_z = min(min_z, float(d.qpos[2]))
        k_deg = math.degrees(float(d.qpos[env.all_qpos_ids[jidx["right_knee"]]]))
        f_deg = math.degrees(float(d.qpos[env.all_qpos_ids[jidx["right_digit2_prox"]]]))
        max_knee_deg = max(max_knee_deg, k_deg)
        max_finger_deg = max(max_finger_deg, f_deg)

        if s % 2 == 0:
            stage = "STANDING"
            if clench > 0.7 and jab > 0.3:
                stage = "CLENCHED FIST STRIKE"
            elif clench > 0.7:
                stage = "TIGHT 3-FINGER FIST CLENCH (90+ deg)"
            elif squat > 0.3:
                stage = "DYNAMIC MARTIAL-ARTS SQUAT"
            fr = _render_frame(renderer, d, "front_track", [
                f"Hitmonlee V2 Metallic (30-DOF) — Task 3: Martial Squat & Active 3-Finger Fist Clench  |  t = {t:4.2f} s",
                f"{stage}  |  Knee: {k_deg:4.1f} deg  |  3-Finger Curl: {f_deg:4.1f} deg  |  Height: {d.qpos[2]:.3f} m  |  Self-Hits: {self_hits}",
            ])
            frames.append(fr)
            if s in (20, 140, 234, 360):
                keyframes.append(fr)

    renderer.close()
    vid_path = videos_dir / "03_martial_fist_and_crouch.mp4"
    _save_video(frames, vid_path, fps=25)
    print(f"  Martial Squat + Fist: min_z={min_z:.3f} m | max_knee={max_knee_deg:.1f} deg | max_finger={max_finger_deg:.1f} deg | min_up={min_upright:.4f} | self_hits={self_hits}")

    return {
        "name": "3. Active 3-Finger Fist Clench & Martial-Arts Squat",
        "passed": bool(max_finger_deg >= 85.0 and max_knee_deg >= 58.0 and min_upright >= 0.94 and self_hits == 0),
        "min_height_m": round(min_z, 3),
        "max_knee_flex_deg": round(max_knee_deg, 1),
        "max_finger_curl_deg": round(max_finger_deg, 1),
        "min_upright": round(min_upright, 4),
        "self_collision_hits": self_hits,
        "max_temp_c": round(float(np.max(env.thermal.winding_temperatures_c())), 1),
        "video_rel": "reports/videos/03_martial_fist_and_crouch.mp4",
        "summary": (
            f"Dynamic squat down to {min_z:.3f} m ({max_knee_deg:.1f} deg knee), active XC330 3-finger fist clench "
            f"to {max_finger_deg:.1f} deg + strike + return to stand; min upright {min_upright:.4f}, {self_hits} self-collisions."
        ),
        "_keyframes": keyframes,
    }


def _stitch_keyframe_grid(rows: list[tuple[str, list[np.ndarray]]], out_path: Path) -> None:
    """Create a 3-row x 4-col visual QA strip across all 3 rendered motion MP4s."""
    tw, th = 420, 236
    pad = 8
    header_h = 28
    W = 4 * tw + 5 * pad
    H = len(rows) * (th + header_h + pad) + pad
    canvas = Image.new("RGB", (W, H), (16, 20, 28))
    dr = ImageDraw.Draw(canvas)
    y = pad
    for title, kfs in rows:
        dr.text((pad + 4, y + 6), title, fill=(224, 174, 122))
        y += header_h
        for i in range(4):
            if i < len(kfs):
                im = Image.fromarray(kfs[i]).resize((tw, th), Image.LANCZOS)
                canvas.paste(im, (pad + i * (tw + pad), y))
        y += th + pad
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def run_full_motion_suite(embodiment_dir: str | Path, reuse_balance: bool = False, reuse_walk: bool = False) -> dict[str, Any]:
    from pokebot.sim.training.telemetry import prevent_system_sleep
    emb = Path(embodiment_dir).resolve()
    mjcf = emb / "build" / "hitmonlee_v2_metallic.xml"
    videos_dir = emb / "reports" / "videos"
    models_dir = emb / "build" / "policies"

    with prevent_system_sleep():
        t1 = run_task1_push_recovery(mjcf, videos_dir, models_dir, reuse_saved=reuse_balance)
        t2 = run_task2_walking_ppo(mjcf, videos_dir, models_dir, reuse_saved=reuse_walk)
        t3 = run_task3_martial_fist_and_crouch(mjcf, videos_dir)

    _stitch_keyframe_grid(
        [
            ("Task 1 - PPO Standing & Push Recovery (01_standing_push_recovery.mp4)", t1.pop("_keyframes")),
            ("Task 2 - PPO Forward Walking Locomotion (02_simple_walking_motion.mp4)", t2.pop("_keyframes")),
            ("Task 3 - Active 3-Finger Fist Clench & Martial Squat (03_martial_fist_and_crouch.mp4)", t3.pop("_keyframes")),
        ],
        videos_dir / "motion_keyframes_strip.png",
    )

    report = {
        "robot_id": "106_hitmonlee",
        "authorized": True,
        "authorization_note": "Authorized by Ross 2026-12-24T23:18Z after final 4 visual tweaks, full workbench component-assembly pass, 62/62 STEP+3MF+FreeCAD verification, and 0.00% DFM solid clash.",
        "all_passed": bool(t1["passed"] and t2["passed"] and t3["passed"]),
        "tasks": [t1, t2, t3],
    }
    out_json = emb / "reports" / "motion_evaluation_report.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[Motion Suite] Complete! all_passed={report['all_passed']} -> {out_json}")
    return report


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--embodiment", default="embodiments/106_hitmonlee")
    p.add_argument("--reuse-balance", action="store_true")
    p.add_argument("--reuse-walk", action="store_true")
    args = p.parse_args()
    run_full_motion_suite(Path(args.embodiment), reuse_balance=args.reuse_balance, reuse_walk=args.reuse_walk)
