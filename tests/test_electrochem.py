"""Tests for the electrochemical helper curves."""

import unittest

from battery_thermal_model.electrochem import dudt_table, entropic_coefficient, open_circuit_voltage


class TestElectrochem(unittest.TestCase):
    def test_ocv_endpoints(self):
        self.assertAlmostEqual(open_circuit_voltage(0.0), 3.0)
        self.assertAlmostEqual(open_circuit_voltage(1.0), 4.2)

    def test_ocv_monotonic(self):
        values = [open_circuit_voltage(s / 10) for s in range(11)]
        self.assertEqual(values, sorted(values))

    def test_ocv_clamps_soc(self):
        self.assertAlmostEqual(open_circuit_voltage(-0.5), 3.0)
        self.assertAlmostEqual(open_circuit_voltage(1.5), 4.2)

    def test_dudt_table_nodes(self):
        for soc, value in dudt_table():
            self.assertAlmostEqual(entropic_coefficient(soc), value)

    def test_dudt_interpolation_midpoint(self):
        # Between SOC 0.2 (-0.00025) and 0.4 (-0.00035): midpoint -0.00030
        self.assertAlmostEqual(entropic_coefficient(0.3), -0.00030)

    def test_dudt_magnitude_order(self):
        for soc, value in dudt_table():
            self.assertLessEqual(abs(value), 0.001)


if __name__ == "__main__":
    unittest.main()
