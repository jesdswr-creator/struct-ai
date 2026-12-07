# Code-data policy — M1 / scoped M2 / scoped M3 public-draft route

The user explicitly authorised numerical transcription from **cited public sources for
draft implementation** on 2026-11-27. This supersedes earlier research-only permission,
not the fail-closed/verification policy. It does **not** establish controlled-code,
amendment-complete or production-compliance data.

There are four required code namespaces. IS 456 contains **205 unverified records**
(201 numeric, four null); IS 13920 contains **52 unverified records** (49 numeric, three
null). IS 875 and IS 1893 are empty, not verified. Whole-building design still raises
`NotImplementedError`; current-amended-code section routes raise `MissingCodeValue`.
The independently maintained historical comparison covers **257 records**, but is not
controlled-code or professional verification. See the [record review](CODE_RECORD_REVIEW.md)
and the [M1](research/M1_DRAFT_DESIGN_BASIS.md), [M2](research/M2_DRAFT_DESIGN_BASIS.md),
[M3](research/M3_DRAFT_DESIGN_BASIS.md), [M4](research/M4_DRAFT_DESIGN_BASIS.md) and
[footing](research/SQUARE_FOOTING_DRAFT_BASIS.md) bases for assumptions and exclusions.

Current catalogue digest:
`9001a92a524dec780312f22560185a5295aae7b20f20f4bb2e2e3aa55c47e604`.
[Record-by-record historical comparison](evidence/code-review/record-comparison.json).
Public OCR/teaching sources do not establish scan-image, controlled-edition or complete
current-amendment review.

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
