# M4 supplied-component increment — verification record

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

This evidence concerns **component subchecks**, not complete M4, member/building design,
controlled-current-code verification, clean-Windows acceptance or live-model accuracy.
[Plan](../../M4_STAGE_PLAN.md) · [Source decisions](../../research/M4_DRAFT_DESIGN_BASIS.md) ·
[User guide](../../M4_DUCTILE_COMPONENTS.md).

## Source checkpoints

| Gate | Recorded observation |
|---|---|
| Restored unchanged baseline | 1,309 passed / 291.21 s; [restored-baseline.txt](restored-baseline.txt) |
| Kernel/source checkpoint 9ee402f | 1,481 passed / 281.64 s; zero skips; Ruff / 152-file format / pip / diff PASS; [kernel-quality.txt](kernel-quality.txt) |
| Kernel source/native Actions | [46658705383](https://github.com/jesdswr-creator/struct-ai/actions/runs/46658705383) and [46658705384](https://github.com/jesdswr-creator/struct-ai/actions/runs/46658705384), both SUCCESS; not the later ten-tool UI |
| First full desktop gate | 1,561 passed / 393.80 s; zero skips; Ruff / 155-file format / pip / diff PASS; [desktop-quality.txt](desktop-quality.txt) |
| Final ten-tool source integration | **1,566 passed / 366.47 s**, zero skips; Ruff / 155-file format / pip / diff PASS; [desktop-final-quality.txt](desktop-final-quality.txt) |
| Actual OpenSees source diagnostic | PASS and deterministic repeat; [source-selftest.json](source-selftest.json), not building analysis |
| Actual source command/desktop/assistant batches | **28 / 33 / 11 paths PASS**; [command](sections-source-summary.json), [desktop](desktop-source-summary.json), [assistant](assistant-source-summary.json) summaries |
| Repeated full EQ26 batch | **228 results + two refusals**; every non-digest comparison field and independent printed arithmetic exactly unchanged; [eq26-recheck.json](eq26-recheck.json) |
| Integrated source CI, f5ad85d | [46667002448](https://github.com/jesdswr-creator/struct-ai/actions/runs/46667002448) SUCCESS; Windows **1,566 / 500.95 s**, Ubuntu **1,566 / 311.66 s**; [API/annotations](source-ci-f5ad85d.json) |
| Integrated native Windows build, f5ad85d | [46667002402](https://github.com/jesdswr-creator/struct-ai/actions/runs/46667002402) SUCCESS; **1,566 / 401.44 s**, actual frozen/source gates and 848-file final inventory PASS; [API/annotations](windows-build-f5ad85d.json) |
| Documentation/evidence handoff | **88 supplemental tests / 39.37 s**, Ruff / 155-file format / pip / diff PASS; all 215 runtime/build/resource/test hashes unchanged from the tested source; [post-ci-quality.txt](post-ci-quality.txt) |
| New binary publication | **Not dispatched**. Automatic push upload skipped; only test evidence artifact 15500065999 uploaded. [Native summary](native-summary-f5ad85d.json) |
| Code catalogue | 237 records = 230 numeric + seven null, all unverified; [full audit](code-audit.json) |
| Actual captures | [44 M4 component images](../../screenshots/m4/README.md) + [76 nine-page images](../../screenshots/m4-desktop/README.md), both themes and normal/125%/150% logical scaling |

The final source and native gates above belong to **f5ad85d7031b826875b0df1f0fbcb5fcfc888406**.
Earlier 9ee402f and published 98702ee evidence remains historical. The
[source-review snapshot](source-review.json) records the pre-CI checkpoint; all **215 source,
build, resource and test fingerprints** still match it. Its then-pending native flags were not
rewritten after the fact. Native/publication observations are recorded separately below.

## Engineering and boundary verification

- Independent rational/hand reference module imports no production kernel, registry or unit
  helpers. It checks asymmetric sway equilibrium, gross-area steel ratios, both one-bar Ash
  branches, effective-depth/zone conventions and external four-direction joint arithmetic.
- Exact equality and next-float checks distinguish strict LT from inclusive LE without a passing
  tolerance; immutable inputs, all required/null/wrong-unit routes, false declarations, no double
  overstrength, conditional regions and forged result/hash/report inputs are tested.
- Three regression-first **base tie** omissions were fixed from cited sources, not by changing
  expected values; [original failing gate](base-tie-red.txt). NPTEL's 6 mm minimum is explicitly
  identified as teaching-source data; damaged IA OCR is not falsely called primary verification.
- All non-digest fields and used records in archived M3/EQ26 results remain exactly unchanged.
  Original bytes/hashes remain intact. An exact old-catalogue replay reproduces the complete
  historical uniform result/hash; fresh runs legitimately identify the expanded global catalogue.
- The global digest is `7bc6000ab67ed2f597d1044608937d7d719b058e9537069c6b105b67d996c859`.
  Standard synthetic beam/column/joint inputs return **47 / 24 / 10 checks** and consume
  **38 / 28 / 5 unverified records**. Synthetic external values are not actual verified capacities,
  product test evidence, project loads or drawings.

## Real integration, not injected calculation results

The three tools are registered in the same strict form/service path, use actual process workers,
and support blank drafts, explicit samples/import, stale-result clearing, cancel, new-only
exports and hash-bound historical workspaces. Joint/column tools route to Columns; neither
claims a generated P–M curve. Strict comparison and returned FAIL are visible beside each other.

- Section smoke now executes **28 actual command paths**, including all new samples, equality
  failure, current-code/automatic-area/automatic-h refusals and false-capacity confirmation.
- Desktop smoke now executes **33 actual flows**, comparing **115 complete exported files**
  across source/frozen modes when an executable is available. No engine result is injected.
- Assistant smoke now executes **11 actual Qt/HTTP/process flows**, including the M4 strict
  guide and refused manual-only area proposal; **11 semantic files** are compared across modes.
  HTTP responses are deliberately labelled protocol fixtures, **not model inference**.
- Source/frozen parity is only claimed for an actually executed executable and recorded native
  workflow; Linux source tests alone do not establish it.

## Failures found and retained

1. [First kernel full run](kernel-first-full.txt): 1,480 passes plus an obsolete GUI assertion
   requiring the old **global** catalogue digest. The new test retains original file/hash and
   compares every non-digest field, rather than rewriting old evidence or masking real changes.
2. [First expanded desktop smoke](ui-first-smoke-failure.json): 22 completed flows then a harness
   `StopIteration`; it looked up `X+ joint shear` instead of the actual `x_positive joint shear`
   identifier. The literal harness lookup was corrected; no numerical expectation changed.
3. Visual review found a clipped nullable-choice label at 1100×700 and a native light horizontal
   scrollbar in dark mode. Both failed **before correction** in [visual-red.txt](visual-red.txt).
   Shorter visible labels retain exact null/value identifiers; token-driven horizontal scrolling
   and actual painted-pixel/choice-width regressions now pass. Corrected captures replaced the
   pre-fix gallery. Form field pairs are aligned at the top of their grid row.
4. Three new UI tests initially checked the sample-loaded status **after** the helper had edited
   acknowledgement (which correctly invalidates presentation). The status assertion now runs
   at sample-load time, with NEEDS RUN verified after the explicit acknowledgement edit.
5. Final reporting review found fresh EQ26 reports still claiming the old 181-record catalogue.
   [Two regression-first failures](eq26-catalogue-red.txt) reproduced the stale count and missing
   audit acceptance. New reports now carry the actual full audit and require matching result
   fingerprints; only the exact old-data fingerprint permits legacy rendering. The archived
   181-record report bytes remain unchanged, and all 230 rechecked comparison records match
   in every field except the explicitly allowed new data/result hashes.

## Native evidence and publication boundary

The Windows **source and actual frozen EXE** passed the diagnostic, all 28 command paths, all
33 desktop flows with the enforced **115-file** source comparison, and all 11 assistant flows
with **11 semantic files**. Native plugin: `windows`; host: Windows Server 2025 / Python 3.12.10.
Forty-four new component captures and existing page/column/reference/assistant capture gates
passed. The expected automatic-width error appears in the capture log as **MissingCodeValue**;
that is the exercised refusal, not an unreported successful calculation. Final inventory: **848
files excluding the manifest**. Exact step status and bounded annotations were inspected.

The executable SHA-256 observed in native CI is
`76c53ca6a5e278ae6c236a3a5a779a57d53f89e923929265935f55fbfb7ea0d8`.
The [evidence-only archive](https://github.com/jesdswr-creator/struct-ai/actions/runs/46667002402/artifacts/15500065999)
is **44,477,529 bytes**, API SHA-256
`6b7523f2ca621b0191accbeb5df67a414cad382ee8a877c7722580b7cadcc99b`, with API expiry
**2026-12-08 14:36:44 UTC**. API timestamps are retained verbatim, not treated as the local clock.
**This archive is not an EXE download.** No new manual public-binary publication was dispatched.

Artifact bodies and native image bodies were not locally retrieved; the EXE was not locally
rehashed. Reviewed Linux captures, API job/annotation observations and actual native execution
are distinct evidence. None establishes a new clean-machine, physical-DPI or live-model gate.

## Acceptance still open

Current-code/automatic joint-width/complex-h derivation remain blocked. Complete M4, full M2/M3,
BuildingInput, loads/3D/seismic/envelopes, slabs/footings/stairs, bars/BBS/construction exports,
physical-DPI/accessibility/performance, live 30-prompt/4 GB, installer/signing and independent
engineering acceptance are unfinished. The earlier user-reported clean Windows/no Python/Qt/
OpenSees/Ollama and five GUI checks/both selftests remain recorded as reported, not transferred
to a later bundle. Offscreen captures are not physical-monitor or clean-machine evidence.
