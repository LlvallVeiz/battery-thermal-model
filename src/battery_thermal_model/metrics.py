"""Analysis metrics computed from simulation results."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .simulation import SimulationResult

# Analysis thresholds in degrees Celsius. These are simulation markers only,
# not safety limits for real hardware.
DEFAULT_THRESHOLDS_C = (45.0, 60.0)


@dataclass(frozen=True)
class Metrics:
    """Summary metrics for one simulation run."""

    peak_temp_c: float
    peak_surface_temp_c: float
    max_core_surface_delta_k: float
    final_temp_c: float
    final_soc: float
    charge_throughput_ah: float
    total_heat_j: float
    total_heat_out_j: float
    stored_energy_j: float
    energy_residual_j: float
    energy_residual_percent: float
    mean_heat_w: float
    time_to_threshold_s: dict[float, float | None]


def _trapz(values: np.ndarray, times: np.ndarray) -> float:
    """Trapezoidal integral (manual, for numpy < 2.0 compatibility)."""
    widths = np.diff(times)
    heights = 0.5 * (values[:-1] + values[1:])
    return float(np.sum(widths * heights))


def time_to_threshold(
    times: np.ndarray, temps: np.ndarray, threshold_c: float
) -> float | None:
    """First time the temperature reaches ``threshold_c`` (linear interp)."""
    above = np.nonzero(temps >= threshold_c)[0]
    if len(above) == 0:
        return None
    idx = int(above[0])
    if idx == 0:
        return float(times[0])
    t0, t1 = float(times[idx - 1]), float(times[idx])
    y0, y1 = float(temps[idx - 1]), float(temps[idx])
    if y1 == y0:
        return t1
    return t0 + (threshold_c - y0) * (t1 - t0) / (y1 - y0)


def compute_metrics(
    result: SimulationResult, thresholds_c: tuple[float, ...] = DEFAULT_THRESHOLDS_C
) -> Metrics:
    """Compute summary metrics, including the energy-balance residual.

    Energy conservation check: heat generated = energy stored in the cell +
    heat rejected to the sink. Stored energy uses the node capacitances and
    the temperature changes of each node.
    """
    cell = result.cell
    total_heat = _trapz(result.heat_w, result.time_s)
    total_out = _trapz(result.heat_out_w, result.time_s)
    if result.config.model == "two_node":
        stored = (
            cell.core_capacitance_j_per_k * (result.temp_c[-1] - result.temp_c[0])
            + cell.surface_capacitance_j_per_k
            * (result.surface_temp_c[-1] - result.surface_temp_c[0])
        )
    else:
        stored = cell.thermal_capacitance_j_per_k * (result.temp_c[-1] - result.temp_c[0])
    residual = total_heat - (stored + total_out)
    residual_percent = 100.0 * residual / total_heat if total_heat != 0 else 0.0
    throughput = _trapz(np.abs(result.current_a), result.time_s) / 3600.0
    return Metrics(
        peak_temp_c=float(np.max(result.temp_c)),
        peak_surface_temp_c=float(np.max(result.surface_temp_c)),
        max_core_surface_delta_k=float(np.max(result.temp_c - result.surface_temp_c)),
        final_temp_c=float(result.temp_c[-1]),
        final_soc=float(result.soc[-1]),
        charge_throughput_ah=throughput,
        total_heat_j=total_heat,
        total_heat_out_j=total_out,
        stored_energy_j=float(stored),
        energy_residual_j=float(residual),
        energy_residual_percent=float(residual_percent),
        mean_heat_w=total_heat / float(result.time_s[-1]) if result.time_s[-1] else 0.0,
        time_to_threshold_s={
            threshold: time_to_threshold(result.time_s, result.temp_c, threshold)
            for threshold in thresholds_c
        },
    )


def compare_cooling_metrics(
    results: dict[str, SimulationResult],
) -> list[dict[str, float | str | None]]:
    """Build a comparison table (one row per cooling strategy)."""
    rows: list[dict[str, float | str | None]] = []
    for name, result in results.items():
        metrics = compute_metrics(result)
        rows.append(
            {
                "cooling": name,
                "h_w_per_m2_k": result.cooling.h_w_per_m2_k,
                "peak_temp_c": metrics.peak_temp_c,
                "final_temp_c": metrics.final_temp_c,
                "total_heat_j": metrics.total_heat_j,
                "time_to_45c_s": metrics.time_to_threshold_s.get(45.0),
                "time_to_60c_s": metrics.time_to_threshold_s.get(60.0),
            }
        )
    return rows
