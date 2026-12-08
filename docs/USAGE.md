# Usage

## Install / run from source

No installation is required; run with the source tree on `PYTHONPATH`
(Python ≥ 3.10, numpy, matplotlib):

```bash
cd battery-thermal-model
PYTHONPATH=src python3 -m battery_thermal_model --help
```

or install the package:

```bash
pip install .
battery-thermal-model --help
```

## CLI

```bash
# Run one scenario, print metrics
PYTHONPATH=src python3 -m battery_thermal_model simulate examples/scenarios/discharge_1c_natural.json

# Same, plus a CSV time series
PYTHONPATH=src python3 -m battery_thermal_model simulate examples/scenarios/discharge_1c_natural.json --csv out.csv

# Compare natural / forced-air / cold-plate cooling on one scenario
PYTHONPATH=src python3 -m battery_thermal_model compare-cooling examples/scenarios/discharge_2c_two_node.json --out-dir out

# Hand-calculation validation suite (exit code 1 on failure)
PYTHONPATH=src python3 -m battery_thermal_model validate

# Report bundle: report.md, report.html, timeseries.csv, temperature.png
PYTHONPATH=src python3 -m battery_thermal_model report examples/scenarios/ev_profile_coldplate.json --out-dir out/report
```

## Scenario JSON format

```json
{
  "name": "my-scenario",
  "duration_s": 1800,
  "dt_s": 1.0,
  "ambient_c": 25.0,
  "initial_temp_c": 25.0,
  "initial_soc": 1.0,
  "model": "two_node",
  "integrator": "rk4",
  "cooling": {"strategy": "forced_air"},
  "profile": {"type": "constant", "c_rate": 2.0},
  "n_cells": 24,
  "cell": {"capacity_ah": 3.0, "resistance_ref_ohm": 0.04}
}
```

- `model`: `one_node` or `two_node`; `integrator`: `rk4` or `euler`.
- `cooling`: `{"strategy": "natural" | "forced_air" | "cold_plate" | "adiabatic"}`
  or `{"h_w_per_m2_k": 20.0}` for a custom effective coefficient.
- `profile.type`: `constant` (`c_rate` or `current_a`), `pulse`
  (`c_rate`/`current_a`, `on_s`, `off_s`), `segments`
  (`segments: [{duration_s, c_rate|current_a}]`), or `points`
  (`points: [[time_s, current_a], ...]`, linearly interpolated).
- `cell`: any subset of `CellParams` fields (see `cell.py`).
- `n_cells` > 1 adds identical-cell pack totals to `simulate` output.

## Python API

```python
from battery_thermal_model import default_18650, get_cooling, run_simulation
from battery_thermal_model.profiles import ConstantCurrent
from battery_thermal_model.simulation import SimConfig
from battery_thermal_model.metrics import compute_metrics

result = run_simulation(
    default_18650(),
    get_cooling("natural"),
    ConstantCurrent(2.6),  # 1C
    SimConfig(duration_s=3600.0, dt_s=1.0),
)
metrics = compute_metrics(result)
print(metrics.peak_temp_c, metrics.energy_residual_percent)
```

## Tests and examples

```bash
python3 scripts/run_tests.py        # unittest suite
python3 scripts/run_validation.py   # hand-calculation checks
python3 examples/run_examples.py    # writes examples/output/*
```
