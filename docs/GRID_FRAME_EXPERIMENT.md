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
reaction, member-end action and six equilibrium residuals. The JSON has unrounded values,
engine/solver versions and an integrity hash. Save a **new** `.frame.json` or a readable
`.txt`; existing paths are refused. Reopening a result restores **inputs only** and requires
scope confirmation and a fresh run. Editing any input discards the current result and
export capability. These files are separate from section workspaces and PDF intake. Hashes
are recomputable change detectors, not signatures, engineering approval or proof of origin.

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
  columns `(+Z,-Y,+X)`. Local member output is the solver's force/moment **at end i
  then end j**; it is not a station force diagram or an envelope. Nodal reactions and
  displacements are global. All six resultants/moments are checked about the global origin
  against fixed-base reactions with disclosed floating-point tolerances. If the solver fails,
  yields nonfinite results or fails equilibrium, no result is published.
- No Indian Standard constant is consumed. A passed numerical equilibrium test is necessary
  but cannot establish correctness of the real-world input, assumptions, stiffness, loads,
  compliance or structure. The result deliberately declares `building_design_available=false`
  and `verified_code_compliance=false`.

## Explicitly not implemented

No PDF-to-grid conversion, arbitrary/irregular geometry, offsets, diaphragms, slabs,
tributary distribution, automatic self-weight, walls, braces, springs, foundation/soil,
release conditions, settlements, construction stages, cracked stiffness, P-delta,
nonlinear analysis, mass, dynamics, wind/seismic analysis, drift, code load factors,
load combinations, station forces/envelopes, design, reinforcement, BBS or drawings.
Do not apply this output as a section design action or as evidence of building safety.
The existing component forms require their own independently established inputs.

## Tests and open acceptance gates

The test suite includes: independent hand axial shortening for 1, 2 and 4 storeys;
an independently assembled 2D portal stiffness solution for X and Y directions,
comparing displacements, base reactions and beam-end forces under signed lateral,
vertical and uniformly distributed loading; a separately assembled 3D stiffness matrix
comparing every nodal displacement, reaction and local end action for several explicit
regular-grid cases; rectangular torsion benchmarks; global resultant/equilibrium,
load-sign reversal and stiffness scaling; all input bounds,
nonfinite/solver/imbalance refusal; shared-domain isolation; actual spawned jobs;
independent-process direct-service/GUI equality; UI cancellation, stale-result invalidation,
no-overwrite and reopen. The bounded process tests also cover a silent hang, a result sent
before a hang or abnormal exit, cancellation after a provisional result, incomplete or
malformed messages, a full progress queue and cleanup. The regular, uniform-load cases do
not exercise an independently benchmarked asymmetric torsional building response. The 3D
reference uses the same element theory and torsion series, not an independent commercial
analysis program. These are synthetic cases, not full 3D building acceptance.

The Windows workflow additionally runs real source and frozen native UI/process/file
smokes and compares the complete JSON and text outputs on the same build host before
publishing an EXE/runtime bundle. [Windows CI checkpoint 2157b0a](evidence/grid-frame/windows-2157b0a.json)
passed these stages and published a draft bundle; that binary **predates** the subsequent
frame deadline and clean-exit changes. It must not be mistaken for a build of later source.
Clean no-Python Windows, real-drawing, physical-DPI, independent building-analysis and
licensed-engineer acceptance remain open.
