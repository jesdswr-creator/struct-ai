# M4 component subchecks — amended public-source draft basis

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

This increment is **not complete M4, complete member design, current-code compliance or a building
engine**. It checks explicitly supplied components. External nominal capacities, analyses,
material certificates, joint effective areas/confinement classifications and complex cross-tie
geometry remain external prerequisites, not facts this software has independently established.
No previous M2, M3, building or clean-Windows acceptance gate is waived. EQ26 is an older,
non-normative example retained only as an informal sanity check; its unresolved mismatch is not a
code-based acceptance gate and must not be used to tune values away from adopted IS provisions.

## 1. Source adoption and remaining ambiguities

The [stage plan](../M4_STAGE_PLAN.md) preceded engineering implementation. At that earlier
checkpoint the following were read as text/OCR or parsed PDF, **not visually verified scan
images**. Selected user-supplied scans and the amended link figure were visually inspected
later; the limited comparison and remaining gaps are in the
[uploaded-standards review](../UPLOADED_STANDARDS_REVIEW.md):

- [IS 13920:2016 base PDF](https://archive.org/download/gov.in.is.13920.2016/IS13920%3A2016.pdf)
  and [OCR](https://archive.org/download/gov.in.is.13920.2016/IS13920%3A2016_djvu.txt), particularly
  clauses 4–7.6 and 9.1. The original clause 8 is renumbered by Amendment 1.
- [Amendment 1, September 2017](https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.1%3A2017.pdf)
  and its separate OCR: hooks, beam spacing, column aspect ratio, column axial-force basis in
  SCWB, **replacement of the entire special-spacing list**, renumbering and construction joints.
- [Amendment 2, November 2020](https://archive.org/download/gov.in.is.13920.2016/zIS13920Amd.2%3A2020.pdf)
  and its separate OCR: steel test requirements, left-sway signs, seismic axial envelope,
  clause 7.6 application and corrected joint stress/area terminology.
- [Archive item metadata](https://archive.org/metadata/gov.in.is.13920.2016) lists these amendments.
  Reaffirmation and archive listings **do not prove complete current amendment coverage**.
- [IS 456 archive OCR](https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt), printed
  pp. 47–49: beam compression-bar restraint, general tie diameter/pitch and reinforcement.
  Identifies the April 2007 reprint including Amendments 1 and 2, not a controlled current copy.
- [NPTEL column lesson 21](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf),
  §10.21.9: base ties. The 6 mm minimum is explicitly sourced to this teaching text; damaged
  primary OCR renders it as 16 mm. This discrepancy is recorded, not described as a legible
  primary-cell verification. Seismic minima are checked separately. Earlier M1/M2 data retain
  their original teaching-source provenance; they are not relabelled as amended/verified.
- [Confinement review](https://www.staadpro.com/wp-content/uploads/2021/02/review-of-special-confining-links-in-column.pdf)
  corroborates both rectangular Ash branches and discusses h ambiguities. Its suggested
  averaging/ACI substitutions and construction-spacing choices are **not adopted**.
- [IITGN-WB EQ06](https://www.iitk.ac.in/nicee/IITGN-WB/EQ06.pdf) includes **proposed as well as
  existing** provisions. Proposed changes are not silently treated as adopted Indian Standard
  values; this is not an independent numerical acceptance oracle for the present increment.

Only cited factual numeric data and original explanations are redistributed, not code prose,
scans or full PDFs. Required unknown records are null/TODO_VERIFY and raise `MissingCodeValue`.

### Explicit decisions

1. **Beam rho denominator is bD**: clause 4 defines rho/rho_min/rho_max against gross section area.
   Both the base PDF parse and OCR support this. Teaching examples using bd are not substituted.
2. Beam end links use **min(d/4, 6db, 100 mm)** under Amendment 1, not the old 8db. Use minimum
   supplied effective depth for strength/spacing and **maximum** supplied depth for the 2d zone.
3. Closed-loop hooks are exactly 135°, with tail max(8 times link diameter, 75 mm). Both angle
   bounds are returned; a 180° input is not silently accepted as satisfying a 135° closed hook.
   Separate cross-tie-end orientation remains an external drawing declaration.
4. Amendment 1 replaces all of 7.6.1(b) by **6 times the smallest longitudinal diameter**.
   Do not reinsert the old d/4 and 100 mm caps as normative. **IS 456 base tie rules still apply**,
   and shear can govern. This distinction is independently regression-tested.
5. Rectangular confinement Ash is the area of **one bar forming a link**, not a sum of legs.
   Both `0.18 s h fck/fy (Ag/Ak − 1)` and `0.05 s h fck/fy` branches are checked. Nominal steel
   grade is credited, not measured product overstrength. Overall outer core area is used.
6. The model requires a single rectangular hoop's supplied h to equal its larger outer-core
   dimension; complex cross-tied/overlapping layouts require an **externally established h** and
   reference. No mean pitch is generated, and automatic h derivation hits a null missing-data
   record. The interaction between this model restriction and the amended figure's apparent
   restrained-bar-centre dimensions needs independent interpretation; see below.
7. The printed/amended effective-joint-width expression/figure remains ambiguous for automatic
   derivation. Automatic width is blocked. The joint tool checks a **supplied external area and
   supplied shear**; its PASS is not approval of the external area or confined-face class.
8. SCWB uses **at least** 1.4 times the beam sum (inclusive). Beam link-only shear and joint shear
   capacity must **exceed** demand (strict). `DuctileCheck` extends `CheckResult` with explicit
   `LE` or `LT`; unchanged old CheckResult payloads remain inclusive with their original shape.
   Equality with ratio 1 fails for LT. No epsilon, inflated capacity or rounded verdict is used.

### Unresolved amended Figure 10 measurement issue

Visual inspection of the supplied Amendment 1 Figure 10 shows `h′c` and `B′c` dimension lines
apparently passing through restrained longitudinal-bar centres, with the figure stating that h
is the larger of these dimensions. Amendment 1 also adds those labels to the 7.4.2(c) cross-tie
condition, while 7.4.2(b) separately addresses centre-to-centre parallel-leg spacing. The base
8.1(c)(2), renumbered 7.6.1(c)(2), describes h for confinement using the longer rectangular-link
dimension measured to its **outer face** and uses the overall outer core for `Ak` even with
cross-ties. These measurements must not be treated as automatically identical.

The present simple-hoop model enforces `h = max(outer core dimensions)`. The column route
also refuses a no-cross-tie declaration if an outer-core dimension exceeds 300 mm, rather than
calculating the figure's labelled dimensions from a bar layout. That outer-dimension restriction
may reject layouts whose apparent bar-centre or link-centre dimensions are under the threshold;
it is a software restriction, not a validated equivalence to the amended figure. The model
accepts a user-supplied maximum parallel-leg spacing and declarations but does **not** derive or
verify the bar/cross-tie topology. A larger outer-face h can also increase the calculated Ash,
but no general conservatism or compliance of the whole arrangement is asserted. Independent
engineering interpretation is needed to reconcile the figure and text, define the relevant
measurement points and decide the correct trigger and h for each topology. Until then the
numerical restrictions and calculations are unchanged and uncertified; their reported passes
are not detailing approval.

## 2. Registry and archived-result compatibility

- `is13920_2016/data/ductile_draft.json`: **52 records = 49 numeric + 3 missing**.
- `is456_2000/data/transverse_draft.json`: **4 numeric records** for base tie pitch and diameter.
- Combined inventory: **237 records = 230 numeric + 7 null, all unverified**.
- Global data digest: `7bc6000ab67ed2f597d1044608937d7d719b058e9537069c6b105b67d996c859`.
- Required metadata on every cell: value, clause, edition, units, verified=false,
  verified_by=null, source and review note. Unknown/current-amended routes do not fall back.

The standard synthetic examples consume **44 beam / 28 column / 5 joint** distinct unverified
records; actual usage varies with explicit applicability/steel grade. The displayed warning is
always **`UNVERIFIED CODE CONSTANTS USED: N`**, based on consumption, not the inventory count.

The registry digest covers **all** catalogues, not just consumed records. Adding these files
therefore changes the digest and result hash of a **new** old-tool run. Old EQ26/column evidence
and its hashes are never rewritten. Tests compare **every non-digest result field and every
used record** with archived runs. Replaying the old uniform example against the exact old
catalogues reproduces the original **entire** result and hash. Fresh workspace saves store
fresh metadata; reopening an old file remains historical until rerun.

## 3. Bounded calculations

### Beam tool

Uniform rectangular, centred narrow beam, one bar diameter per physical face throughout, no
splices/construction joints, no torsion or potential interior hinge. Both end counts plus explicit
minimum/maximum all-station counts are required; contradictory envelopes or diameters refuse.
This is not a generated bar layout. M25–M40 is a software domain, not an exposure approval.

Return material-test, geometric eligibility, full-length minimum count/diameter, per-face
minimum/maximum/continuity and bottom/top support-area checks. Required rho_min is
`0.24 sqrt(fck)/fy`; rho_max is 0.025; continuity is a quarter of the larger support-top area.
All empirical numbers are read from source records, not embedded engineering constants.

With external nominal strengths and **unfactored simply-supported** D/L reactions:

- Right hinge contribution = `1.4 (MA_sag + MB_hog) / Lclear`.
- Left hinge contribution = `1.4 (MA_hog + MB_sag) / Lclear`.
- Right end shears = `(GA − right, GB + right)`.
- **Corrected left end shears** = `(GA + left, GB − left)`.
- `GA, GB = 1.2 (D + L)` at the respective ends. Signs remain in the trace.
- End magnitudes are enveloped with the supplied linear-analysis end envelopes. The larger of
  both end envelopes and the **external all-station linear envelope** is applied conservatively
  in **every** supplied link region. The declared downward-only gravity loading makes plastic
  gravity-shear extrema occur at the ends; uplift/distributed force reversals are not supported.
- Link-only capacity is `0.87 min(fy,415) Asv d_min / s`, with **no concrete, bent-up or inclined
  contribution**. Table 20 is a separate maximum-force limit, not added concrete capacity.
- IS 456 minimum link rate, base compression-bar tie diameter/pitch, and applicable general
  spacing bounds are retained. They are not lost just because seismic subchecks were added.
- Close-zone length/spacing, first-link distance, remaining spacing, hook angle/tail are checked.
  If declared close regions cover the entire span, remaining spacing must be explicitly null;
  no imaginary remaining region or ignored extraneous value is assessed.

A failed axial-class check means clause 6 is inapplicable and clause 7 design is required, not
permission to use a beam PASS. Fresh beam runs now also require the explicitly supplied 7.6
geometry described below. No full anchorage/curtailment, cover, bar-fit, side-face steel,
deflection, flexure calculation or complete member acceptance is included.
The preferred b/D proportion in 6.1.1 is not made an unconditional mandatory code failure.

### Beam 7.6 continuation — required in fresh beam runs

[Pre-implementation plan](../BEAM_CONFINEMENT_PLAN.md) ·
[Independent/source/UI verification](../evidence/beam-confinement/README.md).

The base 8.1(a/c), renumbered 7.6.1, and both amendments were re-read. Amendment 1's opening
sentence edit does not remove the explicit beam application in Amendment 2's 7.6 introduction.
This limited route checks a uniform supplied rectangular outer core and one externally
established effective h/layout at both ends. All hoops/cross-ties must explicitly use the entered
link diameter; bar engagement and hook anchorage remain external confirmations, not a drawing.

- `lo = max(b, D, Lclear/6, 450 mm)` at both ends, independently of the existing `2d_max` zone.
  With only one supplied end region, its length must meet **both**; the combined requirement is
  returned, never silently substituted for the supplied length.
- Amended 7.6 spacing is `6 * smallest longitudinal diameter`. The separate 6.3.5 limit remains
  `min(d_min/4, 6db, 100 mm)`; passing the former cannot waive the latter.
- At **each actual entered end spacing**, check both `0.18 s h fck/fy (Ag/Ak - 1)` and
  `0.05 s h fck/fy` against `pi * link_diameter² / 4`: **one bar, not summed shear legs**.
  Use nominal link grade; the IS456 shear-strength ceiling remains confined to the shear check.
- `Ak` is overall outer core area even with cross-ties. Core dimensions must be strictly inside
  the section and accommodate the bar diameter. A single hoop cannot claim a shortened h;
  externally supplied h still must satisfy its sourced 300 mm bound. Auto-h refuses.
- Both confinement and the separate strict link-only shear requirements must pass. No concrete
  shear credit, area summation, rounding tolerance, automatic resizing or column-only
  full-height/footing provision is imported into this beam route.

The six already-sourced `column.confinement_*` records cite **7.6**, which also applies to beams.
They are reused without changing their identifiers, metadata or bytes; the entire catalogue
and its digest remain unchanged. No additional numerical constant is transcribed here.

Fresh beam results use `ductile-beam-confinement-amendments-1-2-draft-v2` and 78 editable controls;
column/joint results retain their exact original revision/hash. An actual pre-change beam result
and v2 workspace are archived as test fixtures. Old inputs/results are never rewritten: they
remain readable historical records. New beam workspace v3 exposes eight **blank** additional
controls. A fresh run refuses until all required new data/confirmations are explicitly supplied.
Old standalone input JSON without confinement refuses rather than inserting default geometry.

Synthetic beam arithmetic: `Ak=119600 mm²`, external `h=260 mm`, `s=100 mm`, M25/Fe415;
core branch `1778400/24817 mm²`, floor branch `6500/83 mm²`, provided `25*pi mm²`.
`lo=1000 mm` is longer than the existing `2d_max=920 mm`. Increasing only h to 300 mm gives
**four failed area checks while all shear checks still pass**. Increasing only span to 9000 mm
requires 1500 mm at each end; the entered 1000 mm zones fail. These are arithmetic fixtures,
not independently validated physical cages, capacities or certificates.

### Column transverse tool

Return minimum dimension/aspect, seismic axial limit, link diameter (including base quarter of
largest longitudinal bar), parallel leg spacing, sourced h bound, special/ordinary spacing,
special length, **both** confinement area branches, external shear-required single-bar area,
hooks and optional footing extension. Ordinary pitch is the lesser of the seismic half-dimension
limit and base IS 456 pitch; the latter is checked in special regions as well.

Special length is `max(larger lateral dimension, Hclear/6, 450 mm)`. Outside-middle-half
contraflexure or significant stiffness variation requires full-height special coverage based on
**external declarations**. Two end lengths must meet/overlap; a central gap remains a failure.
When no ordinary region exists, ordinary spacing must be null. Footing extension is explicit
and conditional; this does not design the footing. Discontinued-stiff-member conditions refuse
because extension beyond the discontinuity/development length is not implemented.

External shear-required Ash must cover all selected spacings. No column shear equation,
longitudinal capacity/percentages, splices, joint ties, actual cross-tie engagements, fire/cover,
slenderness, P-delta or frame validity is established by this transverse tool.

### Joint supplied-strength tool

All four X+/X−/Y+/Y− cases are mandatory. Each supplies column-above/below minima over all
factored axial combinations, nominal beam capacities and signed horizontal joint shear. Beam
presence must be consistent across signs, and claimed confined-face counts cannot exceed
available beams. Opposing moment senses, nominal capacity basis, external areas/class and
external overstrength calculation are manual confirmations with references.

Compare `1.4 ΣMb <= ΣMc`. Separately, compare `abs(Vj) < k sqrt(fck) Aej` with force-unit conversion,
where k = 1.5 / 1.2 / 1.0 for the explicitly declared class. Stress is returned as `abs(Vj)/Aej`;
pass/fail is done directly in public force units so conversion cannot hide equality/overload.
The entered tensile-stress factor must match sourced 1.25; this is a basis check, **not** a second
multiplication of the supplied force. Joint dimension parallel to each beam is checked under
9.1.3. Other column geometry/member rules remain separate column-tool responsibilities.

There is no automatic area, joint shear, flexural capacity, slab participation, joint tie/anchorage,
roof waiver, gravity-column reassignment or resizing. A failed SCWB direction stays failed.
Summing independent above/below minima can be conservative; coincidence is not invented.

## 4. Verification and self-review

`tests/ductile_reference.py` imports no production kernel/registry/unit helpers. It uses rational
coefficients and kN,m force equilibrium, reduced exact confinement fractions, independent circle
areas and explicit source stress expressions. Its fixtures are **synthetic external declarations**,
not certified physical flexural capacities, real material tests or project drawings.

Hand example checks:

| Calculation | Independent value |
|---|---:|
| Beam GA / GB | 60 / 78 kN |
| Right / left hinge shear | 126 / 133 kN |
| Right A/B; corrected left A/B | −66 / 204; 193 / −55 kN |
| Full-span bound, applied to every region | 204 kN |
| Minimum / maximum per-face area, bD basis | 360 / 3750 mm² |
| Required close length with d_min=450, d_max=460 | 920 mm, NOT 900 mm |
| Column core-ratio confinement branch | 10500/83 mm² |
| Column minimum confinement branch | 3750/83 mm² |
| Provided Ø16 single-bar area | 64π mm², NOT 128π |
| Joint stress for four faces / M25 | 7.5 N/mm² |
| External areas 150000 / 180000 mm²: capacities | 1125 / 1350 kN |
| X+ SCWB required column sum | 812 kN·m; equality is inclusive |

Tests include asymmetric sign/reaction/strength sweeps, all supported grades and confined-face
classes, exact and next-float boundaries, complete null/missing/wrong-unit refusals, material
upper **and** lower limits, hook geometry, both Ash branches, full-height gaps, conditional null
regions, all four SCWB failures, no double-overstrength, immutable input, determinism, strict
JSON/model/report integrity and unchanged archived EQ26 discrepancies.

Self-review caught that ordinary half-dimension spacing alone could pass a 400 mm pitch in a
1000 mm column, and that 8/10 mm link minima alone omitted the base quarter-bar condition for
Ø50 bars. The beam compression-bar base pitch was also missing. Three **regression-first failing
tests** are retained in `docs/evidence/m4/base-tie-red.txt`; the source-backed base rules corrected
the implementation, **not the expectations**. No M1/M2/M3 numerical outputs were changed.

A first report test found that the external-evidence marker was not equally explicit for beams;
the report heading was corrected. Early style checks were not green until line wrapping and
format corrections completed. No incomplete local test run is described as final acceptance.
The final implementation/evidence and native UI gates are recorded in the milestone report.

## 5. Remaining acceptance

This is a useful **component increment**, not closure of M4. Complete member actions/capacities,
column shear generation, full anchorage/lap/joint tie design and actual geometry verification are
still absent. Supplied beam confinement arithmetic is implemented, not automatic layout design
or independent verification of the entered h/core. Full-building modelling, loads, seismic/3D/modal/combination/
envelope generation, slabs/footings/stairs, schedules/BBS and construction deliverables remain
unfinished. Building service still refuses; the existing stubs remain unimplemented.

No physical-screen/DPI, no-Python clean-machine, live Ollama/30-prompt or licensed-engineer
acceptance is inferred from deterministic tests or offscreen native widget captures.
