# Column-to-pad axial transfer — straight continued bars only

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

Open **Calculate** and choose **Column footing-bar transfer**. This is a separate bounded
check, not a combined pad, column or connection design. Start with blank fields, or explicitly
opt into **Load SAMPLE… → SAMPLE · continued-bar axial transfer**. A sample never runs
automatically.

## Necessary facts

Use the four input groups to supply:

- An identifiable calculation and reaction reference, draft-code basis, manual acknowledgement,
  and confirmation that the displayed limited scope applies.
- Both column dimensions, column concrete grade and independently checked **factored axial
  compression** at the pad top. The app has no building analysis to produce this reaction.
- The actual **square pad width**, thickness, bottom cover and concrete grade. The centred pad
  must cover the entire column footprint. A smaller pad is refused rather than silently
  credited with full-column bearing area.
- The actual uniform, unbundled **continued column-bar count, diameter, steel grade and straight
  vertical embedment** into the pad; and an external drawing/layout reference. These are
  physical facts, not an assumed new cage, bar stress or derived steel area.

For convenience, after a passing **square footing** candidate has been run, open the transfer
tool and choose **Copy facts from last pad result…**. The confirmation explicitly replaces the
transfer draft with the candidate's column dimensions, factored reaction/reference and pad
width, concrete, thickness and cover. **The copied width is a draft candidate, not evidence of
an as-built pad.** Column grade, bars, embedment, drawing, code choice and all acknowledgements
are blank. Nothing runs. The last pad candidate is cleared when its inputs are edited, a new
pad is started, or a different workspace is opened. An incomplete/failed pad is not copied.
Independently check all facts, including actual geometry and constructibility, before running.

## What the check does

For centred, concentric compression only, the tool checks:

1. Both supporting-pad and supported-column bearing at the full loaded column area, using the
   unverified draft **0.45 fck** coefficient. It credits **no supporting-area enhancement**.
2. `max(Pu − smaller bearing capacity, 0)` against the actual continued bar area at the
   secondary-source compression credit **0.67 fy**. The **0.5% of column area** interface
   minimum and **four-bar minimum** are checked even if concrete bearing alone is sufficient.
3. Straight compression development at full nominal **fy/1.15**, using the cited deformed-bar
   and compression bond factors; the actual straight embedment must satisfy both development
   and the physical pad-depth/cover bound. It is deliberately not reduced using an assumed
   arriving column-bar stress or excess-force fraction.

The input is not resized to obtain a pass. Review **Quantities / Checks / Trace / JSON** and
all warnings. Failing subchecks return **REVISE_SECTION**; editing clears the old summary and
result. Passing subchecks do **not** approve construction or the complete connection.

## Explicit exclusions

Separate dowels, laps, hooks/bends, mechanical anchors, pedestals, moments, horizontal or uplift
loads and seismic connection approval are not implemented. Do not discard these conditions to
fit the tool. Actual continuity, anchorage shape, cover/clearance around bottom mats, ties,
bar placement and drawing validity remain **external prerequisites**, not verified by a
reference or checkbox. Soil, settlement and pad flexure/shear are checked separately (or remain
unimplemented); changing copied facts requires rerunning the pad and all affected checks.
No complete foundation, column design, joint approval or construction/BBS drawing is produced.

## Reproducible SAMPLE, not project defaults

The synthetic demonstration uses the NPTEL Lesson 29 Problem 2 **400 × 400 mm column,
2,250 kN and 12 Ø20 Fe415 bars**, plus an explicitly synthetic **2,600 mm wide, 850 mm thick
pad and 760 mm straight embedment**. It reports 1,440 kN unenhanced bearing, 810 kN excess,
2,913.145 mm² force steel, 800 mm² interface minimum and 751.812 mm full-stress straight Ld.
It uses **11 unverified code records** and displays `UNVERIFIED CODE CONSTANTS USED: 11`.
The source's 610 mm pad / 512 mm straight embedment **fails** this tool's full-stress Ld;
the source's reduced-stress/bent-dowel alternatives are not silently treated as equivalent.
These are arithmetic demonstrations, not independent drawing or site evidence.

Four added scalar records cite public IS 456:2000 draft OCR and NPTEL teaching material;
all remain **unverified**, with no controlled current-code or scan-image validation. Current
source has **296 unverified records: 288 numeric and eight missing**, including later seismic
weight/factor and spectrum values plus nine M5 draft factors and one missing current-amendment
route. Missing required data and current-amended-code requests remain blocked. [Plan, assumptions and source links](TRANSFER_OLLAMA_PLAN.md).

![Actual light-theme transfer inputs and returned subchecks](screenshots/transfer-ollama/light-1366x768-scale-1-continued-bars.png)

[Failed anchorage at 125% logical scale](screenshots/transfer-ollama/dark-1100x700-scale-1.25-failed-anchor.png) ·
[Explicit pad candidate copy](screenshots/transfer-ollama/light-1100x700-scale-1.25-copied-pad.png) ·
[Capture provenance](screenshots/transfer-ollama/README.md).
