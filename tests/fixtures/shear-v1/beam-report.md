# DRAFT — beam component checks

> **UNVERIFIED CODE CONSTANTS USED: 58**
> **PUBLIC TEACHING DRAFT: current amendments and code compliance are NOT established.**
> **DRAFT: must be reviewed and sealed by a licensed structural engineer.**

**Calculation:** SAMPLE shear — NOT a project design
**Operation:** `SHEAR_TORSION`
**Status:** `DRAFT_COMPONENT_CHECKS_PASS` — requested subchecks ONLY, not code compliance.
**Engine / method:** `0.0.1` / `beam-checks-draft-v1`
**Result SHA-256:** `dcaaf1e224d98a0686f5096b19af605eaaaffffc4fc84880005ad398d67f321a`
**Code-data SHA-256:** `9001a92a524dec780312f22560185a5295aae7b20f20f4bb2e2e3aa55c47e604`

## Explicit input (not a building model)

```json
{
  "calculation_label": "SAMPLE shear — NOT a project design",
  "source_basis": "PUBLIC_TEACHING_DRAFT",
  "acknowledge_unverified": true,
  "operation": "SHEAR_TORSION",
  "flexure": {
    "calculation_label": "SAMPLE supplied principal layer areas — NOT selected bars",
    "source_basis": "PUBLIC_TEACHING_DRAFT",
    "acknowledge_unverified": true,
    "method": "CONTINUOUS_STRAIN_COMPATIBILITY",
    "action_basis": "FACTORED_ULS",
    "geometry": {
      "web_width_mm": 300.0,
      "overall_depth_mm": 550.0,
      "top_centroid_from_top_mm": 50.0,
      "bottom_centroid_from_bottom_mm": 50.0,
      "flange": null
    },
    "materials": {
      "fck_n_mm2": 25.0,
      "steel_grade": "Fe415",
      "steel_curve": "REPRESENTATIVE_COLD_WORKED"
    },
    "factored_moment_kn_m": 80.0,
    "axial_force_kn": 0.0,
    "operation": "ASSESS",
    "reinforcement": {
      "top_mm2": 300.0,
      "bottom_mm2": 1500.0
    }
  },
  "factored_shear_kn": 120.0,
  "factored_torsion_kn_m": 0.0,
  "section_conditions": "UNIFORM_NO_AXIAL_NO_ENHANCEMENT_NO_CURTAILMENT",
  "critical_section_actions_confirmed": true,
  "longitudinal_anchorage_and_continuity_confirmed": true,
  "stirrups": {
    "steel_grade": "Fe415",
    "diameter_mm": 10.0,
    "effective_legs": 2,
    "spacing_mm": 150.0,
    "enclosure_and_anchorage_confirmed": true
  },
  "torsion_geometry": null,
  "side_faces": null
}
```

## Returned trace

| Quantity | Value | Units | Basis |
|---|---:|---|---|
| effective_depth | 500 | mm | active physical tension layer |
| tensile_steel_percentage | 1 | % | Table 19: 100Ast/(bw*d) |
| table19_lower_row | 1 | % | 40.2.1 / Table 19 |
| table19_upper_row | 1 | % | 40.2.1 / Table 19 |
| concrete_shear_strength | 0.64 | N/mm² | 40.2.1 / Table 19 |
| equivalent_shear | 120 | kN | 41.3.1; public-action units |
| stirrup_area | 157.07963267949 | mm² | geometry: effective_legs*pi*diameter²/4 |
| stirrup_input_yield | 415 | N/mm² | declared steel grade |
| stirrup_credited_yield | 415 | N/mm² | 40.4 / explicit fy ceiling |
| stirrup_design_stress | 361.05 | N/mm² | 40.4 / rounded 0.87 formula, not M1 law |
| torsion_equivalent_moment | 0 | kN m | 41.4.2 / uses overall D |
| primary_equivalent_moment | 80 | kN m | 41.4.2; conservative equivalent-moment policy for all nonzero torsion |

## Checks — no passing tolerance

Required minima are demand; supplied provisions are capacity. Display rounding never changes pass/fail.

| Check | Outcome | Demand | Capacity | Ratio | Units | Clause |
|---|---|---:|---:|---:|---|---|
| Maximum equivalent shear force (public units) | PASS | 120 | 465 | 0.258064516129032 | kN | 40.2.3 / 41.3.1 / Table 20; direct public-action comparison |
| Maximum equivalent shear stress | PASS | 0.8 | 3.1 | 0.258064516129032 | N/mm² | 40.2.3 / 41.3.1 / Table 20 |
| Minimum vertical stirrup rate | PASS | 0.332363938512671 | 1.0471975511966 | 0.317384182318694 | mm²/mm | 26.5.1.6 |
| Equivalent shear stirrup rate | PASS | 0.132945575405069 | 1.0471975511966 | 0.126953672927478 | mm²/mm | 40.4 / 41.4.3 |
| Vertical stirrup spacing | PASS | 150 | 300 | 0.5 | mm | 26.5.1.5 |
| Flexure 1 / Flexural moment | PASS | 80 | 235.701972357732 | 0.339411669744459 | kN m | IS 456:2000 38.1; integrated public-draft curve |
| Flexure 1 / Neutral-axis ductility limit | PASS | 163.117680732608 | 239.583333333333 | 0.680839015231754 | mm | IS 456:2000 38.1(f); strain-derived, unrounded |
| Flexure 1 / Minimum tensile strain | PASS | 0.00380434782608696 | 0.00722845072428846 | 0.52630196582843 | 1 | IS 456:2000 38.1(f); public draft |
| Flexure 1 / Minimum principal tension steel | PASS | 307.228915662651 | 1500 | 0.204819277108434 | mm² | IS 456:2000 26.5.1.1(a); public draft |
| Flexure 1 / Maximum tension steel (overall D) | PASS | 1500 | 6600 | 0.227272727272727 | mm² | IS 456:2000 26.5.1.1(b); public draft |
| Flexure 1 / Maximum opposite-layer steel (overall D) | PASS | 300 | 6600 | 0.0454545454545455 | mm² | IS 456:2000 26.5.1.2; public draft |
| Flexure 1 / Numerical axial equilibrium (not utilisation) | PASS | 3.43425199389458e-08 | 0.000541304347826087 | 6.34440127386147e-05 | N | M1 numerical force-balance budget; not an IS-code tolerance |

## Nested M1 forward evaluations

Physical principal areas are assessed separately at each returned equivalent moment; side-face steel is not credited. Full child payloads are in JSON.
- Flexure 1: `DRAFT_SECTION_CHECKS_PASS`; result SHA-256 `36b24d31b79a25f39029f706cd0bb3b39f5a6e58b53bc5bac7a3ce83195a42fd`.

## Limitations and human review

- One caller-confirmed critical station, uniform depth, no axial action, enhancement or curtailment; no IS 13920 capacity design.
- Torsion: rectangular two-legged closed cage only; equivalent-moment and transverse-torsion checks are retained for every nonzero torsion, even below tau_c.
- M1 principal-layer checks do not credit side-face steel; all cage, continuity and anchorage confirmations remain caller responsibilities.
- No bar selection, crack control, fire, full anchorage, service deflection or complete-member approval is performed by this operation.
- Only requested component checks; NOT a complete member, building or reinforcement schedule.

## Actual-use unverified code-data trace

The complete selected shear column/row axis is consumed to validate interpolation; unused grade columns and missing unrequested routes are not included.

| Identifier | Value | Units | Verified | Clause | Source / review note |
|---|---:|---|---|---|---|
| `is456_2000.beam_checks.concrete.m25.strength` | 25.0 | N/mm² | False | 40.2.1 / Table 19 grade heading | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. M40-and-above source column is restricted to M40 in this implementation. |
| `is456_2000.beam_checks.shear.maximum_credited_fy` | 415.0 | N/mm² | False | 40.4 / 26.5.1.6 | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. Explicit ceiling, original supplied grade is retained and ceiling is reported. |
| `is456_2000.beam_checks.shear.maximum_spacing` | 300.0 | mm | False | 26.5.1.5 | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.maximum_spacing_depth_factor` | 0.75 | 1 | False | 26.5.1.5 | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. Vertical stirrups only. |
| `is456_2000.beam_checks.shear.minimum_stress` | 0.4 | N/mm² | False | 26.5.1.6 | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. No minor-member exemption. |
| `is456_2000.beam_checks.shear.table19.p00.m25` | 0.29 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p00.percent` | 0.15 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. First row applies at and below this percentage. |
| `is456_2000.beam_checks.shear.table19.p01.m25` | 0.36 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p01.percent` | 0.25 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p02.m25` | 0.49 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p02.percent` | 0.5 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p03.m25` | 0.57 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p03.percent` | 0.75 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p04.m25` | 0.64 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p04.percent` | 1.0 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p05.m25` | 0.7 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p05.percent` | 1.25 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p06.m25` | 0.74 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p06.percent` | 1.5 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p07.m25` | 0.78 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p07.percent` | 1.75 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p08.m25` | 0.82 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p08.percent` | 2.0 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p09.m25` | 0.85 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p09.percent` | 2.25 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p10.m25` | 0.88 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p10.percent` | 2.5 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p11.m25` | 0.9 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p11.percent` | 2.75 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p12.m25` | 0.92 | N/mm² | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.shear.table19.p12.percent` | 3.0 | % | False | 40.2.1 / Table 19 (N13 Table 6.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. Last row applies at and above this percentage. |
| `is456_2000.beam_checks.shear.table20.m25` | 3.1 | N/mm² | False | 40.2.3 / Table 20 (N13 Table 6.2) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.side_face.depth_without_torsion` | 750.0 | mm | False | 26.5.1.3 | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l16.pdf §§6.16.6–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. Strictly exceeds threshold. |
| `is456_2000.beam_checks.steel.design_stress_factor` | 0.87 | 1 | False | 40.4 / 26.5.1.6 / 41.4.3 | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. Rounded code-formula stress factor, NOT substituted into M1 fy/1.15. |
| `is456_2000.flexure.annex_g.centroid_factor` | 0.42 | 1 | False | Annex G-1.1 / 38.1 (secondary N04 §3.4.5 Eqs.3.12–3.13) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. REFERENCE COMPARISON ONLY, not substituted for the integrated-curve centroid. |
| `is456_2000.flexure.annex_g.resultant_factor` | 0.36 | 1 | False | Annex G-1.1 / 38.1 (secondary N04 §3.4.5 Eq.3.9) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. REFERENCE COMPARISON ONLY. Derive k=a*r*(1-b*r); not used as the integrated-curve concrete resultant. |
| `is456_2000.flexure.concrete.peak_stress_factor` | 0.446 | 1 | False | 38.1(c), Figures 21/22 (secondary attribution N04) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Explicit NPTEL rounded 0.446 convention, not 0.67/1.5 or Annex G flange factor 0.45. The calculation is labelled accordingly. |
| `is456_2000.flexure.concrete.plateau_strain` | 0.002 | 1 | False | 38.1(c), Figures 21/22 (secondary attribution N04) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification.  |
| `is456_2000.flexure.concrete.ultimate_strain` | 0.0035 | 1 | False | 38.1(b) (secondary attribution N04) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification.  |
| `is456_2000.flexure.reinforcement.maximum_compression_ratio` | 0.04 | 1 | False | 26.5.1.2 (secondary N08 §4.8.5.1) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m4l8.pdf §§4.8.3–4.8.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Apply to bw times overall D, NOT effective d. Use web width for flanged members; secondary cross-check: https://limitstatelessons.blogspot.com/2015/10/Deflection-control-preliminary-dimensions-of-flanged-beams-T-beams.html items 5/6, parsed text reviewed 2026-11-27. No practical hanger-bar minimum is promoted to a code requirement. |
| `is456_2000.flexure.reinforcement.maximum_tension_ratio` | 0.04 | 1 | False | 26.5.1.1(b) (secondary N08 §4.8.5.2) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m4l8.pdf §§4.8.3–4.8.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Apply to bw times overall D, NOT effective d. Use web width for flanged members; secondary cross-check: https://limitstatelessons.blogspot.com/2015/10/Deflection-control-preliminary-dimensions-of-flanged-beams-T-beams.html items 5/6, parsed text reviewed 2026-11-27. No practical hanger-bar minimum is promoted to a code requirement. |
| `is456_2000.flexure.reinforcement.minimum_tension_factor` | 0.85 | N/mm² | False | 26.5.1.1(a) (secondary N08 §4.8.5.2) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m4l8.pdf §§4.8.3–4.8.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Use web width for flanged members; secondary cross-check: https://limitstatelessons.blogspot.com/2015/10/Deflection-control-preliminary-dimensions-of-flanged-beams-T-beams.html items 5/6, parsed text reviewed 2026-11-27. No practical hanger-bar minimum is promoted to a code requirement. |
| `is456_2000.flexure.steel.curve.p1.plastic_strain` | 0.0 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p1.stress_ratio` | 0.8 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p2.plastic_strain` | 0.0001 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p2.stress_ratio` | 0.85 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p3.plastic_strain` | 0.0003 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p3.stress_ratio` | 0.9 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p4.plastic_strain` | 0.0007 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p4.stress_ratio` | 0.95 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p5.plastic_strain` | 0.001 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p5.stress_ratio` | 0.975 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p6.plastic_strain` | 0.002 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p6.stress_ratio` | 1.0 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.elastic_modulus` | 200000.0 | N/mm² | False | 38.1(f), Es in the strain condition (value from secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification.  |
| `is456_2000.flexure.steel.fe415.yield_strength` | 415.0 | N/mm² | False | 38.1, Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Only the explicitly selected representative cold-worked steel model is supported; no inferred TMT equivalence. |
| `is456_2000.flexure.steel.minimum_plastic_tension_strain` | 0.002 | 1 | False | 38.1(f) (secondary attribution N04) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Use the stated minimum strain inequality, not the contradictory teaching answer key. Neutral-axis limit is derived, not the rounded 0.48/0.46 table. |
| `is456_2000.flexure.steel.partial_factor` | 1.15 | 1 | False | 38.1(e) (secondary attribution N04) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Use fy/1.15 throughout; do not mix in rounded 0.87fy. |

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
