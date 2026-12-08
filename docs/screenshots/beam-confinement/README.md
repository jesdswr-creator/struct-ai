# Actual beam confinement widgets — not artwork

32 source `QWidget.grab()` captures, with actual workers and exact service-result comparisons:

- Four states: explicit external confinement inputs, four failed area checks despite passing
  shear, two failed long-span end lengths, and a MissingCodeValue automatic-h refusal.
- Both light/dark themes at 1366×768 and 1920×1080 logical pixels.
- Both themes at the 1100×700 minimum logical window with 1.25 / 1.5 scale factors.
- `manifest-scale-1.json`, `manifest-scale-1.25.json`, `manifest-scale-1.5.json` record exact image,
  result and source fingerprints, dimensions and capture assertions.

Captured with `tools/make_ductile_screenshots.py --states
beam-confinement,beam-confinement-fail,beam-confinement-length-fail,beam-missing-h`.
The existing column/joint paths also execute inside this harness; their expected missing-width
exception in the log is a deliberate refusal, not a hidden passing calculation.

![Real external core inputs](light-1366x768-scale-1-beam-confinement.png)

![Four real area failures with retained demand/provision](dark-1366x768-scale-1-beam-confinement-fail.png)

The new group is scrollable, not an attempt to fit all 78 controls at once. Native action/choice
fit assertions pass. Five representative images were visually read during source review, including
the 150% form and 125% error. These are Linux/offscreen captures, **not native Windows physical-DPI,
clean-machine, live-model or full-member/building acceptance**. No generated imagery is used.
