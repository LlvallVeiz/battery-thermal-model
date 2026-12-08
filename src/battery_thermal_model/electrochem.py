"""Simple electrochemical helper curves: OCV(SOC) and dU/dT(SOC).

Both curves are illustrative, smooth, and documented as assumptions. They are
not fitted to a specific commercial cell. Published entropic-coefficient
measurements show magnitudes of order 0.1 mV/K with strong SOC dependence and
possible sign changes; the table below follows that pattern.
"""

from __future__ import annotations

# SOC breakpoints and entropic coefficient dU/dT in V/K (illustrative).
_DUDT_SOC = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
_DUDT_V_PER_K = (-0.00005, -0.00025, -0.00035, -0.00020, -0.00010, -0.00005)


def _clamp_soc(soc: float) -> float:
    return min(1.0, max(0.0, soc))


def open_circuit_voltage(soc: float) -> float:
    """Illustrative open-circuit voltage U(SOC) in volts.

    Uses U = 3.0 + 1.2 * SOC**1.5, giving 3.0 V at SOC 0 and 4.2 V at SOC 1.
    This is a smooth teaching curve, not a fitted cell characteristic.
    """
    soc = _clamp_soc(soc)
    return 3.0 + 1.2 * soc**1.5


def entropic_coefficient(soc: float) -> float:
    """Entropic coefficient dU/dT in V/K by linear interpolation of the table."""
    soc = _clamp_soc(soc)
    for i in range(len(_DUDT_SOC) - 1):
        lo, hi = _DUDT_SOC[i], _DUDT_SOC[i + 1]
        if lo <= soc <= hi:
            frac = (soc - lo) / (hi - lo)
            return _DUDT_V_PER_K[i] + frac * (_DUDT_V_PER_K[i + 1] - _DUDT_V_PER_K[i])
    return _DUDT_V_PER_K[-1]


def dudt_table() -> list[tuple[float, float]]:
    """Return the (SOC, dU/dT) table used by :func:`entropic_coefficient`."""
    return list(zip(_DUDT_SOC, _DUDT_V_PER_K))
