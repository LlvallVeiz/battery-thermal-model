"""Lumped thermal models: one-node and two-node (core-surface).

One-node model (uniform cell temperature T):

    C * dT/dt = Q - h*A*(T - T_sink),   C = m * cp

Two-node model (core Tc, surface Ts), following the second-order structure
used for 18650 core-temperature estimation in the literature:

    Cc * dTc/dt = Q - G * (Tc - Ts)
    Cs * dTs/dt = G * (Tc - Ts) - h*A*(Ts - T_sink)

with G = 1/Rc the core-to-surface conductance. Heat is generated in the core
node. Temperatures here are in degrees Celsius (differences are identical in
kelvin); the simulation engine converts where absolute temperature is needed.
"""

from __future__ import annotations

from .cell import CellParams
from .cooling import CoolingStrategy


def one_node_derivative(
    cell: CellParams,
    cooling: CoolingStrategy,
    temp_c: float,
    heat_w: float,
    sink_temp_c: float,
) -> float:
    """dT/dt in K/s for the one-node model."""
    q_out = cooling.heat_removal_w(cell.surface_area_m2, temp_c, sink_temp_c)
    return (heat_w - q_out) / cell.thermal_capacitance_j_per_k


def two_node_derivatives(
    cell: CellParams,
    cooling: CoolingStrategy,
    core_temp_c: float,
    surface_temp_c: float,
    heat_w: float,
    sink_temp_c: float,
) -> tuple[float, float]:
    """(dTc/dt, dTs/dt) in K/s for the two-node model."""
    g = cell.core_surface_conductance_w_per_k
    q_core_to_surface = g * (core_temp_c - surface_temp_c)
    q_out = cooling.heat_removal_w(cell.surface_area_m2, surface_temp_c, sink_temp_c)
    d_core = (heat_w - q_core_to_surface) / cell.core_capacitance_j_per_k
    d_surface = (q_core_to_surface - q_out) / cell.surface_capacitance_j_per_k
    return d_core, d_surface


def steady_state_one_node(
    cell: CellParams, cooling: CoolingStrategy, heat_w: float, sink_temp_c: float
) -> float:
    """Analytic steady-state temperature T = T_sink + Q/(h*A)."""
    conductance = cooling.conductance_w_per_k(cell.surface_area_m2)
    if conductance <= 0:
        raise ValueError("no steady state with zero cooling conductance")
    return sink_temp_c + heat_w / conductance


def steady_state_two_node(
    cell: CellParams, cooling: CoolingStrategy, heat_w: float, sink_temp_c: float
) -> tuple[float, float]:
    """Analytic (core, surface) steady-state temperatures."""
    surface = steady_state_one_node(cell, cooling, heat_w, sink_temp_c)
    core = surface + heat_w / cell.core_surface_conductance_w_per_k
    return core, surface


def adiabatic_rise(cell: CellParams, heat_w: float, duration_s: float) -> float:
    """Analytic adiabatic temperature rise dT = Q*t/(m*cp)."""
    return heat_w * duration_s / cell.thermal_capacitance_j_per_k
