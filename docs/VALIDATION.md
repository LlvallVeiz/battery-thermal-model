# Validation: independent hand calculations

Every expected value in the validation suite (`validation.py`, CLI
`validate`) is computed here from the governing formulas by hand. None of
the expected numbers were copied from simulation output; the simulations
must reproduce them.

Common inputs (default 18650 cell):

- Mass `m = 0.045 kg`, specific heat `cp = 1000 J/(kg·K)`
  → thermal capacitance `C = m·cp = 45 J/K`
- Diameter `d = 0.018 m`, height `h_cell = 0.065 m`
  → area `A = pi·d·h_cell + 2·pi·(d/2)^2`
  `= pi·0.018·0.065 + 2·pi·0.009^2 = 0.0036757 + 0.0005089 = 0.0041846014 m2`
- Sink temperature `T_sink = 25 °C`

## 1. Bernardi heat example

Inputs: `I = 2.6 A` (1C), `R = 0.050 ohm`, `T = 298.15 K`,
`dU/dT = -0.0002 V/K`.

```
Q_irr = I^2 · R        = 2.6^2 · 0.050        = 0.338 W
Q_rev = I · T · dU/dT  = 2.6 · 298.15 · (-0.0002) = -0.155038 W
Q_tot = Q_irr + Q_rev  = 0.182962 W
```

Tolerance: 1e-9 W (exact arithmetic, same formula).

## 2. One-node steady state

Constant heat `Q = 1 W`, cooling `h = 10 W/(m2·K)`:

```
hA = 10 · 0.0041846014 = 0.041846014 W/K
dT = Q / (hA) = 1 / 0.041846014 = 23.897139 K
T_ss = 25 + 23.897139 = 48.897139 °C
tau = C / (hA) = 45 / 0.041846014 = 1075.4 s
```

The simulation runs 15000 s ≈ 14·tau with RK4 at dt = 2 s, so the residual
transient `exp(-14) ≈ 8e-7` of the initial 23.9 K gap is far below the
0.05 °C tolerance.

## 3. Adiabatic temperature rise

`Q = 0.5 W`, `h = 0`, duration `t = 1800 s`:

```
dT = Q · t / C = 0.5 · 1800 / 45 = 20.0 K
T_final = 25 + 20.0 = 45.0 °C
```

Tolerance: 1e-6 °C (RK4 integrates a constant derivative exactly).

## 4. Two-node steady state

Same `Q` and `h` as case 2, core-surface conductance `G = 0.35 W/K`:

```
Ts = 48.897139 °C                      (as case 2)
Tc = Ts + Q / G = 48.897139 + 1/0.35 = 48.897139 + 2.857143 = 51.754281 °C
```

Tolerance: 0.05 °C (same transient argument as case 2).

## 5. Coulomb counting

Constant `I = 2.6 A` for `1800 s` on a `2.6 Ah` cell starting at SOC 1:

```
charge removed = 2.6 · 1800 / 3600 = 1.3 Ah
SOC_final = 1 - 1.3/2.6 = 0.5
```

Tolerance: 1e-9 SOC.

## 6. Energy conservation

For a realistic 1C natural-convection run, the first law requires

```
integral(Q dt) = C·(T_final - T_initial) + integral(hA·(T - T_sink) dt)
```

Both integrals are evaluated with the trapezoidal rule on the recorded time
series (dt = 1 s). The stated tolerance is a residual below 1 % of the
total generated heat; smooth integrands at dt = 1 s give residuals orders of
magnitude smaller (see the `validate` output in the README).

## Running the suite

```
PYTHONPATH=src python3 -m battery_thermal_model validate
```

or `python3 scripts/run_validation.py`. The suite exits non-zero if any
case fails.
