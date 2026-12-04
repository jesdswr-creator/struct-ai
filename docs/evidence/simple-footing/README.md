# Guided inputs / axial square pad — verification and delivery

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

[Plan](../../SIMPLE_FOOTING_PLAN.md) · [Four-group usage guide](../../SQUARE_FOOTING.md) ·
[Source decisions and independent arithmetic](../../research/SQUARE_FOOTING_DRAFT_BASIS.md) ·
[Windows bundle](../../WINDOWS_DRAFT_BUNDLE.md).

## Implemented increment, not full-building completion

Source **8219032425fafbbae9d1b1c1c0ea3ac8a65ecda6** integrates a bounded square-pad service into
Columns, the real worker, reports/history and optional reviewed assistant. All eleven tools now
use group navigation, with an optional all-input view. The pad has **21 blank inputs / four
groups**, no intermediate engineering questions and a returned summary. Navigation never
changes values, confirmations or a valid result; errors reveal the offending group.

Independent service/ULS reactions, soil-report capacity/net-gross basis, references and physical
choices remain external. Scope is a uniform square normal-weight pad, centred column, level dry
unsurcharged site, one original-soil/backfill weight and concentric compression only. No pedestal,
moments/lateral/uplift, groundwater or interacting footings. Thickness is 300–1000 mm. Width is
on a disclosed **50 mm software grid**; supplied thickness/diameter/cover/site limits stay fixed.

The service computes actual weights, both layer depths, flexure, one-way/punching shear,
slab steel/spacing, ductility/fit and straight bottom-bar Ld. Every failed trial is retained;
failed overall checks publish **no passing layout**. Layout consistency and the 256-trial
fail-closed budget are explicitly tested. Column bearing/dowels/force transfer, settlement,
full durability/serviceability, seismic foundation and construction/BBS design are **not** done.

## Sources and reproducible numerical evidence

[Catalogue audit](code-audit.json): **253 records = 246 numeric + seven missing**, all unverified.
The preceding 237 records are exactly equal to the historical M4 audit; only 16 new individually
cited footing records are added. Clauses include IS456 **19.2.1, 26.3.3, 26.4.2.2, 26.5.2,
31.6.3, 34 and 40.2**, alongside existing material/bond/Table19/Table20 data. Primary 34.2.4 OCR
is damaged; the soil-critical-section interpretation is explicitly NPTEL-corroborated, not
called a legible controlled transcription. No current-code or scan-image verification is claimed.

[Exact SAMPLE result](sample-run.json) · [Actual trace](sample-trace.md) ·
[Failed 2500 mm site-width result](failed-pad-run.json).

The SAMPLE returns **2600 × 2600 × 610 mm, 17 Ø16 each way at 155.25 mm**, with trials 14–16
failing. It consumes **66 unverified constants**. Independent rational statics and 50-digit
Decimal material/root calculations do not call production design/registry/unit helpers. The
NPTEL printed-weight error, rounded pressure and 18-bar assumed-percentage convention are
preserved as discrepancies, not used to tune the implementation. No SP16 value was invented.

## Executed source gates

| Gate | Observed result |
|---|---|
| Restored application | [1,643 PASS / 470.43 s](restored-baseline.txt), actual Qt/OpenSees, zero skips |
| Initial complete integration run | [1,714 PASS / five FAIL / 455.77 s](first-full-quality.txt); all five concerned historical global-catalogue hashes/reconstruction |
| Final complete source suite | [**1,722 PASS / 470.53 s, zero skips**](source-quality.txt); Ruff/168-file formatting PASS |
| Guided controls / pad / assistant gate | [72 PASS / 12.02 s](guided-assistant-tests.txt) |
| Commit gate after manifest wording | [95 PASS / 21.50 s](integration-commit-gate.txt); pip, Ruff, format and diff checks also passed |
| Actual OpenSees diagnostic | [PASS](source-selftest.json), deterministic repeat and five checks; not building analysis |
| Separate source commands | [40 paths](sections-source-summary.json): 15 successful subchecks, ten revisions, 15 refusals/protection paths |
| Separate actual source desktop | [44 flows / 150 files](desktop-source-summary.json): 17 results, 12 revisions, nine refusals, three cancellations, three reopens |
| Separate actual assistant UI/HTTP | [13 flows / 14 semantic files](assistant-source-summary.json); includes retained pad failure and refusal of AI-selected soil basis; fixture, not live model |
| Fresh EQ26 service comparison | [228 results + two refusals](eq26-unchanged.json), all 230 non-digest records and all printed arithmetic unchanged |
| Actual widget captures | [36 pad states](../../screenshots/simple-footing/README.md) and [42 desktop views](../../screenshots/simple-footing-desktop/README.md); six final images visually reviewed |

The five historical tests were corrected by reconstructing the **original** catalogue without
the later footing file; no archived snapshot/hash or numerical expectation was regenerated.
Column/joint original hashes reproduce exactly. New runs legitimately have the expanded global
digest. The EQ26 report differs **only in catalogue metadata/provenance hashes**, not numerical
results: [exact report diff](eq26-report-diff.txt). Both Table 27/12 interpretations still fail.
[Fresh execution log](eq26-recheck.txt).

[Source review](source-review.json) binds **233 source/resource/test files** and **78 image
hashes**. Six reviewed final images show the soil group, scope-first presentation, a failed pad,
missing-soil focus at 125%, dark materials at 150%, and unclipped Project metrics at 125%.
The harness separately checks actual worker/service equality, navigation, visible action/choice
text fit and permanent notices. Long forms/tables intentionally scroll. Linux offscreen logical
scaling does **not** prove native Windows physical-screen fit or accessibility acceptance.

The source-review snapshot's pending-native-record flag is superseded by the completed native
record below; it was not rewritten to pretend that the source gate itself tested a Windows EXE.

## Successful native Windows build and single-artifact publication

**[Download EXE + required runtime — 55,125,386-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/47272682574/artifacts/15811468784)** ·
[Successful run 47272682574](https://github.com/jesdswr-creator/struct-ai/actions/runs/47272682574) ·
[Compact native identity/gates](native-summary-8219032.json) · [Raw API/CI observations](windows-build-8219032.json).

- Exact source **8219032425fafbbae9d1b1c1c0ea3ac8a65ecda6**; job **144838837849**.
- **1,722 Windows tests / 326.02 s, zero skips**, Ruff/168-file format/pip consistency and
  independent EQ26 replay pass. Windows Server 2025 / Python 3.12.10, native `windows` Qt.
- Actual frozen headless/GUI solver, **40 command paths**, **44 desktop flows / 150 complete
  file comparisons** and **13 assistant flows / 14 semantic comparisons** all pass against
  source on the same build host. All four frozen batches report the same EXE hash.
- Exactly one artifact: **15811468784**, `struct-ai-windows-x64`, **55,125,386 bytes**;
  API-reported expiry **2026-12-11 05:25:26 UTC**. Seven-day retention, sign-in may be required.
- CI inventories **324 files excluding the manifest**. No extra evidence artifact, repeated
  native capture job, CMD launcher or model weights. The existing one-job workflow is unchanged.
- ZIP SHA-256 from API: `636da61c1e475e3cff2b4808f5981b18f1051f7012470194345263d812e215b0`.
- EXE SHA-256 from actual CI tests: `d388b9c17688245182d6ec5e34fcf5b2865e5e9758c06e16ecfb0f3ab445866a`.

**Extract All → keep `_internal` → open `struct_ai.exe` → Columns → Start square footing.**
This is an unsigned internal-use portable draft, not an installer or commercial release.
API/CI identity is **not independent local ZIP/EXE rehashing**. Native image bodies were not
retrieved/reviewed locally. Documentation-only handoff changes neither the EXE nor its source
hash and does not dispatch another build.

## Documentation handoff

The final [132-test focused gate](handoff-quality.txt) passes in 5.97 s, with dependency,
Ruff/168-file format and diff checks green. The [integrity check](handoff-integrity.json)
rechecks all 233 source/resource/test and 78 capture fingerprints, historical fixtures and
EQ26 archives, plus 282 local links at that checkpoint. Handoff changes are documentation only;
no new binary build or publication is dispatched. The EXE remains the tested **8219032** source.

## Remaining engineering and acceptance

Full M2/M3/M4, column shear, joint ties, anchorage/laps and independent member/action/layout
generation remain unfinished. No BuildingInput/load/3D/seismic/envelope engine, full foundation
connection/settlement design, BBS or construction exports are available. Public data remain
unverified. No live Ollama/30-prompt/4 GB, new clean-Windows, physical-DPI, installer/signing or
licensed-engineer approval is claimed. The user's earlier clean-machine report is preserved as
historical and not repeated or transferred to this newer bundle.
