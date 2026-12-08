# Plan — single-case experimental frame stations

The user asks to complete the remaining designer. This increment is deliberately a
**mechanics-only** step toward, not a replacement for, multi-case envelopes and building
verification. It adds station cuts and exact component extrema for the one existing explicit
uniform-load case; `design_building()` continues to refuse.

## Basis and boundaries

- One straight prismatic centreline member with the existing solver's local end-force
  convention. The left-segment internal cut acts on the +local-x face. At x=0 its force
  and moment are the negative of the i-end forces; at x=L they equal the j-end forces.
- The only distributed load is the entered constant vertical beam load in local z.
  Columns have zero distributed load. No axial or local-y distributed load, point load
  between joints, applied distributed moment, release, offset or changing cross-section.
- Section forces are integrated from the i-end by static equilibrium; local My is
  quadratic under uniform local-z load. Report endpoints, quarter points and any internal
  zero-shear point. Those candidates give each component's exact extrema for this case,
  subject to floating-point arithmetic. Do not call them code load-combination envelopes.
- Verify all six integrated j-end actions against the solver's corresponding j-end output;
  failure, nonfinite values or inconsistent decoded station data blocks publication.
- Version the result. Existing v1 frame evidence must reopen as inputs without silently
  adding a station result or changing its old hash. The new result remains explicitly
  non-design/non-compliance and cannot feed section or building design automatically.

## Acceptance before claims

Independent simply supported and asymmetric hand statics, upward/negative load, unloaded
and pure moment/torsion cases; interior extremum and endpoint cases; mismatch and forged
payload refusals; v1 compatibility; maximum-size transport; real UI, cancellation,
source/frozen report comparison and full regression. A 3D finite-element reference and
these statics do **not** replace an independently verified building model, real load
combinations, seismic/drift, detailing or professional review.

The scoped station increment at source `2749f75` passed **2,255 Linux and 2,255 Windows
full-suite tests**; Windows also passed 24 targeted station and 23 worker tests, plus exact
source/frozen frame JSON and report comparisons. [Recorded runner and artifact identities](evidence/grid-frame/windows-2749f75.json).
These counts refer to that checkpoint, not later untested changes, and the same synthetic
fixtures do not establish project correctness or clean-machine acceptance.
