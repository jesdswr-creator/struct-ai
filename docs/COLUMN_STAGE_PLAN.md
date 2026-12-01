# M3 — rectangular column section stage (implementation plan)

This advances the unfinished engineering, not complete-building acceptance. The user has
already authorised public-source **draft** numerical transcription and requested independent
self-review. Later user samples are additional testing, not this stage's verification plan.

## Preconditions and retained blockers

- Restored baseline: 818 tests passed, Ruff and formatting passed; actual OpenSees and
  offscreen PySide6 imports succeeded. Evidence: `.artifacts/recovery/baseline-quality.txt`.
- M1 and scoped M2 remain available. Fire cover, maximum crack-spacing charts, deflection
  charts and current-amendment review remain blocked. This stage does not relabel M2 complete.
- Whole-building modelling, actions, RSA, ductile detailing and construction exports remain
  unavailable until their own deterministic engineering gates pass.

## Explicit assumptions / scope

1. Assess one **supplied** tied rectangular section, with one symmetrical uniform-diameter
   perimeter cage and explicitly supplied factored compression and signed biaxial moments.
   No hidden bar choice, section enlargement, load combination or effective-length assumption.
2. The user supplies unsupported length, both effective lengths and their calculation reference.
   Both effective-length/lateral-dimension ratios must be strictly less than 12; slender-column
   effects are refused, not approximated away. No member or frame stability approval.
3. Plane sections, concrete tension neglected, unconfined parabolic/plateau concrete and the
   existing explicit representative cold-worked steel curve. Do not silently substitute TMT.
   New column concrete uses the sourced 0.67/1.5 basis; old beam 0.446 rounding is NOT changed.
4. Column all-compression strains use IS 456:2000 39.1, not the beam-only extreme-strain
   integration. Steel replaces displaced concrete at its centroid (declared concentrated-bar
   fibre idealisation). No SP16 chart digitisation or undocumented curve values.
5. IS 456:2000 39.6 load-contour route uses independently solved uniaxial capacities at the
   same axial load. Interpolate alpha exactly between its sourced endpoints, not rounded
   secondary formula coefficients. Puz is an alpha normaliser, NOT an admissible axial capacity.
6. Minimum eccentricity is checked with actual actions and two separate one-axis-at-a-time
   cases; do not silently magnify both axes simultaneously or drop the companion actual moment.
7. Check longitudinal minimum/maximum, minimum bar diameter and periphery spacing, but no
   claim to have checked ties, confinement, shear, lap zones, fire, durability or SCWB.
8. Entire code inventory remains unverified. Required unknown data fails closed. Curves and
   points are draft section capacities, not permission to apply concentric load to a member.

## File-level work

- `docs/research/M3_DRAFT_DESIGN_BASIS.md`: source/edition review, equations in our own words,
  rejected OCR/teaching shortcuts, separate analytical reference calculations and caveats.
- `codes/is456_2000/data/columns_draft.json`: per-scalar provenance, no copyrighted code prose.
- `design/column_models.py`, `column_materials.py`, `column_interaction.py`: strict contracts,
  arbitrary linear-strain concrete integration, discrete bars, signed P-M interaction and checks.
- `services/engine_service.py`: sole calculation/validation/report boundary; immutable hashed
  results and honest capability metadata. Keep `design_building` refused.
- `services/section_forms.py`, `section_samples.py`, sample JSON: explicit opt-in column form
  within existing saved-workspace/process/cancellation infrastructure; no array form shortcuts.
- `gui/desktop_window.py`, `gui/widgets/interaction_plot.py`, table models: functional Columns
  navigation, section curves, returned checks and trace; existing nine pages and permanent banner.
- `reporting/columns.py`: returned numbers/provenance only, no reporting-side design maths.
- Unit/integration/GUI tests: independent hand points, unrelated numerical quadrature, equilibrium,
  steel displacement, axial-end and pure-bending limits, both signs/axes, minimum eccentricity,
  alpha endpoints, strict refusals, missing data, deterministic hashes, stale results and real UI run.
- `MILESTONE_REPORT.md`, limitations/user guides: actual test counts, captures and remaining gates.

## Numerical acceptance

- At least three independently derived section points, including partial and full compression;
  independent dense integration across both strain regimes, not the same kernel mocked twice.
- Curve is closed, both signed branches are retained, axial ordering is tested, and curvature/
  convexity behaviour is examined explicitly. Never fabricate a convex envelope to mask a failed
  constitutive assumption; any limitation found is documented and must not inflate capacity.
- Axial inversion brackets the equilibrium solution and conservatively reports its lower-moment
  bracket with recorded residual/error, not a passing tolerance. Overload produces a failed check
  or an explicit typed refusal; it cannot return NaN/zero-capacity ratios.
- All existing tests, new tests, Ruff, format and diff checks must be green before reporting M3.
  Source and native-Windows verification are distinguished; the old EXE is not this new stage.

## Self-review finding and explicit additional route

Independent 1,600-point hand-formula sweeps exposed narrow nonconvex turns that the initial
160-point plot diagnostic missed, including in the first candidate passing SAMPLE. That
coarse diagnostic is **not accepted**. The original counterexample remains a fixed regression
fixture. Do not adjust the constitutive values, original hand expectations or raw curve to pass.

Before further implementation, add these controls:

- Verify a denser internal sample AND every steel/concrete strain transition (with points on
  each side); plot resolution must not define the verification resolution.
- Keep the original direct-strain route fail-closed for nonconvex curves.
- Add a separately named, explicitly selected **conservative convex-domain route**. Form the
  intersection of the inward half-planes of the sampled signed curve, NOT its convex hull.
  This is the lower envelope of affine moment bounds, hence concave M(P) / a convex signed
  domain. It is an extra software conservatism, NOT an IS-code factor or alternate material law.
- At the ACTUAL Pu, the used capacity is the lesser of the independently bracketed raw
  strain-compatible capacity and this conservative domain bound. Never increase a capacity.
  Return both values and the reduction. A polygon approximation alone cannot approve a demand.
- Preserve/display raw nonconvex diagnostics, named route, sampling resolution and inner curve.
  Verify the envelope using a different mathematical construction in tests, and verify that
  every used capacity is no larger than the raw axial root. No silent smoothing or mode change.

This resolves a software acceptance criterion by an explicit conservative restriction. It does
not claim that IS 456 requires every strain-compatible constitutive locus to be globally convex,
nor establish current-code compliance. Unrestricted/direct M3 acceptance remains separate.
