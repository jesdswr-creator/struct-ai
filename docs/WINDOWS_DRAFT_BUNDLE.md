# Windows component / axial-pad desktop — internal-use draft bundle

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
**Current source: all 296 code records are unverified. NOT a complete structural-design application.**

The current source includes the separate [draft spectrum-ordinate calculator](UPLOADED_STANDARDS_REVIEW.md)
and the bounded [M5 load-effect combiner](LOAD_COMBINATIONS_PLAN.md). The historical Windows
binaries below predate these later source features; changing source does not update an EXE.

## Historical 9c0587c delivery — bounded modal mechanics

**[Download Windows EXE + required runtime — 66,181,360-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/48495775827/artifacts/16379553977)**

Extract the whole ZIP and keep `_internal` beside `struct_ai.exe`. The unsigned internal-use
bundle includes the [bounded eigenmode experiment](MODAL_FRAME_PLAN.md), not response-spectrum
analysis or building design. Its [Windows source/frozen gate](evidence/modal-frame/windows-9c0587c.json)
passed 2,797 tests, lint and actual source/frozen modal result/report comparison; the separate
[Linux source gate](evidence/modal-frame/source-9c0587c.json) passed 2,797 tests using scratch
offscreen graphics libraries. The API reports expiry **2026-12-17 08:07:45 UTC**; GitHub
sign-in may be required. ZIP/EXE hashes are API/CI observations, not independently rehashed.
Neither runner establishes clean-machine, physical-DPI or professional acceptance. No result
is for construction.

The older [ea8cf6a Windows rigid-floor checkpoint](evidence/rigid-frame/windows-ea8cf6a.json)
predates this modal increment. Identify any binary by its exact manifest/source commit; older
binary tests do not validate new source.

## Historical a60fc19 delivery — draft weight and directional templates

**[Download Windows EXE + required runtime — 66,116,973-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/48323035784/artifacts/16297829784)**

Extract the whole ZIP, keep `_internal` beside `struct_ai.exe`, then open the EXE. This unsigned
internal-use draft adds [allocated seismic weights and directional factor subsets](SEISMIC_WEIGHT_COMBINATION_PLAN.md)
inside the UI. Its [Windows source/frozen gate](evidence/multicase-frame/windows-a60fc19.json)
passed 2,698 tests and compared the new results/reports. GitHub sign-in may be required; the
API reports expiry **2026-12-16 15:00:28 UTC**. ZIP/EXE hashes are API/CI observations, not
independently rehashed. The runner is not clean-machine, physical-DPI, real-project or licensed
engineer acceptance. This is **not** complete seismic loading, project combinations, member
or building design, and is not for construction.

## Historical c79d6ba delivery — explicit surface snapshot in the frame

**[Download Windows EXE + required runtime — 65,983,259-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/48067646448/artifacts/16173935695)**

**Extract All → keep `_internal` beside `struct_ai.exe` → open the EXE.** This unsigned
internal-use draft adds the [explicit one-component surface-frame workflow](SURFACE_FRAME_PATTERN.md).
It is still a mechanics experiment, not slab, seismic or building design. The Windows
[build record](evidence/surface-frame/windows-c79d6ba.json) reports **2,592 tests**, lint and
actual source/frozen checks, including matching surface-frame JSON/report; 76 targeted tests
overlap the full suite. The first `2210932` candidate failed the minimum-window layout check
and published no bundle; its [failure record](evidence/surface-frame/windows-2210932-failed.json)
is preserved. The separate [Linux source gate](evidence/surface-frame/source-c79d6ba.json)
passed 2,592 tests, lint and source smokes with an offscreen scratch Qt bridge.

GitHub API artifact ID **16173935695**, expiry **2026-12-15 13:39:41 UTC**; sign-in may be
required. API-reported ZIP SHA-256:
`db2e66ea638901a0d244a2774da898ad0188ca69402061346d5b92b5864fdfea`. CI-reported EXE
SHA-256: `eaca583a4c2ef9f1581bf5447f761b7db3c82951dbc5642c776382ec071d292a`. This artifact
has **not** been independently downloaded or locally rehashed here; these are API/CI metadata.
No clean-machine, native-DPI, live-model, real-project, current-code or professional acceptance
follows. The EQ26 Table 27/12 discrepancy remains unresolved.

## Historical 69724f7 delivery — explicit one-way load take-down

**[Download Windows EXE + required runtime — 65,961,520-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/48042101333/artifacts/16161816104)**

**Extract All → keep `_internal` beside `struct_ai.exe` → open the EXE.** This unsigned
internal-use draft includes the separate one-way surface-load calculator, manual frame
combinations and prescribed lateral mechanics. In **this `69724f7` bundle**, surface loads
are not applied to the frame. The later source [snapshot-to-frame mode](SURFACE_FRAME_PATTERN.md)
is not in this binary. Neither feature is a slab, seismic or building design.
[Surface scope and usage](SURFACE_LOAD_TAKEDOWN.md) · [Frame scope](GRID_FRAME_EXPERIMENT.md).

Source **`69724f71813b7bcd0318473cfec709e5a9f83fe0`** passed **2,516 Linux tests** and
**2,516 Windows tests**, lint and source/frozen checks on the Windows CI runner. Its 63 targeted
surface tests overlap the full suite. The actual packaged surface JSON/report and eight frame
fixture files matched source. The Linux source UI tests used an offscreen scratch bridge, not
real-graphics acceptance. [Source evidence](evidence/surface-load/source-69724f7.json) ·
[Windows evidence](evidence/surface-load/windows-69724f7.json).

GitHub API artifact ID **16161816104**, expires **2026-12-15 11:07:18 UTC**; sign-in may
be required. API-reported ZIP SHA-256:
`ea177e886085295680aa5f86f5e925877330d54604d1430afd617ee95574bfdb`. CI-reported EXE
SHA-256: `7b7880441ae3aaefffaf451568bc4bdac5b3d262a865acd6326ec2d9aa539de3`. These are
not independent local rehashes: the sandbox could not follow the GitHub storage redirect.
This is not an installer, current-code verification, building design, clean-machine/physical-DPI
acceptance or licensed-engineer approval. The EQ26 Table 27/12 discrepancy is still unresolved.

## Historical 1a0e49b delivery — readable shear scope and frame stations

**[Download Windows EXE + required runtime — 65,881,905-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47822516899/artifacts/16062911814)**

**Extract All → keep `_internal` beside `struct_ai.exe` → open the EXE.** This unsigned
internal-use draft includes the experimental single-case frame/stations and explicit ordinary
beam shear member/action classifications. It is not complete building or seismic design.
[Exact frame scope](GRID_FRAME_EXPERIMENT.md) · [Shear scope and old-file migration](M2_BEAM_CHECKS.md).

- Source **`1a0e49b05d682ef1b2a31544072c12c4971c1e31`**; successful
  [Windows run 47822516899](https://github.com/jesdswr-creator/struct-ai/actions/runs/47822516899).
  One artifact **16062911814**; API expiry **2026-12-14 13:01:34 UTC**. GitHub sign-in may
  be required; the artifact has seven-day retention.
- **2,313 Linux and 2,313 Windows tests**, Ruff/format/pip and EQ26 replay passed. Windows also
  ran 50 targeted shear/history/readability tests (already included in the full suite).
  Actual Windows source/frozen comparisons passed for 49 section commands, 50 desktop flows /
  167 files, 15 assistant-fixture flows / 16 semantic files, the frame result/report, solver,
  and eight synthetic PDF cases. The fixtures are not live-model or real-project evidence.
- ZIP SHA-256 from the GitHub API:
  `1e3c171926d02dee07ce9d5875054dfc47c6a673ebafc5832ac2b006e776037e`.
  EXE SHA-256 from CI:
  `86ce6c072682e69d4f03caf2a445da728c8a3ad84e8c7f952e6ccb4e10160a3f`.
  These are **API/CI observations, not independent local rehashes**.

This is not an installer, clean-machine/physical-DPI acceptance, controlled-code verification
or licensed-engineer approval. [Full checks and limitations](evidence/shear-scope/windows-1a0e49b.json).
The bundle is a snapshot of that source commit; this later documentation records the completed
run and does not alter the EXE.

## Historical cb78a62 delivery — shear scope guard

**[Download intermediate Windows EXE + required runtime](https://github.com/jesdswr-creator/struct-ai/actions/runs/47817222257/artifacts/16058189652)**

This `cb78a62` bundle contains the experimental frame and explicit shear member/action guard;
2,309 Windows tests and all source/frozen gates passed on the CI runner. A subsequent source
review found clipped classification labels in Linux/offscreen testing; this binary predates the
readability fix. [Exact identity, checks and limitations](evidence/shear-scope/windows-cb78a62.json).
Extract the whole ZIP and keep `_internal` beside `struct_ai.exe`. This is an unsigned internal-use
draft, not a complete building design, clean-machine acceptance or engineering approval.

## Historical 9f17713 delivery — PDF-first intake

**[Download Windows EXE + required runtime — 65,820,693-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47759598491/artifacts/16034303103)**

**Extract All → keep `_internal` beside `struct_ai.exe` → open the EXE → Project.** The PDF
workflow supports local preview/text and human facts; optional vision requires a separate local
Ollama installation, a vision-capable model and explicit page consent. No weights are bundled;
model observations never fill engineering facts. Building design remains unavailable.
[PDF workflow and privacy](PDF_INTAKE.md).

- Source **`9f177134934b30fe689ae3f02ee85ec9e2a625f6`**; successful
  [Windows build 47759598491](https://github.com/jesdswr-creator/struct-ai/actions/runs/47759598491),
  one artifact **16034303103**, seven-day retention. Sign-in may be required.
- **1,871 Windows tests / 659.03 s, zero skips**, Ruff/format, pip and EQ26 PASS. Actual source
  and frozen Windows PDF/vision-fixture smokes passed eight cases with same-host comparisons.
  The frozen solver, 45 section, 47 desktop and 14 assistant flows also passed.
- ZIP SHA-256 as reported by the GitHub API:
  `0fd2852c81f6dca580c9cfafdfe5d5ac01f33ae35be5a5718116fdc6f1903480`.
  EXE SHA-256 as observed in CI:
  `b6f608caebbf834a63a5500a577d828fedb69deeb9a0489493f81ffc05ca39c5`.
  The manifest inventories 390 files, excluding itself. The artifact was not independently
  downloaded and rehashed here.

This is an unsigned internal-use portable draft, not an installer, clean-machine or physical-DPI
acceptance, live-model test, real-drawing review or engineering approval. Windows CI ran on a
build runner, not a new no-Python target. [Full evidence and boundaries](evidence/pdf-intake/README.md).
Documentation-only commits after `9f17713` do not change the EXE or trigger a new build.

## Historical 396cc5e delivery — straight transfer and local-model test (no PDF intake)

**[Download Windows EXE + required runtime — 55,166,507-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47327120437/artifacts/15839071499)**

**Extract All → keep `_internal` beside `struct_ai.exe` → open the EXE → Columns.**
Deterministic forms are designed to run without installing Python or Ollama; no clean target
was tested for this version. The optional model test requires a separately installed Ollama and
an explicitly selected local model. No model weights are bundled.

- Source **`396cc5eacc35f8976b036d673de0c408cfa45579`**; successful
  [Windows build 47327120437](https://github.com/jesdswr-creator/struct-ai/actions/runs/47327120437),
  one artifact **15839071499**, API-reported expiry **2026-12-11 11:54:13 UTC**. GitHub sign-in
  may be required; the artifact has seven-day retention.
- **1,813 Windows tests / 581.49 s, zero skips**, Ruff/179-file format, pip and EQ26 PASS.
  Actual frozen solver, **45 commands**, **47 desktop flows / 161 full-file comparisons** and
  **14 assistant-fixture flows / 15 semantic comparisons** passed on Windows Server 2025 with
  the native Qt `windows` plugin. The inventory contains **326 files**, excluding the manifest.
- ZIP SHA-256 from GitHub API:
  `54c13c18a2ce5545718c892b43c1c4dbb2188c9a9e3b4388ac361c2031c968ce`.
  EXE SHA-256 from actual frozen CI tests:
  `8ea189ff21933ef2283155c6d35f4421849b379a58fca113eb42171c8cb5399f`.
- **Twelve tools** include straight, uniform continued-bar axial-transfer subchecks; no dowels,
  laps, bends, complete connection or foundation design. The fixed public 30-prompt test is
  in **Local assistant → Connection**, with explicit model selection and confirmation.
  [Transfer limits](FOOTING_TRANSFER.md) · [Ollama test](OLLAMA_TEST.md).

The sandbox's attempt to download the artifact failed after GitHub redirected to an external
blob host. ZIP/EXE hashes are **API/CI observations, not independent local byte rehashes**;
native screenshot bodies were not reviewed. The optional assistant tests used a prescribed HTTP
fixture, not a live model. This unsigned internal-use portable draft is not an installer,
commercial release, clean-Windows/physical-DPI acceptance or engineer's approval.
[Verification and boundaries](evidence/transfer-ollama/README.md) ·
[Exact native observations](evidence/transfer-ollama/native-summary-396cc5e.json).

The historical **8219032** artifact below does **not** include the transfer tool or fixed test.

## Historical 8219032 delivery — guided forms and axial square pad

**[Download Windows EXE + required runtime — 55,125,386-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47272682574/artifacts/15811468784)**

**Extract All → keep `_internal` beside `struct_ai.exe` → open the EXE → Columns → Start square footing.**
No Python, command prompt, Ollama or weights are required for deterministic forms.

- Exact source **`8219032425fafbbae9d1b1c1c0ea3ac8a65ecda6`**; successful
  [build/publication 47272682574](https://github.com/jesdswr-creator/struct-ai/actions/runs/47272682574).
- **Eleven tools**, guided Back/Next groups, optional all-input review. The axial pad asks for
  soil-report capacity/basis, checked service/factored reactions, geometry and material choices;
  weights, width, stresses and bottom-bar candidates are calculated. No inferred project facts.
- Exactly **one artifact**, **15811468784**, `struct-ai-windows-x64`; API-reported expiry
  **2026-12-11 05:25:26 UTC**. Seven-day retention; sign-in may be required.
- ZIP SHA-256 observed from API:
  `636da61c1e475e3cff2b4808f5981b18f1051f7012470194345263d812e215b0`.
- EXE SHA-256 observed by all four actual frozen test batches:
  `d388b9c17688245182d6ec5e34fcf5b2865e5e9758c06e16ecfb0f3ab445866a`.
- **1,722 Windows tests / 326.02 s, zero skips**, Ruff/168-file format/pip and independent EQ26
  replay pass. Actual frozen solver, **40 commands**, **44 desktop flows / 150 complete files**,
  **13 assistant protocol flows / 14 semantic files** pass against the same-host source.
- Final CI inventory: **324 files excluding the manifest**. One unchanged Windows workflow/job,
  one EXE/runtime artifact. No separate evidence artifact, repeated native capture job or CMD launcher.

The manifest identifies `draft_square_footing_checks_available: true` and
`complete_foundation_design_available: false`. **Dry, level, unsurcharged, concentric axial-only**
uniform pad, centred column, one soil/backfill weight and 300–1000 mm thickness. No pedestal,
moments/lateral/uplift, groundwater or footing interaction. Column connection/dowels, settlement,
full durability/serviceability and complete foundation/building design are not checked.
[Inputs and exact limits](SQUARE_FOOTING.md).

[Native identity/gates](evidence/simple-footing/native-summary-8219032.json) ·
[Source/native verification and real UI review](evidence/simple-footing/README.md).
These are **API/CI observations, not an independent local ZIP/EXE rehash or native image-body
review**. The build host is Windows Server 2025 / Python 3.12.10, not a new clean no-Python target.
The unsigned internal-use portable bundle is not an installer, commercial release or engineer's
approval. Earlier user-reported clean-machine acceptance is not transferred to this revision.

The following links are historical. **13da13e does not contain the pad or guided forms.** Later
documentation-only commits do not change the new EXE/source identity or trigger another build.

## Historical 13da13e delivery — one EXE/runtime artifact

The owner requested EXE output only. Actions now has **one Windows job**, publishing only
**`struct-ai-windows-x64`** after the full suite and actual source/frozen comparisons pass.
No separate evidence/screenshot artifact or `ci-evidence` runtime copy. PRs do not publish and
docs-only pushes do not rebuild. Seven-day retention and internal-use/licensing limits remain.

**[Historical beam-confinement EXE + required runtime — 55,087,605-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47037792198/artifacts/15686572775)**

- Source **`13da13e1fe8ca164382649ec696991c3c9317805`**; successful
  [build/publication 47037792198](https://github.com/jesdswr-creator/struct-ai/actions/runs/47037792198), automatically triggered by the authorised push.
- Exactly **one artifact**, ID **15686572775**, `struct-ai-windows-x64`. API reports expiry
  **2026-12-10 05:01:52 UTC**; seven-day retention. Sign-in may be required to download.
- ZIP digest observed from GitHub API:
  `c78e6db7ffb9c187bb2d213185927aac267592728c013cc9fb4f923fbc96510d`.
- EXE SHA-256 observed consistently by all four actual frozen test batches:
  `2533777a689f722261a8913b84136694871325185673f9bde9996cd0955c987e`.
- **1,643 Windows tests / 590.85 s**, Ruff/format/pip and independent EQ26 replay pass.
  Actual native `windows` Qt: frozen solver, **31 commands**, **36 desktop flows / 125 complete
  exported-file comparisons**, **11 assistant flows / 11 semantic-file comparisons** pass.
- Final CI inventory: **322 files excluding the manifest**, no copied CI evidence or external
  CMD launcher. Local source separately passes 1,643 tests / 455.07 s and real UI/capture gates.

These identities are **API/CI observations, not a local ZIP/EXE rehash or native image-body review**.
The build host is Windows Server 2025 / Python 3.12.10, not a clean no-Python Windows 11 machine.
[Exact observed metadata and gate summaries](evidence/beam-confinement/native-summary-13da13e.json).
The following historical links identify older bundles, not this update. Later documentation-only
commits do not change this EXE or trigger another build.

The ten-tool source now includes **Beams → Ductile beam → supplied 7.6 confinement**: explicit
outer core/layout, both single-bar area branches, special length/spacing and h checks. Existing
shear/6.3 requirements remain. Old beam workspaces open with new controls blank and old history
unchanged. [Usage](M4_DUCTILE_COMPONENTS.md) · [Evidence](evidence/beam-confinement/README.md).

**Extract All → keep `_internal` beside `struct_ai.exe` → double-click the EXE.** No Python,
CMD launcher, Ollama or model is required for deterministic forms. The root includes only the
EXE, required runtime, short safety/launch README and file/source manifest. Samples, notices,
fonts and code data are application resources; detailed guides/history remain in the repository.
This is unsigned and not an installer, complete member/building design or new clean-machine acceptance.

## Historical M4 component update — f5ad85d; verified but not published

At this earlier checkpoint, the ten-tool source added **Ductile beam**, **Column confinement**,
and **Joint supplied strength/shear** forms. **f5ad85d7031b826875b0df1f0fbcb5fcfc888406** passed
[source CI 46667002448](https://github.com/jesdswr-creator/struct-ai/actions/runs/46667002448)
and [Windows build 46667002402](https://github.com/jesdswr-creator/struct-ai/actions/runs/46667002402):
1,566 tests on both source platforms and the native build, actual frozen solver, 28 commands,
33 desktop flows/115 source files, 11 assistant flows/11 semantic files, 44 new component
captures and the 848-file final distribution inventory. **No EXE was published at that checkpoint.**
These tools use explicit external evidence, preserve strict equality failures, and do not
complete M4 or building design. [Usage and limits](M4_DUCTILE_COMPONENTS.md) ·
[Source/native gate record](evidence/m4/README.md).

The previous **98702ee** download below has 181 records and seven tools, **not M4**. A new bundle
must identify `draft_ductile_component_checks_available: true` and
`complete_ductile_design_available: false` in `DRAFT-BUNDLE-MANIFEST.json`. Native EXE SHA-256 from CI is
`76c53ca6a5e278ae6c236a3a5a779a57d53f89e923929265935f55fbfb7ea0d8`, not a local rehash.
The push build deliberately skipped binary upload. Its
[evidence artifact](https://github.com/jesdswr-creator/struct-ai/actions/runs/46667002402/artifacts/15500065999)
is **not an executable download**. [Exact API/CI boundary](evidence/m4/native-summary-f5ad85d.json).
That historical checkpoint required a separate publication opt-in. The latest EXE-only request
now authorises the lean push publication recorded above. No prior clean-machine acceptance
is transferred to either update.

## Historical published EQ26 / mixed-cage Windows update

**[Download the updated Windows EXE + runtime — 57,263,854-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/46638464857/artifacts/15484646280)**

- Source **`98702eebe80cbca962555b405f98ea4f917fc592`**; successful authorised
  [publication 46638464857](https://github.com/jesdswr-creator/struct-ai/actions/runs/46638464857).
- Binary artifact **15484646280**, `struct-ai-windows-x64-ollama-desktop`; API expiry
  **2026-12-08 11:50:04 UTC**.
- Artifact ZIP SHA-256 from GitHub API:
  `eb188bcd2e90ae5168a5be439ed71e5d0a6db6a39b4c8d7a1f43760e63ea591a`.
- EXE SHA-256 from the publication's actual frozen tests:
  `a818c8164e8a5a4730c99dc3bf65f813e77bbafdb7324337bcf4f7166c3ec9e9`.
- **1,309 tests / 336.91 s**, independent EQ26 reproduction, real frozen solver, **20 command
  paths, 21 desktop flows / 78 source-file comparisons, nine assistant protocol flows / eight
  semantic comparisons**, captures and the **698-file** final inventory passed before upload.
- [Evidence artifact 15484996310](https://github.com/jesdswr-creator/struct-ai/actions/runs/46638464857/artifacts/15484996310):
  **37,413,172 bytes**, API expiry **2026-12-08 11:50:10 UTC**; ZIP SHA-256
  `49b300c964b981c90b1f26f4367368def298ec45ece87148dd2a8374878a9753`.

**Extract All → keep `_internal` → open struct_ai.exe → Beams / Columns → Load SAMPLE… → EQ26.**
For a column reference, select the method manually, review the interpretation and acknowledge
unverified data before Run. **Outputs → EQ26 reference comparison & limits…** opens the recorded
reading view and exact Markdown. No CMD, AI runtime or model is required for these tools.

The ZIP/EXE hashes are API/CI observations, **not local archive rehashes**. No signed artifact
redirect was followed in this restricted environment; native screenshot bodies were not locally
reviewed. Actual native Windows execution and source/frozen comparisons passed. This remains an
unsigned internal-use draft, not a complete building designer, installer or clean-machine acceptance.
[Exact publication summary](evidence/eq26/publication-summary-98702ee.json).

The published EQ26 source added **explicit mixed-diameter symmetric cages**, **128 opt-in EQ26 inputs**
and a native **Outputs → EQ26 reference comparison & limits…** viewer. The historical 099ef0e
download below **does not contain these additions**. An EQ26 bundle must identify
`eq26_reference_section_inputs_available: true`, `eq26_reference_case_count: 128`, and
`symmetric_mixed_diameter_cage_available: true` in `DRAFT-BUNDLE-MANIFEST.json`.

The reference found real differences: **Table 27 / combination 12 remains REVISE SECTION** for
both tested conditional layouts. No whole-building or current-code verification is claimed.
[Full comparison](EQ26_REFERENCE_COMPARISON.md) · [Source/native/publication evidence](evidence/eq26/README.md).

**Bundled documents are a pre-publication snapshot** and may still describe the new upload as
pending or show historical download links. This repository handoff records the completed
publication above. The bundle manifest identifies **98702ee**; a later documentation commit
changes neither that EXE nor its hash. The automatic push build **46638466469** also passed all
native gates but correctly skipped binary upload; only manual **46638464857** is the new download.

## Earlier published column-enabled Windows download — no EQ26 or mixed cages

**[Download EXE + runtime — 56,750,287-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539/artifacts/15461343310)**

- Source **`099ef0ec07bf338435b6e25381a3c91df0df6eff`**; successful manual [publication 46595420539](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539).
- Artifact **15461343310**, `struct-ai-windows-x64-ollama-desktop`; API expiry
  **2026-12-08 07:12:25 UTC**. Contains **seven tools, including columns**, not the older six-tool build.
- ZIP SHA-256 from the artifact API:
  `b82d1988a366ec4f717cc1166d4bb01de35aaf5462e433425f15a200d2a43de4`.
- EXE SHA-256 from the actual publication frozen tests:
  `2a334f7fac3dcf6774b938f95a8beb27e69a23c52eb5e2393ab03af46a54e86a`.
- **964 tests / 260.32 s** plus all native frozen/source comparisons, captures and the
  **658-file** final inventory passed before both uploads. Windows/Ubuntu source CI also passed.
- [Publication evidence archive](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539/artifacts/15461278634): **31,573,582 bytes**,
  artifact **15461278634**, expires **2026-12-08 07:12:32 UTC**.

**Extract All → keep `_internal` → open struct_ai.exe → Columns.** No CMD is required.
Optional Ollama is installed separately; deterministic forms run without AI. These hashes are
API/CI observations, not a local ZIP/EXE rehash. The unsigned bundle is a scoped draft, not
complete column/member/building design or clean-machine acceptance.

Bundled documents are a **pre-publication snapshot** and may discuss publication as a separate
step. This repository page records the completed upload. The manifest identifies source 099ef0e;
a later documentation commit does not rebuild it. [Exact record](evidence/columns/README.md).

## Earlier M3 verification checkpoint — native source/frozen gates passed

The seven-tool revision adds **Columns → short rectangular section assessment** to the six
beam tools and optional review-only Ollama. Engineering implementation is
`923d6a9095d2de889ab3981fb3aead248cf5252c`; the accompanying reviewed documentation/build revision
is **`ad347ae9a9b85054cea681cae7d3d4265cbeb151`**.

- [Source CI 46593682059](https://github.com/jesdswr-creator/struct-ai/actions/runs/46593682059):
  **964 tests pass on Windows / Ubuntu**, 150.23 s / 140.70 s respectively, plus lint, dependency,
  actual solver and source-assistant gates.
- [Windows build 46593681910](https://github.com/jesdswr-creator/struct-ai/actions/runs/46593681910):
  **964 tests / 265.96 s**, actual windowed onedir EXE, native frozen solver, 20 section-command,
  17 desktop and nine assistant-protocol paths, full source comparisons and all captures PASS.
- Final distribution inventory: **658 files**, excluding the manifest itself. The automatic
  push build deliberately **did not upload the binary**; a successful build is not a download.
- [Evidence archive](https://github.com/jesdswr-creator/struct-ai/actions/runs/46593681910/artifacts/15459619708):
  31,570,868 bytes; API-reported expiry **2026-12-08 06:59:29 UTC**. This is test evidence, not the EXE.

This page may be copied into a bundle **before that bundle's publication**. Check
`DRAFT-BUNDLE-MANIFEST.json` for the actual source and file inventory. Repository documentation
can postdate a binary; the latest download identity is recorded separately in the repository's
README and column evidence. No unobserved publication is implied by these instructions.

[Exact API/CI records and retrieval limits](evidence/columns/README.md).
Attempting to retrieve a source-CI archive returned EOF after the artifact redirect. Native
Windows image bodies were not locally reviewed, and no native EXE/ZIP was independently
rehashed in this sandbox. Actual Windows source/frozen execution and image generation passed
on the runner. Linux offscreen images were visually reviewed separately.

## Current source UI — eight-page workspace

This describes the current source, not the older downloadable EXEs listed above; each older
binary retains its release-specific page layout and startup flow. Verify the intended source
revision in the manifest before relying on a packaged app. Column tools identify
`draft_column_interaction_available: true`; the pad additionally identifies
`draft_square_footing_checks_available: true`, not complete foundation design.

1. For a matching Windows bundle, choose **Extract All** into a writable folder. Keep `_internal`
   and every runtime file beside `struct_ai.exe`; do not copy just the EXE.
2. Open the app. It starts on **Calculate** with blank inputs and no result; there is no global
   startup acknowledgement dialog. A persistent scope notice remains visible.
3. Select one of the twelve beam, column, joint or footing section/component tools. All applicable
   input groups are visible by default; turn off **Show all inputs** for optional **Back / Next**
   steps. Switching an edited calculation asks before discarding it.
4. Enter explicit facts or opt into **Load SAMPLE…** / **Import input…**. Samples do not auto-run,
   and unverified-code fields reset to No. Review every field-level declaration. Column tools also
   require externally determined lengths and a **manually selected method**. Direct mode fails
   detected raw nonconvexity; the separately named conservative inner-domain option can only
   reduce actual-Pu raw capacity. It is a software restriction, **not a code factor**.
5. Select **Run calculation**. The first **Result** tab summarizes only the returned status,
   checks and service-provided summary/quantities. Inspect **Quantities / Checks / Trace / JSON**
   and column **P–M curves** for detail. Raw warnings and reductions remain visible; a plotted
   cross or curve is not a biaxial pass or capacity lookup for another load case.
6. The sidebar order is **Calculate → Checks → Outputs → Project → Model → Loads & seismic →
   Analysis → Settings**. The Checks page provides the failed-only filter; Outputs exports new
   JSON/Markdown files. Project contains section-workspace save entry points and a collapsed,
   optional PDF-intake card. Model is not implemented; Loads & seismic and Analysis retain their
   explicit experimental scope notices. These are not building-design stages.
7. Use **Save/Open** for a section workspace; stored results are historical until rerun. **Cancel**
   suppresses partial or late results. The solver benchmark is under **Analysis → Open solver
   diagnostic** and is not building analysis.
8. Optional AI: install/start Ollama separately, then **Local assistant → Connection**. Connect,
   explicitly consent to a model download or select an existing compatible model, then review
   every proposal. Applying fields never runs engineering or selects the column method. Neither
   Ollama nor weights are needed for ordinary forms.

The **older** runtime folders included `DESKTOP-GUIDE.md`, `LOCAL-ASSISTANT-GUIDE.md`,
`M1-BEAM-FLEXURE.md`, `M2-BEAM-CHECKS.md`, **`M3-COLUMNS.md`** and
**`M3-DRAFT-DESIGN-BASIS.md`**. An EQ26-enabled bundle also contains
**`EQ26-REFERENCE-COMPARISON.md`**, **`EQ26-REFERENCE-PLAN.md`** and its compiled-in reference
chooser/reading view. Select EQ26 cases through **Load SAMPLE…**; columns require an explicit
method choice after loading. Printed discrepancies and conditional restraint/layout assumptions
remain visible. An M4-enabled bundle additionally includes **M4-DUCTILE-COMPONENTS.md** and
**M4-DRAFT-DESIGN-BASIS.md**. Copied Markdown may contain repository-relative links; the
original documents/evidence are available in the source repository. Raw frozen/source smoke
reports were also under those older bundles' `ci-evidence` folders. The current lean bundle
has neither these copied guides nor raw CI evidence; its short README links to the repository.

The older optional `RUN-SAMPLE-SECTIONS.cmd` launcher included the explicitly conservative
column SAMPLE, but **is not required** for any implemented desktop tool. Its underlying frozen
commands are tested; the interactive batch/Notepad flow has not been observed end-to-end here.

## Current source capability — confirm the actual bundle's manifest

The current source provides twelve section/component calculations: six M1/scoped M2 beam tools,
one M3 column tool, three M4 **supplied-component subcheck** tools and two bounded
square-footing/transfer checks. All applicable groups are visible
by default; **Back / Next** guidance is optional. Beam, column, joint and footing tools share the
calculation-first **Calculate** page, with separate **Checks** and **Outputs** pages. The eight
sidebar pages are **Calculate**, **Checks**, **Outputs**, **Project**, **Model**, **Loads & seismic**,
**Analysis** and **Settings**. The first result tab summarizes service-returned status/checks and
service-provided summaries/quantities. Project includes a collapsed optional PDF-intake card.
There is no global startup acknowledgement; persistent scope notices and operation-specific
confirmations remain. Real process-backed execution/cancel, trace/JSON, raw/inner column plots
with exact coordinate tables, explicit errors, safe section-workspace persistence, light/dark
themes, the OpenSees benchmark and optional local Ollama review controls are included. All
deterministic tools work offline. No AI server/runtime/model weights or Jan integration is
bundled. The older **98702ee** seven-tool download lacks M4 and has its release-specific UI.

M4 adds explicit strict/inclusive comparisons, beam capacity-shear and supplied 7.6 confinement
using external nominal end strengths/actions/core/layout, rectangular-column transverse subchecks and supplied four-direction SCWB/
joint shear. External capacities, effective geometry, material tests and drawings are **not
independently verified**. Full M4, action/capacity generation, anchorage/splices and joint ties
remain unfinished. Its synthetic samples are not product certificates or real design evidence.

Column scope is **supplied short rectangular symmetric-cage assessment**, not complete member
or automatic reinforcement design. It does not determine effective lengths, ties, column shear,
cover/spacing adequacy, laps/confinement, frame stability, SCWB or joint reinforcement. Direct
raw-locus acceptance remains bounded by numerical findings; the optional inner domain does not
prove the exact material locus universally convex.

It does **not** provide BuildingInput projects, building loads/combinations/3D/seismic analysis,
station envelopes, complete ductile/member detailing, bars/BBS, DOCX/DXF/XLSX construction exports, a signed
installer or verified current-code compliance. M2 fire/max-crack/deflection-chart and
current-amendment routes remain blocked. The section workspace is not a building project.

## Historical 099ef0e Windows gates actually exercised

- Exact-pinned clean venv → pip consistency → all **964 pytest cases**, zero skips → Ruff/format.
  Includes real installed `struct-ai-column` execution, not just an imported CLI callback.
- Actual PyInstaller **windowed onedir EXE**, native solver/Qt plugins, all code-data JSON,
  eleven SAMPLE resources, fonts/licences and local dropdown icons.
- Frozen headless/GUI solver diagnostics, each five independent checks, source equality and
  native `windows` Qt plugin; external Python/plugin/library overrides removed.
- **20 section-command paths**, including passing conservative columns, failed raw-curve and
  overloaded assessments, slender/current-code refusals and file protection. Complete returned
  source/frozen result/Markdown comparisons are mandatory.
- **17 native desktop flows / 61 complete source/frozen files**, including all seven tools,
  eleven explicit samples, failed shear/column checks, missing/slender refusals, cancel and
  historical reopen/rerun. No engineering kernel/output is mocked.
- **Nine native assistant UI/HTTP/process flows / eight complete semantic files**, including
  retained raw-column failures. These use prescribed HTTP replies, **not live model inference**.
- Separate source captures: all nine pages, two themes, both normal sizes and minimum logical
  window at 125%/150%; assistant controls and **72 column states** at the stated logical scales.
  Native frozen desktop also captures its actual window. No physical-DPI certification is implied.
- `DRAFT-BUNDLE-MANIFEST.json` hashes every final distribution file except itself, including
  docs, explicit samples and copied evidence. Manifest, EXE and artifact-ZIP hashes differ.
- Binary upload is permitted only after all gates pass and explicit manual draft publication
  is selected; automatic push/PR binary publication remains disabled.

The build host is **Windows Server 2025 / Python 3.12.10**, not a clean Windows 11 target.
CI with restricted environment is not proof that no system Python/Qt is installed. The earlier
user-reported clean Windows/no Python/Qt/OpenSees/Ollama, five GUI checks and both selftests
passing is preserved as reported; it does not automatically accept a newer binary.
Live-model/30-prompt/RAM, installer/signing and complete-building gates remain open.

## Developer/acceptance selftests — optional, not ordinary UI use

The EXE retains `--selftest`, `--gui-selftest`, `--desktop-selftest`, `--beam-flexure`,
`--beam-checks`, **`--column-interaction`** and (M4-enabled builds) **`--ductile-checks`**.
`--assistant-selftest` requires the developer's
explicit protocol fixture and is not a live-model acceptance test. Wait for a windowed EXE;
for example, in PowerShell using new evidence paths:

```powershell
$p = Start-Process .\struct_ai.exe -Wait -PassThru -ArgumentList '--selftest --output selftest.json'
$p.ExitCode
$p = Start-Process .\struct_ai.exe -Wait -PassThru -ArgumentList '--gui-selftest --output gui-selftest.json'
$p.ExitCode
$p = Start-Process .\struct_ai.exe -Wait -PassThru -ArgumentList '--desktop-selftest --output desktop-new\desktop.json'
$p.ExitCode
```

Quote paths containing spaces and use a **new directory** for each desktop test. A PASS report
must accompany exit 0. Section commands use exit **1** for a completed REVISE_SECTION result,
and **2** for input/data/file refusal. The first two selftests are solver diagnostics, not member
or building approval. Do not overwrite earlier acceptance evidence.

## Earlier published downloads — different capability

- **aa389c4**, [artifact 15385222926 / run 46432249930](https://github.com/jesdswr-creator/struct-ai/actions/runs/46432249930/artifacts/15385222926):
  56,024,817-byte six-beam-tool Ollama desktop, **NO columns**. API expiry 2026-12-07 13:55:35 UTC.
  [Its exact hashes and evidence](evidence/assistant/README.md).
- **923f57b**, artifact 15374091840 / run 46408318263: native beam forms **without Ollama or columns**.
  [Historical desktop evidence](evidence/desktop/README.md).
- **c60b6e9**, artifact 15202120175 / run 46004913427: diagnostic GUI and section commands,
  **without native beam forms, Ollama or columns**. [Historical M2 evidence](evidence/m2/README.md).

Do not use an earlier download as evidence that M3 is installed. Seven-day retention means
an artifact can expire; a link in old documentation is not a promise of permanent availability.

## Security, licence and human review

Unsigned portable **internal-use test bundle**, not an installer or commercial release. Do not
disable antivirus or bypass organisation policy. Verify artifact/source identity, scan files
and retain IT approval as required. OpenSeesPy commercial redistribution requires separate
permission. Preserve bundled LGPL/OFL/native notices.

For a new bundle, retain Windows OS/build, EXE hash, native screenshots in both themes,
125%/150% observations, keyboard/screen-reader findings, actual SAMPLE results, failed/error/
cancel behaviour and save/reopen/rerun. The 1100×700 **logical** minimum does not fit a 1366×768
physical display at those scales by implication. Cold-start, idle memory and 4 GB hardware
performance remain separate tests. Logs: `%APPDATA%\struct_ai\logs`.

Public-source transcriptions and passing tests do not establish current-code accuracy or
real-building safety. All real work requires independent licensed-engineer review and sealing.
