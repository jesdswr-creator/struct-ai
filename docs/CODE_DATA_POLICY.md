# Code-data policy — scoped public-draft routes

The user explicitly authorised numerical transcription from **cited public sources for
draft implementation** on 2026-11-27. This supersedes earlier research-only permission,
not the fail-closed/verification policy. It does **not** establish controlled-code,
amendment-complete or production-compliance data.

There are four required code namespaces. The current catalogue has **296 unverified
records: 288 numeric and eight null**: IS 456 has 216 (211 numeric/five null), IS 13920 has
52 (49 numeric/three null), IS 1893 has 28 numeric draft values and IS 875 remains empty.
The latest ten additions are nine unverified Table 18 draft factors and one explicit missing
current-amendment route. These values do not establish an implemented code-complete seismic
or wind method. Whole-building design still raises `NotImplementedError`; current-amended-code
routes raise `MissingCodeValue`. The independently maintained historical comparison covers
**only the earlier 257 records**; seismic-weight/factor, spectrum and M5 additions remain
outside it and are not professionally or controlled-edition verified. [Historical review](CODE_RECORD_REVIEW.md) ·
[Uploaded-source partial review](UPLOADED_STANDARDS_REVIEW.md) · [M5 scope](LOAD_COMBINATIONS_PLAN.md).

Current catalogue digest:
`bc5e4fdb43f1e490f387cfa3b5676f3851efdda63991958b755be54868edef52`.
The prior 257-record [comparison](evidence/code-review/record-comparison.json) retains its
original digest and is not rewritten as evidence for the new records. Selected uploaded scan
pages were inspected, but not the full controlled edition or complete current amendments.

Every scalar, table cell, prescribed coefficient and limit belongs in
`struct_ai/codes/<namespace>/data/*.json`. A catalogue has `schema_version: 1`, a `code`
namespace and a `constants` array. Each record requires:

- `key`: stable identifier local to its namespace;
- `value`: finite JSON number or `null` (no numeric strings or booleans);
- `clause`, `code_edition`, `units`: explicit non-empty source metadata;
- `verified`: ship `false`;
- `verified_by`: ship `null`;
- `source`: identifies the authorised source, without reproducing code text;
- `verification_note`: includes `TODO_VERIFY` when the numerical value is missing.

Do not replace unknown values or references with remembered values. `require()` raises
`MissingCodeValue` when an identifier is absent, its value is null, or its edition,
clause or units still contains `TODO_VERIFY`. M1/M2/M3 callers also declare expected units;
a mismatch raises `CodeDataError` before consumption is recorded. Invalid physical
curve ordering and required missing values do not receive fallbacks.

Usable but unverified values are logged in a run-local tracker. A result retains that
immutable snapshot and its data hash. The report/GUI warning is exactly
`UNVERIFIED CODE CONSTANTS USED: N` when N > 0. N counts **distinct consumed records**,
not repeated accesses or all catalogue entries. Render that snapshot rather than
recounting the registry. The M0b solver diagnostic still consumes **zero** code values,
even though the inventory is no longer empty; its data digest changes with the inventory.

An explicit verification workflow is not implemented. Tests enforce that all shipped
records remain unverified. The schema can represent a future verified record only with
a numerical value and an identified verifier; it does not grant verification itself.
M1/M2/M3 results always declare `verified_code_compliance:false`. A changed amendment scalar
cannot turn on a compliance workflow that does not exist.

`python tools/list_unverified.py` lists every unverified entry, including nulls.
`--json` returns the inventory and canonical data digest. `--data-root PATH` is an
explicit alternate audit/testing input, never a silent fallback for missing packaged
data. Malformed/missing catalogues, duplicate JSON keys and duplicate IDs fail loudly.

Unit conversion factors, algebraic integration and mathematical identities are not code
constants. Numerical root budgets/reserves must be named, documented and disclosed;
they may not relax an engineering pass/fail limit. Draft section examples are explicitly
SAMPLE. Synthetic registry fixtures remain labelled non-code; independent section tests
state the actual unverified draft basis rather than masquerading as certified examples.

Changing data makes a different deterministic result/data hash. Historical source,
CI, frozen or user-report evidence is preserved with its original scope/revision, not
rewritten to imply it tested a newer method or adopted source set.
