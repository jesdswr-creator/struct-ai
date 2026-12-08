# Plan — two explicit cases for the experimental frame

The user asks to continue the remaining work and verify it. This bounded increment adds
**mechanics-only comparison of two explicit static cases** to the existing regular-grid frame.
It does not implement a building-design pipeline or waive engineering review.

## Contract and safety boundaries

- Both cases use the **same** explicit uniform grid, member sections, material, fixed bases
  and centreline modelling assumptions. Case A is the existing five-component load input;
  case B requires all five signed components explicitly, including zeros. No automatic
  self-weight, tributary loads, combination factors, code cases, wind or seismic loads.
- Solve the two load patterns separately using the same existing linear frame solver and
  validate each case and its member statics. If either case fails, is cancelled, times out
  or the worker exits abnormally, publish no pair or partial comparison.
- Report the minimum and maximum of each individual local member action over the **two
  solved cases and the full member length**, with the controlling case and location. Each
  component may control at a different case or location: the six extrema are **not a
  concurrent force vector**, not a load combination, not a code design envelope and must
  not be used directly as a member-design action. Do not auto-transfer to section tools.
- Deterministic ties select case A. Verify unchanged topology, geometry and case inputs;
  derive envelope values from each validated case's exact single-case extrema. Revalidate
  stored envelopes, and preserve integrity hashes and existing v1/v2 files and reports.
  Hashes remain change detectors, not signatures or proof of engineering correctness.
- Limit this increment to two cases. The frame-pair worker has a bounded 2,000,000-byte
  message limit (other workers retain 1,000,000); frame files/reports have a 4,000,000-byte
  bound (section workspaces retain 2,000,000). The limits leave measured headroom at the
  maximum grid but are not an exhaustive proof for every valid numeric input. A new versioned
  result contains both complete cases and the comparison. Reopen restores only inputs,
  clears confirmation and requires a new run.
- Keep UI inputs initially blank; toggling or editing either case discards a current result.
  Cancellation, busy coordination, new-only save and the 60-second worker deadline still
  apply. Existing single-case workflows continue unchanged.

## Checks before any pass claim

Independent 2D/3D stiffness and statics comparisons for different and opposite signed cases;
non-concurrent and tie controls; zero/invalid/missing values; every extrema component and
location; tamper with a recomputed hash; v1/v2 fixtures; all-or-nothing failures; actual
maximum-grid worker transport and save/reopen; UI validation/edit/cancel/reopen; and actual
source/frozen Windows UI/file comparisons. Re-run full regression and report the exact source
commit/run and any gaps. Synthetic mechanics tests do not establish correct project inputs,
current-code compliance, clean-machine acceptance, physical-DPI fit or engineer equivalence.
