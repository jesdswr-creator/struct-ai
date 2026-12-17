# Known limitations — draft sections, components and axial square pad

## Not a complete structural design application

- **PDF-first intake is not engineering design.** It previews one bounded page, extracts any
  text layer and collects human notes. Optional local vision produces untrusted observations
  after explicit consent; no OCR, geometry extraction, field auto-fill, calculation, approval or
  building generation is provided. Saved drafts contain human notes and a PDF hash/page count,
  not the PDF/path/image/text/observations. Hashes are not signatures; process/size limits are
  not a security sandbox. No real project PDF or live vision model has been tested here.
  [Workflow, privacy and evidence boundaries](PDF_INTAKE.md).
- **Experimental one-way surface take-down:** only explicitly chosen simply supported
  panels, a fully loaded regular plan, one uniform dead and imposed pressure per level, and
  separate unfactored receiving-beam lines. No slab behaviour is inferred or designed. Beam/
  column weights, wall loads, openings, cantilevers, two-way/continuous effects and code
  loads/combinations are not calculated. The standalone take-down applies nothing to the frame;
  its original uniform inputs cannot represent edge/interior or per-level variation. A separate
  [explicit snapshot mode](SURFACE_FRAME_PATTERN.md) can solve one unfactored component with
  zero other frame loads and matching grids; it is not seismic weight or building design.
  [Take-down inputs and limits](SURFACE_LOAD_TAKEDOWN.md).
- **Experimental regular 3D frame:** explicit static loads on the same uniform fixed-base
  grid with gross elastic prismatic members. The optional two-case component extrema can
  control at different cases and locations; they are not a concurrent force vector or a
  code/design envelope. One manual combination independently solves the user-factored patterns.
  A separate prescribed lateral-force pattern uses a user-entered force, offset, exponent and
  weights; its chosen nodal distribution is not a rigid diaphragm or code accidental torsion,
  and its unamplified relative translations are not code drift checks. A surface snapshot can
  instead supply one unfactored component, with all other loads zero; those individual frame
  modes cannot be combined in one solve. A separate multi-case workspace can superpose compatible
  saved single cases using user-entered factors. Its per-combination relative joint translations
  and independently governing scalar extrema are unamplified elastic differences, **not code
  drift checks**, diaphragm responses, amplified deflections or pass/fail determinations. It does
  not establish case independence, loading, factor applicability or completeness. No automatic
  self-weight, code combination set, code seismic forces, code checks, P-delta, member design
  or building design. The original multi-case workspace has no diaphragm; it refuses the new
  separate rigid-floor result rather than mixing different stiffness or constraint models. An explicitly
  confirmed selected-cut copy can populate only the actions in a blank scoped section form; it
  does not run or approve that subcheck. This is not a validated project model.
  [Scope and axes](GRID_FRAME_EXPERIMENT.md) · [Multi-case limits](SEISMIC_COMBINATION_INCREMENT.md).
- **Draft seismic weights and factors:** a separate form adds user-allocated dead, equipment,
  partition and imposed loads using unverified public-source floor fractions; it cannot verify
  allocation, special loads or completeness. Optional 13/25/73-row directional factor templates
  cover one independently supplied source scenario only and do not establish required project
  combinations. [Scope and source uncertainty](SEISMIC_WEIGHT_COMBINATION_PLAN.md).
  **Horizontal force arithmetic** evaluates user-supplied coefficients, weights and elevations;
  it neither establishes method applicability nor directly applies forces to the frame. An
  explicitly attached snapshot can supply **one** selected case to a separate rigid-floor
  mechanics experiment using user-entered inertia factors and offset. It does not establish
  code torsion or other scenarios and cannot be combined with the old frame sources.
  [Rigid-floor assumptions and limits](RIGID_DIAPHRAGM_EXPERIMENT.md). None of these is a
  seismic analysis, design-method approval or complete member/building design.
- **M5 draft load-effect combinations:** the native Loads & seismic page accepts externally
  established signed DEAD/IMPOSED effects and optional explicit single lateral cases at one
  named location, then applies nine unverified Table 18 draft factors. Input persistence is
  input-only, hash-bound and requires confirmation again after reopen; results and reports are
  new-file-only. No loads are generated or sent to the frame, and no complete envelope,
  member/building design or code-compliance approval is provided. The native Qt test has not
  run in this Linux image because `libGL.so.1` is absent; GUI acceptance remains open.
  [Scope and evidence](LOAD_COMBINATIONS_PLAN.md).
- **Draft horizontal-spectrum ordinates:** a separate form computes only two 5%-damped
  Sa/g ordinates and raw Ah coefficients from explicitly selected method, soil, zone, factors
  and periods. Its 19 added records are unverified, exact printed branch equalities refuse,
  and it does not select applicability, apply minimum shear, analyse modes or generate loads.
  [Source review and omissions](UPLOADED_STANDARDS_REVIEW.md).
- **Explicit rigid-floor eigenmodes:** a separate small regular grid accepts per-floor mass,
  polar mass moment, mass centre and beam/column bending factors. Its periods, mathematical
  shapes and mass participation are not response-spectrum results, forces, code drift checks,
  signed static cases or member/building design. It does not model irregular geometry, walls,
  flexible floors, vertical mass or foundation behaviour. This modal tool does not consume
  the separate draft spectrum or infer mass take-down, damping, torsion scenario, modal
  combination or seismic force. Extreme mass
  contrasts exposed conditioning sensitivity in a separate reference calculation; broader
  numerical validation remains open. [Workflow, comparison and limits](MODAL_FRAME_PLAN.md).
- **Controlled-code access:** official links checked did not provide all required standards
  and amendments without login, and IS 875 Part 2 amendment listings conflict. The user later
  supplied scans for a partial review; IS 456 Amendments 3–6, IS 875 Part 3 Amendment 2,
  IS 16700 Amendment 1 and SP 16 Chart 44 remain missing. No code record has been upgraded
  to verified. Project edition/adoption and professional review remain open.
  [Access record](research/OFFICIAL_BIS_ACCESS.md) · [Uploaded review](UPLOADED_STANDARDS_REVIEW.md).
- **Native solver runtime:** in the Linux test environment the pinned OpenSees library
  opened a TCP listener, and an HTTP probe provoked a native MPI shutdown abort in a
  disposable reproduction. The exact cause of earlier intermittent test aborts is not proven;
  Windows behavior is not established. [Details and limitations](NATIVE_RUNTIME_OBSERVATIONS.md).
- M1 provides **unverified beam-section flexure only**, through native desktop forms
  and the service/CLI. Its integrated teaching curve is not the Annex G equivalent
  block; the latter is a separate comparison. [Exact basis and limitations](research/M1_DRAFT_DESIGN_BASIS.md).
- M2 adds **scoped** shear/torsion, straight Ld, base cover/minimum clear spacing and
  externally supplied service-deflection limit checks. Fresh shear/torsion requires a
  caller-declared frame beam and non-earthquake actions; slab/strip, shear-wall coupling-beam,
  earthquake and unknown scope are refused. These declarations are not independently verified,
  and a gravity-only case may still require seismic/system detailing. Old unclassified shear
  histories are read-only until manually classified and rerun. Fire, maximum crack spacing and
  deflection-chart requests fail closed. This is **not full-member design or full M2
  acceptance**. [Details](M2_BEAM_CHECKS.md).
- M3 adds **supplied short rectangular symmetric-cage section assessment** with same-Pu
  capacities, load-contour/minimum-eccentricity/longitudinal checks and raw/inner P–M plots.
  Independent sweeps found raw nonconvexity missed by an early display grid; direct mode fails
  the fixed counterexamples. A manually selected inward-domain restriction can only reduce
  the actual-Pu raw root, not repair the material law or establish universal raw-locus convexity.
  No ties, shear, full cover/clear-spacing, laps, anchorage, confinement, effective-length
  determination or frame stability/second-order/ductile approval. **Not full M3 or member design.**
  [Source basis and independent tests](research/M3_DRAFT_DESIGN_BASIS.md).
- M4 adds **supplied component subchecks**: ductile beams including external-geometry 7.6
  confinement, rectangular-column transverse
  reinforcement, and four-direction SCWB/joint shear. **Not complete M4 or member design.**
  Nominal capacities/actions, external h/effective joint areas, test evidence and layout
  declarations are not independently established. Full anchorage/splice/joint ties, generated
  capacity/shear and real drawing checks are absent. The lone-hoop outer-core/h identity and
  the no-cross-tie outer-dimension refusal may not match the apparent bar-centre measurements
  in amended Figure 10 and need independent interpretation; they may reject some layouts.
  Current-code/automatic h/width routes refuse. [Exact source/limits](research/M4_DRAFT_DESIGN_BASIS.md).
- The new **axial square-pad** tool calculates width and bottom-bar candidates from external
  service/factored reactions, soil-report capacity/basis and physical choices. Only uniform
  square normal-weight RC, centred column, level dry unsurcharged site, one original-soil/
  backfill weight, concentric compression and 300–1000 mm thickness. No pedestal, moments,
  lateral/uplift loads, groundwater or interacting footings. Failed overall checks publish
  no layout. The pad operation does not perform column bearing/force transfer, dowels,
  settlement, full durability/serviceability, seismic foundation or construction/BBS design.
  Not full foundation design; generic `design_footing()` still refuses. [Exact scope](SQUARE_FOOTING.md).
- A separate **straight continued-bar axial transfer** check covers both concrete bearing faces,
  interface steel/count and full-stress straight Ld for a centred square pad and supplied bars.
  It refuses a pad smaller than the column footprint and credits no area enhancement. It does
  not verify drawing/placement, separate dowels, laps, bends, seismic connection, settlement,
  pad strength or complete foundation/connection design. [Exact scope](FOOTING_TRANSFER.md).
- No BuildingInput, RC building model, seismic analysis, member-line design or independent
  building verification exists. `design_building()` rejects every request.
- Therefore no specific regularity, soft/weak-storey, cantilever or other v1 scope
  screening is claimed. Unsupported and otherwise-supported buildings are all refused.
- The full catalogue has **296 unverified records: 288 numeric and eight null**. IS 456 has
  216 (211 numeric/five missing), IS 13920 52 (49 numeric/three missing), IS 1893 28 numeric
  draft values and IS 875 remains empty. The prior 257-record historical comparison is unchanged
  and does not cover later seismic-weight/factor, spectrum or M5 Table 18 draft entries.
  Selected scans are not controlled/current-code verification. [Historical review](CODE_RECORD_REVIEW.md) ·
  [Uploaded source basis](UPLOADED_STANDARDS_REVIEW.md). Current-amended-code compliance,
  full M2/M3/M4 and subsequent engineering stages remain gated. Archive fingerprints are
  preserved; the expanded global inventory legitimately changes new old-tool run hashes.
- No slab/staircase/complete-foundation design, general member bar selection, drawings,
  BBS schedules, DOCX/DXF/spreadsheet output or **BuildingInput** project save/load. Explicit stubs raise
  NotImplementedError. A separate versioned **section-workspace** format saves editable
  drafts and integrity-checked historical runs; reopening requires rerun, not approval.
- Optional **Ollama section assistance is implemented**: explicit local metadata/model/download
  controls, quote-backed reviewable field extraction and service-rendered references to current
  results. No Jan, BuildingInput assistant, engineering tool execution, free-form design advice,
  training, weights or fine-tuning. [Exact scope](LOCAL_ASSISTANT_USER_GUIDE.md).
- **No live model has been run/accepted here.** Protocol/GUI/process tests use prescribed local
  HTTP replies. A 30-prompt in-app test is now available for an explicitly selected local
  model, but the live-model and 4 GB model/RAM acceptance gates remain open here. An official runtime
  download attempt failed after its redirect (curl exit 35); nothing was installed. An installed
  recent Ollama and compatible local Q4 model are external requirements for optional assistance.
- Numeric suggestions require literal user evidence and exact units, but can still be mapped to
  the wrong field. Only scalar bounds are checked before application; complete form/relational
  validity requires the normal deterministic Run. Every selected row requires human review.
- App-initiated assistant, PDF intake, section, experimental frame and solver-diagnostic tasks are mutually exclusive
  within the desktop, including separate diagnostic windows.
  Ordinary generation uses keep_alive=0; the fixed suite keeps a model warm for five minutes
  and explicitly releases it afterward. Cancellation attempts release, but an external
  Ollama server/other client is not under full app control; release failures remain explicit.
  Prompts/replies are not automatically persisted by struct_ai; Ollama/OS policies are separate.
- The current native desktop has eight sidebar pages and **twelve** component/pad/transfer
  calculations in one calculation-first selector. Applicable form groups are visible by default;
  guided Back/Next steps are optional. There is no global startup acknowledgement, but all
  operation-specific scope and unverified-code fields still require explicit user choices.
  Results summarize service-returned component checks; they are not a full M13 building workflow.
  No plan editor, modal/seismic charts or building result browsing exists. Unavailable pages say
  so directly rather than showing fake results.

## EQ26 reference exercise is not full-building validation

- Mixed cages are restricted to the explicit **symmetric alternating pattern**, with odd counts
  on both faces. General arbitrary/asymmetric bar placement and automatic cage sizing remain
  unsupported. Per-bar area/position is retained; the smallest diameter controls its subcheck.
- The supplied six-storey example uses **IS 1893:2002 / IS 13920:1993** and is ~30.5 m high.
  It does not waive the proposed 15 m scope or supply controlled 2016/amendment code data.
  EQ26 is an informal, secondary historical sanity check only; project-adopted IS codes and
  amendments govern. Its mismatch below is an example-reproduction issue, not a code-compliance
  gate or target for tuning calculations.
- **228 actual section results and two zero-moment refusals** are compared, not a reproduced
  3D building analysis. **128 supported reference inputs** are opt-in in the native UI.
- The PDF does not uniquely label the 8×25 mm + 8×22 mm bar positions. Two explicit arrangements
  and the current tool's end-restraint declaration are **conditional section interpretations**,
  not proof of its actual cage, sway behaviour or effective-length derivation.
- **Table 27, combination 12 does not pass either tested interpretation**: the conservative
  utilisations are 1.006724 and 1.020657, versus the PDF's 0.901. Raw diagnostics, printed values
  and the failure remain visible. Independent calculations validate the declared numerical
  model, not agreement with the PDF's charts or current-code compliance.
- Printed source inconsistencies, different material/block approximations and missing stages
  are distinguished in [the full comparison](EQ26_REFERENCE_COMPARISON.md). Legacy seismic,
  hoop-only and footing arithmetic checks in that report are **not app design features**.
- The comparison viewer is recorded historical evidence, not a current-workspace result. The
  original PDF is not bundled. The EQ26 exercise introduced no normative records; subsequent M4
  records change new-run catalogue hashes, not the archived comparison, its 181-record snapshot
  or its failures. Unknown/missing normative provisions remain blocked.
- [EQ26 source/build evidence](evidence/eq26/README.md) is separate from the historical 964-test
  records below. The older 099ef0e binary cannot acquire these features from updated documentation.

## Diagnostic assumptions and software bounds

The real numerical model is a vertical 2D elastic Euler–Bernoulli cantilever, fixed at
its base, with a signed horizontal tip force. Analysis uses kN/m/rad. It excludes
self-weight, shear deformation, dynamics, seismic effects and Indian Standard design.

The displayed synthetic inputs are benchmark parameters, not project defaults or
material values selected from a code. Schema limits are computational-domain limits,
not Indian Standard restrictions. The nonzero force magnitude must be at least 1e-6 kN
to avoid subnormal analytical/error-budget underflow across the allowed domain. No
out-of-range input is clamped. Convergence or independent-check failure blocks the run.

`CheckResult` currently represents a non-negative required amount versus a positive
available amount. Minimum-provision checks would encode required/provided in that
order. Signed actions live in separate observations. Zero/undefined capacity must
raise instead of producing NaN or infinity. The diagnostic's displayed ratios are
**numerical error / error budget**, not member structural utilisations.

## Packaging acceptance remains open

- Historical **8219032** passes **1,722 local tests / 470.53 s** and **1,722 Windows tests /
  326.02 s**, zero skips; Ruff/168-file format/pip and independent EQ26 replay pass. Actual
  frozen solver, **40 commands**, **44 desktop flows / 150 full-file comparisons** and
  **13 assistant protocol flows / 14 semantic comparisons** pass. One requested EXE/runtime
  artifact is [published](evidence/simple-footing/native-summary-8219032.json), with no new
  workflow, extra artifact or repeated native screenshot matrix. Source has 78 actual captures,
  six reviewed final images. This does **not** close clean-machine, physical-DPI, live-model,
  installer/signing or complete-building/foundation acceptance. [Evidence](evidence/simple-footing/README.md).
- The previous beam-confinement continuation passed **1,643 local tests**, with 31 command, 36 desktop/125-file
  and 11 assistant protocol paths. Actions now has one Windows job and one EXE/runtime artifact
  on successful trusted push/manual runs; PRs do not publish. Repeated capture/evidence uploads
  are removed, not the correctness gates. [Historical evidence](evidence/beam-confinement/README.md).
  Source **13da13e** now passes **1,643 Windows tests / 590.85 s** and every actual frozen/source
  comparison. [One EXE/runtime artifact is published](evidence/beam-confinement/native-summary-13da13e.json);
  no new clean-machine, live-model, physical-DPI or full-building acceptance is inferred.
- Historical ten-tool M4 source **f5ad85d** passes Windows/Ubuntu CI (**1,566 tests each**) and actual
  Windows frozen solver, 28-command, 33-desktop/115-file and 11-assistant/11-file comparisons.
  All native capture gates and the **848-file** final inventory pass. **No new public binary
  upload was dispatched**; the push artifact is evidence only. [Exact record](evidence/m4/README.md).
  API/CI observation is not a local archive/EXE rehash, native image-body review, clean machine
  or live-model/physical-DPI acceptance.
- The EQ26/mixed-cage **98702ee** Windows draft is published by manual run **46638464857**.
  Local, Windows and Ubuntu source gates pass **1,309 tests**. Actual frozen solver, 20-command,
  21-desktop/78-file and nine-assistant/eight-file comparisons pass; all reference comparisons,
  native source captures and the **698-file** final inventory passed before upload.
  [Exact download/hashes and evidence](WINDOWS_DRAFT_BUNDLE.md). API/CI identities are retained;
  the ZIP/EXE and native image bodies were not independently retrieved/rehashed/reviewed locally.
  This is **not** clean-Windows, live-model, physical-DPI, installer or full-building acceptance.
- Windows 11 x64 is proposed, not certified; Windows 10 and ARM64 are not tested.
- Historical 099ef0e M3 local checkpoint: **964 tests / 194.21 s, zero skips**, Ruff/139-file formatting,
  pip and diff checks pass. Separate source runs passed 20 command paths, 17 desktop flows /
  61 files, nine assistant protocol flows / eight semantic files and the actual solver diagnostic.
  **72 real column captures** include painted-pixel theme regressions after visual repair. New
  native Windows/frozen gates now pass at **ad347ae**: all 964 tests, actual solver/20-command/
  17-desktop/nine-assistant paths, full source comparisons and captures. Windows/Ubuntu source
  CI each pass 964 tests. The same engineering, with refreshed handoff docs, is now published as
  **099ef0e / run 46595420539** after repeating all 964 tests and every native frozen gate.
  This is not clean-machine/live-model acceptance; the **older aa389c4
  EXE does not contain columns**. [Current evidence](evidence/columns/README.md).
- Historical assistant increment: **818 local tests / 124.50 s**, Ruff 128 files and pip checks pass;
  eight source assistant protocol UI workflows and six semantic evidence files pass.
  Windows and Ubuntu each pass all 818 tests. Actual native Windows source/frozen assistant,
  solver/section/desktop and six/51-file comparisons pass, and the **aa389c4** bundle is
  published. These are protocol-fixture tests, not live-model or clean-machine acceptance.
  [Assistant evidence and retrieval limits](evidence/assistant/README.md).
- The previous section-only desktop passes **628 tests on Windows, Ubuntu and local Linux**,
  including Qt, with zero skips. Native Windows frozen diagnostics, 15 section commands,
  14 desktop paths and 51-file source/frozen comparisons passed before the authorised
  **923f57b native-desktop publication**. This is Windows Server CI, not clean Windows 11
  acceptance. [Current bundle](WINDOWS_DRAFT_BUNDLE.md) · [Evidence](evidence/desktop/README.md).
  ZIP/EXE hashes are from API/CI evidence, not independent local archive rehashing.
- **Historical M2** source tests pass **526 cases on both Windows and Ubuntu 24.04**.
  That Windows onedir build, both diagnostic selftests and 15 section-command paths pass,
  including source/frozen result/report comparisons. The historical build host is
  **Windows Server 2025** with the native `windows` Qt plugin, not a separate clean
  Windows 11 machine. See [saved M2 CI/publication evidence](evidence/m2/README.md).
- The historical section-CMD draft at `c60b6e9` is superseded for UI testing by the
  [seven-day native-desktop bundle](WINDOWS_DRAFT_BUNDLE.md). Automatic binary publication
  was disabled for those historical runs; the owner's later EXE-only request enables one
  gated artifact on trusted pushes/manual runs. This is not commercial redistribution approval. No installer has
  been generated. The interactive `.cmd` SAMPLE launcher itself has not been observed
  end-to-end here; its underlying frozen section commands passed CI.
- Historical Linux source/frozen evidence used a custom matching shared Python runtime
  for the restricted sandbox. That excluded bundle/cache is not retained and was not
  rebuilt after the Windows fixes.
- The user reports clean Windows without Python/Qt/OpenSees/Ollama, five passing GUI
  checks and both documented selftests. M0b execution is accepted **on that report**;
  no OS version, JSON reports, hashes or screenshots were independently reviewed.
  That report concerns the earlier M0b diagnostic download, not the newer section bundles.
  A newer section-enabled Actions build does not inherit clean-machine acceptance from it;
  [new bundle instructions](WINDOWS_DRAFT_BUNDLE.md) distinguish its scope and test gates.
- The supplementary Linux onedir build is tested with Qt's offscreen backend only;
  optional XCB/GTK dependencies emitted warnings. A Linux graphical desktop release
  is not claimed or supported by this spike.
- Offscreen scaled captures use logical viewport dimensions. They do not prove fit
  on a 1366×768 physical display at 125%/150%. The requested 1100×700 minimum logical
  window itself exceeds that physical workspace at those scales; resolve this trade-off
  with the user before M13. The prototype has a scrollable content area.
- Native Windows cold-start, idle-memory, accessibility and antivirus measurements
  remain pending. A 337 MiB Linux bundle size is disk usage, not an idle-RAM result.
- No signed EXE, Inno Setup installer or automatic update mechanism exists.

## Licensing and engineering decisions

OpenSeesPy's bundled notice requires a separate licence for commercial redistribution.
Qt/LGPL, font and all transitive dependency obligations require release review.

The user-selected product envelope is reinforced-concrete G+4, maximum 15 m. Structural-height
definition, basement/mezzanine treatment, site/soil, occupancy/importance, lateral-system
classification, complete building load path, wind inclusion, infill treatment, preliminary
members, concrete/steel grades, exposure, cover, aggregate size, fire resistance, source
editions/amendments and irregularity criteria remain unresolved. No defaults have been silently
chosen for these decisions. See the [full-building design roadmap](FULL_BUILDING_DESIGN_ROADMAP.md).

A passing solver diagnostic is neither code compliance nor engineering approval.
All later outputs must be reviewed and sealed by a licensed structural engineer.
