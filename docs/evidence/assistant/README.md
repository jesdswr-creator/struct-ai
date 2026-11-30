# Local-assistant verification — distinguish protocol, model and engineering

This increment implements optional **Ollama section assistance** and native UI controls.
Jan, BuildingInput assistance and whole-building engineering are not implemented. All
159 code records remain unverified; no engineering numerical oracle or kernel was changed.

## Source evidence

The source suite exercises the actual adapter, validators, spawned processes and Qt widgets,
not a replacement calculation. The local HTTP server is deliberately labelled **PROTOCOL
FIXTURE, NOT A LIVE MODEL**. Passing it establishes tested protocol/UI behaviour only.

- Backend baseline: 628 tests; bounded-adapter checkpoint: 757 tests. Native UI checkpoint:
  794 tests. Final self-review adds explicit CLI evidence guards and abnormal cleanup tests;
  see `source-review.json` for the final measured gate and code/data hashes.
- Eight actual source smoke workflows: offline startup, metadata-only connection, unchecked
  proposal, explicit application without auto-run, deterministic rerun, grounded failed-result
  guide, invented-value refusal and real blocked-HTTP cancellation/release.
- `source-protocol/` retains the actual SAMPLE-only request/reply packets, before/after fields,
  calculation results, rendered guide, refusal, HTTP observations, report, summary and screenshot.
  It contains no user project or genuine model weights/replies. The summary hashes six complete
  semantic files. The verifier revalidates packets/quotes/context/results and rejects tampering.
- The separate desktop smoke still exercises fourteen source workflows and 51 semantic files.
- [32 real assistant captures and self-review](../../screenshots/assistant/README.md), plus
  [76 refreshed desktop captures](../../screenshots/desktop/README.md). These are offscreen,
  not native physical-DPI acceptance.

## Additional self-review corrections

1. Response-owned sockets close on HTTP/JSON refusals; force evidence cannot borrow a moment unit.
2. Documented initial model-download progress may omit `completed`; unknown is not invented zero.
3. Selected review rows start unchecked; changing selection resets the human acknowledgement.
4. Narrow-drawer label wrapping and combo text height were repaired after actual image inspection.
   Complete digests remain in tooltips; clear/refresh removes stale metadata. Clipboard copy is explicit.
5. Escape cancels assistant work as well as section jobs. Timeout and genuinely killed HTTP children
   trigger release even when their Python `finally` did not run. Cleanup itself uses an isolated
   process with a three-second wall-clock budget plus bounded process reaping; byte-dripping HTTP
   headers cannot retain the supervisor indefinitely. Other Ollama clients remain outside app control.
6. An active-close cleanup error is presented synchronously rather than lost behind queued Qt
   signals. A subsequent refresh works; a closed old worker cannot overwrite the new request state.
7. UI selftest flags require a new empty evidence directory before any UI/network/log work.
   A rejected run cannot overwrite an existing report. The assistant harness refuses non-fixture
   metadata before generation and cannot be presented as live-model acceptance.

The first Escape regression needed the real offscreen window activated for the window-level
shortcut. A later shutdown-error regression exposed a genuine queued-old-error retry race;
it was repaired, not weakened. Intermediate lint failures were not counted as successful gates.

## Reproduce source protocol evidence

Use the pinned environment with native Qt dependencies; ordinary users do not need commands:

```sh
QT_QPA_PLATFORM=offscreen PYTEST_QT_API=pyside6 python tools/check.py
python tools/smoke_assistant.py --output .artifacts/new-assistant-protocol
```

The runner removes external Python/plugin overrides, runs from outside the checkout and
isolates preferences. Source Linux runs may explicitly provide their installed native-library
path. Frozen execution never inherits developer library overrides. Evidence paths must be new.

## Windows build / publication

The updated workflow requires actual Windows source and **frozen** assistant execution and
six-file semantic equality, in addition to the existing native solver, 15 section-command,
14 desktop-path and 51-file comparison gates. It includes the no-CMD assistant guide and
both source/frozen protocol evidence in the final distribution inventory.

**Updated Windows gates/publication are pending at this source checkpoint.** Exact run/source/
artifact identities will be added after they succeed. The earlier `923f57b` desktop artifact
contains no Ollama integration and must not be presented as the new assistant-enabled EXE.
Binary publication remains an explicit manual gate; automated push runs only build/test.

## Unmet acceptance — not hidden behind a green fixture

No genuine Ollama runtime/model was run here. An official release download probe returned a
redirect followed by curl exit 35; runtime and model weights were not obtained. The sandbox's
outbound host policy does not permit the Ollama model registry. No workaround/fixture is
claimed as model inference. The tagged API documentation is a protocol basis, not live execution.

Still open: real 30-prompt independent review, model/tag/accuracy compatibility, 4 GB RAM/VRAM
performance, clean Windows without developer prerequisites, physical-DPI/accessibility,
installer/signing, controlled-code review and full-building engineering milestones. Windows
Server CI with Python installed does not establish clean Windows 11 acceptance. The earlier
user-reported diagnostic-only clean-machine result does not accept a later binary automatically.

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
