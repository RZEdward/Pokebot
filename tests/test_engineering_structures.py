import math
import unittest

from robot_twin.engineering.structures import RectangularTube, cantilever_screen, gravity_moment_nm


class StructuralScreenTests(unittest.TestCase):
    def test_square_section_known_subtraction(self):
        tube = RectangularTube(1, 1, 0.25)
        self.assertAlmostEqual(tube.area_m2, 0.75)
        self.assertEqual(tube.second_moments_m4, (0.078125, 0.078125))

    def test_known_cantilever_and_axial_superposition(self):
        response = cantilever_screen(RectangularTube(1, 1, 0.25), 2, (3, 0, 7.5), 1000)
        self.assertAlmostEqual(response["tip_deflection_x_m"], 0.1024)
        self.assertAlmostEqual(response["max_absolute_corner_stress_pa"], 48.4)

    def test_axis_exchange_and_load_sign(self):
        a = cantilever_screen(RectangularTube(0.04, 0.02, 0.002), 0.33, (100, 0, 0), 69e9)
        b = cantilever_screen(RectangularTube(0.02, 0.04, 0.002), 0.33, (0, -100, 0), 69e9)
        self.assertAlmostEqual(a["tip_deflection_x_m"], -b["tip_deflection_y_m"])
        self.assertAlmostEqual(
            a["max_absolute_corner_stress_pa"], b["max_absolute_corner_stress_pa"]
        )

    def test_invalid_inputs_rejected(self):
        for dims in ((0.01, 0.01, 0.006), (math.nan, 1, 0.1), (1, 1, 0)):
            with self.assertRaises(ValueError):
                RectangularTube(*dims)
        with self.assertRaises(ValueError):
            cantilever_screen(RectangularTube(1, 1, 0.1), 0, (1, 2, 3), 1)
        with self.assertRaises(ValueError):
            gravity_moment_nm(20, 0.1, 2)

    def test_point_resultant_gravity_moment(self):
        self.assertAlmostEqual(gravity_moment_nm(30, 0.2, 0.5), 29.41995)


if __name__ == "__main__":
    unittest.main()
