# Ductile component subchecks — desktop guide

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

Three native tools check **supplied** beam, rectangular-column and joint inputs against the
adopted public-source draft of IS 13920:2016 plus Amendments 1/2 and relevant base IS 456 rules.
This is **not complete M4, a full member design, current-code compliance or a building design**.
All code records are unverified. External actions, nominal strengths, effective areas, material
test records and layout declarations are **not independently verified by these tools**.

[Source/clause decisions and independent equations](research/M4_DRAFT_DESIGN_BASIS.md) ·
[Initial plan](M4_STAGE_PLAN.md) · [Beam continuation](BEAM_CONFINEMENT_PLAN.md) ·
[Current evidence](evidence/beam-confinement/README.md) ·
[Desktop guide](DESKTOP_USER_GUIDE.md) · [Remaining work](KNOWN_LIMITATIONS.md).

## Entirely inside the UI

1. Open a build whose manifest includes `draft_ductile_component_checks_available: true`.
   The older EQ26 **98702ee** binary does **not** contain these forms. Documentation does not
   upgrade an old EXE. Check [the bundle page](WINDOWS_DRAFT_BUNDLE.md) for publication identity.
2. In the shared tool selector, choose **Ductile beam · supplied subchecks**,
   **Column · confinement subchecks**, or **Joint · supplied strength & shear**.
   The beam tool appears on **Beams**; column/joint tools appear on **Columns**. Merely
   navigating does not discard another draft. No fictitious P–M curve is shown for these tools.
3. Forms start blank. Scroll through the grouped fields and supply every applicable number,
   declaration and reference. Use explicit **None / N/A** only where the schema permits it.
   A blank, contradictory or missing field is not a request for a guessed default.
4. **Load SAMPLE…** is optional. All three examples are conspicuously synthetic: their external
   strengths, actions, test values and confirmations are **not actual product certificates,
   independently verified physical capacities or project drawings**. Sample/import resets
   the unverified-data acknowledgement to No; review and deliberately acknowledge it.
5. **Run calculation** uses the same strict service as JSON/file commands, in a real isolated
   process. **Cancel** publishes no partial/late result. An invalid or unavailable route opens
   the typed error with clause/value/limit and copyable technical details.
6. Inspect **Quantities / Checks / Trace / JSON**. The **Checks** page has a failed-only filter.
   The **Pass rule** and returned verdict appear beside the check name. Tables are scrollable;
   tooltips retain full precision, and the trace uses 17 significant digits.
7. **Save/Open** preserves complete fields and integrity-bound historical results. Reopening is
   **not a new calculation**; rerun for current checks. **Outputs** exports new input/result JSON
   and the exact Markdown trace. Existing files and stale-result exports are refused.

### Strict equality matters

- **SCWB:** `required beam sum × 1.4 <= supplied column sum` — equality is inclusive.
- **Beam link-only shear and joint shear:** `demand < capacity` — **equality FAILS**, including
  when the displayed ratio is exactly 1. No epsilon, rounding or enlarged capacity changes it.
- Minimum checks encode the required minimum as demand and the provided amount as capacity.
- A passing row is one subcheck, not approval of the external evidence or full component.

![Real equality failure at 1125/1125 kN and ratio 1](screenshots/m4/light-1366x768-scale-1-joint-equality-fail.png)

## Beam — what must be supplied

Uniform rectangular beam with centred supports no narrower than the beam, no torsion, splices,
construction joints or interior potential hinge. This intentionally narrow software domain is
not the full range of beams permitted by the standard.

- Gross b/D, clear span, support widths, axial compression and **both** minimum/maximum
  effective depth. Minimum d controls shear/spacing; maximum d controls the required 2d end zone.
- Declared nominal steel grades and external actual proof/ultimate/elongation results for both
  longitudinal and link steel; IS 1786 conformity and test references. Grade alone is insufficient.
- Top/bottom bar counts at each end and declared **minimum and maximum at every station**.
  One diameter per physical face throughout is supported. End values alone do not establish
  the all-station envelopes. Gross **bD**, not bd, is used for the sourced rho checks.
- All four **nominal** sagging/hogging end strengths, externally determined for the supplied
  bars. Applied moments, zero-Pu assumptions and reduced inner-domain capacities are not
  interchangeable with nominal strengths used to create capacity-design demands.
- Unfactored simply-supported dead/live end reactions, downward-gravity declaration, linear
  shear envelopes at both ends and **everywhere** along the span. Corrected left/right sway
  signs remain in the trace; a conservative whole-span bound is checked in **every link region**.
- Link diameter/effective legs, end and remaining pitches, supplied close lengths, first offsets,
  135° hook angle/tail and the external closed-link/core-anchorage declaration. Remaining pitch
  must be null exactly when the supplied close zones cover the whole span.

Returned subchecks include material/geometry, longitudinal minima/maxima/continuity, link-only
shear without concrete contribution, Table 20 maximum, minimum link rate, **base compression-bar
tie rules**, end zones/spacing, hooks and now **7.6 confinement**. Supply the additional
**Beam 7.6 · EXTERNAL core and link layout** group: outer core width/depth, effective h,
cross-tie presence, layout reference and explicit restraint/uniform-link-diameter confirmations.
The app does not derive this geometry or verify the drawing.

Both one-bar Ash branches are checked at each end pitch, together with special length
`max(b,D,Lclear/6,450 mm)`, amended 6db spacing and the h bound. The separate 6.3.5 rules
and strict link-only shear remain mandatory. **More effective shear legs cannot increase the
confinement area of one bar.** The supplied end regions must satisfy both length requirements.
The original numerical sample fields are unchanged; only the explicit new core/layout inputs
are added. Its 56 checks consume 44 distinct unverified records.

![Actual confinement failures despite passing shear](screenshots/beam-confinement/dark-1366x768-scale-1-beam-confinement-fail.png)

Old beam workspaces reopen with the eight new controls **blank**, not inferred. Their original
result/hash remains historical. Complete those inputs and rerun for the new result revision;
fresh standalone JSON also requires the confinement object. Saving an unchanged migrated view
preserves its historical result in workspace v3; entering new data invalidates old results.
There is still no generated flexural capacity, cover/fit/side-face steel, complete anchorage/lap,
deflection, automatic layout or full-member verdict.

## Column — what must be supplied

Gross/core **outer** dimensions, clear height, explicit externally established confinement h,
parallel-leg spacing and layout references/declarations; longitudinal-bar diameter extrema and
largest framing-beam bar; link steel test data; special/ordinary pitches and special lengths;
external shear-required **ONE-link-bar area** covering all selected pitches; external seismic
axial envelope and inflection/stiffness/discontinuity/footing conditions.

- For a single rectangular hoop, h must equal its longer outer dimension. Larger/complex
  arrangements require external cross-tie/overlap geometry. **The app does not infer mean h**,
  actual bar engagement, cross-tie-end orientations or a valid drawing from a checkbox.
- Both rectangular Ash expressions are checked against the area of **one bar**, not all legs
  added together. The synthetic Ø16 example provides `64π mm²`, not `128π mm²`.
- Amended special pitch uses 6 times the smallest longitudinal diameter; the replaced old
  quarter-dimension/100 mm list is not silently retained as normative. Applicable **IS 456 base
  tie pitch/diameter rules still apply**, as do external shear requirements.
- Ordinary pitch is bounded by both the seismic half-dimension rule and the base tie limit.
  Outside-middle-half contraflexure/stiffness variation requires full-height coverage based
  on external declarations; gaps remain failures. An absent ordinary region requires null.
- Discontinued stiff-member conditions refuse. Footing extension, when explicitly applicable,
  is a detailing subcheck, **not footing design**. Automatic h derivation remains blocked.

This does not generate column shear, longitudinal capacity/cage selection, slenderness,
second-order/stability, joint ties, cover/fire/spacing, splices or complete column design.

## Joint — what must be supplied

All X+/X−/Y+/Y− shaking cases: column-above/below **least nominal strengths across factored axial
combinations**, nominal beam strengths and signed externally calculated joint shear. Supply
both effective joint areas and an externally justified confined-face class, beam-bar diameters,
column dimensions, opposing-moment-sense/overstrength confirmations and references.

The required 1.25fy tensile basis is checked against the external force declaration; the supplied
force is **not multiplied again**. Joint concrete strength is `k sqrt(fck)` stress, not an area
mistakenly placed inside the stress expression. Required SCWB and joint shear checks remain
separate. No automatic roof waiver, gravity-column reassignment, slab participation or resizing.

**Request automatic joint width** reaches a null/TODO_VERIFY record and produces no result.
Supplying an external effective area enables only a **check on that supplied area**, not approval
of its geometry. Likewise, sums of independent column minima are an explicit potentially
conservative external basis, not proof of coincident frame actions.

## Samples, provenance and assistant limits

| Synthetic example | Returned checks | Unverified records actually used |
|---|---:|---:|
| Beam, including supplied 7.6 confinement | 56 | 44 |
| Column | 24 | 28 |
| Joint | 10 | 5 |

Counts vary with explicit applicability and grade. The catalogue has **237 records: 230 numeric
and seven missing, all unverified**. Every run retains its consumed records and the full catalogue
digest. A new catalogue changes **new-run** fingerprints even for unchanged older tools; archived
EQ26 files and historical hashes are never rewritten to hide that evolution.

Optional Ollama may copy other explicitly quoted observations with matching units or select
existing result references. **All M4 confirmations, grade/class choices, applicability/null,
nominal capacities, effective h/areas, shear-required one-bar area and basis factors are
manual-only. All fields in the new beam confinement group are manual-only.** The assistant
cannot supply these even from a literal quoted prompt. It cannot
run, resize or approve a design. Rendered result guides preserve the explicit comparator and
all failed checks. Protocol tests are not live-model or 4 GB acceptance.

## What completion still requires

Full M4 requires sourced/verified capacity/action generation, complete beam/column shear and
confinement applicability, anchorage/splice/joint tie and actual layout verification. The building
model, loads, validated 3D/modal/seismic analysis, member envelopes, slabs/footings/stairs,
automatic bars/BBS and construction exports remain unfinished. Full M2/M3 and independent
engineering/current-code, physical-DPI, clean-machine/live-model and release gates remain open.
