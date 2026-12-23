from __future__ import annotations

import math
import unittest

from robot_twin.engineering.fasteners import (
    exposed_bolt_length_mm,
    screen_rectangular_bolt_pattern,
    screen_two_bolt_couple,
    sleeve_compression_sensitivity,
)


class FastenerScreenTests(unittest.TestCase):
    def test_ideal_couple_and_stresses_match_hand_calculation(self):
        result = screen_two_bolt_couple(
            torque_nm=10,
            spacing_mm=20,
            nominal_bolt_diameter_mm=5,
            tube_wall_thickness_mm=2,
            arm_plate_thickness_mm=6,
        )
        self.assertEqual(result["force_per_bolt_n"], 500)
        self.assertAlmostEqual(result["tube_bearing_one_wall_pa"], 50e6)
        self.assertAlmostEqual(result["tube_bearing_two_walls_equal_share_pa"], 25e6)
        self.assertAlmostEqual(result["arm_plate_bearing_pa"], 500 / (0.005 * 0.006))
        expected_shear = 500 / (math.pi * 0.005**2 / 4)
        self.assertAlmostEqual(result["bolt_single_shear_pa"], expected_shear)
        self.assertAlmostEqual(result["bolt_double_shear_equal_share_pa"], expected_shear / 2)

    def test_stress_scales_with_torque_and_inversely_with_spacing(self):
        base = screen_two_bolt_couple(
            torque_nm=10,
            spacing_mm=20,
            nominal_bolt_diameter_mm=5,
            tube_wall_thickness_mm=2,
            arm_plate_thickness_mm=6,
        )
        doubled_torque = screen_two_bolt_couple(
            torque_nm=20,
            spacing_mm=20,
            nominal_bolt_diameter_mm=5,
            tube_wall_thickness_mm=2,
            arm_plate_thickness_mm=6,
        )
        doubled_spacing = screen_two_bolt_couple(
            torque_nm=10,
            spacing_mm=40,
            nominal_bolt_diameter_mm=5,
            tube_wall_thickness_mm=2,
            arm_plate_thickness_mm=6,
        )
        self.assertEqual(doubled_torque["force_per_bolt_n"], base["force_per_bolt_n"] * 2)
        self.assertEqual(doubled_spacing["force_per_bolt_n"], base["force_per_bolt_n"] / 2)

    def test_target_utilization_and_exceedance(self):
        result = screen_two_bolt_couple(
            torque_nm=48,
            spacing_mm=15,
            nominal_bolt_diameter_mm=4,
            tube_wall_thickness_mm=2,
            arm_plate_thickness_mm=6,
            target_tube_bearing_stress_pa=120e6,
        )
        self.assertTrue(result["tube_bearing_one_wall_exceeds_target"])
        self.assertAlmostEqual(
            result["tube_bearing_one_wall_target_utilization"],
            result["tube_bearing_one_wall_pa"] / 120e6,
        )

    def test_nonpositive_or_nonfinite_inputs_are_rejected(self):
        inputs = {
            "torque_nm": 10,
            "spacing_mm": 20,
            "nominal_bolt_diameter_mm": 5,
            "tube_wall_thickness_mm": 2,
            "arm_plate_thickness_mm": 6,
        }
        for key, invalid in (
            ("spacing_mm", 0),
            ("nominal_bolt_diameter_mm", -4),
            ("torque_nm", math.inf),
        ):
            with self.subTest(key=key, invalid=invalid), self.assertRaises(ValueError):
                screen_two_bolt_couple(**(inputs | {key: invalid}))

    def test_rectangular_edge_and_pitch_ratios_match_geometry(self):
        result = screen_rectangular_bolt_pattern(
            points_xz_mm=[[50, 20], [50, 80]],
            bounds_xz_mm=(0, 100, 0, 100),
            nominal_bolt_diameter_mm=10,
        )
        self.assertEqual(result["minimum_edge_distance_mm"], 20)
        self.assertEqual(result["minimum_edge_ratio_to_nominal_diameter"], 2)
        self.assertEqual(result["pitch_ratio_to_nominal_diameter"], 6)
        self.assertTrue(result["all_edges_meet_nominal_2d_guidance"])
        self.assertTrue(result["pitch_meets_4d_guidance"])

    def test_edge_guidance_detects_minimum_edge_and_pitch_violations(self):
        result = screen_rectangular_bolt_pattern(
            points_xz_mm=[[50, 14], [50, 34]],
            bounds_xz_mm=(0, 100, 0, 100),
            nominal_bolt_diameter_mm=10,
        )
        self.assertEqual(result["minimum_edge_ratio_to_nominal_diameter"], 1.4)
        self.assertFalse(result["all_edges_meet_minimum_1_5d_guidance"])
        self.assertFalse(result["pitch_meets_4d_guidance"])

    def test_sleeve_annulus_compression_matches_area_and_load(self):
        result = sleeve_compression_sensitivity(
            sleeve_outer_diameter_mm=18,
            sleeve_inner_diameter_mm=8.8,
            loads_n=[1000, 5000, 10000, 15000],
        )
        expected_area = math.pi / 4 * (18**2 - 8.8**2)
        self.assertAlmostEqual(result["annular_area_mm2"], expected_area)
        self.assertAlmostEqual(
            result["cases"][0]["uniform_compression_stress_pa"], 1000 / (expected_area * 1e-6)
        )
        self.assertAlmostEqual(
            result["cases"][3]["uniform_compression_stress_pa"], 15 * result["cases"][0]["uniform_compression_stress_pa"]
        )

    def test_bolt_protrusion_is_length_minus_full_stack(self):
        protrusion = exposed_bolt_length_mm(
            underhead_length_mm=40,
            grip_stack_mm=[6, 20, 1.6, 1.6, 6.5],
        )
        self.assertAlmostEqual(protrusion, 4.3)

    def test_rectangular_and_sleeve_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            screen_rectangular_bolt_pattern(
                points_xz_mm=[[1, 1], [2, 2]],
                bounds_xz_mm=(0, 0, 0, 10),
                nominal_bolt_diameter_mm=8,
            )
        with self.assertRaises(ValueError):
            sleeve_compression_sensitivity(
                sleeve_outer_diameter_mm=8,
                sleeve_inner_diameter_mm=8.8,
                loads_n=[1000],
            )


if __name__ == "__main__":
    unittest.main()
