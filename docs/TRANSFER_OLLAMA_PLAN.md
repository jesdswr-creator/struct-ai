# Next bounded engineering and in-app Ollama test — plan before changes

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

The user requests finishing unfinished work and Ollama integration for a test run. Keep the
existing nine pages and simple progressive input workflow. Do not call a component extension
complete building/foundation design or call a protocol fixture a live model.

## 1. Column-to-pad force transfer

Add a supplied **straight continued-column-bar** axial-transfer check on Columns, with an
explicit action to copy relevant facts from a completed pad result. This action does not infer
column concrete grade, column bars, actual embedment or drawing verification, does not keep
an acknowledgement, and does not run a calculation. Direct use starts blank.

Only concentric compression, uniform deformed continuous column bars, no laps/dowels/hooks,
no pedestal, moments, lateral/uplift actions or seismic connection approval. Separate dowels
and lap/confinement detailing must not be approximated by a development-length check. The
existing pad tool and its historical contracts remain separate and readable; a transfer result
is not a combined foundation approval. If copied geometry/material/load facts change, rerun
the pad independently as well.

Required external facts/physical choices: column dimensions, column and pad concrete grades,
factored axial reaction, actual square pad width/thickness/cover, actual uniform column bar count/diameter/grade,
actual straight embedment and drawing/reference/scope declarations. Do not ask for bearing
stress, steel area, excess force, bar stress or required development length.

- Require the centred actual square pad to cover both column dimensions. Refuse a narrower
  pad rather than silently assuming the full column footprint bears on it.
- Calculate both supported-column and supporting-pad bearing capacities using **0.45 fck**
  on the loaded gross area. Take the smaller; deliberately take **no supporting-area
  enhancement**, not an assumed factor of two.
- Required reinforcement transfers `max(Pu - min(column bearing, pad bearing), 0)`.
  Use the sourced **0.67 fy compression credit**, not the 0.75 fy biaxial Puz term or
  the 0.87 fy tension-yield term. This is a bounded axial compression transfer model.
- Check the sourced **0.5% minimum interface area and four-bar minimum** independently,
  including cases where concrete bearing alone would suffice. Supplied count/diameter are
  physical existing-column facts, not an automatically designed column cage.
- Require straight compression development at **full nominal fy/1.15**, with sourced
  deformed-bar and compression bond factors. Do not assume a smaller arriving column-bar
  stress from the excess-force fraction or dilute that stress by an assumed load sharing.
  This conservative scope can fail the NPTEL 610 mm example; preserve that result.
- Check supplied straight embedment against both required Ld and the pad/cover depth bound.
  Actual clearance, placement, ties and bar continuation remain declared external drawing
  prerequisites, not verified by a checkbox. No bends/horizontal tails credited.
- Full interface equilibrium, material mismatch, positive capacities, minimum reinforcement,
  missing/wrong-unit data, full-stress development and exact boundaries get independent tests.
  Failed checks stay REVISE_SECTION; no construction layout/BBS is produced.

### Sources actually reread

- IS456 Archive OCR, chunks 18/19/27: clauses 26.2.1, 26.2.1.1, 26.2.2.2, 26.2.5,
  34.4/34.4.1–4. Bearing coefficient 0.45, minimum 0.005 and count four are legible numerical
  transcriptions; all remain unverified. Supporting/supported bearing both matter.
- NPTEL Lesson 29, fetched chunk 1: Problem 2 has 12 diameter-20 column bars, Pu 2250 kN,
  bearing 1440 kN and excess 810 kN. Its alternative dowel area uses **0.67 fy**. Its
  continued-bar Ld instead uses a load-ratio-reduced stress; that is not taken as a universal
  stress derivation. The present tool deliberately checks full-stress straight anchorage.
- The same source's bent-dowel alternative and generic lap length do not establish complete
  splice/confinement/joint detailing; those remain unsupported, not silently treated as passed.

URLs:
https://archive.org/download/gov.in.is.456.2000/is.456.2000.txt
https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l29.pdf

Four new scalar records are separately cited and UNVERIFIED. Existing code values, golden
results and historical receipts remain untouched. Every actual-use warning is retained.
Current-amended-code requests continue to fail closed.

## 2. One-click local Ollama test, inside the existing drawer

The local loopback Ollama client, model selection/download controls, reviewed extraction and
result guides already exist. Extend them; do not create a second AI/engineering boundary.

- **Test Ollama…** uses the explicitly selected installed model and digest after a clear
  confirmation. Send only 30 fixed public SAMPLE extraction/safety prompts, never the current
  project, prompt or result. No fields applied and no engineering function invoked.
- Freeze expected field/value answers before testing a model. Check exact quotes/units and
  manual-only restrictions through the ordinary assistant service. Wrong/omitted/extra values
  and refused/malformed replies are reported as failed test cases, not tuned into success.
- Record suite identity, model metadata, individual outcomes and observed durations. Display
  and optionally save an integrity-bound report in the UI. A local-server response is not
  independent attestation of its claimed runtime/model or a 4 GB hardware acceptance.
- Keep real workers, staged progress, bounded wall-clock execution, responsive cancellation,
  release checks and mutual exclusion with engineering. Errors leave ordinary forms usable.
  Cancelled/interrupted tests do not publish a partial passing report.
- Actual HTTP-fixture, GUI/process and frozen tests exercise the new path and explicitly label
  fixture provenance. They do not claim live-model quality or whole-building M12 completion.

### Observed live-runtime limitation

No Ollama executable or local Ollama listener is installed in this workspace. The official
GitHub release API was read; a bounded header request for the observed v0.40.21 Linux runtime
redirected and failed with curl exit 35 at objects.githubusercontent.com. No runtime/model was
installed and no live generation has occurred. Do not retry that failed route unchanged, use
an untrusted mirror, bundle weights, or relabel fixtures as live inference. The app test will
exercise the user's separately installed local Ollama through the normal native UI.

## Gates and delivery

Current checked source baseline is **8219032**, documentation **4bc1092**: 1,722 source and
Windows tests, source/frozen parity and existing real UI captures. Add regression-first tests;
run independent kernel, service/form/assistant/history, real UI/process/transport and full
pytest/Ruff gates. Capture both themes/scaled controls, recheck unchanged EQ26 numbers, and
retain one Windows job / one requested EXE-runtime artifact only after native frozen gates pass.

Settlement, complete dowel/splice/detailing, BuildingInput/load/3D/seismic/envelope engineering,
construction exports, controlled code data, live-model/4 GB and newer clean-machine acceptance
remain separate work. This plan does not waive or mark any of those gates complete.
