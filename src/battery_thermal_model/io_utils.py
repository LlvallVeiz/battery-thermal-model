"""Scenario loading and CSV output helpers."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .cell import CellParams, cell_from_dict, default_18650
from .cooling import CoolingStrategy, custom_cooling, get_cooling
from .profiles import CurrentProfile, profile_from_dict
from .simulation import SimConfig, SimulationResult


def load_scenario(path: str | Path) -> dict:
    """Load a scenario JSON file."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def build_from_scenario(
    scenario: dict,
) -> tuple[CellParams, CoolingStrategy, CurrentProfile, SimConfig]:
    """Build (cell, cooling, profile, config) from a scenario dictionary."""
    cell = cell_from_dict(scenario["cell"]) if "cell" in scenario else default_18650()

    cooling_block = scenario.get("cooling", {"strategy": "natural"})
    if "h_w_per_m2_k" in cooling_block:
        cooling = custom_cooling(float(cooling_block["h_w_per_m2_k"]))
    else:
        cooling = get_cooling(str(cooling_block.get("strategy", "natural")))

    profile = profile_from_dict(scenario["profile"], cell.capacity_ah)

    config = SimConfig(
        duration_s=float(scenario["duration_s"]),
        dt_s=float(scenario.get("dt_s", 1.0)),
        ambient_c=float(scenario.get("ambient_c", 25.0)),
        initial_temp_c=float(scenario.get("initial_temp_c", scenario.get("ambient_c", 25.0))),
        initial_soc=float(scenario.get("initial_soc", 1.0)),
        model=str(scenario.get("model", "one_node")),
        integrator=str(scenario.get("integrator", "rk4")),
    )
    return cell, cooling, profile, config


def write_timeseries_csv(result: SimulationResult, path: str | Path) -> Path:
    """Write the simulation time series to a CSV file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "time_s",
                "current_a",
                "soc",
                "heat_w",
                "heat_out_w",
                "temp_c",
                "surface_temp_c",
            ]
        )
        for i in range(len(result.time_s)):
            writer.writerow(
                [
                    f"{result.time_s[i]:.3f}",
                    f"{result.current_a[i]:.6f}",
                    f"{result.soc[i]:.6f}",
                    f"{result.heat_w[i]:.6f}",
                    f"{result.heat_out_w[i]:.6f}",
                    f"{result.temp_c[i]:.6f}",
                    f"{result.surface_temp_c[i]:.6f}",
                ]
            )
    return path


def write_rows_csv(rows: list[dict], path: str | Path) -> Path:
    """Write a list of dictionaries to CSV (keys of the first row are headers)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError("rows must not be empty")
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path
