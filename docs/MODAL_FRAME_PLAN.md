# Bounded modal-mechanics increment

The requested destination remains a complete reinforced-concrete building workflow,
including irregular and dynamically analysed buildings. This increment is **not that
workflow**. It establishes and checks a small, explicitly supplied modal mechanics
primitive before any response-spectrum or code-dependent combination is attempted.
The grid below is a software experiment, not a restriction on the eventual project scope.

## Implemented experimental boundary

- Reuse the separate fixed-base, centreline 3D elastic grid with rigid in-plane floors.
  Its existing 1–3 bays in each direction and 1–4 storeys are software bounds. Sections,
  material, member orientation and grid topology remain those of the existing experiment;
  they cannot model arbitrary setbacks, shear walls, flexible diaphragms, foundations or
  other irregular-building features. Floor masses and centres may vary, and per-storey
  beam/column inertia multipliers are entered explicitly. Each beam factor applies to that
  floor's beams; each column factor applies to the columns rising to that floor. Neither is
  selected from a code.
- Each floor has a positive, user-supplied lateral mass and polar mass moment about its
  explicitly supplied centre of mass. The polar moment is **not** a torsional stiffness.
  No weight take-down, unit conversion, accidental eccentricity, vertical mass, member
  self-mass or gravity effect is inferred.
- Solve all three finite rigid-floor in-plane eigenmodes per level, including coupled
  translation/torsion. Report natural periods, mass-normalised shapes and horizontal modal
  participation. Repeated eigenvalues do not have unique individual mode directions;
  compare/report their invariant subspace rather than treating one orientation as unique.
- Independently check fixed and rigid-floor kinematics, the element constitutive law,
  free-joint and floor generalised eigen-equilibrium, modal mass orthonormality and total
  X/Y effective mass. Refuse non-finite, incomplete, singular or inconsistent results. A
  hash is an integrity aid, not authorship or independent engineering review.
- Keep output separate from static cases and design transfers. The isolated worker supports
  cancellation; changing inputs invalidates a result. Saving creates new JSON/text evidence;
  opening validates the saved result but restores editable inputs only, unconfirmed. Modal
  results are refused as static multi-case sources and by `design_building()`.

## Out of scope / fail closed

This does not provide automatic seismic weight or applicability/irregularity decisions,
modal peak combination, accidental/dynamic torsion, simultaneous signed forces, scaling,
vertical excitation, drift, P-delta, code load combinations, member/foundation design or
controlled-code verification. The later [separate draft spectrum calculator](UPLOADED_STANDARDS_REVIEW.md)
returns two manual-period ordinates; this modal primitive does not consume them or perform
response-spectrum analysis. `design_building()` stays unavailable. A mode alone is not a
code dynamic analysis. This primitive must not be used for a construction design.

## Native workflow

1. On **Analysis → Experimental 3D regular-frame analysis**, enter the regular grid, geometry
   and material values, with all five static beam/joint load fields explicitly zero. No load is
   inferred. Select **Calculate separate rigid-floor eigenmodes (experiment)**; it is exclusive of
   the other frame modes or an attached surface-load snapshot.
2. Enter one comma-separated value per floor, bottom to top, in each row: lateral mass
   (`kN s²/m`), polar mass moment about its own mass centre (`kN m s²`), X/Y centre coordinates
   from the grid origin (`m`), and beam/column bending-inertia factors. All are manual choices.
   The software bounds are not building or code limits; use a consistent mass model and units.
3. Review and confirm the stated restrictions, then run. Inspect periods, modal participation,
   mass-normalised floor shapes and the explicit limitations in the report; full nodal shapes
   are saved in JSON. Repeated eigenmodes may rotate within their shared subspace. These vectors
   are not physical displacements or signed member forces.
4. Save to a new file if evidence is needed. Opening restores inputs, clears the calculation
   and requires renewed confirmation and a rerun. A hash is neither a digital signature nor
   engineering approval.

## Evidence and open gates

The test-only classical stiffness/flexibility/Jacobi reference checks every eigenvalue and
nodal shape for centred, offset and repeated-eigenvalue two-storey models; mass scaling,
malformed inputs, rehashed alterations, cancellation, maximum transport and offscreen UI
lifecycle are exercised. Two additional, deliberately high-contrast mass cases are compared
against that flexibility oracle. A [separate PyNite/SciPy comparison](evidence/modal-frame/README.md)
passed seven synthetic cases, including the maximum software grid, with 12,873 scalar
comparisons and ten refused rehashed negative controls. Its separate exploratory extreme-mass
case **failed** the direct generalised-eigen comparison, with conditioning-sensitive reference
results; it is not included in that pass. Wider conditioning and high-precision validation
remain open.

The [Linux source gate](evidence/modal-frame/source-9c0587c.json) passed 2,797 tests, lint and
source smoke; the latter exercises a genuine native modal run, save/reopen, repeat and
cancellation, with scope warnings. The [Windows gate](evidence/modal-frame/windows-9c0587c.json)
passed 2,797 tests and compared the actual source/frozen modal result/report. Offscreen tests
and agreement among numerical models with shared assumptions are not physical-building or code
validation. Clean-machine/physical-display and professional acceptance remain open. For
controlled-code blockers, see [the official-access record](research/OFFICIAL_BIS_ACCESS.md).
