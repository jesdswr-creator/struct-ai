# DRAFT — rectangular column P-M / biaxial assessment

> **UNVERIFIED CODE CONSTANTS USED: 38**
> **DRAFT: must be reviewed and sealed by a licensed structural engineer.**
> **RAW CURVE NONCONVEXITY: the explicitly selected conservative convex-domain route is used. Its inward-half-plane bound can only reduce the direct same-Pu root capacity. Raw curves and each reduction remain in this result; no convex hull.**

**Calculation:** SAMPLE ONLY — explicit conservative inner-domain column assessment; not a building
**Status:** `DRAFT_COLUMN_CHECKS_PASS` — section subchecks ONLY; not complete member approval.
**Engine / revision:** `0.0.1` / `column-interaction-draft-v1`
**Explicit calculation method:** `CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR`
**Result SHA-256:** `23fb3f61c8c2087697adc6d99dc0fe1ba4a22a5a79535e6d405df903c2a8cca2`
**Code-data SHA-256:** `182f5cd70facd992e854d33db6ce1e52b40df932230299d9bb895c886175d3f2`

## Explicit inputs and sign convention

Compression is positive. Width is local x; depth is local y. Positive Mx compresses the +y face; positive My compresses the +x face. This is not yet a frame-axis mapping.

```json
{
  "operation": "COLUMN_INTERACTION",
  "calculation_label": "SAMPLE ONLY — explicit conservative inner-domain column assessment; not a building",
  "source_basis": "PUBLIC_TEACHING_DRAFT",
  "acknowledge_unverified": true,
  "method": "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR",
  "action_basis": "FACTORED_ULS",
  "geometry": {
    "width_x_mm": 400.0,
    "depth_y_mm": 500.0
  },
  "materials": {
    "fck_n_mm2": 25.0,
    "steel_grade": "Fe415",
    "steel_curve": "REPRESENTATIVE_COLD_WORKED"
  },
  "cage": {
    "arrangement": "SYMMETRIC_RECTANGULAR_PERIMETER",
    "bar_diameter_mm": 20.0,
    "bars_per_width_face": 3,
    "bars_per_depth_face": 4,
    "centroid_from_x_face_mm": 50.0,
    "centroid_from_y_face_mm": 50.0,
    "section_location": "OUTSIDE_LAP_ZONE"
  },
  "lengths": {
    "end_restraint": "LATERALLY_RESTRAINED_BOTH_ENDS",
    "unsupported_length_mm": 3200.0,
    "effective_length_for_x_bending_mm": 3200.0,
    "effective_length_for_y_bending_mm": 3200.0,
    "effective_length_reference": "SAMPLE assumption only — 3200 mm in both planes, not a frame buckling analysis"
  },
  "factored_compression_kn": 1200.0,
  "factored_moment_x_kn_m": 90.0,
  "factored_moment_y_kn_m": 65.0
}
```

## Returned trace

| Quantity | Value | Units | Basis |
|---|---:|---|---|
| Supplied compression | 1200 | kN | Explicit already-factored input, compression positive |
| X used moment capacity at supplied Pu | 273.815261412799 | kN·m | Raw axial root plus any explicitly selected conservative restriction |
| Y used moment capacity at supplied Pu | 230.223033346775 | kN·m | Raw axial root plus any explicitly selected conservative restriction |
| Raw X axial-root capacity | 273.816179612382 | kN·m | Before any conservative-domain restriction |
| Raw Y axial-root capacity | 230.22316473994 | kN·m | Before any conservative-domain restriction |
| Explicit X conservative reduction | 0.000918199583168189 | kN·m | Zero in direct mode; never a capacity increase |
| Explicit Y conservative reduction | 0.000131393165474947 | kN·m | Zero in direct mode; never a capacity increase |
| Longitudinal steel area | 3141.59265358979 | mm² | Declared cage; corners counted once |
| Uniform compression endpoint | 3227.38502832026 | kN | 39.1 uniform strain; NOT the 39.3 member formula or load permission |
| Puz alpha normaliser | 3192.47779607694 | kN | 39.6; NOT an axial capacity |
| Biaxial exponent alpha | 1.29313930884375 | 1 | 39.6 exact interpolation between sourced endpoints |
| Minimum eccentricity for X bending | 23.0666666666667 | mm | 25.4; unsupported length and y depth |
| Minimum eccentricity for Y bending | 20 | mm | 25.4; unsupported length and x width |
| Maximum load-contour utilisation | 0.432089050033928 | 1 | Worst of actual and two separate minimum-eccentricity cases |
| X axial residual | 1.40539668791462e-06 | N | Signed numerical equilibrium error, not structural utilisation |
| Y axial residual | 2.47482603299432e-05 | N | Signed numerical equilibrium error, not structural utilisation |

## Same-axial-load equilibrium solutions

### X axis

- Strain regime: `PARTIAL_COMPRESSION`; D/x: 1.70757497093291.
- Neutral axis: 292.8129121773387 mm (null means uniform compression).
- High/low edge strains: 0.0035 / -0.00247651239826519.
- Concrete force: 1058774.30784123 N; first moment: 128959059.047631 N·mm.
- Net steel force (steel minus displaced concrete): 141225.692160171 N.
- Returned axial force: 1200.00000000141 kN; raw axial-root capacity: 273.816179612382 kN·m.
- Explicit conservative-domain bound: 273.8152614127993 kN·m (null in direct mode).
- USED capacity: 273.815261412799 kN·m; explicit reduction from raw root: 0.000918199583168189 kN·m. The used value cannot exceed the raw axial root.
- Axial residual: 1.40539668791462e-06 N; numerical root tolerance: 3.22738502832026e-05 N.
- Moment bracket width: 5.87988324696198e-10 kN·m; iterations: 37.

| Bar | Depth from compression face (mm) | Strain | Steel stress (N/mm²) | Displaced concrete (N/mm²) | Net force (N) |
|---|---:|---:|---:|---:|---:|
| 1 | 450 | -0.00187886115843867 | -321.981630075213 | 0 | -101153.512363516 |
| 2 | 316.666666666667 | -0.000285124518901285 | -57.024903780257 | 0 | -17914.901878772 |
| 3 | 183.333333333333 | 0.0013086121206361 | 261.72242412722 | 9.83220198408342 | 79133.6471395978 |
| 4 | 50 | 0.00290234876017348 | 353.083197825731 | 11.1666666666667 | 107416.246243022 |
| 5 | 450 | -0.00187886115843867 | -321.981630075213 | 0 | -101153.512363516 |
| 6 | 50 | 0.00290234876017348 | 353.083197825731 | 11.1666666666667 | 107416.246243022 |
| 7 | 450 | -0.00187886115843867 | -321.981630075213 | 0 | -101153.512363516 |
| 8 | 316.666666666667 | -0.000285124518901285 | -57.024903780257 | 0 | -17914.901878772 |
| 9 | 183.333333333333 | 0.0013086121206361 | 261.72242412722 | 9.83220198408342 | 79133.6471395978 |
| 10 | 50 | 0.00290234876017348 | 353.083197825731 | 11.1666666666667 | 107416.246243022 |
### Y axis

- Strain regime: `PARTIAL_COMPRESSION`; D/x: 1.66737166460371.
- Neutral axis: 239.89852322161792 mm (null means uniform compression).
- High/low edge strains: 0.0035 / -0.00233580082611297.
- Concrete force: 1084303.24583104 N; first moment: 108202319.296337 N·mm.
- Net steel force (steel minus displaced concrete): 115696.754193705 N.
- Returned axial force: 1200.00000002475 kN; raw axial-root capacity: 230.22316473994 kN·m.
- Explicit conservative-domain bound: 230.22303334677454 kN·m (null in direct mode).
- USED capacity: 230.223033346775 kN·m; explicit reduction from raw root: 0.000131393165474947 kN·m. The used value cannot exceed the raw axial root.
- Axial residual: 2.47482603299432e-05 N; numerical root tolerance: 3.22738502832026e-05 N.
- Moment bracket width: 1.56492774294748e-09 kN·m; iterations: 36.

| Bar | Depth from compression face (mm) | Strain | Steel stress (N/mm²) | Displaced concrete (N/mm²) | Net force (N) |
|---|---:|---:|---:|---:|---:|
| 1 | 350 | -0.00160632572284885 | -304.142897138805 | 0 | -95549.3091292787 |
| 2 | 350 | -0.00160632572284885 | -304.142897138805 | 0 | -95549.3091292787 |
| 3 | 350 | -0.00160632572284885 | -304.142897138805 | 0 | -95549.3091292787 |
| 4 | 350 | -0.00160632572284885 | -304.142897138805 | 0 | -95549.3091292787 |
| 5 | 200 | 0.000582099586943514 | 116.419917388703 | 5.5541839187431 | 34829.4973804069 |
| 6 | 200 | 0.000582099586943514 | 116.419917388703 | 5.5541839187431 | 34829.4973804069 |
| 7 | 50 | 0.00277052489673588 | 351.945248718573 | 11.1666666666667 | 107058.748987501 |
| 8 | 50 | 0.00277052489673588 | 351.945248718573 | 11.1666666666667 | 107058.748987501 |
| 9 | 50 | 0.00277052489673588 | 351.945248718573 | 11.1666666666667 | 107058.748987501 |
| 10 | 50 | 0.00277052489673588 | 351.945248718573 | 11.1666666666667 | 107058.748987501 |

## Actual and minimum-eccentricity cases

Both one-axis-at-a-time cases retain the companion actual moment. Signs are preserved in inputs; the declared symmetric cage makes the load-contour test depend on magnitudes.

| Case | Mx (kN·m) | My (kN·m) | X term | Y term | Sum |
|---|---:|---:|---:|---:|---:|
| Actual biaxial actions | 90 | 65 | 0.237211372650564 | 0.194877677383364 | 0.432089050033928 |
| Minimum eccentricity about X, actual Y | 90 | 65 | 0.237211372650564 | 0.194877677383364 | 0.432089050033928 |
| Minimum eccentricity about Y, actual X | 90 | 65 | 0.237211372650564 | 0.194877677383364 | 0.432089050033928 |

## Checks — no passing tolerance

| Check | Outcome | Demand | Capacity / provided | Ratio | Units | Clause |
|---|---|---:|---:|---:|---|---|
| Actual biaxial actions | PASS | 0.432089050033928 | 1 | 0.432089050033928 | 1 | IS 456:2000 25.4 / 39.2 / 39.6 — draft load contour |
| Minimum eccentricity about X, actual Y | PASS | 0.432089050033928 | 1 | 0.432089050033928 | 1 | IS 456:2000 25.4 / 39.2 / 39.6 — draft load contour |
| Minimum eccentricity about Y, actual X | PASS | 0.432089050033928 | 1 | 0.432089050033928 | 1 | IS 456:2000 25.4 / 39.2 / 39.6 — draft load contour |
| Minimum longitudinal steel | PASS | 1600 | 3141.59265358979 | 0.509295817894065 | mm² | IS 456:2000 26.5.3.1(a); gross section, no oversized-column reduction |
| Maximum longitudinal steel outside laps | PASS | 3141.59265358979 | 12000 | 0.261799387799149 | mm² | IS 456:2000 26.5.3.1(a); NOT lap-zone or ductile detailing |
| Minimum longitudinal bar diameter | PASS | 12 | 20 | 0.6 | mm | IS 456:2000 26.5.3.1(d) |
| Minimum rectangular column bar count | PASS | 4 | 10 | 0.4 | 1 | IS 456:2000 26.5.3.1(c) |
| Maximum perimeter centre spacing | PASS | 150 | 300 | 0.5 | mm | IS 456:2000 26.5.3.1(g) |
| Unsupported length between restraints | PASS | 3200 | 24000 | 0.133333333333333 | mm | IS 456:2000 25.3.1; both ends laterally restrained |
| Short-column X slenderness (strict domain checked) | PASS | 6.4 | 12 | 0.533333333333333 | 1 | IS 456:2000 25.1.2; equality refused before calculation |
| Short-column Y slenderness (strict domain checked) | PASS | 8 | 12 | 0.666666666666667 | 1 | IS 456:2000 25.1.2; equality refused before calculation |
| X conservative domain convexity — numerical verification gate | PASS | 0 | 1e-12 | 0 | 1 | M3 numerical verification, NOT an IS-code capacity limit; failure blocks a pass |
| X conservative capacity never exceeds raw axial root | PASS | 273.815261412799 | 273.816179612382 | 0.999996646656949 | kN·m | M3 explicit conservative-domain policy; never an increased capacity |
| Y conservative domain convexity — numerical verification gate | PASS | 0 | 1e-12 | 0 | 1 | M3 numerical verification, NOT an IS-code capacity limit; failure blocks a pass |
| Y conservative capacity never exceeds raw axial root | PASS | 230.223033346775 | 230.22316473994 | 0.999999429279127 | kN·m | M3 explicit conservative-domain policy; never an increased capacity |

## Signed interaction-curve diagnostics

- X: closed=True; axial ordering=True; raw sampled convexity=False; minimum signed-sine turn=-0.00267347723906944; verification positive-branch points=781; roundoff threshold=1e-12; raw pure bending=220.824326976736 kN·m. Conservative domain convex=True; minimum signed-sine turn=8.55399631415519e-07; full signed vertices=1489; axial limits=(-1133.7051749911, 3227.38502832026) kN.
- Y: closed=True; axial ordering=True; raw sampled convexity=False; minimum signed-sine turn=-0.00313289996184986; verification positive-branch points=748; roundoff threshold=1e-12; raw pure bending=176.094868730004 kN·m. Conservative domain convex=True; minimum signed-sine turn=2.71828427522071e-06; full signed vertices=1417; axial limits=(-1133.7051749911, 3227.38502832026) kN.
Raw display coordinates, a reduced-vertex inner-domain plot and actual-Pu strain states are in the result JSON. Verification uses a denser grid and both sides of material transitions. The explicit conservative mode intersects inward half-planes; it is NOT an IS-code factor or a convex hull. Its bound is always limited by the direct root at the actual Pu. The plotted polygon alone must not be used to approve another load case.

## Limitations and human review

- One supplied symmetric rectangular perimeter cage, outside lap zones; no automatic bar sizing or section enlargement.
- Concrete uses sourced 0.67/1.5, not the existing beam module's rounded 0.446 convention. Steel is the declared representative cold-worked curve, not an inferred TMT curve.
- Plane sections; unconfined concrete tension ignored; discrete steel areas replace concrete at their centroids. No confined strength enhancement.
- Short in BOTH planes, based on externally supplied effective lengths. No effective-length determination, frame stability, slenderness magnification or P-delta analysis.
- Minimum eccentricity is checked one axis at a time while retaining the other actual moment. No simultaneous minimum eccentricities are silently added.
- 39.6 load-contour approximation; uniaxial strain-compatible capacities at identical Pu, not an exact biaxial fibre surface. Puz is only an exponent normaliser.
- Uniform compression and tension endpoints are mathematical diagnostics. Minimum eccentricity prevents concentric member approval; tension-member design is not supported.
- No shear, ties, confinement, cover/fire/durability, clear-spacing adequacy, lap, anchorage, SCWB or joint checks. Longitudinal checks alone are NOT complete detailing.
- No building analysis, load combinations, seismic design or construction schedule. Current amendments and controlled-code compliance remain unverified.
- Display curves are sampled; the raw axial root is solved directly. The explicit conservative mode also intersects inward half-planes of a denser material-transition sample, not an outer convex hull. Used capacity cannot exceed the direct same-Pu root.
- Verification is numerical, not a proof for all material/cage inputs. Raw nonconvexity remains visible. The conservative domain is an extra software restriction, not an IS-code factor. Plot interpolation cannot approve a demand; the sampled inner polygon is not proven inside the exact locus at every Pu.

## Actual-use code-data provenance

| Identifier | Value | Units | Verified | Clause | Edition | Source / note |
|---|---:|---|---|---|---|---|
| `is456_2000.columns.biaxial.alpha_lower` | 1.0 | 1 | False | 39.6 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf — IA printed p71; N26 equation10.60 endpoints; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md. Interpolate linearly between sourced endpoints; do not use rounded 0.67+1.67*ratio approximation. |
| `is456_2000.columns.biaxial.alpha_upper` | 2.0 | 1 | False | 39.6 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf — IA printed p71; N26 equation10.60 endpoints; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md. Interpolate linearly between sourced endpoints; do not use rounded 0.67+1.67*ratio approximation. |
| `is456_2000.columns.biaxial.load_ratio_lower` | 0.2 | 1 | False | 39.6 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf — IA printed p71; N26 equation10.60 endpoints; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.biaxial.load_ratio_upper` | 0.8 | 1 | False | 39.6 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf — IA printed p71; N26 equation10.60 endpoints; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.biaxial.puz_concrete_factor` | 0.45 | 1 | False | 39.6 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf — IA printed p71; N26 equation10.59 first line; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.biaxial.puz_steel_factor` | 0.75 | 1 | False | 39.6 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf — IA printed p71; N26 equation10.59 first line; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.concrete.axial_ultimate_strain` | 0.002 | 1 | False | 39.1(a) | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed p70; N21 §10.21.11; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.concrete.bending_ultimate_strain` | 0.0035 | 1 | False | 38.1(b); 39.1(b) | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed pp69–70; N21 §10.21.11; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.concrete.in_situ_factor` | 0.67 | 1 | False | 38.1(c) | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt — IA printed p69; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.concrete.least_strain_multiplier` | 0.75 | 1 | False | 39.1(b) | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed p70; N21 §10.21.11; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.concrete.partial_factor` | 1.5 | 1 | False | 38.1(c); 36.4.2 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt — IA printed p69; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.concrete.plateau_strain` | 0.002 | 1 | False | 38.1(c), Figure 21 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed p69; N21 §10.21.11; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.eccentricity.lateral_dimension_divisor` | 30.0 | 1 | False | 25.4; 39.2 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf — IA printed p42; N21 §10.21.12; N26 §10.26.6(b); UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.eccentricity.minimum_mm` | 20.0 | mm | False | 25.4; 39.2 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf — IA printed p42; N21 §10.21.12; N26 §10.26.6(b); UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.eccentricity.unsupported_length_divisor` | 500.0 | 1 | False | 25.4; 39.2 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l26.pdf — IA printed p42; N21 §10.21.12; N26 §10.26.6(b); UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.longitudinal.maximum_fraction` | 0.06 | 1 | False | 26.5.3.1(a) | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed p48; N21 §10.21.7(b) discusses separate lap-zone recommendation; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md. 6% base-section maximum is not the recommended 4% lap-zone limit or seismic limit. Lap zones and ductile detailing are excluded. |
| `is456_2000.columns.longitudinal.maximum_periphery_spacing_mm` | 300.0 | mm | False | 26.5.3.1(g) | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed p48; N21 §10.21.7(f); UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.longitudinal.minimum_bar_count` | 4.0 | 1 | False | 26.5.3.1(c) | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed p48; N21 §10.21.7(c); UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.longitudinal.minimum_bar_diameter_mm` | 12.0 | mm | False | 26.5.3.1(d) | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed p48; N21 §10.21.7(d); UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.longitudinal.minimum_fraction` | 0.008 | 1 | False | 26.5.3.1(a) | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed p48; N21 §10.21.7(a); UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.columns.member.short_slenderness_limit` | 12.0 | 1 | False | 25.1.2 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt; https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — IA printed p41; N21 §10.21.5; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md. Both ratios must be STRICTLY less than this value; equality is slender and refused. |
| `is456_2000.columns.member.unsupported_length_factor` | 60.0 | 1 | False | 25.3.1 | IS 456:2000; Internet Archive OCR identifies April 2007 reprint including Amendments 1 and 2; current amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m10l21.pdf — N21 §10.21.2(c), §10.21.5; UNVERIFIED public-source numerical draft authorised by user. Parsed archive text and institutional teaching material inspected; no controlled-code, scan-image or current-amendment verification. See docs/research/M3_DRAFT_DESIGN_BASIS.md.  |
| `is456_2000.flexure.steel.curve.p1.plastic_strain` | 0.0 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p1.stress_ratio` | 0.8 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p2.plastic_strain` | 0.0001 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p2.stress_ratio` | 0.85 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p3.plastic_strain` | 0.0003 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p3.stress_ratio` | 0.9 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p4.plastic_strain` | 0.0007 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p4.stress_ratio` | 0.95 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p5.plastic_strain` | 0.001 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p5.stress_ratio` | 0.975 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.curve.p6.plastic_strain` | 0.002 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive inelastic strain; design total strain is ratio*(fy/1.15)/Es + this value. |
| `is456_2000.flexure.steel.curve.p6.stress_ratio` | 1.0 | 1 | False | 38.1(e), Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Primitive ratio/inelastic-strain point, NOT digitised SP16 total-strain/stress table; interpolate total strain after adding design stress/Es. |
| `is456_2000.flexure.steel.elastic_modulus` | 200000.0 | N/mm² | False | 38.1(f), Es in the strain condition (value from secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification.  |
| `is456_2000.flexure.steel.fe415.yield_strength` | 415.0 | N/mm² | False | 38.1, Figure 23A (secondary N02 §1.2.4) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m1l2.pdf §1.2.4 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Only the explicitly selected representative cold-worked steel model is supported; no inferred TMT equivalence. |
| `is456_2000.flexure.steel.minimum_plastic_tension_strain` | 0.002 | 1 | False | 38.1(f) (secondary attribution N04) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Use the stated minimum strain inequality, not the contradictory teaching answer key. Neutral-axis limit is derived, not the rounded 0.48/0.46 table. |
| `is456_2000.flexure.steel.partial_factor` | 1.15 | 1 | False | 38.1(e) (secondary attribution N04) | IS 456:2000, base-edition teaching interpretation; amendments NOT established | https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m3l4.pdf §§3.4.2,3.4.5 (parsed text reviewed 2026-11-27); UNVERIFIED public-source draft transcription authorised by user on 2026-11-27. Parsed text only; no controlled-code or figure verification. Use fy/1.15 throughout; do not mix in rounded 0.87fy. |

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**
