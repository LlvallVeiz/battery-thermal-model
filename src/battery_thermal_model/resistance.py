"""Internal-resistance model R(T, SOC).

Temperature dependence follows the Arrhenius form used in battery modelling:

    R(T) = R_ref * exp( (Ea / Rg) * (1/T - 1/T_ref) )

so resistance rises as temperature falls. SOC dependence is a simple
documented factor that increases resistance at low SOC:

    f_soc = (1 + 0.8 * exp(-4 * SOC)) / (1 + 0.8 * exp(-4))

normalised so f_soc = 1 at SOC = 1 and about 1.76 at SOC = 0. This is a
teaching approximation, not a fitted HPPC map.
"""

from __future__ import annotations

import math

from .cell import CellParams

GAS_CONSTANT_J_PER_MOL_K = 8.314


def arrhenius_factor(cell: CellParams, temp_k: float) -> float:
    """Arrhenius temperature factor for internal resistance."""
    if temp_k <= 0:
        raise ValueError("temp_k must be positive")
    exponent = (cell.activation_energy_j_per_mol / GAS_CONSTANT_J_PER_MOL_K) * (
        1.0 / temp_k - 1.0 / cell.resistance_ref_temp_k
    )
    return math.exp(exponent)


def soc_factor(soc: float) -> float:
    """SOC factor for internal resistance, normalised to 1 at SOC = 1."""
    soc = min(1.0, max(0.0, soc))
    numerator = 1.0 + 0.8 * math.exp(-4.0 * soc)
    denominator = 1.0 + 0.8 * math.exp(-4.0)
    return numerator / denominator


def internal_resistance(cell: CellParams, temp_k: float, soc: float) -> float:
    """Internal resistance in ohms at the given temperature and SOC."""
    return cell.resistance_ref_ohm * arrhenius_factor(cell, temp_k) * soc_factor(soc)
