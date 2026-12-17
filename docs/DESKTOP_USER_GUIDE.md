# Native desktop guide — draft sections and axial pad

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

The implemented calculations run inside the desktop. **No CMD launcher, Python installation,
Ollama service or model download is needed for the packaged tools.** This is a component
workspace, **not a complete building designer**. At the historical 8219032 checkpoint below,
all **253** code-data records were unverified (246 numeric, seven missing). The current source
has 296 unverified records. Passing tests or SAMPLE checks is not current-code compliance.

This guide describes the **eleven-tool 8219032 source/bundle**, including four-group axial-pad
inputs, guided forms for every tool, M4 subchecks, EQ26 references and mixed cages. The preceding
**13da13e** ten-tool bundle has no footing/guided forms. Documentation cannot upgrade an older EXE.
[Download and exact identity](WINDOWS_DRAFT_BUNDLE.md) ·
[Historical footing evidence](evidence/simple-footing/README.md) · [Historical beam 7.6](evidence/beam-confinement/README.md).

**Later source update:** shear/torsion now requires manual member-role and action-scope
classification, and refuses slabs/strips, shear-wall coupling beams, earthquake actions and
unknown scope. Old shear files reopen with both controls blank; classify and rerun. This guard
is absent from the historical bundle described here and from the `2749f75` station bundle.
[Exact limits and migration](M2_BEAM_CHECKS.md). The current catalogue has 296 unverified
records; see the [current source overview](../README.md) for newer tools and build evidence.

## Current-source M5 · bounded draft load-effect combinations

The **Loads & seismic** page also contains a one-location draft factor form in current source;
it is **not present in the historical EXE** described by most of this guide. It requires one
named location, complete signed DEAD and IMPOSED global force/moment vectors, and optional
explicit wind/earthquake cases. Enter `0` only when independently established. Confirm the
unverified factors and common-basis linear superposition before calculating. It applies nine
unverified IS 456:2000 Table 18 draft factors to effects already supplied by the user.

**Save inputs…** creates a bounded, versioned, integrity-hashed input-only file. Opening it
restores editable inputs, clears confirmations and shows no calculation result. Edit any input
to clear a current result. **Save JSON… / Save report…** create new files only. Closing the
workspace asks before discarding edited inputs or a current result not yet exported.

The form does not generate gravity, wind or seismic actions, analyze the experimental frame,
produce a complete load envelope or design a member/building. It is not code-compliance
approval. Native GUI acceptance remains unverified until the M5 GUI test runs in a Qt-capable
environment. [M5 scope and exclusions](LOAD_COMBINATIONS_PLAN.md).
The separate [one-way surface-load statics form](SURFACE_LOAD_TAKEDOWN.md) is available in
the `69724f7` [Windows draft](WINDOWS_DRAFT_BUNDLE.md); it is not in the historical 8219032
bundle or the later 89aad54 frame bundle. The newer `c79d6ba` Windows draft includes an
explicit [one-component snapshot-to-frame workflow](SURFACE_FRAME_PATTERN.md), absent from
`69724f7`. The standalone take-down does not automatically apply loads.

## Start and calculate — entirely in the UI

The following describes the **current source workspace**, not the older 8219032/13da13e
bundles named above. That older binary keeps its historical page layout. The current source uses
one calculation-first flow and has twelve selectable section/component tools.

1. Extract the **struct-ai-windows-x64** Windows artifact using **Extract All**. Keep the
   `_internal` folder and other runtime files beside `struct_ai.exe`.
2. Double-click **struct_ai.exe**. The app opens directly to **Calculate** with blank inputs and
   no result; it does not show a global startup acknowledgement. A persistent scope notice remains
   visible. Each calculation still requires its own explicit inputs and operation-specific scope
   confirmation, and any unverified-code declarations remain manual.
3. Select the desired calculation from the unified tool selector. The same form handles beam,
   column, joint and footing components; it replaces separate Beams/Columns start pages.

   | Tool | What it actually does |
   |---|---|
   | Flexure — size continuous steel | Rectangular, doubly reinforced and effective T/L beam-section sizing under an explicit signed factored moment; not selected bars |
   | Flexure — assess supplied areas | Checks explicit top/bottom continuous layer areas and returns the compatible section state |
   | Shear / torsion | Restricted uniform rectangular-section, closed-cage and associated flexure checks; all supplied conditions must be explicit |
   | Development length | Straight deformed-bar Ld with explicit stress, state, grade and bundle information |
   | Cover / minimum spacing | Base cover and minimum clear spacing only; fire/max-crack routes refuse missing code data |
   | Supplied deflection limits | Compares documented **externally calculated** deflections with supported limits; does not calculate member deflection |
   | Short rectangular column | Assesses a supplied symmetric cage at explicit factored Pu/Mx/My, with externally established lengths; raw/conservative P–M, biaxial, minimum-eccentricity and longitudinal subchecks, **not full member/detailing design** |
   | Ductile beam subchecks | Amended-source geometry, supplied longitudinal bars and link-only capacity shear using external nominal strengths/actions; not full beam design |
   | Column confinement subchecks | Supplied transverse links, both one-bar Ash branches, spacing/lengths and geometry/action checks; h and shear-area demand remain external |
   | Joint supplied strength / shear | Four-direction external SCWB and strict joint-shear comparisons; no automatic strengths, force generation or effective-width derivation |
   | Square footing — size pad & bottom steel | Calculates a uniform axial pad's width and bottom-bar candidates from checked external reactions/soil data; not connection, settlement or complete foundation design |
   | Column footing-bar transfer | Checks supplied straight continued bars for explicit axial transfer and embedment; not a column-base connection or complete foundation design |

4. All applicable input groups are shown by default. Turn off **Show all inputs** to use optional
   **Back / Next** guidance; this presentation change never edits fields or invalidates a result.
   Enter the required facts, units, basis and explicit confirmations. Scroll within longer forms.
   Empty/invalid input is refused; nothing is defaulted or clamped.
5. Alternatively choose **Load SAMPLE…**, select a labelled synthetic or historical-reference
   example, read its assumptions and confirm loading it. Nothing runs automatically.
   Or use **Import input…** for a
   supported tool's explicit input JSON (not a section-workspace document).
6. Review every field. SAMPLE/import resets each **acknowledge unverified** choice to
   **No**, including nested flexure inputs. Set each to Yes only after reviewing it.
   This acknowledgement does **not** verify the code data.
7. Click **Run calculation**. The real calculation runs in a separate process while
   the desktop remains responsive. **Cancel** stops it; no partial/late result is shown.
8. The **Result** tab is first and summarizes the service-returned status, checks, and any
   returned summary/quantities; failed checks remain visible. Inspect **Quantities / Checks /
   Trace / JSON** for detail. The dedicated **Checks** page has sorting and **Show failed checks
   only**. Resize columns or use horizontal scrolling; tooltips/JSON retain full, unrounded values.

The **Pass rule** column distinguishes `< (strict)` from `≤ (inclusive)`. **A strict shear check
fails at equality, even with ratio 1.** The displayed verdict is returned by the service, never
recomputed from rounded table text. [M4 source/inputs/limits guide](M4_DUCTILE_COMPONENTS.md).

A failed assessment stays **REVISE SECTION**. Change explicit inputs and rerun; the
app does not silently resize sections or modify reinforcement to obtain a pass.
Every edit clears stale quantities, checks, trace, JSON, hash, column plot, result summary and exports.

### Square footing: necessary facts, not intermediate calculations

Four groups ask for scope/reference, column sides and checked service/factored reactions,
soil-report capacity/basis/depth/unit weight/reference, and physical material/site choices.
The engine derives weights, width, effective depths, forces, stresses, steel area/count/spacing
and the supported checks. It never infers SBC or a load factor. **21 fields start blank**.

Only a uniform square normal-weight pad, centred column, level dry unsurcharged site, one
soil/backfill weight and concentric compression; thickness 300–1000 mm. No pedestal,
groundwater, moments/lateral/uplift or interacting footings. A manual scope confirmation is
required. Do not discard actions to fit it. Failed checks publish no passing layout, and
supplied thickness/site limits are not resized. Column connection/dowels, settlement,
full durability/serviceability and construction/BBS drawings remain unchecked.

Read the short summary, then inspect the returned tables/trials. All footing choices and
booleans are assistant-manual-only. [Full four-group guide and independent SAMPLE](SQUARE_FOOTING.md).

### Columns: explicit method, not an automatic repair

Choose the column method manually before running. The **direct strain** route fails when its
raw-curve numerical verification detects nonconvexity. The separately named **conservative
inner-domain** route is an extra software restriction, not an IS-code factor: at the actual Pu
it uses the smaller of the directly solved raw capacity and the inward-half-plane bound.
Raw capacity, used capacity, reduction and nonconvexity warning remain visible. Neither the
assistant nor a failed run can switch methods automatically.

In **P–M curves**, select X/Y and raw/inner geometry. This only changes the display, not the
method. The exact plotted coordinates are in the table; the cross is one projected actual
moment, not a biaxial approval. **Do not interpolate the plot to approve another load case.**
All-compression and tension endpoints are diagnostics, not concentric or tension-member design.
Bar-centre offsets are not nominal cover; supplied effective lengths are not frame-stability
approval. [Detailed column guide, SAMPLE results and self-review](M3_COLUMNS.md).

### Mixed cages and the supplied EQ26 example

Select **Uniform diameter** or **Alternating diameters · odd face counts**. An alternating cage
requires two distinct diameters and odd counts on both faces. Primary bars occupy corners and
even-index positions; alternate bars occupy intervening positions. Counts include corners on
each face, but each corner is generated once. The app checks all bar pairs for physical overlap,
including diagonal pairs across a corner; this is not full code clear-spacing/cover verification.
The assistant cannot select the arrangement. The alternate-diameter field is inactive for a
uniform cage, and changing the arrangement clears current results.

**Load SAMPLE…** includes **128 EQ26 section inputs** with page/row and interpretation notes.
Reference columns deliberately clear the calculation-method selector so it must be chosen
manually. The printed design loads remain unchanged. Two bar-position interpretations and the
conditional end-restraint assumption are **not validation of the source sway frame**.

**Outputs → EQ26 reference comparison & limits…** opens a native rendered reading view and an
**Exact Markdown** tab. This is recorded evidence, not the current workspace output; viewing it
does not run or replace a calculation. The critical **Table 27 / combination 12** remains
**REVISE SECTION** for both tested mixed-bar interpretations, even in conservative mode.
[Complete comparison, source inconsistencies and missing stages](EQ26_REFERENCE_COMPARISON.md).

## Save, reopen and export

- **Save / Save section as…** writes a `*.section.json` document. Incomplete forms may
  be saved as drafts. It records tool/fields, engine version, integrity hash and any
  matching completed run. It is **not BuildingInput or a whole-building project**.
- **Open** restores the fields. Stored results are historical only; **run again**
  before viewing/exporting current checks. Unknown saved choices remain visibly
  invalid rather than changing to a valid default. At this historical checkpoint new saves
  used section-workspace v2; later ductile-beam and shear saves use v3 and v4 respectively.
  Exact v1 uniform-cage documents remain readable: their document/result hashes are retained,
  and only the editable view gains the former fixed arrangement as an explicit control. No
  numeric input or old result is changed during that mapping.
- Saving over the opened document asks for confirmation and checks its previous file
  digest. External changes are refused. Use **Save As** to retain both versions.
  This is optimistic conflict detection, not cross-application file locking.
- **Outputs → Export input JSON / Export result JSON / Export trace report** creates
  new files only. Existing files are refused. Result/report export requires a completed
  unchanged run, including genuine REVISE_SECTION results. A file failure does not
  erase a valid calculation or masquerade as a successful export.
- The report is the exact **Markdown calculation trace**, not a construction document,
  selected-bar schedule, DOCX, DXF, XLSX or BBS.

## Eight-page workspace

The sidebar follows this fixed order: **Calculate → Checks → Outputs → Project → Model → Loads & seismic → Analysis → Settings**.
The first three pages form the unified section/component calculation flow; beam, column, joint,
and footing tools are selected together on **Calculate**. The remaining pages are supporting
workspace and experimental tools, not building-design stages.

| Page | Available now |
|---|---|
| Calculate | All twelve section/component tools in one selector; applicable input groups are visible by default, optional Back / Next guidance, and the service-returned result overview first |
| Checks | Exact current returned check rows with source clauses and a failed-only filter |
| Outputs | Current input/result JSON and Markdown trace exports; separate recorded EQ26 comparison viewer |
| Project | Current section-workspace summary/save entry points and optional PDF-intake card, collapsed by default |
| Model | Not implemented — no BuildingInput or complete 3D building model; explicit scope notice |
| Loads & seismic | Current source has the one-location M5 draft combiner, separate [one-way statics](SURFACE_LOAD_TAKEDOWN.md), [draft weights/factors](SEISMIC_WEIGHT_COMBINATION_PLAN.md) and [draft spectrum ordinates](UPLOADED_STANDARDS_REVIEW.md), not complete building loads or seismic analysis; explicit scope notice |
| Analysis | Solver diagnostic and [experimental regular frame](GRID_FRAME_EXPERIMENT.md), not building analysis; explicit scope notice |
| Settings | Theme, full unverified catalogue, diagnostics and local Ollama configuration; no global startup acknowledgement |

The optional **Local assistant** drawer provides Ollama connection/model/download controls,
unchecked reviewable form proposals and guides rendered from current results. No weights are
bundled and no assistant requests are initiated during calculations. It cannot run engineering,
choose code data or approve a design. [Full setup/review/privacy guide](LOCAL_ASSISTANT_USER_GUIDE.md).
Live-model acceptance is still open; automated protocol tests are not model-accuracy evidence.
A passing section status is not displayed as approval on unavailable building pages.

### Updated beam confinement and saved history

**Ductile beam** now requires the **Beam 7.6 · EXTERNAL core and link layout** group. Every new
field is manual-only. The tool checks both single-bar confinement-area branches and end-zone
requirements without waiving its separate shear checks. Old beam workspaces retain their
original historical hash and reopen with these controls **blank**; complete them before Run.
New ductile-beam saves use workspace v3. The separate shear-scope continuation uses workspace v4;
other tools' existing workspace/result contracts are retained.
[Exact inputs, sources and limits](M4_DUCTILE_COMPONENTS.md).

## Keyboard and errors

- **Ctrl+R**: run the current section; **Esc**: cancel the active section or assistant request.
- **Ctrl+S / Ctrl+Shift+S**: save / save as; **Ctrl+O**: open; **Ctrl+N**: new section.
- Unsaved replacement/closure asks Save/Discard/Cancel. Closing an active process
  separately asks whether to stop it and discard unsaved input.
- Errors show type, clause, offending value and limit, with expandable/copyable technical
  details. Where the service identifies a field, its group is revealed and closing the error
  restores focus to that unchanged field. A missing code value is a refusal, not a warning to ignore.
- **Settings → Copy diagnostics** includes package versions and the log location.
  Logs are in `%APPDATA%\struct_ai\logs` on Windows. Do not post private project data
  or unrestricted logs publicly without reviewing them.

## Limits and acceptance

No building, **complete member/M4/foundation**, seismic, complete ductile detailing,
slab/staircase design, member station envelopes, general reinforcement/BBS or construction
exports are provided. The axial-pad bottom-steel candidate is not complete foundation design. Fire cover,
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
user-reported clean Windows/no Python/Qt/OpenSees/Ollama, five GUI checks and both selftests
passing is preserved as reported; it does not automatically accept a later binary.
