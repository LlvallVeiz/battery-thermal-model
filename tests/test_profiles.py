"""Tests for current profiles."""

import unittest

from battery_thermal_model.profiles import (
    ConstantCurrent,
    PointsProfile,
    PulseProfile,
    SegmentProfile,
    profile_from_dict,
)


class TestProfiles(unittest.TestCase):
    def test_constant(self):
        self.assertEqual(ConstantCurrent(3.0).current_at(999.0), 3.0)

    def test_pulse_timing(self):
        pulse = PulseProfile(on_current_a=5.0, on_duration_s=60.0, off_duration_s=120.0)
        self.assertEqual(pulse.current_at(0.0), 5.0)
        self.assertEqual(pulse.current_at(59.0), 5.0)
        self.assertEqual(pulse.current_at(60.0), 0.0)
        self.assertEqual(pulse.current_at(180.0), 5.0)
        self.assertAlmostEqual(pulse.duty_cycle, 1.0 / 3.0)

    def test_segments(self):
        profile = SegmentProfile(((100.0, 2.0), (50.0, 4.0)))
        self.assertEqual(profile.current_at(50.0), 2.0)
        self.assertEqual(profile.current_at(120.0), 4.0)
        self.assertEqual(profile.current_at(200.0), 0.0)
        self.assertEqual(profile.total_duration_s, 150.0)

    def test_points_interpolation(self):
        profile = PointsProfile(((0.0, 0.0), (100.0, 10.0), (200.0, 0.0)))
        self.assertAlmostEqual(profile.current_at(50.0), 5.0)
        self.assertAlmostEqual(profile.current_at(150.0), 5.0)
        self.assertAlmostEqual(profile.current_at(500.0), 0.0)

    def test_profile_from_dict_c_rate(self):
        profile = profile_from_dict({"type": "constant", "c_rate": 2.0}, 2.6)
        self.assertAlmostEqual(profile.current_at(0.0), 5.2)

    def test_profile_from_dict_pulse(self):
        profile = profile_from_dict(
            {"type": "pulse", "current_a": 7.8, "on_s": 30, "off_s": 90}, 2.6
        )
        self.assertEqual(profile.current_at(10.0), 7.8)
        self.assertEqual(profile.current_at(60.0), 0.0)

    def test_profile_from_dict_unknown(self):
        with self.assertRaises(ValueError):
            profile_from_dict({"type": "nope"}, 2.6)

    def test_points_must_be_sorted(self):
        with self.assertRaises(ValueError):
            PointsProfile(((10.0, 1.0), (5.0, 2.0)))


if __name__ == "__main__":
    unittest.main()
