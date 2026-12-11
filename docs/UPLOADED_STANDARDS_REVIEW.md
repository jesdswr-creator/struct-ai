# User-supplied standards — bounded review and remaining gates

This is a **partial software/source comparison**, not a controlled-edition certification,
complete clause-by-clause review, project adoption decision or structural-engineering approval.
The supplied scans are not redistributed with the repository or bundle. Hashes below identify
exact user-supplied files; a hash establishes neither authenticity nor legal applicability.
All catalogue records remain **unverified**. The source documents and this application must be
independently reviewed by the responsible structural engineer before use.

**Normative basis:** calculations must follow the applicable project-adopted IS editions,
amendments, local requirements and approved design basis. `EQ26.pdf` is an older worked example
used only as an informal secondary sanity check; it is not a governing standard and cannot
override an IS provision. An EQ26 mismatch is not an acceptance gate for code-based work. If an
applicable IS provision is missing or ambiguous, keep that route explicitly limited or blocked;
do not infer the rule from EQ26.

## Material supplied

The PDF-page numbers below count pages in the supplied files, not the page numbers printed on
them. The files were inspected for edition/amendment information and relevant provisions; this
inventory does **not** imply every page was audited.

| User-supplied file | SHA-256 | Observed content and important gaps |
|---|---|---|
| `IS1893_Part1_2016.pdf` | `b46eca6d221d3dd8c7b68010d5529608a585027b863ddc7cf95d41605a224e75` | IS 1893 Part 1:2016; scans of Amendments 1:2017 and 2:2020 are appended. |
| `zIS1893_Part1Amd.1_2017.pdf` | `3bef9c5deff4e2c98fe2de78c9f5bad07957d646144a40b2834f02979da4bcc4` | Separate Amendment 1:2017. |
| `zIS1893_Part1Amd.2_2020.pdf` | `963215500781e71ae79e51fff4087d780c9ba9110c11ee718d999438038980e0` | Separate Amendment 2:2020. |
| `IS13920_2016.pdf` | `7fb28f817712ccf5caad281ad22cf6193a50476b100da05b8c2f226a82bf21d4` | IS 13920:2016; scans of Amendments 1:2017 and 2:2020 are appended. |
| `zIS13920Amd.1_2017.pdf` | `8b06f2fb0a87496a75cffe2fa447b61b717cae152c1054a1f6a98765a49e912d` | Separate Amendment 1:2017. |
| `zIS13920Amd.2_2020.pdf` | `dafbf674f2ae63f0ec34243e46958c186630c81cc1e567550d3cb845801462f4` | Separate Amendment 2:2020. |
| `is.456.2000.pdf` | `13d8a479c84f76d7c08b5df550b6bcfb87131785e306f42bc2faae1d91537b6b` | April 2007 reprint includes Amendments 1 and 2; Amendments 3–6 were not supplied. |
| `is.875.1.1987.pdf` | `6ba643bd16cd48d7802bddf2ccedd57d01205f6bff0da37996234a83b02cdce1` | Part 1:1987 with Amendment 1:1997; the listed 2026 edition was not supplied. |
| `is.875.2.1987.pdf` | `20644aeec274c61cb65743a6f53fbc1cb4b71f9fde52e30645a62e7080c31b4e` | Part 2:1987 with Amendment 1:2006; public metadata about amendment count conflicts. |
| `is.875.3.2015.pdf` | `9489437e1d8272ef0fe6da67c0010df061493ed8055ad44c5540a8b811d643e5` | Part 3:2015 with Amendment 1:2016; listed Amendment 2:2020 was not supplied. |
| `is.875.5.1987.pdf` | `ba86f7dfe54ed9ff7dd6f74f0148259a0c4dcc41737b338699cef5367e67e783` | Part 5:1987 with Amendment 1:2006; special-load/combinations coverage is incomplete. |
| `1762423704_IS 16700 - 2023.pdf` | `fbbd67b25af21c079274681feb3659bcb5c2c383ae5f3c643d931edeed6b90f5` | IS 16700:2023; listed Amendment 1:2025 was not supplied. |
| `EQ26.pdf` | `7b4351e8c9883ed7029b6cfce083339e385c2a97ced0b3c1f426ab2ba06aae92` | Historical worked example, not a governing standard or proof of a current building design. |

For IS 1893 and IS 13920, extracted text on the appended amendment pages matched the
corresponding separate files page by page. This is a text comparison, **not** a byte-for-byte
identity or an independent audit of the scans. Glyph extraction from the base seismic PDFs is
unreliable for equations and figures, so key pages and the amended column-link figure were
also visually inspected. Other sections were not exhaustively checked. Public status/listing
observations and their access limitations are in [the BIS access record](research/OFFICIAL_BIS_ACCESS.md).

## Comparison with the implementation

### IS 1893 (Part 1):2016 — isolated spectrum and weights

- PDF pages 11–12 were visually checked for 6.4.2, the two 5%-damped horizontal spectrum
  expressions and zone factors. The separately supplied amendments were inspected for changes
  to 6.4.2; none were identified there. This is **not** a full seismic amendment review.
- The new, separately confirmed draft tool calculates two user-selected periods' ordinates and
  `Ah = Z I (Sa/g)/(2 R)` only. Nineteen new records are unverified. It uses the static plateau
  for equivalent-static input and the short-period ramp for response-spectrum input. At printed
  branch equalities, it refuses the calculation rather than invent an interpretation; adjacent
  rounded printed expressions are not silently smoothed. Software bounds are `0 < T ≤ 100 s`
  and `0 < I, R ≤ 20`; they are resource bounds, not code eligibility limits.
- The user supplies method, zone, soil, importance and response factors and both periods. The
  program does not establish any of them, determine method eligibility, generate periods from a
  building, account for site-specific/embedded-base spectra, or perform modal response-spectrum
  analysis. It does **not** apply minimum base shear or transfer a load to a frame.
- For a synthetic response-spectrum fixture with soil II, zone V, `I=1.2`, `R=5`, and X/Y
  periods 0.05/1.0 s, the independently worked ordinates are 1.75/1.36 and raw coefficients
  0.0756/0.058752. This is arithmetic evidence, not project validation.
- The existing separate weight tool's floor fractions, roof omission and partition minimum
  were compared with 7.3–7.4 and Table 10 on PDF pages 22–23. Actual allocation, fixed equipment,
  partition and other special loads remain external project responsibilities. The tool does not
  establish completeness or automatically apply any weight to the frame.
- Clause 7.2.2 and Table 7 (PDF pages 19 and 21), together with Amendment 1's cross-reference
  in 7.5, call for a minimum lateral-force provision. Its precise application alongside static,
  dynamic, tall-building and project-specific requirements still needs independent interpretation;
  the spectrum tool deliberately does not assert that the raw coefficient satisfies it. Other
  missing steps include method screening, accidental torsion, vertical shaking, modal combination,
  minimum modal mass/missing mass, dynamic force scaling and code drift checks.
- The separate modal mechanics primitive takes user-supplied inertia factors and masses. It
  does not automatically apply the RC cracked-section factors discussed in 6.4.3.1 or turn modes
  into earthquake actions. Those manual inputs must not be mistaken for code selections.

#### Native spectrum workflow

In **Loads & seismic → Draft horizontal spectrum ordinates**, enter a basis note, explicitly
select the method/soil/zone, and enter I, R and the X/Y periods in seconds. Review and confirm
the scope, then calculate. The report identifies the two branches and the exact records used.
Save JSON and/or export the readable report to **new** files. Editing any input clears the
result and confirmation; reopening a validated result restores inputs only, with confirmation
cleared and a fresh calculation required. A result hash detects changes, not authorship,
engineering approval or maliciously coordinated re-creation. Nothing is automatically copied
to the separate weight, force-arithmetic or frame forms.

### IS 13920:2016 — supplied component checks

The existing draft component implementation was compared selectively with the supplied base
PDF pages 9–15 and Amendments 1/2, including beam/column link spacing and hooks, column geometry,
strong-column/weak-beam basis, confinement branches and joint shear. The existing draft already
uses the amended beam end-spacing factor, the revised closed-link hook tail, the amended column
aspect/axial checks, both rectangular confinement branches and amended joint-shear factors.
No new independent professional verification is asserted. In particular:

- Amendment 1's Figure 10 appears to dimension `h′c`/`B′c` through restrained-bar centres and
  calls h the larger value; the 7.6 confinement text describes an outer-face measurement. The
  current single-hoop model instead requires h to equal the larger outer-core dimension and
  the column tool refuses an outer-core dimension over 300 mm without declared cross-ties or
  overlapping links. Those restrictions may be more restrictive than the figure's apparent
  centre-based measurements; equivalence and complex topology require independent engineering
  interpretation. The software does not derive effective h or independently verify physical
  bar restraint or hook details. A declared arrangement is not a checked drawing; see the
  detailed [measurement issue](research/M4_DRAFT_DESIGN_BASIS.md#unresolved-amended-figure-10-measurement-issue).
- Column shear design, full anchorage/splices, joint reinforcement and complete member or
  building design remain unavailable. Existing checks and external declarations must not be
  presented as comprehensive ductile detailing. See [M4 draft basis](research/M4_DRAFT_DESIGN_BASIS.md).

### IS 456:2000 — selected footing and base-detail checks

Visually inspected the supplied reprint's Amendment 1 page (PDF page 12) and base pages 78 and
85. Amendment 1 clarifies the soil/pile distinction in the one-way critical section and corrects
the base tie-diameter minimum. The current square-pad implementation uses the soil-only `d`
section, a 300–1000 mm restricted depth range, the unenhanced deep solid-slab factor, and the
half-Table-20 solid-slab maximum check. Two-way punching remains a separate check. These are
bounded comparisons, not an approval of the footing design or of later amendments. IS 456
Amendments 3–6 and a complete review remain necessary; current-code requests remain blocked.
See [footing basis](research/SQUARE_FOOTING_DRAFT_BASIS.md) and [shear scope](M2_BEAM_CHECKS.md).

### IS 875 and IS 16700 — remaining implementation gaps

- The IS 875 catalogue is empty. Unit-weight tables, occupancy loads, wind, snow, special loads
  and complete load combinations are not implemented. Existing directional factor templates are
  a bounded subset based on independently supplied actions, not a complete code combination set.
- IS 16700:2023 6.3 and Table 4 (PDF page 9) identify height-dependent minimum base-shear
  coefficients, with interpolation for intermediate height. The 2025 amendment and project
  adoption are unresolved; the application implements neither this tall-building provision nor
  tall-building analysis/design. Its separate modal model is not a substitute.
- EQ26 is a historical worked example based on earlier code editions, retained only as an
  optional, informal sanity check. The Table 27 combination-12 mismatch is documented in the
  [diagnostic](research/EQ26_TABLE27_DIAGNOSTIC.md); it is an example-reproduction discrepancy,
  not a governing requirement, code-compliance gate, or target for tuning calculations. SP 16
  Chart 44 could help investigate that specific example if exact reproduction is desired, but it
  does not replace the adopted IS provisions.

## Software verification checkpoint

The hosted [Windows workflow for source commit `ec2c2fa`](https://github.com/jesdswr-creator/struct-ai/actions/runs/48548176632)
completed successfully: **2,843 tests**, lint and actual frozen-versus-source desktop/frame
comparisons, including the new spectrum result and report. Its
[unsigned Windows draft bundle](https://github.com/jesdswr-creator/struct-ai/actions/runs/48548176632/artifacts/16406764738)
is an expiring CI artifact, not a signed release or clean-machine, physical-DPI or engineering
acceptance. GitHub metadata lists the artifact at 66,205,327 bytes, expiring
`2026-12-17T13:01:08Z`. Its build log reported an unresolved
`api-ms-win-shcore-scaling-l1-1-1.dll` dependency of Qt's `qdirect2d.dll`; the hosted frozen tests
passed, but that warning and behavior on other machines remain to be investigated. The artifact
payload could not be independently inspected here: `gh run download` returned EOF while fetching
it. Therefore no claim is made about uploaded PDFs or scratch paths inside the frozen bundle.

The refusal diagnostic's nested `limit` label changed from
`maximum_without_cross_ties_mm` to `software_maximum_outer_side_without_cross_ties_mm` on
`ec2c2fa`. The new name makes clear that this is a software scope guard, not a code-defined
maximum outer side. The generic error envelope still has its `limit` field, but the nested label
is not a documented stable schema and no in-repository consumer reads it; no legacy alias is
emitted. External clients that parsed the earlier nested name must adjust.

On source commit `ec2c2fa`, the Linux offscreen `tools/check.py` gate passed **2,843 tests**,
Ruff and formatting. Source-only frame/spectrum smoke and section-desktop smoke also passed;
the latter exercised 50 cases and 167 exported files. No local frozen/source comparison was
made by these source-only smoke runs. This sandbox used a test-only native bridge whose EGL/GL
calls abort; it is not a physical graphics or installed-desktop acceptance test. A fresh wheel
and source distribution both included the spectrum catalogue; archive inspection found none of
the 13 uploaded PDFs by SHA-256 and no private-standards or scratch-native paths. The scans and
the test bridge are not shipped.

## Next review inputs

Obtain the project authority's adopted IS editions, local requirements and complete amendments;
particularly IS 456 Amendments 3–6, IS 875 Part 3 Amendment 2:2020 and IS 16700:2023 Amendment
1:2025. Establish whether the project adopts IS 875 Part 1:1987 or the listed 2026 revision and
obtain the applicable text. SP 16 Chart 44 is only an optional supporting reference if the old
EQ26 example is to be reproduced or used as a secondary sanity check; it is not a substitute for
the governing IS basis. Additional standards may also be required for the actual site and
structural system. Do not change `verified` flags merely because a scan or passing software test
exists.
