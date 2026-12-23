import unittest

import numpy as np

from robot_twin.engineering.image_sampling import sample_repeating_image_uv
from robot_twin.engineering.optics import first_triangle_hits


class RepeatingImageUvTests(unittest.TestCase):
    def test_positive_v_is_image_row_and_negative_uv_repeats(self):
        image = np.array([[[10, 0, 0], [20, 0, 0]], [[30, 0, 0], [40, 0, 0]]])
        actual = sample_repeating_image_uv(image, [[.25, .25], [.25, .75], [-.25, -.25], [1., 0.]])
        np.testing.assert_array_equal(actual[:, 0], [10, 30, 40, 10])

    def test_invalid_image_and_nonfinite_uv_fail(self):
        image = np.ones((2, 2, 3))
        for invalid in (np.zeros((0, 2, 3)), np.zeros((2, 2)), np.zeros((2, 2, 2))):
            with self.subTest(shape=invalid.shape), self.assertRaises(ValueError):
                sample_repeating_image_uv(invalid, [[0., 0.]])
        with self.assertRaises(ValueError):
            sample_repeating_image_uv(image, [[float('nan'), 0.]])


class ApertureRayTests(unittest.TestCase):
    def setUp(self):
        self.triangle = np.array([[[-1, -1, 1], [1, -1, 1], [0, 1, 1]]], dtype=float)

    def test_distance_is_normalized_and_barycentric_position_matches(self):
        distance, face, bary = first_triangle_hits([0, 0, 0], [[0, 0, 8]], self.triangle)
        np.testing.assert_allclose(distance, [1])
        np.testing.assert_array_equal(face, [0])
        np.testing.assert_allclose(bary[0] @ self.triangle[0], [0, 0, 1])
        np.testing.assert_allclose(bary.sum(axis=1), [1])

    def test_frontmost_hit_and_miss_conventions(self):
        geometry = np.concatenate((self.triangle * 2, self.triangle))
        d, f, b = first_triangle_hits([0, 0, 0], [[0, 0, 1], [0, 0, -1], [1, 0, 0]], geometry)
        self.assertEqual(f.tolist(), [1, -1, -1])
        self.assertEqual(d[0], 1)
        self.assertTrue(np.isinf(d[1:]).all())
        self.assertTrue(np.isnan(b[1:]).all())

    def test_scale_winding_batching_and_per_ray_origins(self):
        origins = np.array([[0, 0, 0], [0, 0, -1]])
        directions = [[0, 0, 1], [0, 0, 1]]
        d, f, b = first_triangle_hits(origins, directions, self.triangle[:, ::-1], batch_size=1)
        np.testing.assert_allclose(d, [1, 2])
        np.testing.assert_array_equal(f, [0, 0])
        small = first_triangle_hits(origins * 0.001, directions, self.triangle[:, ::-1] * 0.001)
        np.testing.assert_allclose(small[0], d * 0.001)
        np.testing.assert_allclose(small[2], b)

    def test_invalid_geometry_fails(self):
        for rays, tri in (
            ([[0, 0, 0]], self.triangle),
            ([[np.nan, 0, 1]], self.triangle),
            ([[0, 0, 1]], np.zeros((1, 3, 3))),
        ):
            with self.subTest(rays=rays), self.assertRaises(ValueError):
                first_triangle_hits([0, 0, 0], rays, tri)


if __name__ == "__main__":
    unittest.main()
