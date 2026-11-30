# struct_ai

**Native draft section desktop · M1 flexure + scoped M2 checks · NOT FOR BUILDING DESIGN**

A structural-engineering application in verified increments. All six implemented
section tools now have **native forms, Run/Cancel, results, checks, reports and save/load
inside the desktop**. No CMD launcher is needed for the packaged UI. The real OpenSees
cantilever diagnostic is reachable from Analysis.

**This is not yet a complete structural designer.** Building models, generated loads,
seismic analysis, column design, ductile detailing, bar schedules/construction exports
and Ollama remain unfinished. Unavailable pages say so; no fake building results appear.
All **159 code records are unverified**, and every calculation reports its actual-use count.

> DRAFT: must be reviewed and sealed by a licensed structural engineer.
> Passing software tests or draft section checks does not establish code compliance.

## Use the desktop

1. Open `struct_ai.exe` from the fully extracted native-desktop bundle; keep `_internal`.
2. Review the first-run acknowledgement, then open **Beams**.
3. Select a tool. Enter explicit values, or opt into **Load SAMPLE…** / **Import input…**.
   Samples never load/run automatically; imported/sample unverified-data choices reset to No.
4. Review all fields and required acknowledgements, scroll to geometry/material inputs,
   then click **Run calculation**. Cancel remains responsive.
5. Inspect **Quantities, Checks, Trace and JSON**. Export through **Outputs**; save/reopen
   the editable section through **Save/Open**. Reopened results require rerunning.

[Full no-CMD desktop guide](docs/DESKTOP_USER_GUIDE.md) ·
[Engineering scope and limitations](docs/KNOWN_LIMITATIONS.md) ·
[Milestone report](MILESTONE_REPORT.md)

### Windows EXE delivery status

**[Download the new native-desktop EXE + runtime — ZIP, about 56 MB](https://github.com/jesdswr-creator/struct-ai/actions/runs/46408318263/artifacts/15374091840)**

Built from **`923f57b323ae6b0cbe7e49592d05a9672df92567`** in successful authorised
[publication run 46408318263](https://github.com/jesdswr-creator/struct-ai/actions/runs/46408318263).
Expires **2026-12-07 11:23:31 UTC**. Extract All, keep `_internal`, double-click
**struct_ai.exe → Beams**. This download contains the native section UI, unlike the
older `c60b6e9` diagnostic-GUI/section-CMD bundle. Automatic push/PR uploads remain disabled.

[Windows bundle instructions and exact publication record](docs/WINDOWS_DRAFT_BUNDLE.md).
This is an unsigned onedir test bundle, not an installer or commercial release. Clean
Windows testing of a new bundle is separate from the earlier user-reported diagnostic
acceptance. Do not disable security protections if a build is blocked.

## Actual desktop preview

Real offscreen Qt capture after an explicitly selected SAMPLE and real isolated service
run—not a mockup, default result or full building design:

![Native beam-section forms and returned result](docs/screenshots/desktop/light-1366x768-scale-1-beams-sample-checked.png)

[Dark theme](docs/screenshots/desktop/dark-1366x768-scale-1-beams-sample-checked.png) ·
[Failed checks](docs/screenshots/desktop/light-1366x768-scale-1-checks-sample-revise-failed-only.png) ·
[All nine pages, both themes/sizes and scaling evidence](docs/screenshots/desktop/README.md)

## What is implemented

| Area | Actual capability |
|---|---|
| M0 / M0b | Units, typed errors, code provenance, immutable checks, sole service boundary, independently checked two-node OpenSees diagnostic |
| M1 draft flexure | Rectangular, doubly reinforced and T/L section sizing/assessment; continuous layer areas, not selected bars |
| Scoped M2 | Restricted shear/torsion, supplied stirrups, straight Ld, base cover/minimum spacing, externally supplied deflection limits |
| Native UI increment | Six tools, nine-page navigation with explicit gates, real workers, error/cancel, current-result checks/reports, section-workspace I/O, themes and review notice |
| Packaging | New Windows native-desktop onedir EXE published after full tests, actual native frozen desktop and source/file comparison gates |
| Still unavailable | Complete M2, columns, ductile detailing, building loads/3D/seismic/envelopes, bars/BBS, independent building verification, DOCX/DXF/XLSX, Ollama, full M13–M15 acceptance/installer |

[Flexure basis/usage](docs/M1_BEAM_FLEXURE.md) · [Scoped component checks](docs/M2_BEAM_CHECKS.md) ·
[Desktop plan](docs/DESKTOP_SECTION_PLAN.md) · [Full remaining plan](docs/IMPLEMENTATION_PLAN.md).

## Verification — distinguish source, frozen and human acceptance

**Latest local gate: 628 tests passed, zero skips**, including 33 actual desktop Qt
cases and 11 desktop-packaging integration cases; Ruff/112-file format and pip consistency
pass. All existing numerical/property/solver/worker tests remain. The Linux Qt prerequisites
were restored for this increment; the old 510-headless-only limitation no longer describes
the current local test run.

The new desktop smoke actually executes **14 UI/process/file paths**: ten SAMPLE forms,
failed shear checks, missing fire data, cancellation and saved-history reopen/rerun.
The Windows packaging/publication gate passed and compared **51 exported input/result/
report/workspace/error files** between source and the actual frozen EXE. Existing five-check
diagnostics and 15 section-command smoke paths also passed. No mocked calculation substitutes.
**Windows and Ubuntu each passed all 628 tests**; publication repeated all 628 and the
native frozen gates. [Exact runs, hashes and retrieval limits](docs/evidence/desktop/README.md).

There are **76 real offscreen captures**, with hashes/dimensions/page timings in their
manifests. Text-token contrast tests pass ≥4.5:1. Offscreen logical scaling is not native
Windows DPI acceptance or proof of fit on a smaller physical monitor. Full screen-reader,
Windows cold-start/idle-memory, 4 GB target-machine and new clean-machine checks remain open.

Historical evidence is retained separately:
[M0b](docs/evidence/m0b/windows-ci-2026-11-27/README.md) ·
[M1](docs/evidence/m1/README.md) · [M2 publication](docs/evidence/m2/README.md).
The earlier user reports clean Windows/no Python/Qt/OpenSees/Ollama, five passing GUI
checks and both diagnostic selftests; OS/reports/screenshots were not independently
reviewed. That report does not automatically accept this new desktop binary.

## Development and testing

Windows target: **Windows 11 x64, CPython 3.12.10 x64** (proposed, not certified).
Supported Python range is **≥3.11,<3.13**, but the Windows OpenSees wheel specifically
requires CPython 3.12 x64. Exact pins live in `requirements.lock`: OpenSeesPy/native wheel
3.7.1.2, PySide6 Essentials/Shiboken 6.8.3, Pydantic 2.11.7, PyInstaller 6.14.2.
No PyQt, QtWebEngine, Torch, model weights or Ollama dependency is installed.

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock
.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.venv\Scripts\python.exe -m struct_ai
```

Developer verification (ordinary packaged-app use needs no commands):

```bat
set QT_QPA_PLATFORM=offscreen
set PYTEST_QT_API=pyside6
set PYTHONUTF8=1
.venv\Scripts\python.exe tools\check.py
.venv\Scripts\python.exe tools\list_unverified.py
.venv\Scripts\python.exe -m struct_ai --selftest --output .artifacts\source-selftest.json
.venv\Scripts\python.exe -m struct_ai --gui-selftest --output .artifacts\source-gui-selftest.json
.venv\Scripts\python.exe tools\smoke_desktop.py --output .artifacts\new-desktop-evidence
```

Use a new desktop-evidence directory each time; existing evidence is refused. The Windows
smoke wrapper removes external Python/plugin/library overrides and exercises the native
`windows` Qt plugin. Linux source smoke may use explicitly installed Qt prerequisites;
frozen verification never inherits developer library paths. Clear `QT_QPA_PLATFORM`
before normal Windows source use. See `.github/workflows/build.yml` for the complete
published-bundle gate; the legacy local batch script is not equivalent distribution evidence.

Linux development additionally needs compatible GL/EGL/xkbcommon/D-Bus/BLAS/LAPACK
libraries. Use the same lock file and `QT_QPA_PLATFORM=offscreen PYTEST_QT_API=pyside6
python tools/check.py`. A Linux freeze also needs a compatible shared `libpython`;
no new supplementary Linux frozen bundle is claimed for this increment.

## Architecture and engineering integrity

```text
Native forms / CLI / future bounded assistant
  → services/engine_service.py (only engine entry point)
  → strict validated inputs → deterministic calculation + checks
  → unchanged result / CheckResults / actual-use code provenance / SHA-256
  → UI tables, trace, JSON and integrity-bound section-workspace history
```

The QThread supervisor owns real spawned-process lifecycle and cleanup. Results return
on the GUI thread; Cancel suppresses even queued late delivery. Editing invalidates
results. Save/export errors remain visible and do not falsely approve calculations.
Tables use QAbstractTableModel/proxies, not per-cell widgets.

Section documents are **not BuildingInput**. `design_building()`, building project I/O
and slab/footing/staircase design refuse with `NotImplementedError`. No actions, site/soil,
material choice, regularity classification, resizing or load combination is inferred.

Each check preserves `name, ok, clause, demand, capacity, ratio, units`. For minimum
checks, demand is the required amount and capacity the provided amount. Diagnostic
ratios are numerical error/error budget, not member utilisations. Analysis uses kN/m;
sections use N/mm; conversions live only in `units.py`.

Public-source numerical transcription is authorised **only as unverified draft data**.
All 159 records retain clause/edition/units, `verified=false`, `verified_by=null`.
Required null/missing values raise `MissingCodeValue`. Fire/max-crack/chart routes and
current-amendment compliance stay blocked; no copyrighted code prose is reproduced.
Canonical results exclude timestamps/host paths; same-input/data/engine reproducibility
is tested. Different OS/toolchain bit identity is not silently assumed.

## Review, logs and licensing

Windows logs: `%APPDATA%\struct_ai\logs`; Linux: XDG state. Settings → Copy diagnostics
reports versions and log path, not secrets. Review logs before sharing private project data.

Internal use is the selected distribution intent. The bundled OpenSeesPy licence
requires a separate licence for commercial redistribution. PySide6 uses the LGPL
alternative with replaceable dynamic libraries; Inter retains its SIL OFL licence.
[Notices](struct_ai/gui/resources/NOTICES.md). No signed release, Inno Setup installer,
commercial licence clearance or automatic update mechanism is provided.

The full structural-designer/Ollama request remains open. Engineering/source review,
remaining milestone implementation and human acceptance must precede any complete-design
claim. [Known limitations](docs/KNOWN_LIMITATIONS.md) · [Milestone report](MILESTONE_REPORT.md).
