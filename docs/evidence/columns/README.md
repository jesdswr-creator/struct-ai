# M3 column evidence — native gates green; column-enabled draft EXE published

This record covers the new supplied short-column section tool. It is **not** whole-building,
complete member/detailing, current-code, live-model or clean-Windows acceptance.

Engineering implementation: **`923d6a9095d2de889ab3981fb3aead248cf5252c`**.
[Machine-readable local checkpoint](local-checkpoint.json). The accompanying documentation/
workflow commit does not alter the calculation kernels. Native build-run identities are
recorded separately when those runs complete.

## Executed local gates

| Gate | Actual observation |
|---|---|
| Restored pre-M3 baseline | 818 tests / 149.37 s; actual Qt/OpenSees dependencies |
| Final full repository gate | **964 passed / 194.21 s, zero skips**; Ruff and 139-file format PASS |
| Dependency / patch checks | `pip check`: no broken requirements; `git diff --check`: PASS |
| Separate source solver selftest | PASS; actual OpenSees diagnostic, not a building model |
| Separate source section commands | **20 paths PASS**: ten passing examples, four failed assessments, six refusal/file paths |
| Separate source desktop | **17 paths PASS / 61 files validated**, seven tools, eleven opt-in samples, raw-column failure and slender refusal, shear failure, missing data, cancel and historical reopen/rerun |
| Separate source assistant | **9 actual GUI/HTTP/process paths PASS / 8 semantic files**, including retained column numerical failures; prescribed protocol fixture, not a live model |
| Column captures | **72 real Qt captures** with source/image/result hashes, both themes and normal/125%/150% logical scaling |
| Actual native Windows/frozen build | **ad347ae PASS**; separate executed CI evidence below, not inferred from local tests |

- [Complete final local quality log](local-quality.txt)
- [Supplemental post-publication documentation check](post-publication-docs-check.txt):
  **140 column/section-packaging cases / 24.13 s**, Ruff/139-file format and pip PASS.
  Publication metadata and all 189 recorded source-file hashes were rechecked unchanged;
  the full published-source 964-test gates above are not replaced by this smaller check.
- [Installed entry-point regression gate](installed-entrypoint-tests.txt): 12 packaging tests /
  7.66 s, including actual `struct-ai-column` pass/fail/refusal execution from an unrelated
  working directory, exact service/report comparison and refused overwrites. These three new
  cases are also included in the final 964-test gate.
- [Actual solver selftest](source-selftest.json)
- [20-command summary](source-sections-summary.json)
- [17-flow desktop summary and file hashes](source-desktop-summary.json)
- [9-flow assistant summary](source-assistant-summary.json)
- [Exact source/test/build/data file hashes](source-file-hashes.json)
- [Capture manifests and visual-review scope](../../screenshots/columns/README.md)

The final local hash map includes **189 files**, map SHA-256
`c0a6c2eb7e663674147e8a23001e8ac59b5183d354ad9c4c14658bef6ffd7e1c`.
Documentation is excluded; source, tests, build inputs, resources and explicit examples are
included. Hashes prove local byte identity, not engineering correctness or cross-OS line endings.
The preceding [963-test log](local-quality-963-checkpoint.txt) and
[its hash map](source-file-hashes-963-checkpoint.json) predate the independent-reference
key-order regression below. The earlier [960-test log](local-quality-960-checkpoint.txt) and
[its narrower 161-file hash map](source-file-hashes-960-checkpoint.json) are retained separately.
Full standalone raw smoke files are in the ignored local `.artifacts/recovery/column-*-source`
folders; the selected current/failed column payloads below are retained here.

## Actual GitHub/Windows gates

Tested build revision **`ad347ae9a9b85054cea681cae7d3d4265cbeb151`** (engineering
implementation 923d6a9 plus the recorded documentation/capture workflow).

| Executed gate | Observed outcome | Retained API/CI record |
|---|---|---|
| [Source CI 46593682059](https://github.com/jesdswr-creator/struct-ai/actions/runs/46593682059) | Windows **964 / 150.23 s**, Ubuntu **964 / 140.70 s**, Ruff/139-file format, pip/audit/real solver/source assistant PASS | [source-ci-ad347ae.json](source-ci-ad347ae.json) |
| [Windows build 46593681910](https://github.com/jesdswr-creator/struct-ai/actions/runs/46593681910) | **964 / 265.96 s**, actual onedir/native frozen solver, 20 section/17 desktop/nine assistant paths, full source comparisons, captures and 658-file final inventory PASS | [windows-build-ad347ae.json](windows-build-ad347ae.json) |

The frozen diagnostic reports native **`windows` Qt**, Windows Server 2025 and Python 3.12.10,
with five independent checks and source equality. Desktop comparison validates **61 complete
files** and assistant comparison validates **eight semantic files**, under the actual
verifiers. These remain protocol-fixture, not live-model, evidence. All three Windows-source
column capture steps saved 24 actual images each (**72**); physical-DPI acceptance is false.

The push build intentionally **skipped binary upload**. Its compiled EXE SHA-256, reported
by the actual frozen tests, is `f69fe0766fb4bb47246553a02f384df0d651b9c4e5b018be0585ddfca211efca`.
Do not substitute this for an EXE or ZIP digest from a later publication build.

Evidence artifact **15459619708**, [windows-draft-evidence](https://github.com/jesdswr-creator/struct-ai/actions/runs/46593681910/artifacts/15459619708):
**31,570,868 bytes**, API expiry **2026-12-08 06:59:29 UTC**, API ZIP digest
`82f51b9500d51f0dcc50253fca963ca440916dcf65ce5a2974d05c6235d63186`.
This is an evidence archive, **not an EXE download**.

API run/job/annotation/artifact bodies were retrieved. The annotations contain log tails,
not full raw logs. An attempt to download source-Windows artifact **15460078870** returned
EOF after its redirect. No native image archive or native EXE/ZIP was independently retrieved
and rehashed here; [sanitised retrieval limits](artifact-retrieval-limits.json). Signed temporary
download URLs are not retained. The independently inspected gallery is Linux/offscreen.

## Published column-enabled bundle — distinct from the preliminary push build

**[Download the seven-tool Windows EXE + runtime](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539/artifacts/15461343310)**.
Source **`099ef0ec07bf338435b6e25381a3c91df0df6eff`**; all code/test/build inputs in the recorded local map are unchanged
from the verified engineering increment. This revision updates documentation/CI records.

| Actual gate for 099ef0e | Result | Retained record |
|---|---|---|
| [Source CI 46595422540](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595422540) | Windows **964 / 242.13 s**, Ubuntu **964 / 141.21 s**, Ruff/pip/audit/solver/assistant PASS | [source-ci-099ef0e.json](source-ci-099ef0e.json) |
| [Push build 46595422565](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595422565) | **964 / 205.16 s**, all actual native frozen/source comparisons/captures/658-file inventory PASS; binary upload deliberately skipped | [windows-build-099ef0e.json](windows-build-099ef0e.json) |
| [Explicit publication 46595420539](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539) | **964 / 260.32 s**, all gates repeated, both binary and evidence uploads SUCCESS | [publication-099ef0e.json](publication-099ef0e.json) |

[Machine-readable publication summary](publication-summary-099ef0e.json).
The same real 20-command, 17-desktop/61-file, nine-assistant/eight-semantic-file and 72-column-
capture gates passed the publication runner. Protocol fixtures remain **not live model tests**.
The final distribution has **658 files excluding its own manifest**; the earlier diagnostic
inventory is taken before copying CI evidence and is not the final bundle count.

| Object | Observed identity |
|---|---|
| Binary ZIP | Artifact **15461343310**, **56,750,287 bytes**, expiry **2026-12-08 07:12:25 UTC** |
| Binary ZIP SHA-256 — artifact API | `b82d1988a366ec4f717cc1166d4bb01de35aaf5462e433425f15a200d2a43de4` |
| EXE SHA-256 — actual publication frozen run | `2a334f7fac3dcf6774b938f95a8beb27e69a23c52eb5e2393ab03af46a54e86a` |
| [Evidence ZIP](https://github.com/jesdswr-creator/struct-ai/actions/runs/46595420539/artifacts/15461278634) | Artifact **15461278634**, **31,573,582 bytes**, expiry **2026-12-08 07:12:32 UTC** |
| Evidence ZIP SHA-256 — artifact API | `5f8c688eaf295f9e0dd1cafb68370a6d9a3f9f09933f65a5579fe70d31e83a18` |

EXE, final manifest and artifact ZIP are different objects. Even same-source builds have
separate EXE hashes; do not substitute the preliminary ad347ae or 099ef0e push-build digest for
this publication's EXE. No artifact bytes/native PNG bodies were independently retrieved and
rehashed here; the retrieval limits above remain explicit. Bundled docs predate the completed
upload; this post-publication record does not change the executable. No earlier run was redispatched.

## Numerical/source evidence

- [Full 181-record audit](code-audit.json): **177 numeric + 4 missing, all unverified**; 22 new
  column records. Data digest `182f5cd70facd992e854d33db6ce1e52b40df932230299d9bb895c886175d3f2`.
- [24 independent hand-point comparisons](hand-point-comparison.json): two axes, two steel
  grades, six strain/neutral-axis states. Maximum absolute observed differences:
  **9.313225746154785e−10 N**, **1.7974525690078735e−7 N·mm**.
- 128 dedicated column tests include separate dense quadrature, Illinois root inversion,
  independent polygon clipping, fixed missed-turn regressions and different cages/materials.
  GUI/form/service/file/assistant tests add cross-boundary coverage.
- [Adopted numerical basis, rejected shortcuts and equations](../../research/M3_DRAFT_DESIGN_BASIS.md).
  Internet Archive OCR and institutional teaching sources are not controlled/current-code review.

| Retained run | Actual outcome | Result SHA-256 |
|---|---|---|
| [Explicit conservative SAMPLE](sample-run.json), [trace](sample-trace.md) | 15 selected subchecks pass; raw nonconvexity warnings retained | `23fb3f61c8c2087697adc6d99dc0fe1ba4a22a5a79535e6d405df903c2a8cca2` |
| [Original twelve-bar counterexample](nonconvex-run.json), [trace](nonconvex-trace.md) | REVISE_SECTION, raw X/Y numerical gates fail | `f60126503fb6a201b7a0adbb64fd0eb99b51fe6b8377f4ab841d77379968fe3c` |
| [Missed ten-bar coarse-grid turn](missed-coarse-turn-run.json), [trace](missed-coarse-turn-trace.md) | REVISE_SECTION, no material/geometry change to hide it | `fe5228f830478462b96b2556412f31a2db1e86c3abde11160efcbed34b890fe2` |

Each run reports **UNVERIFIED CODE CONSTANTS USED: 38**. The raw model is not made convex by
renaming a diagnostic. Direct mode fails detected nonconvexity. The separately selected inner
convex-domain route is an extra software restriction, not a code factor; its actual-Pu used
capacity cannot exceed the raw axial-root capacity. A displayed polygon does not approve
another load case or prove universal convexity of the exact locus.

## Failures actually found and fixed

Intermediate failures were not reported as green:

1. The initial full run had **916 passed, one failed and eleven errors**. Reparenting the shared
   Qt panel hid it, and the desktop smoke incorrectly applied the flexure quantity assertion to
   columns. Both paths were corrected and rerun, including the packaging tests without a
   deselecting `-k` filter.
2. Independent 1,600-point hand sweeps exposed narrow nonconvex turns missed by the display
   grid. Verification is now denser/transition-aware, with a signed-sine diagnostic and fixed
   regression fixtures. Raw capacities/hand expectations were not increased to make tests pass.
3. Visual review found a clipped method label, a squeezed coordinate table and light text on a
   white dark-theme plot. These were corrected; two pixel-based GUI tests now verify the actual
   painted theme, not just stylesheet tokens. The bad captures are not in the final gallery.
4. Final independent-helper review found that its perimeter walk unpacked geometry dictionary
   values by insertion order. The production model already used explicit named fields. A new
   sorted-JSON regression [first failed](oracle-order-regression-before.json); the helper now
   reads width/depth by name, and [all 128 column tests passed](oracle-order-regression-after.txt)
   before the full 964-test gate. All 24 archived hand-point expectations were recomputed and
   remained exactly unchanged. This fixes the reference's transport assumption, not production
   capacities or a numerical acceptance tolerance.

Source tests ran under Linux/CPython 3.11.2, Qt/PySide6 6.8.3 with the offscreen plugin and the
pinned native OpenSees wheel. Sandbox prerequisite libraries were installed locally; this is not
a Linux frozen-distribution or physical desktop acceptance claim.

## Publication and remaining work

The **older published aa389c4** bundle (run **46432249930**) predates M3 and contains no
column implementation. It is not republished by this evidence record. The actual **ad347ae**
Windows build passes the new CLI/UI, complete source/frozen comparisons and captures as
recorded above. Binary publication is a separate explicit manual gate; passing push/PR
checks do not publish it. The new **099ef0e** bundle was separately published in successful
manual run **46595420539**, as recorded above; the older download is not relabelled as columns.

M2 gaps, full raw-locus M3 acceptance, ductile detailing, building loads/3D/seismic/envelopes,
bars/BBS and construction exports remain open. The earlier user-reported clean diagnostic
acceptance is preserved and does not automatically accept a later binary. Native physical DPI,
accessibility, target-memory/startup, live Ollama/30-prompt, installer/signing and controlled-code
review remain separate gates.
