# UI-first access to the implemented section engine — 2026-11-27

This is the retained **six-tool UI baseline plan**, not a current capability inventory.
The later [column plan](COLUMN_STAGE_PLAN.md) and [M3 guide](M3_COLUMNS.md) add the seventh
form/column curves under the same service, explicit-input and stale-result rules.

## User direction and honest scope

The user explicitly rejects a CMD-only workflow and requests all functionality inside
the desktop. Prioritise **UI access to every currently implemented service** now. This
is not authorisation to invent building results, accept incomplete M2, skip M3–M15
verification or label the application a complete structural designer.

The existing M1/scoped M2 mathematics and all 159 unverified records remain unchanged.
No new clause, design constant, load, building assumption or solver is adopted here.
The outstanding full-building requirements and source-data blockers remain in
`IMPLEMENTATION_PLAN.md` and `KNOWN_LIMITATIONS.md`.

## Planned implementation and assumptions

1. **Real forms, not a JSON-only editor:** all six tools (flexure sizing/assessment,
   shear/torsion, development length, cover/spacing, supplied-deflection limits).
   Text inputs have units; no numeric defaults, spin-box clamping or implied engineering
   confirmations. Service-owned schema metadata defines required fields, nullable
   choices, bounds and fixed tool conventions. Optional/null selections are explicit.
   Fixed conventions are displayed. Samples require explicit opt-in and remain SAMPLE.
2. **Service-only execution:** `engine_service.py` is still the sole GUI entry point.
   Form parsing, strict validation, calculation, persistence and report rendering happen
   behind it. An isolated process plus a QThread supervisor provides real cancellation,
   staged progress, main-thread result delivery and late-result suppression.
3. **Desktop workspace:** nine requested navigation pages. Project, Beams, Checks,
   Outputs and Settings have functional actions; Analysis opens the real solver
   diagnostic inside the application. Model/Loads/Columns describe unavailable stages
   and refuse unsupported execution—no synthetic building model or misleading charts.
4. **Inspectable outputs:** exact CheckResult rows (including clauses), source-returned
   quantities, unchanged Markdown trace, raw JSON and input/engine/data/result hashes.
   Failed checks stay REVISE SECTION. Editing inputs clears stale results everywhere.
   Tables use QAbstractTableModel/proxies, not per-cell widgets.
5. **Section-workspace save/load:** a distinct, bounded, versioned format for editable
   form drafts and any integrity-checked completed run; never called BuildingInput.
   On reopen, saved results are historical only and rerun is required. New-file exports
   do not overwrite files; workspace overwrite requires explicit consent/conflict checks.
6. **First-run review, permanent DRAFT notice, accessibility and themes:** native titlebar,
   minimum 1100×700 logical pixels, scrollable forms, labelled controls, keyboard actions,
   token-generated light/dark styles, no QtWebEngine, no hidden Ollama/model downloads.
7. **Verification:** existing numerical expectations unchanged; headless form round trips,
   strict ingress/persistence/provenance/cancellation tests; real pytest-qt form execution,
   errors, stale-state handling, cancel, save/load, theme and scope tests. Capture actual
   widgets in both themes/sizes. Report what was actually viewed/tested; native DPI,
   performance and clean-machine acceptance remain separate gates.
8. **Delivery:** default EXE launches the new workspace. Preserve diagnostic and file CLI
   compatibility; add a real frozen desktop-section selftest, compare returned results
   with source, and require it before an authorised Actions artifact upload. Reissue the
   bundle only after native CI passes; no pretend successful upload or complete-M14 claim.

## File-level increments

- `services/section_forms.py`, `section_workspace.py`, `section_jobs.py`, shared process
  supervisor and `engine_service.py`: form definitions/parsing, safe I/O, public APIs.
- `gui/widgets/section_form.py`, result/table adapters, `gui/desktop_window.py`, Qt worker
  adapter and `gui/app.py`: actual input-to-service-to-result workflow and navigation.
- `gui/desktop_smoke.py`, `app_entry.py`, `tools/`, packaging workflow/docs: actual frozen
  desktop smoke, screenshots and explicit scope/verification evidence.
- New unit/integration/pytest-qt tests; existing numerical tests retained unchanged.
- Update `MILESTONE_REPORT.md` with exact outcomes and limitations before any later
  engineering milestone is advanced.

## Environment recovery before this increment

The workspace snapshot retained all 186 files from published documentation revision
`35e94d08261cbb3fc9a39114079e3bc3269b9b32`, but local Git metadata pointed at the initial
commit. Every file was byte-compared against the fetched same-branch revision: zero
differences. A mixed reset restored **metadata only**, retaining every working file.
Pinned dependencies were restored; baseline **510 headless tests passed in 15.79 s**, Ruff
passed. The 16 Qt-dependent tests were not run in that baseline because this sandbox
lacks system GL/EGL/xkbcommon/D-Bus libraries. No skip markers were added.
