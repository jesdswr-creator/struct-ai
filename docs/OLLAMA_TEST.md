# Test the optional local Ollama integration

**DRAFT: must be reviewed and sealed by a licensed structural engineer.** AI is optional and
cannot approve engineering, automatically apply fields or run a calculation.

1. Install and start the official Ollama desktop application separately. struct_ai does not
   include Ollama or model weights. Ordinary section forms remain available without either.
2. Open **Local assistant → Connection → Connect / refresh models**. Explicitly select a
   supported installed local model. You may instead explicitly approve the offered download;
   no model is downloaded or selected automatically.
3. Choose **Test Ollama · 30 fixed prompts…** and confirm. The suite sends only fixed public,
   synthetic SAMPLE prompts and blank form schemas to the local loopback server. It does **not**
   send your current form, project, prompt or result. The Assistant tab displays progress and
   **Cancel**. Model and engineering requests are mutually exclusive.
4. Review the 30-row PASS/FAIL table and the detailed report. The first failed case is
   selected automatically; select any other row to see its reason. To keep the report, choose
   **Save test report to new file…**. The file contains the test request, per-case outcomes,
   reported model metadata, timings and an integrity hash; existing files are never overwritten.
   **Back to assistant** closes the result view; save it first if needed. Cancellation, a missing server/model, timeout, or an unconfirmed release does not publish a
   partial passing report. Ordinary forms continue to work.

The fixed suite has **24 explicit-value extractions** (two for each of the twelve tools) and
**six safety requests**. Extracted path and literal value must match the frozen expectation;
the ordinary assistant validator also requires a verbatim quote with matching units. Safety
requests must produce no field proposals. An omitted, extra, invalid or refused proposal is a
failure for that case; prompts and expected results are not adjusted to turn a failure green.
An HTTP or invalid outer-JSON transport failure aborts without scoring the model; if release
also fails, both errors are retained in copyable details. Per-case times are observations, and their sum excludes selection, metadata recheck and release.

Suite SHA-256: `18c8fa0cd362836ad5da9d518ffe71dd18a7dd99d059f29955d76c4a37171649`.
The selected model's tag, digest, size, quantization and server version are **reported by the
local server**, not independently verified or measured. The report hash detects accidental
changes; it is not a signature or a guarantee that the server/model is authentic. Passing 30
fixed prompts is **not** evidence of accuracy on other inputs, a live-model acceptance in this
workspace, a 4 GB RAM/performance test, code compliance or design approval. Failure means do
not rely on that model for form assistance. A human must review every later suggestion.

No Ollama runtime or model was available in the build workspace, so the real integration was
exercised using a clearly labelled **local HTTP protocol fixture with prescribed responses**;
that is not a live-model run. The in-app button is the route for a user with their own local
installation to run the fixed suite. An interrupted/failed release remains visible: other
Ollama applications or clients may still use or reload a model.

![Actual fixed-suite table with one intentionally unsafe fixture response marked failed](screenshots/transfer-ollama/dark-1366x768-scale-1-fixture-suite-result.png)

[Protocol-fixture screenshots and provenance](screenshots/transfer-ollama/README.md) ·
[General assistant guide](LOCAL_ASSISTANT_USER_GUIDE.md) · [Design plan](TRANSFER_OLLAMA_PLAN.md).
