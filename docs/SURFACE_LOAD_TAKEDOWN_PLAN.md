# Planned increment — explicit one-way surface-load take-down

The implementation is described in the [surface-load guide](SURFACE_LOAD_TAKEDOWN.md). This
file preserves the original scope and required gates; test/CI outcomes are recorded separately.

This is a **bounded statics calculator**, not an IS 875 load catalogue, slab design, building
model, seismic weight or construction design. `design_building()` continues to refuse. No code
records, load factors, occupancy values or standard applicability are inferred.

## Contract

- One orthogonal centreline grid with 1–3 equal bays in each direction, 1–4 elevated levels,
  and explicit 1–12 m bay spans (software bounds only). For each level the user enters separate
  uniform nonnegative **dead** and **imposed** surface pressures in kN/m², including explicit
  zeros. Roof and other floors can have different values; no pressure, slab weight, floor
  finish, partition, beam/column weight or live-load reduction is automatically chosen.
- The user explicitly chooses X- or Y-spanning **one-way simply supported panels**: each
  rectangular panel's uniform load is carried half to each of its two opposite support beams.
  No span-ratio, slab behaviour or restraint is guessed. The whole centreline-to-centreline
  plan rectangle is loaded. This is an illustrative load-path idealisation; continuous slabs,
  two-way distribution, cantilevers, openings, walls and irregular/nonuniform loads are not
  represented. It is not a slab analysis or reinforcement check.
- Return a separate dead and imposed downward line load for **every receiving beam segment**
  on every level, with actual grid coordinates and edge/interior tributary width. For X-spanning
  panels, Y beams receive the load; for Y-spanning panels, X beams receive it. Edge widths are
  half one panel span and interior widths are the sum of two halves. Keep load types separate;
  do not invent a factored or concurrent design combination.
- Independently reconstruct each floor's total dead/imposed vertical forces and first moments
  from all beam segments and check them against the entered pressure times plan area, acting at
  the plan centre. Report both; do not treat arithmetic equilibrium as proof of real load path.
- The current frame accepts one identical line load on **every** beam of a direction on all
  levels. A general take-down produces different edge/interior and per-level line loads. Therefore
  this result is **not applied or copied to the frame**, nor is it a seismic mass/weight, a member
  action or a building project. A later solver increment must explicitly support the full pattern.
- Native UI starts with blank pressures and no selected span direction. It may copy visible
  grid dimensions from the existing frame form as editable text, but does not infer them or run
  automatically. An explicit scope confirmation is required. Editing any input invalidates the
  result. Saved evidence is new-only and bounded; opening restores inputs only and clears the
  confirmation. Hashes detect changes but are not signatures or engineering approval.

## Gates

Before reporting completion, test hand-computed 1/2/3-bay edge/interior cases in both directions,
per-level pressure differences, zero loads, independent panel-by-panel reaction assembly, total
and first-moment conservation, input boundaries and malformed values. Reject corrupted or
rehash-forged calculated outputs, overwritten files and unknown fields. Exercise actual native
UI, stale-result invalidation and save/reopen/refusal; retain frame result/file compatibility.
Add the UI case to actual source/frozen smoke if feasible. Run the focused and full source quality
gates, then observe the separate Windows source/frozen CI gate. Passing tests do not approve a
real load path, select a current standard or establish whole-building safety.
