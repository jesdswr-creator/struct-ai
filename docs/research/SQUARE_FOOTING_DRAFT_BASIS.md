# Square-pad draft calculation basis and independent reference

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

This is a limited component calculation, not a soil investigation, complete foundation design,
seismic footing design, BuildingInput or a building reaction solver. See the
[pre-implementation plan](../SIMPLE_FOOTING_PLAN.md).

## Sources and uncertainty

The following describes the original source basis. Selected pages of a later user-supplied
reprint, including the Amendment 1 soil/pile distinction, were visually inspected as recorded
in the [uploaded-standards review](../UPLOADED_STANDARDS_REVIEW.md). Later amendments and
professional review remain missing.

1. [IS 456:2000 public archive OCR](https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt),
   April 2007 reprint including Amendments 1/2; fetched sections 19.2.1, 26.3/26.4/26.5.2,
   31.6.3, 34, 38 and 40. This is **not** confirmation of current amendment completeness.
2. [NPTEL, IIT Kharagpur, CE, Module 11 Lesson 28](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l28.pdf),
   sections on service/gross/net pressure and footing design considerations.
3. [NPTEL, Module 11 Lesson 29](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l29.pdf),
   Problem 2. Used for geometry, independent equations and a discrepancy comparison, **not** as
   an unquestioned acceptance oracle. No SP16 table is transcribed or required for these tests.

At the original checkpoint, primary OCR was damaged in the soil/pile one-way-shear sentence,
so the soil offset was corroborated with Lesson 28. Subsequent visual inspection of the supplied
April 2007 reprint's Amendment 1 (PDF page 12) confirmed its distinction: the one-way critical
section is at `d` for a footing on soil and `d/2` for a footing on piles. This tool supports the
soil case only; it does not implement a pile footing. This one-way distinction must not be
confused with the separately checked two-way punching perimeter. The additional 16 scalar
records retain their original clause, edition, units, source, `verified:false` and
`verified_by:null`. No copyrighted prose or scans are redistributed. Later amendments and a
controlled, independent professional review remain outstanding.

## Scope and required external facts

One square, uniform normal-weight RC pad on a level, dry, unsurcharged site, directly supporting
a centred rectangular column without a pedestal, positive concentric axial reaction envelopes
and full contact. One uniform unit weight applies to both original overburden and backfill;
layered/different weights need a separate foundation model. Both external service and factored reactions
are supplied at the top of the pad, including the supported column weight. The app does not
invent reactions, a 1.5 load factor, a soil capacity, a water table, an allowable-pressure increase,
a material grade, a cover, a report reference or a confirmation. Moments, lateral force, uplift,
groundwater and interaction with other foundations cannot be removed simply to fit the tool.

The user provides the geotechnical **allowable** pressure and its gross/net convention, dry soil
unit weight, founding depth and report reference. Gross/net conversion is not conversion of an
ultimate soil strength into an allowable value. An external geotechnical allowable value must be
applicable to the pad/depth/settlement situation; that applicability is not verified by a checkbox.

Selected thickness is restricted to 300–1000 mm: below that the thin-slab strength multiplier is
unimplemented; above that the additional thick-footing face reinforcement is unimplemented.
The entire interior punching perimeter must lie inside the pad. These are explicit refusals,
not zero demands or favourable omitted checks.

## Service pressure, actual weights and ULS pressure

Use consistent m and kN for geotechnical equilibrium. Write `A=B²`, column footprint `Ac`,
pad thickness `D`, founding depth `z`, dry soil weight density `gs`, and normal RC density `gc`.
The source-backed normal RC density is 25 kN/m³, fixed and disclosed for this tool's scope.

- Footing weight `Wf = gc*D*A`.
- Backfill weight `Ws = gs*(z-D)*(A-Ac)`. The column footprint is **excluded**.
- Gross service pressure `(Ns+Wf+Ws)/A`.
- Net pressure subtracts the original dry overburden `gs*z` from gross.
- A supplied net allowable pressure is converted to gross by **adding** that same overburden.
- Minimum area is `(Ns-gs*(z-D)*Ac)/(q_allow_gross-gc*D-gs*(z-D))`, only when both
  numerator and denominator are positive. Otherwise this finite sizing route refuses.
- The width is selected upward on a disclosed **50 mm software grid**, not an IS-code increment.
  Exact pressure is rechecked at the actual selected width. Available physical width is a
  separately returned check, never silently increased. The user-selected thickness is not resized.

For the pad's outboard structural actions, use the conservative **net ULS** bound `qu=Nu/A`.
The global upward reaction includes pad and backfill weights; their local uniform downward load
cancels. Excluding backfill above the column would reduce the exact outboard net upward pressure,
so no favourable credit is taken for it. Nonnegative gravity weights are essential to this scope.
Do **not** use gross service pressure in ULS flexure/shear or factor the SBC by an assumed ratio.

## Section and reinforcement calculation

- Crossing full-length bottom layers use `d_lower=D-c-phi/2`, `d_upper=D-c-3phi/2`.
  The smaller effective depth and larger of the two face moments conservatively size both
  directions, with one equal bar count and diameter distributed uniformly across the square.
- Column-face moment is `qu*B*a²/2`, where `a=(B-column_side)/2` separately in each direction.
- One-way outboard shear at the sourced `d` offset is `qu*B*(a-d)` when the critical plane lies
  inside the outboard slab; otherwise that plane has no outboard tributary area.
- Punching uses a full interior rectangle at sourced `d/2`: `u=2(cx+cy+2d)` and
  demand `qu*(B²-(cx+d)*(cy+d))`. The shape factor is the sourced bounded function of
  column short/long ratio, not an automatic square-column factor.
- Use actual provided steel for the selected Table-19 column and unenhanced deep-slab multiplier.
  Also check the solid-slab maximum, **half Table 20**, not the full beam maximum.
- Flexure reuses the existing integrated parabolic/plateau concrete law and nominal `fy/1.15`.
  The law convention is the existing NPTEL rounded peak, not rounded Annex-G factors. The
  tensile strain limit is enforced, and the cited representative steel curve is checked at that
  limit. No yielded-capacity result is returned outside the admissible neutral-axis domain.
- Minimum reinforcement is the sourced high-strength **slab** ratio on `B*D`. The beam minimum
  is not reused. Apply slab maximum diameter, main-steel maximum spacing and true bar/aggregate
  minimum clear spacing. The numerical bar search stops at the first passing bar-dependent
  candidate; all preceding failed candidates remain in the result. A 256-trial software budget
  refuses a larger search without partial output; it is not a code allowance. More bars never excuse failed
  punching, cover, footprint, maximum shear or straight-development checks.
- Straight full-stress development is checked from each column face to the bar end. No bends,
  laps, dowels or column connection are designed. A failing overall result has **no successful
  layout**, even if a trial passed some bar-dependent checks.

## Independent example and discrepancies — never force agreement

Reference inputs: column 400 mm square, `Ns=1500 kN`, explicit `Nu=2250 kN`, gross allowable
250 kPa, founding depth 1000 mm, **dry soil 20 kN/m³**, pad `D=610 mm`, M20/Fe415, 50 mm
cover, 16 mm bars, 20 mm aggregate, available square width 2700 mm. This is a labelled SAMPLE,
not actual project data or a verified complete design.

Independent rational statics and separate 50-digit material integration tests establish:

| Quantity | Calculation convention / independent result |
|---|---|
| Selected width | 2600 mm; exact minimum area 6.60388631857 m² |
| RC weight | 103.09 kN with sourced 25 kN/m³ |
| Dry backfill weight | 51.48 kN, column footprint excluded |
| Gross service total / pressure | 1654.57 kN / 244.758875739645 kPa |
| Effective depths | 552 and conservative 536 mm |
| Exact ULS net pressure bound | 2250 / 6.76 kPa, not rounded 0.333 N/mm² |
| Face moment / one-way shear | 523.557692307692 kN m / 488.076923076923 kN |
| Minimum slab steel | 1903.2 mm² per direction |
| Continuous flexural steel | 2825.87787751270 mm², integrated law |
| Integer trials | 14, 15, 16 fail at least one bar subcheck; 17 passes those subchecks |
| Last candidate | 17 diameter-16 bars EACH way, 155.25 mm centres, actual p=0.24526785355236% |
| Last Table-19 stress | 0.356214282841888 N/mm², actual-p interpolation |
| Straight Ld / available | 751.811594202899 / 1050 mm |

The teaching example uses 24 kN/m³ concrete and full-area backfill, rounds pressure to 0.333,
and retains steel for an assumed p=0.25%, hence 18 bars and a printed 523.809 kN m moment.
Those are **different conventions**, not a reason to tune this calculation. Its printed weight
components `1500+98.967+52.728` do not equal its printed total `1635.2`; even its concrete
multiplication is rounded imprecisely. The app does not reproduce that incorrect total or the
resulting 241.893 kPa. Its slightly different integrated flexural area is also not forced to
match the separate rounded-stress-block formula or an SP16 value.

The published problem proceeds to column-interface bearing and continued-bar/dowel transfer.
**This tool does not complete that connection**, and no pass of these pad subchecks means it has.
Settlement, crack widths, durability approval, adjacent foundations, column force transfer,
seismic foundation action, construction drawings/BBS and complete foundation design remain open.

## Gates at initial kernel checkpoint

The missing service test failed first, then the full new numerical suite passed after fixing a
misnamed existing bond-data key (no fallback value). Independent/property tests cover gross/net,
real weights, exact pressure, actual steel count, both axes/shape, supplied ULS/SLS separation,
failed section/site constraints, refusal domains, missing/wrong-unit data and result integrity.
Kernel regression subset: **231 passed / 9.21 s**, Ruff and 163-file format gates pass. These are
not a full/native/frozen release claim; UI, integration, full-suite and new EXE gates follow.

## Completed source/native integration checkpoint

The kernel is integrated in the four-group native UI and tested source **8219032**. Full local
suite **1,722 PASS / 470.53 s**, full Windows suite **1,722 PASS / 326.02 s**, zero skips;
actual frozen solver/40-command/44-desktop/13-assistant gates pass with full source comparisons.
[Current exact evidence](../evidence/simple-footing/README.md) preserves the first failed
catalogue-history gate, final green suite, independent reference differences, capture review
and one-artifact publication. No complete-foundation/code-verification claim follows from this.
