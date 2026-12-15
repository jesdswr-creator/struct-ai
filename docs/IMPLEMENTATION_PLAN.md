# Implementation plan and decisions

## Current authorisation — 2026-11-27

The user requests the complete structural-design application, optional local Ollama
integration, and a suitable alternative solver if OpenSees proves insufficient.
The agreed milestone sequence and life-safety gates still apply.

Explicit decisions, recorded without inferring missing evidence:

- **M0b clean-machine execution:** `windows_acceptance=clean_full_test`. The user
  reports no Python/Qt/OpenSees/Ollama installed, five GUI diagnostic checks passing,
  and both documented selftests passing. This is **user-reported acceptance**, not
  independent review of OS details, JSON reports or screenshots. See the separate
  [acceptance record](evidence/m0b/user-reported-windows-acceptance-2026-11-27.json).
  Historical CI/download records retain their original evidence flags.
- **Code-data route:** `engineering_data_route=authorize_public_draft_data` permits
  numerical transcription from cited public sources for **draft implementation**.
  Every record remains unverified. Missing, ambiguous and amendment-dependent values
  block the affected calculation. This supersedes research-only permission, not the
  provenance/testing policy, and does not establish current-code compliance.
- **Product envelope (user-selected 2026-11-27):** reinforced-concrete G+4, maximum
  15 m. The structural-height measurement, treatment of basements/mezzanines, structural
  system, occupancy, geometry, site-specific actions, soil and materials remain explicit
  project inputs or open engineering decisions; no project defaults are implied.
- **Evidence basis (user-selected 2026-11-27):** cited public-source draft data. This
  does not alter `verified=false`, supply missing amendment evidence, authorize guessed
  loads, or establish code-compliant design.
- **Distribution:** `distribution_intent=internal_use`. Retain the OpenSees backend.
  PyNiteFEA 3.2.2 was installed separately for a limited synthetic comparison; it is not
  selected as an application backend, bundled, or accepted for building design.
- **Assistant:** optional local Qwen/Ollama, form-only fallback, no bundled weights,
  no app-initiated inference during deterministic analysis. The later explicit self-review/
  Ollama-or-Jan request authorises the scoped integration below, not a waiver of M12/full-building gates.

## Current continuation — M5 explicit load-effect combinations

The bounded M5 service applies nine unverified IS 456:2000 Table 18 draft factors to
explicitly supplied signed DEAD/IMPOSED effects and optional identified wind/earthquake
cases at one named response location. The native Loads & seismic form is input-only when
saved, resets confirmations on reopen, invalidates results on edits, and exports only a
validated current run to new files. These effects are externally established: no loads are
generated, no frame result is imported, and no full envelope, member design or building design
is provided. The current catalogue has 296 unverified records (288 numeric/eight null); the
historical 257-record comparison remains separate. `design_building()` still refuses. Full
M5, controlled source/amendment review, project applicability, engineering validation and
native GUI acceptance remain open. [Implementation and acceptance gates](LOAD_COMBINATIONS_PLAN.md).

## Previous continuation — supplied standards and bounded spectrum arithmetic

The user's scans are inventoried and selectively compared in the
[uploaded-standards review](UPLOADED_STANDARDS_REVIEW.md). A separate draft form evaluates
only two user-specified horizontal spectrum ordinates and raw Ah coefficients using 19
unverified records. It refuses exact printed breakpoints and does not apply a minimum shear,
select applicability, perform seismic/modal analysis or transfer loads. Several later
amendments, project adoption, SP 16 Chart 44 and independent engineering review remain open.
No complete building design is claimed.

## Earlier continuation — explicit modal mechanics, not dynamic design

The separate [bounded modal experiment](MODAL_FRAME_PLAN.md) accepts explicit floor masses,
polar mass moments, centres and per-level bending factors, solves all in-plane eigenmodes and
verifies kinematics, eigen-equilibrium and participation. The [seven-case PyNite/SciPy
comparison](evidence/modal-frame/README.md) covers repeated-mode subspaces and the maximum
software grid; its documented high-contrast reference-conditioning failure is not a pass.
The [Linux source](evidence/modal-frame/source-9c0587c.json) and [Windows source/frozen](evidence/modal-frame/windows-9c0587c.json)
gates each passed 2,797 tests and lint, with actual modal UI/worker and Windows EXE parity checks.
This modal primitive does not consume the later separate spectrum tool or provide earthquake
forces, modal combination, automatic code choices or building design. The
[official BIS access record](research/OFFICIAL_BIS_ACCESS.md) documents login
barriers and unresolved amendment metadata; controlled review and project adoption remain open.
The user's requested irregular and taller RC-building scope remains a goal, not a supported
input domain.

## Previous continuation — separate rigid-floor mechanics, not pipeline completion

A distinct [rigid-floor experiment](RIGID_DIAPHRAGM_EXPERIMENT.md) accepts an attached,
user-supplied force-arithmetic snapshot and one manually selected axis/sign/offset with explicit
beam/column bending-inertia factors. It uses a transformation-constraint floor model, checks its
response against independent assembled matrices, and integrates the isolated worker and native UI.
The [Linux source gate](evidence/rigid-frame/source-crosscheck.json) passed 2,750 tests; the
[Windows gate](evidence/rigid-frame/windows-ea8cf6a.json) passed 2,749 and compared the actual
source/frozen rigid result and report. It does not choose or validate seismic inputs, code
eccentricities, all project cases, or a member-design workflow. Legacy gross/no-diaphragm
multi-case sources cannot be mixed with this separate revision. `design_building()` remains
fail-closed; dynamic and irregular buildings, all project combinations and physical design
sections remain open engineering gates. EQ26 is only an optional historical sanity check; its
Table 27/12 discrepancy is not a code-compliance gate or a target for tuning code-based results.

## Previous continuation — bounded draft weight and directional factor tools

The [native seismic-weight/factor increment](SEISMIC_WEIGHT_COMBINATION_PLAN.md) calculates
from explicitly allocated inputs and provides 13/25/73-row directional subsets with separate
unverified source provenance. It does not generate seismic cases, establish project-complete
combinations or design members. At this checkpoint the 267-record catalogue included ten
unverified records not covered by the historical 257-record review; it has since expanded.
`design_building()` still refuses;
controlled code, proper diaphragm/effective stiffness, applicability, mass/modes, torsion,
vertical action, drift, complete combinations and member/foundation design remain open.
The prior `2a90b63` Windows source/frozen run succeeded but predates this increment. The later
[`a60fc19` gate](evidence/multicase-frame/windows-a60fc19.json) passed 2,698 Windows tests,
maximum-bound UI/worker and source/frozen draft output checks, without implying engineering or
clean-machine acceptance.

## Previous continuation — explicit one-way surface pattern in the frame

The [surface-frame plan](SURFACE_FRAME_PATTERN_PLAN.md) adds a mutually exclusive native mode
that attaches a checked static take-down snapshot and solves one selected unfactored component
on distinct beam segments. Matching grids, zero original loads and fresh confirmation are
mandatory. The [workflow and omissions](SURFACE_FRAME_PATTERN.md) and [independent synthetic
comparison](evidence/surface-frame/README.md) are explicit. The [Windows build](evidence/surface-frame/windows-c79d6ba.json)
passed 2,592 tests and source/frozen checks; the [Linux source gate](evidence/surface-frame/source-c79d6ba.json)
also passed 2,592 tests and source smokes. The first Windows candidate's layout failure is
[retained](evidence/surface-frame/windows-2210932-failed.json).
This is not a building design.

## Previous continuation — explicit one-way surface-load statics

The [one-way take-down](SURFACE_LOAD_TAKEDOWN.md) is a separate native form for explicit
uniform pressures on a fully loaded regular grid, with user-chosen simply supported panel span.
It reports separate dead/imposed receiving-beam lines for each level and checks force/first
moments. In the historical `69724f7` build it did not apply them to the frame: edge/interior
and per-level patterns were not representable by the uniform inputs. It is neither a slab design nor a code
load catalogue, combination, seismic mass or building design. Editing invalidates the result;
new-only evidence reopens as unconfirmed inputs. The [original scope and gates](SURFACE_LOAD_TAKEDOWN_PLAN.md)
remain binding. Source `69724f7` passed 2,516 tests and serial offscreen application smokes,
subject to the graphics-bridge limits in its [source evidence](evidence/surface-load/source-69724f7.json).
Its separate [Windows gate](evidence/surface-load/windows-69724f7.json) passed 2,516 tests and
actual source/frozen surface comparisons. `design_building()` still refuses and code/engineering
acceptance remains open.

## Previous continuation — manual combination and prescribed lateral mechanics

The [manual-combination plan](FRAME_MANUAL_COMBINATION_PLAN.md) adds one user-factored
concurrent third solution, independently solved and checked against its two source cases.
The separate [prescribed-lateral plan](PRESCRIBED_LATERAL_PLAN.md) distributes a manual total
force, selected exponent, storey weights and manual offset to the frame's joints, reporting
static response and unamplified relative translations. Both are available in the native
experimental frame panel and are mutually exclusive. Neither generates code load combinations
or seismic actions, checks code drift or designs any member. Failure/cancellation and malformed
or inconsistent evidence refuse. A [separate PyNite comparison](evidence/prescribed-lateral/README.md)
checks synthetic combinations and nonzero-offset X/Y responses on shared linear elastic assumptions.

At source `89aad54`, the full Linux gate exited 0 with 2,453 tests and Ruff/format passing;
the serial source smoke chain also exited 0. [Source record](evidence/prescribed-lateral/source-89aad54.json).
The separate [Windows gate](evidence/prescribed-lateral/windows-89aad54.json) passed 2,453 tests
and actual source/frozen comparisons including manual combination and prescribed lateral
response. Its historical unsigned [EXE + runtime bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/48015711754/artifacts/16148319838)
predates the current surface calculator; the earlier `c27dcec` bundle predates these modes. The pre-offset focused
run that printed 85 passes exited 1 during MPI finalization, so it failed; a later 101-test
focused run exited 0. [Native runtime observation](NATIVE_RUNTIME_OBSERVATIONS.md).
`design_building()` still refuses; full M5/M7, load generation, verified standards and
complete member/building design remain open. The [next seismic/load research note](research/SEISMIC_PIPELINE_RESEARCH.md)
records amendment, method-applicability and independent-example leads without adopting code
values or treating the current no-diaphragm, gross-stiffness solver as seismic analysis.
A [separate EQ26 sensitivity study](research/EQ26_TABLE27_DIAGNOSTIC.md) gives a possible
chart-selection/rounding explanation but neither proves it nor removes the failed checks.

## Previous continuation — source review and experimental regular frame

The earlier 257 records have a separate historical transcription comparison; seven null routes
still refuse and no record is marked verified. The [review](CODE_RECORD_REVIEW.md) documents
source ambiguity and current-amendment limits. The [pre-implementation frame plan](GRID_FRAME_PLAN.md)
bounds a native, isolated 3D elastic-grid mechanics experiment. The later
[two-case plan](FRAME_TWO_CASE_PLAN.md) adds an optional comparison of two explicit load
patterns, not a design combination. The [feature guide](GRID_FRAME_EXPERIMENT.md) states
axes, inputs, numerical checks and omissions. [Windows checkpoint 2749f75](evidence/grid-frame/windows-2749f75.json)
passed source/frozen comparisons for the earlier single-case feature. It is not a validated BuildingInput, loading pipeline,
seismic analysis or building design; `design_building()` remains fail-closed.

A later [ordinary-beam shear scope guard](M2_BEAM_CHECKS.md) requires explicit manual member
and action classifications and retains old unclassified histories without making them
current checks. The guard postdates the Windows station artifact; its
[cb78a62 checkpoint](evidence/shear-scope/windows-cb78a62.json) predates the later
label-readability correction. The [1a0e49b Windows checkpoint](evidence/shear-scope/windows-1a0e49b.json)
includes that correction and passed its source/frozen gates and 2,313-test Windows suite.
Both checkpoints predate the two-case increment. Corrected source `c27dcec` passed
2,366 tests on Linux and Windows and the [Windows source/frozen comparison](evidence/frame-two-case/windows-c27dcec.json).
An independent, separately installed [PyNiteFEA comparison](evidence/frame-two-case/README.md)
covers six synthetic case solves; agreement on common idealisations is not controlled-code
verification or complete building design.

## Previous continuation — PDF-first intake, not building generation

The user's UI-first request is advanced by a native **Project** intake: a bounded local PDF
preview/text layer, explicitly consented local vision observations, human-entered facts and
hash-bound new-file draft save/open/reattach. Observations cannot fill engineering facts,
choose a method or run a calculation. An optional fixed Qwen3-VL candidate is downloadable
only after default-No confirmation; weights/Ollama are not bundled. The unimplemented building
button remains disabled and `design_building()` still refuses. At that checkpoint all 257 records were unverified.
[Usage, privacy, bounds and open gates](PDF_INTAKE.md).

The synthetic fixture suite checks process and native UI behavior, but is not live-model,
real-drawing, structural, professional or target-machine acceptance. Source/frozen parity passed
on Linux/offscreen and the Windows CI runner for `9f17713`; see the [actual evidence and draft
bundle](evidence/pdf-intake/README.md). Complete building modeling, loads, seismic,
member/foundation design, independent verification and construction exports remain unimplemented;
PDF intake does not close those gates.

## Previous continuation — necessary facts, guided inputs and bounded axial pad

The user asks to continue unfinished engineering without a complicated UI or unnecessary
intermediate-value questions. [Plan before implementation](SIMPLE_FOOTING_PLAN.md) bounds a
uniform axial square pad and progressive forms, not a complete foundation/building designer.
Eleven tools retain the nine-page layout. The pad's four groups require 21 explicit external
facts/choices/confirmations; weights, width, depths, stresses and bottom-bar candidates are
calculated. No project value, geotechnical basis or load factor is inferred.

Independent kernel, all UI/worker/history/refusal flows, source/frozen parity and actual captures
pass. Source **8219032** is published after **1,722 tests on each source/native gate**, 40 command,
44 desktop/150-file and 13 assistant/14-file paths. [Usage](SQUARE_FOOTING.md) ·
[Source basis](research/SQUARE_FOOTING_DRAFT_BASIS.md) · [Exact evidence/download](evidence/simple-footing/README.md).
The one-job/one-EXE-artifact workflow is unchanged. All 253 records remain unverified.

Column-force transfer/dowels, settlement, full foundation/M2/M3/M4, the building sequence and
clean-machine/live-model/installer/licensed-engineer acceptance still remain unfinished.

## Previous continuation — EXE-only Actions and beam 7.6

[Bounded plan](BEAM_CONFINEMENT_PLAN.md): one Windows build job and one EXE/runtime artifact,
with essential full-suite/frozen parity gates retained. Added mandatory supplied beam confinement
inputs/checks to the existing UI, not a command-only tool. Both area branches, special length,
amended spacing and h bound retain independent shear/6.3 checks. Historical files stay readable
without inferred new geometry. **1,643 source and Windows tests pass**; the single EXE/runtime
artifact is published at **13da13e / run 47037792198**, after actual source/frozen comparisons.
[Current evidence and download identity](evidence/beam-confinement/README.md).

This does not complete full M4, column shear/joint ties/anchorage/layout design, the building
sequence, or clean-machine/live-model/installer acceptance.

## Previous request — “ok do balance to complete”: M4 component increment

The [pre-implementation plan](M4_STAGE_PLAN.md) bounds three supplied component services and
native forms: ductile beam, rectangular-column transverse, and external joint strength/shear.
[Source basis](research/M4_DRAFT_DESIGN_BASIS.md) records base IS13920 plus Amendments 1/2,
rejected shortcuts, missing geometry/current-edition routes and base IS456 tie compatibility.

Kernels passed **1,481 tests** and source/native push workflows at **9ee402f**. The ten-tool UI
integration adds blank forms, synthetic opt-in samples, real workers/cancel, exact exports,
historical workspace support and explicit strict comparator presentation. New AI restrictions
keep confirmations, capacities, effective geometry/basis selections manual-only. The current
source/native gates are recorded in [M4 evidence](evidence/m4/README.md).

This **does not close M4**, full M2/M3 or the building sequence. Complete capacity/action,
anchorage/lap/joint-tie/layout workflows still need engineering implementation and verification.
The global catalogue grows to **237 = 230 numeric + seven missing**, all unverified; historical
EQ26 files/check failures remain unchanged. No current-code, full-building or clean-machine
acceptance is inferred. Publication is a separate gated action, not automatic on push.

## Previous request — complete the balance and compare the supplied EQ26 PDF

The user requested that the legible EQ26 example's workflow and **same values** be checked in
the current system, then said “continue and finish”. [Scoped plan](EQ26_REFERENCE_PLAN.md).
The reference is historical (IS 1893:2002 / IS 13920:1993) and ~30.5 m high: neither the proposed
15 m scope nor the intended 2016/current-code gates have been silently broadened.

Completed source work: explicit alternating mixed-diameter symmetric cages; original uniform
numerical/hash compatibility; v1-history/v2-workspace support; 128 native reference inputs;
a separate native comparison viewer; **228 calculated section comparisons and two zero-moment
refusals** with independent hand/root checks. No code coefficient was changed or added to force
agreement. [Full findings and workflow status](EQ26_REFERENCE_COMPARISON.md).

**Critical unresolved reference result:** Table 27 / combination 12 fails both tested mixed-bar
interpretations, including the conservative method. The PDF's exact bar placement and sway-frame
assumptions are not established by these section tests. This is not full M3/member acceptance,
a validated full-building reproduction or permission to continue a construction design.

The mixed-cage checkpoint passed 1,062 local tests and source/native Actions at **43e40e2**.
The integrated source passes **1,309 tests locally and on Windows/Ubuntu CI**. The actual frozen
solver, 20-command, 21-desktop/78-file and nine-assistant/eight-file comparisons pass; manual
**46638464857** published source **98702ee** with EQ26/mixed cages after repeating all gates.
[Exact EQ26 verification/publication record](evidence/eq26/README.md).
Earlier source/native results and downloads remain historical, not acceptance of a later binary.
The remaining M2/M3/M4–M15 sequence below is still unfinished. Completing this bounded reference
increment does not mean the requested complete designer is finished.

## Previous engineering increment — supplied short-column sections

The latest request is to finish the engineering and independently review it using tools and
public Internet Archive codes; later user samples supplement, not replace, that verification.
[Pre-implementation M3 plan](COLUMN_STAGE_PLAN.md) · [Calculation/source basis](research/M3_DRAFT_DESIGN_BASIS.md).

The seventh native form now supplies short rectangular symmetric-cage P–M/biaxial assessment,
not automatic cage design or a complete member. A first coarse raw-curve check was disproved
by independent denser hand-formula sweeps. The two counterexamples are retained; direct mode
fails them. The separate **manually selected conservative-domain** route intersects inward
half-planes (never an inflated hull) and cannot exceed the actual-Pu raw axial root. It retains
raw warnings and reductions. This is software conservatism, not an IS-code factor or universal
proof of raw-locus convexity; full M3 acceptance is still open.

The local full-source checkpoint passed **964 tests / 194.21 s, zero skips**, Ruff/139-file
formatting, dependency and patch checks. Separate source evidence covers 20 section-command
paths, 17 desktop flows/61 files, nine assistant protocol flows/eight semantic files and the
actual solver diagnostic; 72 real column captures cover both themes and logical scaling.
An additional installed-console regression exercises pass, failed direct mode, current-code
refusal and existing-file protection, rather than only importing the CLI function.
Windows and Ubuntu each pass all 964 tests at **ad347ae**. The actual native Windows frozen
solver, 20-command, 17-desktop/61-file and nine-assistant/eight-file gates also pass, including
72 Windows-source column captures. Binary publication remains an explicit separate step, not
a consequence of push/PR success. The separately authorised manual **46595420539** run has
now published **099ef0e**, repeating all 964 tests, native frozen comparisons and captures
before both uploads. [Exact verification/publication record](evidence/columns/README.md).

The code catalogue is now **181 unverified records** (177 numeric/four null), including 22 new
column records. Public parsed sources do not establish controlled/current-amendment or
scan-image review. The four previously missing routes remain blocked. The **older published aa389c4**
EXE predates this implementation; neither a source test nor that binary proves a new frozen run.

Next engineering gates remain full M2/M3 limitations, sourced M4 ductile detailing and the
bounded building/load/3D/seismic sequence below. No BuildingInput or whole-building output is
unblocked by passing these section subchecks. A short plan, independent references, green
source/frozen tests and an honest report remain mandatory before advancing.

## Historical explicit self-review and local-AI request

Latest request: “u review urself and complete the app with ollama integration or jan ai integration”.
Ollama was selected; Jan was not implemented. [Pre-implementation plan](LOCAL_ASSISTANT_PLAN.md).
The service-only adapter and native controls now exist, with 818 local passing tests, eight real
protocol-fixture GUI/process cases, 32 assistant captures and refreshed nine-page captures.
Self-review corrected socket cleanup, evidence-unit ambiguity, initial download progress,
review-consent reset, choice text height and clipped narrow-drawer content. Model explanations
are reference selection only; all numbers/prose are service-rendered, with every failed check retained.

No engineering kernels/constants changed. This is **not** a complete structural designer or
full M12 acceptance: BuildingInput and the live 30-prompt gate are not implemented/accepted.
Windows/Ubuntu source and actual native frozen gates now pass all 818 tests and the assistant/
section/desktop comparisons. The Ollama-enabled **aa389c4** bundle was published in run
**46432249930**. Target-machine/live-model acceptance remains separate and open; see the
[milestone report](../MILESTONE_REPORT.md) and [assistant evidence](evidence/assistant/README.md).

## Previous delivery: UI-first integration explicitly requested after M2

The user rejected CMD-only delivery: “why cmd alone, i need all things inside the ui.
make it a complete structural designer”. This changes the immediate priority to **real
native UI access for every implemented section service**, without waiving numerical,
provenance, milestone or human-acceptance gates. [File-level desktop plan](DESKTOP_SECTION_PLAN.md).

The new desktop has all six native forms, actual Run/Cancel workers, returned checks/
quantities/JSON/trace, safe section-workspace save/load and exports. All nine pages exist;
unimplemented building model, loads/seismic, column and assistant capabilities are
explicitly blocked, not simulated. The local gate passes **628 tests**, including real
Qt dialogs and all ten SAMPLE calculations. Windows and Ubuntu each pass all 628 tests.
The actual fourteen-path frozen desktop selftest and 51-file source/frozen comparison
passed before the authorised `923f57b` native-desktop bundle was uploaded.
[Current delivery status and evidence](../MILESTONE_REPORT.md).

This is a partial M13/UI integration increment, not completion of M2/M3–M15 or the user's
full-building/Ollama request. No new code constants, engineering clauses or solver are
introduced. Native Windows source/frozen verification is green; new-bundle human
acceptance remains separate and open. Historical M1/M2 plans below retain their original scope.

## M1 — implemented draft increment; original plan below

M1 implementation `6663735` passed **342 full tests on Windows and Linux**, Ruff and the
existing native Windows packaging regression. [Evidence](evidence/m1/README.md).
The standalone draft service/CLI is implemented, not a building result or current-code
verification. The scoped M2 increment now also passes full CI and its section-enabled
Windows bundle is published; [evidence](evidence/m2/README.md). This is not full M2
acceptance or authorisation to bypass remaining engineering gates.

The announced plan was to deliver a **standalone draft beam-section service and
independent tests**, not a building result. All clients use `services/engine_service.py`.

1. Adopt only explicitly cited public-source primitives, with unverified provenance.
   Record the outstanding current-amendment review as missing, not a guessed value.
2. Strict, explicit inputs for factored signed bending, geometry, material/curve basis,
   flange participation and reinforcement policy. Reject unsupported axial action,
   material domains and missing assumptions; no default building or site values.
3. Singly/doubly reinforced rectangular and T/L section response and inverse sizing.
   Compression steel uses its actual compatible strain and displaced-concrete
   correction. No automatic section resizing or neutral-axis clamping.
4. Use a continuous parabolic-rectangular concrete curve for response, with a clearly
   identified public teaching precision convention. Derive and report the separate
   Annex G rectangular approximation coefficients (approximately 0.138 / 0.133),
   rather than silently mixing rounded equivalent-block and integrated-curve models.
5. Explicit effective-width rules/caps and flange-in-tension treatment. Longitudinal
   maximum steel uses **overall D**, not effective d. This is not ductile detailing.
6. CheckResult objects, actual-use constant snapshot/warning, deterministic result
   hashes, machine-readable output and a readable trace report. Whole-building and
   current-amended-code compliance requests remain blocked.
7. Independent hand arithmetic/quadrature, both steel grades, double reinforcement,
   flange transition/bending sign/unit/missing-data tests and Hypothesis monotonicity.
   Inverse/forward flexure-controlled round trips must be within 0.1%; minimum-steel
   governed cases are identified, not forced to reproduce an undersized demand.
8. Run pytest/Ruff after coherent increments. Record results/limitations and report
   M1 before M2. No new GUI is implied; actual UI integration remains a later gate.

The detailed source/basis note must distinguish equations actually implemented from
research leads and approximations not adopted. No standard prose, SP16 charts, PDFs,
model weights or large generated artifacts are to be bundled.

## M2 scoped implementation and EXE request — 2026-11-27

The user requested the balance of work, verification and an EXE inside GitHub Actions.
The [M2 draft source/basis plan](research/M2_DRAFT_DESIGN_BASIS.md) was announced before
implementation. Scoped checks and file commands are implemented at `c60b6e9`, with
**526 full tests passing on each of Windows and Ubuntu 24.04**, Ruff/format/pip gates,
and actual frozen diagnostic plus **15 section-command paths** passing. The local
restricted sandbox passed 510 headless cases; full CI included the 16 Qt-dependent ones.
The [authorised manual run](https://github.com/jesdswr-creator/struct-ai/actions/runs/46004913427)
also passed and uploaded the [section-enabled EXE](WINDOWS_DRAFT_BUNDLE.md).

This is not full M2 acceptance: fire cover, maximum crack spacing and chart-derived
deflection checks remain blocked. M3 is not advanced. Publication remains an unsigned,
seven-day, non-commercial onedir test artifact, not an installer. New-bundle clean-machine
acceptance and human source/engineering review remain separate requirements.

## Remaining sequence — capabilities and acceptance are separate

Complete M2 blocked cover/spacing/deflection routes and M3 member/raw-locus acceptance →
M4 sourced ductile detailing → M5 loads/combinations → M6 validated 3D frame →
M7 seismic/modal/drift → M8 station envelopes/sign/face checks → M9 bars/detailing/BBS →
M10 independent building verification → M11 reports/drawings → full M12 bounded BuildingInput
assistant/live-prompt acceptance → full M13 building desktop → M14 installer/frozen engineering
selftest → M15 complete verification. Scoped section, assistant and desktop increments above
are implemented without declaring the remaining full milestone gates passed.
Each milestone requires a short plan, green tests and an honest report before advancing.
The expanded dependencies and exit criteria are in the [full-building design roadmap](FULL_BUILDING_DESIGN_ROADMAP.md);
that plan does not enable `design_building()` or claim engineering acceptance.

## Unresolved building assumptions

The user-selected product envelope is reinforced-concrete G+4, maximum 15 m. Structural-height
convention, basement/mezzanine treatment, geometry and supported structural systems, occupancy,
site/soil/seismic factors, infill treatment, materials/exposure/cover, aggregate size, fire
resistance, wind selection and controlled amendment sets are not silently selected. M1 section
examples are opt-in **SAMPLE**, not project defaults.

Windows 11 x64 remains the proposed target; the user's unspecified Windows OS does
not certify that version, Windows 10 or ARM64. Windows builds use CPython 3.12.10 /
OpenSeesPy 3.7.1.2. Determinism is for pinned input/data/engine environments; numerical
cross-platform comparisons need separately documented tolerances.

## Historical approved M0/M0b plan

M0: units, structured errors, immutable checks, fail-closed registry, actual-use audit,
sole service boundary, independent synthetic tests, no code values. M0b: actual
OpenSees two-node cantilever, independent analytical checks, PySide6 Essentials with
isolated process/QThread, pinned Windows packaging, frozen tests and honest acceptance
checklist. Those implementation/CI results and the later user report remain separate
items of evidence; no earlier record is rewritten as a test it did not perform.
