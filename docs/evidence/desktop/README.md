# Native desktop verification evidence

## Scope

This increment responds to the requirement for native UI access rather than CMD-only
section calculations. It is **not** a complete building designer, full M2/M13–M15
acceptance or controlled/current-code verification. No engineering kernel or code-data
record changed. All 159 records remain unverified; consumed-record warnings remain visible.

## Local source gate

- **628 tests passed in 63.64 seconds, zero skipped** on Linux / CPython 3.11.2,
  pinned PySide6 Essentials/Qt 6.8.3, OpenSeesPy/Linux 3.7.1.2.
- Ruff and formatting: **112 files**, pass. `pip check` and `git diff --check`: pass.
- 33 desktop pytest-qt cases include every SAMPLE, exact full-service/trace equality,
  failure/error/cancel, genuine Qt file choosers (not mocked returns), unsaved-change/
  active-close dialogs, imported acknowledgement reset, error focus, stale-state/
  export guards, unknown saved choices, themes/navigation and actual Analysis diagnostic.
- Eleven desktop-packaging integration cases include actual subprocess desktop execution
  and rejection of altered input/result/report/workspace/path/case-count/capability evidence.
- The complete pre-existing solver, numerical/property, provenance, diagnostic/worker,
  CLI and persistence regression suites are retained. No numerical oracle was adjusted.
- `source-desktop.json` records a separate actual fourteen-case source run; its companion
  `source-desktop-summary.json` hashes **51 actual exported files**, plus report and PNG.
  Source evidence is not a claim of frozen execution.
- `source-performance.json` measures an initial Linux/offscreen window, not Windows,
  steady-state memory, a cold frozen launch or 4 GB target hardware. No LLM was loaded.

Local command (environment-specific native prerequisites are excluded from Git):

```sh
LD_LIBRARY_PATH="$PWD/.cache/linux-dev/lib:$PWD/.venv/lib/python3.11/site-packages/openseespylinux/lib" \
QT_QPA_PLATFORM=offscreen PYTEST_QT_API=pyside6 .venv/bin/python tools/check.py
```

The restricted sandbox uses locally restored GL/EGL/xkbcommon/D-Bus prerequisites;
this is not a reproduction of the older M0b shared-runtime build. No new Linux frozen
bundle was built: the current source interpreter lacks the required shared `libpython`.

## Captures and failures repaired

[76 actual captures and review notes](../../screenshots/desktop/README.md). All nine pages
have both-theme 1366×768/1920×1080 captures; the 1100×700 logical minimum is captured
at 125% and 150%. Native Windows physical fit/screen-reader acceptance remains open.

Actual interaction defects repaired: stretched failed-only checkbox hit area, focus
restoration after worker cleanup/error-dialog closure, and selecting the checks tab for
a tool that returns no extra quantities. A clipped capacity header and narrow units
column were widened. The smoke harness's first quantity-count assumption and dirty-close
teardown were corrected; the tool's exact empty quantity tuple is now verified. No fake
quantities, passing numerical tolerances or substituted results were introduced.

## Windows source/frozen/publication

**Pending at this local checkpoint.** The updated workflow must run the actual native
Windows EXE through the fourteen desktop paths and compare all 51 source/frozen files,
in addition to the existing solver and fifteen section-command gates, before upload.
A future run/artifact record will identify the exact built commit and observed outcomes.
Do not use the historical M2 artifact as evidence of this new UI.

New-bundle clean-machine testing, Windows DPI/accessibility/performance, engineering
source review, installation/signing and the rest of the full-designer request remain open.
