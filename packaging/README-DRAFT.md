# struct_ai — Windows desktop draft

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
**All code constants are UNVERIFIED. Not complete member or building design.**

## Open the app — no Python or command prompt

1. Extract the whole ZIP into a writable folder.
2. Keep **`_internal` beside `struct_ai.exe`**. The EXE is not a standalone one-file program.
3. Double-click **struct_ai.exe**. It opens directly to blank **Calculate** inputs; there is no
   global startup dialog. A persistent draft/component-only scope notice remains visible.
4. Choose a tool in the unified selector. All applicable input groups are visible by default;
   turn off **Show all inputs** for optional **Back / Next** guidance. Enter explicit data or opt
   into **Load SAMPLE… / Import input…**. Samples never auto-run and unverified-code choices
   reset to No. Keep operation-specific scope confirmations and field-level declarations explicit.
5. **Run calculation**. The first **Result** tab summarizes only the returned status, checks and
   available summary/quantities. Inspect **Quantities / Checks / Trace / JSON** and column **P–M
   curves** for detail. Failures remain **REVISE SECTION**; a passing component check does not
   approve a member or building. Use **Save/Open** and **Outputs**. Reopened results are
   historical until rerun. The Project page's optional PDF-intake card starts collapsed.

Twelve tools cover draft beam flexure, selected beam component checks, short symmetric rectangular
column P-M/biaxial assessment, supplied ductile beam/column/joint subchecks, square-pad subchecks
and column footing-bar transfer. The pad tool calculates width and bottom bars from explicit
checked reactions, soil-report capacity/basis, geometry and material choices; it never assumes
soil capacity or load factors. Dry level site, concentric compression, uniform square pad, one
soil/backfill weight and 300–1000 mm thickness only. Column connection/dowels, settlement and
complete foundation design are not checked by the pad tool. A separate straight continued-bar
transfer subcheck checks bearing and full-stress anchorage for explicitly supplied facts; it is
not a complete connection/dowel/splice approval. A button may copy facts from a passing pad
candidate, after confirmation, without acknowledgements or automatic calculation. Review the
actual as-built pad, column bars and drawing independently. Failed checks publish no passing
layout. External actions, nominal strengths, material tests and effective layout geometry are not
independently verified. Missing/ambiguous source data and unsupported scopes refuse; the app does
not fill them in.
The shear/torsion form requires the user to classify the member as a frame beam and the supplied
actions as non-earthquake; slabs/strips, wall coupling beams, earthquake actions and unknown
scope are refused. These declarations are not verified; even gravity-only checks may need
separate seismic/system detailing. Old shear results reopen as unclassified history; the two
new choices stay blank until manually filled and rerun. The local assistant cannot set them.
Full building modelling, generated loads/seismic analysis, design envelopes, complete detailing, BBS
and construction exports are not implemented. The **Analysis** solver diagnostic is a benchmark.
The separate experimental 3D frame below is not a building design. EQ26 reference discrepancies
remain visible in **Outputs**.

Optional **Ollama** is installed separately. Open **Local assistant → Connection** to connect
or explicitly download/select a supported model. No runtime or weights are included, and no
AI service is needed for ordinary forms. AI cannot run engineering or choose/approve the
code basis, method, nominal capacities, effective geometry or manual confirmations. Every
footing choice/confirmation, including the net/gross soil basis, is manual-only.

To test an explicitly selected local model, choose **Connection → Test Ollama · 30 fixed
prompts…** and confirm. The suite sends only public SAMPLE prompts, never your project or
current form, and shows each outcome. No fields are applied and no engineering calculation
runs. Save a test report explicitly if wanted. Model size/digest are server-reported, not
independently verified. This is not live-model accuracy on other prompts, 4 GB hardware
acceptance or engineering approval; a failed, cancelled or offline test leaves forms available.

## Experimental one-way surface loads (statics only)

On **Loads & seismic → One-way surface-load take-down**, enter the explicit regular grid,
X- or Y-spanning simply supported panel idealisation and separate dead/imposed surface
pressures for every level, bottom to roof. Zero must be entered explicitly. Review the
limitations and confirm before calculating. X-spanning panels load Y beams, and vice versa.
Read the separate edge/interior beam-segment line loads and force/first-moment balances.
Editing any input clears the confirmation and current result. Save JSON/report to a new
filename; reopening restores inputs only and requires confirmation and rerun. Optionally copy
only visible grid text from the frame, after confirmation if replacing entered grid fields.

This is **not** a slab design, building load generation, seismic weight or code check. Slab
and finish pressures are not added; beam/column weights and wall loads need separate
consideration. No factors or code combinations are supplied. Calculating this take-down does
**not** automatically transfer loads to the frame; its original uniform inputs cannot
represent edge/interior and per-level variation. A separate, explicit frame snapshot mode is
described below. Do not use the calculator for construction or as a building-design approval.

## Experimental 3D frame (mechanics only)

On **Analysis → Experimental 3D regular-frame analysis**, enter the regular-grid geometry,
gross rectangular sections, elastic properties and one explicit static load case. Optionally
select the second case and enter all five of its loads, including zeros; both share the grid
and are solved separately. Z is up; positive beam line load is downward. Joint forces apply to
every elevated joint and beam line loads apply to all beams of that direction at every level.
To solve a manual combination, enable case B, choose **Solve one manually factored
combination**, and enter both signed factors, including zero. The resulting loads are solved
again and checked against superposition; cuts in that solution are concurrent at each
location, but its individual component extrema need not occur together. No required code
combinations or factors are generated.

Alternatively select **Apply a manually prescribed lateral-force pattern**, enter its X or Y
direction, signed total force, offset (explicit zero if centred), chosen exponent and one
weight per storey, bottom to top. The app adds its explicitly displayed nodal forces to case A;
this mode cannot be combined with case B. Positive offset is +Y for X force and +X for Y force.
This chosen pattern can apply opposing nodal forces; it is **not** a rigid diaphragm, code
accidental torsion, code earthquake force or code drift check. No hazard, spectrum, mass or
seismic design is provided.

Alternatively, after calculating a take-down on **Loads & seismic**, choose **Attach current
take-down** on the frame form (without case B or lateral mode). Enter the same five grid
values and explicit zero in all five original frame beam/joint load fields. Select **Dead only**
or **Imposed only**, review the attached snapshot and confirm the assumptions before running.
Each level's edge/interior beam loads are preserved; the other surface component, self-weight
and all other loads are omitted. Later changes to the take-down do not update the snapshot:
explicitly replace it if intended. A saved surface-frame result reopens as inputs and snapshot
only, requiring fresh confirmation and rerun. This is not a slab or building design.

No self-weight, code-generated combinations or design checks are added. Confirm the restricted
scope and Run. Inspect node movements, base reactions, member **end** actions, per-case section
cuts and component extrema, and numerical equilibrium. The two-case component extrema may
control in different cases or locations: they are not simultaneous forces or a code/design
envelope. Cuts use the positive local-x face of the left member segment, not the end-action
sign convention; they are not design forces.
**Do not use this experiment as a building design or for construction.**

Save result JSON or readable text to a new filename using this panel, not the section top bar.
Reopening restores inputs only; review, reconfirm and rerun. Hashes are not signatures.
The original gross frame modes have no diaphragms. No arbitrary geometry, soil, cracking
analysis, P-delta or dynamic response, code/design envelopes, reinforcement or code approval
are provided. The regular single-case frame form does not populate section forms.

## Experimental force arithmetic and multi-case mechanics

**Loads & seismic → Horizontal seismic-force arithmetic** evaluates the coefficients,
minimum, heights and seismic weights you explicitly supply. It chooses no code values and
applies no action to the frame itself. A snapshot can be explicitly attached to the separate
rigid-floor experiment below. This is not a seismic analysis or method-eligibility check.

On the frame form, **Use a separate rigid-diaphragm arithmetic case** and **Attach current
arithmetic** take one reviewed snapshot. Set the five original loads to zero; choose one
X/Y direction and sign, a manual offset from the geometric centre and explicit beam/column
bending-inertia factors. No code values, centre-of-mass/resistance, code eccentricities,
all scenarios or design approval are inferred. The rigid-floor assumption itself must be
independently justified. Gravity, wind, dynamic/vertical actions and code drift checks are
absent. This separate result is refused by the original gross/no-diaphragm multi-case workspace.
Save/open restores inputs and snapshot only, requiring reconfirmation and rerun. One case is
not a complete seismic analysis, load-combination set or member design.

Alternatively select **Calculate separate rigid-floor eigenmodes (experiment)**. Enter the
regular grid with all five static load fields zero, then explicitly supply one lateral mass,
polar mass moment about its mass centre, X/Y centre and beam/column bending-inertia factor per
floor. Each beam factor is for that floor's beams; each column factor is for the columns
rising to that floor. Confirm the limitations and run. Results are periods, mass-normalised shapes and
participation, **not** response-spectrum actions, physical displacements, code checks or a
building design. Repeated-mode directions are not individually unique; extreme mass contrasts
can cause numerical conditioning problems. Eigenmodes cannot be used as signed static cases.
Save/open restores unconfirmed inputs only. This experiment is not for construction.

**Analysis → Concurrent multi-case frame combinations** imports compatible saved single-case
results and replays them before pointwise superposition of explicitly entered signed factors.
You must establish that the cases do not double-count loads and that their factors are suitable.
The optional 13-row IITGN illustration omits 100:30, wind, torsion and vertical action; it is
not a complete code combination set. The **Translations** tab reports unamplified relative
joint translations and height ratios for each entered combination; it is **not a code drift
check**, does not select service combinations or limits, and has no pass/fail. X/Y extrema may
come from different lines; each reported line retains its own concurrent pair. Inspect six
concurrent cut actions at an explicit member centreline position. Do not combine unrelated
extrema. An optional default-cancel review can
copy one selected cut's supported actions to a blank section-assessment form, with no automatic
calculation or inferred geometry/material/cage/code basis. Column tension and beam axial,
torsional or out-of-plane coupling are refused. This is not complete member or seismic design;
all code records remain unverified. Review the physical design section and all omitted effects
independently. New-only files reopen as unconfirmed inputs requiring rerun.

## PDF-first project intake (draft only)

On **Project**, the four intake steps let you connect to local Ollama (optional), preview a
selected PDF page, enter human notes and save/open an intake draft. A model must explicitly
advertise vision. The optional **Download optional PDF vision candidate…** action needs a
separate default-No confirmation; no model is included, selected or run automatically.

Choose an unencrypted PDF up to 20 MB/50 pages. Text layers may be missing or truncated;
scanned images are not OCR'd and the reduced preview can lose detail. Before vision review,
explicitly consent to sending the selected page image and its first 4,000 extracted text
characters to the chosen loopback server. Observations are untrusted, never populate facts,
run calculations or approve a design. Changing page, endpoint or model clears consent.

Save on the intake's **Review & save** tab, not the section-workspace top bar. Each save
requires a new filename. It stores plaintext human notes and the document hash/page count;
it does not store the PDF, path, image, extracted text or model observations. Reopen and
reattach the exact PDF, or explicitly confirm replacement and recheck retained notes. Protect
sensitive drafts; file hashes are integrity checks, not signatures. Use trusted PDFs and a
trusted local Ollama server. Parsing limits are not a security sandbox.

**Building generation remains unavailable.** No actual project drawing, live model, new
clean-Windows/physical-DPI test or professional engineering acceptance is implied by the
synthetic fixture tests.

## Later source changes are not automatically in this bundle

The later source has separate **draft** allocated-weight arithmetic and directional factor
templates. They are not complete seismic actions, load combinations or member design. This
README travels with a specific manifest/build: do not assume an older downloadable bundle
contains them. A new Windows source/frozen gate is required for any later bundle.

## Identity, licensing and safety

- **`DRAFT-BUNDLE-MANIFEST.json`** identifies the exact source commit and hashes all payload files
  except the manifest itself. Later repository documentation does not upgrade an older EXE.
- The download is an unsigned, portable **internal-use test bundle**, not an installer or
  commercial release. GitHub retains it for seven days; sign-in may be required to download.
- Keep all [third-party notices](_internal/struct_ai/gui/resources/NOTICES.md),
  [native/Qt licences](_internal/struct_ai/gui/resources/licenses/) and
  [Inter licence](_internal/struct_ai/gui/resources/fonts/OFL.txt), and the full pypdfium2/PDFium
  and Pillow notices in `_internal/pypdfium2-5.15.2.dist-info/licenses/` and
  `_internal/pillow-11.3.0.dist-info/licenses/`. OpenSeesPy commercial redistribution requires
  separate permission. Qt/PySide6 uses dynamically linked LGPL libraries.
- Do not disable antivirus or bypass organisational policy. Scan the files and obtain IT approval.
- Build-runner tests are not clean no-Python Windows, physical-DPI, live-model, 4 GB performance
  or licensed-engineer acceptance. Earlier user acceptance does not automatically cover this build.
- Logs: **`%APPDATA%\struct_ai\logs`**. Copyable errors include the relevant clause/value/limit.

Only this EXE/runtime bundle is an Actions artifact: no raw test evidence, repeated screenshots,
CMD launcher or model weights. Tests and actual source/frozen comparisons remain build gates;
logs are in the workflow run. Detailed guides, source decisions and historical evidence remain
in the [source repository](https://github.com/jesdswr-creator/struct-ai).
