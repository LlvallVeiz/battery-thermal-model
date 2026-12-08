"""Simple pack scaling under an explicit identical-cell assumption.

Assumption: every cell in the pack is identical, carries the same current,
and sees the same per-cell cooling conductance. Under that assumption the
pack temperature trajectory equals the single-cell trajectory, while total
heat, stored energy, and heat rejection scale linearly with the cell count.
Real packs have cell-to-cell variation and shared cooling paths; this module
deliberately does not model those effects.
"""

from __future__ import annotations

from dataclasses import dataclass

from .metrics import compute_metrics
from .simulation import SimulationResult


@dataclass(frozen=True)
class PackSummary:
    """Pack-level totals derived from a single-cell simulation."""

    n_cells: int
    peak_temp_c: float
    total_heat_j: float
    total_heat_out_j: float
    total_stored_energy_j: float
    total_thermal_capacitance_j_per_k: float
    mean_pack_heat_w: float
    assumption: str


def scale_to_pack(result: SimulationResult, n_cells: int) -> PackSummary:
    """Scale single-cell results to a pack of ``n_cells`` identical cells."""
    if n_cells <= 0:
        raise ValueError("n_cells must be positive")
    metrics = compute_metrics(result)
    return PackSummary(
        n_cells=n_cells,
        peak_temp_c=metrics.peak_temp_c,
        total_heat_j=metrics.total_heat_j * n_cells,
        total_heat_out_j=metrics.total_heat_out_j * n_cells,
        total_stored_energy_j=metrics.stored_energy_j * n_cells,
        total_thermal_capacitance_j_per_k=(
            result.cell.thermal_capacitance_j_per_k * n_cells
        ),
        mean_pack_heat_w=metrics.mean_heat_w * n_cells,
        assumption=(
            "All cells identical, same current, same per-cell cooling; "
            "pack temperature equals cell temperature, energies scale with N."
        ),
    )
