# Experimental one-way surface-load take-down

**Unfactored arithmetic only — not a slab analysis, building design, seismic weight or
code-compliance check.** Calculating this standalone take-down does not itself apply a load
to the frame. A separate [explicit snapshot mode](SURFACE_FRAME_PATTERN.md) can solve one
selected component. `design_building()` still refuses all requests. The original
[implementation contract and gates](SURFACE_LOAD_TAKEDOWN_PLAN.md)
are software scope limits, not design-code provisions.

## What the calculator assumes

There is one rectangular, orthogonal centreline grid, with equal bay spacing in each
direction and the entire plan area loaded on every elevated level. Each panel is treated
as **one-way, simply supported** on its two opposite receiving beam centrelines. A uniform
pressure is shared equally between these supports. The user must decide whether this
idealisation is appropriate; the program does not infer it from a span ratio, drawing,
material, actual restraints or code. In particular:

- Choose **X** if panels span in X and their opposite **Y beam lines** receive the panel
  reactions; choose **Y** if panels span in Y and **X beam lines** receive them.
- A receiving edge line takes half one panel span as tributary width. An interior line takes
  two halves, or one full panel span for this equal-bay grid. Loads are shown separately for
  every receiving beam segment, identified by zero-based row/column and centreline endpoints.
- One explicit dead pressure and one explicit imposed pressure (kN/m²) are required per
  level, **bottom to roof**. Each is uniform over that whole level; floor and roof values may
  differ. Enter zero explicitly if no pressure of a category is intended. Pressures and the
  resulting downward beam line loads are **unfactored** and kept separate.
- Panel pressure components such as slab weight and finishes are not inferred or added. Beam
  and column self-weight, wall line loads and other non-panel loads require separate treatment;
  they are not modelled by this calculator. Independently identify the complete load path and
  avoid double counting. No occupancy, live-load reduction, wind, uplift, load combination,
  seismic mass or code catalogue value is provided.
- Openings, cantilevers, irregular/partial loads, changes of span direction by panel/level,
  nonuniform bays, two-way action and continuous slab distribution are outside the model.
  No slab deflection, strength, reinforcement, beam analysis, column reaction or footing design
  is performed. Equal force balance does not establish that the actual structure follows the
  assumed load path.

Bounds are **1–3 bays** in each direction, **1–4 elevated levels**, **1–12 m** per bay and
**0–100 kN/m²** per pressure; these are program bounds, not structural safety criteria. All
numbers must be finite; unknown fields or an omitted scope confirmation are refused.

## In the native desktop

1. On **Loads & seismic → One-way surface-load take-down**, enter the grid and select the
   actual panel span. Inputs and the span choice start blank. Optionally select **Copy only
   grid text from frame** after entering all five grid fields on Analysis. This copies only
   editable text, after confirmation before replacing a nonblank grid. It does not copy
   pressures, line loads, results or scope approval in either direction.
2. Enter separate comma-separated pressures for every level, bottom to roof. Review the
   assumptions and check **I confirm the one-way panel load-path assumptions**. There is no
   global startup gate; this operation-specific scope confirmation remains required. No
   calculation runs automatically.
3. Select **Calculate take-down**. The readable result lists each receiving segment's
   coordinates, width, dead/imposed downward line loads (kN/m) and level force balances. The
   full-precision result is in the JSON tab; displayed report numbers are rounded.
4. **Save load JSON** or **Export load report** creates a new file only; existing
   files and links are not replaced. The section workspace top bar is separate. Reopening the
   checked JSON restores inputs only, clears confirmation and requires a fresh calculation.
   Editing any input discards the current result and clears the confirmation. Export also
   rechecks that inputs and result match. A SHA-256 detects changes; it is not a signature,
   engineering approval or proof of the actual source of the inputs. Results are reconstructed
   exactly on open; future engine/platform changes may refuse an older file rather than silently
   alter it, and no automatic migration is promised.

The frame's original uniform fields cannot represent the different edge/interior and floor
loads; do **not** paste an average into them. The optional grid-text copy still only goes
from frame to take-down. A separate [surface-frame mode](SURFACE_FRAME_PATTERN.md) now allows
a deliberate snapshot attachment of **one selected unfactored component**, preserving each
beam segment. It needs matching grids, zero other frame loads and a fresh confirmation and
cannot be combined with the other frame modes. Calculating a take-down alone never applies it.

## Transparent arithmetic and a synthetic hand check

For an X-spanning panel with spacing `Lx`, its surface pressure `q` gives each Y support
`q * Lx / 2` kN/m. Adjacent panels contribute independently to an interior beam. The same
rule with `Ly` applies for Y-spanning panels. For each category and level, the program sums
beam `line load * segment length` and the corresponding positive first moments `force * x`
and `force * y` at the segment centre. It checks these against `q * plan area` acting at
the plan centroid, using a software tolerance of `max(1e-9, 1e-12 * max(|actual|, |expected|))`
for each force or first moment in its stated units. The readable report shows the two sums,
the residual and the numerical limit. These are **positive first-moment sums**, not signed
frame moments or code checks.

For a 2-by-2 grid of 4 m X bays and 5 m Y bays, X-spanning panels, and level 1 pressures
`dead = 6` and `imposed = 2 kN/m²`, each of the two Y-directed segment rows has edge /
interior / edge loads of **12 / 24 / 12** dead and **4 / 8 / 4 kN/m** imposed. Area is
80 m², giving **480 kN** dead and **160 kN** imposed. For the dead loads, the positive
first moments are **Σ(F·x) = 1,920 kN·m** and **Σ(F·y) = 2,400 kN·m**. A different roof pressure is
calculated separately, not reused from level 1. This is a synthetic arithmetic check, not a
recommended building load or physical slab validation.

## Verification and outstanding gates

The tests independently assemble each panel's two reactions for both directions and one to
three bays, check per-level totals and first moments, exercise explicit zero and numerical
bounds, and reject corrupted/rehashed outputs and unsafe file replacement. Native UI tests
exercise scope, edits, copy-only grid, save/reopen, refusal and separate frame state. The
actual frame source/frozen smoke is extended to exercise a two-level surface fixture and
compare its result/report alongside the existing frame outputs. A Windows workflow adds a
targeted surface gate. The [source checkpoint](evidence/surface-load/source-69724f7.json)
records 2,516 passing tests, lint and actual offscreen source smokes; its scratch graphics
bridge is not native-graphics acceptance. The separate
[Windows checkpoint](evidence/surface-load/windows-69724f7.json) passed 2,516 tests and
compared the packaged EXE's surface JSON/report with source. Both are synthetic software
checks, not building, code, clean-machine or physical-DPI acceptance.

This is an increment towards loading, not M5 completion: complete load identification,
code factors and combinations, broader frame load-pattern support, seismic actions, validated building
models, member design, independently verified code data and professional/real-project review
remain open. The EQ26 example remains outside the agreed approximate 15 m scope and its Table
27/12 section failures remain unresolved.
