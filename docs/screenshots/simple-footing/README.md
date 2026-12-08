# Actual guided footing captures

These **36 PNGs** are real PySide6 `widget.grab` output from source **8219032**, using actual
spawned workers and the same deterministic service as the app. They are not generated mockups
or drawings. Inputs are an explicitly loaded, manually acknowledged **SAMPLE**, not a project.

- [100% manifest](manifest-scale-1.json): 24 captures — both themes, 1366×768 and 1920×1080
  **logical** sizes, six states: scope, reactions, soil, materials, failed site width and missing soil.
- [125% manifest](manifest-scale-1.25.json): six captures — both themes, 1100×700 logical,
  soil/materials/missing-soil states.
- [150% manifest](manifest-scale-1.5.json): the same six states at 150% logical scaling.

The harness checks empty initial inputs, actual worker/service/result-summary equality,
manual SAMPLE acknowledgement, navigation without edits, preserved failed checks/no layout,
missing-field reveal, visible action/choice text fit and permanent warnings. It refuses to
replace an existing manifest/image. All 36 image hashes were rechecked after capture.

Final visual review inspected light soil, dark scope, dark failed pad, light 125% missing-soil
and dark 150% materials. Five representative images are listed below; the additional Project
125% review is recorded in the [desktop gallery](../simple-footing-desktop/README.md).
The scope is shown before its confirmation. Whole groups/tables need scrolling; there is no
claim that every field/column fits simultaneously. These offscreen images are **not** native
Windows physical-DPI, screen-reader or clean-machine acceptance.

![Soil-report facts; no effective-depth or steel-area question](light-1366x768-scale-1-soil.png)

![Scope first; not a complete foundation](dark-1366x768-scale-1-scope.png)

![Failed site width publishes no passing layout](dark-1366x768-scale-1-failed-pad.png)

[Missing soil field, 125%](light-1100x700-scale-1.25-missing-soil-input.png) ·
[Materials group, 150% dark](dark-1100x700-scale-1.5-materials.png).

Reproduce with `tools/make_footing_screenshots.py --output <new-directory>`; use `--scale 1.25`
or `1.5`, `--sizes 1100x700` and `--states soil,materials,missing-soil-input` for scaled states.
[Calculation/verification record](../../evidence/simple-footing/README.md).
