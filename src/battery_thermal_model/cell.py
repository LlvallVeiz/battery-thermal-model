"""Cell parameter definitions.

Default values describe a typical cylindrical 18650 Li-ion cell and are
documented assumptions, not measurements of a specific commercial cell:

- Mass 0.045 kg: NASA characterisation of early 18650 cells reported 43 g
  per cell; modern high-energy 18650 cells are commonly 45-48 g, so 45 g is
  used as a round typical value.
- Specific heat 1000 J/(kg*K) (1.0 J/(g*K)): measured Sony US-18650 heat
  capacity was 0.96-1.04 J/(g*K) depending on open-circuit voltage, and a
  calorimetry study of three 18650 chemistries reported 1.1 +/- 0.1 J/(g*K).
- Reference internal resistance 0.050 ohm at 25 degC: a typical value for a
  high-energy 18650 cell; older cells characterised by NASA were ~130 mohm.
  Treat this as an editable assumption.
- Entropic coefficient: see ``electrochem.py`` (SOC-dependent table with
  magnitudes of order 0.1 mV/K, consistent with published measurements).

See ``docs/RESEARCH.md`` for the sources behind these choices.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class CellParams:
    """Thermal and electrical parameters of one cylindrical cell."""

    name: str = "generic-18650"
    mass_kg: float = 0.045
    specific_heat_j_per_kg_k: float = 1000.0
    capacity_ah: float = 2.6
    diameter_m: float = 0.018
    height_m: float = 0.065
    resistance_ref_ohm: float = 0.050
    resistance_ref_temp_k: float = 298.15
    activation_energy_j_per_mol: float = 15000.0
    core_fraction: float = 0.7
    core_surface_conductance_w_per_k: float = 0.35

    def __post_init__(self) -> None:
        if self.mass_kg <= 0:
            raise ValueError("mass_kg must be positive")
        if self.specific_heat_j_per_kg_k <= 0:
            raise ValueError("specific_heat_j_per_kg_k must be positive")
        if self.capacity_ah <= 0:
            raise ValueError("capacity_ah must be positive")
        if self.diameter_m <= 0 or self.height_m <= 0:
            raise ValueError("cell dimensions must be positive")
        if self.resistance_ref_ohm <= 0:
            raise ValueError("resistance_ref_ohm must be positive")
        if not 0.0 < self.core_fraction < 1.0:
            raise ValueError("core_fraction must be between 0 and 1")
        if self.core_surface_conductance_w_per_k <= 0:
            raise ValueError("core_surface_conductance_w_per_k must be positive")

    @property
    def surface_area_m2(self) -> float:
        """Total external surface area of the cylinder (lateral + both ends)."""
        radius = self.diameter_m / 2.0
        lateral = math.pi * self.diameter_m * self.height_m
        ends = 2.0 * math.pi * radius * radius
        return lateral + ends

    @property
    def volume_m3(self) -> float:
        """Cell volume in cubic metres."""
        radius = self.diameter_m / 2.0
        return math.pi * radius * radius * self.height_m

    @property
    def thermal_capacitance_j_per_k(self) -> float:
        """Lumped thermal capacitance C = m * cp in J/K."""
        return self.mass_kg * self.specific_heat_j_per_kg_k

    @property
    def core_capacitance_j_per_k(self) -> float:
        """Core-node capacitance of the two-node model in J/K."""
        return self.core_fraction * self.thermal_capacitance_j_per_k

    @property
    def surface_capacitance_j_per_k(self) -> float:
        """Surface-node capacitance of the two-node model in J/K."""
        return (1.0 - self.core_fraction) * self.thermal_capacitance_j_per_k

    @property
    def core_surface_resistance_k_per_w(self) -> float:
        """Core-to-surface thermal resistance Rc = 1/G in K/W."""
        return 1.0 / self.core_surface_conductance_w_per_k


def default_18650() -> CellParams:
    """Return the default generic 18650 parameter set."""
    return CellParams()


def cell_from_dict(data: dict) -> CellParams:
    """Build :class:`CellParams` from a scenario dictionary (partial allowed)."""
    allowed = {
        "name",
        "mass_kg",
        "specific_heat_j_per_kg_k",
        "capacity_ah",
        "diameter_m",
        "height_m",
        "resistance_ref_ohm",
        "resistance_ref_temp_k",
        "activation_energy_j_per_mol",
        "core_fraction",
        "core_surface_conductance_w_per_k",
    }
    unknown = set(data) - allowed
    if unknown:
        raise ValueError(f"unknown cell parameters: {sorted(unknown)}")
    return CellParams(**data)
