# Beam confinement / EXE-only continuation — verification record

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

[Plan](../../BEAM_CONFINEMENT_PLAN.md) · [User guide](../../M4_DUCTILE_COMPONENTS.md) ·
[Source decisions](../../research/M4_DRAFT_DESIGN_BASIS.md) · [Bundle identity](../../WINDOWS_DRAFT_BUNDLE.md).

## Implemented scope

The existing ductile-beam UI now requires explicit 7.6 core/layout inputs and checks both
single-bar Ash branches, special end length, amended spacing and the sourced h bound. Independent
6.3.5 and strict link-only shear checks remain. No guessed geometry, summed-leg confinement,
recalled constant, tolerance, automatic resizing or full-member approval is introduced.

All 237 catalogue records and their digest are byte-unchanged and **unverified**. The synthetic
beam now returns **56 checks / 54 quantities / 44 used unverified records**, through **78 editable
controls**. Its original numerical fields are unchanged. New core/layout fields are synthetic
external declarations, not verified drawings or capacities. Column/joint result hashes and every
old beam quantity/check are exactly retained; only fresh beam scope/revision and its added checks
change. Old beam files retain their original hashes and reopen with eight new controls blank.

## Observed source gates

| Gate | Result |
|---|---|
| Restored unchanged application | [1,566 passed / 442.68 s](restored-baseline.txt); actual Qt and OpenSees loaded |
| Lean workflow contract + command packaging | [22 passed / 14.24 s](workflow-quality.txt); one job/one artifact, real parity gates retained |
| Regression-first missing feature | [Three expected failures](before-implementation.txt), before adding confinement inputs/kernel; not hidden or tuned away |
| Final entire source suite | [**1,643 passed / 455.07 s, zero skips**](source-quality.txt); Ruff/158-file formatting/pip/diff pass |
| Separate actual solver | [PASS](source-selftest.json), deterministic repeat and five checks |
| Source commands | [**31 paths**](sections-source-summary.json): 13 pass, seven completed revisions, 11 refusals/protection paths |
| Actual native source desktop | [**36 flows / 125 files**](desktop-source-summary.json): 15 results, ten revisions, seven refusals, two cancellations, two reopens |
| Actual assistant UI/HTTP fixture | [**11 flows / 11 semantic files**](assistant-source-summary.json); not live Ollama/model acceptance |
| Fresh EQ26 replay | [228 results + two refusals](eq26-unchanged.json); complete fresh comparison/report byte-identical to the preceding M4 recheck |
| Actual widget captures | [32 new beam states](../../screenshots/beam-confinement/README.md) and [40 desktop views](../../screenshots/beam-confinement-desktop/README.md); not artwork or physical-DPI acceptance |

[Source review](source-review.json) fingerprints **192 source/build/data/resource/test files**.
Five representative beam images were visually inspected: light inputs, dark four-area failure,
light length failure, dark 150% logical form and 125% missing-h error. The capture harness also
checks real widget visibility, action/choice text fit, permanent warning and service equality.
Long tables remain scrollable with full-precision tooltips; the whole form is not promised to fit
without scrolling. A 1100×700 logical viewport at 150% is not a 1366×768 physical-screen fit test.

The independent references use rational arithmetic, separate circle-area expressions and no
production kernel, registry or unit helpers. Boundary, wrong-unit/missing-record, cross-tie,
nominal-grade, unequal-end, scope, strict-shear, history tamper and UI tests run without skips.
The h=300 sample fails all four area checks despite passing shear. The 9000 mm-span case requires
1500 mm at each end and fails the supplied 1000 mm regions. Automatic h has no result.

## Actions delivery change

One Windows job now runs the full suite/lint, independent EQ26 reproduction, real source/frozen
solver/section/desktop/assistant comparisons and final payload inventory. Successful trusted
push/manual runs upload **only `struct-ai-windows-x64`** for seven days. PRs never publish;
documentation-only pushes do not rebuild. Removed: duplicate platform workflow, repeated capture
matrix, separate evidence uploads and `ci-evidence`/CMD/example copies in the runtime root.

The onedir bundle necessarily includes `_internal`, launch/safety README and hash manifest.
Samples and licensing/scientific resources remain inside the application. Raw verification files
stay in local/runner scratch; workflow logs and compact API-readable gate summaries remain.
Historical evidence in this repository is not deleted.

## Completed native build and single-artifact publication

**[Download Windows EXE + runtime](https://github.com/jesdswr-creator/struct-ai/actions/runs/47037792198/artifacts/15686572775)** ·
[Build 47037792198](https://github.com/jesdswr-creator/struct-ai/actions/runs/47037792198) ·
[Compact identity/gates](native-summary-13da13e.json) · [Raw API/CI observations](windows-build-13da13e.json).

Exact built source **13da13e1fe8ca164382649ec696991c3c9317805**, engineering **1d99f52**:
**1,643 Windows tests / 590.85 s**, Ruff/158-file format/pip, EQ26, actual solver and all source gates
pass. Actual frozen `windows` Qt then passes solver, **31 command**, **36 desktop / 125 complete
files**, **11 assistant / 11 semantic files** with source comparisons. Final inventory is **322
files excluding the manifest**. The one-artifact API listing contains only `struct-ai-windows-x64`,
**15686572775**, **55,087,605 bytes**. API-reported expiry: **2026-12-10 05:01:52 UTC**.

ZIP API digest: `c78e6db7ffb9c187bb2d213185927aac267592728c013cc9fb4f923fbc96510d`.
EXE CI SHA-256: `2533777a689f722261a8913b84136694871325185673f9bde9996cd0955c987e`.
All four frozen batches report that same EXE hash. No additional workflow dispatch, evidence
artifact or repeated native screenshot matrix was needed.

The source-review JSON intentionally preserves its **pre-build** pending note; this completed
native record supersedes that status without rewriting the original source snapshot. These
are API/CI observations, **not a local ZIP/EXE body rehash or native screenshot-body review**.
The host is Windows Server 2025 / Python 3.12.10, not a new clean no-Python target acceptance.
A later documentation-only handoff does not rebuild the EXE or change its source/file hashes.

## Unfinished work and acceptance

Full anchorage/laps, generated member actions/nominal strengths, column shear, joint ties,
automatic/independently checked layouts and full M4 remain unfinished. M2/M3 gaps and the EQ26
Table 27/12 failures remain. There is no BuildingInput, whole-building load/3D/seismic/envelope
engine, automatic bars/BBS or construction export. No new clean-Windows, physical-DPI, live-model,
signing/installer or licensed-engineer acceptance is inferred; the previous user's clean-machine
report remains historical and is not repeated as acceptance of this bundle.
