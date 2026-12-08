"""Tests for scenario IO, CSV output, and the CLI."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from battery_thermal_model.cli import main
from battery_thermal_model.io_utils import build_from_scenario, write_timeseries_csv
from battery_thermal_model.simulation import run_simulation

SCENARIO = {
    "name": "test-scenario",
    "duration_s": 600,
    "dt_s": 2.0,
    "ambient_c": 25.0,
    "model": "one_node",
    "cooling": {"strategy": "forced_air"},
    "profile": {"type": "constant", "c_rate": 1.0},
}


class TestIO(unittest.TestCase):
    def test_build_from_scenario(self):
        cell, cooling, profile, config = build_from_scenario(SCENARIO)
        self.assertEqual(cooling.name, "forced_air")
        self.assertAlmostEqual(profile.current_at(0.0), 2.6)
        self.assertEqual(config.duration_s, 600.0)
        self.assertEqual(cell.capacity_ah, 2.6)

    def test_csv_round_trip(self):
        cell, cooling, profile, config = build_from_scenario(SCENARIO)
        result = run_simulation(cell, cooling, profile, config)
        with tempfile.TemporaryDirectory() as tmp:
            path = write_timeseries_csv(result, Path(tmp) / "out.csv")
            with open(path, newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), len(result.time_s))
        self.assertAlmostEqual(float(rows[-1]["temp_c"]), result.final_temp_c, places=5)


class TestCLI(unittest.TestCase):
    def _write_scenario(self, tmp: str) -> str:
        path = Path(tmp) / "scenario.json"
        path.write_text(json.dumps(SCENARIO), encoding="utf-8")
        return str(path)

    def test_simulate_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = main(["simulate", self._write_scenario(tmp)])
        self.assertEqual(code, 0)

    def test_validate_command(self):
        self.assertEqual(main(["validate"]), 0)

    def test_compare_cooling_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = main(["compare-cooling", self._write_scenario(tmp), "--out-dir", tmp])
            self.assertEqual(code, 0)
            self.assertTrue((Path(tmp) / "cooling_comparison.csv").exists())
            self.assertTrue((Path(tmp) / "cooling_comparison.png").exists())

    def test_report_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bundle"
            code = main(["report", self._write_scenario(tmp), "--out-dir", str(out)])
            self.assertEqual(code, 0)
            for name in ("report.md", "report.html", "timeseries.csv", "temperature.png"):
                self.assertTrue((out / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
