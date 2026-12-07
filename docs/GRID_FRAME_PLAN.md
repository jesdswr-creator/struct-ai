# Experimental rectangular-grid frame increment

The user requests completion and self-review. The full building, seismic and code
verification sequence is not yet complete. This increment is deliberately limited to a
**linear-elastic 3D frame analysis experiment**, exposed in the native Analysis page; it is
not a design, not a general BuildingInput, not a code-compliance result, and not a source of
approved member or footing actions. `design_building()` must continue to refuse.

## Scope before implementation

- A rectangular, orthogonal, regular grid with identical X/Y bay sizes, identical storey
  heights and fixed bases. Continuous centreline beam-column connections; columns and
  beams are prismatic solid rectangles. X/Y are horizontal, Z is vertical upwards.
- One explicitly entered elastic modulus and Poisson ratio; gross rectangular elastic
  stiffnesses. Rectangular St-Venant torsion constant evaluated from a finite, documented
  convergent series. This is not cracked RC stiffness or a torsion design provision.
- One user-defined static load case: identical signed global joint forces at **each**
  elevated joint and signed downward uniform loads on **every** X and Y beam at **every**
  level. Each input is mandatory, including explicit zeros. No automatic self-weight,
  slabs/tributary distribution, factor, wind, seismic or mass.
- OpenSeesPy 3D linear Euler–Bernoulli elements. No diaphragms, offsets, rigid zones,
  releases, walls, braces, P–delta, nonlinearity, foundations, irregularity, different
  storeys/sections, settlements, temperatures, construction phases, dynamics, load
  combinations, member-station envelopes or code checks. Treat the result as a model
  experiment, not a project; do not discard real effects to fit this scope.
- Return all entered assumptions, derived section properties, signed nodal movements,
  support reactions and local member **end** actions with axes/sign conventions. The
  solver checks six global force/moment equilibrium residuals; nonfinite, malformed,
  singular, failed or out-of-tolerance analyses publish no result. An equilibrium check
  is necessary but cannot prove model correctness.
- Fixed computational bounds are software limits, not safety or building-code limits.
  No standards constants are consumed and no code status is inferred.
- Work runs in a spawned process with real progress/cancel/cleanup, using the shared
  process-global OpenSees domain lock. Editing an input invalidates a displayed/exportable
  result. Save an integrity-bound JSON to a new file; reopen its inputs only, requiring a
  new run. UI must keep this distinct from the section workspace and PDF intake.
- Test independent hand solutions for axial response, gravity/force equilibrium,
  fixed-end loads, 3D stiffness/axes and torsion series; exercise invalid/missing inputs,
  sign reversals, scaling, isolation, integrity, process cancellation and actual native
  UI. Run full source quality and Windows source/frozen checks where available. These
  benchmarks are not independent building analysis acceptance or a structural sign-off.
