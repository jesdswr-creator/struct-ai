# M5 bounded plan — explicit linear action-effect combinations

**Status: bounded service and native one-location desktop form implemented; M5 is not complete.**
The service tests pass, but the new desktop integration test could not run in this Linux image
because `libGL.so.1` is absent. No GUI acceptance is claimed for the form. This feature advances
only draft load-effect arithmetic within the selected RC G+4 / 15 m product scope. It is not a
building analysis, load-generation method, member design, or code-compliance result. See the
current [milestone report](../MILESTONE_REPORT.md) for verified test scope and exclusions.

## User decisions and evidence basis

On 2026-11-27 the user selected **RC G+4, maximum 15 m** and **cited public-source draft data**.
Those choices are project scope, not defaults for an individual building. Structural-height
measurement, basement/mezzanine treatment, structural system, occupancy, geometry, site, soil,
materials, loads, and applicable editions/amendments remain unresolved or explicit inputs.

## Bounded first implementation

- Accept exactly one explicit dead-load set and one explicit imposed-load set, plus at most one
  wind and one earthquake set for each of `X_POSITIVE`, `X_NEGATIVE`, `Y_POSITIVE` and
  `Y_NEGATIVE`. The required action basis is characteristic/unfactored; already factored actions
  are refused. Every case must cover the same uniquely named response locations and use the same
  declared global component convention.
- Require the caller to confirm that the supplied effects are compatible with linear elastic
  superposition. This declaration is not independently verified by the application.
- Apply only the draft IS 456:2000 Table 18 gravity and single-lateral-action ULS factors:
  `1.5D + 1.5L`; for each supplied wind or earthquake case, `1.2D + 1.2L + 1.2H`,
  `1.5D + 1.5H`, and `0.9D + 1.5H`. The cited source is the [public Internet Archive
  OCR text](https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt), IS 456:2000
  36.4.2 / Table 18. It is a parsed OCR source, not a controlled current edition or scan review.
- Resolve every factor from the fail-closed catalogue, snapshot actual-use provenance, preserve
  signed effects, compute each component with deterministic summation, and hash the complete
  immutable run. Missing draft data or a current-amended-code request refuses.
- Ship every factor as unverified. Source transcription, result arithmetic and tests do not
  constitute controlled-code verification or professional review.

## Explicit exclusions

No dead/imposed/wind/seismic load generation, self-weight, occupancy/roof schedules, tributary
areas, wind-pressure calculations, seismic spectra/base shear/mass, response-spectrum or
orthogonal 100/30 combinations, accidental torsion, serviceability combinations, stability
analysis, nonlinear analysis, P-delta, load-pattern search, combination envelopes, member or
foundation checks, drawings, or building sign-off. An absent category/direction is **not** a
zero load: it is simply not analyzed. Single-lateral combinations are not a complete seismic
combination set. Effects must already have been computed elsewhere and independently established.

## Acceptance for this increment

1. Strict service inputs require explicit cases, consistent target sets, signed finite components,
   draft acknowledgement and the superposition declaration; no physical/project defaults.
2. Independent hand-sum tests cover all factor families, sign retention, multiple targets/cases,
   missing/duplicate/inconsistent inputs, overflow/domain errors and source-basis refusal.
3. Result validators reproduce combinations from immutable inputs and provenance; content hashes
   detect accidental change (they are not signatures). Readable reports show all supplied and
   generated vectors, actual factor records, warnings and mandatory limits; JSON/report exports
   are new-file-only.
4. The native desktop exposes exactly one explicit response location, blank values, optional
   explicitly identified lateral cases, two confirmations, result invalidation on every edit,
   versioned new-only input save/open, and current-result-only JSON/report export. Reopening
   inputs resets both confirmations and restores no result; workspace close confirms before
   discarding unsaved inputs or an unexported result. The GUI implementation test exists
   but remains unrun in the present Linux environment because `libGL.so.1` is missing.
5. Section and building services remain distinct; frame results are not auto-imported and
   `design_building()` continues to refuse.
6. The service-relevant unit tests, Ruff and formatting pass. Full GUI, clean-machine, frozen
   bundle and full application acceptance are separate unpassed gates.

A later M5 gate must source and independently test actual load generation, applicable patterns,
other required combinations and their project/jurisdiction applicability. Passing this increment
will **not** close M5, enable BuildingInput, or permit construction design.
