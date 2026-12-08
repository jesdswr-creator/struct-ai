# Synthetic manual-combination and prescribed-lateral verification

**This is numerical mechanics evidence, not seismic-code analysis, complete design,
physical validation or a licensed engineer's approval.** The reference loads and grid are
synthetic; all participants share simplified first-order elastic, prismatic,
Euler–Bernoulli frame assumptions. No building is designed. There is no automatic load
combination catalogue, hazard, mass/spectrum, code-selected eccentricity, rigid diaphragm,
code drift check or transfer to member-design tools.

## Independent frame-program comparison

The [comparison record](pynite-comparison.json) uses separately installed
[PyNiteFEA 3.2.2](https://github.com/JWock82/Pynite) (MIT license) as a test reference,
not an application dependency or selected production backend. The comparator imports no
Struct AI solver modules. It reconstructs the grid, supports, sections, explicit loads and
local/global axis transformations and solves the synthetic frames separately.

- **Two manual combinations**, each with two signed source cases and independently factored
  loads: **7,608** scalar checks across the six separate case/combination solves. Checks cover
  every reported nodal displacement, support reaction, end action, station cut, component
  extremum and its location. The worst action difference was `4.68e-12` kN or kN·m.
- **Two offset lateral patterns**, in X and Y on different grids: **5,029** scalar checks,
  including the manual force distribution and offset moment, nodal displacements/relative
  translations, reactions, end actions, cuts and extrema. Peak local member-end torsion was
  respectively **1.186** and **1.471 kN·m**, so these cases exercise nonzero torsion. Worst
  reaction/action difference was `9.79e-11` kN or kN·m and worst displacement/rotation or
  relative-translation-ratio difference was `3.42e-15` in their reported units. Comparison
  tolerances and exact counts are in the JSON.
- Three negative controls changed a floor force, removed a storey translation, or changed a
  combination factor and then recomputed the outer hash. The comparator refused each and
  did not write a PASS record. Hashes are recomputable change detectors, not signatures or
  proof that the physical model or engineering inputs are correct.

The project's own tests separately use a hand calculation and independently assembled 3D
stiffness reference for both directions and signs, and exercise zero/reverse loads, offset,
solver failure, superposition/equilibrium mismatches, rehashed alteration including forged
reported tolerance, process cancellation, maximum-size synthetic grids, save/reopen and
native UI. At source `89aad54`, the full Linux regression passed **2,453 tests in 755.93 s**
and exited 0 with Ruff/format; the serial source smoke chain also exited 0. It exercised the
solver, 49 section commands, 50 desktop flows, 15 assistant fixture flows, single/two-case/
combination/lateral frame flows and eight synthetic PDF cases. [Source record and hashes](source-89aad54.json).
The separate [Windows checkpoint](windows-89aad54.json) passed **2,453 full-suite tests in
867.14 s**, targeted combination and lateral tests (which overlap the suite), and the actual
source/frozen solver, section, desktop, assistant, frame and PDF comparisons. All four frame
JSON/report variants, including manual combination and prescribed lateral response, matched on
the same Windows runner. Its [unsigned EXE + required runtime](https://github.com/jesdswr-creator/struct-ai/actions/runs/48015711754/artifacts/16148319838)
is **65,931,747 bytes** as an API ZIP; GitHub reports expiry **2026-12-15 08:23:24 UTC**. Extract
the full ZIP and keep `_internal` beside `struct_ai.exe`. ZIP/EXE hashes are API/CI observations,
not independently rehashed here. The reference and CI do not establish code applicability,
real building behavior, load sufficiency, members, connections, foundations, clean-machine
acceptance or safety.

## Reproduce

Use an empty output directory and the project's pinned Python environment. PyNite is installed
in a separate test-only environment; adapt paths for Windows. Numerical bytes can differ across
platforms; use the comparator's tolerances rather than requiring identical hashes.

```sh
python3 -m venv .cache/pynite-reference
.cache/pynite-reference/bin/python -m pip install PyNiteFEA==3.2.2 numpy==2.4.6 scipy==1.17.1
.venv/bin/python tools/generate_lateral_crosscheck.py --output .artifacts/lateral-reference-inputs
OPENBLAS_NUM_THREADS=1 .cache/pynite-reference/bin/python tools/compare_lateral_pynite.py \
  --lateral .artifacts/lateral-reference-inputs/lateral-x.frame.json \
            .artifacts/lateral-reference-inputs/lateral-y.frame.json \
  --combination .artifacts/lateral-reference-inputs/combination-one.frame.json \
                .artifacts/lateral-reference-inputs/combination-two.frame.json \
  --output .artifacts/lateral-reference-comparison.json
```

The source UI smoke can be run with
`python tools/smoke_grid_frame.py --output .artifacts/frame-source` (a new folder). Its
`manual_combination_result_and_report_compared` and
`prescribed_lateral_result_and_report_compared` flags are **false** unless the actual frozen
executable has also been run with that source evidence. Review the native runtime
[observation and network caution](../../NATIVE_RUNTIME_OBSERVATIONS.md) before testing.
