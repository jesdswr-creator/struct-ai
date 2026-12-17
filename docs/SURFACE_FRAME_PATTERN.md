# Explicit surface-load snapshot in the experimental frame

**Mechanics experiment only — not slab design, code loading, seismic analysis or a building
design.** A licensed structural engineer must establish the real load path, complete actions,
model assumptions and applicable codes. `design_building()` remains unavailable.

## What changes, and what does not

The separate [one-way take-down](SURFACE_LOAD_TAKEDOWN.md) still applies **nothing** when
calculated. The native frame form can explicitly attach a snapshot of its current result and
solve **one selected, unfactored component** (dead **or** imposed). Each full-length receiving
beam segment gets its own load: edge/interior values and different floors are preserved. No
averaging, default combination or automatic transfer occurs. The nonreceiving-direction beams
are explicitly zero.

This narrow case includes **no other loads**. All five original frame beam/joint load fields
must be explicitly zero; beam/column self-weight, walls and all other loads are omitted. This
does **not** mean that they are absent in a real structure. Surface-frame mode cannot be
combined with case B, manual combinations or prescribed lateral forces; it does not calculate
seismic weight, a design envelope, member design or a slab response. Do not paste an average
surface load into the ordinary uniform frame inputs or treat the resulting frame actions as
construction or section-design actions.

The two forms must have exactly the same X/Y bay counts and spacings and number of levels.
Grid mismatches refuse rather than snap, project or interpolate. Every selected segment load
must be at most **1,000 kN/m**, the frame's software limit; the program refuses larger values
rather than clipping them. This bound is not a code rule or a strength criterion. Panel
pressures remain subject to the [take-down's own bounds and assumptions](SURFACE_LOAD_TAKEDOWN.md).

## Native UI

1. In **Loads & seismic**, enter and review all take-down inputs, select the actual one-way
   span, confirm the load-path assumptions and **Calculate take-down**. The calculated report
   remains a standalone statics result and does not itself change the frame.
2. In **Analysis → Experimental 3D regular-frame analysis**, enter the matching grid,
   sections and elastic properties. Enter explicit **0** for each of the five original
   uniform beam/joint loads. Disable the second case and prescribed lateral pattern.
3. Select **Attach current take-down**. This copies an intact checked **snapshot**, not a live
   link, and clears the frame confirmation. The displayed hash, direction, grid dimensions,
   levels and bottom-to-roof pressures identify it. A later edit of the take-down form **does
   not update the snapshot**; calculate again and deliberately replace it if that is intended.
   Replacement is confirmed
   and discards the old frame result. **Clear attached take-down** removes the snapshot only.
4. Choose **Dead only — unfactored** or **Imposed only — unfactored**, review the omissions
   and the assumptions of both forms, and check the frame confirmation. Changing the frame
   inputs or component clears that confirmation and the current result. Run the isolated
   worker; it can be cancelled and publishes no partial result.
5. The report identifies the source snapshot, selected component, all per-level beam loads,
   global resultant/equilibrium and full frame response. Save a new `.frame.json` or report;
   existing files are not replaced. Opening saved evidence restores the frame inputs, selected
   component and source snapshot **without a current result or frame confirmation**. Review
   and confirm again before rerunning. A hash detects changes, not authorship, solver execution
   or engineering acceptance. Some coordinated changes can evade consistency checks.

## Synthetic hand check

For a 2-by-2 grid with 4 m X bays, 5 m Y bays and two levels, X-spanning panels, use dead
pressures `6, 4` and imposed pressures `2, 1 kN/m²`. Each floor is 80 m². In the dead-only
frame case, the lower-floor Y-beam line loads are `12, 24, 12, 12, 24, 12 kN/m`; the roof
loads are `8, 16, 8, 8, 16, 8 kN/m`. X-beam line loads are zero. The combined selected
vertical force is `−800 kN`; its applied global resultant about the origin is
`(0, 0, −800, −4000, 3200, 0)` in kN and kN·m. For imposed only the force is `−240 kN`.
These checks confirm arithmetic for this example, not the behaviour of a real slab or frame.

## Verification and limitations

The versioned result reconstructs the source take-down and per-beam pattern, station loads,
topology, total applied resultant and six support-equilibrium checks. New-only files reopen
as inputs, not historical results presented as current. Old frame formats are retained.
A [separate PyNiteFEA comparison](evidence/surface-frame/README.md) covers four synthetic
frames and **14,328 scalar checks** under shared linear-elastic assumptions; three rehashed
negative controls were rejected. It is not independent code or professional validation.
The [`c79d6ba` Windows build](evidence/surface-frame/windows-c79d6ba.json) passed its
source/frozen frame and full software gates; the [Linux source gate](evidence/surface-frame/source-c79d6ba.json)
also passed. Full
loading, code combinations, seismic, slab/member design and whole-building engineering remain
unfinished; the EQ26 Table 27/12 discrepancy and its approximately 30.5 m height remain
outside this increment and do not expand the approximately 15 m scope.
