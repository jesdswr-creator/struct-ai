# DRAFT — column-to-pad bearing and continued-bar subchecks

> **DRAFT: must be reviewed and sealed by a licensed structural engineer.**
> **UNVERIFIED CODE CONSTANTS USED: 11**

**Draft bearing/straight continued-bar subchecks pass. Not complete column, connection or foundation design; read the external drawing prerequisites.**

**Calculation:** SAMPLE — continued-bar axial transfer; full-stress straight anchorage
**Status:** `DRAFT_TRANSFER_SUBCHECKS_PASS` — NOT COMPLETE CONNECTION/FOUNDATION DESIGN.
**Engine / method:** `0.0.1` / `axial-continued-bars-full-stress-draft-v1`
**Result SHA-256:** `1d1c5c57a9a3cd32442b66ba1f445e79d8e21bcd4f2657bd7af53a51eab85e50`
**Code-data SHA-256:** `9001a92a524dec780312f22560185a5295aae7b20f20f4bb2e2e3aa55c47e604`

## Scope and required external drawing checks

- Concentric axial compression, centred rectangular column and uniform unbundled straight deformed bars continuous into the pad ONLY. No moment, lateral/uplift action, separate dowels, laps, hooks/bends, mechanical anchors, pedestal or seismic connection approval. All bars must meet the entered embedment, not an average.
- The centred square pad must cover the entire column footprint; neither geometry nor bearing enhancement is assumed. Both supported and supporting concrete bearing are checked; NO supporting-area enhancement is credited. Minimum interface area/count remain required when concrete bearing alone suffices. Compression steel uses sourced 0.67 fy, not the biaxial Puz steel coefficient or a tension-yield capacity.
- Straight compression development uses full nominal fy/1.15, never a reduced stress from excess-force/Pu or assumed arriving column force sharing. This is conservative and may fail examples that rely on reduced stress or bent anchorage.
- Actual layout, continuity, cover/clearance around bottom mats, tie restraint and drawing validity are EXTERNAL prerequisites, not verified by a checkbox/reference. The depth bound alone does not prove bars fit the drawing. No column cage, splice confinement, durability/serviceability or construction/BBS layout is designed.
- This is not a combined pad/connection approval. Soil, settlement, pad flexure/shear and building reactions are not recalculated here. If copied load/material/geometry changes, rerun the pad and every affected check independently.
- Public-source numeric records remain UNVERIFIED; no controlled-current-edition, scan-image or licensed-engineer verification is claimed.

## Explicit inputs — no inferred project facts

```json
{
  "calculation_label": "SAMPLE — continued-bar axial transfer; full-stress straight anchorage",
  "source_basis": "PUBLIC_TEACHING_DRAFT",
  "acknowledge_unverified": true,
  "operation": "FOOTING_TRANSFER",
  "column": {
    "width_x_mm": 400.0,
    "depth_y_mm": 400.0,
    "concrete_grade": "M20",
    "factored_compression_kn": 2250.0,
    "reaction_reference": "SAMPLE — NPTEL L29 P2 explicit factored reaction"
  },
  "pad": {
    "concrete_grade": "M20",
    "square_width_mm": 2600.0,
    "thickness_mm": 850.0,
    "bottom_cover_mm": 50.0
  },
  "bars": {
    "steel_grade": "Fe415",
    "diameter_mm": 20.0,
    "count": 12,
    "straight_embedment_mm": 760.0
  },
  "straight_continuous_axial_scope_confirmed": true,
  "external_drawing_reference": "SAMPLE — synthetic straight continuation; NOT a drawing",
  "scope": "AXIAL_COMPRESSION_STRAIGHT_UNIFORM_CONTINUED_BARS_NO_LAPS_BENDS_OR_SEISMIC"
}
```

## Returned quantities

| Quantity | Value | Units | Basis |
|---|---:|---|---|
| loaded_area_mm2 | 160000 | mm² | gross loaded rectangular column area; no enhancement |
| column_bearing_capacity_kn | 1440 | kN | 34.4; supported column |
| pad_bearing_capacity_kn | 1440 | kN | 34.4; unenhanced supporting pad |
| controlling_bearing_capacity_kn | 1440 | kN | smaller member bearing |
| excess_force_kn | 810 | kN | 34.4.1; nonnegative Pu minus smaller bearing |
| compression_steel_stress_n_mm2 | 278.05000000000001 | N/mm² | NPTEL L29: 0.67 fy |
| force_required_steel_mm2 | 2913.1451177845711 | mm² | excess axial force / compression credit |
| minimum_steel_mm2 | 800 | mm² | 34.4.3; interface minimum even if excess=0 |
| required_steel_mm2 | 2913.1451177845711 | mm² | larger force or interface minimum |
| provided_steel_mm2 | 3769.9111843077517 | mm² | actual uniform continued bar count/diameter |
| provided_steel_capacity_kn | 1048.2238047967705 | kN | 0.67 fy times actual area |
| full_design_bar_stress_n_mm2 | 360.86956521739131 | N/mm² | nominal fy/gamma_m, no reduction |
| compression_bond_stress_n_mm2 | 2.3999999999999999 | N/mm² | 26.2.1.1; deformed/compression factors |
| required_straight_development_length_mm | 751.81159420289862 | mm | 26.2; full stress |
| maximum_straight_embedment_mm | 800 | mm | pad depth minus bottom cover |

## Returned checks

Minima use required/provided. Literal demand <= capacity determines each check; rounding does not change its verdict. A material force bound does not waive anchorage.

| Check | Outcome | Demand | Capacity | Ratio | Units | Clause |
|---|---|---:|---:|---:|---|---|
| Excess axial force through continued steel | PASS | 810 | 1048.2238047967705 | 0.77273574239906018 | kN | IS456 34.4.1; NPTEL L29 compression credit |
| Minimum continued steel at interface | PASS | 800 | 3769.9111843077517 | 0.21220659078919379 | mm² | IS456 34.4.3 |
| Minimum continued bar count | PASS | 4 | 12 | 0.33333333333333331 | bars | IS456 34.4.3 |
| Full-stress straight compression development | PASS | 751.81159420289862 | 760 | 0.98922578184591925 | mm | IS456 34.4.2 / 26.2.1 / 26.2.2.2 |
| Straight embedment within pad cover | PASS | 760 | 800 | 0.94999999999999996 | mm | SUPPLIED PHYSICAL DEPTH / IS456 26.4 |
| Pad base cover | PASS | 50 | 50 | 1 | mm | IS456 26.4.1 / 26.4.2.2; not full durability |
| Supported-column concrete share | PASS | 1440 | 1440 | 1 | kN | IS456 34.4 / 34.4.1 |
| Supporting-pad concrete share | PASS | 1440 | 1440 | 1 | kN | IS456 34.4 / 34.4.1; no bearing enhancement |
| Material axial transfer bound | PASS | 2250 | 2488.2238047967703 | 0.90425949452877785 | kN | IS456 34.4.1; anchorage and all other checks separate |

## Actual-use unverified code-data trace

| Identifier | Value | Units | Verified | Edition | Clause | Source / review note |
|---|---:|---|---|---|---|---|
| `is456_2000.beam_checks.bond.compression_multiplier` | 1.25 | 1 | False | IS 456:2000 (unverified public-source draft, NOT amendment-complete) | 26.2.1.1 | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l15.pdf §§6.15.2–3; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. Multiplier on bond stress, NOT a 25% length reduction. |
| `is456_2000.beam_checks.bond.deformed_multiplier` | 1.6 | 1 | False | IS 456:2000 (unverified public-source draft, NOT amendment-complete) | 26.2.1.1 | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l15.pdf §§6.15.2–3; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. IS 1786 deformed bars; multiplier on bond stress, NOT a 60% length reduction. |
| `is456_2000.beam_checks.bond.plain_tension.m20` | 1.2 | N/mm² | False | IS 456:2000 (unverified public-source draft, NOT amendment-complete) | 26.2.1.1 (N15 Table 6.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l15.pdf §§6.15.2–3; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification.  |
| `is456_2000.beam_checks.concrete.m20.strength` | 20.0 | N/mm² | False | IS 456:2000 (unverified public-source draft, NOT amendment-complete) | 40.2.1 / Table 19 grade heading | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf §§6.13.3–8; parsed text chunks 0–1, accessed 2026-11-27; UNVERIFIED public-draft transcription authorised by user; no controlled-code/visual verification. M40-and-above source column is restricted to M40 in this implementation. |
| `is456_2000.flexure.steel.fe415.yield_strength` | 415.0 | N/mm² | False | IS 456:2000, base-edition teaching interpretation; amendments NOT established | 38.1, Figure 23A (secondary N02 §1.2.4) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Only the explicitly selected representative cold-worked steel model is supported; no inferred TMT equivalence. |
| `is456_2000.flexure.steel.partial_factor` | 1.15 | 1 | False | IS 456:2000, base-edition teaching interpretation; amendments NOT established | 38.1(e) (secondary attribution N04) | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Use fy/1.15 throughout; do not mix in rounded 0.87fy. |
| `is456_2000.footing.cover_min` | 50.0 | mm | False | IS 456:2000, archive April 2007 reprint including Amendments 1/2 — PUBLIC SOURCE DRAFT, not current-code verification | IS 456:2000 26.4.2.2 | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt ; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l28.pdf; Unverified numeric transcription from public OCR and secondary teaching material. No controlled edition, current amendment completeness or visual scan verification. Minimum only; project durability cover may be larger. |
| `is456_2000.footing_transfer.bearing_stress_factor` | 0.45 | 1 | False | IS 456:2000, archive April 2007 reprint including Amendments 1/2 — PUBLIC SOURCE DRAFT, not current-code verification | IS456 34.4 / 34.4.1 | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt ; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l29.pdf; UNVERIFIED numeric transcription from actually reread public OCR and NPTEL parsed text. No controlled edition, complete current-amendment or scan-image verification. Both supporting and supported members; this tool takes no supporting-area enhancement. |
| `is456_2000.footing_transfer.compression_steel_factor` | 0.67 | 1 | False | IS 456:2000, archive April 2007 reprint including Amendments 1/2 — PUBLIC SOURCE DRAFT, not current-code verification | IS456 34.4.1; NPTEL L29 Problem 2 alternative compression-transfer steel sizing | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt ; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l29.pdf; UNVERIFIED numeric transcription from actually reread public OCR and NPTEL parsed text. No controlled edition, complete current-amendment or scan-image verification. Secondary-source compression credit is explicitly 0.67 fy. Not the 0.75 fy biaxial Puz term or 0.87 fy tension credit. Applied conservatively to supplied continued compression bars; full nominal stress used separately for Ld. |
| `is456_2000.footing_transfer.interface_bar_count_min` | 4.0 | 1 | False | IS 456:2000, archive April 2007 reprint including Amendments 1/2 — PUBLIC SOURCE DRAFT, not current-code verification | IS456 34.4.3 | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt ; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l29.pdf; UNVERIFIED numeric transcription from actually reread public OCR and NPTEL parsed text. No controlled edition, complete current-amendment or scan-image verification. Minimum continued interface bar count, including when concrete bearing alone is adequate. |
| `is456_2000.footing_transfer.interface_steel_min_ratio` | 0.005 | 1 | False | IS 456:2000, archive April 2007 reprint including Amendments 1/2 — PUBLIC SOURCE DRAFT, not current-code verification | IS456 34.4.3 | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt ; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l29.pdf; UNVERIFIED numeric transcription from actually reread public OCR and NPTEL parsed text. No controlled edition, complete current-amendment or scan-image verification. Extended longitudinal reinforcement/interface minimum on gross supported-column area; dimensionless ratio, not percent. |

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
