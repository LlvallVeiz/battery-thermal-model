"""Tests for the internal-resistance model."""

import math
import unittest

from battery_thermal_model.cell import default_18650
from battery_thermal_model.resistance import arrhenius_factor, internal_resistance, soc_factor


class TestResistance(unittest.TestCase):
    def test_reference_point(self):
        # At T_ref and SOC=1, R must equal R_ref = 0.050 ohm by construction.
        cell = default_18650()
        self.assertAlmostEqual(internal_resistance(cell, 298.15, 1.0), 0.050)

    def test_arrhenius_factor_at_ref_is_one(self):
        self.assertAlmostEqual(arrhenius_factor(default_18650(), 298.15), 1.0)

    def test_resistance_rises_when_cold(self):
        cell = default_18650()
        cold = internal_resistance(cell, 273.15, 0.8)
        warm = internal_resistance(cell, 313.15, 0.8)
        self.assertGreater(cold, warm)

    def test_soc_factor_normalised(self):
        self.assertAlmostEqual(soc_factor(1.0), 1.0)
        # Hand calc: (1+0.8)/(1+0.8*exp(-4)) = 1.8/1.01465 = 1.7740
        expected = 1.8 / (1.0 + 0.8 * math.exp(-4.0))
        self.assertAlmostEqual(soc_factor(0.0), expected)

    def test_resistance_rises_at_low_soc(self):
        cell = default_18650()
        self.assertGreater(
            internal_resistance(cell, 298.15, 0.1),
            internal_resistance(cell, 298.15, 0.9),
        )

    def test_invalid_temperature(self):
        with self.assertRaises(ValueError):
            arrhenius_factor(default_18650(), 0.0)


if __name__ == "__main__":
    unittest.main()
