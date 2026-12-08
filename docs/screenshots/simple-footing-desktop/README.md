# Actual nine-page desktop after guided-input integration

**42 real PySide6 captures**, source **8219032**, with an explicitly loaded SAMPLE and actual
isolated worker/service equality. No building analysis is fabricated on unavailable pages.

- [100% manifest](manifest-scale-1.json): every one of the nine pages, light/dark, at 1366×768
  and 1920×1080 logical sizes (36 images), plus assistant form-only and failed-check states in
  both themes (four images).
- [125% manifest](manifest-scale-1.25.json): both themes on Project at the 1100×700 logical
  minimum (two images), including the 11-tool / 253-record / unavailable-building metrics.

The harness checks visible action text, Project metric height and the permanent engineer-review
notice. Final visual review inspected the light 125% Project image below. All 42 image bodies
were fingerprinted in [the source review](../../evidence/simple-footing/source-review.json).
The measurements in the manifests are source/offscreen observations, not native Windows
cold-start, idle-RAM or clean-machine performance certification.

![Project metrics at 125% logical scaling](light-1100x700-scale-1.25-project-sample-checked.png)

[Footing inputs/results/error captures](../simple-footing/README.md) ·
[Verification and download identity](../../evidence/simple-footing/README.md).

Reproduce with `tools/make_desktop_screenshots.py --output <new-directory>`; the extra Project
capture uses `--scale 1.25 --sizes 1100x700 --pages Project`. Logical scaled sizes are **not**
proof of fit on a 1366×768 physical monitor at 125%/150%. The minimum logical window trade-off
and native accessibility/physical-DPI gates remain open.
