# Plan — explicit linear combination on the experimental frame

This increment advances the request for load combinations, seismic analysis and complete
member design without claiming that those building-design capabilities are complete.
It adds one **user-specified** signed linear combination of the existing two uniform
static patterns on the existing idealised grid. The user explicitly enters both factors,
including zero; no factor, code case, loading, building use or earthquake method is inferred.
The user can rerun for another combination. It is a mechanics experiment, not a complete
IS 875/IS 1893 combination set or a construction design.

## Contract

- Solve and retain both original cases with the existing validated pair. Form a third load
  pattern as `factor_a * A + factor_b * B` for each of the five load components, subject
  to the existing numerical load bounds, and solve that pattern independently on the same
  grid. Report the **complete third solution** with concurrent six-component cuts at each
  reported location. Its single-component extrema are separately labelled and must not be
  assembled into a concurrent vector.
- Verify geometry, topology, section properties and solver metadata, plus every nodal
  displacement, support reaction, end action and applied resultant, against signed linear
  superposition. Evaluate a cancellation-aware software tolerance using the sum of weighted
  magnitudes and an absolute floor; this is not an engineering utilisation tolerance.
  Recalculate combined member station cuts/extrema from its own end actions and distributed
  loads. Do not add case extrema or select cases by component to create a load vector.
- Any invalid factor/load, solver error, imbalance, superposition mismatch, deadline or
  cancellation prevents publication of the entire combination. Persist a versioned,
  integrity-checked record; reopen inputs only, clearing confirmation. Validate nested and
  outer hashes and recompute the documented consistency checks even if hashes are recalculated.
  The reader does not re-solve the cases: coordinated falsification can evade those checks.
  Hashes are change detectors, not signatures, proof of a solver run or model validation.
- Keep old single and pair formats, results, reports, worker/file limits and defaults working.
  Test the maximum allowed grid through real worker transport and save/reopen; bounds are
  software limits and are not proof that every numerical input will fit.
- Expose the feature through the existing native UI, initially disabled with blank factors;
  edits/toggles invalidate prior results. Extend the actual source/frozen smoke to exercise
  combination save, open, rerun and cancellation, and compare full exported files.

## Verification required

Hand factor arithmetic, reverse/zero/sign combinations, cancellation, no extrema addition,
all vector superposition checks, direct third solve against a separately assembled 3D
stiffness reference, corrupt rehashed files, bad inputs and output limits, real worker and
UI file lifecycle, old fixtures, Ruff/format and full regression. Source/frozen Windows
checks are a separate gate. All comparisons use synthetic examples and do not verify a
real project, code factors, the completeness of required combinations, current standards,
seismic action generation, full member/connection/foundation design or professional approval.
