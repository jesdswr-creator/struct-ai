# M4 source-backed component increment — plan before implementation

**Historical first-increment plan.** The later [beam confinement continuation](BEAM_CONFINEMENT_PLAN.md)
extends the beam scope without erasing this original plan or its acceptance record.

The user asks to finish the balance of the application. This increment adds native **beam ductile
subchecks, rectangular-column transverse subchecks, and supplied joint-strength checks**.
It does **not** complete the full-building analysis/designer or certify complete M4 acceptance.
The existing M2/M3 gaps remain open; those models are not tuned. EQ26 Table 27/12 is retained
only as a historical example-specific sanity check, not a normative code-compliance gate.

## Source/edition gate

Reviewed Internet Archive base IS 13920:2016 plus **Amendment 1 (September 2017)** and
**Amendment 2 (November 2020)** as separately retrieved PDF parses and OCR. The archive describes
the base as reaffirmed 2021; this does not establish current completeness. Each adopted numeric
cell remains `verified:false`, `verified_by:null`, with value/clause/edition/units/source/review
note. Current-code requests fail on a new explicit null current-amendment-review record.
No verbatim code prose, scans or full PDFs are redistributed.

Important adoption rules:
- Do not use the old 6d/65 mm link tail, 8db beam spacing, 0.45 column aspect ratio, zero-Pu
  column SCWB capacity, or uncorrected same-sign sway equations.
- Amendment 1 replaces 7.6.1(b) with the 6db limit. Do not silently reintroduce the original
  quarter-dimension/100 mm limits as though the replacement retained them. The beam's separate
  6.3.5 limits still apply in its end zones. Literature **proposed** modifications are not adopted.
- Amendment 2 steel tests include both 1.15 and 1.25 ultimate/proof bounds and inclusive 14.5%
  elongation. Declared grade is not evidence of an actual product's ductility.
- The joint effective-width printed expression/figure is not sufficiently unambiguous for an
  automatic geometry derivation here. That route remains missing/null and refuses. A distinctly
  labelled check on **externally established effective area and joint shear** may be supported.
- Effective rectangular confinement-link dimension with cross-ties is an **external input**,
  not an inferred mean bar pitch or a generated cage. The external calculation reference and
  restraint/anchorage declarations remain required; a subcheck is not a drawing validation.

## Explicit planned contracts (no project defaults)

1. **Ductile beam subchecks:** rectangular uniform member, M25–M40 software domain, named
   externally established end strengths and linear-analysis/shear/gravity reactions. Both
   corrected sway directions and absolute envelope are retained; no concrete shear credit.
   Supplied longitudinal areas/counts/diameters at both faces and a declared minimum along the
   rest of the span, link-only shear, end-zone length/spacing, first-link offset, remaining
   spacing, hooks and geometry checks. No generated member actions, nominal flexure capacities,
   bar selection, complete anchorage/lap or 7.6 beam-confinement claim.
2. **Rectangular column transverse subchecks:** supplied seismic axial envelope and beam-bar
   diameter, gross/core geometry, explicit effective confinement-link dimension, supported
   closed-rectangular/cross-tie declarations, longitudinal diameter extrema and tie steel test.
   Geometry/aspect/stress, special length/area/spacing, ordinary spacing and footing extension.
   Inflection/stiffness/discontinuity declarations determine full-height requirements without
   pretending the analysis was performed. Column shear, longitudinal capacity and full cage
   topology remain separate, not silently approved.
3. **Joint checks:** four explicit shaking directions, externally established nominal beam sums
   and least column sums over all factored axial combinations, retaining 1.4 SCWB failures.
   Supplied joint forces must explicitly use the 1.25fy overstrength basis; effective areas and
   confinement classification require a reference. No automatic gravity-column reassignment,
   roof waiver, capacity generation, area derivation, slab participation or complete joint ties.
4. Where wording requires **strictly greater capacity**, use an explicit strict CheckResult
   subtype with the same fields plus a visible comparator. Equality fails without epsilon or
   numeric alteration. Existing CheckResult and archived uniform payloads stay readable.
5. All calculations enter through `services/engine_service.py`; new forms use strict schemas,
   start blank and support real workers/cancel, hash-bound save/reopen, Trace/JSON/export.
   Material confirmations, capacity/basis/geometry classifications remain manual-only for AI.

## File plan and gates

- `codes/is13920_2016/data/ductile_draft.json`: individual numeric provenance and missing gates.
- `design/ductile_models.py`, `design/ductile_detailing.py`: bounded typed inputs, deterministic
  source-consumed calculations, returned quantities and all checks, no clamp/default/resize.
- `reporting/ductile.py`, service/form/sample/workspace/assistant and existing desktop integration.
- Independent `tests/ductile_reference.py`; rational hand results, sign reversal/asymmetric ends,
  material threshold boundaries, strict equality/nextafter tests, missing and wrong units,
  confinement branch/spacing/area cases, false confirmation/scope/tamper refusals and determinism.
- Real new-tool UI, sample/empty/import/save/reopen/cancel/error and source/frozen smoke paths;
  capture/review actual light/dark/scaled widgets, retaining warnings and failures.
- Full pytest (no skips), Ruff/format/pip/diff gates; small green commits and honest milestone
  report before native build/publication. Existing signed/native acceptance does not transfer.

Adding normative records changes the global catalogue digest. Old stored results/hashes must
remain intact and readable; a **new** run must carry the **new** data digest/hash. Tests shall
compare all historical numeric outputs and used records unchanged, not rewrite archived results
or falsely keep a stale catalogue fingerprint. A separate legacy-data replay verifies exact old
hashes. This is provenance evolution, not permission to change engineering expectations.

## Source leads actually reviewed

- https://archive.org/metadata/gov.in.is.13920.2016
- https://archive.org/download/gov.in.is.13920.2016/IS13920%3A2016.pdf
- https://archive.org/download/gov.in.is.13920.2016/IS13920%3A2016_djvu.txt
- https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.1%3A2017.pdf
- https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.1%3A2017_djvu.txt
- https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.2%3A2020.pdf
- https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.2%3A2020_djvu.txt
- https://www.iitk.ac.in/nicee/IITGN-WB/EQ06.pdf — explanatory examples, **mixes existing and
  proposed provisions**; only identified existing-code arithmetic may be supplemental evidence.
- https://www.staadpro.com/wp-content/uploads/2021/02/review-of-special-confining-links-in-column.pdf
  — independent discussion of both rectangular confinement branches and ambiguity of h. Its
  recommended averaging, 100 mm construction minimum and ACI substitutions are **not adopted**.

The first source checkpoint restores all 670 baseline tracked blobs and the actual native Qt /
OpenSees runtime. **1,309 tests / 291.21 s, zero skips**, Ruff/147-file format/pip/diff PASS before
new engineering. Restoration is environment maintenance, not engineering progress.
