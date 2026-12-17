# Columns — short-section draft assessment and self-review

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

**The current EQ26/mixed-cage Windows draft is published at source 98702ee.**
[Download/instructions and exact hashes](WINDOWS_DRAFT_BUNDLE.md).
The earlier **099ef0e** bundle contains the original uniform-cage column tool only.

The current source also supports an **explicit alternating two-diameter cage** and
[128 opt-in EQ26 reference section inputs](EQ26_REFERENCE_COMPARISON.md). These additions are
**not present in the earlier 099ef0e EXE**; check the bundle manifest/publication record.
The critical EQ26 Table 27 / combination 12 is retained as a failure for both conditional
bar-placement interpretations. [New evidence](evidence/eq26/README.md).

The seventh native tool now assesses a **supplied short rectangular column and symmetric
perimeter cage**. It returns signed P–M curves for both axes, same-Pu capacities, biaxial and
minimum-eccentricity checks, longitudinal subchecks and a traceable report. It is not automatic
reinforcement selection, complete column detailing or whole-building design.

**Historical 099ef0e source verification: 964 tests passed, zero skips; Ruff/format/pip checks passed.**
The source smoke also passed **20 command paths, 17 desktop flows and nine assistant protocol
flows**. **Windows/Ubuntu also pass all 964 tests**, and the actual native Windows frozen EXE
passes the solver, 20-command, 17-desktop/61-file and nine-assistant/eight-file gates.
The assistant used prescribed HTTP fixture replies, not a live Ollama model.
[Detailed evidence](evidence/columns/README.md) · [Independent calculation/source basis](research/M3_DRAFT_DESIGN_BASIS.md).

## Use it inside the app

1. Open **Calculate** and choose the column tool in the unified selector. Switching an edited
   workspace asks before discarding it. A new form starts empty, with applicable groups visible;
   turn off **Show all inputs** for optional guided steps.
2. Enter section dimensions, explicit material curve and the **uniform or alternating** cage.
   For alternating diameters, both face counts must be odd: primary bars occupy corners/even
   positions and alternate bars the intervening positions. Supply both diameters; no equivalent
   diameter or placement is inferred. Counts include corners on each face; each corner is counted
   once. Trace lists actual bar coordinates/areas. **Offsets are not nominal cover or an adequate-
   ties check.** All-pair geometric overlap checking is not full code spacing adequacy.
3. Supply unsupported length, effective lengths for both bending planes and their external
   calculation reference. The app does not determine k factors or frame stability.
4. Supply already-factored compression and signed Mx/My. Review the labelled axes and units.
   Both short-column ratios must be strictly below the sourced threshold; slender cases refuse.
5. **Choose the calculation method manually.** The two methods are explained below. The assistant
   cannot choose or switch them. A SAMPLE is optional and explicitly labelled, not a default design.
6. Review all inputs and acknowledge the unverified data, then **Run calculation**. The first
   **Result** tab summarizes the returned status and checks; inspect **Quantities, Checks, Trace,
   JSON and P–M curves** for detail. The main Checks page has a failed-only filter.
7. In P–M curves, select X/Y and **Raw strain curve / Inner convex polygon**. This display switch
   does not change the calculation method. The cross is the actual action projected on that axis,
   **not a biaxial pass**. Exact plotted values are available in the coordinate table.
8. Save/Open uses the existing section-workspace format; reopening is historical until rerun.
   Outputs exports the unchanged input/result JSON and Markdown trace. Any edit clears current
   results, plot and exports. No section enlargement or reinforcement change happens automatically.

![Actual native column result, explicit conservative method](screenshots/columns/light-1366x768-scale-1-pass-x.png)

## A real issue found during self-review

The original coarse curve plot missed narrow nonconvex regions. Independent hand-formula
sweeps found them; the verification now samples more densely and at material transitions.
**Both original counterexamples remain fixed regression tests, and direct mode fails them.**
The raw curves and capacities were not replaced by an inflated convex hull.

| Explicit method | Behaviour |
|---|---|
| Direct strain curve | Solves axial equilibrium directly. Detected raw nonconvexity fails a numerical-verification CheckResult; the run is REVISE SECTION and its raw capacities are diagnostic only. |
| Conservative inner domain | Adds an explicitly selected software restriction, **not an IS-code factor**. Intersects inward half-planes of the sampled curve. At the actual Pu, uses the smaller of that bound and the direct axial-root capacity; returns raw/used values and each reduction. Raw nonconvexity remains visible. |

The convex polygon is an inner restriction of the sampled geometry, not proof of a universally
convex exact constitutive locus. The actual-Pu root is mandatory; **do not use the plot as a
capacity lookup for another load case**. Numerical verification is not current-code verification.
A passing conservative subcheck is not permission to disregard missing member/detailing checks.

![Actual failed direct-mode numerical checks](screenshots/columns/dark-1366x768-scale-1-nonconvex-checks.png)

## Recorded SAMPLE — not a suggested real design

400×500 mm, M25 / declared representative cold-worked Fe415, ten Ø20 bars, 50 mm bar-centre
offsets, 3200 mm supplied unsupported/effective lengths, Pu=1200 kN, Mx=90 kN·m, My=65 kN·m.
The SAMPLE explicitly selects the conservative method. It is not an automatically sized cage.

| Returned item | Value |
|---|---:|
| Raw X same-Pu capacity | 273.8161796123825 kN·m |
| Used X capacity | 273.8152614127993 kN·m |
| X reduction | 0.0009181995831681888 kN·m |
| Raw Y same-Pu capacity | 230.22316473994002 kN·m |
| Used Y capacity | 230.22303334677454 kN·m |
| Y reduction | 0.00013139316547494673 kN·m |
| Maximum load-contour utilisation | 0.43208905003392817 |
| Selected subchecks | 15 PASS; raw nonconvexity warning retained |
| Actual-use warning | **UNVERIFIED CODE CONSTANTS USED: 38** |

[Full returned SAMPLE JSON](evidence/columns/sample-run.json) ·
[Exact trace, bar equilibrium and code provenance](evidence/columns/sample-trace.md).

The entire catalogue is **181 records, all unverified** (177 numeric, four missing). The 22 new
column records cite public IS 456 archive/teaching sources. Current-amendment compliance still
refuses; accessible public text is not a controlled/current-code review.

## What has been independently checked

- 24 analytical hand points: partial/full compression and axial endpoint, both axes, Fe415/500.
- A separate 20,000-strip quadrature and different axial-root algorithm; cage symmetry, reversal,
  rotated axes, displaced concrete, alpha endpoints and minimum eccentricity.
- Independently clipped conservative domains, fixed nonconvex regressions, no capacity inflation,
  randomised material/load checks, and other aspect ratios/cages.
- Actual native workers, scope/missing-data refusals, failed-status exports, save/reopen/rerun,
  assistant failure retention, and source CLI/file parity. No mocked engineering answers.
- 72 real column screenshots at both themes and normal/125%/150% logical scales. Visual review
  caught and fixed a dark-canvas contrast defect; new pixel tests verify the actual paint output.
  [Gallery, exact sizes and review limits](screenshots/columns/README.md).

## Still unfinished — no complete-designer claim

- Full raw-locus acceptance and controlled/current-code verification;
- ties, column shear, full cover/spacing, laps, anchorage, confinement and automatic cage design;
- IS 13920 ductile detailing, strong-column/weak-beam and beam-column joint checks;
- building input/plan model, loads/combinations, validated 3D analysis, modal/seismic/drift/P-delta,
  member envelopes, automatic bars/BBS and construction reports/drawings;
- M2 fire/max-crack/deflection-chart routes; live-model/30-prompt, target-hardware, installer and
  new clean-Windows acceptance.

The **older published aa389c4** Windows bundle is the six-tool Ollama build and
**does not contain these columns**. The actual M3 Windows source/frozen gates now pass;
[the evidence record](evidence/columns/README.md) distinguishes preliminary builds from the
separately completed **099ef0e / run 46595420539** publication. A successful build alone is not
a download, and the published artifact still does not establish clean-machine acceptance.

Developer-only reproduction is also available via `--column-interaction input.json` with
new `--output`, `--report` and `--error-output` files. Ordinary desktop use needs no command
prompt. User building samples will add to the verification effort, not replace it.
