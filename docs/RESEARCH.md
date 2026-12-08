# Research notes: lumped Li-ion battery thermal modelling

This document records the theory behind the model and the sources that were
actually consulted while building it. Every reference below was opened or
returned by a web search during development; URLs are reproduced exactly as
returned by the search tools.

> Scope reminder: this project is an educational lumped-parameter model. It
> is not a safety certification tool and must not be used as guidance for
> inducing thermal runaway in real hardware.

## 1. Heat generation: the Bernardi energy balance

The foundational treatment is Bernardi, Pawlikowski & Newman (1985), "A
General Energy Balance for Battery Systems" [1]. The paper develops a
general energy balance for estimating cell temperature and heat-generation
rate, incorporating electrochemical reactions, phase changes, mixing effects,
and Joule heating. Modern summaries of the simplified Bernardi equation
write the heat generation of a cell (discharge current positive, mixing and
phase-change terms neglected) as [2][3]:

```
Q = I * (U - V) + I * T * dU/dT  =  I^2 * R + I * T * dU/dT
```

- `I * (U - V) = I^2 * R` is the irreversible heat (ohmic + polarisation),
  where `U` is open-circuit voltage, `V` terminal voltage, and `R` the total
  internal resistance.
- `I * T * dU/dT` is the reversible entropic heat. `T` is absolute
  temperature and `dU/dT` the entropic coefficient (temperature derivative
  of open-circuit voltage). Because `dU/dT` can be positive or negative
  depending on chemistry and SOC, the reversible term can add heat or absorb
  it [4][5].

This project implements exactly that two-term form
(`heat_generation.py`), with the discharge-positive sign convention stated
above.

## 2. Entropic coefficient dU/dT

The entropic coefficient is the slope of open-circuit voltage versus
temperature at fixed SOC [4][5]. Measurement methods include the
potentiometric method (OCV at several temperatures, then a linear fit) and
calorimetric methods [4]. Published guidance notes the coefficient is
typically of order 0.1 mV/K, depends mainly on SOC, and can change sign with
electrochemistry and stoichiometry [5]. A NASA characterisation of 18650
cells reported a temperature coefficient of open-circuit voltage of
-0.4 mV/K for the cells studied [6].

Model choice: `electrochem.py` uses an illustrative SOC table with values
between -0.05 and -0.35 mV/K (negative, i.e. endothermic reversible heat on
discharge). The magnitudes follow the published order of magnitude; the
exact shape is a documented assumption, not a fit to a specific cell.

## 3. Lumped thermal models

A lumped model treats the cell as one (or a few) uniform-temperature nodes:

```
C * dT/dt = Q - h * A * (T - T_sink),   C = m * cp
```

Comparative studies of Li-ion thermal modelling implement lumped models
alongside CFD and electrochemical models and find lumped models useful for
fast macroscopic estimates [3]. For core-temperature estimation, a
second-order (two-node) structure with core/surface capacitances `Cc`, `Cs`
and thermal resistances `Rc` (core-surface) and `Ru` (surface-ambient) is
widely used; the governing equations couple `Tc` and `Ts` through `Rc`, and
core temperature was observed to exceed surface temperature by about 3 K at
high currents in 18650 experiments [7]. Reviews of 18650 modelling likewise
note that lumped models are a reasonable option for fast, resource-efficient
simulation, while cooling boundary conditions strongly influence results
[8].

Model choice: `thermal.py` implements both the one-node model and the
two-node core-surface model

```
Cc * dTc/dt = Q - G * (Tc - Ts)
Cs * dTs/dt = G * (Tc - Ts) - h * A * (Ts - T_sink)
```

with `G = 1/Rc`. The split `Cc = 0.7*C`, `Cs = 0.3*C` and `G = 0.35 W/K`
(`Rc ≈ 2.86 K/W`) are documented assumptions chosen so the core-surface
difference is a few kelvin at watt-level heat generation, consistent with
the qualitative behaviour reported in [7].

## 4. Cell thermal properties (18650)

- Heat capacity: measured Sony US-18650 specific heat was
  0.96 ± 0.02 J/(g·K) at 2.75 V OCV and 1.04 ± 0.02 J/(g·K) at 3.75 V [9].
  A calorimetry dissertation covering LCO, NMC, and LFP 18650 cells
  evaluated heat capacity at 1.1 ± 0.1 J/(g·K) for all three chemistries
  [10]. This project uses 1000 J/(kg·K) = 1.0 J/(g·K).
- Mass: the NASA 18650 characterisation used cells weighing 43 g with
  volume 16.5 cm3, cell resistance 130 mohm, and capacity 1.27 Ah at 25 °C
  [6]. Modern high-energy 18650 cells are heavier and lower-resistance;
  this project uses 45 g, 2.6 Ah, and a 50 mohm reference resistance as
  clearly-labelled typical assumptions.
- Dimensions: 18 mm diameter × 65 mm height (the 18650 format), giving
  surface area `A = pi*d*h + 2*pi*r^2 = 0.0041846 m2`.

## 5. Internal resistance versus temperature and SOC

Internal resistance determines both available power and Joule heat, and its
temperature dependence is commonly modelled with an Arrhenius relation
[11][12]:

```
R(T) = R_ref * exp( (Ea / Rg) * (1/T - 1/T_ref) )
```

Resistance also varies with SOC, generally rising toward low SOC; studies
fit `R(T, SOC)` with an Arrhenius temperature factor times an SOC-dependent
reference resistance [12]. This project uses `Ea = 15 kJ/mol` and a simple
SOC factor normalised to 1 at SOC = 1 and ≈1.77 at SOC = 0 (see
`resistance.py`). Both are teaching approximations, not fitted HPPC maps.

## 6. Cooling strategies and heat-transfer coefficients

Battery thermal-management references give the following typical ranges
[13][14]:

| Strategy | Typical h (W/(m2·K)) |
| --- | --- |
| Natural convection | 5-10 |
| Forced air | 15-50 (up to ~100 ducted) |
| Liquid cold plate (interface) | 500-1500 |

This project uses effective coefficients applied over the full cell surface:
natural 8, forced air 35, cold plate 250 W/(m2·K). The cold-plate value is
deliberately lower than the raw interface range because it folds partial
contact area and interface resistance into a single effective number; it is
an assumption to be replaced with measured data for any real design.

## 7. What the model leaves out

- No spatial temperature distribution inside the jellyroll (no CFD/FEM).
- No electrochemical kinetics (no Butler-Volmer / Doyle-Fuller-Newman).
- No ageing, SEI growth, or resistance growth over life.
- No thermal-runaway chemistry; the 45/60 °C thresholds in reports are
  analysis markers only.
- Radiation is neglected; all surface loss is lumped into `h`.
- Pack scaling assumes identical cells with identical per-cell cooling.

## References

1. Bernardi, Pawlikowski & Newman (1985), "A General Energy Balance for Battery Systems", J. Electrochem. Soc. 132(1), 5-12. https://iopscience.iop.org/article/10.1149/1.2113792
2. "Thermal Management of a 48 V Lithium-Ion Battery Pack by Semiconductor Refrigeration", Frontiers in Energy Research. https://www.frontiersin.org/journals/energy-research/articles/10.3389/fenrg.2021.794438/full
3. "Thermal Modeling Approaches for a LiCoO2 Lithium-ion Battery—A Comparative Study with Experimental Validation", Batteries 2020. https://mdpi-res.com/d_attachment/batteries/batteries-06-00040/article_deploy/batteries-06-00040.pdf
4. "A Time and Cost Effective Method for Entropic Coefficient Determination of a Large Commercial Battery Cell", arXiv. https://arxiv.org/pdf/2111.01776
5. MathWorks, "Parameterize Entropic Coefficient with Measurement Protocol and Data Analysis". https://in.mathworks.com/help/simscape-battery/ug/entropic-coefficient-measurement-protocol-data-example.html
6. NASA, "Electrical and Thermal Characteristics of Lithium-Ion Cells" (18650 characterisation). https://ntrs.nasa.gov/api/citations/19990025470/downloads/19990025470.pdf
7. "Core Temperature Estimation for a Lithium ion 18650 Cell", Energies 2021. https://www.mdpi.com/1996-1073/14/1/87
8. "Comparison of Coupled Electrochemical and Thermal Modelling Strategies of 18650 Li-Ion Batteries in Finite Element Analysis—A Review". https://pmc.ncbi.nlm.nih.gov/articles/PMC10744660/
9. "Thermal Properties of Lithium-Ion Battery and Components" (Sony US-18650), J. Electrochem. Soc. 1999. https://iopscience.iop.org/article/10.1149/1.1391704/pdf
10. Liu (2016), "Comprehensive Calorimetry and Modeling of the Thermally-Induced Failure of a Lithium Ion Battery", University of Maryland dissertation. https://api.drum.lib.umd.edu/server/api/core/bitstreams/bc495a36-2bb2-433d-bb69-fa222bc2b676/content
11. PVsyst, "Lithium-ion voltage model: Internal Resistance" (Arrhenius temperature correction). https://www.pvsyst.com/help-pvsyst7/batteries_internalresistancelithium.htm
12. "Physics-Informed Neural Networks with Hard Constraints for Axial Temperature Distribution Estimation of Lithium-Ion Batteries" (Arrhenius + SOC resistance model). https://mdpi-res.com/d_attachment/wevj/wevj-17-00275/article_deploy/wevj-17-00275-v2.pdf?version=1779441396
13. EVolve Library, "Thermal Management Strategies" (cooling coefficient ranges). https://evolvebattery.us/library/thermal-management-strategies
14. "Battery Thermal Management: Engineering Sizing & System Design" (cooling topology comparison table). https://www.electrical-equipment-factory.com/blog/battery-thermal-management-guide/
