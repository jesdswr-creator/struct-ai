# Actual native section desktop captures

These PNGs are **PySide6 `widget.grab()` outputs**, not mockups. The capture script
explicitly loads the synthetic rectangular SAMPLE, acknowledges each unverified-data
choice and runs the real isolated service. The result is checked against the complete
direct-service output. Normal application startup is blank; screenshots do not imply
that samples or results load automatically.

## Nine pages — 1366×768 logical pixels

| Page | Light | Dark |
|---|---|---|
| Project | [Open](light-1366x768-scale-1-project-sample-checked.png) | [Open](dark-1366x768-scale-1-project-sample-checked.png) |
| Model — unavailable | [Open](light-1366x768-scale-1-model-sample-checked.png) | [Open](dark-1366x768-scale-1-model-sample-checked.png) |
| Loads & seismic — unavailable | [Open](light-1366x768-scale-1-loads-seismic-sample-checked.png) | [Open](dark-1366x768-scale-1-loads-seismic-sample-checked.png) |
| Analysis — diagnostic entry | [Open](light-1366x768-scale-1-analysis-sample-checked.png) | [Open](dark-1366x768-scale-1-analysis-sample-checked.png) |
| Beams — actual SAMPLE result | [Open](light-1366x768-scale-1-beams-sample-checked.png) | [Open](dark-1366x768-scale-1-beams-sample-checked.png) |
| Columns — unavailable | [Open](light-1366x768-scale-1-columns-sample-checked.png) | [Open](dark-1366x768-scale-1-columns-sample-checked.png) |
| Checks | [Open](light-1366x768-scale-1-checks-sample-checked.png) | [Open](dark-1366x768-scale-1-checks-sample-checked.png) |
| Outputs | [Open](light-1366x768-scale-1-outputs-sample-checked.png) | [Open](dark-1366x768-scale-1-outputs-sample-checked.png) |
| Settings | [Open](light-1366x768-scale-1-settings-sample-checked.png) | [Open](dark-1366x768-scale-1-settings-sample-checked.png) |

All nine pages also have both-theme **1920×1080** captures in this directory. The
main manifest records 36 page captures plus four additional states:
[failed-only REVISE SECTION](light-1366x768-scale-1-checks-sample-revise-failed-only.png),
[dark failures](dark-1366x768-scale-1-checks-sample-revise-failed-only.png), and the
[light](light-1366x768-scale-1-beams-assistant-form-only.png) /
[dark](dark-1366x768-scale-1-beams-assistant-form-only.png) offline local-assistant Connection drawer.
The failed checks use an explicitly inadequate SAMPLE stirrup spacing; returned failures
are preserved, not manufactured in the UI. The optional Ollama integration is now implemented; these drawer states are offline.
See the [separate assistant gallery](../assistant/README.md) for real protocol-fixture flows.

The full 76-file matrix was refreshed for the assistant increment and choice-height repair.
Original visual observations below remain historical; the current representative assistant
review is documented in its gallery.

## Scaling and observed review

- **18 captures at 125%**: all pages, both themes, minimum 1100×700 logical window.
- **18 captures at 150%**: the same minimum-window matrix.
- Total: **76 PNGs**, roughly 11 MB. Manifests include logical/physical dimensions,
  device-pixel ratio, result hash and measured page-switch/event-processing duration.
- The 1366×768 light/dark page set was visually inspected, along with the 125% Project,
  150% Beams, assistant and failed-check states. No claim that every large/scaled file
  was individually visually reviewed. Generation checked visible button text bounds,
  project metric height and the permanent notice in every capture.
- The inspected project metrics remain readable; forms scroll rather than shrinking
  engineering labels. Result cells deliberately elide long names/bases when narrow;
  column resizing, horizontal scrolling, exact-value tooltips and JSON remain available.
  A clipped capacity header was widened after the first capture; failed-only checkbox
  hit area and error-field focus have actual regression tests.
- Text-token contrast is tested ≥4.5:1. These are Linux **offscreen** captures, not native
  Windows DPI, assistive-technology or clean-machine acceptance. In particular, 1100×700
  logical pixels scale to a larger physical image; this does not prove fit on a 1366×768
  physical monitor at 125%/150%.

## Reproduce

With the pinned environment and native Qt prerequisites:

```sh
QT_QPA_PLATFORM=offscreen python tools/make_desktop_screenshots.py
QT_QPA_PLATFORM=offscreen python tools/make_desktop_screenshots.py --scale 1.25 --sizes 1100x700
QT_QPA_PLATFORM=offscreen python tools/make_desktop_screenshots.py --scale 1.5 --sizes 1100x700
```

Use `--output` for a separate comparison directory. Actual Windows-source captures are
also required by the packaging workflow; the frozen desktop smoke separately captures
its native Windows widget. Neither substitutes for human target-machine testing.

Please review input discoverability, long-field scrolling, failure visibility and
keyboard navigation on the target Windows machine before accepting this UI increment.
