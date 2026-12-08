# M3 draft design basis — supplied short rectangular column sections

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

This is an implementation and self-review record, **not verified/current Indian Standard
compliance, a complete column design, or building-design acceptance**. The user authorised
public-source numerical draft transcription and asked for independent review before supplying
project samples. Those later samples do not replace the checks recorded here.

## 1. Sources actually examined

| Reference | Retrieved material and use | Important qualification |
|---|---|---|
| [IA item](https://archive.org/details/gov.in.is.456.2000) and [IS 456 OCR](https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt) | Parsed text around printed pp. 41–42, 48 and 69–71: short-column classification, minimum eccentricity, longitudinal requirements, strain assumptions and load contour | OCR identifies an April 2007 reprint including Amendments 1 and 2. Item-level amendment metadata does not establish a complete current amendment set. Text contains obvious recognition errors; scan images and a controlled current copy have NOT been verified. |
| [NPTEL lesson 21](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf) | Column classification, restrained unsupported-length bound, reinforcement and strain regimes | Secondary teaching material, not current-code authority. Its 4% discussion is not substituted for the base-code 6% outside-lap maximum. |
| [NPTEL lesson 22](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l22.pdf) | Distinguishes axial member shortcut from strain-compatible resistance | The rounded 0.446 concrete convention and the 39.3 shortcut are NOT silently substituted for the declared column model. |
| [NPTEL lesson 23](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l23.pdf) | Neutral axis inside/outside section, strain fulcrum, analytical subtraction of a parabolic wedge | Equations were independently derived for the adopted precision. SP16 coefficients/charts were NOT digitised. One later refetch failed; a subsequent chunk containing the wedge derivation was retrieved successfully. |
| [NPTEL lesson 26](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf) | Same-Pu uniaxial capacities, approximate biaxial load contour and separate minimum-eccentricity cases | Rounded exponent formula/table entries, a missing factor in parsed equation 10.59's second line, axis-label inconsistencies and chart/example arithmetic are NOT exact numerical oracles. |

These are factual numerical transcriptions plus original explanations, not reproduced code
prose. Public availability, repeated retrieval and automated tests do not make a record verified.
The canonical IA URL redirected to different archive mirrors during research; the source
identifier is the archive item, not a claim that a mirror is a controlled edition.

### Rejected shortcuts and ambiguous provisions

- Both effective-length/lateral-dimension ratios must be **strictly less than 12**. An informal
  teaching paraphrase using less-than-or-equal is not adopted. Equality is refused.
- The **6% base-section** maximum and **4% lap-zone recommendation** are different provisions.
  The present input admits only `OUTSIDE_LAP_ZONE`; it does not approve lap or seismic detailing.
- The 39.3 reduced axial-member equation has an eccentricity condition. It is not the zero-moment
  endpoint of the strain curve and is not automatically used here.
- `Puz = 0.45 fck Ac + 0.75 fy Asc` normalises the exponent; it is **not** the allowable axial
  load. The omitted `fck` in a secondary parsed rearrangement would be dimensionally wrong.
- Alpha is interpolated exactly between the sourced endpoints. The secondary rounded
  `0.67 + 1.67 Pu/Puz` and rounded intermediate table entries are not adopted.
- The lesson-26 chart values 226.1/171.6 kN·m are not used to tune expected answers. Chart
  interpolation, rounding, precision and cage interpretation differ. SP16 is not an independent
  acceptance source for this increment.
- Advice to ignore column shear/interior-column moments is not adopted. Those checks remain
  explicitly unavailable, not assumed unnecessary.
- IA fire-cover/maximum-crack-spacing table layout remains ambiguous. M2 fire, crack-spacing
  and deflection-chart routes are **still blocked**. No new IS 13920:2016 or seismic values were
  transcribed. Earlier IS 13920:1993 teaching material is not a substitute for the 2016 edition.

## 2. Data provenance

`struct_ai/codes/is456_2000/data/columns_draft.json` adds **22 scalar records**, each with value,
clause, edition, units, source, `verified=false`, `verified_by=null` and a verification note.
At the M3 checkpoint the entire inventory was **181 records: 177 numeric and 4 null, all
unverified**. Later increments brought the [current catalogue](../CODE_RECORD_REVIEW.md) to
257 unverified records without changing this historical checkpoint.

M3 checkpoint data digest:
`182f5cd70facd992e854d33db6ce1e52b40df932230299d9bb895c886175d3f2`.

| Group | Numerical draft data | Clauses |
|---|---|---|
| Concrete | 0.67 in-situ factor; 1.5 partial factor; plateau 0.002; bending 0.0035; axial 0.002; least-strain multiplier 0.75 | 36.4.2; 38.1; Fig. 21; 39.1 |
| Short/restraint scope | strict slenderness threshold 12; restrained unsupported-length factor 60 | 25.1.2; 25.3.1 |
| Minimum eccentricity | length divisor 500; lateral-dimension divisor 30; minimum 20 mm | 25.4; 39.2 |
| Biaxial contour | Puz factors 0.45 and 0.75; load-ratio endpoints 0.2/0.8; alpha endpoints 1/2 | 39.6 |
| Longitudinal subchecks | minimum 0.008 and maximum 0.06 of gross area; diameter ≥12 mm; rectangular count ≥4; periphery centre spacing ≤300 mm | 26.5.3.1(a,c,d,g) |

The column calculation additionally consumes existing representative-steel records: **38
unverified records actually used** in the recorded cases. The visible warning is exactly
`UNVERIFIED CODE CONSTANTS USED: 38`. Required missing values raise `MissingCodeValue`.
A request for `CURRENT_AMENDED_CODE` remains blocked by the null amendment-review record.

The four null routes remain current-amendment review, fire Table 16A, maximum crack-spacing
Table 15 and deflection-chart factors. See [complete audit](../evidence/columns/code-audit.json).
Software resolutions, solver tolerances and schema transport bounds are explicitly **not code
constants** or permissions to accept otherwise unsupported geometry/actions.

## 3. Explicit model, coordinates and units

- One supplied rectangular section with a symmetric uniform-diameter perimeter cage. Face
  counts include corners; total bars are `2 nx + 2 ny - 4`, each corner counted once.
  Bar-centre offsets are not nominal cover. Physical overlap/crossing is refused, but full
  clear-spacing, ties, durability, laps and confinement are not checked.
- Positive Pu is compression. Width is local x, depth local y. Positive Mx compresses +y;
  positive My compresses +x. Symmetry permits reflection of either moment sign; signed inputs
  are retained. This is not yet a validated frame-to-section axis mapping.
- Inputs give unsupported length, both effective lengths and an external calculation reference.
  No k factor, restraint adequacy, frame stability or second-order action is inferred.
- Internal section integration: **N, mm, N/mm²**. Service actions/plot points: **kN, kN·m**.
  Production conversions use the shared `units.py` only.
- Plane sections, unconfined concrete, zero concrete tension, discrete steel at its centroid.
  The declared representative cold-worked Fe415/Fe500 curve is not an inferred TMT product law.

Let q = D/x for the axis being evaluated. The upper/lower strains are:

- q = 0: uniform compression, both strains equal the sourced axial strain;
- 0 < q ≤ 1: `eh = eu / [1 + k(1 - q)]`, `el = eh(1 - q)`;
- q > 1: `eh = eu`, `el = eu(1 - q)`.

Here eu and k come from the code records, not report/UI literals. The all-compression condition
is `eh + k el = eu`. Concrete peak stress is **(0.67/1.5) fck**. For positive strain below the
plateau, stress is `peak r(2-r)` with r=strain/plateau; above it, stress is the peak. The existing
beam model's rounded **0.446** convention is unchanged and is not reused for arbitrary axial
strain integration.

`column_materials.py` splits the actual linear strain field at zero and plateau strain and
integrates midpoint-centred polynomials. This avoids subtracting large, nearly equal
antiderivatives in near-uniform compression. Each bar contributes
`Abar [steel_stress(e) - concrete_stress(e)]`: concrete displaced by steel is not counted twice.
Axial force and centroidal moment include concrete plus these net bar forces.

## 4. Same-Pu roots and checks

For each axis, solve axial equilibrium directly in q; **never interpolate a display curve**.
A bracket is expanded until it straddles the target, then bisected. Both bracket endpoints must
converge within `max(1e-6 N, P_uniform × 1e-11)`; at most 100 root iterations are allowed.
The smaller endpoint moment, residual, bracket width and iteration count are returned. This
numerical tolerance is not added to a structural capacity or used to turn a failed check into a
pass. Invalid ordering, failed convergence and zero/out-of-domain capacity cannot emit NaN or
an invented result. Pu at/above the uniform-compression endpoint is refused because positive
minimum-eccentricity resistance is unavailable there.

For each load case, compute `(abs(Mx)/Mx_capacity)^alpha + (abs(My)/My_capacity)^alpha` and check
against 1 without an acceptance allowance. The three explicit cases are:

1. actual signed actions, with magnitudes used for the symmetric cage;
2. X moment at least `Pu × max(l/500 + Dy/30, 20 mm)`, retaining actual Y;
3. Y moment at least `Pu × max(l/500 + bx/30, 20 mm)`, retaining actual X.

The two minimum eccentricities are not silently applied simultaneously. The longitudinal,
unsupported-length and two strict short-column subchecks are returned as `CheckResult` objects.
None certifies a complete member.

## 5. Important self-review finding: raw nonconvexity

A first 160-interval display check missed narrow nonconvex turns. An independent **1,600-point
hand-formula sweep** exposed them, including in a candidate passing ten-bar SAMPLE. The
original twelve-bar case and the missed ten-bar case are now fixed regression inputs:

- `tests/fixtures/column_nonconvex.json`;
- `tests/fixtures/column_coarse_sampling_counterexample.json`.

Both direct-mode runs now return **REVISE_SECTION**. Original raw capacities and independent
hand-point expectations have not been moved or inflated to get a pass. The ten-bar geometry
was not changed again after this finding; the packaged SAMPLE now **explicitly selects a
different, conservative method**. This is not evidence that the raw constitutive locus is convex.

Verification now uses a 640-interval internal q grid plus material-transition points and samples
on both sides (relative q offset 1e-4), independently of the 160-interval display grid. Repeated
transition coordinates within `1e-8 × max(1,q)` are merged to avoid zero-length edges. Signed
turning is the sine between adjacent edges after axis normalisation, including the closure join;
the **1e-12** roundoff threshold is unchanged as a strict numerical diagnostic. This new angular
measure is not numerically comparable to the earlier unnormalised edge-area metric.

In the ten-bar SAMPLE, X/Y verification has **781/748 positive-branch points** and raw minimum
signed-sine turns **−0.0026734772390694414 / −0.00313289996184986**. These are not rounding to
zero. The independently integrated fixed triplets in `test_column_domain.py` prove the missed
negative turns. Sampling is still not a universal proof for every possible input.

### Explicit conservative convex-domain option — software policy, NOT an IS-code factor

For each ordered positive-branch chord, write its affine moment bound `Li(P)=ai P+bi`. Intersect
**all inward half-planes** `|M| ≤ Li(P)`, not an outer convex hull. The positive boundary is
`g(P)=min_i Li(P)`, a concave piecewise-affine function; its signed domain is convex. Production
constructs the lower envelope using slope ordering/intersections. Tests use independent
Sutherland–Hodgman polygon clipping and hand-integrated points, a different construction.

At the **actual Pu**, used capacity is explicitly
`min(direct axial-root moment, g(Pu))`. Both quantities and the reduction are returned and
validated. This can only reduce the returned raw root; it never increases it. Selection is
required in the input, not defaulted, inferred by AI or switched automatically after failure.
Direct mode retains its failing numerical gate when raw nonconvexity is detected.

This is an inner restriction of the **sampled polygon**, not proof that every point of that
polygon lies within the exact continuous constitutive locus. That is why the actual-Pu direct
root remains mandatory. The full pointwise `min(raw(P),g(P))` locus is not claimed universally
convex. The plotted inner polygon uses a subset of genuine envelope vertices; connecting them
stays inside that polygon, but the plot is **not a design lookup chart** for another load case.
This preserves a usable, explicitly conservative section subcheck without asserting that the
original all-curve convexity acceptance criterion has been universally solved.

Direct mode returns 13 checks. Conservative mode returns 15, adding two explicit
used-capacity-not-greater-than-raw-root checks. Numerical convexity checks identify themselves
as software verification, **not an IS-code capacity limit**. Raw warnings remain visible even
when all explicitly selected conservative subchecks pass.

## 6. Independent verification actually executed

`tests/column_reference.py` imports **no production column or material implementation**. It
walks the cage perimeter separately, uses rational steel endpoints, and derives concrete force
and first moment by a different geometric route:

- neutral axis inside: `I0=peak x (17/21)`, `I1=peak x² (33/98)`;
- outside, k=x/D>1 and w=`[4/(7k-3)]²`:
  `I0=peak D [1-(4/21)w]`, `I1=peak D² [1/2-(8/49)w]`.

These fractions are derived integrations of the declared strain law, not additional recalled
code constants. Width multiplies I0/I1 to obtain force and first moment. Steel is added with
independently evaluated displacement correction.

For the fixed 300×500 mm, six Ø20, 50 mm-offset, M25/Fe415 reference cage:

| Axis | x/D | Independent P (kN) | Independent M (kN·m) |
|---|---:|---:|---:|
| X | 0.75 | 1285.352154164077 | 156.308967555199 |
| X | 1.6 | 2149.469922294603 | 26.856116822744 |
| X | infinity | 2271.431016992154 | 0 |
| Y | 0.75 | 1263.832862758874 | 96.712100462028 |
| Y | 1.6 | 2149.938880278864 | 15.727444335682 |
| Y | infinity | 2271.431016992154 | 0 |

The full 24-point comparison covers six x/D states, two axes and two steel grades. Maximum
observed absolute differences were **9.313225746154785e−10 N** and
**1.7974525690078735e−7 N·mm**. These compare the declared model, not a controlled-code oracle.

Additional executed tests include:

- independent **20,000-strip midpoint quadrature**, both strain regimes and both axes;
- independent **Illinois regula-falsi inversion in x**, not the production q bisection;
- exact alpha endpoints, minimum eccentricity with companion moments, load reversal and axis
  rotation, displacement correction, bar symmetry, endpoint/near-endpoint and slender refusals;
- missing-data/strict-type/model-tampering tests and deterministic hashes; sorted JSON keys
  cannot change either production or independent results. This regression exposed and fixed
  an insertion-order assumption in the independent perimeter helper; original expectations
  were not changed;
- independent inward polygon clipping, a synthetic notch that an unsafe hull would inflate,
  different geometries/cages/grades, and Hypothesis force/moment/no-inflation checks;
- actual Qt process, navigation, curve-source switching, failed-check display, save/reopen/rerun,
  cancellation/refusal, file integrity and service equality;
- manual-only method selection in the assistant and an actual HTTP-protocol-fixture guide that
  retains column numerical failures. This is not live model inference.

**Final local gate: 964 tests passed / 194.21 s, zero skips; Ruff and 139-file formatting PASS.**
The 128 dedicated column tests are supplemented by GUI/service/form/packaging tests. Separate
source gates passed 20 section-command paths, 17 desktop flows/61 files, nine assistant protocol
flows/eight semantic files and the real OpenSees diagnostic. [Evidence](../evidence/columns/README.md).

## 7. Limits and remaining acceptance

No automatic cage design, ties, column shear, cover/fire/durability, lap/anchorage/confinement,
slender/frame/P-delta analysis, IS 13920 detailing, strong-column/weak-beam or joint checks.
No building geometry/loads/combinations/3D/modal/seismic/envelopes/BBS/construction documents.
M2 gaps, full M3 raw-locus acceptance and later milestones remain open. The old published
`aa389c4` EXE contains no M3 column implementation. Actual native Windows builds **ad347ae**
and **099ef0e** passed all 964 tests and frozen solver/section/desktop/assistant comparisons
and captures. The separately published 099ef0e artifact repeated those gates before upload.
This evidence is not inherited from an earlier clean-machine report and does not close any
of the engineering or human-acceptance limits above. [Exact record](../evidence/columns/README.md).

This self-review deliberately found and preserved failures. It cannot promise perfection,
current-code compliance or safety of an unreviewed real building.
