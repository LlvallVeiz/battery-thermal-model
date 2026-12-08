"""Tests for the simulation engine, anchored to analytic expectations."""

import unittest

from battery_thermal_model.cell import default_18650
from battery_thermal_model.cooling import custom_cooling, get_cooling
from battery_thermal_model.profiles import ConstantCurrent
from battery_thermal_model.simulation import SimConfig, run_simulation


def _fixed_run(model="one_node", heat=1.0, h=10.0, duration=15000.0, dt=2.0, integrator="rk4"):
    config = SimConfig(
        duration_s=duration, dt_s=dt, model=model, integrator=integrator, fixed_heat_w=heat
    )
    return run_simulation(default_18650(), custom_cooling(h), ConstantCurrent(0.0), config)


class TestSimulation(unittest.TestCase):
    def test_steady_state_matches_analytic(self):
        # Analytic: 48.897139 degC (see docs/VALIDATION.md)
        result = _fixed_run()
        self.assertAlmostEqual(result.final_temp_c, 48.897139, delta=0.05)

    def test_adiabatic_matches_analytic(self):
        # Analytic: 25 + 0.5*1800/45 = 45.0 degC
        result = _fixed_run(heat=0.5, h=0.0, duration=1800.0, dt=1.0)
        self.assertAlmostEqual(result.final_temp_c, 45.0, delta=1e-6)

    def test_two_node_core_hotter_than_surface(self):
        result = _fixed_run(model="two_node")
        self.assertGreater(result.temp_c[-1], result.surface_temp_c[-1])
        self.assertAlmostEqual(result.final_temp_c, 51.754281, delta=0.05)

    def test_coulomb_counting(self):
        # 2.6 A for 1800 s removes exactly half of 2.6 Ah -> SOC 0.5
        result = run_simulation(
            default_18650(),
            get_cooling("natural"),
            ConstantCurrent(2.6),
            SimConfig(duration_s=1800.0, dt_s=1.0, initial_soc=1.0),
        )
        self.assertAlmostEqual(result.final_soc, 0.5, places=9)

    def test_soc_clamps_at_zero_and_current_stops(self):
        result = run_simulation(
            default_18650(),
            get_cooling("natural"),
            ConstantCurrent(2.6),
            SimConfig(duration_s=7200.0, dt_s=2.0, initial_soc=1.0),
        )
        self.assertAlmostEqual(result.final_soc, 0.0, places=9)
        self.assertEqual(float(result.current_a[-1]), 0.0)

    def test_rk4_and_euler_agree_closely(self):
        rk4 = _fixed_run(duration=3600.0, dt=1.0, integrator="rk4")
        euler = _fixed_run(duration=3600.0, dt=1.0, integrator="euler")
        self.assertAlmostEqual(rk4.final_temp_c, euler.final_temp_c, delta=0.05)

    def test_dt_refinement_converges(self):
        coarse = _fixed_run(duration=3600.0, dt=10.0)
        fine = _fixed_run(duration=3600.0, dt=1.0)
        self.assertAlmostEqual(coarse.final_temp_c, fine.final_temp_c, delta=0.01)

    def test_discharge_heats_cell(self):
        result = run_simulation(
            default_18650(),
            get_cooling("natural"),
            ConstantCurrent(5.2),
            SimConfig(duration_s=1800.0, dt_s=1.0),
        )
        self.assertGreater(result.peak_temp_c, 25.0)

    def test_invalid_config_rejected(self):
        with self.assertRaises(ValueError):
            SimConfig(duration_s=100.0, model="three_node")
        with self.assertRaises(ValueError):
            SimConfig(duration_s=-5.0)


if __name__ == "__main__":
    unittest.main()
