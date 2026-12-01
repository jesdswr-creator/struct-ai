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
