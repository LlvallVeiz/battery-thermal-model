"""Bernardi heat-generation model.

With discharge current taken as positive, the simplified Bernardi equation is

    Q = I * (U - V) + I * T * dU/dT  =  I^2 * R + I * T * dU/dT

where the first term is irreversible (Joule/polarisation) heat and the second
term is reversible entropic heat, which can be negative (endothermic) when
dU/dT < 0 on discharge. T is absolute temperature in kelvin.

Reference: Bernardi, Pawlikowski & Newman (1985), "A General Energy Balance
for Battery Systems", J. Electrochem. Soc. 132(1), 5-12.
"""

from __future__ import annotations

from dataclasses import dataclass

from .cell import CellParams
from .electrochem import entropic_coefficient
from .resistance import internal_resistance


@dataclass(frozen=True)
class HeatTerms:
    """Breakdown of heat generation at one instant, in watts."""

    irreversible_w: float
    reversible_w: float
    total_w: float
    resistance_ohm: float
    dudt_v_per_k: float


def bernardi_heat(
    current_a: float,
    temp_k: float,
    resistance_ohm: float,
    dudt_v_per_k: float,
) -> HeatTerms:
    """Compute Bernardi heat terms from explicit inputs (used in validation)."""
    irreversible = current_a * current_a * resistance_ohm
    reversible = current_a * temp_k * dudt_v_per_k
    return HeatTerms(
        irreversible_w=irreversible,
        reversible_w=reversible,
        total_w=irreversible + reversible,
        resistance_ohm=resistance_ohm,
        dudt_v_per_k=dudt_v_per_k,
    )


def heat_generation(
    cell: CellParams,
    current_a: float,
    temp_k: float,
    soc: float,
    dudt_override_v_per_k: float | None = None,
) -> HeatTerms:
    """Heat generation using the cell resistance and entropy models."""
    resistance = internal_resistance(cell, temp_k, soc)
    dudt = (
        entropic_coefficient(soc)
        if dudt_override_v_per_k is None
        else dudt_override_v_per_k
    )
    return bernardi_heat(current_a, temp_k, resistance, dudt)
