"""Tests for cooling strategies and lumped thermal derivatives."""

import unittest

from battery_thermal_model.cell import default_18650
from battery_thermal_model.cooling import custom_cooling, get_cooling, list_cooling
from battery_thermal_model.thermal import (
    adiabatic_rise,
    one_node_derivative,
    steady_state_one_node,
    steady_state_two_node,
    two_node_derivatives,
)


class TestCooling(unittest.TestCase):
    def test_known_strategies(self):
        self.assertEqual(
            set(list_cooling()), {"adiabatic", "natural", "forced_air", "cold_plate"}
        )

    def test_h_ordering(self):
        self.assertLess(get_cooling("natural").h_w_per_m2_k, get_cooling("forced_air").h_w_per_m2_k)
        self.assertLess(get_cooling("forced_air").h_w_per_m2_k, get_cooling("cold_plate").h_w_per_m2_k)

    def test_heat_removal_hand_calc(self):
        # Q = h*A*dT = 10 * 0.0041846014 * 10 = 0.41846014 W
        cooling = custom_cooling(10.0)
        q = cooling.heat_removal_w(0.0041846014, 35.0, 25.0)
        self.assertAlmostEqual(q, 0.41846014, places=8)

    def test_unknown_strategy(self):
        with self.assertRaises(ValueError):
            get_cooling("magic")

    def test_negative_h_rejected(self):
        with self.assertRaises(ValueError):
            custom_cooling(-1.0)


class TestThermal(unittest.TestCase):
    def test_one_node_derivative_hand_calc(self):
        # C=45 J/K, Q=1 W, hA=0 at T=sink -> dT/dt = 1/45 K/s
        cell = default_18650()
        d = one_node_derivative(cell, get_cooling("adiabatic"), 25.0, 1.0, 25.0)
        self.assertAlmostEqual(d, 1.0 / 45.0)

    def test_one_node_derivative_at_steady_state_is_zero(self):
        cell = default_18650()
        cooling = custom_cooling(10.0)
        t_ss = steady_state_one_node(cell, cooling, 1.0, 25.0)
        d = one_node_derivative(cell, cooling, t_ss, 1.0, 25.0)
        self.assertAlmostEqual(d, 0.0, places=12)

    def test_steady_state_hand_calc(self):
        # T_ss = 25 + 1/(10*0.0041846014) = 48.897139 degC
        cell = default_18650()
        t_ss = steady_state_one_node(cell, custom_cooling(10.0), 1.0, 25.0)
        self.assertAlmostEqual(t_ss, 48.897139, places=6)

    def test_two_node_steady_state_hand_calc(self):
        # Ts = 48.897139; Tc = Ts + Q/G = 48.897139 + 1/0.35 = 51.754281
        cell = default_18650()
        core, surface = steady_state_two_node(cell, custom_cooling(10.0), 1.0, 25.0)
        self.assertAlmostEqual(surface, 48.897139, places=6)
        self.assertAlmostEqual(core, 51.754281, places=6)

    def test_two_node_derivatives_at_steady_state_zero(self):
        cell = default_18650()
        cooling = custom_cooling(10.0)
        core, surface = steady_state_two_node(cell, cooling, 1.0, 25.0)
        d_core, d_surface = two_node_derivatives(cell, cooling, core, surface, 1.0, 25.0)
        self.assertAlmostEqual(d_core, 0.0, places=12)
        self.assertAlmostEqual(d_surface, 0.0, places=12)

    def test_adiabatic_rise_hand_calc(self):
        # dT = Q*t/C = 0.5*1800/45 = 20 K
        self.assertAlmostEqual(adiabatic_rise(default_18650(), 0.5, 1800.0), 20.0)

    def test_steady_state_requires_cooling(self):
        with self.assertRaises(ValueError):
            steady_state_one_node(default_18650(), get_cooling("adiabatic"), 1.0, 25.0)


if __name__ == "__main__":
    unittest.main()
