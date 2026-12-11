# Seismic/load pipeline — source leads and engineering blockers

This is research for a later implementation, **not an implemented seismic method, current-code
verification or permission to design a building**. The user authorised public-source
transcription for unverified draft implementation; a missing or ambiguous provision still
blocks the affected calculation. Do not select a project edition, location, soil or system from
this note. Review controlled standards, amendments and local-authority adoption independently.

## Source leads and distinctions

- A public, historical copy of [IS 1893 (Part 1):2016](https://archive.org/details/gov.in.is.1893.1.2016)
  includes the base document and the 2017/2020 amendments. Its [base OCR](https://archive.org/download/gov.in.is.1893.1.2016/IS1893%3APart1%3A2016_djvu.txt),
  [Amendment 1 OCR](https://archive.org/download/gov.in.is.1893.1.2016/zIS1893%3APart1Amd.1%3A2017_djvu.txt)
  and [Amendment 2 OCR](https://archive.org/download/gov.in.is.1893.1.2016/zIS1893%3APart1Amd.2%3A2020_djvu.txt)
  contain extraction errors and do not replace checking the underlying pages. Amendment 2
  materially changes irregularity and vertical-shaking provisions; using only the base text
  would miss consequential requirements. Since this research began, nine unverified draft
  weight/factor values were added; they do not implement a complete seismic code method.
- The Government of India's [1 April 2026 parliamentary response](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2247533&reg=3&lang=2)
  describes the revised zoning withdrawal and refers to the 2016 zoning map. The
  [BIS catalogue display issue](../CODE_RECORD_REVIEW.md) still requires project-specific
  confirmation of the controlled edition, amendments and authority adoption; do not assume
  the information in a generic online calculator applies to a project.
- The historical base text distinguishes the equivalent-static spectrum from the response-
  spectrum curve (6.4.2); the short-period ramp is not interchangeable. Its building method
  (7.6) restricts equivalent static to regular buildings below 15 m in Zone II, while 7.7
  addresses other buildings. Scope and later amendments must be checked before adopting a
  branch. Third-party sources disagree on some limits and clause numbers; do not silently
  adopt those broader claims.
- The same source's equivalent-static sequence includes floor force distribution and
  diaphragm action, and 6.4.3.1 gives reduced RC member bending inertias. The current
  original experimental frame has **gross inertias and no diaphragm**. Its manual offset produces
  one arbitrary joint-force pattern, not the prescribed in-plan load distribution or automatic
  accidental torsion. A [separate mechanics revision](../RIGID_DIAPHRAGM_EXPERIMENT.md) now
  assumes rigid floors and accepts explicit inertia multipliers and one manual offset; it still
  does not calculate code design eccentricity or assess applicability. Applying a calculated
  base shear to either frame would **not** turn it into an IS 1893 analysis. Irregularity screening, both directions and signs, vertical
  effects when applicable, dynamic modes/mass, drift and combinations remain unimplemented.
- Public historical OCR describes torsional design eccentricity as the more severe of
  `1.5 e_s + 0.05 b` and `e_s - 0.05 b`, with centre-of-mass/resistance and perpendicular
  plan-width definitions. Bentley's [illustrative torsion discussion](https://docs.bentley.com/livecontent/web/staad.pro%20help-v16/en/GUID-5889D059-5567-D4E6-9147-09173F13E4C5.html)
  further illustrates how static and accidental eccentricity may be combined. These are research
  leads, not controlled/current-code validation; neither is implemented by the manual offset.
- Bentley's public [STAAD.Pro verification example](https://docs.bentley.com/LiveContent/web/STAAD.Pro%20Help-v17/en/GUID-5B3454F6-B126-E143-4934-09173F13E4C5.html)
  offers a useful **arithmetic-only** check: three 100 kN floors at 3 m intervals,
  Z=0.36, I=1.2, R=5, hard-soil spectrum 2.5, horizontal base shear 32.4 kN, and
  first-to-roof floor forces approximately 2.314, 9.257 and 20.829 kN. It also states a
  7.2 kN minimum. The example uses Zone V: its numerical arithmetic is not proof that a
  Zone V building is eligible for the historical 7.6 static method, nor validation of
  3D response, compliance, a real building, or design. Its comparison table appears to
  reverse story labels relative to the floor-force table; use elevations and independently
  recomputed arithmetic, not labels alone.
- The IITGN/World Bank [ductile example](https://www.iitk.ac.in/nicee/IITGN-WB/EQ06.pdf),
  Table 1.2, shows thirteen illustrative gravity-plus-single-horizontal-earthquake load
  combinations and explicitly omits the 100:30 rule and torsion. It is useful for a
  bounded regression, but is **not a complete combination set**: applicable standards,
  wind, orthogonal and vertical effects, both signs, service/stability cases and other
  required actions must be addressed rather than inferred from this one example.

## Candidate work sequence

1. Make a reviewed clause/amendment/source matrix; transcribe only required scalar records
   under explicit `UNVERIFIED` provenance and separate missing routes. Include numerical
   boundaries and independent tests for each branch. No silent edition or locality defaults.
2. Model explicit gravity and other action types and seismic weight allocation, including
   floor/roof distinctions, walls, partitions, equipment and any special loads, with missing
   geometry/mass refusing instead of falling back to arbitrary uniform loads.
3. Implement a tightly scoped equivalent-static **draft** with explicit applicability screening,
   code-selected period/spectrum/minimum and trace, followed by correct stiffness, diaphragm,
   directional/vertical and eccentricity cases. Route unsupported irregular/dynamic cases to
   refusal, not the current manual pattern. Independently test boundaries, signs, distribution,
   load/result equilibrium and published worked examples. A more general model needs modal
   mass participation, spectrum combination, scaling and nonlinear/irregular requirements.
4. Generate each required **concurrent** action combination by the adopted code/basis, not by
   adding separately controlled extrema. Verify all axes/signs, correlation and governing
   member locations; keep drift/service checks separate from ultimate design cases.
5. Feed correctly transformed forces at physical design sections through complete beam,
   column, joint and foundation workflows using the project-adopted IS provisions as the
   governing basis. EQ26 is only an optional historical sanity check; resolve its combination-12
   discrepancy only if claiming exact reproduction, and never tune code-based calculations to
   force agreement with the example. Independent engineer, real-project and target-machine
   acceptance are still separate gates.
