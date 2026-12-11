# Experimental rigid-floor arithmetic case — not seismic design

This is a **partial mechanics increment**, not the requested complete automatic seismic,
load-combination or member-design pipeline. `design_building()` remains blocked. No result is
approved for construction. The arithmetic source uses user-supplied, unverified coefficients,
minimum, spectral ordinates, elevations and weights; no code, site, soil, period, spectrum or
analysis-method eligibility is selected or checked. In particular, attaching that arithmetic to
a frame does **not** turn it into IS 1893 analysis.

## Exact modeled case

- One regular, fixed-base, 1–3 by 1–3 bay, 1–4 storey centreline frame, with one uniform
  geometry/material and prismatic Euler–Bernoulli beams and columns. Software limits are not
  building-code eligibility limits. Every other original grid load must be explicitly zero;
  there is no gravity, self-weight, wind, vertical shaking or other simultaneous action.
- A current `seismic-force-arithmetic-v1` snapshot supplies one X or Y set of positive
  `W h²`-distributed floor forces. The user chooses **one** direction and sign. The source's
  heights must match the physical floor elevations to numerical tolerance; applied-load moments
  use the actual grid elevations. This is force arithmetic, not an automatic seismic mass model.
  If the earlier weight-to-arithmetic copy was used, the arithmetic snapshot does not embed the
  weight calculation's provenance; retain and review that weight file separately.
- The force at each level acts at the geometric floor centre plus a **manually entered** offset
  in the perpendicular direction. Positive offset is +Y for X force, +X for Y force; the
  corresponding master torque is `Mz = -Fx * offset` for X or `Mz = Fy * offset` for Y.
  The offset is limited to the grid extent by a software bound. Neither actual mass centres nor
  centre of resistance, dynamic amplification, accidental eccentricity, design eccentricity or
  the necessary eccentricity/sign scenarios are calculated or checked. Historical references
  to `1.5 e_s + 0.05 b` and `e_s - 0.05 b` show why a single arbitrary offset is insufficient;
  amendments and project applicability remain to be reviewed from controlled sources.
- A separate artificial master is located at the geometric centre of each floor. The OpenSees
  `rigidDiaphragm` and `Transformation` constraint handler enforce in-plane translation and
  rotation: `ux = Ux - (y-yc) Rz`, `uy = Uy + (x-xc) Rz`, `rz = Rz`. Physical nodes keep
  independent vertical translation and rotations about X/Y. Rigid floor behaviour is an
  **assumption**, not a slab model, diaphragm strength/flexibility check or evidence that the
  actual floor is rigid. There is no P-delta or dynamic analysis.
- The user explicitly chooses separate beam and column multipliers, each between 0.01 and 1
  as a software bound. Each factor multiplies **both local bending inertias** of every member
  of that family; cross-sectional area, St-Venant torsion constant and shear modulus remain gross.
  No code factor, cracking analysis, design appropriateness or required stiffness model is
  inferred. User-entered factors can be inappropriate even when the solver succeeds.

The report lists the input assumptions, source hash, floor forces/master motions, effective
properties, six-component global equilibrium, all nodal motions, reactions, member end actions,
centreline cuts and unamplified storey translations. These are **one-case centreline actions**,
not a complete combination, physical-face design forces, code drift checks or reinforcement.

## Native workflow

1. In **Loads & seismic**, complete and calculate the horizontal arithmetic with independently
   reviewed inputs. The calculator itself applies nothing to the frame.
2. In **Analysis**, complete the existing grid form, setting all five original beam/joint loads
   explicitly to zero. Select **Use a separate rigid-diaphragm arithmetic case** and explicitly
   attach the current arithmetic. The attachment is a snapshot; later source edits do not update
   it. Replacement is default-cancel and rechecks the source after the modal review.
3. Choose direction, sign, perpendicular offset and both explicit inertia factors. Review the
   limitations and reconfirm scope, then run the isolated, cancellable process. A changed input,
   cancellation or worker error cannot publish an old/partial result.
4. Save JSON or a readable report to a new file. Opening restores the checked source snapshot
   and scenario inputs only, with scope unconfirmed; rerun is required. Hashes are change
   detectors, not signatures or proof of suitable engineering assumptions.

The existing gross-stiffness/no-diaphragm multi-case workspace **refuses** rigid-floor results;
it must not superpose incompatible stiffness/constraint models. Even multiple rigid cases alone
would not supply the missing gravity cases, independent loading patterns or required project
combinations. A future integration must explicitly support all relevant scenarios and verify
identical stiffness/constraint models before superposition.

## Software evidence and remaining work

`tests/frame_3d_reference.py` assembles an independent classical 3D element stiffness matrix and
eliminates rigid-floor constraints with its own reduced generalized-coordinate transformation.
Six cases compare **every** physical displacement, base reaction and local member-end action for
both axes, both signs, centred/eccentric loads and several user multipliers. A separate hand
fixture checks floor forces, offset moments and global resultant. Runtime result validation also
checks rigid kinematics, member constitutive forces, free-DOF and generalized-floor equilibrium,
base reactions, section cuts, translations and global balance; rehashed corruption is refused.
The maximum software grid, real spawned process, cancellation, native UI snapshot/reopen, modal
race and offscreen minimum-size controls are exercised. A separate [PyNite matrix comparison](evidence/rigid-frame/README.md)
covers ten synthetic cases and 33,600 scalar checks, with an independently coded diaphragm
reduction; it is not physical validation. The [Linux source checkpoint](evidence/rigid-frame/source-crosscheck.json)
passed 2,750 tests and the source smoke. The [Windows CI checkpoint](evidence/rigid-frame/windows-ea8cf6a.json)
passed 2,749 tests and compared the source and frozen rigid result and report. These are **software
checks**, not independent professional acceptance or proof of seismic applicability; neither
runner establishes clean-machine or physical-display acceptance.

Still required: controlled edition/amendment review; verified hazard, period, spectrum and
minimum-force rules; project eligibility and irregularity checks; complete seismic weight and
mass take-down; proper centre-of-mass/resistance and torsion scenarios; required dynamic/modal,
vertical and drift procedures; appropriate gravity, wind and service/load-pattern cases;
compatible concurrent code combinations; physical design-section actions; complete beam,
column, joint and foundation design; and independent real-project review. EQ26 combination 12
is only an informal historical sanity check; its unresolved mismatch is not a code-compliance
gate. Unsupported building design remains fail-closed.
