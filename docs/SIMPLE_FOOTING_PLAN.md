# Essential-input UI and square footing — plan before implementation

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

The user requests continued unfinished engineering without a complicated UI: ask only requisite
information, such as soil bearing capacity. This increment implements a genuine, limited footing
calculation and progressive input presentation. It is not a completed building designer.

## User experience

- Keep the nine pages and shared Run/Cancel/Save/Open workflow. Put the footing tool under
  Columns; do not add another top-level page or another technical dashboard.
- Existing schema inputs become short navigable groups, with one group open at a time by default.
  An explicit all-inputs view remains available for expert review. Navigation changes no values,
  acknowledgement, saved hashes or result validity. Errors reveal the relevant input group.
- Ask for external project/geotechnical facts and actual physical choices, not intermediate
  stresses, effective depth, critical perimeter, steel area, spacing or code coefficients.
  These are derived by the deterministic service. No project value or confirmation is defaulted.
- Show a short footing result summary first; exact checks/quantities/trace remain available.
  All design-basis and scope decisions remain visible and manual, not silently hidden assumptions.

## Bounded footing operation

Uniform **square isolated RC pad**, directly supported centred rectangular concrete column,
level dry unsurcharged site, one original-soil/backfill unit weight, no pedestal, full contact,
compression-only concentric reaction envelopes. No column moment/horizontal force/uplift, edge,
combined, strip, raft, pile, sloped/stepped foundation or seismic footing approval. The user must
explicitly confirm these restrictions. Unknown scope does not produce an axial-only result.

Required inputs: service and factored axial reaction envelopes and their calculation reference;
column sides; geotechnical allowable pressure and **net/gross basis**, founding depth, dry soil
unit weight and report reference; proposed footing thickness, available square width, concrete
and deformed steel grades, cover, bar diameter and nominal aggregate size. Source selection and
unverified-data acknowledgement remain required. There is no question for a derived quantity.
The building solver does not yet supply reactions; the UI must say so plainly.

1. Include actual footing self-weight (sourced normal-weight RC density) and backfill weight
   excluding the column footprint, not an assumed 10/15 percent of column load. Net allowable
   pressure is converted to gross using the stated dry overburden at founding depth. No water
   table, surcharge increase, seismic allowable-stress increase or SBC inference is allowed.
2. Calculate minimum area algebraically, then select a square width on a disclosed **50 mm
   software sizing grid**, not a code rule. Recheck actual pressure at the selected width and
   compare with the entered available width. Do not silently resize the entered thickness.
3. Derive two crossing bar-layer depths; conservatively use the smaller for both directions,
   one-way shear and punching. Use `Pu/A` as a conservative net ULS upward-pressure bound;
   do not factor service SBC or assume a 1.5 relationship between supplied reaction envelopes.
4. Calculate column-face moments, one-way shear at d and punching at d/2. Apply both slab
   Table-19 strength and half-Table-20 maximum, and both rectangular punching shape/strength
   provisions. Depth domain 300–1000 mm avoids assuming unimplemented thin-slab enhancement
   or thick-section face reinforcement. The full punching perimeter must lie inside the pad.
5. Size uniformly distributed equal-diameter bottom bars in both directions from flexure,
   minimum slab steel and maximum spacing; test successive integer counts against one-way
   shear using actual provided steel. Bound the search by real minimum clear spacing and
   ductility, log every trial, and never clamp an overload to passing capacity. If no candidate
   passes, retain REVISE_SECTION and do not publish a successful reinforcement schedule.
6. Use the existing integrated concrete/nominal steel constitutive primitives with a shared
   tracker (no beam-specific minimum steel imposed on slabs), and independently compare with
   hand integration and the separate Annex-G approximation. Check straight bottom-bar Ld from
   the column face. No bends, laps, dowels/column-force transfer, settlement calculation,
   crack-width/serviceability, durability approval or construction/BBS drawing is supplied.

## Source/data gates

Actually re-read IS456 archive OCR: 19.2.1, 26.3/26.4/26.5.2, 31.6.3, 34 and 40.2, plus
NPTEL lessons 28/29. The primary OCR drops part of the 34.2.4 soil/pile critical-section sentence;
the d-for-soil interpretation is explicitly secondary-source corroborated, not called a legible
primary transcription. No provision is invented to repair damaged OCR.

- https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt
- https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l28.pdf
- https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l29.pdf

Numeric additions go into individual clause/edition/unit/source records, `verified:false`,
`verified_by:null`. Existing values and archives remain untouched. Current-controlled-edition
requests remain blocked. NPTEL example assumptions/rounding/SP16 values are not adopted as
project defaults or forced acceptance targets. Gross/net geotechnical decisions are external.

## Verification and delivery

Independent hand/rational statics, pressure/self-weight equilibrium, true bar-count search,
ULS/SLS separation, rectangular-column axes, both shear mechanisms, units/boundaries, missing
records, geometry/scope failures, determinism and exact historical-result compatibility.
Real Qt grouped navigation/error focus, blank/sample/forms, workers/cancel, save/reopen/export,
assistant manual restrictions, source/frozen parity and both-theme/scaled screenshots.

Restored baseline: **1,643 tests / 470.43 s**, zero skips; actual Qt/OpenSees and Ruff/158-file
format gates pass. No replacement solver is needed for this independent component calculation.
Keep the one-job/one-EXE-runtime Actions workflow. Full tests and actual frozen gates still precede
upload. Small green commits and an updated milestone report precede any claim of delivery.
Full M2/M3/M4, building loads/3D/seismic/envelopes and later release acceptance remain unfinished.
