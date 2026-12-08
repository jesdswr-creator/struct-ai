# EQ26 native UI captures — actual workers, not mockups

**DRAFT: must be reviewed and sealed by a licensed structural engineer.**

There are **36 real PySide6 captures** in this gallery: seven states × two themes × two normal
logical sizes (28), plus cage/reading-view captures at 1100×700 logical / 125% and 150% (four each).
Every calculated state used the real process-backed worker and was compared with the same direct
service result. Failures remain failures; no result is injected into the UI.

- [Manifest, normal sizes](manifest-scale-1.json)
- [Manifest, 125%](manifest-scale-1.25.json)
- [Manifest, 150%](manifest-scale-1.5.json)
- [All-nine-page desktop gallery, 76 additional actual captures](../eq26-desktop/README.md)
- [Reference results, qualifications and missing building stages](../../EQ26_REFERENCE_COMPARISON.md)

## Representative views

![Explicit 25/22 mm cage and returned raw/used capacities](light-1366x768-scale-1-column-cage.png)

![The critical source combination fails all three load-contour checks](light-1366x768-scale-1-column-checks.png)

![Dark inner-domain display retains the failed status and raw warning](dark-1366x768-scale-1-column-curve.png)

![Source interpretation and sway/restraint caveat before loading](light-1366x768-scale-1-reference-chooser.png)

![Native readable comparison, separate from the current workspace result](dark-1366x768-scale-1-reference-report.png)

## Review performed and limitations

Visual review of representative normal/scaled captures found two presentation defects: the initial
cage capture scrolled before layout settled and did not actually show the cage; the new native
Markdown browser initially inherited a white viewport in dark mode. The capture timing/scroll
was corrected, the browser joined the token-derived QSS, and **real painted-background/text-pixel
regressions** now test both themes. The before-fix images are not in this gallery. The failure
and passing test records are retained in [the evidence](../../evidence/eq26/README.md).
The selected arrangement label was shortened to fit the minimum logical viewport.

Corrected light cage/checks, dark curve/reading view, scaled cage and 150% dark reading-view
representatives were inspected. The scripts also check visible action-label widths, permanent
notice visibility, requested dimensions and exact service equality. Not every individual PNG
has been visually reviewed. Inputs/tables intentionally scroll; at minimum logical height the
lower cage controls require vertical scrolling, and wide quantity tables require horizontal
scrolling. Full values remain available through fields/tooltips, Trace and JSON.

These are Linux **offscreen logical-size** observations, not clean-Windows, physical-DPI,
screen-reader or target-hardware certification. A 1100×700 logical window exceeds a 1366×768
physical desktop at 125%/150%; that previously documented product trade-off is not resolved by
these captures. Native Windows image generation and frozen-widget tests are separate build gates.
