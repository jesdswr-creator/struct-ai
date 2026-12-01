# EQ26 reference evidence — work in progress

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

The full EQ26 numeric comparison and final Windows/native publication gates follow this checkpoint;
this log alone does not establish them.
