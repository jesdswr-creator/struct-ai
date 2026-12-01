# struct_ai

**Native draft beam/column section desktop + optional local Ollama · NOT FOR BUILDING DESIGN**

All **seven implemented section tools** have native forms, Run/Cancel, returned checks,
reports and save/load inside the desktop. The new **Columns** tool adds supplied short-column
P–M/biaxial assessment with independent numerical verification and visible raw/conservative
capacity distinctions. Ordinary desktop use needs no CMD launcher. Forms work without AI;
Ollama is optional and neither its runtime nor model weights are bundled.

**This is not yet a complete structural designer.** Building geometry, generated loads,
3D/seismic analysis, ductile detailing, automatic bars/BBS and construction documents remain
unfinished. Full column/member acceptance and live-model acceptance are also open. Unsupported
routes refuse; no fake building results are generated. All **181 code records are unverified**.

> DRAFT: must be reviewed and sealed by a licensed structural engineer.
> Passing software tests or draft section subchecks does not establish code compliance.

## Current engineering increment

- **964 tests passed / 194.21 s, zero skips**, Ruff/139-file formatting, pip and diff checks pass.
- **128 dedicated column tests** plus GUI/service/form/packaging coverage: independent hand
  integration, dense quadrature, a different axial-root method and independently clipped domains.
- Separate source smoke: **20 section commands**, **17 native desktop flows / 61 files**,
  **9 assistant protocol flows / 8 semantic files**, and the real OpenSees diagnostic.
- **Windows and Ubuntu each pass all 964 tests.** The actual native Windows frozen EXE passes
  the solver diagnostics, 20 section-command paths, 17 desktop flows/61-file comparisons and
  nine assistant protocol flows/eight-file comparisons. [CI/build record](docs/evidence/columns/README.md).
- **72 real column captures**, both themes and normal/125%/150% logical scaling. Actual image
  review found and fixed a dark-canvas contrast defect, with new painted-pixel regressions.

Self-review also found narrow raw-curve nonconvexity that the initial display grid missed.
**The original failing cases are preserved.** Direct mode now fails them. A separately selected
conservative inner-domain method can only reduce the raw same-Pu capacity; it retains the raw
warning and does not use an inflated convex hull. This is a software restriction, **not an
IS-code factor**, proof of universal raw-locus convexity or complete member approval.

[Columns usage and recorded results](docs/M3_COLUMNS.md) ·
[Source/independent calculation basis](docs/research/M3_DRAFT_DESIGN_BASIS.md) ·
[Exact evidence and remaining gates](docs/evidence/columns/README.md).

![Actual native column calculation and returned inner domain](docs/screenshots/columns/light-1366x768-scale-1-pass-x.png)

[Dark failed checks](docs/screenshots/columns/dark-1366x768-scale-1-nonconvex-checks.png) ·
[Column gallery](docs/screenshots/columns/README.md) ·
[Existing beam desktop](docs/screenshots/desktop/README.md).

## Use the desktop

1. Open `struct_ai.exe` from a fully extracted bundle; keep `_internal`. Check the bundle's
   source revision: the new **099ef0e** download below includes M3; the older aa389c4 does not.
2. Review the first-run acknowledgement, then open **Beams** or, in an M3 build, **Columns**.
3. Select a tool. Enter explicit values, or opt into **Load SAMPLE… / Import input…**.
   Samples never auto-run; sample/import acknowledgements reset to No. Scroll the input panel.
4. Review units, material/geometry/action declarations and the explicit calculation method,
   then **Run calculation**. Cancel remains responsive. AI cannot choose the method or run design.
5. Inspect **Quantities / Checks / Trace / JSON** and column **P–M curves**. Export through
   **Outputs**, save/reopen through **Save/Open**. Reopened results are historical until rerun.

[No-CMD desktop guide](docs/DESKTOP_USER_GUIDE.md) ·
[Ollama setup/review guide](docs/LOCAL_ASSISTANT_USER_GUIDE.md) ·
[Known limitations](docs/KNOWN_LIMITATIONS.md) · [Milestone report](MILESTONE_REPORT.md).

## Published Windows download — columns + beams + optional Ollama

**[Download the updated Windows EXE + runtime — ZIP, 56,750,287 bytes](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539/artifacts/15461343310)**

Source **`099ef0ec07bf338435b6e25381a3c91df0df6eff`**, successful authorised
[publication 46595420539](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539). Artifact **15461343310**,
expires **2026-12-08 07:12:25 UTC**. This build contains **all seven native tools**, including
M3 column assessment. The older aa389c4 download has six beam tools/Ollama but no columns;
923f57b also has no Ollama. Use the new link above.

**Extract All → keep `_internal` → double-click struct_ai.exe → Columns.** No CMD is needed.
Optional AI: install/start Ollama separately, then **Local assistant → Connection**. No runtime
or model weights are bundled; the normal forms need neither.

Publication repeated **all 964 tests** and actual native frozen solver/20-command/17-desktop/
nine-assistant gates, full source comparisons, captures and the **658-file** final inventory
before upload. Source CI also passed all 964 tests on Windows and Ubuntu. Assistant replies
were fixtures, not a live model. Automatic push/PR binary uploads remain disabled.

[Bundle instructions, exact hashes and retrieval limits](docs/WINDOWS_DRAFT_BUNDLE.md) ·
[Full verification/publication record](docs/evidence/columns/README.md).
API/CI hashes were retrieved; the ZIP/EXE was not independently downloaded/rehashed locally.
Unsigned/internal-use onedir test bundles are not installers or commercial releases. Do not
disable security protections. Clean-machine, physical-DPI, live-model and full-building gates
remain separate and open.

## What is implemented

| Area | Actual capability |
|---|---|
| M0 / M0b | Units, typed errors, provenance, immutable CheckResults, sole service boundary and independently checked two-node OpenSees diagnostic |
| M1 draft flexure | Rectangular, doubly reinforced and T/L section sizing/assessment; continuous areas, not selected bars |
| Scoped M2 | Restricted shear/torsion, supplied stirrups, straight Ld, base cover/minimum spacing, externally supplied deflection limits |
| Scoped M3 | Supplied short rectangular symmetric-cage assessment, same-Pu roots, biaxial/minimum-eccentricity/longitudinal checks, raw and explicitly conservative domain; no ties/member/frame approval |
| Native UI | Seven tools, nine pages with explicit unavailable gates, real workers, errors/cancel, returned results/reports, safe section-workspace I/O and themes |
| Local Ollama | Loopback-only metadata/model/consented-download controls, quote-backed reviewed proposals and current-result references; no method selection, engineering execution or approval |
| Packaging | Seven-tool **099ef0e** Windows onedir published after source/native frozen gates; no clean-machine acceptance is inherited and no installer is claimed |
| Still unavailable | Full M2/M3, ductile detailing, building loads/3D/seismic/envelopes, bars/BBS, independent building verification, DOCX/DXF/XLSX, full M12–M15 acceptance and installer |

[Flexure](docs/M1_BEAM_FLEXURE.md) · [Beam component checks](docs/M2_BEAM_CHECKS.md) ·
[Columns](docs/M3_COLUMNS.md) · [Remaining plan](docs/IMPLEMENTATION_PLAN.md).

## Verification and acceptance are different

The new source gate and failed/passing calculation payloads are retained in
[the column evidence](docs/evidence/columns/README.md). Public Internet Archive/NPTEL numerical
sources were examined, but no controlled current-code or scan-image verification is claimed.
All 22 new column records remain unverified, and the full inventory is **177 numeric + 4 null**.
The recorded column runs visibly report **UNVERIFIED CODE CONSTANTS USED: 38**.

The original nonconvex cases are preserved, not tuned away. The inner polygon is an intersection
of inward half-planes of sampled points; it is not proof that the exact locus is globally convex.
Every actual-Pu used capacity is bounded by the separately solved raw root. A plot cannot approve
another load case. A numerical gate is labelled as such, not presented as an IS-code provision.

Historical evidence remains separate: [assistant/818 tests](docs/evidence/assistant/README.md),
[desktop/628](docs/evidence/desktop/README.md), [M2](docs/evidence/m2/README.md),
[M1](docs/evidence/m1/README.md), [M0b](docs/evidence/m0b/windows-ci-2026-11-27/README.md).
The earlier user reported clean Windows/no Python/Qt/OpenSees/Ollama, five GUI checks and both
selftests passing. That is a user report without independently reviewed OS/reports/screenshots;
it does not automatically accept a later binary.

Offscreen logical captures are not native Windows physical-DPI/screen-reader acceptance or
proof of fit on a smaller monitor. The 1100×700 logical minimum exceeds a 1366×768 physical
workspace at 125%/150%; that trade-off remains open. Native cold-start/idle-RAM, 4 GB hardware,
live Ollama/30-prompt, installer/signing and complete-building verification remain unfinished.

## Development and testing

Proposed Windows target: **Windows 11 x64, CPython 3.12.10 x64**, not certification.
Supported Python **≥3.11,<3.13**; the Windows OpenSees wheel requires CPython 3.12 x64.
Exact pins: `requirements.lock` (OpenSeesPy/native 3.7.1.2, PySide6 Essentials/Shiboken 6.8.3,
Pydantic 2.11.7, PyInstaller 6.14.2). No PyQt, QtWebEngine, Torch, AI runtime or weights.

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock
.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.venv\Scripts\python.exe -m struct_ai
```

Developer gates (ordinary packaged-app use needs no commands):

```bat
set QT_QPA_PLATFORM=offscreen
set PYTEST_QT_API=pyside6
set PYTHONUTF8=1
.venv\Scripts\python.exe tools\check.py
.venv\Scripts\python.exe tools\list_unverified.py
.venv\Scripts\python.exe tools\smoke_sections.py --output .artifacts\new-section-evidence
.venv\Scripts\python.exe tools\smoke_desktop.py --output .artifacts\new-desktop-evidence
.venv\Scripts\python.exe tools\smoke_assistant.py --output .artifacts\new-assistant-evidence
```

Use new evidence directories; existing evidence is refused. The Windows smoke wrapper removes
external Python/plugin/library overrides and exercises the native `windows` Qt plugin. Clear
`QT_QPA_PLATFORM` before normal Windows source use. Linux development needs compatible
GL/EGL/xkbcommon/D-Bus/BLAS/LAPACK prerequisites. No new Linux frozen bundle is claimed.
See `.github/workflows/build.yml`; the legacy local batch script is not equivalent evidence.

## Architecture and engineering integrity

```text
Native forms / CLI / explicitly reviewed local assistant
  → services/engine_service.py (only engine boundary)
  → strict validated inputs → deterministic calculation + checks
  → unchanged result / CheckResults / actual-use provenance / SHA-256
  → UI tables, curves, trace, JSON and integrity-bound historical section workspace
```

The QThread supervisor owns real spawned-process cleanup. Cancel suppresses late delivery;
edits invalidate results. Tables use QAbstractTableModel/proxies, not per-cell widgets.
Section documents are **not BuildingInput**. `design_building()`, building project I/O and
slab/footing/staircase stubs refuse with `NotImplementedError`. No site/soil/load values,
regularity classification, automatic resizing or load combinations are silently inferred.

Every check preserves `name, ok, clause, demand, capacity, ratio, units`. Minimum checks use
required/provided. Numerical ratios are error/error-budget diagnostics, not member utilisations.
Analysis uses kN/m; sections use N/mm; production conversions live only in `units.py`.
All code records retain clause/edition/units and unverified metadata. Required missing values,
fire/max-crack/deflection-chart routes and current-amendment compliance fail closed. Canonical
results omit timestamps/host paths; same-input/data/engine reproducibility is tested. No
unqualified cross-OS bit identity or perfect design is promised.

## Logs and licensing

Windows logs: `%APPDATA%\struct_ai\logs`; Linux: XDG state. Settings → Copy diagnostics reports
versions/log location. Review logs before sharing private project data.

Selected distribution intent is **internal use**. OpenSeesPy's bundled notice requires a separate
licence for commercial redistribution. PySide6 uses the LGPL alternative with replaceable
libraries; Inter retains its SIL OFL licence. [Notices](struct_ai/gui/resources/NOTICES.md).
No signed release, Inno Setup installer, commercial clearance or updater is provided.

**The complete structural-designer request remains open.** New engineering implementation and
independent tests are progress, not a substitute for remaining deterministic design and
acceptance gates. User project samples will supplement, not replace, that verification.
