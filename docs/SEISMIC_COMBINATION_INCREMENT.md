# Experimental force arithmetic and concurrent frame combinations

**This is not a complete seismic design, code-complete load set, member design or a
construction tool.** The gross-section fixed-base frame has no diaphragm or code seismic
analysis. `design_building()` remains unavailable. A licensed structural engineer must
independently determine the applicable current code and amendments, engineering model,
actions, factors, member sections and all required checks.

## 1. Standalone horizontal-force arithmetic

On **Loads & seismic → Horizontal seismic-force arithmetic**, enter the source/basis note and all
coefficients, the independently chosen minimum coefficient, strictly increasing level heights
and one seismic weight per level, from bottom to roof. Zero weight is allowed at a level, but
at least one weight must be positive. Choose separate X and Y spectral ordinates; this calculator
uses the **same user-supplied minimum** for both. Confirm the displayed limitations and run.

For each direction the calculator evaluates the supplied values, without deciding whether
the method or numbers are applicable:

```text
Ah,raw = (Z/2) (I/R) (Sa/g)
Ah,used = max(Ah,raw, user minimum)
V = Ah,used * sum(Wi)
Fi = V Wi hi² / sum(Wj hj²)
```

It also shows cumulative storey shear and overturning from those scalars; reverse all forces
for the opposite direction. **No load is applied to the frame.** It does not itself estimate seismic
weight or live-load fractions, select a zone, period, spectrum or minimum, screen static-method
eligibility, calculate drift, accidental/dynamic torsion, vertical action or perform an earthquake
analysis. Limits of eight levels and 30 m are software bounds, not permission under a code.
The Bentley example used in tests verifies arithmetic only; its parameters do not establish
whether an actual structure is eligible for a static method.

A separate **Seismic weights from allocated floor loads** form can calculate draft fractions
and explicitly copy reviewed heights/weights here; it cannot infer or verify the underlying
allocation. [Exact inputs, limitations and sources](SEISMIC_WEIGHT_COMBINATION_PLAN.md).

## 2. Explicit multi-case elastic mechanics

In **Analysis → Concurrent multi-case frame combinations**, add saved single-case frame
results. They can be ordinary single cases, selected surface-frame components, or prescribed
lateral cases, provided their grids, material/section properties, engine/solver basis and
member topology match. Pairs and previously combined results are not source cases. Each
snapshot includes its original input/result; changes to a different workspace do not update it.
The solver replays each source before combining. A hash detects changes; it is not a signature
or evidence that the load is appropriate.

Enter a basis note and a unique source name for each case. **You must establish that the
sources are independent contributions and do not double-count loads.** Names such as DL, LL,
EQX and EQY are labels only; the program does not check their classification, completeness or
fitness for a project. In each named combination row, enter a signed factor for **every**
source, including explicit zeros. Adding a source creates blank cells, not implicit zeros.
Review and confirm the scope, then **Replay and combine**. The worker is cancellable. It
combines the corresponding nodes, reactions and member end actions pointwise, including the
signed line load, and checks numerical equilibrium. Factors and source responses are shown in
the report and full JSON.

The optional **IITGN 13-row illustration** is available only when there are exactly four
sources named DL, LL, EQX and EQY. It is a teaching example, **not a complete code set**: it
omits the 100:30 directional rule, wind, torsion and vertical action. Applicable editions,
amendments, load types, signs, eccentricities, serviceability and stability cases must be
independently established. Enter additional factors yourself only for sources you have separately
and correctly modelled; the application does not generate those sources or validate code
applicability. Signed user-entered factors are mechanics input, not evidence of a ULS or SLS
combination.

An additional optional draft tool generates **13, 25 or 73 rows** for one explicitly chosen
single-axis, horizontal 100:30 or three-axis 100:30:30 scenario. Code records are unverified;
all source cases, applicability, other load patterns and omitted project combinations still
require independent engineering. Its saved factor provenance is separate from the editable
multi-case result. [Detailed scope](SEISMIC_WEIGHT_COMBINATION_PLAN.md).

The current software bounds are 12 sources, 80 rows, the existing 3-by-3-bay/four-storey grid,
16 MB per multi-case worker message, a 240-second worker deadline, and 32 MB per combination
file. Individual source files retain their 4 MB limit. These are transport/model bounds, **not
engineering or code limits**, and resource or deadline failures publish no result. A particular
synthetic maximum-grid, 12-source/80-row case was tested; that does not prove every possible
combination or machine meets the deadline.

## 3. Simultaneous cuts and optional section-form copy

Enter a member tag and an explicit centreline distance from its i end, and choose **Inspect
concurrent cuts**. Each row contains the six actions from **one combination at that same
location**. The displayed minima and maxima identify their own combination and location and
include the full vector at that location. **Never assemble a fictitious vector by combining
independently controlling extrema.** These are centreline cuts, not automatically identified
physical beam/column faces, and they are not a validated design envelope.

After inspection, select one combination and choose **Review cut for section form…**. A
default-cancel confirmation identifies the combination, member, position, concurrent actions
and axis mapping. It copies only the shown actions and a trace label containing a result-hash
prefix to a
**blank** existing section-assessment form. It never runs a check, chooses a material, cage,
effective length, geometry or code basis, or supplies an acknowledgement. Existing unsaved
section work is separately protected. Verify the selected ULS status, actual physical design
section, frame axes, model and all omitted checks **before** using even the draft subcheck.

The restricted mappings are:

- A column's local x is global +Z, local y is global −Y and local z is global +X. For a
  positive-face cut, the section-form compression is `−local Fx`, its `Mx` is `−local Mz`,
  and its `My` is `−local My`. Axial tension is refused by the short-column P–M form.
- A beam's positive top-compression section moment is `−local My`. The existing pure-bending
  flexure form cannot represent axial force, torsion or out-of-plane bending: the copy is
  refused unless those actions are **exactly zero**, even if tiny numerical residuals make that
  restrictive. Near-zero moment outside the tool's numerical domain is also refused.

The copy does not check shear, torsion, biaxial beam behaviour, stability, cracked stiffness,
physical joint dimensions, full reinforcement/anchorage, ductile detailing, joint design,
foundations, seismic design or code compliance. The existing shear/torsion tool refuses
classified earthquake actions. Existing component checks remain based on unverified code data;
a passing subcheck is not full member or building approval.

## 4. Relative joint translations across entered combinations

After a multi-case run, the **Translations** tab shows the signed global X/Y difference between
vertically aligned upper and lower column-end joints for **each entered combination and each
column line**, plus each difference divided by the explicitly entered uniform storey height.
The lower node of an upper storey is the node at the level immediately below, not the ground
node. The companion X/Y values on a line are concurrent; the report also identifies each
storey's independent signed minimum, maximum and largest absolute value for each direction,
with that governing combination, column and its concurrent companion. Never combine extrema
that come from different lines. Exact ties use the first entered combination, then the frame's
column order. Use **Export relative translations…** to save the complete report to a new file.
Editing inputs clears it; reopening the combination JSON restores unconfirmed inputs, not results.
The translations are derived from the existing validated result and are not separately stored in
or added to its JSON format.

These are **unamplified, first-order elastic joint translations, NOT code drift checks**. The
model has no rigid diaphragm, cracked stiffness, P-delta, automatic accidental/dynamic torsion,
centre-of-mass response, code seismic actions or applicability screening. There is no drift
amplification, applicable service combination, limit, pass/fail or adequacy check. The user
must independently establish the suitable model, required load cases, deflection amplification,
torsional effects and code provisions. Signed factors are not automatically service factors.
This output cannot establish a safe building or be used for construction.

## Files and tests

Save JSON and text reports to **new** filenames from the relevant panel. Reopening restores
inputs only and clears the scope confirmation; run again. Editing invalidates the result.
The independent [PyNite comparison](evidence/multicase-frame/README.md) checks synthetic
mixed gravity/lateral combinations, simultaneous cuts and extrema under shared elastic-model
assumptions. The later translation extraction is also tested against hand-built displacement
fixtures and an independently assembled 3D stiffness solution for mixed forces and signed
combinations. Neither is real-building, current-code, seismic or professional validation.

The [Windows `ac1aaa3` source/frozen run](evidence/multicase-frame/windows-ac1aaa3.json)
passed for the earlier arithmetic and concurrent combinations. It predates the multi-case
Translations tab and the expanded reviewed-column packaging smoke; a new source/frozen build
is needed for those changes. Real-machine DPI, clean-machine acceptance and professional
engineering review remain open.
