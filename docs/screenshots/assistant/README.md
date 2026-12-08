# Actual local-assistant captures and self-review

These are **real PySide6 `widget.grab()` images**, not mockups. Metadata, extraction and
reference selection use an explicitly labelled local **HTTP protocol fixture, NOT a model**.
The beam SAMPLE calculations and failed checks are real deterministic service results.
Normal startup is offline and blank; neither inputs nor results load automatically.

## Capture matrix

| State at 1366×768 logical pixels | Light | Dark |
|---|---|---|
| Offline / form-only setup | [Open](light-1366x768-scale-1-offline-form-only.png) | [Open](dark-1366x768-scale-1-offline-form-only.png) |
| Model / download / release controls — fixture metadata | [Open](light-1366x768-scale-1-fixture-model-controls.png) | [Open](dark-1366x768-scale-1-fixture-model-controls.png) |
| Unchecked before/after proposals — nothing applied | [Open](light-1366x768-scale-1-fixture-unchecked-review.png) | [Open](dark-1366x768-scale-1-fixture-unchecked-review.png) |
| Grounded guide retaining actual failed checks | [Open](light-1366x768-scale-1-fixture-grounded-failure.png) | [Open](dark-1366x768-scale-1-fixture-grounded-failure.png) |

- **16 normal-scale images:** four states × two themes × 1366×768 / 1920×1080.
- **8 at 125%**, and **8 at 150%**: four states × two themes, 1366×768 logical windows.
- **32 images total.** `manifest-scale-1.json`, `manifest-scale-1.25.json` and
  `manifest-scale-1.5.json` record file hashes, actual logical/pixel dimensions, device-pixel
  ratio, result hash and explicit fixture/non-acceptance flags.
- The separate [76-image desktop matrix](../desktop/README.md) covers all nine pages,
  both themes/sizes and the minimum logical window at 125%/150%.

## Self-review performed, not delegated

Early 1366×768 review/connection/failed-guide captures exposed horizontal clipping: long
model/review hashes enlarged the scroll canvas even though its horizontal scrollbar was off.
The wrapped-label sizing was corrected and both-theme GUI tests now require canvas width
not to exceed its viewport. Digests are displayed across two lines; tooltips retain the
unbroken hash. A QComboBox text-height repair has both GUI and capture-time assertions.

The final representative captures inspected after those repairs include:

- [Light 125% unchecked review](light-1366x768-scale-1.25-fixture-unchecked-review.png):
  unchecked rows, exact before/proposed/quote detail, review acknowledgement and Apply remain
  reachable. The wide table deliberately scrolls horizontally; row detail is readable without
  requiring the offscreen columns. No field change or automatic calculation is implied.
- [Dark 150% failed-result guide](dark-1366x768-scale-1.5-fixture-grounded-failure.png):
  actual REVISE SECTION, consumed-code warning, exact failed-check values, copy action and
  model/review identifiers remain visible inside the scrollable panel.
- [Light 1920×1080 model controls](light-1920x1080-scale-1-fixture-model-controls.png):
  explicit local address/model selection, consented download, unload, form-only mode and
  no-CMD setup instructions are visible. The synthetic all-`a` model digest is fixture data.

Not every image was individually inspected. Generation checks visible action widths, combo
text height, assistant canvas bounds and the permanent DRAFT notice for every captured state.
Keyboard Escape cancellation, explicit clipboard copy, review-selection acknowledgement reset,
stale replies, timeout/crashed-worker release and shutdown errors have real regression tests.

## Limits

These are Linux **offscreen** images, not native Windows/physical-DPI, screen-reader,
cold-start, RAM/VRAM or clean-machine acceptance. A 1366×768 logical window at 150% produces a
larger physical image; it does **not** fit a 1366×768 physical screen by implication. The required
1100×700 logical minimum also exceeds that smaller physical workspace at 125%/150%. That
trade-off remains unresolved for full M13 acceptance. Tables and form/panel content scroll;
long result cells also retain exact values in tooltips/JSON.

No image proves live-model accuracy or current-code compliance. These captures belong to
the **159-record, six-tool assistant checkpoint**; all its records were unverified. The current
column increment has 181 unverified records and a separate [column gallery](../columns/README.md). User feedback on native target-machine usability is still welcome, but does not
replace the self-review above or constitute engineering approval.

## Reproduce

With the pinned environment and Qt prerequisites:

```sh
QT_QPA_PLATFORM=offscreen python tools/make_assistant_screenshots.py
QT_QPA_PLATFORM=offscreen python tools/make_assistant_screenshots.py --scale 1.25 --sizes 1366x768
QT_QPA_PLATFORM=offscreen python tools/make_assistant_screenshots.py --scale 1.5 --sizes 1366x768
```

Use `--output` for a separate comparison directory. The Windows packaging workflow also
requires these source captures; its separate frozen assistant smoke exercises the native
Windows plugin and retains its own screenshot. Neither is live-model evidence.
