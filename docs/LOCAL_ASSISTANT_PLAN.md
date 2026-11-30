# Local assistant increment — plan and acceptance boundaries

This increment responds to the request to self-review the desktop and integrate Ollama or Jan.
Ollama is selected; Jan is not implemented. This is **section-assistant integration**, not completion
of M3–M15, BuildingInput, building design, or M12's live-model acceptance gate.

## Plan before implementation

1. Audit the restored repository byte-for-byte against the last delivered source. Restore only
   Git metadata when identical. Recreate the exact pinned test environment and run baseline tests.
2. Add a lazy, service-only Ollama HTTP adapter using the Python standard library. Permit only
   explicit loopback endpoints; bypass environment proxies, reject redirects/cloud models and
   bound request/reply sizes, timeouts and model resources. No weights or runtime are bundled.
3. Add schema-constrained, **untrusted** proposals for the six implemented section forms. Every
   proposed value needs an exact quote from the user's request and explicit matching units for
   numeric values. No conversions, calculated values, code constants, acknowledgements or silent
   defaults. Show a before/after review; applying selected fields is a separate user action and
   never starts calculation. Incomplete/relationally invalid drafts still need deterministic Run.
4. Explain current results by allowing the model to select existing result references only.
   The service, not model prose, renders exact returned checks, quantities, status, clauses,
   unverified warnings and hash. Do not allow invented numbers or approval text. Historical or
   changed results cannot be explained as current. Keep engineering reports separate from AI.
5. Replace the disabled assistant notice with native connection/model controls, setup/help,
   bounded prompt input, cancellation, proposal review and grounded result references. Persist
   only endpoint/model preferences; do not log/save prompts or conversations automatically.
   All forms remain functional without a server. Pause assistant requests during calculations.
6. Self-review actual light/dark and scaled Qt screenshots. Exercise loopback protocol, strict
   schema, injection/oversize/stale-reply/refusal/cancellation tests and real process/UI flows.
   A protocol fixture is **not** a live LLM. Attempt live-server validation where runtime/weights
   are available; report unavailable live evidence honestly, never mark it as passed.
7. Run complete pytest/Ruff/pip/source smoke and Windows Actions/frozen gates before publishing
   an updated portable test bundle. Update docs, limitations and milestone evidence.

## Assumptions / decisions

- Start offline; connecting is explicit. UI default endpoint is visibly `http://127.0.0.1:11434`.
- Intended model: Qwen2.5 1.5B Instruct Q4_K_M; 3B is optional only within resource bounds.
  Hardware target remains unverified until a real 4 GB machine is measured.
- Installing Ollama is separate from installing struct_ai. Model download, if offered, requires
  explicit UI confirmation and uses Ollama's download endpoint, never an assistant instruction.
- Generation requests use `keep_alive: 0`; cancellation closes the connection and attempts
  release. External Ollama processes/sessions cannot be fully controlled by this app.
- No changes to engineering kernels or the 159 unverified code records are authorised by this
  integration. No claim of code verification, full building completion or design certification.
- This environment permits outbound GitHub/PyPI/npm hosts only, not the Ollama model registry.
  Do not disguise a fixture as live-model evidence or bypass that network restriction.

## Planned files

- `services/{assistant_models,ollama_client,section_assistant,assistant_jobs}.py`: bounded
  contracts, local HTTP, provenance/review/explanation, isolated cancellation.
- `services/engine_service.py`: the sole public entry point, with lazy imports.
- `gui/{widgets/assistant_panel,models/assistant_tables,workers/assistant_worker}.py` and
  `gui/desktop_window.py`: native optional assistant and lifecycle integration.
- `tests/{unit,integration,gui}/test_*assistant*.py`, protocol fixture and source/frozen
  assistant smoke: test the real adapter/service/process/widget boundaries.
- `docs/LOCAL_ASSISTANT_USER_GUIDE.md`, screenshots/evidence, README/limitations/report and
  packaging inventory/workflow: scoped, reproducible handoff.

## Gates retained

Full-building engineering, controlled-code verification, independent 30-prompt live-model
review, native clean-Windows/DPI testing, model/RAM measurements and installer/signing remain
separate gates. Passing tests of this integration does not waive any of them.
