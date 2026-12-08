# Architecture

## Data flow

```
scenario JSON
  -> io_utils.build_from_scenario
       -> cell.CellParams            (thermal/electrical parameters)
       -> cooling.CoolingStrategy    (effective h, sink behaviour)
       -> profiles.CurrentProfile    (I(t): constant / pulse / segments / points)
       -> simulation.SimConfig       (duration, dt, model, integrator)
  -> simulation.run_simulation
       per RK4/Euler stage:
         resistance.internal_resistance(T, SOC)     (Arrhenius x SOC factor)
         electrochem.entropic_coefficient(SOC)      (dU/dT table)
         heat_generation.bernardi_heat(I, T, R, dU/dT)
         thermal.one_node_derivative / two_node_derivatives
         dSOC/dt = -I / (3600 * capacity)
  -> SimulationResult (numpy time series)
  -> metrics.compute_metrics        (peak, thresholds, energy balance)
  -> pack.scale_to_pack             (identical-cell pack totals)
  -> report.build_report_bundle     (Markdown + HTML + CSV + PNG)
  -> plots.*                        (matplotlib PNG figures)
```

## Modules

| Module | Responsibility |
| --- | --- |
| `cell.py` | `CellParams` dataclass, geometry, capacitances, defaults |
| `units.py` | °C↔K and C-rate↔current conversions |
| `electrochem.py` | Illustrative OCV(SOC) curve and dU/dT(SOC) table |
| `resistance.py` | Arrhenius temperature factor × SOC factor |
| `heat_generation.py` | Bernardi equation (irreversible + reversible) |
| `cooling.py` | Cooling strategy registry with effective h values |
| `thermal.py` | One-node / two-node derivatives + analytic steady states |
| `profiles.py` | Current profiles and scenario-dict construction |
| `simulation.py` | Fixed-step Euler/RK4 engine, SOC clamping |
| `metrics.py` | Peak/threshold/energy-balance metrics, cooling comparison |
| `pack.py` | Identical-cell pack scaling with explicit assumption |
| `io_utils.py` | Scenario JSON loading, CSV writers |
| `plots.py` | Temperature / comparison / current-heat PNG plots |
| `report.py` | Markdown/HTML report bundles |
| `validation.py` | Hand-calculation validation suite |
| `cli.py` | `simulate`, `compare-cooling`, `validate`, `report` |

## Design decisions

- **Fixed-step integration** (Euler or RK4) keeps the numerics transparent
  and reproducible; `dt_s` is recorded in every result. RK4 recomputes heat
  generation at each stage so temperature-dependent resistance is handled
  consistently.
- **Discharge-positive current** everywhere, matching the Bernardi form
  `Q = I^2·R + I·T·dU/dT` used in the docs.
- **SOC clamping**: at SOC 0 (or 1 while charging) current is forced to
  zero; an empty cell delivers no further current in this teaching model.
- **Fixed-heat override** (`SimConfig.fixed_heat_w`) exists only so the
  validation suite can compare against analytic steady states.
- **No hidden state**: every parameter lives in `CellParams`, `SimConfig`,
  or the scenario JSON, so runs are fully reproducible from their inputs.
