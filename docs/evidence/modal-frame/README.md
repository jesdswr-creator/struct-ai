# Synthetic modal comparison — mechanics only

**This is not response-spectrum analysis, physical validation, code compliance, building/member
design or engineering approval.** Both programs share idealised fixed-base, elastic,
Euler–Bernoulli frame assumptions. Explicit masses, centres and stiffness multipliers are
synthetic, not code-derived or independently justified for a building.

[The comparison record](pynite-comparison.json) covers **seven cases, 48 modes and 12,873
scalar comparisons**. They include offset centres, per-level property variation, low inertia,
centres at opposite corners, two pairs of repeated eigenvalues and the 3-by-3-bay,
four-storey/160-member software-bound grid. Recorded groups include 48 eigenvalues, 48 periods,
48 frequencies, 9,144 node-shape components, 96 participation factors, 96 effective masses,
96 mass ratios and 3,276 mass-weighted eigenspace-projector entries. Repeated modes are
compared as invariant subspaces, not arbitrary individual eigenvector directions. Ten rehashed
alterations were refused. Recomputable hashes are change detectors, not signatures.

[PyNiteFEA 3.2.2](https://github.com/JWock82/Pynite) constructs separate nodes, materials,
per-level sections, members and a global stiffness matrix. The comparator then applies its own
floor mass-centre constraint transformation, statically condenses massless DOFs and uses
SciPy to solve the symmetric generalised eigenproblem; it also reconstructs node shapes from
the app's floor shapes and verifies eigen-equilibrium. This is **not** a native PyNite
diaphragm or modal solver, nor a wholly independent treatment of rigid-floor kinematics.
The comparator imports no Struct AI modules; the separate fixture generator does. An additional
plain-Python classical-element/flexibility and Jacobi test oracle does not import production
solver or validator helpers. Neither reference validates physical behaviour or code eligibility.

Across these seven cases the maximum absolute eigenvalue difference was `1.373e-6 s⁻²`,
period difference `1.944e-11 s`, node-shape component difference `1.093e-12` in the respective
mass-normalised units, and projector-entry difference `5.990e-11`. Per-group counts, maxima,
tolerances, tool hashes and each fixture hash are recorded in the JSON.

## Numerical boundary caveat

An **additional exploratory case is not included in the seven-case pass**: two levels with
lateral masses `1e6` and `0.01 kN s²/m`, reversed polar mass moments `0.01` and `1e9 kN m s²`,
and highly contrasting bending factors. The direct PyNite-matrix/SciPy generalised-eigen
comparison using `numpy.linalg.solve` did **not** meet the period tolerance for its first mode:
OpenSees reported about `719.303 s` and that reference about `719.247 s`. A separate classical
stiffness/flexibility/Jacobi calculation agreed with OpenSees for this case to about `6e-11`
relative in the first eigenvalue, while changing the reference condensation algorithm changed
the SciPy result. This suggests reference conditioning sensitivity, but it does **not** prove
the correct answer, certify either solver at extremes, or make the failed comparison a pass.
Two such high-contrast configurations are now regression-tested against the independent
flexibility oracle; wider conditioning and independent high-precision validation remain open.
The mathematical input bounds are not assurances of physical realism or universal accuracy.

## Reproduce the recorded seven-case comparison

Use a new output directory/file and the pinned application environment. PyNite, SciPy and NumPy
are reference-only dependencies, not production dependencies. Numerical bytes and timings can
differ by platform; compare using the recorded tolerances rather than requiring identical hashes.

```sh
python3 -m venv .cache/pynite-reference
.cache/pynite-reference/bin/python -m pip install PyNiteFEA==3.2.2 numpy==2.4.6 scipy==1.17.1
# Provide native OpenSees dependencies if the host requires them.
.venv/bin/python tools/generate_modal_crosscheck.py --output .artifacts/modal-reference-inputs
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .cache/pynite-reference/bin/python \
  tools/compare_modal_pynite.py .artifacts/modal-reference-inputs/*.frame.json \
  --output .artifacts/modal-reference-comparison.json
```

The [Linux source checkpoint](source-9c0587c.json) passed 2,797 tests, lint/format and a
source UI/worker smoke with scratch offscreen libraries. The [Windows checkpoint](windows-9c0587c.json)
passed 2,797 tests and compared the actual source and frozen modal result/report. Neither
establishes clean-machine, physical-display or engineering acceptance. The [experiment
boundary and workflow](../../MODAL_FRAME_PLAN.md) and [native runtime observation](../../NATIVE_RUNTIME_OBSERVATIONS.md)
remain applicable.
