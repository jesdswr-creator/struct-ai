# struct_ai

**User-selected product envelope: RC G+4, maximum 15 m · NOT A COMPLETE BUILDING DESIGN**

Twelve draft section/component tools share one **Calculate → Checks → Outputs** workflow,
with Run/Cancel, service-returned results and save/load inside the desktop. All applicable input
groups are visible by default; **Show all inputs** can be turned off for optional **Back / Next**
guidance. The current workspace opens directly to blank **Calculate** inputs, without a global
startup dialog. A persistent scope notice and operation-specific confirmations remain; results
are component subchecks, not a complete building design. No command prompt or AI is needed for
deterministic forms.

**This is not a complete structural designer or complete M4/foundation design.** Building
geometry, generated loads, complete 3D/building and seismic analysis, full member detailing,
connection/settlement design, BBS and construction documents remain unfinished. Unsupported routes refuse. All
**296 code records are unverified** (288 numeric, eight missing).

> DRAFT: must be reviewed and sealed by a licensed structural engineer.
> Passing software tests or scoped subchecks does not establish code compliance.

## Current source — bounded one-location draft load-effect combinations

**Loads & seismic → Draft ULS load-effect combinations** applies nine unverified IS 456:2000
Table 18 draft factors to explicitly supplied signed DEAD/IMPOSED effects and optional
identified single lateral cases at one named location. The native form requires both the
unverified-factor and linear-superposition confirmations. Input files are bounded,
versioned, integrity-bound and input-only; reopening clears confirmations and results. Each
edit invalidates a current result. JSON/report exports are new-file-only, and closing warns
before discarding unsaved inputs or an unexported result.

This does **not** generate gravity, wind or seismic actions, analyze the experimental frame,
produce orthogonal combinations or a complete envelope, or design a member/building. The GUI
acceptance test is present but remains unverified until a Qt-capable runner is available.
See [M5 source basis, validation gates and exclusions](docs/LOAD_COMBINATIONS_PLAN.md).

## Earlier source — isolated draft horizontal-spectrum ordinates

**Loads & seismic → Draft horizontal spectrum ordinates** calculates two 5%-damped Sa/g
ordinates and raw horizontal coefficients from the user's explicitly selected method, soil,
zone, factors and periods. The 19 new source records remain unverified; exact printed branch
boundaries refuse. This calculator does **not** apply minimum base shear, select a method,
perform seismic analysis or transfer forces to a frame. It is not a building design. See the
[partial uploaded-standards review](docs/UPLOADED_STANDARDS_REVIEW.md) for source identity,
worked arithmetic, missing amendments and remaining blockers.

## Earlier source — bounded modal mechanics experiment

The Analysis page can calculate coupled translation/torsion eigenmodes for a small, regular
rigid-floor frame using **explicitly supplied** per-floor masses, polar mass moments, mass
centres and bending-inertia factors. This reports periods, normalised shapes and mass
participation only; it is **not** response-spectrum or seismic-code analysis, a building design,
or usable for construction. Modal vectors cannot be imported as signed static cases. The
independent [seven-case numerical comparison](docs/evidence/modal-frame/README.md) includes
repeated modes and documents an extreme-mass conditioning caveat; it is not physical or
engineering validation. [Inputs, workflow and exclusions](docs/MODAL_FRAME_PLAN.md).

The [Linux source gate](docs/evidence/modal-frame/source-9c0587c.json) and [Windows
source/frozen gate](docs/evidence/modal-frame/windows-9c0587c.json) each passed **2,797 tests**
plus lint; Windows compared the actual modal result/report from source and the packaged EXE.
The Linux GUI gate used scratch offscreen libraries; neither gate establishes physical-display,
clean-machine or engineering acceptance. See the [official-source access record](docs/research/OFFICIAL_BIS_ACCESS.md)
for unresolved controlled-standard and amendment-review gates. `design_building()` remains
unavailable.

**[Download the historical 9c0587c Windows draft EXE + runtime](https://github.com/jesdswr-creator/struct-ai/actions/runs/48495775827/artifacts/16379553977)**
(66,181,360-byte ZIP; GitHub sign-in may be required). This binary predates the standalone
spectrum calculator and does not contain it. Extract the entire ZIP and keep `_internal`
beside `struct_ai.exe`. This unsigned internal-use draft is **not** a complete structural
designer or for construction. API/CI hashes were not independently rehashed.

## Earlier source — draft seismic weights and directional factors

Inside **Loads & seismic**, enter independently allocated floor loads to calculate a draft
seismic-weight breakdown, then explicitly review/copy heights and weights to the separate
force-arithmetic form. The calculation uses **unverified public-source** weight fractions; it
does not take down the building, establish method eligibility, or apply forces to the frame.

In **Analysis → Concurrent multi-case frame combinations**, optional unverified 13/25/73-row
single-direction, horizontal 100:30 or three-component 100:30:30 **factor templates** cover one
set of separately modelled linear source cases. Their source names do not establish their
meaning or suitability. They omit many project-specific actions and are **not** a complete
code combination set. Export the template basis separately before editing the factors.
[Detailed workflow, provenance and exclusions](docs/SEISMIC_WEIGHT_COMBINATION_PLAN.md).

The elastic frame supports up to 12 sources and 80 factor rows; the translation display is
unamplified mechanics, **not a code drift check**. A selected cut can be reviewed into a limited
section form, but no complete member design results. The prior rigid-floor [Linux source gate](docs/evidence/rigid-frame/source-crosscheck.json)
passed **2,750 tests** and Ruff/format with scratch offscreen libraries. Its [Windows source/frozen gate](docs/evidence/rigid-frame/windows-ea8cf6a.json)
passed **2,749 tests**, including the rigid-floor UI and exact source/frozen output comparison.
Neither runner establishes engineering validation, clean-machine or physical-DPI acceptance.

The earlier [ea8cf6a Windows draft bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/48475231906/artifacts/16369620663)
predates the modal feature. It is likewise unsigned and not for construction; API/CI hashes
were not independently rehashed.

The earlier `2a90b63` [Windows run](https://github.com/jesdswr-creator/struct-ai/actions/runs/48256564438)
succeeded for translations and reviewed-column parity, but **predates the new draft tools**;
[Linux checkpoint](docs/evidence/multicase-frame/source-2a90b63.json) ·
[Windows checkpoint](docs/evidence/multicase-frame/windows-2a90b63.json). No code-complete
seismic analysis, project load set or full member design is available. All code records remain
unverified; the app is not for construction.

## Rigid-floor mechanics experiment

The Analysis page also offers a separate rigid-diaphragm experiment using an explicitly attached
horizontal-arithmetic snapshot, one chosen direction/sign/manual offset and user-entered beam and
column inertia factors. It does **not** calculate code torsion, complete seismic cases or member
design, and its results cannot be mixed with the old gross/no-diaphragm multi-case solver.
[Exact assumptions, native workflow and remaining gates](docs/RIGID_DIAPHRAGM_EXPERIMENT.md).

## Historical Windows draft — arithmetic and multi-case mechanics

**[Download the `ac1aaa3` Windows EXE + runtime — 66,063,391-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/48240746162/artifacts/16255458929)**

Extract the whole ZIP and keep `_internal` beside `struct_ai.exe`. The source/frozen arithmetic,
multi-case response and concurrent-cut comparisons passed on the hosted Windows runner. It is
an unsigned internal-use draft, not engineering approval or clean-machine/physical-DPI acceptance.
GitHub sign-in may be required; the API reports expiry **2026-12-16 06:28:59 UTC**. ZIP and EXE
hashes are API/CI observations, not independently downloaded/rehashed here. This artifact predates
multi-case relative translations and the expanded reviewed-column smoke.

## Earlier source checkpoint — one-way load snapshot in the frame

**Loads & seismic → One-way surface-load take-down** computes separate dead and imposed
line loads for explicitly chosen simply supported one-way panels. Calculating the take-down
alone applies **nothing** to the frame. In **Analysis**, the user can explicitly attach its
checked snapshot and solve **one selected unfactored component**, preserving separate edge,
interior and level loads. Matching grids, zero original frame loads and renewed scope review
are mandatory; two-case, combination and lateral modes cannot be used simultaneously. No
slab behaviour, self-weight, code load, seismic weight or building design is inferred.
[Native workflow and limits](docs/SURFACE_FRAME_PATTERN.md) ·
[Separate PyNite comparison](docs/evidence/surface-frame/README.md).

The `c79d6ba` source passed **2,592 Linux and 2,592 Windows tests**, lint and source/frozen
checks. [Linux evidence](docs/evidence/surface-frame/source-c79d6ba.json) ·
[Windows evidence](docs/evidence/surface-frame/windows-c79d6ba.json). The earlier [Windows `69724f7` bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/48042101333/artifacts/16161816104)
contains the standalone take-down **but not** snapshot-to-frame mode.

## Current source — experimental frame and code-record review

**Analysis → Experimental 3D regular-frame analysis** runs explicit static cases on a
uniform, fixed-base elastic 3D grid. It can independently solve one **manually factored**
combination of two cases, or a separately prescribed lateral-force pattern with a manual
offset. The latter is a chosen nodal-force distribution, **not seismic-code analysis**.
The UI starts blank and includes a cancellable isolated solver, equilibrium checks, full
node/reaction/member results, section cuts and new-only JSON/text exports. Two-case component
extrema may control in different cases or locations and are **not simultaneous forces**.
The lateral and two-case/combination modes cannot be combined. No self-weight, code-generated
combinations or seismic loads, design checks or member design are provided. This experiment
must **not** be used as a building design. [Usage, axes, limitations and tests](docs/GRID_FRAME_EXPERIMENT.md) ·
[Synthetic independent comparison](docs/evidence/prescribed-lateral/README.md).

**Runtime caution:** the Linux OpenSees library was observed opening a TCP listener on all
interfaces in the test environment. Windows network behavior has not been assessed; avoid
exposing solver processes to untrusted networks. [Observed details](docs/NATIVE_RUNTIME_OBSERVATIONS.md).

The [record-by-record historical-source comparison](docs/CODE_RECORD_REVIEW.md) covers the
prior 257 catalogue entries, including seven missing values that still refuse; it does not
cover the ten later draft seismic-weight/factor entries or the 19 new spectrum entries.
The partial [uploaded-source review](docs/UPLOADED_STANDARDS_REVIEW.md) does not establish
controlled current standards or professional verification; all records remain unverified.

## Earlier Windows draft bundle — surface snapshot and frame mechanics

**[Download Windows EXE + required runtime — 65,983,259-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/48067646448/artifacts/16173935695)**

**Extract the whole ZIP → keep `_internal` beside `struct_ai.exe` → open the EXE.** Source
**c79d6ba** passed **2,592 Linux and 2,592 Windows tests**, lint and actual Windows
source/frozen solver, section, desktop, assistant, frame/surface and PDF comparisons. The new surface-frame JSON
and report matched between source and the packaged EXE. The 76 targeted surface-frame tests
overlap the full suite. [Windows build, artifact and hash evidence](docs/evidence/surface-frame/windows-c79d6ba.json).

This is an **unsigned internal-use draft**, not an installer, complete structural designer,
code verification, clean-machine or physical-DPI acceptance. The surface/frame mode is
experimental mechanics, **not slab, seismic or building design**. Assistant/PDF tests used
fixtures, not a live model or real project. GitHub sign-in may be required; the API says the
artifact expires **2026-12-15 13:39:41 UTC**. ZIP/EXE hashes are API/CI observations, not
independent local rehashes; a prior storage redirect was inaccessible. The EQ26 Table 27/12
discrepancy remains unresolved. [Shear scope and migration](docs/M2_BEAM_CHECKS.md).

The earlier [69724f7 Windows bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/48042101333/artifacts/16161816104)
passed its own 2,516-test source and Windows gates but predates snapshot-to-frame mode.
[Historical evidence](docs/evidence/surface-load/windows-69724f7.json). The still earlier
[89aad54 bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/48015711754/artifacts/16148319838)
predates the surface calculator.

**Earlier bundles:** [c27dcec](docs/evidence/frame-two-case/windows-c27dcec.json) includes the
two-case comparison but predates manual combination and lateral modes;
[1a0e49b](docs/evidence/shear-scope/windows-1a0e49b.json) includes the shear guard but predates
the two-case comparison; [cb78a62](docs/evidence/shear-scope/windows-cb78a62.json) includes the
guard but predates the readability fix; [2749f75](docs/evidence/grid-frame/windows-2749f75.json)
includes frame stations but **predates the shear guard**. Older binaries are not upgraded by
this documentation.

The preceding **28215d7** Windows run failed one early-child-termination test; its
[record](docs/evidence/grid-frame/source-28215d7.json) retains the failure. The follow-up
**0ba238f** and **2749f75** builds passed their own gates. The older PDF-enabled download below
does not include the frame tool.

## Current source — PDF-first intake (not building design)

On **Project**, the desktop can preview a selected unencrypted column-layout PDF, optionally
request consent-bound observations from a local Ollama vision model, collect human-entered
facts, and save/reopen a draft bound to the PDF's hash. AI observations never populate facts
or run engineering. Image-only scans are not OCR'd; reduced previews may lose detail. The
**Generate building design** action remains disabled, even with every fact filled in.

The optional `qwen3-vl:2b-instruct-q4_K_M` download requires an explicit default-No confirmation;
Ollama is separate and no weights are bundled. No real drawing or live model has been tested
here. The saved draft is plaintext human text plus a PDF hash/page count—not the PDF, path,
page image, extracted text or model response. Protect sensitive notes. Use trusted PDFs and a
trusted local server; file/process limits are not a security sandbox.

[PDF intake guide, exact limits and open gates](docs/PDF_INTAKE.md) ·
[All remaining limitations](docs/KNOWN_LIMITATIONS.md).

**[Historical PDF-enabled Windows EXE + required runtime — 65,820,693-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47759598491/artifacts/16034303103)**

Source **9f17713** passed **1,871 local and 1,871 Windows tests**, and eight source/frozen
synthetic PDF/fixture flows on the Windows build runner. Extract the entire ZIP, keep `_internal`
next to `struct_ai.exe`, then open the EXE and select **Project**. This unsigned internal-use
bundle is not an installer; GitHub sign-in may be required and the artifact has seven-day
retention. Its ZIP/EXE hashes are CI/API observations, not independent local byte verification.
[Windows build details and evidence](docs/evidence/pdf-intake/README.md).

The **396cc5e** Windows download below is an earlier transfer/Ollama build and **does not
contain this PDF workflow**.

## Historical 396cc5e source — transfer subchecks and an in-app Ollama test

- **Columns → Check column→pad axial transfer:** concentric compression and straight uniform
  continued bars only. Checks both concrete bearing faces, excess-force steel, interface minima
  and conservative full-stress straight anchorage. The square pad must cover the column; no
  bearing enhancement, bends, dowels, laps or complete connection approval are assumed.
- **Copy facts from last pad result…** explicitly copies a passing pad *candidate* into a new
  transfer draft. Column grade/bars, embedment, drawing and all acknowledgements remain blank;
  no calculation runs. Verify actual dimensions and independently rerun affected checks.
- **Local assistant → Connection → Test Ollama · 30 fixed prompts…** tests an explicitly
  selected local model using only public SAMPLE prompts. Each PASS/FAIL and refusal is shown;
  a bound report can be saved. No project data, automatic field application or engineering
  execution. Server-reported model size/digest are not independent verification. No live
  model was available here; fixture tests do not constitute live-model or 4 GB acceptance.
- Four added, cited draft scalars were unverified; the catalogue digest at this checkpoint was
  `9001a92a524dec780312f22560185a5295aae7b20f20f4bb2e2e3aa55c47e604`.
  The transfer SAMPLE uses 11 unverified values; the licensed engineer must independently review.

**[Historical 396cc5e Windows EXE + runtime — no PDF intake](https://github.com/jesdswr-creator/struct-ai/actions/runs/47327120437/artifacts/15839071499)**

Source **396cc5e**, [successful Windows run 47327120437](https://github.com/jesdswr-creator/struct-ai/actions/runs/47327120437):
**1,813 source and 1,813 Windows tests** passed; actual frozen solver, 45 command paths,
47 desktop flows / 161 file comparisons and 14 assistant-fixture flows / 15 semantic comparisons
passed. The ZIP/EXE identities are API/CI observations; the sandbox download failed after an
external-blob redirect, so its bytes were not independently rehashed here. One unsigned,
seven-day internal-use artifact; GitHub sign-in may be required.
**Extract All → keep `_internal` → open `struct_ai.exe` → Columns.** This is not a new clean
Windows, live-model, complete-design or professional-approval claim.

[Transfer workflow and limits](docs/FOOTING_TRANSFER.md) ·
[Run the Ollama test](docs/OLLAMA_TEST.md) ·
[Actual offscreen captures](docs/screenshots/transfer-ollama/README.md) ·
[Verification and observed hashes](docs/evidence/transfer-ollama/README.md).

## Historical 8219032 update — simpler inputs and bounded square-footing checks

The following published **8219032** bundle is older than the transfer/test source above and
**does not contain those two new features**. Its counts and hashes below are historical.

- **Four pad-input groups**, 21 blank fields: scope/reference, column size and independently
  checked reactions, soil report, materials/site limits. No questions for effective depth,
  pressure, perimeter, moment, steel area, bar count or spacing; these are calculated.
- Exact pad/backfill weights, separate service/ULS reactions, manual gross/net soil basis,
  flexure, one-way/punching shear, slab steel/spacing and straight Ld. Width uses a disclosed
  50 mm software grid. Supplied thickness/diameter/cover/site limits are not silently resized.
- **Dry, level, unsurcharged, concentric compression only**, uniform square pad, centred column,
  one original-soil/backfill unit weight, thickness 300–1000 mm. No pedestal, groundwater,
  column moments/lateral/uplift or interacting footings. Column connection/dowels, settlement
  and complete foundation design are **not checked**. Failed overall checks publish no layout.
- All eleven forms use grouped navigation without changing values, acknowledgements or result
  hashes. Errors reveal the affected group. Every footing choice/confirmation is assistant-
  manual-only; AI cannot infer SBC, load factors or a suitable scope.
- **1,722 source tests / 470.53 s and 1,722 Windows tests / 326.02 s, zero skips**, Ruff/format/pip
  PASS. Actual frozen solver, **40 commands**, **44 desktop flows / 150 file comparisons** and
  **13 assistant protocol flows / 14 semantic comparisons** pass. Assistant replies are fixtures,
  not live-model acceptance. Fresh EQ26 numbers/failures and all 237 prior code records are unchanged.

**[Download Windows EXE + required runtime — 55.1 MB ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47272682574/artifacts/15811468784)**

Built source **8219032**, [successful run 47272682574](https://github.com/jesdswr-creator/struct-ai/actions/runs/47272682574).
**Extract All → keep `_internal` → open `struct_ai.exe` → Columns → Start square footing.**
One seven-day EXE/runtime artifact only; no separate evidence artifact, CMD launcher or model
weights. Unsigned internal-use portable draft, not a clean-machine/installer acceptance.
[Exact hashes and evidence boundary](docs/evidence/simple-footing/native-summary-8219032.json).

[Four-group footing guide](docs/SQUARE_FOOTING.md) ·
[Source decisions and independent example](docs/research/SQUARE_FOOTING_DRAFT_BASIS.md) ·
[Tests, actual captures and delivery](docs/evidence/simple-footing/README.md) ·
[All remaining limitations](docs/KNOWN_LIMITATIONS.md).

![Actual soil-report group and scoped pad result](docs/screenshots/simple-footing/light-1366x768-scale-1-soil.png)

## Historical 13da13e update — one EXE artifact, beam confinement inside the UI

- **Actions:** one Windows build job, one **`struct-ai-windows-x64`** EXE/runtime artifact.
  No separate evidence/screenshot artifacts, repeated capture matrix or copied CI evidence.
  Full tests/lint, actual solver and source/frozen UI/result parity remain required before upload.
  Trusted pushes/manual runs publish for seven days; PRs never publish and docs-only edits do not
  rebuild. The EXE needs its `_internal` folder; it is not a standalone one-file executable.
- **Beams → Ductile beam:** explicit core/layout fields, both single-bar confinement-area
  branches, special end-zone length/spacing and h limit. Passing shear cannot hide failed
  confinement. No automatic h, guessed material/drawing data or waived beam shear/spacing rule.
- Old saved beams remain historical, with their hashes intact and the new fields **blank**.
  All added layout fields are manual-only for the assistant. Column/joint hashes and every
  previous beam check/quantity are unchanged; the 237-record unverified catalogue is unchanged.
- **1,643 tests pass / 455.07 s, zero skips**, Ruff/format/pip pass; separate 31-command,
  36-desktop/125-file and 11-assistant protocol flows pass. The complete fresh EQ26 comparison
  and report are byte-identical to the preceding M4 recheck, including its failures.
- **[Download Windows EXE + required runtime — 55.1 MB ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47037792198/artifacts/15686572775)**.
  Source **13da13e**, [successful build 47037792198](https://github.com/jesdswr-creator/struct-ai/actions/runs/47037792198): **1,643 tests / 590.85 s**,
  real frozen solver, 31 command, 36 desktop/125-file and 11 assistant/11-file source comparisons
  passed before upload. Exactly **one** artifact; 322 runtime/document files plus manifest.
  Extract All, keep `_internal`, open `struct_ai.exe`. Unsigned internal-use draft, not a new
  clean-machine or full-building acceptance. [Exact observed hashes](docs/evidence/beam-confinement/native-summary-13da13e.json).
  [Current delivery record](docs/WINDOWS_DRAFT_BUNDLE.md) ·
  [Feature guide](docs/M4_DUCTILE_COMPONENTS.md) ·
  [Tests, source decisions and screenshots](docs/evidence/beam-confinement/README.md).

**Still unfinished:** complete member detailing/anchorage, column shear/joint ties, the full
building/3D/seismic/envelope designer, automatic bars/BBS, construction exports and release gates.
This is a working component increment, not a completed structural designer.

## Historical M4 supplied-component checkpoint — f5ad85d

The following records the earlier checkpoint; its non-publication statement is historical.
See the current update/delivery record above for the new source and publication status.

Three new desktop tools use an explicitly unverified IS 13920:2016 + Amendments 1/2 draft basis,
with sourced base IS 456 tie rules. External nominal capacities, actions, material tests, effective
joint areas and confinement layout inputs remain **external prerequisites**, not verified facts.

- Both corrected sway directions, gross bD reinforcement ratios, single-bar confinement with both
  area branches, and explicit **strict versus inclusive** CheckResults. Shear equality is a failure
  even at ratio 1; SCWB equality is inclusive. No code value or verdict is tuned to produce a pass.
- Three labelled synthetic samples, real workers/cancel, saved history, exact exports and manual-
  only AI restrictions. Missing current-code, automatic joint width and automatic complex h refuse.
- The existing EQ26 numerical outputs and failures are unchanged. Archived hashes remain intact;
  **new** runs correctly get the expanded catalogue digest. Complete building design stays blocked.
- Local final gate: **1,566 tests / 366.47 s, zero skips**, Ruff/155-file formatting, dependency
  and diff checks PASS; separate **28 command, 33 desktop and 11 assistant protocol** paths pass.
  All 230 EQ26 comparison records were rechecked without changing numerical results or failures.
- **Windows/Ubuntu CI each pass all 1,566 tests** at **f5ad85d**. The actual Windows EXE also passes
  frozen solver, 28-command, 33-desktop/115-file and 11-assistant/11-file source comparisons;
  44 component captures and the **848-file** final inventory pass. [Native record](docs/evidence/m4/native-summary-f5ad85d.json).
- [M4 usage and limits](docs/M4_DUCTILE_COMPONENTS.md) ·
  [Source decisions and independent calculations](docs/research/M4_DRAFT_DESIGN_BASIS.md) ·
  [Source/native verification record](docs/evidence/m4/README.md).

**At the historical f5ad85d checkpoint, the ten-tool EXE was built/tested but not published.**
That earlier workflow deliberately skipped its binary upload. The EQ26 **98702ee** download
below is an older seven-tool bundle and does **not** contain M4. See
[the current bundle record](docs/WINDOWS_DRAFT_BUNDLE.md) for the latest publication identity.

![Actual strict joint-shear failure, not rounded into a pass](docs/screenshots/m4/light-1366x768-scale-1-joint-equality-fail.png)

## Historical EQ26 reference verification and mixed-cage inputs

The supplied **IITK–GSDMA EQ26** example has now been exercised through the **same service used
by the UI**: **228 calculated section results**, with **two zero-moment cases explicitly refused**.
There are **128 opt-in EQ26 input cases** in **Load SAMPLE…**, plus a readable, copyable
comparison under **Outputs → EQ26 reference comparison & limits…**. The original PDF is not
redistributed. [Historical full comparison](docs/EQ26_REFERENCE_COMPARISON.md) ·
[Current-source replay and workflow gaps](docs/evidence/eq26/README.md#current-source-replay-and-workflow-89aad54) ·
[Table 27/12 sensitivity hypothesis, not a resolution](docs/research/EQ26_TABLE27_DIAGNOSTIC.md).

- Added **explicit alternating mixed-diameter symmetric cages** alongside uniform cages. No
  equivalent diameter, automatic bar placement or silent method selection. Trace lists each bar.
- Original uniform results/hashes and v1 saved histories remain intact; new workspaces use v2.
- Important mismatch retained: **Table 27 / combination 12** gives conditional utilisations
  **1.006724 / 1.020657** for two explicit layouts in conservative mode, versus the PDF's
  **0.901**. Both fail. The PDF's unlabelled bar positions and sway-frame restraint assumptions
  prevent calling either interpretation an exact as-detailed validation.
- The historical example uses **2002/1993 seismic/ductile editions** and a ~30.5 m building,
  outside the proposed 15 m product scope. No whole-building or current-code verification is claimed.
- Integrated source gate: **1,309 tests / 332.08 s**, zero skips; Ruff/147-file format, pip
  and diff checks PASS. Separate smokes passed **20 section commands, 21 desktop flows / 78
  files and nine assistant protocol flows**. Actual Qt captures cover all nine pages plus
  the new reference controls/viewer; the source is not a mockup.
- Mixed-cage checkpoint **43e40e2** also passed its earlier source/native Actions workflows.
  The integrated native/publication gates now also pass and are separately recorded in
  [the EQ26 evidence](docs/evidence/eq26/README.md); publication is not inferred from a source test.

**[Download the EQ26-enabled Windows EXE + runtime — 57,263,854-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/46638464857/artifacts/15484646280)**

Published source **98702eebe80cbca962555b405f98ea4f917fc592**, successful authorised
[run 46638464857](https://github.com/jesdswr-creator/struct-ai/actions/runs/46638464857),
artifact **15484646280**, API expiry **2026-12-08 11:50:04 UTC**. Publication passed **1,309 tests**,
all real frozen solver/20-command/21-desktop/nine-assistant gates, full source comparisons,
EQ26 verification/captures and the **698-file** inventory. Windows and Ubuntu source CI also passed
all 1,309 tests. Assistant responses were fixtures, not live-model acceptance.

**Extract All → keep `_internal` → open struct_ai.exe → Beams / Columns → Load SAMPLE… → EQ26.**
[Exact ZIP/EXE hashes, instructions and evidence/retrieval limits](docs/WINDOWS_DRAFT_BUNDLE.md).
The earlier **099ef0e** download below has uniform columns but **no EQ26/mixed-cage additions**.

![Actual reference-column failure, unchanged PDF loads](docs/screenshots/eq26/light-1366x768-scale-1-column-checks.png)

## Historical 099ef0e M3 verification checkpoint

- **964 tests passed / 194.21 s, zero skips**, Ruff/139-file formatting, pip and diff checks pass.
- **128 dedicated column tests** plus GUI/service/form/packaging coverage: independent hand
  integration, dense quadrature, a different axial-root method and independently clipped domains.
- Separate source smoke: **20 section commands**, **17 native desktop flows / 61 files**,
  **9 assistant protocol flows / 8 semantic files**, and the real OpenSees diagnostic.
- **Windows and Ubuntu each pass all 964 tests.** The actual native Windows frozen EXE passes
  the solver diagnostics, 20 section-command paths, 17 desktop flows/61-file comparisons and
  nine assistant protocol flows/eight-file comparisons. [CI/build record](docs/evidence/columns/README.md).
- **72 real column captures**, both themes and normal/125%/150% logical scaling. Actual image
  review found and fixed a dark-canvas contrast defect, with new painted-pixel regressions.

Self-review also found narrow raw-curve nonconvexity that the initial display grid missed.
**The original failing cases are preserved.** Direct mode now fails them. A separately selected
conservative inner-domain method can only reduce the raw same-Pu capacity; it retains the raw
warning and does not use an inflated convex hull. This is a software restriction, **not an
IS-code factor**, proof of universal raw-locus convexity or complete member approval.

[Columns usage and recorded results](docs/M3_COLUMNS.md) ·
[Source/independent calculation basis](docs/research/M3_DRAFT_DESIGN_BASIS.md) ·
[Exact evidence and remaining gates](docs/evidence/columns/README.md).

![Actual native column calculation and returned inner domain](docs/screenshots/columns/light-1366x768-scale-1-pass-x.png)

[Dark failed checks](docs/screenshots/columns/dark-1366x768-scale-1-nonconvex-checks.png) ·
[Column gallery](docs/screenshots/columns/README.md) ·
[Existing beam desktop](docs/screenshots/desktop/README.md).

## Use the desktop

1. Open `struct_ai.exe` from a fully extracted bundle; keep `_internal` and check its manifest.
2. The current source opens directly to **Calculate** with blank inputs and no result. A persistent
   banner/footer states that these are draft section/component checks, not a complete building
   design; there is no separate startup-review dialog.
3. Choose the calculation from the selector. All applicable inputs are shown by default; turn off
   **Show all inputs** for optional **Back / Next** guided groups. Enter explicit values, or opt
   into **Load SAMPLE… / Import input…**. Samples never auto-run and unverified-code choices
   reset to No. Scroll within longer forms.
4. Review units, material/geometry/action declarations, method and operation-specific scope
   confirmations, then **Run calculation**. Cancel remains responsive. AI cannot choose a method
   or run design.
5. The **Result** tab comes first and summarizes only the service-returned status, checks and
   available summary/quantities. Open **Quantities / Checks / Trace / JSON** and column **P–M
   curves** for detail. Export through **Outputs**; save/reopen through **Save/Open**. Reopened
   results are historical until rerun. **Project** holds the saved-workspace overview and a
   collapsed, optional PDF-intake card.

The sidebar order is **Calculate → Checks → Outputs → Project → Model → Loads & seismic →
Analysis → Settings**. The first three pages form the calculation/results flow; the remaining
pages provide project and supporting tools. The unified calculator replaces separate Beams/Columns
navigation without combining component results into a building-design claim.

[No-CMD desktop guide](docs/DESKTOP_USER_GUIDE.md) ·
[Ollama setup/review guide](docs/LOCAL_ASSISTANT_USER_GUIDE.md) ·
[Known limitations](docs/KNOWN_LIMITATIONS.md) · [Milestone report](MILESTONE_REPORT.md).

## Earlier published Windows download — uniform columns + beams + optional Ollama

**[Historical uniform-column EXE + runtime — ZIP, 56,750,287 bytes](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539/artifacts/15461343310)**

Source **`099ef0ec07bf338435b6e25381a3c91df0df6eff`**, successful authorised
[publication 46595420539](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539). Artifact **15461343310**,
expires **2026-12-08 07:12:25 UTC**. This build contains **all seven native tools**, including
M3 column assessment. The older aa389c4 download has six beam tools/Ollama but no columns;
923f57b also has no Ollama. This is the historical seven-tool download, **not the EQ26 update**.

**Extract All → keep `_internal` → double-click struct_ai.exe → Columns.** No CMD is needed.
Optional AI: install/start Ollama separately, then **Local assistant → Connection**. No runtime
or model weights are bundled; the normal forms need neither.

Publication repeated **all 964 tests** and actual native frozen solver/20-command/17-desktop/
nine-assistant gates, full source comparisons, captures and the **658-file** final inventory
before upload. Source CI also passed all 964 tests on Windows and Ubuntu. Assistant replies
were fixtures, not a live model. At that historical checkpoint, automatic push/PR binary uploads
were disabled; the current EXE-only workflow is described above.

[Bundle instructions, exact hashes and retrieval limits](docs/WINDOWS_DRAFT_BUNDLE.md) ·
[Full verification/publication record](docs/evidence/columns/README.md).
API/CI hashes were retrieved; the ZIP/EXE was not independently downloaded/rehashed locally.
Unsigned/internal-use onedir test bundles are not installers or commercial releases. Do not
disable security protections. Clean-machine, physical-DPI, live-model and full-building gates
remain separate and open.

## What is implemented

| Area | Actual capability |
|---|---|
| M0 / M0b | Units, typed errors, provenance, immutable CheckResults, sole service boundary and independently checked two-node OpenSees diagnostic |
| M1 draft flexure | Rectangular, doubly reinforced and T/L section sizing/assessment; continuous areas, not selected bars |
| Scoped M2 | Restricted shear/torsion, supplied stirrups, straight Ld, base cover/minimum spacing, externally supplied deflection limits |
| Scoped M3 | Supplied short rectangular uniform or alternating mixed-diameter symmetric-cage assessment, same-Pu roots, biaxial/minimum-eccentricity/longitudinal checks, raw and explicitly conservative domain; no ties/member/frame approval |
| M4 component draft | Supplied beam ductile, column transverse and four-direction SCWB/joint-shear subchecks; external actions/capacities/layout/material evidence required, **not full M4** |
| EQ26 reference | 128 opt-in section inputs, recorded comparison and visible discrepancies/assumptions; not reproduction of the historical building |
| Axial square pad | Calculates width and integer bottom-bar candidates from checked external axial reactions/soil data; flexure/shear/slab/Ld subchecks, **not connection/settlement/full foundation design** |
| Straight axial transfer | Supplied continued bars, unenhanced dual-bearing/interface/full-stress Ld subchecks; not a full connection, dowel or splice |
| Native UI | Twelve section tools in the eight-page Calculate-first workspace, default-visible applicable inputs with optional guided steps, real workers/errors/cancel, service-result overview, scoped reports, safe section-workspace I/O and themes |
| PDF-first intake | Bounded local PDF preview/text, human notes and hash-bound drafts; optional consented untrusted vision observations, never building design or automatic fact filling |
| Local Ollama | Loopback-only model/consented-download controls, reviewed proposals, current-result references and 30 public test prompts; no engineering execution or approval |
| Packaging | **9f17713** Windows onedir EXE published after 1,871 tests and actual frozen/source fixture comparisons; one EXE/runtime artifact. No new clean-machine/installer claim |
| Still unavailable | Full M2/M3/M4, complete ductile detailing, building loads/3D/seismic/envelopes, bars/BBS, independent building verification, DOCX/DXF/XLSX, full M12–M15 acceptance and installer |

[Flexure](docs/M1_BEAM_FLEXURE.md) · [Beam component checks](docs/M2_BEAM_CHECKS.md) ·
[Columns](docs/M3_COLUMNS.md) · [Remaining milestones](docs/IMPLEMENTATION_PLAN.md) ·
[Full-building design roadmap](docs/FULL_BUILDING_DESIGN_ROADMAP.md).

## Verification and acceptance are different

The current increment is recorded in the [milestone report](MILESTONE_REPORT.md) and
[PDF-intake evidence](docs/evidence/pdf-intake/README.md). Earlier records include
[transfer/model-test evidence](docs/evidence/transfer-ollama/README.md) and
[guided-input/footing evidence](docs/evidence/simple-footing/README.md), with historical work in
[the M4 evidence](docs/evidence/m4/README.md), reference work in
[the EQ26 evidence](docs/evidence/eq26/README.md) and earlier M3 work in
[the column evidence](docs/evidence/columns/README.md). Public Internet Archive/NPTEL numerical
sources were examined, but no controlled current-code or scan-image verification is claimed.
All earlier column/M4/footing records remain unchanged and unverified. Including four transfer
additions, the inventory at that historical checkpoint was **250 numeric + 7 null**; the linked [historical 253-record
audit](docs/evidence/simple-footing/code-audit.json) predates them.
The historical column runs visibly report **UNVERIFIED CODE CONSTANTS USED: 38**.

The original nonconvex cases are preserved, not tuned away. The inner polygon is an intersection
of inward half-planes of sampled points; it is not proof that the exact locus is globally convex.
Every actual-Pu used capacity is bounded by the separately solved raw root. A plot cannot approve
another load case. A numerical gate is labelled as such, not presented as an IS-code provision.

Historical evidence remains separate: [assistant/818 tests](docs/evidence/assistant/README.md),
[desktop/628](docs/evidence/desktop/README.md), [M2](docs/evidence/m2/README.md),
[M1](docs/evidence/m1/README.md), [M0b](docs/evidence/m0b/windows-ci-2026-11-27/README.md).
The earlier user reported clean Windows/no Python/Qt/OpenSees/Ollama, five GUI checks and both
selftests passing. That is a user report without independently reviewed OS/reports/screenshots;
it does not automatically accept a later binary.

Offscreen logical captures are not native Windows physical-DPI/screen-reader acceptance or
proof of fit on a smaller monitor. The 1100×700 logical minimum exceeds a 1366×768 physical
workspace at 125%/150%; that trade-off remains open. Native cold-start/idle-RAM, 4 GB hardware,
live-model execution of the new 30-prompt test, installer/signing and complete-building
verification remain unfinished.

## Development and testing

Proposed Windows target: **Windows 11 x64, CPython 3.12.10 x64**, not certification.
Supported Python **≥3.11,<3.13**; the Windows OpenSees wheel requires CPython 3.12 x64.
Exact pins: `requirements.lock` (OpenSeesPy/native 3.7.1.2, PySide6 Essentials/Shiboken 6.8.3,
Pydantic 2.11.7, PyInstaller 6.14.2). No PyQt, QtWebEngine, Torch, AI runtime or weights.

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock
.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.venv\Scripts\python.exe -m struct_ai
```

Developer gates (ordinary packaged-app use needs no commands):

```bat
set QT_QPA_PLATFORM=offscreen
set PYTEST_QT_API=pyside6
set PYTHONUTF8=1
.venv\Scripts\python.exe tools\check.py
.venv\Scripts\python.exe tools\list_unverified.py
.venv\Scripts\python.exe tools\smoke_sections.py --output .artifacts\new-section-evidence
.venv\Scripts\python.exe tools\smoke_desktop.py --output .artifacts\new-desktop-evidence
.venv\Scripts\python.exe tools\smoke_assistant.py --output .artifacts\new-assistant-evidence
.venv\Scripts\python.exe tools\verify_eq26.py --output .artifacts\new-eq26-comparison
```

Use new evidence directories; existing evidence is refused. The Windows smoke wrapper removes
external Python/plugin/library overrides and exercises the native `windows` Qt plugin. Clear
`QT_QPA_PLATFORM` before normal Windows source use. Linux development needs compatible
GL/EGL/xkbcommon/D-Bus/BLAS/LAPACK prerequisites. No new Linux frozen bundle is claimed.
See `.github/workflows/build.yml`; the legacy local batch script is not equivalent evidence.

## Architecture and engineering integrity

```text
Native forms / CLI / explicitly reviewed local assistant
  → services/engine_service.py (only engine boundary)
  → strict validated inputs → deterministic calculation + checks
  → unchanged result / CheckResults / actual-use provenance / SHA-256
  → UI tables, curves, trace, JSON and integrity-bound historical section workspace
```

The QThread supervisor owns real spawned-process cleanup. Cancel suppresses late delivery;
edits invalidate results. Tables use QAbstractTableModel/proxies, not per-cell widgets.
Section documents are **not BuildingInput**. `design_building()`, building project I/O and
slab/staircase and **complete** `design_footing()` stubs refuse with `NotImplementedError`.
The separate bounded `calculate_footing()` service does not claim to complete that stub.
No site/soil/load values, regularity classification, resizing or load combinations are inferred.

Every check preserves `name, ok, clause, demand, capacity, ratio, units`. New ductile checks
add an explicit `comparison: LE/LT`; legacy payloads keep their original shape. Minimum checks use
required/provided. Numerical ratios are error/error-budget diagnostics, not member utilisations.
Analysis uses kN/m; sections use N/mm; production conversions live only in `units.py`.
All code records retain clause/edition/units and unverified metadata. Required missing values,
fire/max-crack/deflection-chart routes and current-amendment compliance fail closed. Canonical
results omit timestamps/host paths; same-input/data/engine reproducibility is tested. No
unqualified cross-OS bit identity or perfect design is promised.

## Logs and licensing

Windows logs: `%APPDATA%\struct_ai\logs`; Linux: XDG state. Settings → Copy diagnostics reports
versions/log location. Review logs before sharing private project data.

Selected distribution intent is **internal use**. OpenSeesPy's bundled notice requires a separate
licence for commercial redistribution. PySide6 uses the LGPL alternative with replaceable
libraries; Inter retains its SIL OFL licence. [Notices](struct_ai/gui/resources/NOTICES.md).
No signed release, Inno Setup installer, commercial clearance or updater is provided.

**The complete structural-designer request remains open.** New engineering implementation and
independent tests are progress, not a substitute for remaining deterministic design and
acceptance gates. User project samples will supplement, not replace, that verification.
