# EXE-only delivery and beam confinement — bounded continuation plan

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

This plan responds to the request for only an EXE output in Actions and to continue unfinished
engineering. It does not declare the full-building designer or M4 complete.

## Delivery

- One Windows workflow/job, exact dependencies, full tests/lint and actual frozen execution.
  Remove the duplicate cross-platform workflow, repeated screenshot matrix, evidence uploads,
  and raw CI evidence copied into the runtime. Preserve historical repository evidence.
- The user's EXE request authorises one seven-day Windows runtime artifact on a successful
  trusted push/manual run. PRs test/build but do not publish. No separate publication dispatch
  is needed. An EXE alone is not portable: the onedir `_internal` libraries must remain beside it.
- Keep the short launch/scope/licensing README and a source/file-hash manifest. Samples, notices,
  fonts and scientific data remain application resources. No model weights, CMD launcher or
  standalone evidence/screenshot download is needed to use the forms.
- Source/native parity, failure/refusal/cancel paths and the real solver still gate upload.
  New UI captures/review are a local milestone task, not a repeated Actions matrix.

## Selected unfinished increment: beam clause 7.6

The retrieved base IS13920:2016 clause 8 (renumbered 7.6), Amendment 1 (2017), and Amendment 2
(2020) are public-source **unverified drafts**. Amendment 2 expressly applies 7.6 to beams and
columns. Amendment 1 replaces the entire 7.6.1(b) spacing list with 6 times the smallest
longitudinal diameter. Separate beam 6.3.5 spacing/2d requirements still apply.

1. Extend the existing ductile-beam form, not a command-only feature. Require explicit outer
   core dimensions, externally established effective h, link-layout reference and manual
   restraint/uniform-link-size declarations. No core, h, topology or certificate is inferred.
2. Check both single-link-bar Ash branches at each entered end spacing. Do not sum legs for
   confinement, credit measured steel overstrength, or use confinement to waive link-only shear.
3. Check special length `max(larger section dimension, Lclear/6, 450 mm)` at both ends, amended
   6db spacing, and h <= 300 mm. The same supplied end regions must also pass 6.3.5, including
   2d_max length and its independent spacing rules. One uniform supplied layout/diameter is
   assumed throughout those regions. A long span can require more than 2d.
4. Reuse the already sourced 7.6 records without changing their bytes or inventing new values.
   Their historical `column.confinement_*` identifier prefix does not change the cited clause's
   beam application. Auto-h and current-amendment requests remain explicit missing-data errors.
5. Version fresh beam results. Preserve old beam results and workspace hashes as historical;
   reopen old workspaces with new fields **blank**, never backfill engineering values. A rerun
   requires completing the new data. Existing column/joint calculations must remain identical.
6. UI, report, assistant reference facts, save/reopen and real source/frozen smokes must exercise
   the new passing checks, an area failure despite passing shear, long-zone failure and missing h.
   All new geometry/layout decisions and confirmations are manual-only for the assistant.

## Verification before release

Independent rational arithmetic (including both branches and asymmetric spacings), inclusive
boundary/next-float tests, single-bar versus summed legs, nominal grade, missing/wrong-unit data,
physical geometry, required declarations, strict shear retention, deterministic hashes and exact
legacy preservation. Real Qt fields/worker/export/history tests and light/dark screenshots;
full pytest/Ruff/format/pip/diff before upload. No expected result is adjusted to hide a failure.

Restored unchanged baseline: **1,566 tests / 442.68 s, zero skips**, real Qt/offscreen and
OpenSees 3.7.1 loaded, Ruff/155-file format passed. Linux native bootstrap is local development
support, not part of the Windows payload or new engineering acceptance.

## Sources actually re-read for this increment

- https://archive.org/download/gov.in.is.13920.2016/IS13920%3A2016_djvu.txt — base 8.1(a/c),
  rectangular-link geometry, and the separate column-only full-height provisions.
- https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.1%3A2017_djvu.txt — renumbering,
  7.6.1 opening edit and complete spacing-list replacement; separate beam limits retained.
- https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.2%3A2020_djvu.txt — explicit beam
  application and shear-governing requirement.
- Existing [source decisions](research/M4_DRAFT_DESIGN_BASIS.md) retain the base PDF/secondary
  corroboration, OCR caveats and unresolved effective-layout interpretation.

No scan/current-edition verification or copyrighted code prose is supplied. Full beam anchorage,
laps, flexural capacity generation, column shear, joint ties, building analysis/design, BBS and
construction exports remain unfinished; new offscreen/CI tests do not transfer clean-machine,
physical-DPI, live-model, signed-installer or licensed-engineer acceptance.
