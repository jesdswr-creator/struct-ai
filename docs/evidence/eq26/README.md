# EQ26 reference evidence — source/native verification and published Windows draft

The supplied PDF is identified in [the scoped plan](../../EQ26_REFERENCE_PLAN.md). It is not
committed or redistributed. Numeric source fixtures must preserve printed disagreements, not
serve as exact capacity oracles for a different material model/code edition.

A later [Table 27/12 sensitivity investigation](../../research/EQ26_TABLE27_DIAGNOSTIC.md)
identifies a plausible chart-selection and rounding hypothesis, with a separately reproducible
[numerical record](chart-diagnostic.json). It is not a controlled-chart reproduction, proof
of the authors' method, correction of the input, or resolution of the failing section checks.
The 89aad54 source replay still returned 228 section results and two explicit zero-moment
refusals; its [source checkpoint](../prescribed-lateral/source-89aad54.json) identifies that run.

## Current-source replay and workflow, 89aad54

The [original comparison](../../EQ26_REFERENCE_COMPARISON.md), including its in-app copy, is
**historical recorded evidence**, not a live description of every later feature or a current
calculation. In particular, its 181-record catalogue count belongs to that recorded run. The
newer source replay used 257 records (250 numeric, seven missing), **all unverified**. It ran
all 130 input fixtures through the same section-form service boundary as the UI, returning
26 beam sizing results, two beam capacity results, 200 conditional column results and two
zero-moment refusals. All 100 direct column results retained the nonconvexity failure; two of
100 explicitly selected conservative results also returned `REVISE_SECTION`. The separate
[Windows runner](../prescribed-lateral/windows-89aad54.json) repeated the batch with the same
228 results and two refusals; that count does not mean agreement with the PDF.

The [current replay excerpt](source-89aad54-excerpt.json) retains the four actual returned
Table 27/12 service records, including exact inputs, checks, load cases, raw/used capacities,
result hashes and independent raw-capacity references. This is an excerpt, not the complete
230-record replay or a full serialised service result. The complete replay was generated in
ignored `.artifacts/current-eq26/comparison.json`; its SHA-256 and the source-run log hash
are recorded in the excerpt. Reproduce the full comparison with
`python tools/verify_eq26.py --output .artifacts/eq26-replay` using a new output directory.
Hashes identify recorded bytes; numerical bytes may differ on another platform. Six separately
run pure-Python research tests check the excerpt and diagnostic evidence; they are not part of
the earlier 2,453-test full-suite count and do not execute the service.

| Conditional layout and method | Raw / used capacity, kN·m | Actual-action utilisation | Maximum including minimum eccentricity | Status |
|---|---:|---:|---:|---|
| A, direct | 407.260597 / 407.260597 | 1.005504 | 1.006722 | REVISE; raw curve fails convexity |
| A, conservative | 407.260597 / 407.260056 | 1.005506 | 1.006724 | REVISE |
| B, direct | 403.624962 / 403.624962 | 1.019417 | 1.020651 | REVISE; raw curve fails convexity |
| B, conservative | 403.624962 / 403.623424 | 1.019423 | 1.020657 | REVISE |

The printed example reports **438 kN·m** and **0.901** for that row. Neither conditional
layout establishes the actual as-detailed cage, and the supplied effective lengths and
both-end-restraint declaration do not validate the example's sway frame. The independent
[chart sensitivity](../../research/EQ26_TABLE27_DIAGNOSTIC.md) does not alter these results.

| EQ26 workflow | Actual 89aad54 application status |
|---|---|
| Six-storey, ~30.5 m building geometry | No building model or PDF-to-grid conversion; the building service refuses. The separate experimental frame is limited to four storeys and is not an EQ26 reproduction. The example also exceeds the agreed ~15 m product scope. |
| Gravity loads and seismic weights | No building/slab tributary or self-weight generator. Manually entered regular-frame loads do not establish the example's loads. |
| Legacy period, base shear, floor forces and torsion | Independent arithmetic checks of printed values only; no implemented IS 1893 seismic engine, diaphragm, mass/spectrum or code-selected eccentricity. The later manually prescribed force/offset is a generic static pattern, not the example's seismic analysis. |
| Space frame, design combinations, drift / P-delta | The later experimental frame can solve manually entered linear cases and one manual combination, but has no six-storey example model, generated code combinations, code drift, P-delta or member-design handoff. No EQ26 frame result was produced. |
| Beam and column checks | The supported, supplied-action section cases were run through the UI service as above. They remain draft, conditional and use unverified code data; no automatic cage or complete member design is implied. |
| Footing, ductile details, drawings / BBS | Separate limited axial-pad/transfer tools do not reproduce the example's biaxial footing or complete foundation. Ductile capacity shear, joints, detailing, schedules and construction outputs remain unavailable. |

For example, the replay's **independent arithmetic**, not an application seismic result,
sums the printed seismic weights to **39,286 kN**, gives an unrounded legacy period of
**0.973388 s**, and multiplies the printed rounded coefficient by the total weight to obtain
**1,320.0096 kN**. The footing arithmetic gives **16.8 kN·m** for the expression printed as
`6 + 12 × 0.9 = 18.8`. These checks neither implement the legacy seismic/footing workflow nor
settle code applicability. The full historical report retains additional printed discrepancies.

## Completed publication — exact identity, not inferred from a build

**[Download Windows EXE + runtime — 57,263,854-byte ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/46638464857/artifacts/15484646280)**.
Source **`98702eebe80cbca962555b405f98ea4f917fc592`**, manual publication **46638464857**,
artifact **15484646280**, API expiry **2026-12-08 11:50:04 UTC**.

- [Publication summary and hashes](publication-summary-98702ee.json)
- [Successful authorised publication: jobs, steps, annotation tails, artifacts](publication-98702ee.json)
- [Windows/Ubuntu source CI 46638466448](source-ci-98702ee.json)
- [Automatic Windows build 46638466469](windows-build-98702ee.json) — passed, binary upload skipped
- [Original dispatch-only record](publication-request-98702ee.json) — historical in-progress state,
  not a second dispatch or the final upload evidence
- [No-CMD instructions, scope and exact hashes](../../WINDOWS_DRAFT_BUNDLE.md)

| Native gate | Observation |
|---|---|
| Windows source CI | **1,309 tests / 420.74 s**, zero skips; lint/pip/audit/solver/assistant gates PASS |
| Ubuntu source CI | **1,309 tests / 229.73 s**, zero skips; source gates PASS |
| Automatic Windows build | **1,309 tests / 373.51 s**, real frozen/source gates PASS; no binary publication |
| Explicit publication run | **1,309 tests / 336.91 s**, full native gates repeated before uploads |
| Independent EQ26 batch on build host | **228 section results / two zero-moment refusals**; no forced PDF agreement |
| Actual frozen EXE | Real solver; **20 section-command paths**, **21 desktop flows / 78 full source-file comparisons**, **nine assistant protocol flows / eight semantic files** |
| Native source capture generation | Existing full-page/assistant/column capture gates plus **36 EQ26 captures** PASS |
| Final distribution inventory | **698 files**, excluding the manifest itself |

The binary ZIP SHA-256 is
`eb188bcd2e90ae5168a5be439ed71e5d0a6db6a39b4c8d7a1f43760e63ea591a` (GitHub API).
The actual publication frozen EXE SHA-256 is
`a818c8164e8a5a4730c99dc3bf65f813e77bbafdb7324337bcf4f7166c3ec9e9` (CI annotation).
The [separate evidence archive 15484996310](https://github.com/jesdswr-creator/struct-ai/actions/runs/46638464857/artifacts/15484996310)
is **37,413,172 bytes**, expires **2026-12-08 11:50:10 UTC**, API ZIP SHA-256
`49b300c964b981c90b1f26f4367368def298ec45ece87148dd2a8374878a9753`.

Native archive bodies were **not** retrieved, locally rehashed or visually inspected here;
no signed redirect was followed. Job/step execution and annotation tails are actual API
observations. Linux offscreen captures were reviewed separately. The runner is Windows Server
2025 / Python 3.12.10, not a clean no-Python Windows 11 machine. Assistant responses are prescribed
HTTP fixtures, not live Ollama acceptance. The former user-reported clean diagnostic acceptance
is retained and does not automatically accept this new binary.

Bundled documentation predates publication and may still call it pending. The later repository
handoff records the finished upload without rebuilding the EXE. The earlier 099ef0e bundle has
uniform columns but no EQ26 or mixed-cage features. Full building/current-code, installer/signing,
physical-DPI, target-hardware and live-model gates remain open.

**Post-publication handoff check:** [111 supplemental tests and quality log](post-publication-check.txt)
(107 / 17.51 s + four selected reference checks / 0.40 s), Ruff/147-file format/pip/diff PASS.
[Integrity audit](post-publication-integrity.json): all **200 source/build/resource fingerprints**
remain unchanged from the published source; local handoff links and the historical M3 report
suffix were checked. This documentation-only check is not another full 1,309-test run or a rebuilt EXE.

## Restored baseline

At engineering/documentation source `76e474a798324ec760b36d03b322b2be42275af1`, the refreshed Linux
checkout passed **964 tests, zero skips, in 169.07 s**; Ruff, format (139 files), pip and diff
checks passed. [Actual log](restored-baseline.txt). Real PySide6 and OpenSees 3.7.1 were restored
using development-only native libraries; there were no changes to application requirements or
bundled dependencies. This is a new local baseline, not a new Windows binary or acceptance test.

Rendered-page review has confirmed the relevant input/table text, including the printed
Table 14 compression-area inconsistency, Table 25 alpha above its endpoint, Table 18 simplified
capacity method, and page 48 arithmetic inconsistencies. These will be recorded separately from
application numerical/model differences. Full-building and current-code verification remain
unavailable.

## Mixed-cage source checkpoint

- [Targeted service/UI/assistant/history gate](mixed-ui-checks.txt): **407 passed / 96.07 s**.
- [Full actual-dependency gate](mixed-full.txt): **1,062 passed / 221.73 s**, zero skips;
  Ruff, 142-file format, pip and diff checks PASS.
- Two separately declared diameter assignments, independent integration/roots, physical overlap
  refusals and original uniform output/hash preservation are tested. These tests verify the
  declared model, not the PDF's ambiguous as-detailed assignment or current-code compliance.
- Continuation restored all working files but not Git metadata/native caches. The recorded
  [metadata recovery](recovery-after-continuation.json) matched 496 baseline files and preserved
  all 11 deliberately modified tracked files. Only the metadata was reset to the fetched branch;
  no working files were overwritten. Development-native dependencies were rebuilt separately.

At that checkpoint, the full comparison/native-reference gates were not complete. The separate
integrated source evidence below now completes the comparison; those older logs alone do not
establish a newer native Windows run or publication.

## Integrated source gate and actual comparisons

- [Full quality log](local-quality.txt): **1,309 passed / 332.08 s, zero skips**, Ruff,
  **147-file** format, pip and diff checks PASS.
- [Actual reference batch log](comparison-run.txt): **228 calculated results + 2 refusals**.
- [Complete machine-readable comparison](comparison.json): every original printed observation,
  input, method, returned CheckResult/status/hash, raw/used capacity, actual-use warning and
  independent capacity reference. The file is evidence, **not a normative code catalogue**.
- [Readable comparison](../../EQ26_REFERENCE_COMPARISON.md), also embedded in the native UI.
- [Actual code audit](code-catalogue-status.json): **181 unverified records / 177 numeric / four
  missing**, unchanged digest, no new normative records. Actual beam usage is 12 or 24 records;
  columns consume 38. Missing/current-code routes remain blocked.
- [Real solver](source-solver-selftest.json), [20 command paths](source-sections-summary.json),
  [21 desktop flows / 78 files](source-desktop-summary.json), and
  [nine assistant protocol flows / eight semantic files](source-assistant-summary.json).
  The assistant uses fixture HTTP responses, **not a live model**. Full source smoke files remain
  local generation products; the summaries retain their validation/hash records.
- [36 EQ26 captures](../../screenshots/eq26/README.md) plus
  [76 refreshed nine-page captures](../../screenshots/eq26-desktop/README.md). Actual widgets,
  real worker results, both themes, normal sizes and logical 125%/150%; not physical-DPI,
  screen-reader, target-hardware or clean-Windows acceptance.

### Complete representative returned runs

- [B2001 −477 kN·m sizing](EQ26_T13_B2001_0250_NEG.json)
- [Table 18 hogging capacity failure](EQ26_T18_HOGGING.json)
- [Table 27/12, conditional layout A, conservative failure](EQ26_T27_C12_A_CONSERVATIVE.json)
- [Table 27/12, conditional layout B, conservative failure](EQ26_T27_C12_B_CONSERVATIVE.json)

Independent hand/steel integration and a different root algorithm agree with the **declared
models**: maximum moment errors 1.3358203432289883e−10 kN·m (beams) and
6.623963599849958e−9 kN·m (columns). They do not establish PDF agreement, exact mixed-bar placement,
sway-frame assumptions, current-code compliance or full-building safety.

### Failures found and preserved

- First integrated reference run: **288 passes, 12 fixture setup errors**. The
  [actual smoke failure](desktop-reference-first-failure.json) shows that the automation returned
  to Beams before a consecutive column case, so its actual controls were hidden. The harness
  now navigates to and asserts visible active-family controls; no assertion was bypassed.
  [Packaging regression after repair](desktop-regression-after.txt): 12 PASS.
- Actual dark screenshot review found a white native Markdown viewport. The
  [regression-first pixel failures](reading-theme-before.json) preserve the exact console/hash;
  [repaired targeted gate](reading-theme-after.txt) passes both theme tests plus the reference
  workflow. QSS was corrected, not the expected background. Pre-fix captures are not delivered.
- The original PDF's numerical disagreements are retained separately: Table 14 area/percentage,
  Table 25 alpha, Table 20 middle-span shear geometry/arithmetic and page 48 footing arithmetic.
  The main unresolved section comparison is Table 27/12: conservative utilisation
  **1.006724 / 1.020657**, not printed **0.901**. Neither interpretation is approved.

## Earlier native mixed-cage checkpoint — not the final reference binary

The explicit-cage checkpoint **43e40e23fbceabefd060f9a514d77fc058b6fdb5** passed
[source CI 46630820403](mixed-checkpoint-46630820403.json) and
[Windows build 46630820365](mixed-checkpoint-46630820365.json). These are API job/step
observations, not local native-archive rehashes or a publication. The push build did not upload
an EXE. The later integrated reference build/publication must be identified separately.
