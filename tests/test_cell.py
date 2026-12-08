"""Tests for cell parameters and unit conversions."""

import math
import unittest

from battery_thermal_model.cell import CellParams, cell_from_dict, default_18650
from battery_thermal_model.units import c_rate_to_current, c_to_k, current_to_c_rate, k_to_c


class TestCell(unittest.TestCase):
    def test_surface_area_hand_calc(self):
        # A = pi*d*h + 2*pi*r^2 = pi*0.018*0.065 + 2*pi*0.009^2 = 0.0041846014 m2
        expected = math.pi * 0.018 * 0.065 + 2 * math.pi * 0.009**2
        self.assertAlmostEqual(default_18650().surface_area_m2, expected, places=12)
        self.assertAlmostEqual(expected, 0.0041846014, places=9)

    def test_thermal_capacitance(self):
        # C = m*cp = 0.045 * 1000 = 45 J/K
        self.assertAlmostEqual(default_18650().thermal_capacitance_j_per_k, 45.0)

    def test_core_surface_split_sums_to_total(self):
        cell = default_18650()
        total = cell.core_capacitance_j_per_k + cell.surface_capacitance_j_per_k
        self.assertAlmostEqual(total, cell.thermal_capacitance_j_per_k)

    def test_invalid_mass_rejected(self):
        with self.assertRaises(ValueError):
            CellParams(mass_kg=0.0)

    def test_cell_from_dict_partial(self):
        cell = cell_from_dict({"capacity_ah": 3.0})
        self.assertEqual(cell.capacity_ah, 3.0)
        self.assertEqual(cell.mass_kg, 0.045)

    def test_cell_from_dict_unknown_key(self):
        with self.assertRaises(ValueError):
            cell_from_dict({"bogus": 1})


class TestUnits(unittest.TestCase):
    def test_temperature_round_trip(self):
        self.assertAlmostEqual(k_to_c(c_to_k(25.0)), 25.0)
        self.assertAlmostEqual(c_to_k(0.0), 273.15)

    def test_c_rate_conversion(self):
        self.assertAlmostEqual(c_rate_to_current(2.0, 2.6), 5.2)
        self.assertAlmostEqual(current_to_c_rate(5.2, 2.6), 2.0)

    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):
            c_rate_to_current(1.0, 0.0)


if __name__ == "__main__":
    unittest.main()
