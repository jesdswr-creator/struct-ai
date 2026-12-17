# Code record self-review — historical public-source comparison

**Result: 257 of 257 records match the separate historical-reference transcription on the
specific checks below. This is not controlled-current-standard verification, professional
approval, or proof that a calculation correctly applies a clause. All 257 records remain
UNVERIFIED.** The user asked for self-review; the code values and their verification flags
were not changed to make a test pass.

The later [seismic weight/factor increment](SEISMIC_WEIGHT_COMBINATION_PLAN.md) adds ten
unverified records, the [spectrum increment](UPLOADED_STANDARDS_REVIEW.md) adds 19 more, and
M5 adds nine Table 18 factors plus one missing-current-amendment record. These additions are
**not covered by this historical comparison**. The current catalogue has 296 records (288
numeric/eight null) and a different global digest; earlier evidence remains unchanged.

## Exactly what was checked at the historical checkpoint

- Loaded the then-shipped records through `CodeRegistry`, with canonical catalogue digest
  `9001a92a524dec780312f22560185a5295aae7b20f20f4bb2e2e3aa55c47e604`.
  Inventory is **205 IS 456:2000** and **52 IS 13920:2016** records: **250 numeric,
  seven null**. IS 875 and IS 1893 had **no records at that checkpoint**; an empty namespace
  is not a verified code or an implemented load/seismic method.
- A separately maintained test reference in [`tests/source_review_oracle.py`](../tests/source_review_oracle.py)
  specifies a value, unit, clause-anchor substring and broad historical source group for
  every identifier. It includes the 13 Table 19 percentage rows and all 65 stress cells.
  Matching uses exact value/unit equality, presence of a clause substring and edition label,
  and unchanged unverified metadata. The source groups share sources with the original draft
  catalogues; this is **not independent controlled-edition evidence**, a visual verification
  of every page/cell, proof of units in every engineering formula, or a peer review.
- All seven null records were explicitly exercised: `require()` raises `MissingCodeValue`,
  so no missing number is substituted. Numerical equality of a null is only agreement that
  the value remains missing.
- [Record-level result and actual source metadata](evidence/code-review/record-comparison.json)
  provides the identifier, both values/units, clause anchor, historical source group and
  booleans for each of the 257 comparisons. A fresh comparison uses the full current
  catalogue digest but checks only those 257 historically reviewed identifiers. Recreate to a **new** path with
  `python tools/compare_source_records.py --output path/to/new-review.json` and run
  `python -m pytest tests/unit/test_source_record_review.py`. A digest is a change detector,
  not a signature, a correctness proof or evidence that the latest amendments apply.

| Record group | Records | Basis / qualification |
|---|---:|---|
| IS 456 flexure and applicability | 33 | I07, N02/N04/N08/N10 |
| IS 456 beam checks, including shear-table cells | 126 | I07, N13/N15/N16 |
| IS 456 columns | 22 | I07, N21/N26 |
| IS 456 axial pad, transfer, and transverse ties | 24 | I07, N21/N28/N29 |
| IS 13920 ductile components | 52 | D16 + A1 + A2, plus confinement discussion |
| **Total** | **257** | **All remain unverified** |

## Historical sources actually consulted

- **I07:** [public IS 456 OCR](https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt)
  identifies an April 2007 reprint including Amendments 1 and 2. It contains OCR errors.
  Text extracted from the [public PDF's amendment pages](https://archive.org/download/gov.in.is.456.2000/is.456.2000.pdf)
  identifies the 16-to-6 mm correction and a footing-section distinction discussed below;
  this has not been checked against a controlled scan. The [official BIS preview](https://www.services.bis.gov.in/tmp/SR456.pdf)
  establishes identity/scope but does not expose the numerical clauses required for a full review.
- The official BIS [IS 456 catalogue listing](https://standards.bis.gov.in/website/standard-details?encryptedId=eyJpdiI6InVIejZUOFI5V1Z5RXZMWEZGNnh4a1E9PSIsInZhbHVlIjoiZ1ZhcnlpWEFRVE00Q1dndk1Tc3lrQT09IiwibWFjIjoiYjAzMjg2ZDY3YWE0NzhkNGRlZDczYzI2ZGJiZTVkNThiNThlYmZmNTI3MDFmZTA0MzljNWM5Njg1ZWNmYjhhNiIsInRhZyI6IiJ9)
  lists Amendments 1–6, dated 2001, 2005, 2007, 2013, 2019 and 2024. The 2007 reprint
  alone therefore cannot establish the complete amendment basis of the shipped records.
- **D16/A1/A2:** public [IS 13920:2016](https://archive.org/download/gov.in.is.13920.2016/IS13920%3A2016.pdf),
  [Amendment 1](https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.1%3A2017.pdf)
  and [Amendment 2](https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.2%3A2020.pdf).
  Amendment 1 affects hook tails, beam link spacing, column aspect ratio and 7.6 numbering;
  Amendment 2 changes material, seismic axial and joint text. The official BIS
  [IS 13920 catalogue listing](https://standards.bis.gov.in/website/standard-details?encryptedId=eyJpdiI6InRCYlZBcFF5dW1wSXpsWTluR1NNOXc9PSIsInZhbHVlIjoiejYwQ2NBYlN6UHA0UXNHQlBBMkd6QT09IiwibWFjIjoiYWRmNGY3NTVkNTEzMmY4NTI4NjA2OWRjZTUwZDMwNjYxNWQ1MWQ2NDIxNWJmOWZjNjE2M2FlN2I2MDM5MjVkNyIsInRhZyI6IiJ9)
  lists Amendments 1 and 2 as 2017 and 2020. A catalogue listing is not a clause-by-clause
  review, evidence of project applicability or a substitute for the controlled documents.
- For future seismic work, the official [BIS IS 1893 (Part 1):2025 listing](https://standards.bis.gov.in/website/standard-details?encryptedId=eyJpdiI6ImxHTmF1cTMxa3N0enRNcVpFbi85c0E9PSIsInZhbHVlIjoiNjI1L1dVRUswVlphZkxNSTduWkQ4Zz09IiwibWFjIjoiZjY2MjFkY2VjZGJjNWEyYjk4OGIzYzZhZmU5MjdmODYxNjdhOTQyNzY4NjBlMWM5MmEwYTVjZWY4YzFmNTBlNSIsInRhZyI6IiJ9)
  labels that edition withdrawn on 5 March 2026. The separate [2016 listing](https://standards.bis.gov.in/website/standard-details?encryptedId=eyJpdiI6ImlIYjRXRitiNWlxS1ZmblgrVEdFN2c9PSIsInZhbHVlIjoieHdjSVdqdWs0VTJyaktOWkdPOTJkZz09IiwibWFjIjoiYTEwMmY4NTAzZWM3ZTBlYmZhOTVhNDJhZTQzZTQwZThjYmJmNWRkYTU2ZThlZjkyZTQ1NGFjZThiNjVkZmM4NSIsInRhZyI6IiJ9)
  currently displays the 2016 designation with a seventh-revision title, an apparent
  inconsistency. Neither page establishes the project-authority design basis. The app
  contained no IS 1893 constants or seismic implementation at that checkpoint.
- **N02/N04/N08/N10:** NPTEL lessons [2](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf),
  [4](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf),
  [8](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m4l8.pdf) and
  [10](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m5l10.pdf).
- **N13/N15/N16:** NPTEL [shear tables](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l13.pdf),
  [bond](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l15.pdf) and
  [torsion](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m6l16.pdf).
- **N21/N26/N28/N29:** NPTEL [column geometry/reinforcement](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf),
  [biaxial columns](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf),
  [footing provisions](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l28.pdf)
  and [footing example](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l29.pdf).
  These are secondary historical teaching material, not the controlling standard.
- [Confinement discussion](https://www.staadpro.com/wp-content/uploads/2021/02/review-of-special-confining-links-in-column.pdf)
  corroborates two rectangular-link branches but discusses ambiguity in `h`; it is not an
  authoritative project interpretation. See the detailed [M4 basis](research/M4_DRAFT_DESIGN_BASIS.md).

Source groups in the comparison are broad **review leads**, not a claim that every grouped
source independently contains each item. Each catalogue entry retains its individual source
and review note. Further source and implementation assumptions are documented in the
[M1](research/M1_DRAFT_DESIGN_BASIS.md), [M2](research/M2_DRAFT_DESIGN_BASIS.md),
[M3](research/M3_DRAFT_DESIGN_BASIS.md), [M4](research/M4_DRAFT_DESIGN_BASIS.md) and
[footing](research/SQUARE_FOOTING_DRAFT_BASIS.md) bases.

## Issues that remain open

1. **Base tie minimum:** the public IS 456 base-text OCR renders “16 mm”, while NPTEL
   and the draft record say **6 mm**. Text extracted from the reprint's Amendment 1 page
   explicitly says to substitute 6 mm for 16 mm in clause 26.5.3.2(c)(2). This explains
   the historical difference more precisely than attributing it solely to OCR damage: the
   amendment must be read with the base text. The catalogue's older note remains an audit
   trail and predates this finding. A controlled current edition, later amendments and
   qualified review are still required; the record remains unverified.
2. **Confinement:** extraction of the 0.05 floor-branch equation is incomplete in the public
   PDF parse. It is corroborated by OCR/secondary discussion, not a verified controlled scan.
   The effective `h` for complex links and joint effective width remain null; externally
   declared simplified geometry is not proof of actual cages/joints.
3. **Bond and footings:** NPTEL bond prose on percent reduction in development length can
   conflict with the inverse-length equation. Use the declared stress multipliers rather than
   treating both as independent confirmation. Text extracted from Amendment 1 distinguishes
   one-way critical-section distances for soil and pile foundations; the draft pad tool is
   soil-only, and a controlled-page/context review remains necessary. Related results remain draft.
4. **Shear scope:** a publicly hosted, unverified transcription of
   [IS 456 Amendment 5](https://www.scribd.com/document/878123804/Is-456-Latest) indicates
   a slab maximum-shear distinction and special treatment of earthquake-loaded coupling
   beams in 40.2.3.1. The historical base text already distinguished solid-slab maximum
   shear; the draft soil-pad tool applies a half-Table-20 check. The old ordinary beam
   shear/torsion input did not explicitly classify the member or action content. This
   implementation now refuses slabs/strips, shear-wall coupling beams, earthquake actions
   and unknown classifications, rather than extrapolating ordinary-beam checks. These are
   caller declarations, not verified facts or an exhaustive applicability review; even a
   non-earthquake case may need separate seismic/system detailing. The transcription is not
   controlled code verification, and no catalogue values or flags were changed.
   [New guard and historical migration](M2_BEAM_CHECKS.md).
5. **Seven explicit missing routes:** current IS 456 amendment review; IS 13920 amendment review;
   fire-cover table; maximum crack spacing table; deflection-chart factors; derived confinement
   `h`; derived joint effective width. Their identifiers and refusal tests are in the record
   comparison. IS 875 remains empty; the later nine draft IS 1893 values do not create a
   current-code wind/seismic catalogue.
6. **Applicable edition and authority:** check the controlled standards, complete amendment
   history, local enforcement, seismic zoning and professional interpretation for the actual
   project. BIS labels the 2025 seismic Part 1 withdrawn, but its 2016 catalogue display also
   contains an apparent title/revision inconsistency; confirm the gazette and project-adopted
   basis rather than automatically selecting either edition. Do not replace the null routes or
   change `verified` flags on this evidence.

Software tests, this comparison and the new standalone mechanics experiment do not replace
independent structural-engineer review, and do not establish any building's safety.
