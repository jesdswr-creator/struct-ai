# Draft seismic-weight and directional-combination increment

The request is a complete seismic and member-design pipeline. This increment is **not that
completion**. `design_building()` remains blocked. The objective is to replace two manual
arithmetic steps with auditable draft calculations that are accessible in the native desktop,
while refusing unsupported routes and preserving the experimental frame's warnings.

## Bounded deliverables

1. **Seismic weight from explicitly allocated loads.** For each floor or final roof enter
   elevation, plan area, already-apportioned dead load, uniform imposed pressure, permanent
   equipment/facility load and actual interior-partition pressure (zero explicitly declares no
   partitions). Apply the public 2016 Table 10 floor fractions at the 3 kN/m² boundary; roof
   imposed pressure is excluded, but permanent equipment is not reduced. Where partitions are
   declared present, use at least 0.5 kN/m². The user must include the applicable higher IS 875
   minimum in the supplied partition pressure. An explicit confirmation excludes snow/sand,
   impact, exceptional imposed-load assessment and other special loads from this bounded route.
   Dead loads, permanent equipment, partitions and imposed loads must be independent; no
   automatic structural take-down, weight allocation or completeness check is claimed.
   Per-level contributions, totals, the consumed unverified code records and input are retained.
   A reviewed, default-cancel copy can populate heights and weights in the existing arithmetic
   calculator; it does not set other coefficients or load the frame.
2. **Directional RC collapse-factor templates.** Generate 13 single-direction, 25 100:30
   horizontal, or 73 100:30:30 three-component rows, including one gravity row. Explicit names
   `DL`, `LL`, `EQX`, `EQY`, and for three directions `EQZ` are required. Each sign is independent;
   the code plan includes X-, Y- and Z-primary responses in the three-component option. The
   source text's enumerated three-direction list appears to omit the Z-primary entries despite
   the immediately preceding general rule. We include all three as required by the rule, and
   record that source inconsistency for review. One selection of independent linear source
   cases is only one scenario: each accidental torsion variant, live-load pattern, wind,
   service, stability, special load, additional design requirements and applicability must be
   separately established. SRSS/modal peak responses cannot generally be treated as signed,
   concurrent linear source vectors. This is a subset of a required set, never a complete claim.
   The plan preserves actual-use code records and digest; the copied factors are still editable
   manual rows, not an assurance that any frame model meets the standard.
3. Increase the multi-case row transport bound from 64 to 80 to permit a complete 73-row
   three-component *template for one source scenario*, retaining the existing 16 MB message,
   32 MB file and 240 s worker limits. Exceeding any transport limit produces no result. Retest
   a maximum-grid/maximum-count synthetic case; these remain software rather than code
   bounds. The Linux run passed for 12 sources, 80 rows and 160 members: 9,490,286-byte
   worker result, 20,550,297-byte pretty JSON and 5,120 translation records. Other inputs or
   machines can still exceed resource or time bounds; failures publish no result.

## Sources and uncertainty

- [IS 1893 (Part 1):2016 public PDF](https://archive.org/download/gov.in.is.1893.1.2016/IS1893%3APart1%3A2016.pdf),
  6.3.2.1–6.3.4.4, 7.3.1–7.3.6, Table 10 and 7.4; [2017 amendment](https://archive.org/download/gov.in.is.1893.1.2016/zIS1893%3APart1Amd.1%3A2017_djvu.txt)
  and [2020 amendment](https://archive.org/download/gov.in.is.1893.1.2016/zIS1893%3APart1Amd.2%3A2020.pdf).
  The latter revises vertical-shaking applicability and the heading of 6.3.4. These are public
  parsed sources, not a controlled/current-edition, legal-adoption or professional review.
- [NPTEL limit-state notes](https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m2l3.pdf)
  corroborate the IS 456:2000 Table 18 gravity factor. [IITGN EQ03](https://www.iitk.ac.in/nicee/IITGN-WB/EQ03.pdf)
  example 1 independently gives 4,200 kN per floor and 3,000 kN at roof, using 300 m²,
  12/10 kN/m² dead and 4/1.5 kN/m² imposed. The example is an arithmetic reference, not proof of
  static-method eligibility or current-code compliance.
- New scalar values are `verified=false` registry entries with clause/source metadata and are
  tracked by actual use. Project-specific source compatibility and applicability remain human
  obligations. Tests exercise boundary/sign/refusal cases, tampering, UI invalidation, exports,
  independent arithmetic and solver superposition; passing tests do not establish adequacy.

## Explicitly still unavailable

Automatic seismic mass distribution, code-selected diaphragm behaviour/effective inertias,
code torsional scenarios, eligible-method/irregularity screening, automatic periods/spectra, vertical actions,
modal mass participation/response spectrum, design drift, wind/snow, all load patterns,
physical design sections and complete beam/column/joint/foundation design. The EQ26
combination-12 discrepancy is an example-reproduction issue only, not a missing code-compliance
capability or acceptance gate. The original experimental frame remains gross, first-order,
fixed-base mechanics. A separate [rigid-floor experiment](RIGID_DIAPHRAGM_EXPERIMENT.md)
uses one manually selected arithmetic case, offset and inertia factors; it is not code analysis
or a complete combination model. No result is construction-ready.

## Native workflow and reproducibility

1. In **Loads & seismic**, enter all six cells per level, including explicit zeros, from the
   lowest level to the roof. Supply the allocation/source note and confirm the restrictions.
   Calculate, inspect the per-level report, and optionally export a new JSON and text report.
   Editing clears the result and confirmation; opening a saved file restores inputs only.
2. **Review copy to force arithmetic…** is default-cancel and replaces only heights/weights.
   Other coefficients and the target source note remain the user's responsibility; its old
   result/confirmation is cleared. No frame load is made. Save the weight evidence separately;
   the destination arithmetic result does not embed its provenance. Copying refuses a
   level above the destination's 10,000,000 kN software bound; eight full-precision values
   fit its 320-character level fields.
3. Save each independently established linear frame source, add them in **Analysis** with the
   exact required names, choose a template mode and accept the default-cancel review. Factors
   are editable; editing a factor, source name or directional mode invalidates separate template
   evidence. The template evidence is not embedded in later frame output. Calculate the frame
   only after entering a basis note and reconfirming the separate multi-case limitations.
4. The included IITGN EQ03 arithmetic fixture produces 4,200 / 4,200 / 4,200 / 3,000 kN
   (15,600 kN total). Boundary, sign permutations, reversed source order, stale results,
   rehashed numerical tampering and default-cancel flows are tested, not code certified.
   `python tools/check.py` passed 2,698 tests and lint/format in the Linux offscreen test setup;
   a real source UI/file/modal smoke passed. Scratch graphics stubs are not shipped.
   The [Windows source/frozen gate](evidence/multicase-frame/windows-a60fc19.json) subsequently
   passed the same full suite and compared draft outputs; that runner is not clean-machine,
   physical-display, real-project or professional engineering acceptance.
