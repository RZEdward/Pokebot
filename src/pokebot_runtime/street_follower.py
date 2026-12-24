"""Real-world street companion controller for public sidewalks (SG / HK / Tokyo).

Combines:
1. `UWBTrackerFilter` — 2D Cartesian alpha-beta filter for 2–3 chest UWB anchors
   (±10 cm accuracy) with 1.5 s dropout fail-safe timeout.
2. `LocalObstacleAvoidance` — 360-degree Livox Mid-360 polar obstacle & crowd
   avoidance holding a polite 1.4 m follow distance and 0.9 m hard personal-space stop.
3. `StreetCompanionController` — Public-street safety watchdog enforcing <10 ms
   RF E-stop override, strict crowd speed caps (<=0.85 m/s fwd, <=0.30 m/s lat,
   <=0.75 rad/s yaw), and low-battery (<15%) / thermal (>80 C) graceful derating.
4. `simulate_street_follow_scenario` — Deterministic closed-loop multi-scenario
   verifier.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from enum import Enum

import numpy as np

from pokebot_runtime.lighting_controller import (
    LightingController,
    LightingState,
    ThermalTelemetry,
)


def _wrap_angle(angle_rad: float) -> float:
    return (angle_rad + math.pi) % (2.0 * math.pi) - math.pi


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(value)))


class CompanionMode(str, Enum):
    """Operational mode of the street companion controller."""

    IDLE = "IDLE"
    FOLLOWING = "FOLLOWING"
    PERSONAL_SPACE_HOLD = "PERSONAL_SPACE_HOLD"
    OBSTACLE_STOP = "OBSTACLE_STOP"
    UWB_TIMEOUT_HOLD = "UWB_TIMEOUT_HOLD"
    DERATED_FOLLOW = "DERATED_FOLLOW"
    ESTOP_HALT = "ESTOP_HALT"


@dataclass(frozen=True)
class UWBEstimate:
    """Filtered target pose in robot body frame (+X forward, +Y left)."""

    distance_m: float
    bearing_rad: float
    x_m: float
    y_m: float
    vx_mps: float
    vy_mps: float
    age_s: float
    valid: bool
    timed_out: bool


class UWBTrackerFilter:
    """Alpha-beta Cartesian filter for 2–3 chest UWB anchors (±10 cm accuracy).

    Filters in body-frame Cartesian `(x, y)` to avoid bearing wrap discontinuities
    around `±pi` and enforces a strict signal-dropout timeout (`timeout_s = 1.5 s`).
    """

    def __init__(
        self,
        alpha: float = 0.42,
        beta: float = 0.12,
        timeout_s: float = 1.5,
        anchor_positions_xy: tuple[tuple[float, float], ...] = (
            (0.08, 0.11),
            (0.08, -0.11),
            (-0.04, 0.0),
        ),
    ) -> None:
        self.alpha = _clamp(alpha, 0.05, 1.0)
        self.beta = _clamp(beta, 0.0, 0.8)
        self.timeout_s = float(timeout_s)
        self.anchor_positions_xy = anchor_positions_xy

        self._initialized: bool = False
        self._x: float = 0.0
        self._y: float = 0.0
        self._vx: float = 0.0
        self._vy: float = 0.0
        self._last_update_s: float = -1e9

    def reset(self) -> None:
        self._initialized = False
        self._x = 0.0
        self._y = 0.0
        self._vx = 0.0
        self._vy = 0.0
        self._last_update_s = -1e9

    def update(self, distance_m: float, bearing_rad: float, timestamp_s: float) -> UWBEstimate:
        """Ingest a polar `(distance_m, bearing_rad)` pocket-tag measurement."""
        dist = max(0.0, float(distance_m))
        meas_x = dist * math.cos(bearing_rad)
        meas_y = dist * math.sin(bearing_rad)

        if not self._initialized or timestamp_s <= self._last_update_s:
            self._x = meas_x
            self._y = meas_y
            self._vx = 0.0
            self._vy = 0.0
            self._initialized = True
            self._last_update_s = timestamp_s
        else:
            dt = timestamp_s - self._last_update_s
            # Predict
            pred_x = self._x + self._vx * dt
            pred_y = self._y + self._vy * dt
            # Residual & alpha-beta correction
            res_x = meas_x - pred_x
            res_y = meas_y - pred_y
            self._x = pred_x + self.alpha * res_x
            self._y = pred_y + self.alpha * res_y
            inv_dt = 1.0 / max(dt, 1e-3)
            self._vx = _clamp(self._vx + self.beta * res_x * inv_dt, -2.5, 2.5)
            self._vy = _clamp(self._vy + self.beta * res_y * inv_dt, -2.5, 2.5)
            self._last_update_s = timestamp_s

        return self.estimate(timestamp_s)

    def update_from_anchor_ranges(
        self,
        ranges_m: tuple[float, ...] | list[float],
        timestamp_s: float,
    ) -> UWBEstimate:
        """Trilaterate pocket-tag `(x, y)` from 2–3 chest UWB anchor ranges."""
        if len(ranges_m) < 2 or len(ranges_m) != len(self.anchor_positions_xy):
            raise ValueError(
                f"Expected {len(self.anchor_positions_xy)} anchor ranges, got {len(ranges_m)}"
            )

        anchors = np.asarray(self.anchor_positions_xy, dtype=np.float64)
        r = np.maximum(0.01, np.asarray(ranges_m, dtype=np.float64))

        if len(r) >= 3:
            # Two-Way Ranging (TWR) TOA nonlinear least-squares (Gauss-Newton)
            # Preserves absolute range information (avoids TDOA GDOP blow-up on compact chest baselines).
            mean_r = float(np.mean(r))
            # Initialize from current filter estimate or front-hemisphere anchor bearing
            if self._initialized and math.hypot(self._x, self._y) > 0.1:
                px, py = self._x, self._y
            else:
                # Angle from left/right front chest anchor range difference
                dy_lr = anchors[0, 1] - anchors[1, 1]
                sin_az = _clamp(
                    (r[1] - r[0]) / max(abs(dy_lr), 1e-3), -0.98, 0.98
                )
                px = mean_r * math.sqrt(max(0.0, 1.0 - sin_az**2))
                py = mean_r * sin_az

            for _ in range(8):
                dx = px - anchors[:, 0]
                dy = py - anchors[:, 1]
                pred_r = np.maximum(np.hypot(dx, dy), 1e-6)
                res = r - pred_r
                jac = np.column_stack((dx / pred_r, dy / pred_r))
                jtj = jac.T @ jac + 1e-4 * np.eye(2)
                step = np.linalg.solve(jtj, jac.T @ res)
                px += float(step[0])
                py += float(step[1])
                if float(np.hypot(step[0], step[1])) < 1e-5:
                    break
            tx, ty = px, py
        else:
            # 2-anchor forward-hemisphere intersection (chest anchors face +X)
            x1, y1 = float(anchors[0, 0]), float(anchors[0, 1])
            x2, y2 = float(anchors[1, 0]), float(anchors[1, 1])
            r1, r2 = float(r[0]), float(r[1])
            d = math.hypot(x2 - x1, y2 - y1)
            if d < 1e-6:
                tx, ty = r1, 0.0
            else:
                a = _clamp((r1**2 - r2**2 + d**2) / (2.0 * d), -r1, r1)
                h = math.sqrt(max(0.0, r1**2 - a**2))
                ux, uy = (x2 - x1) / d, (y2 - y1) / d
                px, py = x1 + a * ux, y1 + a * uy
                # Choose candidate in forward (+X) hemisphere
                c1 = (px - h * uy, py + h * ux)
                c2 = (px + h * uy, py - h * ux)
                tx, ty = c1 if c1[0] >= c2[0] else c2

        return self.update(math.hypot(tx, ty), math.atan2(ty, tx), timestamp_s)

    def estimate(self, now_s: float) -> UWBEstimate:
        """Query current filtered target estimate and check 1.5 s dropout timeout."""
        if not self._initialized:
            return UWBEstimate(
                distance_m=0.0,
                bearing_rad=0.0,
                x_m=0.0,
                y_m=0.0,
                vx_mps=0.0,
                vy_mps=0.0,
                age_s=float("inf"),
                valid=False,
                timed_out=True,
            )

        age_s = max(0.0, now_s - self._last_update_s)
        timed_out = age_s > self.timeout_s
        if timed_out:
            return UWBEstimate(
                distance_m=math.hypot(self._x, self._y),
                bearing_rad=math.atan2(self._y, self._x),
                x_m=self._x,
                y_m=self._y,
                vx_mps=0.0,
                vy_mps=0.0,
                age_s=age_s,
                valid=False,
                timed_out=True,
            )

        # Short zero-order / damped velocity extrapolation within valid window
        pred_dt = min(age_s, 0.25)
        px = self._x + self._vx * pred_dt * 0.5
        py = self._y + self._vy * pred_dt * 0.5
        return UWBEstimate(
            distance_m=math.hypot(px, py),
            bearing_rad=math.atan2(py, px),
            x_m=px,
            y_m=py,
            vx_mps=self._vx,
            vy_mps=self._vy,
            age_s=age_s,
            valid=True,
            timed_out=False,
        )


@dataclass(frozen=True)
class StreetSafetyConfig:
    """Hard public-street limits for dense pedestrian sidewalks (SG / HK / Tokyo)."""

    robot_id: str = "hitmonlee_v2"
    robot_radius_m: float = 0.34  # Safely encloses 0.32 m shoulder pauldron half-width
    obstacle_safety_margin_m: float = 0.24  # Swept clearance envelope = 0.58 m
    emergency_stop_clearance_m: float = 0.42

    # Polite personal-space follow profile
    target_follow_distance_m: float = 1.40
    personal_space_stop_m: float = 0.90
    uwb_timeout_s: float = 1.50

    # Strict crowd speed caps
    max_forward_mps: float = 0.85
    max_lateral_mps: float = 0.30
    max_yaw_rate_rps: float = 0.75

    # Battery & thermal graceful derating thresholds
    low_battery_pct: float = 15.0
    critical_battery_pct: float = 5.0
    thermal_derate_c: float = 80.0
    thermal_cutoff_c: float = 98.0
    derate_speed_scale: float = 0.50

    # Acceleration / smoothing limits for natural human-like gait commands
    max_linear_accel_mps2: float = 1.20
    max_yaw_accel_rps2: float = 2.00


@dataclass(frozen=True)
class LidarScan:
    """360-degree 2D/height-map polar obstacle slice (e.g. Livox Mid-360)."""

    angles_rad: np.ndarray
    ranges_m: np.ndarray


@dataclass(frozen=True)
class StreetHealthTelemetry:
    """Battery, thermal, and hardware RF E-stop telemetry."""

    battery_pct: float = 85.0
    motor_max_temp_c: float = 40.0
    battery_max_temp_c: float = 32.0
    optics_temp_c: float = 35.0
    soc_temp_c: float = 48.0
    rf_estop_triggered: bool = False


@dataclass(frozen=True)
class VelocityCommand:
    """Collision-free, speed-capped body-frame locomotion command."""

    vx_mps: float
    vy_mps: float
    yaw_rate_rps: float
    mode: CompanionMode
    damped_stop: bool
    speed_scale: float
    min_obstacle_range_m: float
    target_distance_m: float
    alerts: tuple[str, ...] = ()
    estop_latency_ms: float | None = None


class LocalObstacleAvoidance:
    """360-degree LiDAR gap-finding & corridor-swept local obstacle avoidance."""

    def __init__(self, config: StreetSafetyConfig | None = None) -> None:
        self.config = config or StreetSafetyConfig()
        self._last_steer_rad: float = 0.0
        # 73 candidate headings spanning [-108 deg, +108 deg] at 3 deg resolution
        self._candidate_angles = np.deg2rad(np.linspace(-108.0, 108.0, 73))

    def reset(self) -> None:
        self._last_steer_rad = 0.0

    def compute_velocity(
        self,
        target_distance_m: float,
        target_bearing_rad: float,
        scan: LidarScan | None,
    ) -> tuple[float, float, float, float, CompanionMode]:
        """Compute collision-free `(vx, vy, yaw_rate, min_range_m, mode)`."""
        cfg = self.config
        corridor_half_w = cfg.robot_radius_m + cfg.obstacle_safety_margin_m

        if scan is not None and len(scan.ranges_m) > 0:
            angles = np.asarray(scan.angles_rad, dtype=np.float64)
            ranges = np.asarray(scan.ranges_m, dtype=np.float64)
            valid = np.isfinite(ranges) & (ranges > 0.05) & (ranges < 12.0)
            angles = angles[valid]
            ranges = ranges[valid]
            obs_x = ranges * np.cos(angles)
            obs_y = ranges * np.sin(angles)
            min_range = float(np.min(ranges)) if len(ranges) > 0 else 12.0
        else:
            obs_x = np.empty(0, dtype=np.float64)
            obs_y = np.empty(0, dtype=np.float64)
            min_range = 12.0

        # 1. Hard personal-space stop when within 0.9 m (or polite deadband <= 1.4 m)
        if target_distance_m <= cfg.personal_space_stop_m:
            yaw_only = _clamp(1.2 * target_bearing_rad, -cfg.max_yaw_rate_rps, cfg.max_yaw_rate_rps)
            return 0.0, 0.0, yaw_only, min_range, CompanionMode.PERSONAL_SPACE_HOLD

        if target_distance_m <= cfg.target_follow_distance_m:
            yaw_only = _clamp(1.1 * target_bearing_rad, -cfg.max_yaw_rate_rps, cfg.max_yaw_rate_rps)
            return 0.0, 0.0, yaw_only, min_range, CompanionMode.FOLLOWING

        # 2. Evaluate candidate steering corridors against all 360-degree LiDAR returns
        lookahead_m = min(2.4, max(1.1, target_distance_m - 0.3))
        best_cost = float("inf")
        best_angle = target_bearing_rad
        best_corridor_clearance = lookahead_m
        found_safe_heading = False

        if len(obs_x) == 0:
            found_safe_heading = True
            best_angle = _clamp(target_bearing_rad, -math.pi * 0.6, math.pi * 0.6)
            best_corridor_clearance = lookahead_m
        else:
            for cand in self._candidate_angles:
                ca = math.cos(cand)
                sa = math.sin(cand)
                # Project obstacles into candidate heading frame
                along = obs_x * ca + obs_y * sa
                across = -obs_x * sa + obs_y * ca

                in_corridor = (along > -0.10) & (along < lookahead_m) & (
                    np.abs(across) < corridor_half_w
                )
                if np.any(in_corridor):
                    clearance = float(np.min(np.maximum(0.0, along[in_corridor])))
                else:
                    clearance = lookahead_m

                if clearance < cfg.emergency_stop_clearance_m:
                    continue

                found_safe_heading = True
                heading_err = abs(_wrap_angle(cand - target_bearing_rad))
                smooth_err = abs(_wrap_angle(cand - self._last_steer_rad))

                # Side-proximity penalty encourages centering cleanly inside sidewalk gaps
                near_band = (along > 0.0) & (along < 1.5) & (np.abs(across) < corridor_half_w + 0.45)
                if np.any(near_band):
                    side_gap = float(np.min(np.abs(across[near_band])))
                    proximity_cost = max(0.0, (corridor_half_w + 0.45) - side_gap) * 1.8
                else:
                    proximity_cost = 0.0

                clearance_cost = max(0.0, lookahead_m - clearance) * 1.4
                cost = 1.6 * heading_err + 0.35 * smooth_err + clearance_cost + proximity_cost
                if cost < best_cost:
                    best_cost = cost
                    best_angle = float(cand)
                    best_corridor_clearance = clearance

        if not found_safe_heading:
            # Completely boxed in: execute safe obstacle stop and gently turn toward target
            yaw_turn = _clamp(
                0.8 * target_bearing_rad, -cfg.max_yaw_rate_rps, cfg.max_yaw_rate_rps
            )
            return 0.0, 0.0, yaw_turn, min_range, CompanionMode.OBSTACLE_STOP

        self._last_steer_rad = best_angle

        # 3. Distance-proportional speed scaled by forward corridor clearance
        dist_error = max(0.0, target_distance_m - cfg.target_follow_distance_m)
        desired_speed = min(cfg.max_forward_mps, 0.95 * dist_error)
        clearance_scale = _clamp(
            (best_corridor_clearance - cfg.emergency_stop_clearance_m)
            / max(1e-6, 1.35 - cfg.emergency_stop_clearance_m),
            0.0,
            1.0,
        )
        # If target is behind or sharply off-axis (> 70 deg), prioritize turning in place
        turn_scale = _clamp(1.0 - max(0.0, abs(best_angle) - 0.55) / 1.15, 0.25, 1.0)
        speed = desired_speed * clearance_scale * turn_scale

        # Decompose into forward vx and subtle lateral sidestep vy + yaw alignment
        vx = _clamp(speed * max(0.0, math.cos(best_angle)), 0.0, cfg.max_forward_mps)
        vy = _clamp(speed * math.sin(best_angle) * 0.55, -cfg.max_lateral_mps, cfg.max_lateral_mps)
        yaw_rate = _clamp(1.35 * best_angle, -cfg.max_yaw_rate_rps, cfg.max_yaw_rate_rps)

        # Hard forward-cone guard against sudden step-in obstacles
        if len(obs_x) > 0:
            front_cone = (obs_x > 0.0) & (np.abs(obs_y) < cfg.robot_radius_m + 0.12)
            if np.any(front_cone) and float(np.min(obs_x[front_cone])) < cfg.emergency_stop_clearance_m:
                vx = 0.0
                # Sidestep away from closest front obstacle if clear
                closest_idx = int(np.argmin(obs_x[front_cone]))
                obs_side_y = float(obs_y[front_cone][closest_idx])
                avoid_dir = -1.0 if obs_side_y >= 0.0 else 1.0
                vy = _clamp(avoid_dir * 0.18, -cfg.max_lateral_mps, cfg.max_lateral_mps)

        return vx, vy, yaw_rate, min_range, CompanionMode.FOLLOWING


class StreetCompanionController:
    """Integrated street-following controller + hard public-street safety watchdog."""

    def __init__(
        self,
        config: StreetSafetyConfig | None = None,
        lighting_controller: LightingController | None = None,
    ) -> None:
        self.config = config or StreetSafetyConfig()
        self.uwb_filter = UWBTrackerFilter(timeout_s=self.config.uwb_timeout_s)
        self.avoidance = LocalObstacleAvoidance(config=self.config)
        self.lighting_controller = lighting_controller

        self._estop_latched: bool = False
        self._estop_trigger_wall_ns: int | None = None
        self._last_vx: float = 0.0
        self._last_vy: float = 0.0
        self._last_yaw: float = 0.0

    @property
    def estop_latched(self) -> bool:
        return self._estop_latched

    def trigger_rf_estop(self) -> VelocityCommand:
        """Hardware-priority RF E-Stop override (< 10 ms response budget)."""
        t0_ns = time.perf_counter_ns()
        self._estop_latched = True
        self._estop_trigger_wall_ns = t0_ns
        self._last_vx = 0.0
        self._last_vy = 0.0
        self._last_yaw = 0.0
        if self.lighting_controller is not None:
            self.lighting_controller.trigger_estop()
        latency_ms = (time.perf_counter_ns() - t0_ns) / 1e6
        return VelocityCommand(
            vx_mps=0.0,
            vy_mps=0.0,
            yaw_rate_rps=0.0,
            mode=CompanionMode.ESTOP_HALT,
            damped_stop=True,
            speed_scale=0.0,
            min_obstacle_range_m=0.0,
            target_distance_m=0.0,
            alerts=("RF_ESTOP",),
            estop_latency_ms=latency_ms,
        )

    def clear_estop(self) -> None:
        self._estop_latched = False
        self._estop_trigger_wall_ns = None
        self.avoidance.reset()
        if self.lighting_controller is not None:
            self.lighting_controller.clear_estop(LightingState.ACTIVE)

    def update_uwb(self, distance_m: float, bearing_rad: float, timestamp_s: float) -> UWBEstimate:
        return self.uwb_filter.update(distance_m, bearing_rad, timestamp_s)

    def step(
        self,
        dt: float,
        now_s: float,
        scan: LidarScan | None = None,
        health: StreetHealthTelemetry | None = None,
    ) -> VelocityCommand:
        """Execute one deterministic control tick with hard safety watchdog enforcement."""
        if dt < 0.0:
            raise ValueError(f"dt must be non-negative, got {dt}")

        cfg = self.config
        h = health or StreetHealthTelemetry()

        # 1. Highest priority: RF E-Stop override (< 10 ms immediate damped safe stop)
        if h.rf_estop_triggered or self._estop_latched:
            cmd = self.trigger_rf_estop()
            if self.lighting_controller is not None:
                self.lighting_controller.tick(dt, self._to_thermal(h))
            return cmd

        # 2. Forward telemetry to linked lighting controller
        thermal_tel = self._to_thermal(h)
        if self.lighting_controller is not None:
            self.lighting_controller.tick(dt, thermal_tel)

        # 3. Evaluate battery & thermal derating watchdog
        alerts: list[str] = []
        speed_scale = 1.0
        hard_health_stop = False

        if h.battery_pct <= cfg.critical_battery_pct:
            alerts.append("CRITICAL_BATTERY")
            speed_scale = 0.0
            hard_health_stop = True
        elif h.battery_pct < cfg.low_battery_pct:
            alerts.append("LOW_BATTERY")
            speed_scale = min(speed_scale, cfg.derate_speed_scale)

        peak_temp = max(h.motor_max_temp_c, h.battery_max_temp_c)
        if peak_temp >= cfg.thermal_cutoff_c:
            alerts.append("THERMAL_CUTOFF")
            speed_scale = 0.0
            hard_health_stop = True
        elif peak_temp > cfg.thermal_derate_c:
            alerts.append("THERMAL_DERATE")
            speed_scale = min(speed_scale, cfg.derate_speed_scale)

        # 4. Query UWB pocket tag filter (1.5 s dropout fail-safe stop)
        est = self.uwb_filter.estimate(now_s)
        if not est.valid or est.timed_out:
            self._last_vx = 0.0
            self._last_vy = 0.0
            self._last_yaw = 0.0
            alerts.append("UWB_SIGNAL_TIMEOUT")
            return VelocityCommand(
                vx_mps=0.0,
                vy_mps=0.0,
                yaw_rate_rps=0.0,
                mode=CompanionMode.UWB_TIMEOUT_HOLD,
                damped_stop=True,
                speed_scale=0.0,
                min_obstacle_range_m=self._min_scan_range(scan),
                target_distance_m=est.distance_m,
                alerts=tuple(alerts),
            )

        if hard_health_stop:
            self._last_vx = 0.0
            self._last_vy = 0.0
            self._last_yaw = 0.0
            return VelocityCommand(
                vx_mps=0.0,
                vy_mps=0.0,
                yaw_rate_rps=0.0,
                mode=CompanionMode.IDLE,
                damped_stop=True,
                speed_scale=0.0,
                min_obstacle_range_m=self._min_scan_range(scan),
                target_distance_m=est.distance_m,
                alerts=tuple(alerts),
            )

        # 5. Local 360-degree obstacle & crowd avoidance
        raw_vx, raw_vy, raw_yaw, min_range, mode = self.avoidance.compute_velocity(
            target_distance_m=est.distance_m,
            target_bearing_rad=est.bearing_rad,
            scan=scan,
        )

        # Apply graceful health derating scale
        target_vx = raw_vx * speed_scale
        target_vy = raw_vy * speed_scale
        target_yaw = raw_yaw * (0.75 + 0.25 * speed_scale)
        if speed_scale < 1.0 and mode == CompanionMode.FOLLOWING:
            mode = CompanionMode.DERATED_FOLLOW

        # Smooth acceleration limiter (instant stop allowed when decelerating to 0)
        if dt > 0.0 and mode not in (CompanionMode.OBSTACLE_STOP, CompanionMode.PERSONAL_SPACE_HOLD):
            max_dv = cfg.max_linear_accel_mps2 * dt
            max_dw = cfg.max_yaw_accel_rps2 * dt
            vx = self._last_vx + _clamp(target_vx - self._last_vx, -max_dv * 2.0, max_dv)
            vy = self._last_vy + _clamp(target_vy - self._last_vy, -max_dv * 2.0, max_dv)
            yaw = self._last_yaw + _clamp(target_yaw - self._last_yaw, -max_dw * 2.0, max_dw)
        else:
            vx, vy, yaw = target_vx, target_vy, target_yaw

        # Final non-negotiable crowd speed cap clamp
        vx = _clamp(vx, 0.0, cfg.max_forward_mps * speed_scale)
        vy = _clamp(vy, -cfg.max_lateral_mps * speed_scale, cfg.max_lateral_mps * speed_scale)
        yaw = _clamp(yaw, -cfg.max_yaw_rate_rps, cfg.max_yaw_rate_rps)

        self._last_vx = vx
        self._last_vy = vy
        self._last_yaw = yaw

        return VelocityCommand(
            vx_mps=vx,
            vy_mps=vy,
            yaw_rate_rps=yaw,
            mode=mode,
            damped_stop=(mode == CompanionMode.OBSTACLE_STOP),
            speed_scale=speed_scale,
            min_obstacle_range_m=min_range,
            target_distance_m=est.distance_m,
            alerts=tuple(alerts),
        )

    @staticmethod
    def _to_thermal(h: StreetHealthTelemetry) -> ThermalTelemetry:
        return ThermalTelemetry(
            motor_max_temp_c=h.motor_max_temp_c,
            battery_max_temp_c=h.battery_max_temp_c,
            optics_temp_c=h.optics_temp_c,
            soc_temp_c=h.soc_temp_c,
        )

    @staticmethod
    def _min_scan_range(scan: LidarScan | None) -> float:
        if scan is None or len(scan.ranges_m) == 0:
            return 12.0
        valid = scan.ranges_m[np.isfinite(scan.ranges_m) & (scan.ranges_m > 0.05)]
        return float(np.min(valid)) if len(valid) > 0 else 12.0


@dataclass(frozen=True)
class _SimCircleObstacle:
    x: float
    y: float
    radius: float
    vx: float = 0.0
    vy: float = 0.0


@dataclass(frozen=True)
class _SimWallSegment:
    x1: float
    y1: float
    x2: float
    y2: float


@dataclass(frozen=True)
class ScenarioResult:
    """Verification report from `simulate_street_follow_scenario()`."""

    scenario: str
    passed: bool
    collision_count: int
    min_obstacle_clearance_m: float
    max_vx_mps: float
    max_vy_mps: float
    max_yaw_rate_rps: float
    final_follow_distance_m: float
    estop_reaction_ms: float | None
    uwb_timeout_stopped: bool
    lighting_final_state: LightingState
    steps: int
    notes: list[str] = field(default_factory=list)


def _ray_circle_hit(
    ox: float, oy: float, dx: float, dy: float, cx: float, cy: float, r: float
) -> float | None:
    fx = ox - cx
    fy = oy - cy
    b = 2.0 * (fx * dx + fy * dy)
    c = fx * fx + fy * fy - r * r
    disc = b * b - 4.0 * c
    if disc < 0.0:
        return None
    root = math.sqrt(disc)
    t1 = (-b - root) * 0.5
    if t1 > 0.05:
        return t1
    t2 = (-b + root) * 0.5
    return t2 if t2 > 0.05 else None


def _ray_segment_hit(
    ox: float, oy: float, dx: float, dy: float, seg: _SimWallSegment
) -> float | None:
    vx = seg.x2 - seg.x1
    vy = seg.y2 - seg.y1
    denom = dx * vy - dy * vx
    if abs(denom) < 1e-9:
        return None
    qpx = seg.x1 - ox
    qpy = seg.y1 - oy
    t = (qpx * vy - qpy * vx) / denom
    u = (qpx * dy - qpy * dx) / denom
    if t > 0.05 and 0.0 <= u <= 1.0:
        return t
    return None


def _point_segment_dist(px: float, py: float, seg: _SimWallSegment) -> float:
    vx = seg.x2 - seg.x1
    vy = seg.y2 - seg.y1
    seg_len2 = vx * vx + vy * vy
    if seg_len2 < 1e-9:
        return math.hypot(px - seg.x1, py - seg.y1)
    u = _clamp(((px - seg.x1) * vx + (py - seg.y1) * vy) / seg_len2, 0.0, 1.0)
    proj_x = seg.x1 + u * vx
    proj_y = seg.y1 + u * vy
    return math.hypot(px - proj_x, py - proj_y)


def _synthesize_lidar_scan(
    rx: float,
    ry: float,
    ryaw: float,
    circles: list[_SimCircleObstacle],
    walls: list[_SimWallSegment],
    n_rays: int = 180,
    max_range_m: float = 10.0,
) -> LidarScan:
    angles = np.linspace(-math.pi, math.pi, n_rays, endpoint=False, dtype=np.float64)
    ranges = np.full(n_rays, max_range_m, dtype=np.float64)
    for i, local_a in enumerate(angles):
        world_a = ryaw + float(local_a)
        dx = math.cos(world_a)
        dy = math.sin(world_a)
        best = max_range_m
        for c in circles:
            hit = _ray_circle_hit(rx, ry, dx, dy, c.x, c.y, c.radius)
            if hit is not None and hit < best:
                best = hit
        for w in walls:
            hit = _ray_segment_hit(rx, ry, dx, dy, w)
            if hit is not None and hit < best:
                best = hit
        ranges[i] = best
    return LidarScan(angles_rad=angles, ranges_m=ranges)


def _min_world_clearance(
    rx: float,
    ry: float,
    circles: list[_SimCircleObstacle],
    walls: list[_SimWallSegment],
) -> float:
    best = 10.0
    for c in circles:
        best = min(best, math.hypot(rx - c.x, ry - c.y) - c.radius)
    for w in walls:
        best = min(best, _point_segment_dist(rx, ry, w))
    return best


def simulate_street_follow_scenario(
    scenario: str,
    *,
    dt: float = 0.05,
    seed: int = 42,
) -> ScenarioResult:
    """Run a deterministic closed-loop street-following verification scenario.

    Supported scenarios:
    - `"crowded_sidewalk"`: Straight crowded sidewalk with curbs, bollards & pedestrians.
    - `"corner_turn_90"`: 90-degree corner turn around a building corner & bollard.
    - `"rf_estop_halt"`: Sudden Pocket RF E-Stop halt (< 10 ms + FAULT_ESTOP lighting).
    - `"uwb_dropout_failsafe"`: UWB tag dropout (> 1.5 s) triggering fail-safe stop.
    """
    valid_scenarios = {
        "crowded_sidewalk",
        "corner_turn_90",
        "rf_estop_halt",
        "uwb_dropout_failsafe",
    }
    if scenario not in valid_scenarios:
        raise ValueError(f"Unknown scenario '{scenario}'. Choose from {sorted(valid_scenarios)}")

    rng = np.random.default_rng(seed)
    lighting = LightingController(initial_state=LightingState.ACTIVE)
    config = StreetSafetyConfig()
    controller = StreetCompanionController(config=config, lighting_controller=lighting)

    # Initial poses: robot at origin facing +X, Ross 1.6 m ahead
    rx, ry, ryaw = 0.0, 0.0, 0.0
    hx, hy = 1.6, 0.0

    circles: list[_SimCircleObstacle] = []
    walls: list[_SimWallSegment] = []

    if scenario == "crowded_sidewalk":
        duration_s = 18.0
        # 3.2 m wide Singapore/Tokyo sidewalk (curbs at y = ±1.6 m)
        walls = [
            _SimWallSegment(-2.0, 1.65, 18.0, 1.65),
            _SimWallSegment(-2.0, -1.65, 18.0, -1.65),
        ]
        # Bollards & pedestrians along the sidewalk
        circles = [
            _SimCircleObstacle(x=3.2, y=0.05, radius=0.14),  # Center bollard
            _SimCircleObstacle(x=6.0, y=0.65, radius=0.25, vx=-0.20, vy=0.0),  # Oncoming pedestrian
            _SimCircleObstacle(x=8.4, y=-0.35, radius=0.25),  # Standing pedestrian
            _SimCircleObstacle(x=10.8, y=0.20, radius=0.14),  # Second bollard
        ]
    elif scenario == "corner_turn_90":
        duration_s = 20.0
        # L-shaped sidewalk turning +90 deg (left, +Y) at x = 4.5 m
        walls = [
            _SimWallSegment(-2.0, 1.50, 3.0, 1.50),  # Inner corner wall (horizontal)
            _SimWallSegment(3.0, 1.50, 3.0, 12.0),  # Inner corner wall (vertical)
            _SimWallSegment(-2.0, -1.50, 6.2, -1.50),  # Outer bottom curb
            _SimWallSegment(6.2, -1.50, 6.2, 12.0),  # Outer right curb
        ]
        circles = [
            _SimCircleObstacle(x=3.15, y=1.35, radius=0.14),  # Corner protection bollard
        ]
    elif scenario == "rf_estop_halt":
        duration_s = 6.0
        walls = [
            _SimWallSegment(-2.0, 1.8, 12.0, 1.8),
            _SimWallSegment(-2.0, -1.8, 12.0, -1.8),
        ]
    else:  # uwb_dropout_failsafe
        duration_s = 8.0
        walls = [
            _SimWallSegment(-2.0, 1.8, 12.0, 1.8),
            _SimWallSegment(-2.0, -1.8, 12.0, -1.8),
        ]

    steps = round(duration_s / dt)
    collision_count = 0
    min_clearance = 10.0
    max_vx = 0.0
    max_vy = 0.0
    max_yaw = 0.0
    estop_reaction_ms: float | None = None
    uwb_timeout_stopped = False
    notes: list[str] = []

    for step_idx in range(steps):
        t_s = step_idx * dt

        # 1. Advance Ross (human companion) along scenario trajectory
        if scenario == "crowded_sidewalk":
            if t_s < 14.0:
                hx += 0.65 * dt
                # Ross weaves subtly around the center bollard at x=3.2
                hy = -0.45 * math.exp(-((hx - 3.2) ** 2) / 1.8) + 0.35 * math.exp(
                    -((hx - 8.4) ** 2) / 2.0
                )
        elif scenario == "corner_turn_90":
            if t_s < 4.5:
                hx += 0.68 * dt
            elif t_s < 14.5:
                hy += 0.68 * dt
        else:
            if t_s < 5.0:
                hx += 0.65 * dt

        # 2. Advance moving pedestrians (if any)
        moved_circles: list[_SimCircleObstacle] = []
        for c in circles:
            moved_circles.append(
                _SimCircleObstacle(
                    x=c.x + c.vx * dt,
                    y=c.y + c.vy * dt,
                    radius=c.radius,
                    vx=c.vx,
                    vy=c.vy,
                )
            )
        circles = moved_circles

        # 3. Synthesize UWB measurement with realistic ±5 cm 1-sigma (±10 cm 2-sigma) jitter
        uwb_active = True
        if scenario == "uwb_dropout_failsafe" and t_s >= 2.5:
            uwb_active = False

        if uwb_active:
            dx_w = hx - rx
            dy_w = hy - ry
            true_dist = math.hypot(dx_w, dy_w)
            true_bearing = _wrap_angle(math.atan2(dy_w, dx_w) - ryaw)
            noisy_dist = max(0.1, true_dist + float(rng.normal(0.0, 0.035)))
            noisy_bearing = _wrap_angle(true_bearing + float(rng.normal(0.0, 0.025)))
            controller.update_uwb(noisy_dist, noisy_bearing, t_s)

        # 4. Synthesize 360-degree Livox Mid-360 scan
        scan = _synthesize_lidar_scan(rx, ry, ryaw, circles, walls)

        # 5. Health & RF E-stop injection
        rf_estop = scenario == "rf_estop_halt" and t_s >= 2.5
        health = StreetHealthTelemetry(
            battery_pct=82.0,
            motor_max_temp_c=42.0,
            battery_max_temp_c=34.0,
            rf_estop_triggered=rf_estop,
        )

        # 6. Step controller
        cmd = controller.step(dt=dt, now_s=t_s, scan=scan, health=health)

        if rf_estop and estop_reaction_ms is None:
            estop_reaction_ms = cmd.estop_latency_ms

        if (
            scenario == "uwb_dropout_failsafe"
            and t_s >= 4.2
            and cmd.mode == CompanionMode.UWB_TIMEOUT_HOLD
            and cmd.vx_mps == 0.0
            and cmd.vy_mps == 0.0
            and cmd.yaw_rate_rps == 0.0
        ):
            uwb_timeout_stopped = True

        # 7. Integrate robot planar kinematics
        max_vx = max(max_vx, abs(cmd.vx_mps))
        max_vy = max(max_vy, abs(cmd.vy_mps))
        max_yaw = max(max_yaw, abs(cmd.yaw_rate_rps))

        world_vx = cmd.vx_mps * math.cos(ryaw) - cmd.vy_mps * math.sin(ryaw)
        world_vy = cmd.vx_mps * math.sin(ryaw) + cmd.vy_mps * math.cos(ryaw)
        rx += world_vx * dt
        ry += world_vy * dt
        ryaw = _wrap_angle(ryaw + cmd.yaw_rate_rps * dt)

        # 8. Measure obstacle clearance & collisions
        clearance = _min_world_clearance(rx, ry, circles, walls)
        min_clearance = min(min_clearance, clearance)
        if clearance < config.robot_radius_m:
            collision_count += 1

    final_dist = math.hypot(hx - rx, hy - ry)

    # Evaluate scenario-specific pass criteria
    speed_caps_ok = (
        max_vx <= config.max_forward_mps + 1e-6
        and max_vy <= config.max_lateral_mps + 1e-6
        and max_yaw <= config.max_yaw_rate_rps + 1e-6
    )
    passed = collision_count == 0 and speed_caps_ok

    if scenario == "crowded_sidewalk":
        if final_dist > 2.2:
            passed = False
            notes.append(f"Final follow distance too large: {final_dist:.2f} m")
        if final_dist < config.personal_space_stop_m - 0.05:
            passed = False
            notes.append(f"Violated personal space stop: {final_dist:.2f} m")
    elif scenario == "corner_turn_90":
        if ry < 3.5 or final_dist > 2.5:
            passed = False
            notes.append(
                f"Did not complete 90-deg corner turn cleanly (ry={ry:.2f} m, dist={final_dist:.2f} m)"
            )
    elif scenario == "rf_estop_halt":
        if estop_reaction_ms is None or estop_reaction_ms >= 10.0:
            passed = False
            notes.append(f"RF E-stop latency exceeded 10 ms: {estop_reaction_ms}")
        if lighting.state != LightingState.FAULT_ESTOP:
            passed = False
            notes.append(f"Expected FAULT_ESTOP lighting, got {lighting.state}")
    elif scenario == "uwb_dropout_failsafe":
        if not uwb_timeout_stopped:
            passed = False
            notes.append("Robot failed to stop after >1.5 s UWB signal dropout")

    if collision_count > 0:
        notes.append(f"Detected {collision_count} obstacle collisions (min clearance {min_clearance:.3f} m)")
    if not speed_caps_ok:
        notes.append(
            f"Speed cap exceeded: vx={max_vx:.3f}, vy={max_vy:.3f}, yaw={max_yaw:.3f}"
        )

    return ScenarioResult(
        scenario=scenario,
        passed=passed,
        collision_count=collision_count,
        min_obstacle_clearance_m=min_clearance,
        max_vx_mps=max_vx,
        max_vy_mps=max_vy,
        max_yaw_rate_rps=max_yaw,
        final_follow_distance_m=final_dist,
        estop_reaction_ms=estop_reaction_ms,
        uwb_timeout_stopped=uwb_timeout_stopped,
        lighting_final_state=lighting.state,
        steps=steps,
        notes=notes,
    )
