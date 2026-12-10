# Plan — prescribed lateral-force response, not code seismic design

The requested seismic pipeline is not available: there is no verified code catalogue for
IS 1893, no building model, diaphragm, mass/dynamic analysis, irregularity screening,
accidental torsion or ductile/member-design pipeline. Do not label an externally supplied
base shear or its static response an IS 1893 seismic analysis, or present it as safe for
construction. `design_building()` and earthquake-action shear checks continue to refuse.

This bounded mechanics increment allows one manually prescribed **signed total lateral
force** in X or Y, an explicit signed offset `e`, a deliberately selected exponent `p`, and
one explicitly entered nonnegative weight per storey (at least one positive). It distributes
the total force by `F_i = V * W_i * h_i**p / sum_j(W_j * h_j**p)` at the existing evenly
spaced floor heights. This is generic arithmetic for an assumed pattern, **not a statement
of a code rule**. The user supplies the force, offset, weights, exponent and direction;
this frame mode does not calculate a spectrum, mass, hazard, applicable method, minimum base
shear or factors. A later [separate draft spectrum calculator](UPLOADED_STANDARDS_REVIEW.md)
returns two raw ordinates only and does not apply them to this mode.

At each floor, the selected nodal force parallel to the lateral direction is
`F_i/n + F_i*e*d_j/sum(d_k**2)`, where `d_j` is a joint's perpendicular coordinate from
the grid centre. Positive offset is +Y for X force and +X for Y force, so the corresponding
moments about the centre are `-F_i*e` and `+F_i*e`, respectively. All individual nodal
forces are reported and are added to the base input. The offset is manually supplied, may be
zero, and must lie within the perpendicular grid extent (a software limit). The distribution
is an arbitrary static force choice, **not** a rigid diaphragm, an automatic accidental
seismic eccentricity, or code torsion amplification. It may produce opposing nodal forces.
All other frame restrictions remain.

The versioned result retains the original inputs, distributed floor forces, the full
independently solved elastic frame response and node-by-node relative storey translations
and ratios. The latter are **unamplified numerical observations, not code drift checks**.
Recompute forces, input and drift on read; check full global equilibrium and applied
resultant and reconstruct the equilibrium tolerance rather than trusting its saved value.
Refuse inconsistent, missing, nonfinite, out-of-bound or partial data. Reopening does not
re-solve the structure, so coordinated falsification can evade these checks and hashes are
not signatures. Loading or editing clears current results; reopening restores only inputs
and clears scope review.
Pair/combo and lateral modes are mutually exclusive: no lateral-to-member design handoff
or automatic seismic load combination is implied.

Required validation: hand-force, applied moment and drift arithmetic, signed reverse and zero,
manual offsets, multiple levels/weights/directions, independently assembled 3D stiffness
solution with varying joint actions, static equilibrium, rehashed-data tamper, invalid inputs, isolated
worker/cancel, maximum grid/file round trip, UI/refusal/reopen and actual source/frozen
smokes. Retain old frame results/hashes and all other process limits. Full seismic and
building/member design remain blocked pending verified standards and independent review.
