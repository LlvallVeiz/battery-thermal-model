"""Tests for Bernardi heat generation, anchored to a hand calculation.

Hand calculation (independent of the code):
  I = 2.6 A, R = 0.050 ohm, T = 298.15 K, dU/dT = -0.0002 V/K
  Q_irr = I^2 * R = 6.76 * 0.050 = 0.338 W
  Q_rev = I * T * dU/dT = 2.6 * 298.15 * (-0.0002) = -0.155038 W
  Q_total = 0.182962 W
"""

import unittest

from battery_thermal_model.cell import default_18650
from battery_thermal_model.heat_generation import bernardi_heat, heat_generation


class TestBernardi(unittest.TestCase):
    def test_hand_calculation(self):
        terms = bernardi_heat(2.6, 298.15, 0.050, -0.0002)
        self.assertAlmostEqual(terms.irreversible_w, 0.338, places=12)
        self.assertAlmostEqual(terms.reversible_w, -0.155038, places=12)
        self.assertAlmostEqual(terms.total_w, 0.182962, places=12)

    def test_zero_current_zero_heat(self):
        terms = bernardi_heat(0.0, 298.15, 0.050, -0.0002)
        self.assertEqual(terms.total_w, 0.0)

    def test_irreversible_always_positive(self):
        for current in (-5.0, -1.0, 1.0, 5.0):
            self.assertGreaterEqual(bernardi_heat(current, 298.15, 0.05, 0.0).irreversible_w, 0)

    def test_reversible_sign_flips_with_current(self):
        discharge = bernardi_heat(2.0, 298.15, 0.05, -0.0002)
        charge = bernardi_heat(-2.0, 298.15, 0.05, -0.0002)
        self.assertLess(discharge.reversible_w, 0)
        self.assertGreater(charge.reversible_w, 0)

    def test_heat_generation_uses_models(self):
        cell = default_18650()
        terms = heat_generation(cell, 2.6, 298.15, 1.0)
        # At SOC=1, T_ref: R=0.05, dU/dT=-0.00005 -> Q=0.338-0.0387595
        self.assertAlmostEqual(terms.resistance_ohm, 0.050)
        self.assertAlmostEqual(terms.total_w, 0.338 + 2.6 * 298.15 * (-0.00005))

    def test_dudt_override(self):
        cell = default_18650()
        terms = heat_generation(cell, 2.6, 298.15, 0.5, dudt_override_v_per_k=0.0)
        self.assertEqual(terms.reversible_w, 0.0)


if __name__ == "__main__":
    unittest.main()
