"""Ideal rigid crank/rod kinematics and statics, in metres, radians and SI loads.

This describes geometry, not a selected robot mechanism. It omits compliance,
backlash, friction, joint travel, collisions, inertia and fatigue. Forces computed
here must not be interpreted as component ratings or hardware qualification.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


class LinkageGeometryError(ValueError):
    """The requested closure or differential is unreachable or degenerate."""


def _array(value, shape, name):
    result = np.array(value, dtype=float, copy=True)
    if result.shape != shape or not np.isfinite(result).all():
        raise ValueError(f"{name} must have shape {shape} and finite values")
    result.flags.writeable = False
    return result


def _unit_direction(value, name):
    # Scale first so arbitrary direction-vector magnitudes cannot overflow or
    # underflow the norm. Directions have no physical length in this model.
    scale = float(np.max(np.abs(value)))
    if scale == 0:
        raise ValueError(f"{name} must be nonzero")
    scaled = value / scale
    return scaled / np.linalg.norm(scaled)


@dataclass(frozen=True, eq=False)
class CrankRodDrive:
    """One fixed-axis circular crank connected to a target by a spherical-ended rod.

    ``reference_direction`` sets crank angle zero after projection normal to
    ``axis``. Positive angle follows the right-hand rule about ``axis``.
    Angle limits span at most one revolution; rod-end cone limits are separate.
    """

    center_m: np.ndarray
    axis: np.ndarray
    reference_direction: np.ndarray
    radius_m: float
    rod_length_m: float
    angle_range_rad: tuple[float, float] = (-math.pi, math.pi)

    def __post_init__(self):
        center = _array(self.center_m, (3,), "center_m")
        axis = _array(self.axis, (3,), "axis")
        reference = _array(self.reference_direction, (3,), "reference_direction")
        axis = _unit_direction(axis, "Crank axis")
        reference = _unit_direction(reference, "Crank reference")
        reference = reference - axis * np.dot(reference, axis)
        if np.linalg.norm(reference) < 1e-12:
            raise ValueError("Crank reference must have a component normal to its axis")
        reference = reference / np.linalg.norm(reference)
        for name in ("radius_m", "rod_length_m"):
            value = float(getattr(self, name))
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be positive and finite")
            object.__setattr__(self, name, value)
        limits = _array(self.angle_range_rad, (2,), "angle_range_rad")
        if not 0 < limits[1] - limits[0] <= 2 * math.pi + 1e-12:
            raise ValueError("Crank angle range must span (0, 2*pi]")
        object.__setattr__(self, "center_m", center)
        object.__setattr__(self, "axis", _array(axis, (3,), "axis"))
        object.__setattr__(self, "reference_direction", _array(reference, (3,), "reference"))
        object.__setattr__(self, "angle_range_rad", tuple(map(float, limits)))

    def _basis(self):
        return self.reference_direction, np.cross(self.axis, self.reference_direction)

    def endpoint_and_tangent(self, angle_rad: float):
        angle = float(angle_rad)
        if not math.isfinite(angle):
            raise ValueError("Crank angle must be finite")
        u, v = self._basis()
        c, s = math.cos(angle), math.sin(angle)
        return (
            self.center_m + self.radius_m * (u * c + v * s),
            self.radius_m * (-u * s + v * c),
        )

    def inverse_angles(self, target_m) -> tuple[float, ...]:
        """Return both available closure branches within the configured limits.

        A tangent solution is returned once. A target on the crank axis whose
        rod closes at every angle is underdetermined and raises, rather than
        selecting a fictitious unique motor angle.
        """
        target = _array(target_m, (3,), "target_m")
        d = target - self.center_m
        u, v = self._basis()
        p, q = self.radius_m * np.dot(d, u), self.radius_m * np.dot(d, v)
        amplitude = float(math.hypot(p, q))
        rhs = float((np.dot(d, d) + self.radius_m**2 - self.rod_length_m**2) / 2)
        scale = max(float(np.dot(d, d)), self.radius_m**2, self.rod_length_m**2)
        tolerance = 1e-12 * scale
        if amplitude <= tolerance:
            if abs(rhs) <= tolerance:
                raise LinkageGeometryError("Crank closure is underdetermined on its axis")
            return ()
        if abs(rhs) > amplitude + tolerance:
            return ()
        phase = math.atan2(q, p)
        offset = math.acos(float(np.clip(rhs / amplitude, -1, 1)))
        low, high = self.angle_range_rad
        solutions = []
        for base in (phase - offset, phase + offset):
            first = math.ceil((low - base - 1e-12) / (2 * math.pi))
            last = math.floor((high - base + 1e-12) / (2 * math.pi))
            for turn in range(first, last + 1):
                angle = min(high, max(low, base + turn * 2 * math.pi))
                if not any(abs(angle - existing) < 1e-10 for existing in solutions):
                    solutions.append(angle)
        return tuple(sorted(solutions))

    def closure_differential(self, target_m, target_jacobian, angle_rad):
        """Return d(crank angle)/dq and signed rod moment arm in metres.

        The target Jacobian is 3 x N in metres/radian. Positive rod axial force
        acts from the crank endpoint toward the target. The moment arm converts
        that tensile force to positive crank torque; compression is negative.
        """
        target = _array(target_m, (3,), "target_m")
        jacobian = np.asarray(target_jacobian, dtype=float)
        if jacobian.ndim != 2 or jacobian.shape[0] != 3 or not np.isfinite(jacobian).all():
            raise ValueError("target_jacobian must be finite and 3 x N")
        low, high = self.angle_range_rad
        if not low - 1e-12 <= angle_rad <= high + 1e-12:
            raise LinkageGeometryError("Crank angle is outside its configured range")
        endpoint, tangent = self.endpoint_and_tangent(angle_rad)
        rod = target - endpoint
        length = float(np.linalg.norm(rod))
        if abs(length - self.rod_length_m) > 1e-8 * self.rod_length_m:
            raise LinkageGeometryError("Crank angle does not close the specified rod")
        moment_arm = float(np.dot(rod / length, tangent))
        if abs(moment_arm) <= 1e-9 * self.radius_m:
            raise LinkageGeometryError("Rod/crank dead centre has no finite differential")
        return rod @ jacobian / (length * moment_arm), moment_arm


@dataclass(frozen=True, eq=False)
class TwoAxisRodAnkle:
    """Two fixed-shank cranks driving pitch(+Y) then roll(+X) through two rods.

    The pitch pivot is in the fixed frame. ``roll_offset_m`` is the roll pivot
    offset in the pitching frame; foot attachments are relative to that roll
    pivot in the neutral foot frame. This supports concurrent or offset axes.
    The name denotes kinematics only, not an adopted or complete ankle design.
    """

    drives: tuple[CrankRodDrive, CrankRodDrive]
    pitch_pivot_m: np.ndarray
    roll_offset_m: np.ndarray
    foot_attachments_m: np.ndarray

    def __post_init__(self):
        if len(self.drives) != 2 or not all(isinstance(d, CrankRodDrive) for d in self.drives):
            raise ValueError("Exactly two CrankRodDrive instances are required")
        object.__setattr__(self, "drives", tuple(self.drives))
        for name, shape in (
            ("pitch_pivot_m", (3,)), ("roll_offset_m", (3,)), ("foot_attachments_m", (2, 3))
        ):
            object.__setattr__(self, name, _array(getattr(self, name), shape, name))

    def targets_and_jacobians(self, joint_angles_rad):
        pitch, roll = _array(joint_angles_rad, (2,), "joint_angles_rad")
        cp, sp, cr, sr = math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
        ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
        dry = np.array([[-sp, 0, cp], [0, 0, 0], [-cp, 0, -sp]])
        rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        drx = np.array([[0, 0, 0], [0, -sr, -cr], [0, cr, -sr]])
        in_pitch_frame = self.foot_attachments_m @ rx.T + self.roll_offset_m
        targets = in_pitch_frame @ ry.T + self.pitch_pivot_m
        jacobians = np.stack(
            (in_pitch_frame @ dry.T, self.foot_attachments_m @ drx.T @ ry.T), axis=2
        )
        return targets, jacobians

    def inverse(self, joint_angles_rad, reference_motor_angles_rad):
        """Choose the nearest available branch to each supplied motor reference.

        Callers must track branches along trajectories and check limits,
        collisions and rod-end angles. Nearest selection alone does not prove
        a continuous or mechanically attainable path.
        """
        reference = _array(reference_motor_angles_rad, (2,), "reference_motor_angles_rad")
        targets, _ = self.targets_and_jacobians(joint_angles_rad)
        angles = []
        for drive, target, previous in zip(self.drives, targets, reference, strict=True):
            choices = drive.inverse_angles(target)
            if not choices:
                raise LinkageGeometryError("Requested foot pose has no allowed crank closure")
            angles.append(min(choices, key=lambda value: abs(value - previous)))
        return np.array(angles)

    def transmission(self, joint_angles_rad, motor_angles_rad):
        """Return motor-angle Jacobian (2 x 2) and signed rod moment arms (2,)."""
        angles = _array(motor_angles_rad, (2,), "motor_angles_rad")
        targets, target_jacobians = self.targets_and_jacobians(joint_angles_rad)
        rows, arms = [], []
        for drive, target, jac, angle in zip(
            self.drives, targets, target_jacobians, angles, strict=True
        ):
            row, arm = drive.closure_differential(target, jac, angle)
            rows.append(row)
            arms.append(arm)
        return np.array(rows), np.array(arms)

    def static_loads(self, joint_angles_rad, motor_angles_rad, foot_generalized_torque_nm):
        """Ideal motor torques and signed tensile rod forces for a foot torque.

        Torque is conjugate to pitch/roll coordinates, not an arbitrary world
        torque vector. Virtual work gives tau_foot = J.T @ tau_motor. No inertia,
        gravity, friction, gearing, efficiency or safety factor is added here.
        """
        torque = _array(foot_generalized_torque_nm, (2,), "foot_generalized_torque_nm")
        jacobian, arms = self.transmission(joint_angles_rad, motor_angles_rad)
        if np.linalg.cond(jacobian) > 1e12:
            raise LinkageGeometryError("Ankle differential is numerically singular")
        motor_torques = np.linalg.solve(jacobian.T, torque)
        # Tension pulls the crank endpoint toward the foot attachment, so crank
        # equilibrium is tau_motor + tension * moment_arm = 0. The foot feels
        # the opposite rod force. Negative tension therefore means compression.
        return motor_torques, -motor_torques / arms
