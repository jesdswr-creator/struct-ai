# Windows native section desktop — draft portable bundle

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
**All code data is unverified. NOT a complete structural-design application.**

## Current publication status — earlier six-tool Ollama desktop

**[Download Windows x64 Ollama-enabled desktop EXE + runtime — 56,024,817 bytes](https://github.com/jesdswr-creator/struct-ai/actions/runs/46432249930/artifacts/15385222926)**

Source: **`aa389c4bff66edb51f7481d1ec983d5583264b1d`**. Published by successful authorised
[run 46432249930](https://github.com/jesdswr-creator/struct-ai/actions/runs/46432249930),
artifact **15385222926**, expires **2026-12-07 13:55:35 UTC**. All **818 tests** passed on
Windows and Ubuntu. Publication repeated the tests and actual native solver, section, desktop
and assistant frozen gates, complete source/semantic-file comparisons and uploads.

- Artifact ZIP SHA-256 reported by GitHub:
  `24dcdfbaed81b2e8e09793115f742790131e7b754ded297601fdb5809811c7a4`.
- EXE SHA-256 from actual publication-run frozen evidence:
  `2fc898ed325a10930c364ca9bac67d8741c683a986348c78df7964553ce83227`.
- Final distribution manifest: **589 files**, excluding itself. The ZIP, EXE and manifest
  are different objects with different hashes; do not substitute one for another.

The ZIP/EXE was not independently downloaded/rehashed locally. Downloading the push evidence
archive returned EOF, so native Windows PNG bodies were not visually reviewed here. Linux
offscreen captures were self-reviewed as documented. [Exact API/CI evidence and retrieval
limits](evidence/assistant/README.md). Full native reports and images remain in the Actions
evidence archive; source/frozen protocol evidence is also copied into `ci-evidence` in the bundle.

Bundled docs are a **pre-publication source snapshot** and may say publication is pending;
this post-build page records the completed upload. The manifest identifies the actual source.
Repository documentation can postdate an EXE; a later docs-only commit does not rebuild it.

**M3 column assessment is newer source and is NOT in this aa389c4 download.** Its 964-test
local checkpoint, seven-tool UI, 72 column captures and independent calculation record are
separate: [M3 guide](M3_COLUMNS.md) / [build and evidence status](evidence/columns/README.md).
Do not mistake updated repository guides or an edited workflow for a new tested executable.
A later M3 build includes `M3-COLUMNS.md` and `M3-DRAFT-DESIGN-BASIS.md`; verify its actual
commit and scope in `DRAFT-BUNDLE-MANIFEST.json` and its frozen evidence.

### Earlier downloads are different

- `923f57b`, artifact **15374091840** in run **46408318263**: native section UI **without Ollama**.
  [Historical desktop record and hashes](evidence/desktop/README.md).
- `c60b6e9`, artifact **15202120175** in run **46004913427**: diagnostic GUI plus section commands,
  **without native beam forms or Ollama**. [Historical M2 record](evidence/m2/README.md).

Use the new Ollama-enabled link above, not those earlier artifacts.

## Extract and use — no command prompt

For the **Ollama-enabled desktop** bundle linked above:

1. Download `struct-ai-windows-x64-ollama-desktop` from the successful authorised
   **Windows draft EXE** Actions run. Artifacts are retained for seven days; sign-in
   may be required.
2. Choose **Extract All** into a writable folder. Keep `_internal` and every runtime file
   beside `struct_ai.exe`. Do not copy just the EXE.
3. Double-click **struct_ai.exe**, read the first-run review, then choose **Beams**.
4. Choose a tool, fill explicit native fields or opt into **Load SAMPLE…**. Review
   acknowledgement choices and all geometry/material/action fields, then **Run calculation**.
5. Read returned **Checks / Trace / JSON**. Use **Save/Open** for an editable section,
   **Outputs** for new-file JSON/Markdown exports and **Cancel** for an active run.
6. The actual solver benchmark is under **Analysis → Open solver diagnostic**.
7. Optional AI: install/start the official Ollama desktop app separately. Open **Local assistant →
   Connection**, connect, consent to downloading the recommended 1.5B Q4 model (or select an
   existing compatible local model), then use **Assistant**. Every proposal requires your review;
   applying it never runs engineering. Section calculations need neither Ollama nor model weights.

[Full desktop guide](DESKTOP_USER_GUIDE.md) (copied into the bundle as `DESKTOP-GUIDE.md`).
The legacy `.cmd` sample launcher may remain for compatibility, but **is not required**
to use any implemented tool in the new desktop.

No installed Python/Qt should be needed for packaged functions. Ollama is needed **only for
optional AI**, not the section forms. CI has Python installed; restricted PATH/native selftests
and a protocol fixture do **not** by themselves establish
new clean-machine acceptance. The earlier user-reported diagnostic-only acceptance
is preserved separately and is not inherited by this new binary.

## What this bundle does and does not contain

Six native M1/scoped M2 section forms, real process-backed execution/cancel, returned
checks/quantities/trace/JSON, explicit errors, safe section-workspace persistence,
light/dark themes, a permanent DRAFT notice and the real OpenSees diagnostic. It also provides optional **Local assistant → Connection** controls, consented model
installation through Ollama, quote-backed reviewable suggestions and grounded result guides.
[Ollama UI guide](LOCAL_ASSISTANT_USER_GUIDE.md), copied as `LOCAL-ASSISTANT-GUIDE.md`. Installing
and starting Ollama itself is separate; no model/runtime is bundled. All section tools work offline.

It does **not** provide BuildingInput projects, building/load/seismic analysis, validated
column design, ductile detailing, bars/BBS, DOCX/DXF/XLSX construction exports, Jan,
a signed installer or complete-code verification. Fire/max-crack/deflection-chart and
current-amendment routes remain blocked. The section-workspace is not a building project;
stored results are historical until rerun. Continuous steel areas are not selected bars.

The six forms are documented in `DESKTOP-GUIDE.md`, `M1-BEAM-FLEXURE.md` and
`M2-BEAM-CHECKS.md` included in the runtime folder. All examples are explicitly SAMPLE.

## Actions gates passed before publication

- Exact-pinned clean venv → pip consistency → complete pytest/Ruff/format gates.
- Real source solver, section-command and native desktop execution.
- Actual PyInstaller **windowed onedir EXE**, including native solver, Qt plugins,
  code-data JSON, all ten SAMPLE resources, fonts/licences and local dropdown icons.
- Frozen headless/GUI solver diagnostics with source equality and the native Windows
  Qt plugin; external Python/plugin/library overrides removed.
- **15 frozen section-command paths** and complete source/result/Markdown comparisons.
- **14 frozen desktop paths**: ten opt-in SAMPLE forms, real failed shear checks,
  missing fire-data refusal, cancellation, historical reopen/rerun; initial blank state,
  first-run review, all nine navigation pages, themes and edit invalidation also exercised.
- **51 desktop input/result/report/workspace/error files** must exactly match source
  execution on the same Windows host. Checks are actual CheckResult objects, never
  injected/mocked outputs. A genuine native frozen desktop screenshot is retained.
- **Eight frozen assistant UI/HTTP/process paths**, using an explicit protocol fixture, with
  six complete semantic files compared against source. The packet/schema/evidence verifier rejects
  tampering and false live-model claims. This is not a live Ollama/model accuracy test.
- Separate assistant captures cover both themes at normal/125%/150% logical scaling. Startup is
  offline; the fixture is clearly labelled in capture states and evidence.
- Separate offscreen source screenshots cover nine pages, two themes, both requested
  sizes and the minimum logical window at 125%/150%. This is not native DPI certification.
- `DRAFT-BUNDLE-MANIFEST.json` hashes every final distribution file except itself,
  including copied docs/SAMPLEs/CI evidence. Its hash is distinct from the GitHub ZIP digest.
- Binary upload happens only after all gates pass and explicit manual publication is true.

The assistant tests use prescribed HTTP replies, **not an installed Ollama runtime or model**.
Live compatibility, accuracy/30-prompt and model/RAM acceptance remain open. The workflow also
does not claim full M14 acceptance: DOCX/DXF engineering selftests, an Inno Setup installer,
signing, independent source review and new clean-machine acceptance remain incomplete.

## Optional developer/acceptance selftests

Normal users run everything through the UI. For archived machine-readable acceptance
evidence, the EXE also retains `--selftest`, `--gui-selftest`, `--desktop-selftest`,
`--beam-flexure` and `--beam-checks`. The new `--assistant-selftest` is for the developer
protocol runner (`tools/smoke_assistant.py`) and requires its explicit fixture endpoint;
it is not a live-model acceptance test. A windowed EXE must be explicitly waited on; e.g.
in PowerShell from the extracted folder, using fresh evidence paths:

```powershell
$p = Start-Process .\struct_ai.exe -Wait -PassThru -ArgumentList '--selftest --output selftest.json'
$p.ExitCode
$p = Start-Process .\struct_ai.exe -Wait -PassThru -ArgumentList '--gui-selftest --output gui-selftest.json'
$p.ExitCode
$p = Start-Process .\struct_ai.exe -Wait -PassThru -ArgumentList '--desktop-selftest --output desktop-new\desktop.json'
$p.ExitCode
```

Quote argument paths containing spaces. Use a **new directory** for each desktop test.
The first two modes remain M0b diagnostics; the third is the new section desktop gate,
not a building-design test. A PASS report must accompany exit 0. Section commands use
exit 1 for a completed REVISE_SECTION assessment and exit 2 for input/data/file refusal.
No file is an approved construction document.

## Security, licence and human review

This is an **unsigned portable test bundle**, not an installer or commercial release.
Do not disable antivirus or bypass organisation policy. Verify artifact/source identity,
scan files and retain IT/security approval as required. OpenSeesPy is retained for the
confirmed internal-use intent; commercial redistribution requires separate permission.
Bundled LGPL/OFL/native notices must be preserved.

On the new bundle, record Windows OS/build, EXE hash, both-theme native screenshots,
125%/150% behaviour, keyboard/screen-reader findings, actual SAMPLE results, failed/error/
cancel behaviour and save/reopen/rerun. Retain the three selftest reports/exit codes if run.
The minimum is 1100×700 **logical** pixels; check physical-screen fit rather than assuming
an offscreen scaled capture establishes it. Cold-start, idle-RAM and 4 GB target-hardware
performance remain separate tests. Logs: `%APPDATA%\struct_ai\logs`.
