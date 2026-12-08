"""Tests for metrics, pack scaling, and energy conservation."""

import unittest

import numpy as np

from battery_thermal_model.cell import default_18650
from battery_thermal_model.cooling import get_cooling
from battery_thermal_model.metrics import compute_metrics, time_to_threshold
from battery_thermal_model.pack import scale_to_pack
from battery_thermal_model.profiles import ConstantCurrent
from battery_thermal_model.simulation import SimConfig, run_simulation


def _run(cooling="natural", model="one_node"):
    return run_simulation(
        default_18650(),
        get_cooling(cooling),
        ConstantCurrent(5.2),
        SimConfig(duration_s=1800.0, dt_s=1.0, model=model),
    )


class TestMetrics(unittest.TestCase):
    def test_energy_conservation(self):
        # Generated = stored + rejected, within 1 % (trapezoid tolerance).
        metrics = compute_metrics(_run())
        self.assertLess(abs(metrics.energy_residual_percent), 1.0)
        self.assertAlmostEqual(
            metrics.total_heat_j,
            metrics.stored_energy_j + metrics.total_heat_out_j,
            delta=0.01 * metrics.total_heat_j,
        )

    def test_energy_conservation_two_node(self):
        metrics = compute_metrics(_run(model="two_node"))
        self.assertLess(abs(metrics.energy_residual_percent), 1.0)

    def test_peak_and_final(self):
        result = _run()
        metrics = compute_metrics(result)
        self.assertAlmostEqual(metrics.peak_temp_c, float(np.max(result.temp_c)))
        self.assertAlmostEqual(metrics.final_temp_c, float(result.temp_c[-1]))

    def test_time_to_threshold_interpolation(self):
        times = np.array([0.0, 10.0, 20.0])
        temps = np.array([20.0, 30.0, 50.0])
        # Crossing 40 degC halfway between t=10 and t=20 -> 15 s
        self.assertAlmostEqual(time_to_threshold(times, temps, 40.0), 15.0)

    def test_time_to_threshold_not_reached(self):
        times = np.array([0.0, 10.0])
        temps = np.array([20.0, 25.0])
        self.assertIsNone(time_to_threshold(times, temps, 45.0))

    def test_cold_plate_beats_natural(self):
        natural = compute_metrics(_run("natural"))
        cold = compute_metrics(_run("cold_plate"))
        self.assertLess(cold.peak_temp_c, natural.peak_temp_c)

    def test_charge_throughput(self):
        # 5.2 A for 1800 s = 2.6 Ah, but SOC hits 0 at 1800 s exactly (full cell).
        metrics = compute_metrics(_run())
        self.assertAlmostEqual(metrics.charge_throughput_ah, 2.6, delta=0.01)


class TestPack(unittest.TestCase):
    def test_pack_scales_energies(self):
        result = _run()
        metrics = compute_metrics(result)
        pack = scale_to_pack(result, 24)
        self.assertAlmostEqual(pack.total_heat_j, metrics.total_heat_j * 24)
        self.assertAlmostEqual(pack.peak_temp_c, metrics.peak_temp_c)
        self.assertAlmostEqual(pack.total_thermal_capacitance_j_per_k, 45.0 * 24)

    def test_pack_rejects_zero_cells(self):
        with self.assertRaises(ValueError):
            scale_to_pack(_run(), 0)


if __name__ == "__main__":
    unittest.main()
