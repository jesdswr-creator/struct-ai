# Local Ollama assistant — native UI guide

**Optional, review-only assistance for twelve implemented component/pad/transfer tools.** This
is not a complete building designer, engineering chatbot, code-verification service or approval
system. Jan is not integrated. All **296 current-source code records remain unverified**.

Current source also offers a separate, PDF-first intake with optional local vision observations;
these observations are untrusted and never populate facts or run engineering. A dedicated
vision-capable model and explicit page consent are required. [PDF intake and privacy guide](PDF_INTAKE.md).
The historical **396cc5e** bundle predates the PDF workflow. **8219032** has the axial pad/guided
inputs but not the later transfer/test features; **13da13e** predates those. A source change does
not alter a previously published binary. [Exact binary identity](WINDOWS_DRAFT_BUNDLE.md).

## Fixed-prompt test

After connecting and explicitly selecting an installed model, choose **Connection → Test
Ollama · 30 fixed prompts…**. Confirmation sends fixed public SAMPLE prompts only, not your
project. A 30-row outcome table and an optional saved integrity-bound report are provided;
no fields are applied and no engineering runs. Server-reported model metadata is not an
independent measurement or attestation. Fixture tests here are not live-model or 4 GB
acceptance. [Test details and limits](OLLAMA_TEST.md).

## Set up without CMD

1. Install and start the official **Ollama desktop app**. Use **Local assistant → Connection →
   Official Ollama releases…** to open its official release page. struct_ai does not install
   or launch a server silently and does not bundle a runtime or model weights.
2. In struct_ai, choose **Settings → Configure local Ollama assistant**, or **Local assistant**
   in the sidebar. The visible default address is `http://127.0.0.1:11434`.
3. Click **Connect / refresh models**. This reads version/model metadata; it does **not** load
   a model or send section inputs. Choose an installed compatible model explicitly.
4. Alternatively click **Download recommended 1.5B Q4…**, read the size/licence/network notice
   and confirm **Yes**. No is the default. The fixed requested tag is
   `qwen2.5:1.5b-instruct-q4_K_M`; approximately 1 GB plus cache/disk overhead is needed.
   Your local Ollama server downloads from its registry. Progress and Cancel are in the UI.
   A cancelled download may leave resumable files in Ollama's model store.
5. Choose the downloaded model. The UI shows its name, parameter size, quantization, disk size
   and full SHA-256 (wrapped across two lines; unbroken digest in the tooltip).

Only direct loopback HTTP is accepted (`127.0.0.1`, literal `::1`, or `localhost` normalized
without DNS). Network hosts, credentials, proxy settings and redirects are refused. Explicit
cloud models/remote metadata are refused. Use a **trusted local Ollama installation**: struct_ai
cannot audit a different server that impersonates Ollama or independently forwards data.
A compatible recent Ollama with JSON-schema structured output is required; the API implementation
follows the repository's v0.40.19 API documentation. **Live compatibility/model quality has not
been accepted in this development environment.**

The local resource filter admits GGUF Q4 models up to 3.5B declared parameters and 2.4 GB on disk.
These are software limits, **not measured RAM/VRAM guarantees**. Qwen2.5 1.5B is the intended
starting point; 3B Q4 is optional. Real 4 GB hardware acceptance is still open. Model-tag/registry
availability is checked by your Ollama server, not assumed from the fixture tests.

## Suggest inputs — never auto-apply

1. Open **Calculate** and select a tool from the unified selector. Start blank, import explicit
   input, or opt into a labelled SAMPLE.
2. In **Assistant**, choose **Suggest form inputs** and type supplied values with their exact
   labelled units. For example (illustrative text only, not design recommendations):

   > The independently specified web width is 300 mm and overall depth is 550 mm.
   > The already-factored moment is 120 kN·m. Do not infer other inputs.

3. Select **Send context to local Ollama**, then **Propose inputs**. The prompt and current
   section form are sent only on this action. No other file/project is read.
4. Review the unchecked table: field identifier, before value, proposed value and exact quote
   from your prompt. Click a row for its complete before/after/quote in the detail box. Tables
   scroll horizontally; the drawer can be widened or floated using its native titlebar.
5. Check only the rows you independently reviewed, then tick **I reviewed fields, units and
   quotes**. Changing the selected rows resets this acknowledgement. **Apply checked fields**
   copies only those rows. It does not run a calculation.
6. All unverified-code acknowledgements reset to **No**, including nested shear/torsion
   acknowledgements. Review the complete form and manually choose every required declaration,
   then explicitly **Run calculation**. Missing fields, unsupported routes and invalid geometry
   still fail the deterministic validators. AI errors never make an invalid input valid.

### Deliberate restrictions

- At most 4,000 prompt characters and 16 proposed fields per request. Overlong input is visibly
  refused, not silently shortened. There is no conversational memory or automatic continuation.
- A proposal must quote your text exactly. Numeric values must appear literally together with
  matching units. No conversions, rounding, estimates, code lookup, assumed zero or calculation.
- Choice identifiers must appear exactly (`Fe415`, `M25`, etc., as appropriate to that field).
  Use **Field names and units** for the actual schema. Numeric `fck` and a grade-choice field are
  different inputs; the assistant does not convert a grade name into a strength.
- In older tools, permitted boolean/null proposals require explicit `true`/`false`/`null`/`value`
  text as listed in the field guide; no inferred applicability. The updated beam confinement
  group is entirely manual-only, including outer core dimensions and its layout reference.
  **M4 tools keep ALL confirmations,
  grade/class choices, applicability/null, nominal capacities, effective h/areas, shear-required
  one-bar area and basis factors manual-only**, even when quoted. The newer shear/torsion
  member-role and action-scope classifications are also manual-only, even when quoted; the AI
  cannot determine or approve them. Other observations may be copied literally with units;
  evidence is not verified by extraction.
- **Every footing choice and boolean is manual-only**, including gross/net soil basis, grades
  and scope/code confirmations. Numerical soil/reaction inputs need literal matching units
  (kPa, kN, kN/m³ or kN/m3 as labelled). No SBC, load factor, soil convention or missing reaction
  is inferred. An explicit quote is not verification that the report/load is applicable.
- **Calculation method**, cage arrangement, code-data basis and unverified-data acknowledgements
  are manual-only.
  In particular the assistant cannot switch a failed direct column run to the conservative route.
  Fixed tool conventions are shown by the form and are not model-selected. No model has access to code-data writes,
  engineering execution, shell commands, tools or file operations.
- A quoted number can still be mapped to the **wrong field** by a model. Lexical validation is
  not semantic truth. Human review of every selected row is mandatory.
- Only scalar/domain checks run on partial proposals. Cross-field completeness and engineering
  validity are checked by the normal deterministic Run. Applying an incomplete draft is not
  a successful engineering calculation.

## Explain a current result

1. Run the current section. Select **Explain current result** and ask which returned checks or
   quantities you want to inspect. Historical results reopened from a file must be rerun first.
2. Consent to sending this prompt/current context, then click **Explain returned checks**.
3. The model may select existing reference identifiers only. **All prose and numbers displayed
   in the guide are rendered by the service**, using the unchanged result. The guide retains
   status, exact hash, consumed-unverified warning, demand/capacity/ratio, units, clauses and
   limitations and **strict/inclusive comparison**. All failed checks are included regardless
   of what the model selected. Strict equality remains FAIL at ratio 1.
4. Arbitrary model prose, invented references and approval claims are refused. Out-of-scope
   questions may produce no selected reference, never a fabricated building calculation.
   Use the normal **Trace / JSON / Checks** tabs for the full authoritative returned payload.
5. **Copy displayed guide / notice** is an explicit clipboard action. A guide is not a signed
   report, independent calculation or construction document and is not attached to engineering
   exports. Normal input/result/trace exports remain unchanged.

Form edits, tool changes, prompt/model changes and new runs invalidate old assistant reviews.
Late replies are discarded, including edit-and-restore races. AI errors do not erase a valid
independently calculated result.

## Cancel, offline mode and privacy

- **Cancel** or **Escape** stops the process/request without publishing partial output. Generation
  ordinarily uses `keep_alive: 0`; the fixed suite uses `5m` between cases then requests
  unload. The app checks `/api/ps`. Cancellation also attempts
  a bounded release off the GUI thread, including after a hard timeout or crashed worker.
  Cleanup uses a separate process so even a stalled/byte-dripping HTTP header is bounded.
  **Release selected model** is available separately. An unconfirmed release is an error,
  not a successful cancellation. Closing waits at most five seconds for the supervisor; if it
  is still cleaning up or release fails, the window remains open with an explicit error.
  Review Ollama's state, then retry closing or continue with forms.
- The app does not initiate assistant I/O while its section/solver diagnostic is running, and
  prevents a calculation from starting during its own active assistant request/cleanup.
  External Ollama clients can independently reload/use models. A failed release is reported,
  not proof that the external server stopped. Stop it in Ollama if needed.
- Missing server, unsupported model, download failure, timeout or malformed response leaves
  ordinary section forms usable. No repeated connection attempts run in the background.
- Endpoint/model/digest preferences may be saved. Prompts and replies are **not automatically
  logged or saved** in settings, workspace files or engineering reports. No telemetry is added.
  `Ollama` and the OS have their own logs/cache policies; clipboard data is copied only on request.
- **Clear private text** clears the visible prompt/review and cancels any active request. It is
  not secure erasure of Python/Qt/OS memory or a clipboard/history wipe. **Use forms only** also
  removes the current model selection and local-context consent. It does not stop a shared server.
- **Error details** provides an expandable, copyable typed error. Raw model replies/prompts and
  their tracebacks are excluded from assistant operational logs.

## Evidence and open acceptance

The automated suite exercises the actual HTTP adapter, strict schemas, processes and native
widgets against a clearly labelled protocol fixture. Source and the **actual native frozen
8219032 EXE** pass **13 workflows / 14 complete semantic-file comparisons**, including column
numerical failures, strict joint equality, the failed-pad/no-layout guide and refusal of an
AI-selected gross/net soil basis. All returned failures, numbers and hashes remain unchanged.
[Current verification](evidence/simple-footing/README.md). The historical **099ef0e** EXE passed
nine workflows/eight files; those earlier results are not claimed as new-footing acceptance.
The historical **aa389c4** source/frozen smoke passed eight workflows/six files before publication.
Screenshots in [the assistant gallery](screenshots/assistant/README.md) are real `widget.grab`
captures of that earlier increment, with actual deterministic SAMPLE results and **prescribed
fixture replies**, not a live model. [Historical column evidence](evidence/columns/README.md).

No installed Ollama runtime/model was available here. The attempted official runtime download
returned a redirect followed by curl exit 35; no runtime/weights were installed and no model
inference was performed. The live 30-prompt, actual model/RAM, clean-Windows and native physical
DPI acceptance gates remain open. The integration is **not full M12 or full-building completion**.

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
