# PDF intake — implementation review and evidence boundary

This increment implements UI-first document/facts intake only. It does not implement or
validate a whole-building design. All 267 current code records remain unverified and the existing
`design_building()` refusal remains in force. This is a software self-review, **not an
independent licensed-engineer review**.

## What was exercised

- Synthetic vector and image-only PDFs; encrypted PDFs (including empty-password encryption),
  malformed/oversized documents, nonregular files, page limits, image/text bounds and integrity
  checks. The two-page vector PDF has SHA-256
  `e907e535006e808ef36c88ae0bfaa3ff33f66d4fd5c5d5d00ea26acacfce7b8c`;
  the rendered first-page packet hash is
  `910876a6dc9cbdb63175074597022f3d0f918213248157d3fc1defe70cdf228c`. A separate
  `pypdf==5.9.0` parser independently agreed with PDFium on both page counts and the two
  known labels per page; this is a synthetic text check, not drawing or design validation.
  pypdf was installed only in an excluded test directory, not bundled with the app.
- No engineering kernel or code-catalogue files changed relative to `f674d5c`. The current
  257-record unverified catalogue digest remains
  `9001a92a524dec780312f22560185a5295aae7b20f20f4bb2e2e3aa55c47e604`. A fresh EQ26
  replay produced 228 results and two refusals; all 230 records matched the historical
  non-provenance fields, as did all other historical top-level fields. That check does not
  establish current-code compliance or whole-building design.
- Real spawned workers and Qt widgets with an explicitly prescribed loopback HTTP protocol
  fixture. Checks cover strict consent at all entry points, local-only/capability/digest checks,
  schema/refusal and adversarial replies, cleanup failures, cancellation and late-result
  suppression, no automatic fact application, new-file-only save, hash-bound reattachment,
  replacement confirmation, unsaved-close behavior and task mutual exclusion. The fixture is
  **not** an Ollama runtime or model inference.
- The complete final local source gate passed **1,871 tests in 597.87 s, with no skips**,
  followed by Ruff and formatting checks (195 files). Dependency consistency and diff checks
  passed separately. A targeted PDF/intake/GUI/protocol/workflow set also passed 59 tests.
  [Complete source log](source-quality.txt) · [Local comparison summary](local-summary.json).
- Actual source and supplementary Linux frozen executable passed eight synthetic PDF UI/process
  flows, including the default-No and explicitly approved candidate-download dialog against the
  local fixture, with complete page/intake and observation comparison. Fixture traffic verifies
  exactly one pull and one later chat; no weights were downloaded. The frozen smoke also checks
  bundled PDFium/pypdfium2 and Pillow licence notices. The same local frozen build passed the
  five-check solver diagnostic, 45 section commands, 47 desktop flows with 161 exported-file
  comparisons, and 14 assistant fixture flows with 15 semantic-file comparisons. These are
  software regression checks, not engineering accuracy, live-model or Windows acceptance.
- The Linux frozen executable SHA-256 was
  `ae076664825d6a92277867d7d2d4ae1cba337f6cac2c33ce677583e099fb47f0`; its runtime inventory
  SHA-256 was `038d128b355b068cb3b92a426598af3563614389d329b5b44ccf87fe55e8d091`.
  To run PyInstaller in the minimal sandbox, a matching locally compiled shared CPython 3.11.2
  and temporary third-party Qt/OpenGL libraries were used. Frozen smoke removed developer
  paths and ran from an unrelated directory. Missing native X11 libraries and offscreen Qt
  limit this evidence; it is not a Windows EXE or physical-DPI test. The local build and caches
  are not committed.
- [Two source/offscreen screenshots](../../screenshots/pdf-intake/README.md) show the real UI
  and synthetic PDF at 1366 × 768 / scale 1. This is not an accessibility or target-machine
  certification.

## Windows CI and draft bundle

[Windows run 47759598491](https://github.com/jesdswr-creator/struct-ai/actions/runs/47759598491)
on source `9f177134934b30fe689ae3f02ee85ec9e2a625f6` passed **1,871 tests in 659.03 s**,
Ruff/format, dependency and EQ26 checks. The actual Windows source and frozen executable
passed all eight synthetic PDF/fixture flows, with same-host page, draft and observation
comparison and bundled PDF dependency notices. The frozen diagnostic, 45 section, 47 desktop
and 14 assistant fixture flows also passed; the GUI smokes used the `windows` Qt platform.
See the [captured CI/API summary](windows-ci-9f17713.json).

The one [unsigned draft EXE/runtime artifact](https://github.com/jesdswr-creator/struct-ai/actions/runs/47759598491/artifacts/16034303103)
is 65,820,693 bytes and retained for seven days by the workflow. GitHub reports ZIP SHA-256
`0fd2852c81f6dca580c9cfafdfe5d5ac01f33ae35be5a5718116fdc6f1903480`; the CI reports EXE
SHA-256 `b6f608caebbf834a63a5500a577d828fedb69deeb9a0489493f81ffc05ca39c5` and 390 bundle
files excluding the manifest. These are GitHub API/CI observations: the artifact was not
independently downloaded and rehashed here. Extract the entire bundle, read `README-DRAFT.md`
and keep `_internal` beside `struct_ai.exe`. This is a Windows build-runner check, not a fresh
no-Python machine, physical-DPI, live-model, actual drawing or engineering acceptance.

## Self-review findings and corrections

1. A dark-theme PDF page-number control painted light text on a light background. It now uses
   theme-aware spinbox/arrow styling; both themes have painted-pixel regressions.
2. Separate diagnostic windows could start simultaneously, and an unsuccessful close of another
   worker/window could leave the intake in shutdown state. Task coordination now includes the
   diagnostic startup/cleanup interval and peer windows; failed main-window shutdown restores
   controls without discarding the intake. The active PDF task is visibly identified.
3. A failing progress callback during vision cleanup could prevent the release attempt. Release
   now runs despite a broken callback; a simultaneous primary/cleanup failure retains both error
   types. Observations are never published when release is unconfirmed.
4. A first attempted Linux freeze combined a system interpreter with a mismatched shared library
   and failed to import `_struct`. Rebuilding with a matching shared interpreter produced the
   independently exercised local frozen build above. An early full-suite attempt also lacked the
   system `libblas` search path; the temporary test environment was corrected. Neither attempt
   is a passed gate.
5. One later full-suite attempt, while other builds/smokes ran concurrently, showed a failure
   in an existing assistant GUI test and was stopped before its failure traceback was collected.
   The exact test passed alone, a separate 34-test assistant GUI run passed in full, and the
   subsequent complete 1,871-test source gate passed without competing builds/smokes. The
   cause of the stopped run's failure remains unknown; it is not counted as a passed gate.

No actual project drawing, live model/weights, new clean-Windows machine, professional
independent engineering review, current-code verification or building-design acceptance was
available here. A PDF's hash is not an authenticity signature; local parser/resource limits are
not a security sandbox, and a trusted Ollama server is essential. The previously published
`396cc5e` EXE predates this PDF feature and is not evidence for it.
