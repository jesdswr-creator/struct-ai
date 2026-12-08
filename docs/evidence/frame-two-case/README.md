# Independent synthetic two-case frame comparison

**Mechanics verification only; not a building design, code check or professional approval.**
The comparison uses a separately installed [PyNiteFEA](https://github.com/JWock82/Pynite)
3.2.2 (MIT-licensed) in an isolated Python environment. PyNite is a test reference, not an
application dependency, packaged library or newly selected backend. It receives only generated
synthetic results; it does not import the Struct AI solver or reuse its matrix assembly.

The reproducible [comparison record](pynite-comparison.json) covers three different regular
grids: 1×1×1, 1×2×1 and 2×1×2 bays/storeys. Each has two independently entered, signed
load patterns. The reference recreates geometry, fixed supports, rectangular-section properties,
material and loads from the explicit inputs, rotates PyNite's global/local axes to the app's
conventions, and solves each case independently. Both programs assume first-order elastic
Euler–Bernoulli centreline members, the same section/torsion theory, fixed bases and the same
simplified load distribution; they are not independent tests of those real-world assumptions.

Across the six synthetic solves, the tool checked **456 displacement/rotation components**,
**192 support reaction components**, **1,128 local end actions** and **3,048 station-cut
actions**. It also checked **1,128 individual case extrema**, their 1,128 reported locations,
564 pair extrema and their 564 reported controlling-case locations against PyNite's independent
full-member maxima/minima and diagram values. Maximum absolute differences were approximately
`6.40e-17` for displacements/rotations and `2.03e-12` kN or kN·m for reactions/actions.
The declared comparison tolerances and per-case counts are in the JSON. Exact tie-breaking,
malformed/finite inputs, failure/cancellation, saved-file integrity and historical compatibility
are checked separately by the regular test suite.

Three negative-control runs independently changed a case load, an envelope value and a
controlling case, **recomputing relevant SHA-256 hashes in each modified fixture**. The
comparison refused each discrepancy and did not write a PASS record. Hashes are change
indicators, not signatures or evidence of a correct design.

The first full source regression on `cbcfe5f` **failed**: 2,364 passed and one architectural
boundary test rejected a direct GUI import of an analysis model. The subsequent fix routes
saved-input formatting through the service boundary; its targeted tests passed. The first
[Windows run](https://github.com/jesdswr-creator/struct-ai/actions/runs/47992890520) passed
its focused frame stages but was deliberately cancelled before full-suite completion after
the source failure was found. It is not a successful full or frozen build. The corrected
[source checkpoint](source-c27dcec.json) passed 2,366 tests and its separate source smokes;
the [Windows checkpoint](windows-c27dcec.json) independently passed the same full test count
and compared both case files/reports between source and the actual frozen executable.

## Reproduce the limited comparison

From a checkout with the project's pinned environment installed, use a separate test-only
virtual environment for PyNite. The paths below illustrate Linux; adapt the Python executable
paths for Windows. Use **new/empty** output folders. Dependencies must be obtained through
an approved source; the application neither downloads nor bundles PyNite.

```sh
python3 -m venv .cache/pynite-reference
.cache/pynite-reference/bin/python -m pip install PyNiteFEA==3.2.2 numpy==2.4.6 scipy==1.17.1
.venv/bin/python tools/generate_frame_crosscheck.py --output .artifacts/frame-reference-inputs
OPENBLAS_NUM_THREADS=1 .cache/pynite-reference/bin/python tools/compare_pynite_frame.py \
  .artifacts/frame-reference-inputs/one-by-one.frame.json \
  .artifacts/frame-reference-inputs/one-by-two.frame.json \
  .artifacts/frame-reference-inputs/two-storey.frame.json \
  --output .artifacts/frame-reference-comparison.json
```

The recorded comparison was run on Linux/Python 3.11.2 using NumPy 2.4.6 and SciPy 1.17.1;
it records hashes of the generator, comparison tool, fixtures and results. Numerical bytes
can change across platforms/solver versions, so reproduce the declared **tolerance** checks
rather than assuming identical hashes. The six cases do not cover arbitrary/irregular buildings,
real site loads, asymmetric torsional building response, code combinations, seismic behavior,
cracking, second-order effects, reinforcement or construction. A licensed structural engineer
must independently establish the model, loads, code applicability and design.
