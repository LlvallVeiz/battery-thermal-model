"""Simulation engine: time integration of the electro-thermal model.

State variables are temperature(s) and SOC. SOC follows coulomb counting,

    dSOC/dt = -I / (3600 * capacity_Ah)      (discharge positive)

Integration uses fixed-step explicit Euler or classic RK4. The step ``dt_s``
is part of the configuration and documented in every result. Heat generation
is recomputed at every RK4 stage from the stage temperature and SOC.

If SOC reaches 0 while discharging (or 1 while charging), the current is
clamped to zero for the remainder of the run: an empty cell delivers no
further current in this teaching model.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .cell import CellParams
from .cooling import CoolingStrategy
from .heat_generation import heat_generation
from .profiles import CurrentProfile
from .thermal import one_node_derivative, two_node_derivatives
from .units import c_to_k


@dataclass(frozen=True)
class SimConfig:
    """Configuration for one simulation run."""

    duration_s: float
    dt_s: float = 1.0
    ambient_c: float = 25.0
    initial_temp_c: float = 25.0
    initial_soc: float = 1.0
    model: str = "one_node"  # "one_node" or "two_node"
    integrator: str = "rk4"  # "rk4" or "euler"
    fixed_heat_w: float | None = None  # validation override: constant Q

    def __post_init__(self) -> None:
        if self.duration_s <= 0:
            raise ValueError("duration_s must be positive")
        if self.dt_s <= 0 or self.dt_s > self.duration_s:
            raise ValueError("dt_s must be positive and <= duration_s")
        if not 0.0 <= self.initial_soc <= 1.0:
            raise ValueError("initial_soc must be between 0 and 1")
        if self.model not in ("one_node", "two_node"):
            raise ValueError("model must be 'one_node' or 'two_node'")
        if self.integrator not in ("rk4", "euler"):
            raise ValueError("integrator must be 'rk4' or 'euler'")


@dataclass
class SimulationResult:
    """Time series and metadata from one simulation run."""

    time_s: np.ndarray
    current_a: np.ndarray
    soc: np.ndarray
    heat_w: np.ndarray
    heat_out_w: np.ndarray
    temp_c: np.ndarray  # cell (one-node) or core (two-node) temperature
    surface_temp_c: np.ndarray  # equals temp_c for the one-node model
    config: SimConfig = field(repr=False)
    cell: CellParams = field(repr=False)
    cooling: CoolingStrategy = field(repr=False)
    profile_description: str = ""

    @property
    def peak_temp_c(self) -> float:
        return float(np.max(self.temp_c))

    @property
    def final_temp_c(self) -> float:
        return float(self.temp_c[-1])

    @property
    def final_soc(self) -> float:
        return float(self.soc[-1])


def _derivatives(
    cell: CellParams,
    cooling: CoolingStrategy,
    config: SimConfig,
    profile: CurrentProfile,
    time_s: float,
    state: tuple[float, float, float],
) -> tuple[tuple[float, float, float], float, float, float]:
    """Return (dstate, current, heat, heat_out) at one stage.

    State is (core_temp_c, surface_temp_c, soc). For the one-node model the
    surface temperature mirrors the core temperature.
    """
    core_c, surface_c, soc = state
    current = profile.current_at(time_s)
    if soc <= 0.0 and current > 0.0:
        current = 0.0
    if soc >= 1.0 and current < 0.0:
        current = 0.0

    if config.fixed_heat_w is not None:
        heat = config.fixed_heat_w
    else:
        heat = heat_generation(cell, current, c_to_k(core_c), soc).total_w

    sink = config.ambient_c
    if config.model == "one_node":
        d_core = one_node_derivative(cell, cooling, core_c, heat, sink)
        d_surface = d_core
        heat_out = cooling.heat_removal_w(cell.surface_area_m2, core_c, sink)
    else:
        d_core, d_surface = two_node_derivatives(
            cell, cooling, core_c, surface_c, heat, sink
        )
        heat_out = cooling.heat_removal_w(cell.surface_area_m2, surface_c, sink)

    d_soc = -current / (3600.0 * cell.capacity_ah)
    return (d_core, d_surface, d_soc), current, heat, heat_out


def run_simulation(
    cell: CellParams,
    cooling: CoolingStrategy,
    profile: CurrentProfile,
    config: SimConfig,
) -> SimulationResult:
    """Run one simulation and return the full time series."""
    n_steps = int(round(config.duration_s / config.dt_s))
    dt = config.duration_s / n_steps

    time_s = np.zeros(n_steps + 1)
    current_a = np.zeros(n_steps + 1)
    soc = np.zeros(n_steps + 1)
    heat_w = np.zeros(n_steps + 1)
    heat_out_w = np.zeros(n_steps + 1)
    temp_c = np.zeros(n_steps + 1)
    surface_temp_c = np.zeros(n_steps + 1)

    state = (config.initial_temp_c, config.initial_temp_c, config.initial_soc)

    for step in range(n_steps + 1):
        t = step * dt
        derivs, current, heat, heat_out = _derivatives(
            cell, cooling, config, profile, t, state
        )
        time_s[step] = t
        current_a[step] = current
        soc[step] = state[2]
        heat_w[step] = heat
        heat_out_w[step] = heat_out
        temp_c[step] = state[0]
        surface_temp_c[step] = state[1]
        if step == n_steps:
            break

        if config.integrator == "euler":
            state = tuple(s + dt * d for s, d in zip(state, derivs))
        else:
            k1 = derivs
            state2 = tuple(s + 0.5 * dt * d for s, d in zip(state, k1))
            k2, _, _, _ = _derivatives(cell, cooling, config, profile, t + 0.5 * dt, state2)
            state3 = tuple(s + 0.5 * dt * d for s, d in zip(state, k2))
            k3, _, _, _ = _derivatives(cell, cooling, config, profile, t + 0.5 * dt, state3)
            state4 = tuple(s + dt * d for s, d in zip(state, k3))
            k4, _, _, _ = _derivatives(cell, cooling, config, profile, t + dt, state4)
            state = tuple(
                s + (dt / 6.0) * (a + 2.0 * b + 2.0 * c + d)
                for s, a, b, c, d in zip(state, k1, k2, k3, k4)
            )
        state = (state[0], state[1], min(1.0, max(0.0, state[2])))

    return SimulationResult(
        time_s=time_s,
        current_a=current_a,
        soc=soc,
        heat_w=heat_w,
        heat_out_w=heat_out_w,
        temp_c=temp_c,
        surface_temp_c=surface_temp_c,
        config=config,
        cell=cell,
        cooling=cooling,
        profile_description=profile.describe(),
    )
