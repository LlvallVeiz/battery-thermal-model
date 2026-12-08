# Changelog

## 1.0.0

- Bernardi heat generation with Arrhenius/SOC internal-resistance model and
  SOC-dependent entropic coefficient.
- One-node and two-node (core-surface) lumped thermal models with Euler/RK4
  fixed-step integration.
- Cooling strategies: natural convection, forced air, liquid cold plate
  (effective coefficients), plus an adiabatic boundary for validation.
- Current profiles: constant C-rate, pulse train, piecewise segments, and
  interpolated point series (EV-like).
- Metrics (peak temperature, threshold crossing times, energy balance),
  identical-cell pack scaling, CSV/PNG/Markdown/HTML reporting.
- CLI with `simulate`, `compare-cooling`, `validate`, and `report`
  subcommands; validation suite anchored to independent hand calculations.
