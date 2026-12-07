# Experimental regular 3D frame — mechanics only

**This is not a building design, a code check, a seismic analysis, or construction evidence.**
A licensed structural engineer must determine the real model, loads and code applicability.
If an actual structure does not satisfy the exact simplifications below, this tool is not a
substitute for the missing behaviour. `design_building()` remains unavailable.

## Run it in the native desktop

On **Analysis → Experimental 3D regular-frame analysis**, enter every field. Nothing is
prefilled. Confirm the specific scope and select **Run experimental frame**; the worker
runs in a separate process and **Cancel** terminates it. The small bounded model has a
60-second software deadline, including startup and process exit, followed by bounded cleanup;
a timeout or abnormal exit discards the result. A result is published only after a clean
child-process exit. A separate bounded pipe reader prevents an incomplete worker message
from blocking the deadline supervisor.
All coordinates use global X/Y
horizontal and Z upward. A positive beam line load acts downward; signed joint forces act
in global axes. Each joint force is applied at *every elevated grid joint*. Each X or Y
line load is applied to *every* beam of that direction on *every* level. A zero must be
entered explicitly. **No self-weight is automatically included.**

The readable result lists input assumptions, section properties, every node, fixed-base
reaction, member-end action, six equilibrium residuals and single-case member section cuts
and component extrema. The JSON has unrounded values, engine/solver versions and an
integrity hash. Save a **new** `.frame.json` or a readable
`.txt`; existing paths are refused. Reopening a result restores **inputs only** and requires
scope confirmation and a fresh run. Editing any input discards the current result and
export capability. These files are separate from section workspaces and PDF intake. Hashes
are recomputable change detectors, not signatures, engineering approval or proof of origin.

## A small synthetic UI test

These are test numbers only, **not values for an actual building**. In the Analysis panel,
enter the following, confirm the experimental scope and run:

| Input | Value |
|---|---:|
| X bays / Y bays / storeys | 1 / 1 / 1 |
| Each X bay / Y bay / storey height | 4 / 5 / 3 m |
| Beam width / depth | 300 / 500 mm |
| Column X / Y dimensions | 400 / 500 mm |
| Elastic modulus / Poisson ratio | 25,000 MPa / 0.2 |
| Each X / Y beam downward load | 10 / 20 kN/m |
| Each elevated joint Fx / Fy / Fz | 5 / -3 / -10 kN |

The result should have eight nodes, eight members and a global applied resultant about
the origin of `(20, -12, -320, -764, 700, -74)` in kN and kN·m. All six displayed
numerical residuals should be within their printed tolerances. In current source, the first
X beam (member 5) should have an interior minimum local My about −11.2645 kN·m at
x ≈ 1.68566 m from its i end. This is a single-case centreline cut, not a design action.
Change an input to check that the old result disappears; reopen a saved result to confirm
that only inputs return and scope confirmation is required again. These checks are not
structural acceptance.

## Precisely implemented

- One uniform rectangular grid: 1–3 bays in each direction, 1–4 storeys, X/Y bay centreline
  spans 1–12 m, storey height 2–6 m. Prismatic solid rectangular beams/columns, common
  centreline joints, fixed bases, one entered elastic modulus and Poisson ratio.
- One signed static case, with constant global point force at all elevated joints and
  full-length uniform vertical load on every X and Y beam. Computational bounds on
  dimensions, loads and material values are **software limits, not building-code rules**.
- Euler–Bernoulli 3D elastic frame elements and linear transformations in OpenSeesPy.
  Gross properties, no shear deformation; `G = E / [2(1 + Poisson ratio)]`. A beam's
  `Iy = width × depth³ / 12` and `Iz = depth × width³ / 12`; for a column with local
  z = global X, `Iy = Y-size × X-size³ / 12` and `Iz = X-size × Y-size³ / 12`.
- The solid rectangle St-Venant torsion constant is evaluated using 100 odd terms of the
  convergent series `J = a b³/3 [1 - 192 b/(π⁵ a) Σ(tanh(nπa/(2b))/n⁵)]`, where
  `a ≥ b > 0` and odd `n = 1, 3, …, 199`. The omitted positive tail is bounded by
  `1/(4 × 199⁴)` before its multiplier. This mathematical property is not an Indian
  Standard provision and does not design a torsion cage.
- Element local axes, right-handed: X beams `(+X,+Y,+Z)`, Y beams `(+Y,-X,+Z)`,
  columns `(+Z,-Y,+X)`. End actions use the solver's local convention; nodal reactions and
  displacements are global. All six resultants/moments are checked about the global origin
  against fixed-base reactions with disclosed floating-point tolerances.
- Single-case local section cuts are recovered from statics along each centreline member.
  Cuts act on the **positive local-x face of the left segment**, so they oppose the i-end
  actions and match the j-end actions. The signed beam distributed load is `qz = -w_down`;
  columns have no distributed load. For a distance `x` from end i, cut forces are
  `(-Fxi, -Fyi, -Fzi-qz*x)` and moments are
  `(-Mxi, -Myi-Fzi*x-qz*x²/2, -Mzi+Fyi*x)`. All six j-end actions are checked against
  the recovered cuts. In addition to ends and quarters, an interior zero-shear location
  is included when present. Those candidates yield each component's extrema for the
  **one** uniform-load case within floating-point arithmetic. They are not multi-case,
  code-factor or design envelopes and are not physical column-face design sections.
  V1 end-only evidence remains readable and retains its original result hash/report;
  reopening either version still restores inputs only. If station/end consistency,
  finiteness, global equilibrium or solver checks fail, no result is published.
- No Indian Standard constant is consumed. A passed numerical equilibrium test is necessary
  but cannot establish correctness of the real-world input, assumptions, stiffness, loads,
  compliance or structure. The result deliberately declares `building_design_available=false`
  and `verified_code_compliance=false`.

## Explicitly not implemented

No PDF-to-grid conversion, arbitrary/irregular geometry, offsets, diaphragms, slabs,
tributary distribution, automatic self-weight, walls, braces, springs, foundation/soil,
release conditions, settlements, construction stages, cracked stiffness, P-delta,
nonlinear analysis, mass, dynamics, wind/seismic analysis, drift, code load factors,
load combinations, multi-case/design force envelopes, design, reinforcement, BBS or drawings.
Do not apply this output as a section design action or as evidence of building safety.
The existing component forms require their own independently established inputs.

## Tests and open acceptance gates

The test suite includes: independent hand axial shortening for 1, 2 and 4 storeys;
an independently assembled 2D portal stiffness solution for X and Y directions,
comparing displacements, base reactions and beam-end forces under signed lateral,
vertical and uniformly distributed loading; a separately assembled 3D stiffness matrix
comparing every nodal displacement, reaction and local end action for several explicit
regular-grid cases; hand-statics section cuts under signed uniform loading, asymmetric
end forces, unloaded columns and torsion, plus endpoint/extremum and corrupted-file
refusals; rectangular torsion benchmarks; global resultant/equilibrium,
load-sign reversal and stiffness scaling; all input bounds,
nonfinite/solver/imbalance refusal; shared-domain isolation; actual spawned jobs;
independent-process direct-service/GUI equality; UI cancellation, stale-result invalidation,
no-overwrite and reopen. The bounded process tests also cover a silent hang, a result sent
before a hang or abnormal exit, cancellation after a provisional result, incomplete or
malformed messages, a full progress queue, early child termination and cleanup. An observed
Linux native MPI listener/shutdown limitation is recorded [separately](NATIVE_RUNTIME_OBSERVATIONS.md):
the test library opened a listener on all interfaces. Avoid exposing solver processes to
untrusted networks; Windows network behavior has not been assessed.
The regular, uniform-load cases do not exercise an independently benchmarked asymmetric
torsional building response. The 3D reference uses the same element theory and torsion
series, not an independent commercial analysis program. These are synthetic cases, not
full 3D building acceptance.

The Windows workflow additionally runs real source and frozen native UI/process/file
smokes and compares the complete JSON and text outputs on the same build host before
publishing an EXE/runtime bundle. [Windows CI checkpoint 2749f75](evidence/grid-frame/windows-2749f75.json)
passed 2,255 full-suite tests, 23 worker and 24 station tests (the targeted tests overlap),
and source/frozen frame and all other bundle gates. On that runner the entire frame JSON and
report matched source-to-frozen and the source fixture hashes. This evidence is for one
synthetic single-load case, not multi-case design or independent building verification.
The [earlier 0ba238f checkpoint](evidence/grid-frame/windows-0ba238f.json) predates station
recovery. The **2749f75 binary also predates the subsequent shear/torsion scope guard** in
current source. The [later 1a0e49b Windows checkpoint](evidence/shear-scope/windows-1a0e49b.json)
includes the guard and passed the full suite and its own source/frozen frame comparison.
Clean no-Python Windows, real-drawing, physical-DPI, independent building-analysis and
licensed-engineer acceptance remain open.
