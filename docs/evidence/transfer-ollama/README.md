# Straight-bar transfer and Ollama test — verification record

**DRAFT: must be reviewed and sealed by a licensed structural engineer.** Passing a software
check is not code compliance, a complete connection/foundation design or building approval.

The tested source is **396cc5eacc35f8976b036d673de0c408cfa45579**. The subsequent handoff
updates documentation/evidence only. The [plan and sources](../../TRANSFER_OLLAMA_PLAN.md),
[transfer guide](../../FOOTING_TRANSFER.md), [model-test guide](../../OLLAMA_TEST.md) and
[16 source/offscreen captures](../../screenshots/transfer-ollama/README.md) describe the
actual bounded implementation and its exclusions.

## Source and supplementary frozen checks

| Gate | Observed result |
|---|---|
| Initial complete source suite | [1,809 passed, four failed](initial-full-quality.txt); historical replay tests mistakenly retained the newly added transfer catalogue file |
| Corrected complete source suite | [**1,813 passed / 512.71 s, zero skips**](source-quality.txt); Ruff, 179-file format and dependency consistency passed |
| Documentation handoff regression | [150 passed / 12.15 s](handoff-quality.txt); Ruff, 179-file format, pip and diff checks passed |
| Solver source diagnostic | [PASS](source-selftest.json); five analytical/equilibrium checks, not building analysis |
| Source command paths | [45 PASS](sections-source-summary.json): 16 successful assessments, 12 revisions, 17 refusals/protection paths |
| Source desktop | [47 flows / 161 files PASS](desktop-source-summary.json); 12 tools, real services and offscreen Qt |
| Source assistant | [14 flows / 15 semantic files PASS](assistant-source-summary.json); scripted loopback HTTP fixture, **not live inference** |
| Supplementary Linux frozen executable | [Solver](linux-frozen-selftest-summary.json), [45 commands](linux-frozen-sections-summary.json), [47 desktop flows / 161 file comparisons](linux-frozen-desktop-summary.json) and [14 fixture flows / 15 semantic comparisons](linux-frozen-assistant-summary.json) PASS against same-host source |
| Independent EQ26 replay | [228 results and two refusals](eq26-unchanged.json); all 230 comparison records and printed arithmetic equal historical records except global catalogue/result provenance hashes |

The initial historical replay failures were fixed by reconstructing the original catalogue
**without** `footing_transfer_draft.json` and checking the original digests. No historical
snapshots, numerical expectations or receipt hashes were regenerated. [Exact EQ26 report
diff](eq26-report-diff.txt) · [replay log](eq26-recheck.txt).

The supplementary Linux build needed a locally compiled upstream CPython 3.11.2 shared library;
its first [frozen attempt failed](initial-linux-frozen-failure.txt) because the initial library
omitted built-in modules. A corrected build then passed the recorded tests. It warned of missing
X11/GTK dependencies and was exercised with **offscreen** Qt, so it does not establish Linux
native-desktop, Windows, physical-DPI or clean-machine acceptance. The library configuration and
fingerprints are recorded in [source review](source-review.json).

[Source review](source-review.json) binds **247 tracked source/resource/test files** and **16
capture hashes** to the tested commit. The same record verifies that the 18-field blank form has
no values, the explicit [candidate copy](pad-transfer-copy.json) supplies eight facts and leaves
ten blank, and all **253 previous catalogue records** remain unchanged. The [handoff integrity
check](handoff-integrity.json) rechecks these fingerprints and documentation links. The new catalogue contains **257
unverified records** (250 numeric, seven missing). [Code audit](code-audit.json) ·
[passing SAMPLE](sample-run.json) · [SAMPLE trace](sample-trace.md) ·
[failed anchorage](failed-anchorage-run.json).

The SAMPLE's unenhanced bearing is **1,440 kN**, excess is **810 kN**, force steel is
**2,913.145 mm²**, and full-stress straight Ld is **751.812 mm**. Its 760 mm embedment passes
the limited checks; the 400 mm comparison fails. It uses **11 unverified records**. Actual
placement, tie restraint, continuity, drawing validity and all excluded design work remain
external, independently reviewable prerequisites.

## Successful Windows build and one EXE/runtime artifact

**[Download the Windows EXE + required runtime — 55,166,507-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47327120437/artifacts/15839071499)** ·
[Build run 47327120437](https://github.com/jesdswr-creator/struct-ai/actions/runs/47327120437) ·
[Native summary](native-summary-396cc5e.json) · [API and CI observations](windows-build-396cc5e.json).

- Exact source **396cc5e**; one successful Windows job **145021130935** and exactly one artifact
  **15839071499**, `struct-ai-windows-x64`. The API reports seven-day retention and expiry at
  **2026-12-11 11:54:13 UTC**; GitHub sign-in may be required.
- **1,813 Windows tests / 581.49 s, zero skips**, Ruff/179-file format, dependency consistency
  and independent EQ26 replay passed. The build host reported Windows Server 2025 / Python
  3.12.10 and the native Qt `windows` platform plugin.
- Actual frozen solver and **45 commands**, **47 desktop flows / 161 exported-file comparisons**
  and **14 assistant-fixture flows / 15 semantic comparisons** passed against source on that
  host. The CI inventory reports **326 runtime/document files**, excluding its manifest.
- GitHub API-reported ZIP SHA-256:
  `54c13c18a2ce5545718c892b43c1c4dbb2188c9a9e3b4388ac361c2031c968ce`.
  EXE SHA-256 reported by all four frozen CI batches:
  `8ea189ff21933ef2283155c6d35f4421849b379a58fca113eb42171c8cb5399f`.

The sandbox's attempt to download the official artifact ended in EOF after GitHub redirected
to an external blob host. **The ZIP and EXE bodies were not independently rehashed here**;
the values above are API/CI observations, not local byte verification. Native screenshot
bodies were not reviewed. Extract the ZIP, keep `_internal` beside `struct_ai.exe`, and open
the EXE. It is an **unsigned internal-use portable draft**, not an installer or commercial
release; the build-runner tests are not a fresh clean no-Python Windows test.

## Local Ollama and remaining acceptance

The fixed public suite has 24 extractions across 12 tools and six safety cases, suite digest
`18c8fa0cd362836ad5da9d518ffe71dd18a7dd99d059f29955d76c4a37171649`. The actual GUI/HTTP
fixture deliberately returns one unsafe response, correctly reported as **29/30** with the
failure retained; [observations](fixture-suite-observations.json) are prescribed protocol data,
not model inference. No Ollama executable/listener or model was available in this workspace,
and the official runtime download failed at its redirect. No live-model, model-authenticity or
4 GB performance gate was passed. Install Ollama separately and follow the in-app test guide.

No new clean-Windows, physical-DPI/accessibility, signing/installer or licensed-engineer
acceptance is claimed. The software does not complete transfer connection details, dowels,
laps, settlement, complete foundation/member design or building loads/analysis/design.
