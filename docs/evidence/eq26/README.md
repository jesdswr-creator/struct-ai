# EQ26 reference evidence — source complete; integrated native publication separate

The supplied PDF is identified in [the scoped plan](../../EQ26_REFERENCE_PLAN.md). It is not
committed or redistributed. Numeric source fixtures must preserve printed disagreements, not
serve as exact capacity oracles for a different material model/code edition.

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
