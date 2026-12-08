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

**All gates passed for implementation `923f57b323ae6b0cbe7e49592d05a9672df92567`.**

| Observed run | Result | Persistent record |
|---|---|---|
| [Source CI 46407543178](https://github.com/jesdswr-creator/struct-ai/actions/runs/46407543178) | Windows **628 / 66.27 s**, Ubuntu **628 / 49.80 s**, Ruff/format/pip/audit/selftest PASS | `source-ci-923f57b.json` |
| [Windows push build 46407542884](https://github.com/jesdswr-creator/struct-ai/actions/runs/46407542884) | **628 / 97.48 s**, actual onedir, native diagnostics, 15 section paths, 14 desktop paths/51-file comparisons, screenshots/inventory PASS; binary upload deliberately skipped on push | `windows-build-923f57b.json` |
| [Authorised publication 46408318263](https://github.com/jesdswr-creator/struct-ai/actions/runs/46408318263) | **628 / 93.11 s**, all build/native/source-file/screenshot/inventory gates repeated; binary and evidence uploads SUCCESS | `publication-923f57b.json` |

The native plugin is **`windows`**, CPython **3.12.10**, build host **Windows Server 2025**.
The final distribution inventory contains **558 files** before its self-excluded manifest.
All 14 desktop paths and 51 exported files were required by the actual runner code;
a nonzero result/file comparison would have stopped publication. Source/frozen equality
is on the same build host, not an assumed cross-platform identity.

### Published artifact

**[Download native desktop](https://github.com/jesdswr-creator/struct-ai/actions/runs/46408318263/artifacts/15374091840)**

- ID **15374091840**, `struct-ai-windows-x64-native-desktop`, **55,660,026 bytes**.
- Expires **2026-12-07 11:23:31 UTC**; seven-day portable test artifact, not an installer.
- GitHub ZIP SHA-256: `7ffcef7124110adb588108d7468c641702723f36046a529f1dfc99bfdf6d25d8`.
- Actual publication-run EXE SHA-256: `5fa58a71a41ca09b7486df0c244f2e31a51c48d2fa30212dc12d6355f4f3671e`.
- The earlier runtime-smoke inventory digest is
  `9b48cda6b0d7b06c25e19ef706f1759f3652691d21203b6d0a6b4aad0b838164`;
  it is **not** the final distribution manifest or ZIP digest.
- Publication evidence artifact **15372868389**, `windows-draft-evidence`,
  **10,102,552 bytes**, expires **2026-12-07 11:23:37 UTC**.
  Its ZIP digest is `a52d69ebc032420fb194a235154849b1f1888f7e99fb09536a0356787f5638ac`.

### Evidence/retrieval limits

The JSON records preserve observed run/job/step conclusions, bounded API annotation
tails and artifact metadata. Full logs and detailed source/frozen files reside in the
Actions evidence archive and copied bundle `ci-evidence` directory; the annotations are
not presented as complete log bodies.

The attempted download of push evidence artifact **15372312881** returned EOF from the
artifact download endpoint. Accordingly the Windows capture bodies were **not** retrieved
or visually reviewed locally; only Linux offscreen images were inspected here. The
published ZIP/EXE was **not** independently downloaded/rehashed in the sandbox. Its distinct
ZIP and EXE hashes above come from GitHub metadata and actual frozen-run output, respectively.

Bundled docs retain the pre-publication source snapshot; this post-build record reports
the completed upload and identifies the exact implementation. Later docs-only commits
must not be represented as rebuilding that already-published executable.

New-bundle clean-machine testing, Windows DPI/accessibility/performance, engineering
source review, installation/signing and the rest of the full-designer request remain open.
All 159 code records are still unverified. Do not treat any smoke PASS as design approval.
