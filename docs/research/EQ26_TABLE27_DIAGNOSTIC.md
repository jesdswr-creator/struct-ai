# EQ26 Table 27, combination 12 — bounded sensitivity investigation

**Research only. This does not reproduce a controlled SP16 chart, prove how the EQ26 authors
read it, establish the as-detailed cage, or approve a section or building.** The original
[comparison](../EQ26_REFERENCE_COMPARISON.md) and its failing results remain unchanged.

## What is actually known

The historical [IITK–GSDMA EQ26 example](https://www.iitk.ac.in/nicee/IITK-GSDMA/EQ26.pdf)
uses Chart 44 for its four-face column checking, and its Table 27/12 reports 2547 kN, moments
64 and 393 kN·m, a moment coefficient of 0.14, a rounded capacity of 438 kN·m and utilisation
0.901. The document states a provided area of approximately 6968 mm² and `p/fck` of 0.111.
The archived input fixture preserves those observations without modification. The section's
sixteen bars are 8×25 mm and 8×22 mm; the two explicit equal-pitch diameter assignments remain
conditional interpretations, not confirmed as-detailed geometry. The public web PDF has not
been locally hashed against the supplied attachment; the fixture records the attachment's hash.

An [IIT Kharagpur NPTEL teaching lesson](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l25.pdf)
describes the four-face SP16 charts as based on twenty equally spaced bars, six rows, an M20
basis and a family of `p/fck` curves. A [separate column lecture](https://aquibzafar.wordpress.com/wp-content/uploads/2018/02/2-column.pdf)
describes the outer rows as 30% of the steel each, and the four inner rows as 10% each.
These are educational source descriptions, **not the controlled chart or proof of its exact
material and rounding assumptions**. No SP16 chart was digitised in this investigation.

## Results: isolate the assumptions

For the mixed-bar fixture, the exact total steel area is 6968.053 mm², `p/fck = 0.111489`
(where `p` is percentage steel), and `Pu/(fck b D) = 0.40752`, reported as 0.41 in the table.
At M25 with `b = D = 500 mm`, one unit of `Mu/(fck b D²)` corresponds to **3125 kN·m**.
The independent numerical exercise uses the already documented hand concrete integration,
representative steel stress curve, displaced-concrete subtraction and a separate root method.
These are the **declared test model**, not a verified reproduction of the historical chart.

| Separate diagnostic case | Normalised parameters | Moment, in M25-equivalent kN·m |
|---|---|---:|
| Actual mixed cage, interpretation A; M25, actual Pu | actual area / 0.40752 | 407.261 |
| Actual mixed cage, interpretation B; M25, actual Pu | actual area / 0.40752 | 403.625 |
| Hypothetical 20 equal bars; M25, actual area and Pu | 0.111489 / 0.40752 | 404.602 |
| Same 20-bar idealisation on M20, scaled using its dimensionless ordinate | 0.111489 / 0.40752 | 406.726 |
| Same M20 idealisation at the printed rounded axial coordinate | 0.111489 / 0.41 | 404.956 |
| Linear interpolation of *this model's* 0.10 and 0.12 ordinate calculations | 0.111489 / 0.41 | 405.064 |
| **Counterfactual:** take the upper 0.12 calculation rather than interpolate | 0.12 / 0.41 | 431.528 before ordinate rounding |

The hypothetical equal-bar section has bar-centre offsets of 50 mm and row coordinates
−200, −120, −40, +40, +120 and +200 mm. It is an analytical sensitivity, **not** the source's
sixteen-bar cage. Holding the normalised parameters while evaluating M20 requires scaling
both the total steel area and Pu for that different material basis; values in the right column
are then rescaled to an M25-equivalent moment, not claimed to be actual M20 capacities.
The machine-readable [full numerical record](../evidence/eq26/chart-diagnostic.json) retains
both M20 and M25 inputs, neutral axes, force residuals and separate 20,000-strip midpoint
crosschecks.

## A plausible, unproven explanation — not a correction

In this particular twenty-bar model, the **counterfactual** upper `p/fck = 0.12` result at
`Pu/(fck b D) = 0.41` has an ordinate of about **0.13809**. Rounding that ordinate to two
decimals gives **0.14**, and `0.14 × 3125 = 437.5 kN·m`, which rounds to the printed
438 kN·m. Substituting the *unrounded* 437.5 and the printed alpha 1.53 into the indicated
biaxial arithmetic gives **0.90146**, close to the printed 0.901. The separate first term is
approximately 0.05282, however, while the table prints 0.052; the individual terms are not an
exact reproduction and the original unrounded data are not known.

**This does not show that the authors used the upper curve or that this is the right chart
reading.** It is a numerical hypothesis worth checking against the controlled chart and the
authors' actual interpolation/rounding notes. In particular, `p/fck = 0.12` represents
**7500 mm²** on the M25 basis, not the specified 6968 mm². Substituting it as though it were
the physical cage would change the input and can mask a failure. The app still uses the two
explicit mixed cages and preserves their actual load cases; the direct raw-curve mode retains
its nonconvexity failure, and both conservative-mode checks retain **REVISE SECTION**. Minimum
eccentricity and the conditional sway/restraint qualification remain separate issues.

## Reproduce and test

```sh
python docs/research/eq26_chart_diagnostic.py > .artifacts/eq26-chart-diagnostic.json
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest docs/research/test_eq26_chart_diagnostic.py -q
```

The tests verify the inputs, six row counts/area, unchanged source fixture, equilibrium and
midpoint agreement, interpolation, counterfactual area, explicit refusal to claim approval,
and evidence fingerprints. They also compare the saved current-source service excerpt with
the fixture and the independent raw capacities; that test does not rerun the service. They are
a small pure-Python research gate run separately from the application's full test suite.
Numerical last digits can vary by platform. The first local pytest attempt loaded an unrelated
Qt plugin and failed because `libGL.so.1` was not on its library path; the isolated pure-Python
command above passed **6 tests**. This is not evidence of a new native Windows or
chart-verification gate.

Resolution still requires the actual historical chart/readings, all material/rounding
assumptions, the as-detailed cage and restraint/sway review, and independent engineering
assessment. No normative code record, production algorithm, input or reported failure was
changed by this study.
