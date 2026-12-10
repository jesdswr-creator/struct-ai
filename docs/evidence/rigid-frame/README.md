# Synthetic rigid-floor independent-matrix comparison

**Numerical mechanics evidence only—not a seismic analysis, physical validation, building or
member design, code compliance, or a licensed engineer's approval.** All models use the same
idealised fixed-base, first-order, prismatic Euler–Bernoulli frame assumptions. The input loads,
manual offsets and inertia multipliers are synthetic choices, not code-derived project actions.

[The comparison record](pynite-comparison.json) covers **10 cases** and **33,600 scalar
comparisons**, including a 3-by-3 bay, four-storey, 160-member software-bound grid. The cases
exercise X/Y, both signs, centred and positive/negative offsets, a zero-weight storey, a
user-specified controlling minimum, and beam/column inertia factors between 0.01 and 1.0.
They compare the independently recomputed arithmetic, master loads/resultants, effective
section properties, all physical-node displacements, floor motions, base reactions, local end
actions, five station cuts and component extrema per member, and relative translations.

[PyNiteFEA 3.2.2](https://github.com/JWock82/Pynite), installed separately (MIT license),
constructs its own nodes, sections, orientations and 3D member stiffness matrices. Its global
matrix is reduced by a **separately coded** floor-centre coordinate transformation and solved
with NumPy; PyNite's member end-action and diagram methods evaluate those independent physical
displacements. This is **not** a native PyNite rigid-diaphragm feature or an entirely independent
implementation of the floor constraint equations. The independently assembled elementary matrix
in the unit tests is an additional, separate reference. The comparator does not import Struct AI
implementation code; the fixture generator does. Where independently reconstructed element
length differs by roundoff, station/extent comparisons use the recorded tolerances and clamp a
position only if it is at most `1e-12 m` beyond PyNite's end. Output hash checks are merely
recomputable change detectors, not digital signatures.

Across the ten cases, the largest displacement/rotation difference was **1.014e-12** in the
reported m/rad units. The largest reaction, end-action, station-cut or extremum difference was
**1.224e-9 kN or kN·m**. Relative/absolute tolerances and group counts are recorded per case.
Eight intentionally rehashed alterations to a floor force, nodal displacement, end action,
station cut, missing translation, translation level, node level and inertia factor were refused.
The initial comparator attempt incorrectly required exact endpoint inequality across separately
reconstructed decimal-coordinate lengths and refused the maximum grid by a few floating-point
ulps; the explicit `1e-12 m` endpoint rule above corrected that harness issue. No failed or
partial comparison is represented as a pass.

The later [Linux source checkpoint](source-crosscheck.json) passed **2,750 tests**, lint/format
and source UI/worker smoke. The [Windows gate](windows-ea8cf6a.json) passed **2,749 tests** and
compared the rigid result/report between source and the frozen binary. Those tests and this
comparison do not demonstrate engineering suitability, controlled-code applicability, the missing
gravity combinations, real construction, clean-machine or physical-DPI acceptance. See [the
rigid-floor workflow and open gates](../../RIGID_DIAPHRAGM_EXPERIMENT.md).

## Reproduce

Use a new output directory and the pinned application environment. PyNite is deliberately not a
production dependency. Numerical bytes and timings may differ by platform; compare with the
recorded tolerances rather than requiring identical hashes.

```sh
python3 -m venv .cache/pynite-reference
.cache/pynite-reference/bin/python -m pip install PyNiteFEA==3.2.2 numpy==2.4.6 scipy==1.17.1
# Provide native OpenSees dependencies if the host requires them.
.venv/bin/python tools/generate_rigid_crosscheck.py --output .artifacts/rigid-reference-inputs
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .cache/pynite-reference/bin/python \
  tools/compare_rigid_pynite.py .artifacts/rigid-reference-inputs/*.frame.json \
  --output .artifacts/rigid-reference-comparison.json
```

Review the [OpenSees native runtime/network observation](../../NATIVE_RUNTIME_OBSERVATIONS.md)
before running solver processes.
