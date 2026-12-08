"""Tests for plots and report bundles."""

import tempfile
import unittest
from pathlib import Path

from battery_thermal_model.cell import default_18650
from battery_thermal_model.cooling import get_cooling
from battery_thermal_model.plots import plot_cooling_comparison, plot_current_and_heat, plot_temperature
from battery_thermal_model.profiles import ConstantCurrent
from battery_thermal_model.report import build_report_bundle, metrics_markdown
from battery_thermal_model.metrics import compute_metrics
from battery_thermal_model.simulation import SimConfig, run_simulation


def _result(model="one_node", cooling="natural"):
    return run_simulation(
        default_18650(),
        get_cooling(cooling),
        ConstantCurrent(2.6),
        SimConfig(duration_s=600.0, dt_s=2.0, model=model),
    )


class TestPlotsReport(unittest.TestCase):
    def test_plot_temperature_writes_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = plot_temperature(_result(), Path(tmp) / "t.png")
            self.assertTrue(path.exists())
            self.assertGreater(path.stat().st_size, 1000)

    def test_plot_two_node(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = plot_temperature(_result(model="two_node"), Path(tmp) / "t2.png")
            self.assertTrue(path.exists())

    def test_plot_comparison_and_current(self):
        results = {"natural": _result(), "forced_air": _result(cooling="forced_air")}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(plot_cooling_comparison(results, Path(tmp) / "c.png").exists())
            self.assertTrue(plot_current_and_heat(results["natural"], Path(tmp) / "h.png").exists())

    def test_report_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = build_report_bundle(_result(), tmp, name="unit-test")
            for path in files.values():
                self.assertTrue(path.exists())
            text = files["markdown"].read_text(encoding="utf-8")
            self.assertIn("Peak temperature", text)
            self.assertIn("Not a safety certification tool", text)

    def test_metrics_markdown_contains_peak(self):
        result = _result()
        text = metrics_markdown("x", result, compute_metrics(result))
        self.assertIn(f"{compute_metrics(result).peak_temp_c:.3f}", text)


if __name__ == "__main__":
    unittest.main()
