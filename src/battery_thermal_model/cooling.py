"""Cooling strategies as effective heat-transfer coefficients.

Each strategy is represented by an effective coefficient h in W/(m^2*K)
applied over the cell surface area, with heat removal

    Q_out = h * A * (T_surface - T_sink)

Documented ranges from the literature surveyed in ``docs/RESEARCH.md``:
natural convection about 5-10 W/(m^2*K), forced air roughly 15-50 (up to
~100 in ducted systems), and liquid cold-plate interfaces 500-1500 at the
plate. The cold-plate value here (250) is an *effective* value over the full
cell surface that already accounts for partial contact area and interface
resistance; it is an assumption, not a measured interface coefficient.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CoolingStrategy:
    """An effective cooling boundary condition."""

    name: str
    h_w_per_m2_k: float
    description: str

    def __post_init__(self) -> None:
        if self.h_w_per_m2_k < 0:
            raise ValueError("h_w_per_m2_k must be non-negative")

    def heat_removal_w(self, area_m2: float, temp_c: float, sink_temp_c: float) -> float:
        """Heat removed in watts for a surface at ``temp_c``."""
        return self.h_w_per_m2_k * area_m2 * (temp_c - sink_temp_c)

    def conductance_w_per_k(self, area_m2: float) -> float:
        """Overall conductance h*A in W/K."""
        return self.h_w_per_m2_k * area_m2


_STRATEGIES = {
    "adiabatic": CoolingStrategy(
        "adiabatic", 0.0, "Perfectly insulated boundary (validation only)."
    ),
    "natural": CoolingStrategy(
        "natural",
        8.0,
        "Natural convection in still air (typical range 5-10 W/(m2*K)).",
    ),
    "forced_air": CoolingStrategy(
        "forced_air",
        35.0,
        "Forced air over the cell (typical range 15-50 W/(m2*K)).",
    ),
    "cold_plate": CoolingStrategy(
        "cold_plate",
        250.0,
        "Liquid cold plate, effective over full cell surface "
        "(plate interfaces reach 500-1500 W/(m2*K) before contact losses).",
    ),
}


def list_cooling() -> list[str]:
    """Return the names of available cooling strategies."""
    return sorted(_STRATEGIES)


def get_cooling(name: str) -> CoolingStrategy:
    """Look up a cooling strategy by name."""
    try:
        return _STRATEGIES[name]
    except KeyError:
        raise ValueError(
            f"unknown cooling strategy {name!r}; choose from {list_cooling()}"
        ) from None


def custom_cooling(h_w_per_m2_k: float) -> CoolingStrategy:
    """Create a strategy with a user-supplied effective coefficient."""
    return CoolingStrategy("custom", h_w_per_m2_k, "User-supplied effective h.")
