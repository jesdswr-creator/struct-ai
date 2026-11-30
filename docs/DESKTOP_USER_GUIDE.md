# Native desktop guide — draft section tools

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

The implemented calculations now run inside the desktop. **No CMD launcher, Python
installation, Ollama service or model download is needed for the packaged section tools.** This
is a section-calculation workspace, **not yet a complete building designer**. All 159
code-data records remain unverified. Passing software tests or SAMPLE checks is not
current-code compliance or approval of a real structure.

## Start and calculate — entirely in the UI

1. Extract the **native-desktop** Windows artifact using **Extract All**. Keep the
   `_internal` folder and other runtime files beside `struct_ai.exe`.
2. Double-click **struct_ai.exe**. Read the first-run draft/scope acknowledgement.
   The initial section form is blank and the result tables are empty.
3. Open **Beams**, then choose one of the six tools at the top:

   | Tool | What it actually does |
   |---|---|
   | Flexure — size continuous steel | Rectangular, doubly reinforced and effective T/L beam-section sizing under an explicit signed factored moment; not selected bars |
   | Flexure — assess supplied areas | Checks explicit top/bottom continuous layer areas and returns the compatible section state |
   | Shear / torsion | Restricted uniform rectangular-section, closed-cage and associated flexure checks; all supplied conditions must be explicit |
   | Development length | Straight deformed-bar Ld with explicit stress, state, grade and bundle information |
   | Cover / minimum spacing | Base cover and minimum clear spacing only; fire/max-crack routes refuse missing code data |
   | Supplied deflection limits | Compares documented **externally calculated** deflections with supported limits; does not calculate member deflection |

4. Enter all applicable fields, including units, basis, confirmation choices and
   explicit null/applicable selections. **Scroll the input panel** to reach geometry,
   materials and reinforcement. Empty or invalid input is refused; nothing is clamped.
5. Alternatively choose **Load SAMPLE…**, select the labelled synthetic example and
   confirm loading it. Nothing runs automatically. Or use **Import input…** for a
   supported tool's explicit input JSON (not a section-workspace document).
6. Review every field. SAMPLE/import resets each **acknowledge unverified** choice to
   **No**, including nested flexure inputs. Set each to Yes only after reviewing it.
   This acknowledgement does **not** verify the code data.
7. Click **Run calculation**. The real calculation runs in a separate process while
   the desktop remains responsive. **Cancel** stops it; no partial/late result is shown.
8. Inspect **Quantities / Checks / Trace / JSON**. Tools returning checks but no extra
   quantities open the Checks tab rather than an empty quantity table. The dedicated
   **Checks** page has sorting and **Show failed checks only**. Resize columns or use
   horizontal scrolling; tooltips/JSON retain the full, unrounded returned values.

A failed assessment stays **REVISE SECTION**. Change explicit inputs and rerun; the
app does not silently resize sections or modify reinforcement to obtain a pass.
Every edit clears stale quantities, checks, trace, JSON, hash and result exports.

## Save, reopen and export

- **Save / Save section as…** writes a `*.section.json` document. Incomplete forms may
  be saved as drafts. It records tool/fields, engine version, integrity hash and any
  matching completed run. It is **not BuildingInput or a whole-building project**.
- **Open** restores the fields. Stored results are historical only; **run again**
  before viewing/exporting current checks. Unknown saved choices remain visibly
  invalid rather than changing to a valid default.
- Saving over the opened document asks for confirmation and checks its previous file
  digest. External changes are refused. Use **Save As** to retain both versions.
  This is optimistic conflict detection, not cross-application file locking.
- **Outputs → Export input JSON / Export result JSON / Export trace report** creates
  new files only. Existing files are refused. Result/report export requires a completed
  unchanged run, including genuine REVISE_SECTION results. A file failure does not
  erase a valid calculation or masquerade as a successful export.
- The report is the exact **Markdown calculation trace**, not a construction document,
  selected-bar schedule, DOCX, DXF, XLSX or BBS.

## Other pages

| Page | Available now |
|---|---|
| Project | Current section workspace, explicit capability counts, open/save entry points |
| Model | Clearly unavailable — no BuildingInput or 3D building model |
| Loads & seismic | Clearly unavailable — no generated loads, combinations or seismic actions |
| Analysis | Opens the actual two-node OpenSees cantilever diagnostic in another native window; not building analysis |
| Beams | Six implemented forms and actual results |
| Columns | Clearly unavailable — no validated P–M/biaxial or ductile column design |
| Checks | Returned current-section CheckResult rows and failed-only filter |
| Outputs | Current input/result JSON and Markdown trace exports |
| Settings | Theme, full unverified catalogue, diagnostics, acknowledgement review, local Ollama configuration |

The optional **Local assistant** drawer provides Ollama connection/model/download controls,
unchecked reviewable form proposals and guides rendered from current results. No weights are
bundled and no assistant requests are initiated during calculations. It cannot run engineering,
choose code data or approve a design. [Full setup/review/privacy guide](LOCAL_ASSISTANT_USER_GUIDE.md).
Live-model acceptance is still open; automated protocol tests are not model-accuracy evidence.
A passing section status is not displayed as approval on unavailable building pages.

## Keyboard and errors

- **Ctrl+R**: run the current section; **Esc**: cancel the active section or assistant request.
- **Ctrl+S / Ctrl+Shift+S**: save / save as; **Ctrl+O**: open; **Ctrl+N**: new section.
- Unsaved replacement/closure asks Save/Discard/Cancel. Closing an active process
  separately asks whether to stop it and discard unsaved input.
- Errors show type, clause, offending value and limit, with expandable/copyable technical
  details. Where the service identifies a field, closing the error restores focus to
  that unchanged field. A missing code value is a refusal, not a warning to ignore.
- **Settings → Copy diagnostics** includes package versions and the log location.
  Logs are in `%APPDATA%\struct_ai\logs` on Windows. Do not post private project data
  or unrestricted logs publicly without reviewing them.

## Limits and acceptance

No building, column, seismic, ductile detailing, slab/footing/staircase design, member
station envelopes, automatic bars or construction exports are provided. Fire cover,
maximum crack spacing, deflection charts and current-amendment compliance remain
blocked. Independently established actions are required; no site/load values are inferred.

The UI uses native PySide6 widgets, Inter/OFL, light/dark token styles and a permanent
DRAFT notice. The minimum window is **1100×700 logical pixels**. Logical dimensions
are not physical screen dimensions at 125%/150% scaling; native Windows fit, keyboard/
screen-reader review and target-hardware performance remain human acceptance gates.

This portable bundle is unsigned, not an installer or commercial release. Do not
turn off antivirus or bypass organisation policy. OpenSeesPy's commercial redistribution
licence remains a separate issue; the current selected use is internal.

For this **new UI-enabled bundle**, retain OS/build, EXE hash, screenshots in both themes,
actual SAMPLE results, a save/reopen/rerun and cancel/error observations. Earlier
user-reported diagnostic-only clean-machine success does not automatically accept it.
