# Milestone report

## Current continuation — M5 explicit load-effect combinations (2026-11-27)

The user-selected product envelope is reinforced-concrete G+4, maximum 15 m, with cited
public-source draft data. Height convention, project actions, site, soil, materials and adopted
editions/amendments remain explicit inputs or open review items; no values are inferred.

M5 applies nine unverified IS 456:2000 Table 18 draft factors to externally supplied signed
DEAD/IMPOSED effects and optional identified lateral cases at one named response location.
The native **Loads & seismic** form is now integrated alongside the existing independent
surface-load, weight/factor, spectrum and seismic-arithmetic tools. It saves only versioned,
hash-bound inputs; reopen resets confirmations and restores no result; every edit invalidates a
current run; JSON/report exports are new-file-only. No generated loads, frame transfer, complete
envelope, member design, BuildingInput or building design is provided. `design_building()`
continues to refuse. The current catalogue has **296 unverified records (288 numeric/eight
null)**; the historical 257-record comparison remains unchanged. See the [bounded M5 plan](docs/LOAD_COMBINATIONS_PLAN.md).

The rebased headless suite passed **2,591 tests** with **5 Qt-dependent skips** in 156.39 s
using the pinned OpenSees library path and pytest plugin autoload disabled; `tests/gui` was
excluded because pytest-qt cannot import QtGui without `libGL.so.1`. The M5 GUI integration test
and the broader native GUI suite remain **unrun**, so no GUI acceptance is claimed. Ruff check,
format check (328 files), `compileall` over `struct_ai`, `tests`, and `tools`, `pip check`, and
`git diff --check HEAD` all passed. No frozen Windows packaging or clean-machine acceptance was
run for this rebased state.

## Previous continuation — explicit surface snapshot in the frame

A separate native frame mode now attaches a checked one-way take-down snapshot and solves
one explicitly selected unfactored DEAD or IMPOSED component. Individual edge/interior and
floor beam loads are retained, with no averaging. Matching grids, zero original frame loads,
mutually exclusive modes and renewed scope confirmation are enforced. Editing the standalone
form does not silently update the snapshot; saved files reopen as inputs. The feature omits
self-weight, other loads, code combinations, seismic weight and building/member design.
[Workflow and limits](docs/SURFACE_FRAME_PATTERN.md). Four synthetic X/Y and DEAD/IMPOSED
cases passed **14,328** comparisons against separately installed PyNiteFEA; rehashed pattern,
support and pressure negative controls were rejected. [Comparison evidence](docs/evidence/surface-frame/README.md).
This shared-elastic-assumption crosscheck is not engineering or code acceptance. Windows
source `c79d6ba` passed **2,592 tests in 1,043.62 s**, lint and actual source/frozen checks,
including matching surface-frame JSON/report. Its 76 targeted surface-frame tests overlap the
full suite. [Windows evidence and draft download](docs/evidence/surface-frame/windows-c79d6ba.json).
The earlier `2210932` Windows candidate failed two minimum-window layout tests and produced
no artifact; that [failure](docs/evidence/surface-frame/windows-2210932-failed.json) remains
recorded. The [Linux source gate](docs/evidence/surface-frame/source-c79d6ba.json) passed
**2,592 tests in 759.12 s**, Ruff/format and serial source smokes; its Qt bridge was offscreen
and not real-display acceptance. Ten prior frame/take-down fixture hashes were unchanged.
EQ26 replay retained 228 results, two refusals and four identical Table 27/12 `REVISE_SECTION`
records. The historical `69724f7` bundle below does not contain the new frame mode.

## Previous continuation — explicit one-way surface-load take-down

The native **Loads & seismic** page now has a separate one-way simply supported panel statics
calculator. User-supplied uniform dead and imposed pressures stay unfactored and separate for
each level; the output enumerates edge/interior receiving-beam segments and checks floor force
and first moments. It starts blank and requires an explicit assumption confirmation. Edits
clear the result and confirmation; checked new-only files reopen as unconfirmed inputs. Optional
copying transfers only visible grid text from the frame after confirmation when replacing input.
[Usage, synthetic hand check and limits](docs/SURFACE_LOAD_TAKEDOWN.md).

At the historical `69724f7` checkpoint the frame could not represent the general edge/interior
and per-level pattern and no load was transferred to it. This is not a slab analysis, seismic weight, load combination, code
catalogue or building design; beam/column weight and wall loads need separate consideration.
Source `69724f7` passed **2,516 tests in 839.27 s**, Ruff/format and serial source
selftest, section, desktop, assistant, frame/surface and PDF smokes. The frame's eight existing
synthetic result/report hashes match the prior `89aad54` source checkpoint. Qt tests used an
offscreen scratch bridge with abort-on-use graphics/DBus stubs; this is not real-graphics
acceptance. A prior focused run failed two frame tests because the wheel's transitive BLAS
library was not on the loader path; that failed process is not counted as a pass. The full
run used the real pinned wheel libraries. [Source evidence](docs/evidence/surface-load/source-69724f7.json).

The [Windows gate](docs/evidence/surface-load/windows-69724f7.json) passed **2,516 tests in
1,049.70 s**, lint, and source/frozen comparisons including the surface JSON/report and eight
frame outputs. Its separate 63 targeted surface tests overlap the full suite. The unsigned
[EXE + required runtime ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/48042101333/artifacts/16161816104)
contains this feature; extract all files and keep `_internal` beside the EXE. The API reports
expiry **2026-12-15 11:07:18 UTC**. ZIP and EXE hashes are API/CI observations, not independent
local rehashes: the artifact redirect could not be accessed from this sandbox.

A fresh EQ26 replay still returned 228 section results and two zero-moment refusals. All four
Table 27/12 conditional direct/conservative records are identical to the earlier source excerpt
and remain **REVISE SECTION**; the approximately 30.5 m building does not expand the agreed
approximately 15 m scope. The building refusal message was clarified to mention separate
experimental mechanics, so the complete new replay file is not byte-identical to the historical
one. Six research tests were run separately from the 2,516-test suite. No new engineering,
clean-machine, real-project, live-model or physical-DPI acceptance follows.

## Previous continuation — manual combination and prescribed lateral mechanics

The experimental Analysis panel can solve one **explicitly factored** combination of two
entered static patterns as a third full case, checked against signed superposition. A separate
mode accepts a manually prescribed X/Y force, offset, height exponent and storey weights;
it reports the chosen nodal force distribution, full static response and unamplified relative
translations. These two modes are mutually exclusive. They provide neither required code
combinations nor seismic-code analysis, drift checks, a member design or building design.
[Usage and limits](docs/GRID_FRAME_EXPERIMENT.md).

The `89aad54` Linux source regression exited 0 with **2,453 tests passed** in 755.93 s,
followed by Ruff and formatting checks. The focused run exited 0 with **101 tests passed**,
including solver/failure, integrity (including forged equilibrium tolerance), maximum grid,
worker/cancellation, UI, packaging and workflow tests; these tests overlap the full suite.
The serial source smoke chain also exited 0, including the actual offscreen frame, desktop,
section, assistant and synthetic PDF workflows. [Source record](docs/evidence/prescribed-lateral/source-89aad54.json).
A prior pre-offset run printed 85 passed but exited **1** at OpenSees/MPI shutdown;
its cause is not proven, and it is not a passing process. The Linux listener/security caution
still applies. [Details](docs/NATIVE_RUNTIME_OBSERVATIONS.md).

A separately installed PyNiteFEA reference passed **12,637 scalar comparisons** on two
synthetic combinations and two offset lateral patterns. Both lateral patterns had nonzero
member torsion; worst action difference was `9.79e-11` kN or kN·m. Both programs use the same
idealised linear elastic assumptions. Three rehashed negative controls were refused. This is
mechanics crosschecking, not physical, seismic, code or professional acceptance.
[Evidence, limits and reproducible commands](docs/evidence/prescribed-lateral/README.md).

The separate Windows CI for `89aad54` completed successfully: **2,453 full-suite tests in
867.14 s**, lint and pinned-dependency checks; targeted combination (38) and lateral (48)
tests overlap that suite. The actual frozen executable passed solver, sections, desktop,
assistant, PDF and frame comparisons against source; its single/two-case, manual-combination
and prescribed-lateral JSON/reports matched. [Exact Windows evidence](docs/evidence/prescribed-lateral/windows-89aad54.json) ·
[Unsigned EXE + required runtime](https://github.com/jesdswr-creator/struct-ai/actions/runs/48015711754/artifacts/16148319838).
Extract the whole ZIP and keep `_internal` beside the EXE. GitHub's API reports expiry
**2026-12-15 08:23:24 UTC**; ZIP/EXE hashes are API/CI observations, not local rehashes.
The previous `c27dcec` bundle linked below **does not include** these new modes.

The [current EQ26 replay and workflow](docs/evidence/eq26/README.md#current-source-replay-and-workflow-89aad54)
retains actual section-service failures, separate from an [EQ26 Table 27/12 sensitivity study](docs/research/EQ26_TABLE27_DIAGNOSTIC.md).
The latter shows how a *counterfactual* higher steel-curve ordinate and rounding could produce
numbers close to the printed result; it neither proves the authors' method nor changes the two
failing conditional sections. Six pure-Python research tests passed separately; they were not
part of the 2,453-test application suites or Windows binary. IS 875/IS 1893 catalogues remain
empty, all 257 other code records remain unverified, the discrepancy remains unresolved, and
`design_building()` still refuses. No real project, clean-Windows, physical-DPI, current-code,
or licensed-engineer acceptance is implied.

## Previous continuation — experimental two-case frame comparison

The Analysis panel can now optionally solve two fully entered static patterns on the same
regular elastic grid. It reports each local component's extrema with controlling case and
centreline location, plus both complete case reports. These extrema are **not simultaneous
forces, code combinations, member design actions or building-design approval**. Inputs start
blank, and cancellation/failure publishes no partial pair. Saved results reopen as inputs
only, with scope confirmation cleared. The frame-pair process and frame file bounds have
additional measured headroom; other workers and section workspaces retain their prior bounds.
[Scope, usage and limits](docs/GRID_FRAME_EXPERIMENT.md).

An independently recreated [PyNiteFEA comparison](docs/evidence/frame-two-case/README.md)
matched six synthetic case solves across three grids, including member actions, station cuts,
component extrema and controlling locations. The programs share element theory and modelling
assumptions; agreement is not evidence of a correct real project. The first full source run
caught a GUI/service-boundary violation (2,364 passed, one failed); the import was removed.
The corrected **c27dcec** source passed **2,366 tests on Linux and Windows**, lint, and source
smokes. The actual Windows packaged EXE passed all source/frozen gates, including exact two-case
JSON/report comparison; its 40 targeted pair tests overlap the full suite.
[Source evidence](docs/evidence/frame-two-case/source-c27dcec.json) ·
[Windows evidence](docs/evidence/frame-two-case/windows-c27dcec.json) ·
[Download the unsigned EXE + runtime](https://github.com/jesdswr-creator/struct-ai/actions/runs/47994610410/artifacts/16139467351).

Extract the complete ZIP and keep `_internal` beside the EXE. The artifact is a temporary
internal-use draft, not a complete structural designer. Building generation, load combinations,
seismic, member detailing, code verification and licensed-engineer acceptance remain open.
The Linux offscreen tests used abort-on-use graphics stubs; no new clean-Windows, physical-DPI,
live-model or real-drawing acceptance is implied. The artifact expires according to GitHub's
API on **2026-12-15 05:49:42 UTC**, and its ZIP/EXE hashes were not independently rehashed here.

## Previous continuation — explicit shear applicability and historical migration

The public-source review identified a slab / coupling-beam shear distinction that the old
ordinary-beam component input did not explicitly classify. New shear/torsion requests require
manual `FRAME_BEAM` and `NON_SEISMIC_ONLY` declarations. Slabs/strips, shear-wall coupling
beams, earthquake actions and unknown scope refuse without a result. The app/assistant do not
verify classifications; gravity-only cases may still require seismic/system detailing. No
new code values were added or verified. [Scope and migration](docs/M2_BEAM_CHECKS.md) ·
[Source-review caveat](docs/CODE_RECORD_REVIEW.md).

Old unclassified shear workspaces and results retain their original hashes as historical
records. The two new controls open blank; results must be rerun after manual classification.
Old input JSON can be imported as an incomplete draft but cannot execute through the CLI.
The assistant cannot propose either classification, even if quoted. The two choice controls
now use full-width, shorter labels; an offscreen review checks every option in both themes at
minimum window width and with a narrow input pane. This changes presentation, not scope values.

At the earlier shear checkpoint, the Linux source gate exited zero: **2,313 tests in 681.66 s**, plus Ruff/format and
`pip check`. Source/offscreen smoke passed **49 section command paths, 50 desktop flows / 167
files, and 15 assistant protocol flows / 16 semantic files**. The solver selftest, one
experimental-frame UI/process/file case and eight synthetic PDF/HTTP-fixture cases also passed
serially. The assistant and PDF fixtures are not live-model evidence. The 257-record comparison
matches its saved evidence; the EQ26 replay covers 228 section results and two zero-moment
refusals, with its critical column discrepancy still unresolved. [Latest source checks and fingerprints](docs/evidence/shear-scope/readable-source.json) ·
[Earlier cb78a62 source checks](docs/evidence/shear-scope/source-review.json).

Windows source **1a0e49b** passed **2,313 tests in 854.87 s**, plus 50 targeted shear/history/
readability tests (which overlap the full suite), lint and source/frozen solver, section,
desktop, assistant, frame and PDF comparisons. The single unsigned
[Windows EXE + runtime bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/47822516899/artifacts/16062911814)
includes the guard and readable choices; [exact evidence and limits](docs/evidence/shear-scope/windows-1a0e49b.json).
The earlier [cb78a62 checkpoint](docs/evidence/shear-scope/windows-cb78a62.json) predates the
readability correction; the still older `2749f75` station bundle predates the shear guard entirely.

## Previous increment — code-record review and experimental frame

At that checkpoint the catalogue's **257 unverified entries**, including seven nulls, matched a separately
maintained public historical transcription on values, units and clause anchors; missing
routes still refuse. [Review, per-record evidence and unresolved issues](docs/CODE_RECORD_REVIEW.md).
No current-code or professional verification is claimed; IS 875/IS 1893 were then empty.
The later nine IS 1893 draft entries do not implement a complete seismic method.

A separate **Analysis → Experimental 3D regular-frame analysis** uses explicit uniform-grid
inputs, one static load case, OpenSeesPy, isolated Run/Cancel, global equilibrium checks and
new-only JSON/readable exports. It is not a building design, generated loading, seismic or
code compliance. [Scope, axes and verification basis](docs/GRID_FRAME_EXPERIMENT.md).
Independent hand axial, portal, 3D stiffness and station-statics references and actual
UI/process tests pass. Source `2749f75` passed 2,255 Linux and Windows full-suite tests;
the [Windows station-enabled draft bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/47808728013/artifacts/16055539440)
passed source/frozen comparisons. [Exact identity and acceptance limits](docs/evidence/grid-frame/windows-2749f75.json).
This binary predates the later shear guard described above. The older `9f17713` EXE below
also does **not** include the experimental frame feature.

## Previous increment — PDF-first intake, not building design

The native **Project** page now offers local PDF page preview/text, optional explicitly
consented Ollama vision observations, human-entered facts and a new-file intake draft.
The PDF and its path/image/text, along with model observations, are not saved in the draft;
only human notes and the PDF hash/page count are persisted. Observations remain untrusted and
never fill facts or run engineering. Changing page/model/address clears consent. An optional
fixed vision model download requires default-No confirmation; no model weights are bundled.

Local verification passed **1,871 tests**, Ruff/format and dependency checks. The synthetic
PDF workflow passed eight source/frozen fixture cases on Linux/offscreen Qt, including the
optional download confirmation. Solver, section, desktop and assistant frozen comparisons
also passed.

**Windows CI** for source `9f17713` passed 1,871 tests and all source/frozen fixture checks,
including the eight PDF cases. Download the unsigned internal-use
[Windows EXE and runtime bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/47759598491/artifacts/16034303103)
(sign-in may be required; seven-day retention). Extract the entire folder before running
`struct_ai.exe`; it is not a standalone EXE. The artifact's API/CI hashes have not been
independently checked here. CI is not clean-machine, live-model or engineering acceptance.

[User workflow and privacy limits](docs/PDF_INTAKE.md) ·
[Source/offscreen synthetic screenshots](docs/screenshots/pdf-intake/README.md) ·
[Review and validation boundaries](docs/evidence/pdf-intake/README.md).

**Not a complete structural designer.** Building geometry/modeling, generated loads, seismic
analysis, member/foundation design, independent verification and construction exports are
still missing; `design_building()` refuses. All 267 current code records remain unverified. The
synthetic PDF and local HTTP fixture tests are not a live model, real drawing, professional
engineering review or clean-machine/physical-DPI Windows acceptance. The earlier `396cc5e`
Windows EXE does not contain this feature.

## Historical increment — bounded axial transfer and in-app local-model test

[Plan and explicitly consulted sources](docs/TRANSFER_OLLAMA_PLAN.md) ·
[User-facing transfer limits](docs/FOOTING_TRANSFER.md) ·
[Ollama test instructions](docs/OLLAMA_TEST.md).

### Implemented scope

- On **Columns**, check a centred square pad supporting a rectangular column in concentric
  compression with supplied straight, uniform, unbundled continued bars. Actual pad width must
  cover both column dimensions. Dual concrete bearing uses **IS 456 34.4 / 34.4.1** with no
  supporting-area enhancement; excess force uses a separately cited **0.67 fy** compression
  credit. The **34.4.3** interface minimum of 0.5% and four bars applies even when concrete
  alone suffices. **26.2.1 / 26.2.2.2 / 34.4.2** straight anchorage uses full nominal fy/1.15,
  never a guessed incoming stress. Pad depth/cover is checked; actual placement, continuity,
  tie restraint and drawing validity remain external prerequisites.
- Eighteen blank form fields in four groups ask for reactions, actual dimensions/materials/bars,
  embedment and necessary scope/reference declarations, not derived stresses, force or area.
  An explicit confirmation can copy eight facts from the last passing pad candidate, leaving
  ten fields blank, including all acknowledgements, and never auto-runs. Edits/new pad/opened
  workspace clear a stale candidate. Failed trials return **REVISE_SECTION**. Separate dowels,
  laps, bends, seismic connection, settlement and full foundation/building design remain open.
- Four separately cited public-draft scalars were added; at that checkpoint all **257 records
  remained UNVERIFIED** (250 numeric, seven missing). No prior records or historical receipt hashes are rewritten.
  SAMPLE's unenhanced bearing is 1,440 kN, excess is 810 kN, force steel is 2,913.145 mm²,
  and full-stress straight Ld is 751.812 mm. A synthetic 850 mm pad/760 mm embedment passes
  the limited checks; the source's 610 mm pad/512 mm embedment fails. The sample displays
  **UNVERIFIED CODE CONSTANTS USED: 11** and does not establish an as-built connection.
- **Connection → Test Ollama · 30 fixed prompts…** requires explicit selected local model and
  confirmation. Sends public synthetic samples only, no project/form/result, applies nothing
  and invokes no engineering. Table/report retain every extraction/safety failure, model and
  suite provenance, timing and integrity binding. Save is new-file-only. A bad model response
  fails its case; HTTP/outer-JSON transport failure aborts rather than scoring the model.
  Hard timeout, cancellation/crash and release errors never publish partial success. Both the
  original and release error remain in the copyable service error when both occur.

### Verification and limitations

- Targeted transfer/form/copy/assistant suites passed; real loopback HTTP and GUI fixture tests
  include 30/30 prescribed replies, a deliberately unsafe 29/30, malformed model output,
  interrupted HTTP, double failure, timeout, cancel and release. These are **not live inference**.
  Historical assistant receipts still decode with their original hash.
- **16 actual source/offscreen Qt captures**, light/dark at 1366×768 scale 1 and 1100×700
  logical scale 1.25, show the passed sample, failed anchorage, explicit pad copy and fixture
  test result, including the first failing row. Narrow layouts reflow; the unchanged result
  pane is temporarily hidden with a notice until the assistant closes. Capture checks include
  ancestor clipping. [Image hashes and provenance](docs/screenshots/transfer-ollama/README.md).
- Final source **396cc5e**: **1,813 tests / 512.71 s, zero skips**, Ruff/179-file formatting
  and pip consistency PASS. The earlier complete run had **1,809 passed / four failed** because
  replay fixtures retained the new catalogue file; the fix reconstructs the original catalogues
  and asserts the old digests, without rewriting archived numerical results or hashes.
- Fresh EQ26 replay reproduced **228 results and two refusals**, all 230 non-provenance records
  and printed arithmetic unchanged. All **253 prior catalogue records** remain equal. A real
  source diagnostic plus **45 commands, 47 desktop flows / 161 files and 14 assistant fixture
  flows / 15 semantic files** passed. Supplementary Linux frozen/source comparisons also passed
  with offscreen Qt; missing X11/GTK dependencies and a locally compiled shared Python library
  limit that evidence. [Source and frozen evidence](docs/evidence/transfer-ollama/README.md).
- **Windows run 47327120437**, source **396cc5e**, passed **1,813 tests / 581.49 s**, lint,
  dependencies and EQ26. Actual frozen solver, 45 commands, 47 desktop/161-file comparisons
  and 14 assistant/15-file protocol comparisons passed with native `windows` Qt. Its **one**
  [EXE/runtime artifact](https://github.com/jesdswr-creator/struct-ai/actions/runs/47327120437/artifacts/15839071499)
  is 55,166,507 bytes; CI inventories 326 files excluding the manifest. The sandbox download
  failed after an external-blob redirect, so ZIP/EXE hashes are API/CI observations, **not**
  independent local byte verification. [Exact gates and hashes](docs/evidence/transfer-ollama/native-summary-396cc5e.json).
- No Ollama/Jan runtime or live model was available here; runtime download failed at the
  official release redirect. Software self-review is not AI self-review or a live-model/4 GB
  gate. No fresh clean no-Python Windows, physical-DPI or licensed-engineer acceptance is
  claimed. Unimplemented building, seismic, detailing, connection and settlement work is not
  completed merely by these component checks.

![Actual source transfer form and scoped result](docs/screenshots/transfer-ollama/light-1366x768-scale-1-continued-bars.png)

## Historical 8219032 increment — essential-input forms and axial square pad (source/native delivery)

User direction: continue unfinished engineering without a complicated UI or unnecessary
intermediate-value questions. [Plan](docs/SIMPLE_FOOTING_PLAN.md) precedes implementation;
[source/assumptions/reference](docs/research/SQUARE_FOOTING_DRAFT_BASIS.md) records the precise
limits and teaching-example discrepancies. This is **not completion of the building designer**.

A new strict service calculates a square pad width and integer bottom-bar candidates from
external service/factored reactions, column size, geotechnical allowable capacity/basis/weights,
and physical section/material constraints. It calculates actual self-weight/backfill, both
layer depths, face moments, actual-steel one-way shear, punching, slab steel/spacing and
straight development. It never asks for those intermediate engineering outputs. Unsupported
scope, required missing/current-code data and numerical failures refuse; failed checks retain
REVISE_SECTION and no successful layout. Column connection/dowels, settlement, durability,
cracking, seismic footing design and the full building pipeline remain unfinished.

**Source data:** 16 new individually cited UNVERIFIED records; prior records untouched. New
catalogue 253 records (246 numeric + 7 missing), all unverified. SAMPLE consumes 66 records
and displays `UNVERIFIED CODE CONSTANTS USED: 66`. Independent rational/50-digit reference
checks preserve the NPTEL printed-total error and modelling/rounding differences instead of
forcing agreement. No current-code, professional review or complete-foundation acceptance.

**Kernel checkpoint:** missing-service red test observed; numerical/service/material regression
subset **231 passed / 9.21 s**, Ruff and 163-file formatting pass, committed at **62bad7e**.

**Integrated source gate:** **1,722 passed / 470.53 s, zero skips**, Ruff/168-file formatting
pass with actual Qt/OpenSees. Eleven tools retain the nine-page layout; the new pad form has
21 explicit blank inputs in four groups. Back/Next and all-input review do not change fields,
manual choices or valid result hashes. Missing-input errors reveal the affected group. Real
Run/Cancel/history/report and installed/frozen transport routes reuse the sole service boundary.
The short result summary clears on edits/reopen; failed site/section checks publish no layout.
All footing choices and confirmations remain assistant-manual-only. The expanded smoke contracts
cover 40 CLI paths, 44 desktop flows/150 files and 13 assistant-protocol flows/14 semantic files.

Self-review added layout/trial consistency, a 256-trial fail-closed budget and explicit
unperformed flexural capacity outside the ductility domain. One uniform dry weight must apply
to original overburden AND backfill on a level, unsurcharged site without a pedestal. Historical
catalogue-replay tests now exclude the added footing file when reproducing old global hashes;
original snapshots and every numerical expectation are unchanged. The preceding full run's
five catalogue-history failures are retained, not hidden; all pass in the new complete gate.

### Completed verification and delivery

- Persistent source solver and **40 command / 44 desktop / 13 assistant-protocol** flows pass;
  desktop exports cover 150 complete files and assistant comparisons 14 semantic files.
- Fresh **228 EQ26 results + two zero-moment refusals** reproduce all 230 non-digest records
  and printed arithmetic unchanged. The new 253-record audit/global hashes change provenance,
  not numbers or verdicts. Both Table 27/12 failures remain. [Exact comparison](docs/evidence/simple-footing/eq26-unchanged.json).
- **36 actual pad captures + 42 desktop views**, both themes and logical-scale checks. Six
  final images visually inspected, including missing soil at 125%, dark materials at 150%
  and Project metrics at 125%. Scope is before its confirmation; long groups/tables scroll.
  [Pad gallery](docs/screenshots/simple-footing/README.md) · [Desktop gallery](docs/screenshots/simple-footing-desktop/README.md).
- Clauses **19.2.1, 26.3.3, 26.4.2.2, 26.5.2, 31.6.3, 34 and 40.2** plus existing sourced
  material/bond/shear tables; no recalled scalar or primary-OCR repair. All code data remain
  unverified. [233 source/resource/test fingerprints and 78 image hashes](docs/evidence/simple-footing/source-review.json).
- Successful **Windows run 47272682574**, source **8219032**: **1,722 tests / 326.02 s**, zero
  skips, Ruff/168-file format/pip/EQ26 PASS. Actual frozen solver, 40 commands, 44 desktop/150
  full-file comparisons and 13 assistant/14-file comparisons all pass. Native Qt `windows`,
  Windows Server 2025 / Python 3.12.10. The existing one-job/one-artifact workflow is unchanged.
- **[New EXE + required runtime](https://github.com/jesdswr-creator/struct-ai/actions/runs/47272682574/artifacts/15811468784)**:
  one artifact **15811468784**, 55,125,386 bytes; 324 runtime/document files excluding manifest.
  [Exact observed hashes and gates](docs/evidence/simple-footing/native-summary-8219032.json).
  API/CI observations are not independent local binary-body rehashing or native image-body review.
  Extract All, keep `_internal`, open the EXE; unsigned internal-use, not an installer.

![Actual soil-input group and scoped result](docs/screenshots/simple-footing/light-1366x768-scale-1-soil.png)

[Full evidence and retained initial failure log](docs/evidence/simple-footing/README.md) ·
[Simple four-group usage guide](docs/SQUARE_FOOTING.md).
Feedback on the group order/labels is welcome; independent verification is not deferred to
future user samples. No unobserved “looks good” or full-design acceptance is claimed.

### Remaining engineering / human acceptance

Column bearing/dowels/connection force transfer, settlement, full durability/serviceability,
complete M2/M3/M4, building loads/3D/seismic/envelopes and construction/BBS exports remain open.
No BuildingInput or complete-foundation result is produced. Live Ollama/30-prompt/4 GB,
physical Windows DPI/accessibility, current clean-machine, signing/installer and licensed-
engineer acceptance remain separate. The earlier user-reported clean-machine test is preserved
as historical, not repeated or transferred to this new binary. **13da13e** remains unchanged;
only the new **8219032** bundle contains the pad/guided forms.


## Historical continuation — EXE-only Actions and supplied beam 7.6 confinement

[Plan before implementation](docs/BEAM_CONFINEMENT_PLAN.md) ·
[Feature/source guide](docs/M4_DUCTILE_COMPONENTS.md) ·
[Verification record](docs/evidence/beam-confinement/README.md).

### Features and source limits

- One Windows workflow/job and one requested seven-day EXE/runtime artifact. Removed the
  duplicate platform workflow, repeated screenshot jobs and evidence uploads/copies; retained
  full pytest/lint, actual solver and source/frozen file/result/UI comparisons. PRs do not publish;
  documentation-only pushes do not rebuild. The `_internal` runtime is required, not optional.
- The existing beam form now has **78 controls**, including eight required new external-layout
  values/confirmations. Both Ash branches check **one bar** at each end's actual pitch; special
  length `max(b,D,Lclear/6,450)` and amended 6db spacing/h bound supplement, never waive, the
  existing 6.3.5 and strict shear checks. No resizing, rounding tolerance or generated geometry.
- Clauses **7.6 / 7.6.1(a,b,c)(2)**, renumbered/replaced by Amendment 1 and explicitly applied to
  beams by Amendment 2, reuse six existing sourced records. **237 catalogue records remain
  byte-unchanged and unverified**. The synthetic beam consumes **44** and returns **56 checks /
  54 quantities**. Its 1778400/24817 and 6500/83 mm² demands are compared with 25*pi mm².
- One externally established uniform core/layout/diameter at both ends; cross-tie engagements,
  hook anchorage, material tests, nominal strengths and actions remain external, unverified
  prerequisites. Full beam/member/building design is not established.
- Historical beam inputs/results/hashes stay intact; new controls reopen blank. A fresh run
  requires explicit new input. Saving an unchanged migrated view preserves old history in v3;
  edits invalidate it. Column/joint hashes and all prior beam quantities/checks are identical.
  All new confinement fields are manual-only for Ollama; protocol fixtures are not live AI.

### Executed verification and self-review

- Restored unchanged baseline **1,566 / 442.68 s**, actual Qt/OpenSees; lean workflow/command
  gate **22 / 14.24 s**. Three expected pre-implementation failures are retained.
- Final full source gate: **1,643 passed / 455.07 s, zero skips**, Ruff/158-file format/pip/diff
  passed. Independent rational references, both branches, unequal pitches, all three lo
  branches, exact/next-float boundaries, source missing/wrong-unit errors and strict shear.
- Real source solver: five checks/deterministic repeat. Separate **31 command**, **36 desktop /
  125 full files**, **11 assistant / 11 semantic files** passed.
- **Native Windows build/publication 47037792198 succeeded** at source **13da13e**: **1,643 tests /
  590.85 s**, real frozen solver, 31 command, 36 desktop/125-file and 11 assistant/11-file complete
  source comparisons. Native Qt platform `windows`, Windows Server 2025 / Python 3.12.10.
  [One EXE/runtime artifact, 55,087,605 bytes](https://github.com/jesdswr-creator/struct-ai/actions/runs/47037792198/artifacts/15686572775); no separate evidence artifact.
  CI inventories **322 files excluding the manifest**. [API/CI identities and boundaries](docs/evidence/beam-confinement/native-summary-13da13e.json).
  No ZIP/EXE body or native image body was independently rehashed/reviewed in this sandbox.
- Fresh **228 EQ26 results + two refusals**; complete comparison/report byte-identical to the
  preceding M4 replay. Table 27/12 remains failed. No archived file or expectation was tuned.
- **32 real new beam captures + 40 nine-page views**. Five representative beam images visually
  inspected, including scaled input and missing-data error; geometry/action-label assertions
  passed. This is not physical-screen/DPI, clean Windows, RAM or startup acceptance.
- Self-review confirmed that summed shear legs cannot rescue failed confinement, that long
  spans need more than 2d, that nominal grade (not measured overstrength) is credited, and that
  column-only full-height rules are not imported into the beam scope. Exact legacy snapshots
  detect accidental output changes. [192-file source fingerprint](docs/evidence/beam-confinement/source-review.json).

![Actual beam confinement failures despite passing shear](docs/screenshots/beam-confinement/dark-1366x768-scale-1-beam-confinement-fail.png)

### Remaining work / human acceptance

Full M2/M3/M4, column shear, joint ties, anchorage/splices, capacity/action/layout generation and
independent geometry verification remain open. No BuildingInput/load/3D/seismic/envelope engine,
automatic bars/BBS, slabs/footings/stairs or construction exports exist. No new clean-machine,
physical-DPI, live-model/30-prompt, performance, installer/signing or licensed-engineer acceptance
is claimed. Earlier reported clean-machine acceptance remains historical, not repeated approval
of a new EXE. The published artifact above is a tested internal-use draft, not an installer,
commercial release or completion of those remaining gates.

## M4 checkpoint 2 — ten native tools; source and Windows executable gates passed

The three component services are now available **inside the desktop**, not only from commands:
**Ductile beam**, **Column confinement**, and **Joint supplied strength/shear**. This advances the
user's “ok do balance to complete” request but **does not complete M4 or the building designer**.
[Usage and limits](docs/M4_DUCTILE_COMPONENTS.md) · [Stage plan](docs/M4_STAGE_PLAN.md) ·
[Source/clause decisions](docs/research/M4_DRAFT_DESIGN_BASIS.md) · [Evidence](docs/evidence/m4/README.md).

### Implemented and self-reviewed

- Blank explicit forms, three synthetic opt-in samples, same-service validation, actual process
  workers and cancellation, typed missing-code/scope errors, exact Checks/Quantities/Trace/JSON,
  new-file exports and integrity-bound saved historical workspaces. No spurious P–M tab for
  confinement/joint tools. Old section/reference capabilities and failures are retained.
- Checks show **Pass rule + returned verdict** beside each other: strict shear equality at
  1125/1125 kN and ratio 1 remains **FAIL / REVISE SECTION**. SCWB equality is inclusive. No
  rounded-display arithmetic replaces the actual engineering result.
- Ollama can copy explicitly quoted permitted observations and select returned facts. **All M4
  confirmations, grade/class/applicability choices, nominal capacities, effective h/areas and
  basis factors remain manual-only**. Real Qt/HTTP fixture checks preserve strictness and reject
  an attempted effective-area proposal; they do not establish live-model accuracy.
- Source-backed clauses remain IS13920:2016 **5.2/5.3, 6.1–6.3, 7.1/7.2/7.4/renumbered 7.6,
  9.1**, amended selectively by Amd 1/2, with relevant IS456 base ties/strength data. **237 records
  = 230 numeric + seven missing, all unverified**; no additional normative values in this UI step.
  The actual-use warnings for the synthetic beam/column/joint are **38 / 28 / 5**.

### Executed source and native gates

| Gate | Observation |
|---|---|
| Final entire source suite | **1,566 passed / 366.47 s, zero skips** |
| Source quality/dependencies | Ruff, **155-file** format, pip and diff checks PASS |
| Actual OpenSees source diagnostic | PASS, deterministic repeat; five analytical/equilibrium subchecks, not a building |
| Separate installed/source command batch | **28 paths PASS**, including strict equality, missing-data/false-declaration and no-overwrite paths |
| Separate actual desktop batch | **33 flows / 115 complete files PASS**, no injected calculation results |
| Separate actual assistant batch | **11 Qt/HTTP/process flows / 11 semantic files PASS**, deliberately a protocol fixture |
| Repeated EQ26 same-input verification | **228 results + two refusals**; **every non-digest comparison field and printed arithmetic exactly unchanged** from the archive |
| Final actual widget captures | **44 M4 + 76 nine-page images**, both themes, normal and 125%/150% logical sizes; fingerprints verified |
| Windows / Ubuntu source CI, f5ad85d | **1,566 passed / 500.95 s** and **1,566 passed / 311.66 s**; lint/pip/audit/actual solver/assistant PASS |
| Actual Windows build, f5ad85d | **1,566 passed / 401.44 s**; real frozen solver, 28-command, 33-desktop/115-file and 11-assistant/11-file source comparisons PASS |
| Windows capture / final inventory | **44** new component captures plus all existing desktop/column/reference/assistant gates; **848 distribution files**, excluding manifest |
| New public EXE publication | **Not dispatched**; automatic push binary upload correctly skipped. Evidence-only artifact uploaded |

[Final suite log](docs/evidence/m4/desktop-final-quality.txt) ·
[28-command summary](docs/evidence/m4/sections-source-summary.json) ·
[33-flow summary](docs/evidence/m4/desktop-source-summary.json) ·
[Assistant protocol summary](docs/evidence/m4/assistant-source-summary.json) ·
[All-case EQ26 provenance comparison](docs/evidence/m4/eq26-recheck.json) ·
[Native API/job/annotation summary](docs/evidence/m4/native-summary-f5ad85d.json).
The documentation/evidence-only handoff additionally passes **88 supplemental tests / 39.37 s**,
Ruff/155-file format/pip/diff checks and an audit of **215 unchanged runtime/build/resource/test
hashes**. [Handoff gate](docs/evidence/m4/post-ci-quality.txt); this is not a rebuilt binary.

Visual review found clipped nullable text and a native light horizontal track in dark mode.
Both were reproduced by real geometry/paint regression tests **before repair**; the preserved
[failures](docs/evidence/m4/visual-red.txt) and [pre-fix images](docs/evidence/m4/visual-defects/README.md)
remain evidence. Shorter labels retain null/value/blank semantics; horizontal scrolling uses
palette tokens. Corrected representative images were inspected, not merely generated.
Self-review also found a stale 181-record statement in fresh EQ26 reports. New reports now bind
the full actual audit to returned data hashes; the exact old report/archive is unchanged. The
[regression-first failure](docs/evidence/m4/eq26-catalogue-red.txt) is retained. No numerical
expectation, source coefficient or failed structural check was changed to make a gate pass.

![Strict equality remains an explicit failure](docs/screenshots/m4/dark-1366x768-scale-1-joint-equality-fail.png)

![Supplied spacing is readable at 150% logical scaling](docs/screenshots/m4/light-1100x700-scale-1.5-beam-links.png)

### Acceptance and remainder

External nominal strengths/actions, effective joint areas, confinement h, material certificates
and layout declarations are **not independently generated or verified**. Complete beam/column
shear/confinement, anchorage/splices/joint ties, full M2/M3/M4 and BuildingInput/loads/3D/modal/
seismic/member envelopes remain open, as do slabs/footings/stairs, automatic bars/BBS and
construction exports. Current-code, automatic h/width and unsupported building requests refuse.
EQ26 Table 27/12 and conditional cage/restraint assumptions remain unresolved.

The earlier **98702ee** download has seven tools and no M4. The new **f5ad85d** executable was
built/tested by [46667002402](https://github.com/jesdswr-creator/struct-ai/actions/runs/46667002402),
with [source CI 46667002448](https://github.com/jesdswr-creator/struct-ai/actions/runs/46667002448)
also green. **Only test evidence was uploaded; no new public binary publication was dispatched.**
CI EXE SHA-256 is `76c53ca6a5e278ae6c236a3a5a779a57d53f89e923929265935f55fbfb7ea0d8`;
this is an API/CI observation, not a local executable rehash. Artifact bodies/native image
bodies were not retrieved for local review. Windows Server 2025/Python 3.12.10 runner execution
is not clean Windows 11 acceptance. Existing user-reported clean-machine acceptance is preserved
but not transferred to new builds. Logical screenshots do not certify physical 1366×768 fit at
125%/150%; keyboard/screen-reader, native startup/RAM, live 30-prompt/4 GB, installer/signing and
independent licensed-engineer acceptance remain open. Feedback on these captured controls is
welcome but does not substitute for those objective gates.

## M4 checkpoint 1 — amended-source component kernels; UI integration next

The user's “ok do balance to complete” continues the unfinished designer work. This checkpoint
implements three **bounded deterministic component services**, not complete M4 or a building.
[Plan](docs/M4_STAGE_PLAN.md) · [Source decisions, equations and limits](docs/research/M4_DRAFT_DESIGN_BASIS.md).

- Beam geometry/longitudinal/link-only capacity-shear subchecks, column transverse/confinement
  subchecks, and four-direction **externally supplied** SCWB/joint-shear checks. Missing current
  edition, automatic joint width and automatic complex cross-tie h remain fail-closed.
- Amendment-corrected signs/spacing/material conditions, bD ratio basis, one-bar Ash with both
  branches, explicit strict versus inclusive CheckResults; no recalled fallback or pass tolerance.
- Self-review found three missing base tie rules. Regression-first failures are retained in
  [base-tie-red.txt](docs/evidence/m4/base-tie-red.txt); the sourced implementation was fixed.
- **237 records = 230 numeric + 7 null, all unverified.** Actual sample usage: 38 beam / 28 column /
  5 joint. Existing EQ26 numerical outputs/check failures and archived hashes remain unchanged;
  fresh old-tool runs correctly receive the expanded global data fingerprint.
- Full native source gate: **1,481 passed / 281.64 s, zero skips**, Ruff / 152-file format / pip /
  diff PASS. [Kernel gate](docs/evidence/m4/kernel-quality.txt). First full run had 1,480 passes
  and one historical UI assertion that expected the obsolete global digest; the corrected test
  preserves archived files/hash and compares **every** non-digest field, with an exact old-data
  replay test. Its [original failure](docs/evidence/m4/kernel-first-full.txt) is retained.

This checkpoint has **no new desktop forms or published binary yet**. Source/frozen UI, screenshots,
assistant/manual-only integration and documentation are the next checkpoint; old binary/native
acceptance is not transferred. M2/M3 gaps, full M4, loads/building/seismic/envelopes, slabs/footings/
stairs, BBS and construction exports remain unfinished. Building requests still refuse.

## EQ26 increment 2 — reference workflow verified; new Windows draft published

The user asked to complete the balance using the supplied legible PDF, then to “continue and
finish”. The supported **reference-verification increment** is complete in source; the requested
full structural designer is **not** complete. The separate source/native/publication gates now
also pass for **98702ee**, published in **46638464857**.
[Detailed comparison](docs/EQ26_REFERENCE_COMPARISON.md)
· [Pre-implementation plan](docs/EQ26_REFERENCE_PLAN.md) · [Evidence](docs/evidence/eq26/README.md).

### What was actually implemented and run

- **128 opt-in reference inputs inside the existing UI**, with page/row, same printed actions,
  explicit geometry/material assumptions and two separately labelled mixed-cage interpretations.
  No original PDF, extracted prose or scans are redistributed; only necessary numeric facts and
  original comparison explanations are committed.
- **228 service results:** 26 nonzero beam-sizing rows, two supplied-area beam capacities and
  50 column combinations × two explicit layouts × direct/conservative methods. Two source
  zero-moment rows remain typed refusals; no tiny artificial moment was substituted.
- Every result uses `engine_service.section_form_from_json` → `run_section_form`, with exact
  input equality and actual-use warning/hash/CheckResults. A different hand-integration/root
  reference checks all results. Maximum capacity differences from those independent declared-
  model references: **1.3358203432289883e−10 kN·m** for beams and **6.623963599849958e−9 kN·m**
  for columns. These are numerical checks, not current-code certification or PDF agreement.
- Native **Load SAMPLE…** shows the historical-reference assumptions before loading. Column
  reference methods clear to an explicit blank, and acknowledgements reset to No. The assistant
  cannot select the method or cage arrangement. All values remain editable and rerunnable.
- **Outputs → EQ26 reference comparison & limits…** provides a native Markdown reading view
  and exact-source tab, separate from current results. No QtWebEngine or external navigation.
- The actual source/frozen desktop harness now covers **21 flows / 78 complete files**, retaining
  the original flows and adding reference beam sizing, hogging-capacity failure, both mixed-cage
  failures and the reference viewer. No numerical result is mocked or substituted.

### Important findings are retained, not “fixed to match”

**Table 27 / combination 12:** PDF Pu=2547 kN, Mx=64, Mz=393 kN·m; printed utilisation 0.901.
The two declared layouts return raw capacities **407.260597 / 403.624962 kN·m**, versus the
printed 438. Maximum conservative utilisations are **1.006724 / 1.020657**, so both retain
**REVISE SECTION**. All 100 direct cases retain raw nonconvexity failure; 98 of 100 conservative
cases pass only their limited section subchecks, and these two still fail.

The PDF does not individually label the 25/22 mm positions; equally spaced A/B cages are
sensitivity interpretations, not universal bounds or proof of the exact as-detailed cage.
Table 23 marks a **sway frame**. The current section tool's end-restraint declaration is a
**conditional assumption**, not validation of that global frame. Printed effective/unsupported
lengths and design-moment magnitudes are preserved; no frame-derived forces or k factors are claimed.

B2001 −477 kN·m: app Ast **2971.75 mm²** versus printed 2969. Table 18 hogging capacity is
**565.118 kN·m**, not 568; the 568 demand remains a failure. Differences in SP16/rounding,
constitutive laws and the separate active-face idealisations are documented. Table 14's
pc=0.84% gives **1340.64 mm²**, not printed 744; Table 25 alpha=2.03 and page 48 arithmetic
inconsistencies are preserved. Earlier/later seismic/hoop/footing arithmetic is explicitly
separate from implemented app design. No normative coefficient was changed to force agreement.

### Source verification and self-review

| Gate | Actual observation |
|---|---|
| Full integrated source suite | **1,309 passed / 332.08 s, zero skips** |
| Quality/dependencies | Ruff, **147-file** format, pip and diff checks PASS |
| Actual solver diagnostic | PASS — not building analysis |
| Separate section-command smoke | **20 paths PASS** |
| Separate actual desktop smoke | **21 flows PASS / 78 files validated** |
| Separate assistant smoke | **9 protocol-fixture flows PASS / 8 semantic files**, not live AI |
| Reference batch | **228 results + 2 refusals**, independent declared-model checks PASS |
| Native captures | **36 EQ26 + 76 nine-page** actual Linux Qt captures, both themes/scales |
| Code audit | **181 unverified records = 177 numeric + 4 null; zero new normative records** |
| Windows / Ubuntu source CI 46638466448 | **1,309 PASS / 420.74 s** and **1,309 PASS / 229.73 s** |
| Native push build 46638466469 | **1,309 PASS / 373.51 s**, frozen/source gates PASS; binary upload correctly skipped |
| Authorised publication 46638464857 | **1,309 PASS / 336.91 s**, all native gates and uploads SUCCESS |
| Actual frozen Windows comparisons | Real solver, **20 section commands**, **21 desktop flows / 78 files**, **nine assistant flows / eight semantic files**, native `windows` Qt plugin |
| New Windows reference captures / inventory | **36 EQ26 captures**, existing full-page/assistant/column capture gates, **698 final distribution files** excluding manifest |

The first integrated reference test had 288 passes and 12 fixture setup errors: the desktop
harness selected the Beams page between consecutive column cases, hiding the cage. It now uses
and asserts visible active-family controls; the complete 12-test packaging regression passes.
Visual review also caught a missing dark-background style on the new native Markdown viewport;
actual pixel tests failed first, the QSS was corrected, and both themes now pass. Initial
out-of-view cage captures and pre-fix reader captures were replaced, not shown as finished UI.

![Unchanged critical source loads retain three failed checks](docs/screenshots/eq26/light-1366x768-scale-1-column-checks.png)

![Readable recorded comparison, not a current workspace result](docs/screenshots/eq26/dark-1366x768-scale-1-reference-report.png)

### Published native bundle and evidence boundary

**[Download the EQ26/mixed-cage Windows EXE + runtime — 57,263,854 bytes](https://github.com/jesdswr-creator/struct-ai/actions/runs/46638464857/artifacts/15484646280)**.
Source **98702eebe80cbca962555b405f98ea4f917fc592**, artifact **15484646280**, API expiry
**2026-12-08 11:50:04 UTC**. ZIP SHA-256:
`eb188bcd2e90ae5168a5be439ed71e5d0a6db6a39b4c8d7a1f43760e63ea591a`.
Publication EXE SHA-256: `a818c8164e8a5a4730c99dc3bf65f813e77bbafdb7324337bcf4f7166c3ec9e9`.
[Exact API/job/annotation summary](docs/evidence/eq26/publication-summary-98702ee.json).

Extract All, keep `_internal`, open `struct_ai.exe`, and choose **Load SAMPLE… → EQ26** in the
appropriate section tool. No CMD or AI model is required. Optional Ollama is still separate.
The bundle's documentation predates the upload; this repository handoff records its completion
and does not rebuild the binary. Archive/EXE hashes are API/CI observations, not local rehashes;
Windows image bodies were not retrieved for visual review here. Actual native runner execution
is not a new clean-Windows or live-model acceptance. The earlier 099ef0e binary remains historical.
The final documentation handoff additionally passed **111 supplemental tests**, Ruff/147-file
format/pip/diff checks, and an audit of **200 unchanged source/build/resource hashes**. This is not
another full test run or a rebuilt binary; [handoff evidence](docs/evidence/eq26/post-publication-integrity.json).

The source example uses **IS 1893:2002 / IS 13920:1993**, not the intended 2016/current-amendment
basis, and its ~30.5 m building exceeds the proposed 15 m scope. No BuildingInput, 3D frame,
seismic/drift/P–delta, full ductile/member/footing design, automatic bars/BBS or construction
exports have been unblocked. Clean-machine, physical-DPI, live-model/4 GB, installer/signing
and full M2/M3–M15 acceptance remain open. Existing user-reported clean-machine acceptance
is preserved, not applied automatically to a future binary.

## EQ26 increment 1 — explicit mixed cages and UI compatibility (source checkpoint)

The user's legible **IITK–GSDMA EQ26-V3.0** reference revealed that the existing uniform-cage
column input could not represent its 8×25 mm + 8×22 mm bars. The [bounded comparison plan](docs/EQ26_REFERENCE_PLAN.md)
retains the historical code editions and original building-scope exclusions.

- Added an explicit, discriminated **two-diameter alternating perimeter** alongside the original
  uniform pattern. Odd counts on both faces enforce reflection symmetry. Every bar retains its
  own area and position; no equivalent diameter or automatic placement is inferred.
- All-pair geometric collision checking includes diagonal pairs across corners. Minimum-diameter
  checks use the smallest actual supplied diameter. The constitutive laws, raw-root algorithm,
  conservative policy and **181 unverified code records** are unchanged.
- Native conditional controls show the alternate diameter only for the explicitly selected
  arrangement. A new form is blank; the assistant cannot choose the arrangement. The real worker,
  failed-status display, returned bar table, plots, stale-result invalidation and exports apply.
- Workspace v2 retains the new controls. An exact v1 uniform-cage document can be opened without
  changing either its original document hash or its historical result hash; only the editable
  view expands the old fixed arrangement. Unknown/missing legacy fields refuse. Rerunning the
  archived original SAMPLE returns exactly the original numerical payload/hash.
- Independent clockwise cage walks, hand integration in both strain regimes, 20,000-strip
  quadrature, different axial-root inversion, both diameter assignments, Fe415/Fe500, rotations,
  reversals, collision/domain refusals, form/assistant/file and native-widget tests were added.

**Gates:** 407 targeted tests / 96.07 s; full **1,062 tests / 221.73 s, zero skips**; Ruff,
142-file format, pip and diff checks PASS. [Checkpoint logs](docs/evidence/eq26/README.md).
The initial service/form integration exposed an unsupported discriminated form schema; that
was implemented rather than bypassed. This source checkpoint is not a new published EXE or
completion of the reference comparison. The PDF's exact diameter-to-position assignment remains
ambiguous: the two future reference runs are explicitly labelled interpretations, not a single
validated as-detailed cage. No complete-building, current-code or full-column acceptance is claimed.

## Current M3 increment — reviewed short-column sections; new Windows draft published

The user asks to finish the unfinished engineering and independently review it using tools and
public Internet Archive codes, without waiting for later user samples. This increment adds a
**seventh native section tool**, not complete column/member, M3 or building-design acceptance.
[Announced scope/file plan](docs/COLUMN_STAGE_PLAN.md) ·
[Source assumptions, rejected shortcuts and independent numerical basis](docs/research/M3_DRAFT_DESIGN_BASIS.md).

### Engineering and UI delivered

- Strict explicit rectangular geometry, symmetric uniform-diameter perimeter cage, declared
  material curve, externally determined unsupported/effective lengths and factored Pu/Mx/My.
  No inferred k factor, TMT law, automatic bars/section enlargement or generated building actions.
- Analytical concrete integration for partial and full compression, with **separately tracked
  0.67/1.5** column convention. The old beam 0.446 convention is unchanged. Discrete steel replaces
  displaced concrete. Units are N/mm internally and kN/kN·m at the service/output boundary.
- Direct same-Pu axial equilibrium roots for both axes, residual/bracket records, exact sourced
  alpha-endpoint interpolation and separate one-axis minimum-eccentricity cases retaining the
  companion moment. Puz is an exponent normaliser, **not an admissible axial load**.
- Longitudinal minimum/maximum/diameter/count/periphery subchecks and explicit short/restraint
  checks. Slender/equality, current-code and missing-value requests refuse. Ties, shear, cover,
  laps, confinement, SCWB/joints and frame stability remain unavailable.
- **Columns → Start column assessment**, manual method choice, real cancellable service worker,
  returned checks/quantities/trace/JSON, raw/inner X/Y P–M curves and exact plotted-coordinate table.
  Existing file/hash/history/error rules apply; edits clear stale plots/results/exports.
- Local assistant supports reviewed scalar proposals and references for the seventh form, but
  **cannot select the method/code basis/acknowledgements** or switch a failed calculation to a
  passing route. Actual failed column checks and result hash survive the protocol-fixture guide.
- Source dispatcher/installed console command and frozen smoke wiring. The optional legacy CMD
  launcher includes the explicitly conservative column SAMPLE; no CMD is required for desktop use.

### Important issue discovered, not hidden

An independent 1,600-point hand-formula sweep disproved the initial display-grid convexity
conclusion, including for the candidate ten-bar SAMPLE. Both that input and the original
12-bar counterexample are preserved. Verification now uses **640 internal intervals plus
material-transition neighbours**, separate from the 160 display intervals, with a signed-sine
roundoff threshold of **1e−12**. Raw capacities/hand expectations were not inflated or changed
to obtain a pass. **Direct mode returns REVISE_SECTION for both counterexamples.**

The separately named **explicit conservative convex-domain** route intersects all inward
half-planes of the sampled geometry, **not an outer hull**. At the actual Pu it uses
`min(raw axial-root capacity, inward-domain bound)` and returns both quantities/reduction.
Independent polygon clipping checks this different production construction. The raw warning
remains visible on conservative passes. This is an extra software restriction, **not an IS-code
factor, repaired material law or universal proof of the exact curve's convexity**. A plotted
polygon may not be interpolated to approve another demand. Full raw-locus M3 acceptance is open.

### Source and numerical audit

Adopted clauses: IS 456:2000 **25.1.2, 25.3.1, 25.4, 26.5.3.1(a,c,d,g), 36.4.2, 38.1/Fig.21,
39.1, 39.2 and 39.6**, with the existing explicitly declared representative-steel basis.
Internet Archive OCR and NPTEL lessons 21/22/23/26 were examined. No SP16 charts were digitised.
Rounded teaching alpha coefficients, misparsed factors, the 39.3 axial shortcut and conflated
4% lap/6% base maximum were **not** silently adopted. Parsed retrieval is not scan-image,
controlled-edition or current-amendment verification.

**22 new column records; total 181 = 177 numeric + 4 null, all unverified.** Data digest:
`182f5cd70facd992e854d33db6ce1e52b40df932230299d9bb895c886175d3f2`.
The recorded column runs report **UNVERIFIED CODE CONSTANTS USED: 38**. The old four missing
routes remain blocked. [Full catalogue audit](docs/evidence/columns/code-audit.json).

Independent references import no production column/material implementation: different wedge
integration, rational steel endpoints, separately walked cage, **20,000-strip quadrature**,
Illinois root inversion in x rather than production q-bisection, and Sutherland–Hodgman clipping
rather than slope-sorted envelopes. **24 hand points** cover six strain states × two axes × two
grades; maximum observed differences were **9.313225746154785e−10 N** and
**1.7974525690078735e−7 N·mm**. These verify the declared model, not current-code correctness.

### Actual executed gates

| Gate | Observation |
|---|---|
| Restored actual Qt/OpenSees baseline | 818 passed / 149.37 s |
| Full local source checkpoint | **964 passed / 194.21 s, zero skips**, Ruff / 139-file format PASS |
| Dependency / patch checks | `pip check` and `git diff --check` PASS |
| Dedicated column coverage | **128 tests**, supplemented by GUI/form/service/file/assistant integration |
| Separate source selftest | Actual OpenSees diagnostic PASS; not a building analysis |
| Separate section smoke | **20 paths PASS** — 10 exit 0 / 4 exit 1 / 6 exit 2 |
| Separate desktop smoke | **17 actual flows PASS / 61 files validated**, including seven tools, raw-column failure, slender refusal, cancel and historical rerun |
| Separate assistant smoke | **9 actual GUI/HTTP/process flows PASS / 8 semantic files**; fixture, not a live model |
| Installed console regression | **12 section-packaging tests PASS / 7.66 s**, including three new actual `struct-ai-column` entry-point cases and overwrite protection |
| New captures | **72 actual Qt grabs**; both themes and normal/125%/150% logical scaling |
| Windows / Ubuntu source CI | **964 / 150.23 s** and **964 / 140.70 s**, Ruff/pip/audit/actual diagnostic/source assistant PASS at ad347ae |
| Actual Windows source/frozen build | **964 / 265.96 s**, actual solver/20-command/17-desktop/nine-assistant gates, full source comparisons, 72 column captures and final 658-file inventory PASS |
| Publication-source CI (099ef0e) | **964 / 242.13 s** Windows and **964 / 141.21 s** Ubuntu; all source gates PASS |
| Publication-source push build | **964 / 205.16 s**, all native frozen comparisons/captures PASS; automatic binary upload skipped |
| New authorised publication | **964 / 260.32 s**, all frozen/source gates repeated, 658-file inventory and both uploads SUCCESS |
| Post-publication docs check | **140 column/section-packaging cases / 24.13 s**, Ruff/139-file format/pip PASS; all 189 source hashes and exact publication metadata unchanged |
| New clean-machine / live-model acceptance | **Not established**; native runner is Windows Server 2025 with Python, assistant replies are fixtures |

[Retained logs, exact source/data/result hashes and passing/failed payloads](docs/evidence/columns/README.md).
The documentation audit corrected an erroneous “48” hand-point count to the actual **24**;
no point or expected result was added to make the count match. An initial new-test lint line
was reformatted before the installed-command test gate passed. No failed combined gate is
reported as green. Final reference-helper review also caught dictionary-order dependence in
its independent perimeter walk, not in the production model. A sorted-JSON regression first
reproduced the failure; explicit named dimensions fixed it. All 128 column tests and the full
964-test gate then passed; all 24 archived hand-point expectations remain exactly unchanged.

The first integrated run had 916 passed/one failed/11 errors: a reparented hidden Qt panel and a
beam-only smoke assertion were repaired. Actual screenshot review then found clipped method
text, a squeezed coordinate table and a white dark-theme canvas with near-white text. These
were repaired, with **actual painted-background/title-pixel** regressions in both themes as well
as token-contrast tests. The defective images are not in the final gallery. Representative
final light/dark/scaled captures were inspected; not all 72 PNGs were individually reviewed.

![Actual column result, explicitly conservative inner-domain method](docs/screenshots/columns/light-1366x768-scale-1-pass-x.png)

![Direct-mode nonconvexity remains a failed check](docs/screenshots/columns/dark-1366x768-scale-1-nonconvex-checks.png)

[Column gallery and logical-size/DPI limits](docs/screenshots/columns/README.md) ·
[No-CMD usage, SAMPLE returned values and limitations](docs/M3_COLUMNS.md).

### Publication, outstanding engineering and human verification

**[Download the new column-enabled Windows EXE + runtime — 56,750,287 bytes](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539/artifacts/15461343310)**.
Source **`099ef0ec07bf338435b6e25381a3c91df0df6eff`**, successful explicit
[publication 46595420539](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539),
artifact **15461343310**, API expiry **2026-12-08 07:12:25 UTC**. All seven section tools,
including Columns, are inside the UI. **Extract All → retain `_internal` → open struct_ai.exe →
Columns**; no CMD required. Optional Ollama still requires its separately installed server/model.
[Exact ZIP/EXE hashes and handoff](docs/WINDOWS_DRAFT_BUNDLE.md). This is an unsigned internal-use
draft bundle, not complete engineering, an installer or a commercial release.

The **older aa389c4 / run 46432249930** bundle is the six-tool Ollama version and
**does not contain columns**. The M3 build **ad347ae / run 46593681910** now passes its actual
source/frozen gates, with [source CI 46593682059](https://github.com/jesdswr-creator/struct-ai/actions/runs/46593682059)
also green on Windows and Ubuntu. The push build intentionally skipped binary upload;
the separate new publication above reran all gates before upload. The old publication was not
redispatched. Bundled docs are a pre-publication snapshot; this later record does not rebuild
the executable.

[Persistent run/job/annotation/artifact records](docs/evidence/columns/README.md). A source-CI
archive retrieval returned EOF after its artifact redirect; native image bodies and the EXE
were not independently downloaded/rehashed here. Runner execution and image-generation gates
are actual observations, not native visual/clean-machine acceptance.

No completed building geometry/loads/combinations/3D/modal/seismic/drift/P-delta/envelopes,
automatic reinforcement/BBS or construction exports. Full M2 fire/crack-spacing/deflection-chart
routes, full M3/member verification and M4 ductile/SCWB/joint checks remain open. The building
service refuses every request. Form-only mode remains usable without AI; no runtime/weights,
Jan or live 30-prompt acceptance is claimed.

For acceptance, retain a controlled/current-code review, independent licensed-engineer member
review, new clean-Windows results, target-memory/cold-start, keyboard/screen-reader and native
physical-DPI evidence. The existing 1100×700 logical minimum does not fit 1366×768 physical
pixels at 125%/150% by implication. User samples/feedback are welcome **in addition to** the
independent work here, not as a substitute or a reason to pause available testing. No promise
of perfection or complete-code safety is made.

---

The following are **historical checkpoints**. Their record/test counts and unavailable-feature
statements describe the earlier revisions, not the current M3 source above.

## Historical local Ollama + native review UI — self-review/Windows gates green; EXE published

Request: self-review the app and integrate Ollama or Jan. **Ollama was selected; Jan was not
implemented.** [Pre-implementation plan](docs/LOCAL_ASSISTANT_PLAN.md). This delivers scoped
assistance for the six existing section tools, not BuildingInput, complete M12 acceptance,
whole-building engineering or full M3–M15 completion.

### Implemented inside the UI

- Offline startup and fully usable form-only mode; local address/version/model controls,
  digest/resource display, explicit recommended-model download consent, progress/Cancel and unload.
  No cloud route, proxy, redirect, runtime, model weights or inference dependency is bundled.
- Up to 16 schema-constrained **untrusted** proposals, exact user quotes and literal labelled
  units; no conversions, invented values, code basis or acknowledgement selection. All rows
  start unchecked. Review/selection changes reset consent; Apply copies only selected fields,
  resets unverified-data acknowledgements and never starts engineering.
- Current-result reference selection only. The **service renders all displayed explanation text
  and numbers** from unchanged checks/results; every failed check is retained. Raw model prose,
  invented references, stale/historical results and approval claims are refused.
- Native copyable guides/errors, field help, clear-private-text, two themes, Escape/Cancel,
  mutual exclusion with section/OpenSees work, late-result suppression and explicit shutdown errors.
  Endpoint/model preferences may persist; prompts/replies are not automatically saved or logged.

All clients use `services/engine_service.py`. Generation sends schema, deterministic sampling
options and `keep_alive: 0`, then verifies unload through `/api/ps`. A killed/timed-out process
cannot execute its finally, so the supervisor requests bounded isolated cleanup on every
unconfirmed generation outcome. External Ollama clients may independently reload models;
unconfirmed release remains an explicit failure, never a false guarantee of zero memory use.

### Actual gates and self-review

| Gate | Observed result |
|---|---|
| Restored baseline | **628 tests / 59.12 s**; Ruff/112-file format PASS |
| Bounded backend checkpoint `6366cfa` | **757 tests / 62.69 s**; Ruff/119-file format PASS |
| Final local source gate | **818 passed / 124.50 s, zero skips**; Ruff/128-file format, pip and diff checks PASS |
| Assistant source smoke | **8 actual UI/HTTP/process cases PASS**, six full semantic files validated |
| Existing section desktop smoke | **14 actual source cases PASS**, 51 complete files validated |
| Captures | **32 assistant + 76 refreshed desktop**, actual Qt/SAMPLE service state, both themes and normal/125%/150% logical scaling |
| Windows / Ubuntu source CI | **818 / 149.95 s** and **818 / 106.55 s** respectively; all source gates PASS |
| Windows push build | **818 / 168.32 s**; actual onedir, native solver/15 section/14 desktop/8 assistant paths, six/51-file comparison and captures PASS |
| Authorised publication | **818 / 209.45 s**; all gates repeated, final 589-file inventory and both uploads SUCCESS |
| Genuine local model / 30 prompts / 4 GB hardware | **Not performed/accepted**; fixture replies are NOT model inference |

The 190 added tests comprise 130 backend unit/protocol/process cases, 28 assistant Qt cases,
18 CLI guard cases, 13 packaging/evidence cases and fresh-process service-isolation coverage.
Existing analytical/property/solver/section expected numerical values are unchanged.
[Persistent exact source hashes, full gate log and SAMPLE protocol packets](docs/evidence/assistant/README.md).

Self-review fixed socket closure, force-versus-moment evidence, missing initial download byte
counts, unchecked-review reset, actual narrow-panel clipping, combo text height, stale digest
metadata and Escape cancellation. Additional regressions actually kill an HTTP worker, force its
hard timeout and drip incomplete HTTP headers to prove cleanup stays bounded. An active-close
release failure originally arrived behind a later refresh as a stale queued error; synchronous
shutdown reporting and closed-worker signal suppression now preserve the new request. Selftest
mode/output guards were also repaired so rejected runs cannot overwrite prior evidence.
Intermediate failed test/lint runs were not reported as green combined gates.

![Actual dark assistant guide retaining failed SAMPLE checks — protocol fixture, not a model](docs/screenshots/assistant/dark-1366x768-scale-1-fixture-grounded-failure.png)

[Assistant gallery and precise visual-review scope](docs/screenshots/assistant/README.md) ·
[No-CMD setup, review, privacy and cancellation guide](docs/LOCAL_ASSISTANT_USER_GUIDE.md).
Representative normal/scaled controls were inspected; not every PNG was individually reviewed.
Offscreen bounds are not native Windows physical-DPI/screen-reader acceptance. The 1100×700
logical minimum versus a 1366×768 physical display at 125%/150% remains a recorded trade-off.
Native target-machine feedback remains useful, but is not a substitute for this self-review.

### Engineering, API basis and acceptance limits

No engineering kernels, clauses, constants, or expected numerical tolerances changed.
**159 records = 155 numeric + 4 null, all unverified.** Data digest remains
`f417ef1d947cd46599faa65e17d18c5f9d03ea9a5f1f6fd4de176ab8e6694f3a`.
Every result retains its actual-use warning. Fire/max-crack/deflection-chart/current-amendment
routes still fail closed. Loads/columns/ductile/3D/seismic/envelopes/BBS/construction documents
remain unimplemented; no section result is member/building approval.

Protocol basis: Ollama [`docs/api.md` at v0.40.19](https://github.com/ollama/ollama/blob/v0.40.19/docs/api.md),
retrieved through GitHub's API. These are software semantics, not engineering clauses. The
recommended external model is `qwen2.5:1.5b-instruct-q4_K_M`; 3B Q4 is optional within explicit
metadata limits. Declared model/disk limits are not RAM/VRAM or accuracy measurements.

An official runtime download probe returned a redirect then curl exit 35. No runtime/weights
were installed and no live-model inference occurred. Live 30-prompt/accuracy, target hardware,
clean Windows without development prerequisites, native DPI/accessibility, installer/signing
and controlled-code review remain open. The earlier user-reported clean diagnostic acceptance
is preserved, not inherited by this increment. **The earlier `923f57b` EXE has no Ollama.**

### New Windows handoff

**[Download Ollama-enabled native desktop — 56,024,817 bytes](https://github.com/jesdswr-creator/struct-ai/actions/runs/46432249930/artifacts/15385222926)**

Source **`aa389c4bff66edb51f7481d1ec983d5583264b1d`**, successful authorised
[publication 46432249930](https://github.com/jesdswr-creator/struct-ai/actions/runs/46432249930),
artifact **15385222926**, expires **2026-12-07 13:55:35 UTC**. Extract All, retain `_internal`,
open **struct_ai.exe**. For optional AI, install/start Ollama separately, then use
**Local assistant → Connection → Connect / download / select model**. No CMD is required.
No runtime/weights are bundled; all ordinary section tools work without AI.

[Exact run/ZIP/EXE hashes, API records and retrieval limits](docs/evidence/assistant/README.md) ·
[Windows bundle instructions](docs/WINDOWS_DRAFT_BUNDLE.md). The build host is Windows Server
2025 with Python installed, not clean Windows 11. Native Windows capture generation and frozen
workflows passed, but the image archive retrieval returned EOF; those Windows images were not
visually inspected here. The published ZIP/EXE was not independently rehashed in the sandbox.
The bundle is unsigned/portable/internal-use, not a complete designer, installer or commercial
release. Later publication documentation does not change the already-built executable.

The sections below are **historical checkpoints**. Their feature-unavailability statements
refer to those earlier revisions, not the current Ollama-enabled increment above.

## Previous delivery: native section desktop — Windows/Linux gates green; EXE published

The user requires UI access rather than a CMD-only workflow. The new default desktop
now exposes all six implemented section services through native blank forms, explicit
SAMPLE selection/import, Run/Cancel, returned CheckResult tables/quantities, exact JSON
and Markdown trace, section-workspace save/load, and new-file exports. Nine navigation
pages, first-run review, permanent DRAFT notice, light/dark themes and the existing
OpenSees diagnostic are accessible inside the app. Unimplemented building model, loads,
seismic, columns, construction documents and Ollama are explicitly unavailable.

**Local gate: 628 tests passed in 63.64 s, zero skips; Ruff/format passed (112 files).**
This includes 33 real desktop pytest-qt cases: ten opt-in samples exactly match service
payloads/reports, responsive event loop, typed/missing-code errors, failed-only filter,
edit/late-result invalidation, real cancel/restart, save/load/export/conflicts, navigation,
theme, accessible names, imported acknowledgement reset, actual Qt file choosers,
Save/Discard/Cancel prompts, active-close cleanup, invalid-choice restoration and error
focus. The full diagnostic/worker/numerical regression suite also passed. No engineering
expectations were changed. A stretched checkbox hit area, delayed error-field focus and
initially empty quantities tab for check-only tools were repaired in the actual UI.

The new public **--desktop-selftest** runs 14 real UI/process/file cases: ten samples,
a deliberately failing shear provision, missing fire-data refusal, cancellation and
reopen/rerun. Eleven integration cases execute this real entry point and reject altered
input, result, report, workspace, path, case-count and capability evidence. The build gate
compares **51 exported input/result/report/workspace/error files** between source and the
actual frozen EXE. Existing solver diagnostics and 15 section-command smoke paths remain.
An early smoke harness incorrectly required extra quantities for every tool, then its
failure teardown hit the legitimate dirty-close prompt. It now compares the exact
returned quantity tuple (including empty), uses explicit automation-loop exit/cleanup,
and proves check-only tools display their actual checks. No result was fabricated.

No engineering kernels, constants or adopted clauses changed. All **159 code records
remain unverified** (155 numeric, four null); actual consumed counts remain prominent.
Saved section results are historical until rerun. This is **not** a complete structural
designer, full M2/M13–M15 acceptance, a BuildingInput project or verified compliance.

**76 actual offscreen captures** cover all nine pages in both themes at 1366×768 and
1920×1080, plus the 1100×700 logical minimum at 125%/150% and failed-check/assistant
states. [Gallery and measured limits](docs/screenshots/desktop/README.md).
Local first-window GUI-import-to-paint measurements were 0.36–0.45 s and page switches
plus event processing were below 23 ms. An initial-window Linux measurement before any
worker reported 100,651,008 resident bytes (about 96 MiB); these are **not** native Windows
cold-start, steady-state idle-memory or 4 GB target-hardware acceptance. Text-token contrast tests
pass ≥4.5:1. Scrollable forms and resizable/horizontally scrollable tables retain long
values in tooltips/JSON; native DPI/screen-reader review remains open.

![Actual light section desktop, real opt-in SAMPLE result](docs/screenshots/desktop/light-1366x768-scale-1-beams-sample-checked.png)

**Tested and published implementation: `923f57b323ae6b0cbe7e49592d05a9672df92567`.**

| Actual gate | Observed result |
|---|---|
| Windows source CI | **628 passed / 66.27 s**, Ruff/112-file format, pip/audit/source selftest PASS |
| Ubuntu 24.04 source CI | **628 passed / 49.80 s**, same gates PASS |
| Windows push build | **628 passed / 97.48 s**, onedir, native diagnostic + 15 section + 14 desktop paths PASS |
| Authorised publication build | **628 passed / 93.11 s**, all frozen/source-file comparisons, screenshots, 558-file final inventory and both uploads PASS |
| Native frozen desktop | **14 actual cases**, all six forms, source equality and **51-file comparison PASS**; Qt platform `windows` |
| New clean-machine / native DPI / full-design acceptance | **Not established**; CI is Windows Server 2025 with Python installed |

[Source CI](https://github.com/jesdswr-creator/struct-ai/actions/runs/46407543178) ·
[Push build](https://github.com/jesdswr-creator/struct-ai/actions/runs/46407542884) ·
[Publication](https://github.com/jesdswr-creator/struct-ai/actions/runs/46408318263) ·
[Persistent run/annotation/artifact evidence and retrieval limits](docs/evidence/desktop/README.md).

**[Download the NEW native-desktop Windows EXE bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/46408318263/artifacts/15374091840)**
— **55,660,026 bytes**, expires **2026-12-07 11:23:31 UTC**. Extract All, keep `_internal`,
double-click **struct_ai.exe → Beams**. No CMD launcher is needed. The older historical
link below does not contain these forms. The new bundle is unsigned portable onedir,
not a complete designer, installer or commercial release. All code records are unverified.

Actual Windows-source capture generation and the native frozen screenshot passed, but
those image bodies were not retrieved/visually reviewed here: the artifact download
endpoint returned EOF for the push evidence archive. The Linux captures above were
visually inspected as recorded in the gallery. The published ZIP/EXE was not independently
downloaded/rehashed here; the distinct ZIP/EXE hashes come from the artifact API and
actual frozen-run evidence. Neither source/frozen CI nor the old user report establishes
new clean-machine acceptance. Bundled documentation is a pre-publication source snapshot;
this post-build record identifies the successfully uploaded revision.

Please test the **new** desktop on the target Windows machine and report input scrolling,
keyboard/error focus, 125%/150% fit, save/reopen/rerun and cancellation. Full building
engineering, Ollama and M13–M15 acceptance remain unfinished; do not approve real designs.
[No-CMD user guide](docs/DESKTOP_USER_GUIDE.md) ·
[Plan and verification scope](docs/DESKTOP_SECTION_PLAN.md).

## Historical scoped M2 checks + section-enabled EXE — CI green and bundle published (2026-11-27)

The user's “do balance and verify all; make exe inside github actions” authorises the
next increment and a new test bundle, not a full-design/compliance claim. **M3–M15,
whole-building design and Ollama are not implemented. Full M2 acceptance is also not
claimed while fire/crack-spacing/chart routes remain blocked.**

Implemented scoped M2 service/file operations: Table 19/20 shear, supplied stirrups,
rectangular closed-cage torsion and both required equivalent-moment M1 checks; side faces;
straight deformed-bar Ld with explicit stress/state/bundle; base cover/minimum clear spacing;
and final/post-finish limits against documented externally supplied service deflections.
No default project actions, automatic bars/resizing, current-amendment values or unavailable
charts are invented. CheckResult failures remain `REVISE_SECTION` with full evidence.

Data: **159 wholly unverified records** (155 numeric, four null), including 126 new M2
records. Actual use is separately counted per calculation and prominently warned. Digest:
`f417ef1d947cd46599faa65e17d18c5f9d03ea9a5f1f6fd4de176ab8e6694f3a`.
[Adopted basis, clauses, source discrepancies and human-review requirements](docs/research/M2_DRAFT_DESIGN_BASIS.md).

**Tested/bundled revision:** `c60b6e933a8c514f0c33b6c3c3309caa0d033947`.

| Actual verification gate | Observed result |
|---|---|
| Windows source tests | **526 passed in 30.24 s**, Ruff/95-file format, pip/audit/source selftest PASS |
| Ubuntu 24.04 source tests | **526 passed in 18.85 s**, Ruff/95-file format, pip/audit/source selftest PASS |
| Windows push build | **526 passed in 33.15 s**, onedir build, native diagnostics and section smoke PASS |
| Manual publication build | **526 passed in 25.99 s**, all build/smoke/inventory steps and binary/evidence uploads PASS |
| Frozen section commands | **15 paths PASS**; full source/frozen payload/report comparisons, typed refusals and overwrite checks |
| New clean-machine acceptance | **Not established** for this bundle; historical M0b user report is separate |

[Full source CI](https://github.com/jesdswr-creator/struct-ai/actions/runs/46004541526) ·
[Push build](https://github.com/jesdswr-creator/struct-ai/actions/runs/46004541424) ·
[Manual publication](https://github.com/jesdswr-creator/struct-ai/actions/runs/46004913427) ·
[Persistent evidence, failed-first-gate history and retrieval limits](docs/evidence/m2/README.md).

Local gate at this implementation commit: **510 headless tests passed in 12.65 s**,
Ruff/format **95 files**, pip and diff checks passed. This includes 15 real source
section-command paths from an unrelated working directory (nine pass samples, two failed
assessments, three refusals, overwrite refusal). The local sandbox lacks Qt prerequisites;
the 16 GUI-dependent cases excluded locally were included in full CI. No test skip
markers were introduced.

The first Windows source and packaging gates at `a5fb507` failed on an oversized pytest
case ID exceeding Windows' environment-variable limit; only the case IDs were shortened.
Ubuntu passed that first gate. A separate seeded probe found a public kN/stress endpoint
rounding issue; a failing regression was added, then fixed with a direct public-force
check (no passing tolerance), with 35 property examples. Stirrup outer-fibre geometry and
tiny opposite-moment refusal also have tests. Numerical expectations were not changed.

**[Download the section-enabled Windows EXE bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/46004913427/artifacts/15202120175)**
— **55,037,568 bytes**, expires **2026-12-04 13:12:55 UTC**. Extract All, keep `_internal`,
run `struct_ai.exe` for the diagnostic or explicitly opt into `RUN-SAMPLE-SECTIONS.cmd`
for the synthetic flexure/torsion demonstrations. This is unsigned onedir, not an installer
or commercial release. The bundle contains samples, JSON/Markdown/error file commands,
source/frozen evidence and a final 431-file inventory. ZIP/EXE/manifest hashes are distinct
and recorded in the evidence guide; the ZIP was not independently downloaded/rehashed here.

The desktop remains diagnostic-only. Offscreen Windows source-widget captures passed
in CI but were not retrieved/visually reviewed here; no new beam GUI screenshots or
native DPI/performance acceptance is claimed. The interactive SAMPLE launcher itself
was not observed end-to-end; the underlying frozen commands passed. The complete M14
DOCX/DXF/installer gate is not complete, and this new bundle does not inherit the old
M0b clean-machine acceptance.

[Usage](docs/M2_BEAM_CHECKS.md) · [Windows instructions and new-bundle evidence checklist](docs/WINDOWS_DRAFT_BUNDLE.md).

## Historical M1 draft beam-section increment — full CI green (2026-11-27)

This section records the earlier M1 checkpoint; the current M2/publication status is
at the top of this report. Its historical scope and data counts are not current totals.

**This is not the complete structural-design app.** The source service/CLI now sizes and
assesses rectangular, doubly reinforced and T/L beam sections under one explicit signed,
already-factored pure-bending action. The desktop and previously delivered EXE remain
the M0b diagnostic. Whole-building design, M2–M15 and Ollama are still unavailable.

Implemented:

- Strict required input models, material/curve and sign/centroid conventions; no inferred
  load factors, site values, steel type, flange coupling or zero-moment distance.
- Continuous parabolic-rectangular concrete integration, strain-compatible opposite steel,
  displaced concrete, actual force equilibrium and no over-reinforced neutral-axis clamp.
- Four effective-flange-width rules and actual-width caps; flange-in-tension web-only path.
- Minimum/maximum longitudinal checks; maximum steel uses **overall D**. Continuous areas
  are not selected bars, detailing or proof of constructability. No section resizing.
- Separate derived Annex G rectangular comparison coefficients: Fe415 **0.137784375**,
  Fe500 **0.132740209776** (approximately 0.138 / 0.133). The integrated response uses a
  different, explicitly labelled teaching-curve convention; these models are not mixed.
- CheckResult objects, mandatory actual-use warnings, parameters/data/result hashes,
  strict JSON CLI, Markdown trace and explicit failed/refused outcomes.

**Data:** 33 unverified IS 456 records (32 numeric + one null amendment-review record),
`verified:false`, `verified_by:null`. Typical actual-use counts: rectangular single **12**,
rectangular double **24**, sample T/L **15**. Digest:
`f46cc15afdd50d1ad58d6e0055c49cb09fc8a55d02a47bb5e633d5b3a6460014`.
Other three code namespaces remain empty. Current-amended-code requests fail closed;
no current-code-compliance or controlled-source verification is claimed.

**Tested implementation:** `66637358ded77062d2898cc42bfeb2cbed0966d8`.

| Full gate | Observed result |
|---|---|
| Windows source tests | **342 passed in 14.90 s**, Ruff/83 formatted files, pip/audit/source selftest PASS |
| Ubuntu 24.04 source tests | **342 passed in 13.38 s**, Ruff/83 formatted files, pip/audit/source selftest PASS |
| Windows packaging tests | **342 passed in 13.29 s**, actual windowed onedir build PASS |
| Existing native Windows frozen diagnostic | **PASS**, source/headless/GUI equality, five checks, ten resources |
| New binary publication | Not performed; intentional push-run publication guard |

[Source CI](https://github.com/jesdswr-creator/struct-ai/actions/runs/45999677118) ·
[Windows build](https://github.com/jesdswr-creator/struct-ai/actions/runs/45999677169) ·
[Persistent evidence and scope limits](docs/evidence/m1/README.md).
The frozen smoke is still the **M0b diagnostic**, not M14's frozen beam/DOCX/DXF test.
No new M1 EXE or beam UI was delivered, and current-code compliance remains blocked.

**Local validation:** **326 headless tests passed in 5.04 s**, Ruff/format **83 files**,
`pip check` and `git diff --check` passed. Tests include independent rational rectangle
states, separately implemented flange quadrature, all steel-curve primitives, compression
steel below yield, unit/sign/overall-D regressions, missing data/units, strict ingress,
real CLI runs, fresh-process determinism and Hypothesis round-trip/monotonicity properties.
No numerical expectations or engineering tolerances were changed to fit the kernel.
An initial constructed-model test exposed a serializer warning escaping input validation;
that is now converted to a typed error, not suppressed. A seeded probe also found that
round-tripping a published limiting moment through kN m/N mm could falsely classify
exact equality as an overload. The boundary is now decided in the public/check units;
the regression proves equality passes and the next representable overload is refused.
No demand is clamped and no passing tolerance was added. Earlier local attempts also
confirmed the known missing `libGL` prerequisite and the need to expose the OpenSees
wheel's bundled BLAS directory; these were environment failures, not passing full suites.

This local run excludes the 16 Qt-dependent cases (15 GUI tests plus one GUI selftest);
**no pytest skip markers were added**. The full Windows/Linux tests above include those
cases and passed, as did the existing native Windows packaging regression. M1 is green
as the explicitly scoped **draft section-service increment**, not as code verification.
No M1 GUI was built, so no screenshot is misrepresented as a new beam screen. Existing
M0b captures are historical; M13 screenshots/native DPI/accessibility feedback remain gated.

[Usage and samples](docs/M1_BEAM_FLEXURE.md) ·
[Adopted sources, model choices, independent derivations and human review](docs/research/M1_DRAFT_DESIGN_BASIS.md) ·
[Machine-readable source adoption](docs/research/M1_DRAFT_SOURCE_ADOPTION.json).
Human review still requires controlled amendments, every record/curve interpretation,
steel-product/material applicability, independent engineering checks and later milestones.
No M2 advancement is claimed by this section.

## Current decisions and M1 start (2026-11-27)

**M0b clean-Windows execution is accepted on the user's report.** The user selected
`clean_full_test`: no Python/Qt/OpenSees/Ollama installed, all five GUI diagnostic
checks and both documented selftests passed. No OS version, JSON reports or native
screenshots were supplied for independent review. [Separate user-report evidence](docs/evidence/m0b/user-reported-windows-acceptance-2026-11-27.json)
records those limits; it does not rewrite the historical CI flags below. Retain the
OS/build, both JSON reports/exit codes and hashes for the eventual audit. Native DPI,
performance, accessibility and release-licensing gates remain outstanding.

The user also explicitly authorised **cited public-source numerical draft
implementation**, always unverified, with missing/ambiguous/amendment-dependent
provisions blocking affected calculations. The selected distribution intent is
**internal use**. Keep OpenSees initially; researching PyNite is not backend validation
or replacement. Ollama remains requested and planned, not implemented or live-tested.

M1 was authorised to start with rectangular/doubly reinforced/T/L **section** flexure
services, traceable data and independent tests; the implementation/validation status is
reported above. See the [updated plan](docs/IMPLEMENTATION_PLAN.md).
Whole-building design remains unavailable. The sections below describe their dated
historical state; statements that acceptance/data authorisation were pending there
are not the current decisions above.

## Runnable Windows test bundle delivered — historical handoff (2026-11-27)

The user explicitly approved a seven-day public diagnostic artifact after the repository's
public visibility was disclosed. Manual run
[45991582390](https://github.com/jesdswr-creator/struct-ai/actions/runs/45991582390), from
**`a6c8d8c`**, passed **206 tests in 8.00 s**, Ruff/format, pip consistency, the actual
Windows onedir build and source/headless-frozen/GUI-frozen checks. The binary-upload step
completed successfully, not merely the evidence-upload step.

**[Download the runnable EXE + DLL bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/45991582390/artifacts/15193683657)**
— 53,771,752 bytes, expires **2026-12-04 11:35:32 UTC**. Extract all files, keep `_internal`
beside `struct_ai.exe`, and run the EXE. No MSI installer was produced.
[Launch guide and hashes](docs/TEST_WINDOWS_EXE.md) ·
[Exact artifact/run/smoke metadata](docs/evidence/m0b/windows-test-download-2026-11-27.json).

This is a test-only publication, **not** commercial licensing approval or a release audit.
The default push/PR publication guard is unchanged. No engine code, engineering constants,
expected numerical values or milestone gates changed. The binary was built on Windows
Server 2025; separate clean-Windows/no-Python acceptance and native user feedback are still
pending. **M0b is not accepted and M1 has not started.**

## Recorded CI baseline — Windows build/runtime passed; M0b acceptance pending (2026-11-27)

**Workflow access is resolved.** The implementation and fixes are pushed on
`arena/4feb7a32-struct-ai`. Tested implementation revision: **`8768572`**.

| Actual gate | Observed result |
|---|---|
| Ubuntu 24.04 source CI | **206 passed in 6.22 s**, Ruff/format, pip check, audit and source selftest passed |
| Windows source CI | **206 passed in 13.30 s**, Ruff/format, pip check, audit and source selftest passed |
| Windows packaging tests | **206 passed in 12.54 s**, no pytest skips |
| Windows windowed onedir build | **PASS — actual Windows executable built** |
| Frozen headless + real GUI-worker execution | **PASS**, native Qt `windows` plugin, five checks, ten required resources |
| Source/frozen result equality | **PASS on the same Windows host** |
| Windows source-widget captures | Eight offscreen captures generated in CI; not visually reviewed here or native-DPI acceptance |
| Separate clean Windows / no Python | **NOT RUN — mandatory acceptance still pending** |
| Binary publication / redistribution review | Manual diagnostic artifact now available above; automatic upload stays disabled and commercial licensing review remains required |

Successful runs: [cross-platform tests](https://github.com/jesdswr-creator/struct-ai/actions/runs/45986697648)
and [Windows packaging](https://github.com/jesdswr-creator/struct-ai/actions/runs/45986697708).
[Persistent API evidence, hashes and retrieval limits](docs/evidence/m0b/windows-ci-2026-11-27/README.md).

The frozen host was **Windows Server 2025 (10.0.26100), CPython 3.12.10**, not a clean
Windows 11 VM. The smoke removed external Python/library/plugin paths, stripped Python
from PATH and used isolated application-data and working directories. That does not prove
Python was absent from the host. The runtime inventory has 297 files / 129,441,769 file
bytes (not a RAM measurement). The observed source/headless/GUI hash is
`33431478a4aa16c5d5c11c4fcbe09c69dfd57c00c00823b6bce440893fb9c1b0`.

Repairs include pinned Ubuntu selection and isolated dependencies, Windows named-pipe EOF
handling without suppressing unexpected errors, rooted Windows resource-path rejection,
case-correct smoke environment sanitisation, and retained failure logs / byte hashes.
Numerical expectations and tolerances were not changed. **No IS clauses or code constants
were added; all four catalogues remain empty. M1 has not started.**

Human gates before acceptance/advancement:

1. Perform the [separate clean-Windows/no-Python checklist](docs/packaging-spike.md#clean-windows-acceptance--must-actually-be-performed),
   preserving tester/OS identity, exit codes, both JSON reports, bundle hashes and native
   screenshots. Native DPI/performance/accessibility/AV checks remain outstanding.
2. Keep binary publication a deliberate reviewed action; automatic push runs publish only
   evidence. The manual test artifact above was explicitly authorised, but commercial
   redistribution permission and the complete release licence audit remain outstanding.
3. Supply/review controlled numerical sources and unresolved building assumptions before
   M1. [Public-reference research](docs/research/M1_PUBLIC_REFERENCES.md) is review material,
   not adopted engine data. Review the actual UI captures before subsequent UI milestones.

**M0 is complete. M0b is implemented and CI-validated, but NOT accepted. M1–M15 are unimplemented.**

## CI repair chronology — preserved failures and intermediate results (2026-11-27)

The user updated the repository connection again. The subsequent push of `bfb6fcf`
**succeeded** on the session branch. Workflow-write access is no longer the blocker.
Actual first runs:

- [Windows packaging, 45984232268](https://github.com/jesdswr-creator/struct-ai/actions/runs/45984232268):
  failed at `pip check`, before tests or a frozen build.
- [Tests and lint, 45984232279](https://github.com/jesdswr-creator/struct-ai/actions/runs/45984232279):
  Linux failed because `ubuntu-latest` now selects Ubuntu 26.04, for which the pinned
  CPython 3.12.10 has no distribution. Windows reached and failed the quality gate.

The GitHub API exposes job outcomes but this sandbox cannot fetch the redirected log
storage host. The precise first Windows failure output is not yet available; it is not
attributed to an engineering error or declared repaired without another run.

CI repairs being validated: explicitly use Ubuntu 24.04 (supported by the exact Python
release manifest); isolate both runners in fresh venvs; retain command logs and bounded
success/failure annotations via `tools/ci_step.py`; upload only scoped evidence including
its hidden parent directory; pin current Node-24 actions to reviewed release commits.
Five real-subprocess tests cover exit-code propagation, log hashing, annotation escaping
and unsafe names. The local headless subset passed **179 tests in 2.05 s**; Ruff passed
with 70 formatted files and `pip check` passed. Full GUI validation is delegated to the
actual CI run, not reported as locally repeated. No engine results, expected engineering
values, dependency pins or licensing/publication gates were changed.

### Second actual CI result and Windows-specific repair

At `9c6e028`, [Linux CI](https://github.com/jesdswr-creator/struct-ai/actions/runs/45985397793)
passed **195 tests in 6.08 s**, Ruff and its real source selftest. Both Windows jobs passed
`pip check` in isolated venvs, but [Windows packaging](https://github.com/jesdswr-creator/struct-ai/actions/runs/45985397791)
correctly stopped at failing tests. The visible traceback identifies `PeekNamedPipe`
raising **WinError 109** after normal child closure; the implementation was incorrectly
emitting error events after receiving a valid terminal result.

The repair normalises only that specific Windows transport EOF, remembers that the pipe
ended, and still rejects a child exit without a terminal message. Other IPC exceptions
remain errors. Real-process regressions exercise repeated normal closure and actual child
termination without cancellation; no solver is mocked. A separately reviewed Windows path
edge case now rejects rooted-without-drive paths before resource resolution. Engineering
expectations/tolerances are unchanged. Annotation messages are chunked under GitHub's
per-message truncation limit so future failure summaries remain visible.

Local repair validation: **184 headless tests passed in 2.56 s**, Ruff/format (70 files)
and `pip check` passed. The changed files intentionally supersede their earlier historical
source-manifest hashes; the old evidence is not rewritten to imply a new frozen run.
At `d6b738b`, all Windows GUI, IPC, solver and resource tests passed: **199 passed, one
failed** in [the packaging run](https://github.com/jesdswr-creator/struct-ai/actions/runs/45985977070).
The only remaining failure was the new tooling test: annotation text retained Windows
CRLF where its cross-platform display contract requires LF. The annotation implementation
now normalises display newlines only; saved raw logs and SHA-256 values remain byte-exact.
The existing test expectation is unchanged, and an additional actual-subprocess test proves
that CRLF log bytes are retained. Linux passed its full 200-test gate on that revision.
At `cdedbcd`, [both source platforms passed](https://github.com/jesdswr-creator/struct-ai/actions/runs/45986283284)
the full **201-test** suite. [Windows packaging](https://github.com/jesdswr-creator/struct-ai/actions/runs/45986283217)
also passed all 201 tests (10.07 s), Ruff, `pip check`, and **created the real windowed
onedir executable**. Its smoke harness then failed before launching it: copying Windows
`os.environ` into a plain dict preserves uppercase keys, but the harness looked up
`SystemRoot` rather than `SYSTEMROOT`. This is not claimed as frozen runtime success.

The harness now uses explicit Windows case-insensitive environment handling, with no
fallback if the OS root is missing. Five software-only tests cover real file inventory
hashes, both environment-key spellings, missing-root rejection and Linux sanitisation.
It also retains windowed application logs from isolated temporary profiles, compares the
source/frozen result on the same CI host, and records real executable/report/bundle hashes.
The runtime bundle manifest is captured before handoff documents/evidence are appended.
Public binary upload remains disabled on ordinary push/PR runs. Local validation passed
**190 headless tests in 2.85 s** (not the historical 190-test full GUI suite), Ruff/format
(71 files), and `pip check`; the expanded full CI suite now has 206 tests. New frozen
execution is required; no prior evidence is promoted to a pass by these tooling changes.

M0b is still **not accepted**. A successful CI build will not substitute for clean Windows
without Python, native DPI feedback or licensing review. M1 has not started.

## Earlier continuation — historical access rejection (2026-11-27)

The resumed checkout contained the implementation files but its Git HEAD was the original
`565b834` baseline; the earlier unpublished commit objects and excluded native caches/build
products were not present. All **86 recorded source/test/build files** and the saved evidence
files were checked against their SHA-256 manifests and matched. The restored implementation
was checkpointed as `ff496b8`; historical evidence below is preserved, not rewritten as a
new execution. `.gitattributes` now keeps resource text hashes stable across platforms while
preserving the upstream OFL notice byte-for-byte.

Fresh checks: **174 headless unit/integration tests passed**, Ruff and `pip check` passed,
and the real OpenSees library loaded. This is **not a fresh full 190-test gate**: the current
sandbox lacks the excluded Linux graphics prerequisites (`libGL.so.1` is the first missing
library), so 16 Qt-dependent tests and a new frozen build were not run. The earlier full
190-test/GUI/frozen evidence remains valid historical evidence, not new Windows acceptance.

A push of the baseline branch succeeded, but the subsequent **implementation/workflow push
was rejected again**: the GitHub App then lacked `workflows` permission. At that point
the remote branch still pointed to the initial README-only baseline. No Windows CI run,
Windows binary or clean-VM acceptance had been produced. Reauthorising the repository
connection with workflow-write access was required; no permission bypass or deletion of
the required workflows was attempted. The current successful push/CI evidence supersedes
that historical blocker, but not the clean-machine acceptance requirement.

See [continuation record](docs/evidence/m0b/continuation-2026-11-27.json) and
[fresh headless test output](docs/evidence/m0b/headless-continuation-tests.txt).
M1 remains blocked by milestone acceptance and pending controlled-code data review.

After the user reported updating access, the same implementation push was retried and
GitHub returned the same missing-`workflows`-permission rejection. See
[repository-access troubleshooting](docs/GITHUB_WORKFLOW_ACCESS.md); no Windows CI execution
is implied by the user's confirmation alone.

### Requested public-reference research

The user selected public-reference research for review. Completed:
[review notes and M1 intake checklist](docs/research/M1_PUBLIC_REFERENCES.md) and
[a seven-entry source register](docs/research/M1_SOURCE_REGISTER.json). Four NPTEL lesson
texts were read; BIS primary-metadata pages returned HTTP 500 on direct retrieval and are
explicitly marked search-index-only. Source-specific extraction/interpretation issues and
an edition mismatch are flagged, not silently corrected or adopted.

All source entries remain unverified and **not adopted by the engine**. No PDF or standard
prose was copied into the project. The actual-use catalogue audit still contains zero
records with unchanged digest `21ad9599cc2c803b16200e8bee4f7bf30bafbccb6bd394aeee05abe70024fdcc`.
No M1 implementation or acceptance result is claimed.

A source-only ZIP was provided through the file viewer as an alternative local Windows
build handoff. It contains no EXE and is not a substitute for the documented clean-machine
execution. The 174-test continuation check remains a headless subset, not a full GUI gate.

## M0 — COMPLETE (local evidence, 2026-11-27)

### Built

- Installable `struct_ai` package, exact dependency lock and cross-platform CI definition.
- Unit conversions in one module, with explicit kN/m and N/mm/N/mm² contracts.
- Typed engineering errors with serialisable clause/value/limit context.
- Strict, immutable numerical `CheckResult`; contradictory ratios/statuses rejected.
- Canonical JSON and SHA-256 hashes; non-finite values rejected.
- Strict code-data registry, four required catalogues, missing-value blocking,
  duplicate-key/identifier detection and isolated actual-use provenance.
- `tools/list_unverified.py`, service-only CLI access and truthful empty-catalogue output.
- Unimplemented building pipeline and slab/footing/staircase design explicitly refuse.

### Clauses and constants

**No Indian Standard clauses implemented; zero engineering constants added.**
Catalogues are deliberately empty. Mathematical conversions are not code constants.
Synthetic loader test records are labelled non-code and exist only in temporary test data.

### Test evidence

Local host: Linux x86_64, CPython 3.11.2. Executed:

```text
python tools/check.py
115 passed, 0 skipped
ruff check: All checks passed
ruff format --check: 27 files already formatted
python tools/list_unverified.py
No engineering code constants implemented. Building design is unavailable.
An empty catalogue is NOT evidence of verified design.
python -m pip check
No broken requirements found.
python -m pip install --no-deps --no-build-isolation -e .
Successful editable package installation.
```

The earlier core step passed 76 tests before its commit. No expected numerical value
was altered to repair an implementation failure. No design/solver function was mocked.

### Assumptions and limitations

- No BuildingInput/analysis/design/verification/report workflow is available yet.
- `CheckResult` represents non-negative required demand versus positive available
  capacity. Signed actions remain analysis data; zero/undefined capacity must raise,
  not become infinity. Ratio representation tolerance does not relax pass/fail.
- Foundation tests are local evidence. CI is configured but not claimed to have run.
- No UI exists at M0, so no UI screenshot claim applies.

### Human engineer checklist

- [ ] Supply authorised numerical code data, clause references and amendments before M1.
- [ ] Resolve exact scope, storey/height definitions and irregularity criteria.
- [ ] Supply site/soil, occupancy, materials, durability/cover and infill decisions.
- [ ] Review unit conventions and required/provided utilisation representation.
- [ ] Confirm the Windows 11 x64 target and arrange clean-Windows acceptance testing.

## M0b — IMPLEMENTED; WINDOWS ACCEPTANCE PENDING (2026-11-27)

**Not marked complete:** the mandatory clean-Windows/no-Python criterion has not been
observed. The following sections preserve the original Linux implementation checkpoint;
the current Windows CI evidence above supersedes its earlier Windows-not-run status.
Those historical source hashes and frozen results describe that checkpoint, not a newly
rebuilt Linux bundle after the Windows repairs. M1 and later have not started.
No production engineering results are available.

### Built

- A real two-node OpenSeesPy elastic cantilever through the sole service entry point.
- An independent closed-form path for displacement/rotation and global equilibrium.
- Fixed stages, strict bounded synthetic inputs, raw signed solver observations,
  immutable CheckResults, data provenance and canonical result hashes.
- Run-local isolated processes supervised by an actual **QThread**. Process startup,
  polling and cleanup stay off the UI thread; queued signals return to the UI. Cancel
  suppresses even an already-queued late result. Shutdown reaps the thread and child.
- Explicit error propagation, domain cleanup and refusal of overlapping in-process
  OpenSees domains. No QThread termination or forced thread destruction is used.
- PySide6 Essentials desktop: in-house Light/Dark tokens, remembered theme, Inter/OFL,
  real progress, cancellation, clause/value/limit error details and copy action,
  accessible controls, model/proxy checks table, no initial fake results, stale-result
  invalidation, and persistent DRAFT / DIAGNOSTIC ONLY notices.
- A windowed onedir spec with native OpenSees collection, resources, icon/version info,
  multiprocessing freeze support, local logs and separate headless/GUI selftests.
- Pinned Windows build script, Windows CI definition, frozen smoke runner and explicit
  clean-VM procedure. These were initially unexecuted on Windows; the successful current
  CI build/runtime evidence is above. No installer has been generated.

### Clauses and constants

**No Indian Standard clauses implemented; zero engineering constants added.**
All four shipped code catalogues remain empty. Synthetic benchmark parameters and
software-domain/numerical tolerances are explicitly not code values.

### Verification and observed results

The synthetic benchmark uses P=12 kN, L=3 m, E=25,000,000 kN/m² and I=0.0008 m⁴.
Independent integration of EI x''=P(L−y), with fixed-base conditions, gives:

- x(L)=PL³/(3EI)=0.0054 m;
- global Z rotation = −PL²/(2EI)=−0.0027 rad;
- global reactions Rx=−12 kN, Ry=0, Mz=PL=36 kN·m.

The real solver matches these and all five numerical-error CheckResults pass.
No expected engineering/code value was invented. No engineering function was mocked.
A concurrency test's initial exact float comparison was corrected to the same 1e-12
relative comparison already used in analytical tests. The expected reactions remained
±12 kN; raw roundoff (for example −12.000000000000002 kN) was preserved.

The result hash agrees across repeated source runs, isolated source workers and both
frozen execution paths:

```text
33431478a4aa16c5d5c11c4fcbe09c69dfd57c00c00823b6bce440893fb9c1b0
```

| Gate | Observed outcome |
|---|---|
| Final pytest suite | **190 passed, 0 skipped** |
| Ruff lint / formatting | **Clean; 68 Python/spec files formatted** |
| Pinned dependency consistency | `pip check` passes |
| Source headless selftest | PASS, actual OpenSees and required resources |
| Source GUI selftest | PASS, real Qt window + spawned solver |
| Linux PyInstaller onedir build | Successful; supplementary only |
| Frozen headless and GUI selftests | PASS with external Python/library paths removed and unrelated cwd |
| Frozen GUI platform | `offscreen`; not a Linux graphical desktop or Windows certification |
| Windows build / clean VM / CI artifact at this historical checkpoint | **Not run then — current Windows CI evidence is at the top of this report; clean-VM acceptance remains pending** |

The suite includes 15 real Qt tests, including thread-affinity, queued-result cancellation,
re-entry and shutdown/child-cleanup checks. Additional input-boundary tests reject wrong
top-level types, underflow-prone diagnostic forces and ambiguous catalogue schema versions;
none supplies or changes engineering-code values.

Evidence: [source selftest](docs/evidence/m0b/source-selftest.json),
[source GUI selftest](docs/evidence/m0b/source-gui-selftest.json),
[frozen selftest](docs/evidence/m0b/linux-frozen-selftest.json),
[frozen GUI selftest](docs/evidence/m0b/linux-frozen-gui-selftest.json),
[quality-gate output](docs/evidence/m0b/quality-gate.txt), and
[environment/build record](docs/evidence/m0b/environment.json).
The record identifies application/packaging commit `fd261de`, source file hashes,
the full Linux bundle inventory and actual build-log warnings. Build products and
native scratch dependencies are ignored, not committed; the 337 MiB bundle is not
archived as a persistent release. Source, tests and frozen evidence use the same code.

### Packaging findings and limits

The actual Windows wheel metadata and loader require Python 3.12 x64. Its PE imports
were inspected at the original checkpoint; actual CI execution has now passed as recorded
above, while separate clean-Windows testing remains required. The pinned build uses
Python 3.12.10 / OpenSeesPy 3.7.1.2 / PySide6 Essentials 6.8.3 / PyInstaller 6.14.2.

The restricted Linux host lacked graphics libraries and a matching libpython shared
runtime. Native prerequisites and a CPython 3.11.2 shared runtime with the host's
builtin-module set were built for this supplementary test. The first frozen smoke
exposed a missing builtin and then a missing graphics library; those were resolved,
not skipped. The final smoke runs without the developer LD_LIBRARY_PATH. Optional
XCB/GTK plugin dependency warnings remain; only offscreen Linux execution is claimed.
See [packaging details](docs/packaging-spike.md).

The Linux bundle occupies about 337 MiB on disk. This is **not an idle-RAM measurement**.
Windows cold-start, idle-memory, antivirus and DPI acceptance are not claimed.
No QtWebEngine files or external absolute symlinks were found in the Linux bundle.

### UI evidence and feedback gate

These are real `widget.grab()` captures, not mockups. Checked states use actual solver
runs. All implemented main pages (one M0b diagnostic page, not the nine future M13
pages) were captured in both themes. Twelve captures and three manifests are saved.

![Light diagnostic](docs/screenshots/m0b/light-1366x768-scale-1-checked.png)
![Dark diagnostic](docs/screenshots/m0b/dark-1366x768-scale-1-checked.png)

| Viewport / scale | Light | Dark |
|---|---|---|
| 1366×768, idle | [Capture](docs/screenshots/m0b/light-1366x768-scale-1-idle.png) | [Capture](docs/screenshots/m0b/dark-1366x768-scale-1-idle.png) |
| 1920×1080, idle | [Capture](docs/screenshots/m0b/light-1920x1080-scale-1-idle.png) | [Capture](docs/screenshots/m0b/dark-1920x1080-scale-1-idle.png) |
| 1920×1080, checked | [Capture](docs/screenshots/m0b/light-1920x1080-scale-1-checked.png) | [Capture](docs/screenshots/m0b/dark-1920x1080-scale-1-checked.png) |
| 1366×768, 125%, checked | [Capture](docs/screenshots/m0b/light-1366x768-scale-1.25-checked.png) | [Capture](docs/screenshots/m0b/dark-1366x768-scale-1.25-checked.png) |
| 1366×768, 150%, checked | [Capture](docs/screenshots/m0b/light-1366x768-scale-1.5-checked.png) | [Capture](docs/screenshots/m0b/dark-1366x768-scale-1.5-checked.png) |

Viewports above are **logical pixels**. Manifests record physical pixel sizes and
result hashes. These do not certify native Windows scaling. The minimum 1100×700
logical window conflicts with fitting a 1366×768 physical screen at larger scaling;
resolve that trade-off before M13. Prototype content is scrollable. Contrast tests
check text token pairs ≥4.5:1 and KPI fit/accessibility tests pass.

**Please review the Light/Dark screenshots and provide design feedback before the next
UI milestone.** No user design approval has been assumed.

### External blockers and human-verification checklist

- [x] Repository workflow access restored; fixes pushed on `arena/4feb7a32-struct-ai`.
      Both actual CI workflows passed; evidence is linked above. No PR, installer or
      commercial release was created.
- [x] User explicitly approved the public diagnostic upload; manual run `45991582390`
      published the seven-day EXE bundle. Public artifacts are not private or licensed
      for commercial redistribution merely because they carry a diagnostic label.
- [ ] Build on Windows 11 x64 and run both frozen selftests on a clean VM without Python.
- [ ] Repeat the clean-VM test with the downloadable CI artifact; retain hashes, exit
      codes and screenshots.
- [ ] Resolve OpenSeesPy commercial redistribution licensing and audit all dependency obligations.
- [ ] Confirm Windows versions/architecture and native DPI/performance requirements.
- [ ] Review benchmark conventions, numerical tolerances and source-to-output traceability.
- [ ] Supply authorised M1 code values, clauses/editions and applicable amendments.
- [ ] Resolve building geometry/scope, site/soil, occupancy, infill, materials, exposure,
      cover, aggregate, fire resistance and optional wind. No defaults have been selected.

The full structural design assistant is **not complete**. This deliberately stops at
the unfulfilled M0b acceptance gate rather than inventing data or bypassing verification.
