# Bounded seismic arithmetic and concurrent multi-case increment

This is an intermediate step toward the requested seismic, load-combination and member-design
pipeline, not completion of that pipeline. `design_building()` stays blocked. The existing frame
is a gross-section, fixed-base linear mechanics experiment without diaphragms or code seismic
analysis. None of its results are suitable for construction.

## Work in this increment

1. A native standalone horizontal-force **arithmetic** calculator takes explicit Z, I, R,
   directional Sa/g, an independently selected minimum coefficient, and manually established
   per-level seismic weights/elevations. It computes `(Z/2)(I/R)(Sa/g)`, the specified minimum,
   total force and `W_i h_i² / Σ(W_j h_j²)` distribution, plus cumulative storey shear.
   Sources and dates are a user-entered note. No period, soil, zone, occupancy, live-load
   fraction, code applicability or minimum is inferred. No action is applied to a frame.
   The public Bentley worked example is a regression for arithmetic only, not evidence that
   its Zone V building qualifies for a particular static method.
2. A native, separately saved multi-case mechanics workspace imports explicitly prepared
   **single** experimental frame results with identical geometry, section properties and solver
   basis. User-supplied factor rows combine signed responses pointwise. The source frames must
   be independent load contributions; the application cannot establish classification,
   completeness or absence of double counting. No combination is called code-complete.
   Allow a clearly labelled IITGN EQ06 Table 1.2 teaching template for exactly DL, LL, EQX,
   EQY; the template explicitly omits the 100:30 rule, wind and torsion and is not a project
   standard. Users can also enter their own factors (including orthogonal/vertical/wind cases
   if and only if they have independently prepared the required compatible source cases).
3. Provide the actual simultaneous six local section-cut actions at selected locations for
   every combination, with member identity, x, sign convention and source factors. Any scalar
   component extrema are accompanied by their full concurrent vector; separate component
   extrema must never be joined into a fictitious vector. This is a traceable mechanics handoff,
   **not** automatic beam/column/joint/foundation design or a safe design envelope. A
   default-cancel, explicit selected-cut copy may populate only actions in a blank existing
   section form. Column tension and any nonzero beam axial/torsional/minor-axis bending are
   refused; no section, material, cage, length, code basis or acknowledgement is inferred.
   The selected factors, ULS status, physical position, axes and omitted checks remain manual.
4. All inputs are explicit; edit or reopened files invalidate the current result and clear
   scope confirmation. Evidence files are new-only and hash-bound; hashes do not authenticate
   engineering. Validate/compare source topology, sections, numerical equilibrium, source
   cases and combined responses, and reject incomplete/non-finite/mismatched data.

## Evidence and exclusions

- [Bentley arithmetic example](https://docs.bentley.com/LiveContent/web/STAAD.Pro%20Help-v17/en/GUID-5B3454F6-B126-E143-4934-09173F13E4C5.html): 300 kN, 3/6/9 m, Z=.36, I=1.2, R=5, Sa/g=2.5, independently supplied Ah,min=.024, V=32.4 kN, floor forces 2.314/9.257/20.829 kN. Comparison table labels in that source are reversed relative to its floor-force table; compare by elevation.
- [IITGN–World Bank EQ06 Table 1.2](https://www.iitk.ac.in/nicee/IITGN-WB/EQ06.pdf): 13 illustrative gravity/single-horizontal combinations, explicitly omitting 100:30 and torsion; wind is separately required where relevant. The note is not a complete code-combination catalogue.
- `docs/research/SEISMIC_PIPELINE_RESEARCH.md` records the conflicts, amendments, current-edition verification and source boundaries. User-provided arithmetic parameters are not added to the unverified code catalogue and cannot establish compliance.
- A later bounded step derives unamplified, signed relative joint translations from each entered multi-case combination, with independent per-direction extrema and concurrent companions. These are **not code drift checks**; see [workflow and exclusions](SEISMIC_COMBINATION_INCREMENT.md).
- Mass estimation, applicability/regularity screening, period and spectrum selection, cracked stiffness, diaphragm/in-plane distribution, accidental and dynamic torsion, vertical shaking, response-spectrum/modal analysis, code drift checks, required combinations, wind, physical design sections, full beam/column/joint/foundation detailing and independent building verification remain open. The EQ26 Table 27 combination-12 mismatch remains documented as a historical example check only; it does not govern code-based calculations.
- Source/frame compatibility and numerical superposition do not make the source loading, selected factors, rehashed files, mathematical model or building safe. Tests include zero/sign/boundary/refusal cases, independent arithmetic and direct solver comparisons, UI stale/file/workflow checks, and minimum-width review. Windows binary claims require a new successful source/frozen Actions run.
