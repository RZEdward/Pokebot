import math
import unittest

import numpy as np

from robot_twin.engineering.rod_linkage import (
    CrankRodDrive,
    LinkageGeometryError,
    TwoAxisRodAnkle,
)


def symmetric_ankle(offset=(0, 0, 0)):
    attachments = np.array([[0.04, 0.04, 0], [0.04, -0.04, 0]])
    drives = []
    for point in attachments:
        center = np.array([0, point[1], 0.2])
        endpoint = center + [0.04, 0, 0]
        length = np.linalg.norm(point + offset - endpoint)
        drives.append(CrankRodDrive(center, [0, 1, 0], [1, 0, 0], 0.04, length))
    return TwoAxisRodAnkle(tuple(drives), [0, 0, 0], offset, attachments)


class CrankClosureTests(unittest.TestCase):
    def test_known_circle_intersections_and_range_selection(self):
        drive = CrankRodDrive([0, 0, 0], [0, 0, 7], [3, 0, 2], 1, 1)
        np.testing.assert_allclose(drive.inverse_angles([1, 0, 0]), [-math.pi / 3, math.pi / 3])
        limited = CrankRodDrive([0, 0, 0], [0, 0, 1], [1, 0, 0], 1, 1, (0, math.pi))
        np.testing.assert_allclose(limited.inverse_angles([1, 0, 0]), [math.pi / 3])
        self.assertEqual(drive.inverse_angles([3, 0, 0]), ())

    def test_out_of_plane_target_retains_three_dimensional_rod_length(self):
        drive = CrankRodDrive([0, 0, 0], [0, 0, 1], [1, 0, 0], 1, math.sqrt(2))
        target = np.array([1, 0, 1])
        for angle in drive.inverse_angles(target):
            endpoint, _ = drive.endpoint_and_tangent(angle)
            self.assertAlmostEqual(np.linalg.norm(target - endpoint), math.sqrt(2))
        self.assertEqual(len(drive.inverse_angles(target)), 2)

    def test_underdetermined_closure_and_dead_centre_fail_explicitly(self):
        drive = CrankRodDrive([0, 0, 0], [0, 0, 1], [1, 0, 0], 1, 1)
        with self.assertRaisesRegex(LinkageGeometryError, "underdetermined"):
            drive.inverse_angles([0, 0, 0])
        self.assertEqual(drive.inverse_angles([2, 0, 0]), (0,))
        with self.assertRaisesRegex(LinkageGeometryError, "dead centre"):
            drive.closure_differential([2, 0, 0], np.eye(3), 0)
        with self.assertRaisesRegex(LinkageGeometryError, "does not close"):
            drive.closure_differential([1, 0, 0], np.eye(3), 0)

    def test_invalid_dimensions_axes_and_nonfinite_inputs(self):
        for axis, reference, radius, length in (
            ([0, 0, 0], [1, 0, 0], 1, 1),
            ([1, 0, 0], [1, 0, 0], 1, 1),
            ([0, 0, 1], [1, 0, 0], 0, 1),
            ([0, 0, 1], [1, 0, 0], 1, float("nan")),
        ):
            with self.subTest(axis=axis, radius=radius, length=length), self.assertRaises(ValueError):
                CrankRodDrive([0, 0, 0], axis, reference, radius, length)
        with self.assertRaises(ValueError):
            CrankRodDrive([0, 0, 0], [0, 0, 1], [1, 0, 0], 1, 1, (-4, 4))

    def test_direction_magnitude_does_not_change_geometry(self):
        for scale in (1e-250, 1, 1e250):
            drive = CrankRodDrive(
                [0, 0, 0], [0, 0, scale], [scale, 0, scale], 1, 1
            )
            np.testing.assert_allclose(
                drive.inverse_angles([1, 0, 0]), [-math.pi / 3, math.pi / 3]
            )


class DifferentialAnkleTests(unittest.TestCase):
    def test_known_neutral_differential_and_force_levers(self):
        ankle = symmetric_ankle()
        angles = ankle.inverse([0, 0], [0, 0])
        np.testing.assert_allclose(angles, [0, 0], atol=1e-14)
        jacobian, arms = ankle.transmission([0, 0], angles)
        np.testing.assert_allclose(jacobian, [[1, -1], [1, 1]], atol=1e-13)
        np.testing.assert_allclose(arms, [0.04, 0.04])
        motor_torques, rod_forces = ankle.static_loads([0, 0], angles, [40, 0])
        np.testing.assert_allclose(motor_torques, [20, 20])
        np.testing.assert_allclose(rod_forces, [-500, -500])
        motor_torques, rod_forces = ankle.static_loads([0, 0], angles, [0, 40])
        np.testing.assert_allclose(motor_torques, [-20, 20])
        np.testing.assert_allclose(rod_forces, [500, -500])

    def test_closed_rods_and_analytical_jacobians_against_finite_differences(self):
        step = 1e-6
        for offset in ((0, 0, 0), (0.01, 0, -0.03)):
            ankle = symmetric_ankle(offset)
            for joints in ([0.12, -0.08], [-0.16, 0.1], [0.0, 0.2]):
                with self.subTest(offset=offset, joints=joints):
                    joints = np.array(joints)
                    angles = ankle.inverse(joints, [0, 0])
                    targets, target_jacobians = ankle.targets_and_jacobians(joints)
                    jacobian, _ = ankle.transmission(joints, angles)
                    fd_motor = np.empty((2, 2))
                    fd_target = np.empty((2, 3, 2))
                    for column in range(2):
                        delta = np.eye(2)[column] * step
                        fd_motor[:, column] = (
                            ankle.inverse(joints + delta, angles)
                            - ankle.inverse(joints - delta, angles)
                        ) / (2 * step)
                        fd_target[:, :, column] = (
                            ankle.targets_and_jacobians(joints + delta)[0]
                            - ankle.targets_and_jacobians(joints - delta)[0]
                        ) / (2 * step)
                    np.testing.assert_allclose(jacobian, fd_motor, rtol=1e-7, atol=1e-9)
                    np.testing.assert_allclose(target_jacobians, fd_target, atol=1e-10)
                    for drive, target, angle in zip(ankle.drives, targets, angles, strict=True):
                        endpoint, _ = drive.endpoint_and_tangent(angle)
                        self.assertAlmostEqual(np.linalg.norm(target - endpoint), drive.rod_length_m)

    def test_virtual_work_and_rod_force_equilibrium_at_bent_pose(self):
        ankle = symmetric_ankle((0.01, 0, -0.03))
        joints = [0.2, -0.15]
        angles = ankle.inverse(joints, [0, 0])
        jacobian, arms = ankle.transmission(joints, angles)
        foot_torque = np.array([30, -12])
        motor_torque, rod_force = ankle.static_loads(joints, angles, foot_torque)
        velocity = np.array([0.7, -0.4])
        self.assertAlmostEqual(foot_torque @ velocity, motor_torque @ (jacobian @ velocity))
        targets, derivatives = ankle.targets_and_jacobians(joints)
        generalized = np.zeros(2)
        for drive, target, derivative, angle, force in zip(
            ankle.drives, targets, derivatives, angles, rod_force, strict=True
        ):
            endpoint, _ = drive.endpoint_and_tangent(angle)
            direction = (target - endpoint) / drive.rod_length_m
            generalized += derivative.T @ (-force * direction)
        np.testing.assert_allclose(generalized, foot_torque)
        np.testing.assert_allclose(rod_force * arms, -motor_torque)

    def test_singular_two_rod_geometry_rejects_static_load_solution(self):
        ankle = symmetric_ankle()
        singular = TwoAxisRodAnkle(
            (ankle.drives[0], ankle.drives[0]), [0, 0, 0], [0, 0, 0],
            [[0.04, 0.04, 0], [0.04, 0.04, 0]],
        )
        angles = singular.inverse([0, 0], [0, 0])
        with self.assertRaisesRegex(LinkageGeometryError, "singular"):
            singular.static_loads([0, 0], angles, [10, 10])


if __name__ == "__main__":
    unittest.main()
