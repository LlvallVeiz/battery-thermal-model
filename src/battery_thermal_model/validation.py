"""Validation against independent hand calculations.

Every expected value below is derived from the governing formulas by hand
(see ``docs/VALIDATION.md`` for the arithmetic), not copied from simulation
output:

1. Bernardi hand example: I = 2.6 A, R = 0.050 ohm, T = 298.15 K,
   dU/dT = -0.0002 V/K.
   Q_irr = 2.6^2 * 0.050 = 0.338 W
   Q_rev = 2.6 * 298.15 * (-0.0002) = -0.155038 W
   Q_total = 0.182962 W
2. One-node steady state: A = pi*0.018*0.065 + 2*pi*0.009^2
   = 0.0041846014 m2. With h = 10 W/(m2*K), hA = 0.04184601 W/K.
   Q = 1 W gives dT = 1/0.04184601 = 23.897139 K, so T_ss = 48.897139 degC
   for a 25 degC sink. Time constant tau = C/(hA) = 45/0.04184601 = 1075 s;
   the run lasts 15000 s (about 14 tau), so the transient is negligible.
3. Adiabatic rise: Q = 0.5 W, t = 1800 s, C = m*cp = 0.045*1000 = 45 J/K.
   dT = 0.5*1800/45 = 20.0 K, so T = 45.0 degC from 25 degC.
4. Two-node steady state: surface as in (2); core adds Q/G = 1/0.35
   = 2.857143 K, so Tc = 51.754281 degC, Ts = 48.897139 degC.
5. Coulomb counting: 2.6 A for 1800 s removes 2.6*1800/3600 = 1.3 Ah from a
   2.6 Ah cell, so SOC falls from 1.0 to exactly 0.5.
6. Energy conservation on a realistic run: generated heat must equal stored
   energy plus rejected heat within 1 % (trapezoidal integration tolerance).
"""

from __future__ import annotations

from dataclasses import dataclass

from .cell import default_18650
from .cooling import custom_cooling, get_cooling
from .heat_generation import bernardi_heat
from .metrics import compute_metrics
from .profiles import ConstantCurrent
from .simulation import SimConfig, run_simulation


@dataclass(frozen=True)
class ValidationCase:
    """One validation comparison."""

    name: str
    expected: float
    simulated: float
    tolerance: float  # absolute tolerance in the same unit
    unit: str

    @property
    def abs_error(self) -> float:
        return abs(self.simulated - self.expected)

    @property
    def passed(self) -> bool:
        return self.abs_error <= self.tolerance


def _fixed_heat_run(model: str, heat_w: float, h: float, duration_s: float, dt_s: float):
    cell = default_18650()
    config = SimConfig(
        duration_s=duration_s,
        dt_s=dt_s,
        ambient_c=25.0,
        initial_temp_c=25.0,
        model=model,
        integrator="rk4",
        fixed_heat_w=heat_w,
    )
    return run_simulation(cell, custom_cooling(h), ConstantCurrent(0.0), config)


def run_validations() -> list[ValidationCase]:
    """Run all validation cases and return their comparisons."""
    cases: list[ValidationCase] = []

    terms = bernardi_heat(2.6, 298.15, 0.050, -0.0002)
    cases.append(
        ValidationCase("bernardi_total_heat", 0.182962, terms.total_w, 1e-9, "W")
    )
    cases.append(
        ValidationCase("bernardi_irreversible_heat", 0.338, terms.irreversible_w, 1e-9, "W")
    )
    cases.append(
        ValidationCase("bernardi_reversible_heat", -0.155038, terms.reversible_w, 1e-9, "W")
    )

    steady = _fixed_heat_run("one_node", heat_w=1.0, h=10.0, duration_s=15000.0, dt_s=2.0)
    cases.append(
        ValidationCase(
            "one_node_steady_state", 48.897139, steady.final_temp_c, 0.05, "degC"
        )
    )

    adiabatic = _fixed_heat_run("one_node", heat_w=0.5, h=0.0, duration_s=1800.0, dt_s=1.0)
    cases.append(
        ValidationCase("adiabatic_rise", 45.0, adiabatic.final_temp_c, 1e-6, "degC")
    )

    two_node = _fixed_heat_run("two_node", heat_w=1.0, h=10.0, duration_s=15000.0, dt_s=2.0)
    cases.append(
        ValidationCase(
            "two_node_core_steady_state", 51.754281, two_node.final_temp_c, 0.05, "degC"
        )
    )
    cases.append(
        ValidationCase(
            "two_node_surface_steady_state",
            48.897139,
            float(two_node.surface_temp_c[-1]),
            0.05,
            "degC",
        )
    )

    cell = default_18650()
    soc_run = run_simulation(
        cell,
        get_cooling("natural"),
        ConstantCurrent(2.6),
        SimConfig(duration_s=1800.0, dt_s=1.0, initial_soc=1.0),
    )
    cases.append(
        ValidationCase("coulomb_counting_soc", 0.5, soc_run.final_soc, 1e-9, "SOC")
    )

    metrics = compute_metrics(soc_run)
    cases.append(
        ValidationCase(
            "energy_conservation_residual_percent",
            0.0,
            metrics.energy_residual_percent,
            1.0,
            "%",
        )
    )
    return cases


def format_validation_report(cases: list[ValidationCase]) -> str:
    """Render validation results as a plain-text table."""
    lines = [
        f"{'case':<42} {'expected':>14} {'simulated':>14} {'abs_error':>14}  result",
        "-" * 100,
    ]
    for case in cases:
        lines.append(
            f"{case.name:<42} {case.expected:>14.6f} {case.simulated:>14.6f} "
            f"{case.abs_error:>14.6f}  {'PASS' if case.passed else 'FAIL'} ({case.unit})"
        )
    passed = sum(1 for case in cases if case.passed)
    lines.append("-" * 100)
    lines.append(f"{passed}/{len(cases)} validation cases passed")
    return "\n".join(lines)
