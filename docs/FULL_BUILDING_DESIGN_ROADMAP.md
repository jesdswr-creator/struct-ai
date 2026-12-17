# Full-building design roadmap

**Status: planning only.** This roadmap does not implement or enable building design.
`struct_ai.services.engine_service.design_building()` must continue to refuse every request
until the engineering and acceptance gates below are closed. Passing tests, a packaged EXE,
or the existing experimental frame tools are not building-design acceptance.

## Authorized envelope and current baseline

The selected product envelope is **reinforced-concrete G+4, maximum 15 m**, using cited
public-source draft data for development. The definition of the 15 m structural height,
basement/mezzanine treatment, structural system, occupancy, geometry, site actions, soil,
materials, exposure, applicable standard editions/amendments and detailed deliverable scope
remain open. The product must not silently expand to six storeys, irregular structures or
other systems.

The draft-data route permits implementation from cited public sources; it does **not** verify
those values or establish current-code compliance. The current code catalogue remains
unverified, and missing, ambiguous or amendment-dependent data must keep refusing the affected
route. Distribution intent is internal use, with OpenSees retained as the application solver;
licensing and release review remain required.

The application currently has useful but separate capabilities: section/component checks,
manual one-location load-effect arithmetic, bounded load/seismic arithmetic and an experimental
regular-grid frame. There is no versioned `BuildingInput`, project-level generated-load
pipeline, validated building solver/design pipeline or independent whole-building acceptance.
`design_building()` and building project save/load remain unavailable. Optional local Ollama
assistance is not an engineering calculation engine and is not a prerequisite for the design
workflow.

## Intended end-to-end product

A supported project should have one explicit, versioned source of truth and a traceable path:

```text
project facts and geometry
  → model and support validation
  → explicit load sources and generated load cases
  → applicable combinations
  → validated 3D analysis
  → concurrent member actions and envelopes
  → member / connection / foundation checks and detailing
  → reviewed reports and drawings
```

Every arrow needs its own validators, provenance and independent checks. A missing input,
unsupported structural system, unresolved code source or failed solver check must stop the
relevant run. A result must never be promoted from an experimental form or a partial subcheck
into a complete building result by relabelling it.

## Decisions to close before supporting a project

The selected G+4 / 15 m envelope is retained. The following are still project-basis decisions,
not software defaults:

1. **Scope and geometry:** definition of structural height; treatment of basements and
   mezzanines; permitted plan/elevation regularity; grids, setbacks and openings; whether the
   first supported system is moment frames only or includes structural walls, dual systems,
   transfer levels or other systems.
2. **Floor and load path:** slab types and action distribution; diaphragm assumptions; walls,
   stairs, parapets, partitions, façade and equipment; whether and how each load reaches beams,
   columns, walls and foundations.
3. **Project actions:** occupancy and live-load schedule; roof actions; site/location; wind
   parameters; seismic hazard, soil class, importance, response factor and analysis method;
   construction/live-load cases and required combinations. The project supplies or explicitly
   selects every applicable fact.
4. **Materials and detailing:** concrete and reinforcement grades, exposure/durability, cover,
   aggregate, fire resistance, construction tolerances, ductility/system classification and
   reinforcement products.
5. **Standards and jurisdiction:** adopted editions, amendments, applicability rules and
   controlled source material for every supported design route. Public transcription alone
   remains draft evidence. Unavailable or unclear provisions remain blocked.
6. **Deliverables:** which slabs, beams, columns, walls, joints, stairs, foundations,
   connections, reinforcement schedules and drawings are actually included. A workflow is
   complete only for its declared, validated scope; excluded systems must be visible and refused.

Before a full-design claim, record these choices in a reviewed design-basis matrix. Do not
infer them from an address, PDF, AI output, sample, historical project or a regular-grid
mechanics experiment.

## Phased implementation and acceptance

The stage labels below preserve the existing M2–M15 sequence in
[`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md). Some experiments already exist, but their
existence does not mean their full milestone is complete.

### Gate 0 — scope, source and design-basis matrix

- Reconcile the chosen G+4 / 15 m envelope with precise height measurement, supported systems,
  exclusions and project input requirements.
- Inventory every required action, load path, analysis method, member check and output against
  the adopted standards and amendments. Identify each record as verified, unverified, missing
  or unresolved; current records remain unverified unless independently reviewed through the
  repository's verification process.
- Establish independent reviewers, benchmark cases and the solver-comparison strategy before
  implementing calculations.

**Exit:** no silent project defaults; unsupported systems and missing data have explicit
refusals; the design basis is reviewed. This gate authorizes planning and draft implementation,
not a code-compliance claim.

### M2–M4 — complete member and component design foundations

Close the existing scoped gaps before consuming building-analysis actions:

- **M2:** complete the declared beam-member routes, including remaining serviceability,
  durability/fire and detailing provisions, with correct section/member scope. Preserve current
  fail-closed behaviour where sources or applicability are not established.
- **M3:** independently validate the complete supported section interaction/capacity domain,
  longitudinal reinforcement, biaxial demand and unsupported geometry routes; do not rely on a
  plotting grid or an automatically conservative hull as proof of section validity.
- **M4:** complete the supported ductile detailing and capacity-design pipeline, including
  generated demand/capacity values, anchorage, laps, confinement, joints and actual layout
  checks. Supplied component subchecks are not a complete member design.

**Exit:** each declared check has a controlled basis, strict domain, independent reference
calculations, negative/refusal cases and result provenance. A green UI test is not sufficient.

### M5 — building loads and complete combinations

The existing one-location Table 18 arithmetic is only a bounded slice. Add the project-level
load model and generation only after Gate 0 defines its scope:

- trace each self-weight, slab, wall, partition, imposed, roof, equipment, wind and seismic
  action to explicit geometry, material, project inputs and source assumptions;
- map loads through a verified load path to concurrent structural model cases, with units,
  directions, signs, tributary areas and distribution visible;
- implement every required ULS and serviceability combination for the selected standards,
  including applicable directional/orthogonal, torsion and vertical effects; reject incomplete
  categories rather than treating missing cases as zero;
- keep experimental manual combinations and arithmetic templates separate until their exact
  inputs and semantics are validated for the project pipeline.

**Exit:** independent hand assemblies reproduce load totals, centroids and combinations;
source actions and factors are complete for the declared scope; edits invalidate every
stale downstream result.

### M6 — versioned BuildingInput and validated 3D structural model

Create project-level data contracts before the building API is enabled. Model objects need
stable IDs, explicit units, geometry, connectivity, section/material assignments, supports,
levels, constraints/diaphragms and source references. Add strict save/open, versioning, migration,
integrity and validation. The schema must not be confused with the existing section workspace
or experimental frame files.

Develop the analysis model in controlled steps: geometry/topology checks, supported element
and connection assumptions, stiffness basis, restraints, solver settings, equilibrium and
result extraction. Extend beyond the fixed-base regular gross-elastic frame only when each new
feature (for example cracked stiffness, semi-rigid floors, offsets or second-order effects) has
its own basis and validation. Refuse unsupported irregularities and mechanisms.

**Exit:** independent simple structures and selected reference frames match hand solutions and
at least one separately implemented solver within declared tolerances; the full model's
supports, mass/stiffness, equilibrium and result mapping are tested. Agreement between solvers
with shared assumptions is mechanics evidence, not physical or code validation.

### M7 — lateral, seismic, modal and drift pipeline

Build on the validated model and the approved project basis. Add applicable mass take-down,
period and method eligibility, lateral load generation, modal/response-spectrum analysis,
modal combination, torsion, orthogonal and vertical effects, P–Delta/stability where required,
and code drift/serviceability checks as separate validated capabilities. The existing spectrum,
weight, arithmetic and rigid-floor experiments are not a connected seismic-analysis pipeline.

**Exit:** full input-to-demand traceability, applicability/refusal coverage, independent
modal/static/reference building comparisons, equilibrium and drift checks. No experimental
modal result may be silently promoted to design response.

### M8 — member stations, concurrent actions and design envelopes

Recover the required stations and signed local/global actions for every member and combination.
Keep the simultaneous six-component vector at each design location. Report controlling
combination/location and concurrent companion actions; never combine independent scalar
extrema into a fictitious force vector. Validate axes, signs, end-face conventions, torsion and
force transfer through joints.

**Exit:** station convergence and sign/face tests, hand-action fixtures, combination
reconstruction and independent solver comparisons all pass for every supported member type.

### M9 — member, joint, foundation and detailing design

Use only M8's validated concurrent actions. Complete the specifically approved member set,
including beam/column interaction and serviceability, slabs/walls/stairs if in scope, joints,
capacity design, anchorage/splices, reinforcement layout and constructible detailing. Complete
foundation checks from traceable support actions and explicit geotechnical inputs; do not
promote the axial-pad or transfer experiments into full foundation/connection design.

Only generate bar selections, schedules or BBS when the associated capacities, detailing,
clearances and code rules are validated. Unsupported demands or geometries must refuse rather
than output partial schedules that look complete.

**Exit:** complete demand-to-capacity trace for every required member and connection, with
boundary tests, independent references and explicit REVISE/FAIL states. No passing subset may
be labelled a complete building design.

### M10–M11 — independent building verification and deliverables

- **M10:** verify complete reference buildings independently from project input through loads,
  combinations, analysis, member actions and design. Use separate calculations/software,
  predeclared tolerances and negative controls. Preserve disagreements and failures; never tune
  the application to a single benchmark.
- **M11:** generate reports and drawings from the same immutable validated project/result
  revision. Include design basis, inputs, assumptions, load sources, combinations, solver and
  versions, provenance, failed checks, warnings, limitations and reviewer sign-off fields.
  Reopening/editing a project invalidates downstream approval state; hashes are not signatures.

**Exit:** independently reviewed benchmark packages reproduce from clean source and clearly
separate calculations from professional approval.

### M12 — optional BuildingInput assistant (not on the engineering critical path)

Keep AI strictly optional. If retained, it may help with bounded, quote-backed fact entry or
navigation only after explicit consent and human review. It must not choose code applicability,
generate/approve loads, alter model topology, invoke analysis, select reinforcement or approve
a result. Deterministic project validation and design must work offline without the assistant.
Live-model quality, privacy, cancellation and actual target-machine resource tests are separate
acceptance gates.

### M13–M15 — integrated desktop, release and complete verification

- **M13:** provide a project-first native workflow for geometry, loads, analysis, member review,
  revisions and reports. Show model/loads/results together with an explicit scope and status;
  unsupported features remain disabled/refused, not simulated. Add UI, accessibility, save/load,
  stale-result, cancellation and error-path coverage.
- **M14:** freeze the actual Windows application with its required runtime and licensing notices;
  run source/frozen parity, real worker/solver selftests, clean-machine installation, upgrade,
  uninstall and recovery checks. An onedir draft EXE alone is not an installer or customer
  acceptance.
- **M15:** execute the full no-skip suite, independent building benchmarks, controlled-source
  review, target-hardware tests, security/privacy and licensing review, user acceptance and
  licensed-engineer sign-off for the exact declared scope. Publish only the exact build whose
  source, tests and frozen results were reviewed.

`design_building()` must remain fail-closed until these gates are met for a specific supported
scope. Passing one milestone authorizes only the next reviewed increment, never the whole
remaining sequence.

## Mandatory rules for every phase

1. Write a short source/basis and acceptance plan before changing engineering logic.
2. Keep domain calculations behind `services/engine_service.py`; the UI and assistant cannot
   bypass strict schemas or call the solver directly.
3. Require explicit inputs, units, sign conventions, applicability and confirmations. Never
   infer a missing load, material, code value, restraint or design decision.
4. Snapshot actual-used provenance and hashes; preserve historical result formats and make
   migrations explicit. A hash detects changes but does not authenticate a calculation.
5. Add independent oracles, property/boundary/refusal tests and negative controls before UI
   integration. Do not treat same-code round trips or an external solver with shared assumptions
   as sole verification.
6. Run complete source quality and native Windows source/frozen gates; no dependency skips.
   Report local platform limitations and every unobserved acceptance item honestly.
7. Require independent licensed-engineer review and controlled-code applicability before any
   construction or compliance claim. Tests, AI output and published artifacts are not approval.

## Recommended next planning action

Create a reviewed Gate 0 decision/source matrix for the selected RC G+4 / 15 m envelope, then
resume the existing order at the incomplete M2–M4 component foundations. Do not start a new
whole-building solver or enable BuildingInput until the supported structural system, loads,
code basis and member design prerequisites are defined. No engineering calculations or code
routes were changed as part of writing this roadmap.
