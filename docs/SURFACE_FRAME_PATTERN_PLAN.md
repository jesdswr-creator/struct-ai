# Planned increment — a selected one-way surface pattern in the frame experiment

## Intent and safety boundary

Connect the existing one-way take-down to the existing experimental elastic frame **only**
through an explicit, reviewable native-UI action. This is an incremental mechanics experiment,
not slab design, building-load generation, code combinations, seismic analysis or a complete
structural designer. `design_building()` remains unavailable; all existing engineering and
independent-review gates remain open.

The isolated take-down retains its original meaning: calculating it does not automatically
change or solve the frame. In Analysis, the user may attach an **immutable snapshot** of the
current, intact take-down and choose **dead only** or **imposed only**. Editing the source
form later does not update that snapshot; the UI must say this prominently and allow clearing
or explicitly replacing it. Show the source hash, level pressures and panel direction. Opening
saved frame evidence restores the attached snapshot and editable frame inputs, but not a current
result or frame-scope confirmation. A fresh explicit confirmation and run are required.

The first increment is intentionally restrictive:

- The frame and take-down must have exactly matching numbers of X/Y bays, storeys and bay
  spacings. No interpolation, projection, averaging or silent grid change.
- Run exactly **one** selected, unfactored surface component at a time. All five original
  uniform beam/joint case fields must be explicitly zero. No self-weight or additional wall,
  beam, column, point, lateral or other load is added. Other sources remain omitted, not
  assumed absent in reality. Reject, rather than truncate, any segment exceeding the existing
  1,000 kN/m frame software bound.
- The attachment is mutually exclusive with case B, manual combinations and prescribed
  lateral mode. No automatically generated load combinations, load factors or envelope are
  available for it in this increment.
- Every beam on every level receives its own explicit uniform downward load, including
  zero on the nonreceiving direction. X-spanning panels load Y beams and vice versa. Preserve
  edge/interior and level differences; the existing station calculations must use each actual
  member's line load, not the old global directional value.
- Run through the existing isolated/cancellable OpenSees job. Publish no partial result on
  refusal, cancellation, inconsistent mapping, unbalanced response or forged evidence.
  Label the solved component and its omissions in the report and full JSON. The result is
  not a member design or permission to construct.
- Use a new versioned result, retaining the complete checked source take-down, exact grid,
  selected component and per-member applied loads. Reconstruct the mapping, global resultant,
  topology, station loads and support equilibrium when opening or validating results. Hashes
  bind content but are not signatures or engineering approval. Preserve old result versions,
  their hashes, and existing modes without modification.

## Required verification before a completion claim

Exercise both span directions, edge/interior lines, one/two/three bays, different level
pressures, explicit zeros, maximum grid, exact-limit and over-limit line loads, grid mismatch,
nonzero original case loads and invalid/stale/forged input. Check the selected force and first
moments by independent panel-by-panel assembly, support equilibrium, unloaded beam stations,
and native attach/clear/replace/selection/reconfirmation, cancellation and save/reopen.
Recheck old source/frozen fixtures and historical result compatibility. A separate independent
frame-program comparison should cover distinct floor and edge/interior loads in both directions;
agreement is limited to shared idealised linear-elastic assumptions. Include the new UI/process
flow in source/frozen Windows smoke, then run full source and Windows quality/packaging gates.
If any gate cannot be observed, report it as pending rather than passing.
