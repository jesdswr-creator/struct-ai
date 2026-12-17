# EQ26 reference comparison — actual section runs and remaining gaps

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

**Answer: the current system does not reproduce the entire example, and not all of its section results agree. Do not use this exercise as a construction/design approval.**

This is recorded verification, not the current workspace result. All supported inputs can be loaded inside the app and rerun. No analysis forces were fabricated, no reinforcement was changed to make a check pass, and the original PDF is not bundled.

## Main findings

- B2001, -477 kN·m: continuous tension steel **2971.75 mm²** versus the printed **2969 mm²**; compression steel **1121.34 mm²** versus **1133 mm²**. These small differences reflect distinct continuous/SP16 and rounded material/block bases.
- Table 18: app sagging capacity **326.747 kN·m** versus **321**; hogging **565.118 kN·m** versus **568**. At the printed 568 kN·m demand the app retains **REVISE SECTION**.
- **Critical column comparison: Table 27, combination 12, Pu=2547 kN, Mx=64 kN·m, Mz=393 kN·m.** The PDF prints capacity **438 kN·m** and utilisation **0.901**. The two explicitly declared layouts return raw capacities **407.261 / 403.625 kN·m** and maximum direct diagnostic utilisations **1.006722 / 1.020651**. The manually selected inner-domain method also fails: **1.006724 / 1.020657**. Both are **above 1**. This discrepancy needs resolution, not a success label. The layouts/restraints are conditional interpretations, so this is not proof of the exact published cage's capacity or of the whole building's safety.
- Table 14 contains a printed inconsistency: pc=0.84%, b=300 mm, d=532 mm gives **1340.64 mm²**, not **744 mm²**. The app's continuous sizing gives **1329.71 mm²**. The literal 744 is retained in the fixture/report; it is not silently corrected.
- Table 25 row 1 prints alpha=**2.03**; the app's sourced endpoint-limited 39.6 interpolation returns **2.0**. Page 48 also prints `6 + 12 x 0.9 = 18.8` (arithmetic: **16.8**) and uses **3344** after stating **3334 kN**. The reference is useful but is not an error-free numerical oracle.

## How to use these values inside the app

1. Open **Calculate** and select a beam or column tool in the unified selector.
2. Choose **Load SAMPLE…**, then a **SAMPLE · EQ26** entry. Read its page/row, geometry and interpretation notes before loading. Nothing runs automatically.
3. For a reference column, choose the capacity method yourself; the UI deliberately clears that choice. A conservative method is not an automatic repair or a code factor.
4. Review the actual fields, acknowledge unverified code data and select **Run calculation**.
5. Inspect **Checks, Quantities, Trace, JSON and P-M curves**. Trace lists every discrete column bar's coordinates and area. **Outputs** exports the current input/result/trace.
6. **Outputs → EQ26 reference comparison & limits…** opens this recorded comparison. It does not change or replace a current calculation. A reopened saved result is historical until rerun; editing clears all current checks/exports.

## Scope and exact-input qualifications

Source: **IITK-GSDMA-EQ26-V3.0**, H. J. Shah / Sudhir K. Jain, 51 pages. Attachment SHA-256: `7b4351e8c9883ed7029b6cfce083339e385c2a97ced0b3c1f426ab2ba06aae92`.

- The example uses **IS 1893:2002 and IS 13920:1993**. This is not verification of the intended 2016 seismic/ductile editions or current amendments. Its ~30.5 m building also exceeds the proposed 15 m product scope. The current building service refuses **all** building requests because it is unimplemented; the height screen is not being claimed as an implemented whole-building run.
- Beam Tables 13/14 use their printed signed moments and effective depths. For doubly reinforced rows the source explicitly assumes d'/d=0.1, hence d'=53.2 mm. This is not silently replaced with the later 60 mm value. Single-row opposite centroids use the paired direction and have no opposite steel in that sizing exercise.
- Table 18 prints d=532 mm and d'=60 mm for both directions. Each capacity case preserves that separate active-face idealisation. They are **not the same physical layer geometry simply reversed**. Supplied areas stay at the printed 3437/1884 mm²; they are not replaced with recalculated circular areas.
- Column inputs preserve **500x500 mm, M25/Fe415, 8x25+8x22 mm bars, 50 mm analytical offsets, and the checking tables' already adjusted design-moment magnitudes**. They are not centreline moments or solver outputs. PDF Mx maps to app Mx; PDF Mz maps to app My.
- The supplied figure does not unambiguously assign each diameter to a location. **A** assigns 25 mm at corners/face centres and 22 mm between; **B** reverses these. Both use the explicit equally spaced perimeter idealisation. They are sensitivity interpretations, **not universal bounds or a traced as-detailed cage**.
- Below/above joint C: printed unsupported lengths 3500/4400 mm, effective X lengths 4270/5632 mm and PDF-Z/app-Y lengths 4200/5324 mm are retained. Table 23 marks a **sway frame**. The current tool's required both-end-restraint declaration is a **conditional section-model assumption**, not a validation of that sway frame, its end restraints, effective-length derivation or stability. No k factor has been recalculated.
- The app's representative cold-worked steel and integrated concrete models, displaced concrete subtraction and exact alpha endpoints are not the PDF's SP16/chart rounding or its Table 18 fixed-fsc shortcut. Normative coefficients were not tuned to the PDF.
- Actual minimum eccentricity is still checked: 23.666667 mm below and 25.466667 mm above C. The checking tables contain design moments rounded using about 25 mm. These inputs remain unchanged; additional returned minimum-eccentricity cases are visible.

## Executed comparisons and independent verification

- **26** nonzero flexure-sizing rows, **2** supplied-area capacity cases, and **2** zero-moment refusals retained without inventing a tiny moment.
- **50** column load combinations x **2** explicit layout interpretations, each run in direct and separately selected conservative modes: **200** column runs.
- Every actual run uses `engine_service.section_form_from_json` then `engine_service.run_section_form`, the same boundary as the desktop. Returned inputs are checked for exact equality. Source/file fingerprints and result hashes are retained in the machine-readable evidence.
- Independently walked cages, hand concrete integration and a different Illinois root solver check the raw column capacities; a separate hand concrete/steel equilibrium and root solver checks all returned beam areas/capacities. Numerical agreement with those references verifies the **declared model**, not the source chart assumptions or current-code compliance.
- All 100 direct column cases retain the raw-curve nonconvexity failure. Their raw capacities/utilisations are **diagnostic**, not an approval. Of the 100 explicitly conservative runs, **2** retain REVISE SECTION and the others pass only their limited section subchecks. A conservative result cannot exceed the actual-Pu raw-root capacity.
- No new normative code record was introduced. The catalogue remains **181 records, all unverified**. Column runs prominently report **UNVERIFIED CODE CONSTANTS USED: 38**; beam counts are actual-use counts in their returned payloads. Missing/current-amendment routes remain blocked.

## Beam sizing: all printed rows

Areas in mm². `App flexure Ast` is the continuous flexure demand before minimum steel; `App supplied Ast` includes the app's minimum provision. PDF summary tables additionally impose legacy ductile minima (often 486 mm²), which are not implemented by this section tool.

| Table / member / position / sign | PDF Ast | App flexure Ast | App supplied Ast | PDF Asc | App Asc | Result |
|---|---:|---:|---:|---:|---:|---|
| T13_B2001_0250_NEG | 2969 | 2971.751 | 2971.751 | 1133 | 1121.336 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_0250_POS | 1555 | 1542.583 | 1542.583 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_1250_NEG | 1596 | 1584.720 | 1584.720 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_1250_POS | 1458 | 1453.649 | 1453.649 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_2500_NEG | 418 | 404.321 | 404.321 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_2500_POS | 1312 | 1310.358 | 1310.358 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_3750_NEG | 0 | — | — | — | — | Refused: zero direction |
| T13_B2001_3750_POS | 706 | 690.483 | 690.483 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_5000_NEG | 301 | 281.513 | 342.253 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_5000_POS | 940 | 936.814 | 936.814 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_6250_NEG | 1628 | 1615.981 | 1615.981 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_6250_POS | 1053 | 1039.822 | 1039.822 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_7250_NEG | 3085 | 3087.502 | 3087.502 | 1248 | 1243.908 | DRAFT_SECTION_CHECKS_PASS |
| T13_B2001_7250_POS | 1053 | 1046.353 | 1046.353 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_0250_NEG | 3176 | 3168.528 | 3168.528 | 744 | 1329.709 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_0250_POS | 755 | 756.681 | 756.681 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_1250_NEG | 1548 | 1546.066 | 1546.066 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_1250_POS | 956 | 949.542 | 949.542 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_2500_NEG | 150 | 136.171 | 342.253 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_2500_POS | 1296 | 1289.359 | 1289.359 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_3750_NEG | 0 | — | — | — | — | Refused: zero direction |
| T14_B2002_3750_POS | 1126 | 1124.813 | 1124.813 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_5000_NEG | 150 | 136.171 | 342.253 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_5000_POS | 1296 | 1289.359 | 1289.359 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_6250_NEG | 1548 | 1546.066 | 1546.066 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_6250_POS | 956 | 949.542 | 949.542 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_7250_NEG | 3176 | 3168.528 | 3168.528 | 744 | 1329.709 | DRAFT_SECTION_CHECKS_PASS |
| T14_B2002_7250_POS | 755 | 756.681 | 756.681 | — | 0.000 | DRAFT_SECTION_CHECKS_PASS |

## Supplied-area capacity checks — Table 18

| Direction | PDF capacity (kN·m) | App capacity (kN·m) | App neutral axis (mm) | App opposite-steel stress (N/mm²) | Result at PDF demand |
|---|---:|---:|---:|---:|---|
| SAGGING | 321 | 326.747321 | 75.651343 | 144.821485 | DRAFT_SECTION_CHECKS_PASS |
| HOGGING | 568 | 565.118239 | 224.536674 | 346.763302 | REVISE_SECTION |

## Columns: every printed checking-table combination

Capacities in kN·m. Mx/My raw capacities are equal for these square, rotationally symmetric interpretations. `uA/uB` include the separate minimum-eccentricity cases. All direct statuses are REVISE SECTION due to nonconvexity; the final column shows the statuses of the separately selected conservative runs. These are conditional section comparisons, **not sway-frame acceptance**.

| Table / case | Pu (kN) | Mx / Mz (kN·m) | PDF Mu1 | Raw A / B | PDF u | Direct diagnostic uA / uB | Conservative uA / uB | Conservative status A / B |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 25 / 1 | 4002 | 100 / 100 | 281 | 206.300 / 204.306 | 0.246 | 0.469926 / 0.479145 | 0.469926 / 0.479145 | draft subchecks pass / draft subchecks pass |
| 25 / 2 | 3253 | 81 / 157 | 406 | 322.023 / 318.618 | 0.243 | 0.366518 / 0.373488 | 0.366521 / 0.373493 | draft subchecks pass / draft subchecks pass |
| 25 / 3 | 3225 | 81 / 127 | 406 | 325.809 / 322.361 | 0.187 | 0.275931 / 0.281156 | 0.275933 / 0.281158 | draft subchecks pass / draft subchecks pass |
| 25 / 4 | 3151 | 79 / 209 | 406 | 335.314 / 331.821 | 0.373 | 0.520856 / 0.530421 | 0.520858 / 0.530422 | draft subchecks pass / draft subchecks pass |
| 25 / 5 | 3179 | 79 / 178 | 406 | 331.769 / 328.280 | 0.295 | 0.418378 / 0.426179 | 0.418380 / 0.426180 | draft subchecks pass / draft subchecks pass |
| 25 / 6 | 2833 | 71 / 71 | 422 | 374.147 / 370.593 | 0.109 | 0.133272 / 0.135362 | 0.133273 / 0.135363 | draft subchecks pass / draft subchecks pass |
| 25 / 7 | 2805 | 70 / 70 | 422 | 377.455 / 373.894 | 0.109 | 0.130447 / 0.132466 | 0.130448 / 0.132467 | draft subchecks pass / draft subchecks pass |
| 25 / 8 | 3571 | 166 / 89 | 328 | 277.198 / 274.279 | 0.364 | 0.499335 / 0.509376 | 0.499338 / 0.509385 | draft subchecks pass / draft subchecks pass |
| 25 / 9 | 3598 | 171 / 90 | 328 | 273.221 / 270.344 | 0.379 | 0.535116 / 0.545932 | 0.535118 / 0.545941 | draft subchecks pass / draft subchecks pass |
| 25 / 10 | 3155 | 79 / 212 | 406 | 334.809 / 331.316 | 0.382 | 0.532838 / 0.542644 | 0.532844 / 0.542647 | draft subchecks pass / draft subchecks pass |
| 25 / 11 | 3120 | 78 / 175 | 406 | 339.212 / 335.715 | 0.291 | 0.397759 / 0.404942 | 0.397759 / 0.404946 | draft subchecks pass / draft subchecks pass |
| 25 / 12 | 3027 | 76 / 245 | 422 | 350.751 / 347.239 | 0.452 | 0.618982 / 0.629635 | 0.618989 / 0.629643 | draft subchecks pass / draft subchecks pass |
| 25 / 13 | 3063 | 77 / 207 | 422 | 346.311 / 342.805 | 0.351 | 0.491935 / 0.500558 | 0.491936 / 0.500563 | draft subchecks pass / draft subchecks pass |
| 25 / 14 | 2630 | 66 / 66 | 453 | 397.796 / 394.186 | 0.098 | 0.121201 / 0.122938 | 0.121202 / 0.122939 | draft subchecks pass / draft subchecks pass |
| 25 / 15 | 2596 | 66 / 65 | 453 | 401.686 / 398.066 | 0.100 | 0.120468 / 0.122169 | 0.120469 / 0.122170 | draft subchecks pass / draft subchecks pass |
| 25 / 16 | 3552 | 167 / 89 | 328 | 279.977 / 277.029 | 0.368 | 0.496432 / 0.506379 | 0.496440 / 0.506381 | draft subchecks pass / draft subchecks pass |
| 25 / 17 | 3587 | 174 / 90 | 328 | 274.846 / 271.951 | 0.388 | 0.544014 / 0.554986 | 0.544028 / 0.555000 | draft subchecks pass / draft subchecks pass |
| 25 / 18 | 1919 | 48 / 219 | 531 | 475.985 / 472.030 | 0.352 | 0.407678 / 0.412190 | 0.407679 / 0.412191 | draft subchecks pass / draft subchecks pass |
| 25 / 19 | 1883 | 47 / 181 | 563 | 479.774 / 475.355 | 0.266 | 0.327786 / 0.331773 | 0.327786 / 0.331774 | draft subchecks pass / draft subchecks pass |
| 25 / 20 | 1791 | 45 / 239 | 563 | 486.708 / 482.341 | 0.375 | 0.451663 / 0.456885 | 0.451664 / 0.456886 | draft subchecks pass / draft subchecks pass |
| 25 / 21 | 1826 | 46 / 201 | 563 | 484.084 / 479.696 | 0.305 | 0.370847 / 0.375220 | 0.370848 / 0.375220 | draft subchecks pass / draft subchecks pass |
| 25 / 22 | 1394 | 81 / 35 | 547 | 507.749 / 503.774 | 0.156 | 0.170590 / 0.172126 | 0.170590 / 0.172127 | draft subchecks pass / draft subchecks pass |
| 25 / 23 | 1359 | 88 / 34 | 547 | 509.078 / 505.190 | 0.170 | 0.185076 / 0.186685 | 0.185077 / 0.186685 | draft subchecks pass / draft subchecks pass |
| 25 / 24 | 2316 | 146 / 58 | 500 | 433.093 / 429.379 | 0.210 | 0.259541 / 0.262812 | 0.259541 / 0.262813 | draft subchecks pass / draft subchecks pass |
| 25 / 25 | 2351 | 152 / 59 | 500 | 429.222 / 425.522 | 0.218 | 0.272878 / 0.276364 | 0.272879 / 0.276364 | draft subchecks pass / draft subchecks pass |
| 27 / 1 | 3339 | 118 / 83 | 375 | 310.230 / 306.960 | 0.191 | 0.272354 / 0.277604 | 0.272355 / 0.277606 | draft subchecks pass / draft subchecks pass |
| 27 / 2 | 2710 | 100 / 264 | 453 | 388.566 / 384.980 | 0.514 | 0.657198 / 0.666947 | 0.657203 / 0.666951 | draft subchecks pass / draft subchecks pass |
| 27 / 3 | 2687 | 89 / 214 | 453 | 391.231 / 387.638 | 0.382 | 0.481841 / 0.488918 | 0.481844 / 0.488921 | draft subchecks pass / draft subchecks pass |
| 27 / 4 | 2632 | 88 / 331 | 453 | 397.567 / 393.957 | 0.691 | 0.846111 / 0.858245 | 0.846114 / 0.858251 | draft subchecks pass / draft subchecks pass |
| 27 / 5 | 2654 | 99 / 282 | 453 | 395.039 / 391.436 | 0.566 | 0.703353 / 0.713536 | 0.703358 / 0.713540 | draft subchecks pass / draft subchecks pass |
| 27 / 6 | 2377 | 78 / 59 | 484 | 426.337 / 422.645 | 0.113 | 0.137905 / 0.139685 | 0.137905 / 0.139685 | draft subchecks pass / draft subchecks pass |
| 27 / 7 | 2355 | 88 / 59 | 484 | 428.779 / 425.080 | 0.127 | 0.153728 / 0.155695 | 0.153729 / 0.155695 | draft subchecks pass / draft subchecks pass |
| 27 / 8 | 2965 | 266 / 74 | 406 | 358.323 / 354.799 | 0.551 | 0.680897 / 0.692260 | 0.680905 / 0.692267 | draft subchecks pass / draft subchecks pass |
| 27 / 9 | 2987 | 276 / 75 | 406 | 355.647 / 352.127 | 0.581 | 0.727518 / 0.739792 | 0.727524 / 0.739794 | draft subchecks pass / draft subchecks pass |
| 27 / 10 | 2643 | 70 / 350 | 453 | 396.304 / 392.698 | 0.722 | 0.889588 / 0.902407 | 0.889592 / 0.902409 | draft subchecks pass / draft subchecks pass |
| 27 / 11 | 2616 | 65 / 289 | 438 | 399.400 / 395.786 | 0.576 | 0.666101 / 0.675590 | 0.666105 / 0.675590 | draft subchecks pass / draft subchecks pass |
| 27 / 12 | 2547 | 64 / 393 | 438 | 407.261 / 403.625 | 0.901 | 1.006722 / 1.020651 | 1.006724 / 1.020657 | REVISE / REVISE |
| 27 / 13 | 2548 | 69 / 331 | 438 | 407.147 / 403.512 | 0.712 | 0.793873 / 0.804862 | 0.793874 / 0.804866 | draft subchecks pass / draft subchecks pass |
| 27 / 14 | 2228 | 152 / 56 | 531 | 442.766 / 439.020 | 0.209 | 0.271782 / 0.275091 | 0.271783 / 0.275092 | draft subchecks pass / draft subchecks pass |
| 27 / 15 | 2201 | 165 / 55 | 531 | 445.719 / 441.963 | 0.231 | 0.298326 / 0.301920 | 0.298327 / 0.301920 | draft subchecks pass / draft subchecks pass |
| 27 / 16 | 2963 | 279 / 74 | 406 | 358.566 / 355.041 | 0.591 | 0.730682 / 0.742865 | 0.730690 / 0.742870 | draft subchecks pass / draft subchecks pass |
| 27 / 17 | 2990 | 292 / 75 | 406 | 355.281 / 351.762 | 0.630 | 0.793663 / 0.807072 | 0.793671 / 0.807077 | draft subchecks pass / draft subchecks pass |
| 27 / 18 | 1605 | 45 / 359 | 531 | 498.397 / 494.087 | 0.672 | 0.726050 / 0.733736 | 0.726051 / 0.733737 | draft subchecks pass / draft subchecks pass |
| 27 / 19 | 1577 | 39 / 297 | 531 | 500.013 / 495.750 | 0.541 | 0.582624 / 0.588656 | 0.582624 / 0.588656 | draft subchecks pass / draft subchecks pass |
| 27 / 20 | 1509 | 38 / 384 | 531 | 503.159 / 498.910 | 0.727 | 0.775130 / 0.782925 | 0.775132 / 0.782926 | draft subchecks pass / draft subchecks pass |
| 27 / 21 | 1537 | 44 / 322 | 531 | 501.975 / 497.645 | 0.603 | 0.645106 / 0.651786 | 0.645106 / 0.651788 | draft subchecks pass / draft subchecks pass |
| 27 / 22 | 1189 | 177 / 30 | 563 | 514.548 / 511.141 | 0.333 | 0.367090 / 0.369710 | 0.367090 / 0.369711 | draft subchecks pass / draft subchecks pass |
| 27 / 23 | 1162 | 190 / 41 | 563 | 515.297 / 511.967 | 0.377 | 0.414783 / 0.417648 | 0.414783 / 0.417648 | draft subchecks pass / draft subchecks pass |
| 27 / 24 | 1925 | 253 / 48 | 531 | 475.349 / 471.398 | 0.417 | 0.484421 / 0.489792 | 0.484422 / 0.489792 | draft subchecks pass / draft subchecks pass |
| 27 / 25 | 1952 | 266 / 49 | 531 | 472.486 / 468.556 | 0.439 | 0.515712 / 0.521474 | 0.515713 / 0.521475 | draft subchecks pass / draft subchecks pass |

## Earlier/later workflow — arithmetic checks are NOT implemented engine stages

| PDF step | Review performed | Application status |
|---|---|---|
| Geometry / gravity load modelling | Reviewed p.3-6; 22.5x22.5 m, 3x7.5 m bays, 16 columns, main and secondary beam conventions | No BuildingInput/plan/gravity-load generator |
| Seismic weights (p.13) | Printed weights sum to **39286 kN** | Independent arithmetic only; not generated by the app |
| Legacy period / base shear (p.13-14) | Unrounded period **0.973388 s**; printed AhxW = **1320.0096 kN**, near printed 1320 | IS 1893:2002 reference arithmetic only; no current seismic engine |
| Vertical force distribution / eccentricity | Using printed VB and Wi hi² gives lowest-level force **0.230148 kN**, not exact zero; eccentricity **1.125 m** | Rounding is preserved, not treated as exact action generation |
| Space frame, combinations, centreline/face extraction, drift / P-delta | No frame result generated; supplied section actions are clearly labelled | Unimplemented / no approval |
| Beam flexure | Same supported section inputs through UI service; all rows above | Scoped draft only |
| Capacity shear / ductile hoops, Table 20 | Eight stirrup-only arithmetic checks below; PDF explicitly neglects concrete shear | Current M2 shear includes concrete and is NOT this ductile capacity-design route; no fake match |
| Column P-M / biaxial | 50 printed load cases x two declared layouts x two methods | Conditional supplied short-section checks; no automatic cage design, sway validation, ties, shear, confinement or joints |
| Footing p.48 | Arithmetic correction gives Mz = **16.8 kN·m** and P' = **3334 kN** | Footing/soil design remains unimplemented; these are not design outputs |
| Slabs, stairs, bar schedules, BBS / construction drawings | No substituted or placeholder outputs | Unimplemented |

### Table 20: isolated arithmetic of the printed hoop provision

The following uses only the PDF's stated two Ø12 legs, Fe415, 0.87 factor, depth and spacing. It is **not an app shear/ductile-design pass**. Capacity-design action generation, concrete-neglect rules, hoop detailing and amendments are not validated here.

| Member / interval (m) | d / spacing (mm) | PDF capacity (kN) | Unrounded printed-formula arithmetic (kN) |
|---|---:|---:|---:|
| B2001/B2003 / 0-1.25 | 532 / 130 | 334.4 | 334.208890 |
| B2001/B2003 / 1.25-2.5 | 540 / 160 | 275.6 | 275.628103 |
| B2001/B2003 / 2.5-5 | 540 / 200 | 220.4 | 220.502482 |
| B2001/B2003 / 5-6.25 | 540 / 160 | 275.6 | 275.628103 |
| B2001/B2003 / 6.25-7.5 | 532 / 130 | 334.4 | 334.208890 |
| B2002 / 0-2.5 | 532 / 110 | 395 | 394.974143 |
| B2002 / 2.5-5 | 540 / 130 | 334.4 | 339.234588 |
| B2002 / 5-7.5 | 532 / 110 | 395 | 394.974143 |

Table 20's B2002 middle interval prints d=540 mm, spacing=130 mm and capacity 334.4 kN. The stated inputs give 339.234588 kN with its own printed formula. That is another source-table arithmetic/geometry mismatch, not an implemented ductile-shear verification.

## Traceability and acceptance

- Numeric input-resource SHA-256: `7c1626a7508c43cf2a371d436203e996e268efa169965600282aaec2c90b04c6`.
- Code-data SHA-256: `182f5cd70facd992e854d33db6ce1e52b40df932230299d9bb895c886175d3f2`.
- B2001 comparison result SHA-256: `b917337af4a5225cfdfd3b9428ff2067a33f8600798fde828e35dfb3144e7c4d`.
- Table 18 hogging result SHA-256: `61255e4d92c81184ed752ae0ec2c97db85f375dbb79dfe26752826df6615d70e`.
- Table 27/12 layout A conservative result SHA-256: `bd2581ecf73864a29417bbd8adc07fd1f27b57fdcf491e195128c3c9fc4b7952`.
- The machine-readable comparison retains every printed value, actual input, result hash, CheckResult, raw/used capacity, usage warning and independent reference comparison. Unsupported zero-moment errors and the full-building refusal are retained too.
- This report does not itself establish a frozen Windows/clean-machine or live-model acceptance gate. Those are separate build/publication records. Optional Ollama remains review-only; no model performed these engineering calculations.
- The 2016 normative-data / full-building decisions, exact column diameter placement, sway/restraint modelling and SP16/material assumptions remain unresolved. The critical column mismatch must not be waived because other rows have margin.

**Do not treat “close to the example” or a passing section subcheck as permission to construct. Full building analysis/design and independent licensed-engineer review are still required.**
