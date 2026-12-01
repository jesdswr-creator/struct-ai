# Preserved pre-fix visual defects — NOT current UI acceptance

These actual source `widget.grab` images predate the presentation repairs. They are retained
alongside the [regression-first failures](../visual-red.txt), not offered as the final gallery.

- `before-clipped-nullable-choice.png`: 1100×700 logical / 150% beam links. The old
  “Supplied · enter details” choice exceeded the allocated edit-field width (122 versus 151 px
  in the unscaled regression). The repair shortens visible text but keeps exact `null`/`value`/
  blank identifiers and validation semantics.
- `before-light-horizontal-track.png`: dark failed Checks page with a native light horizontal
  scrollbar. The actual paint regression observed #e6e6e6 rather than the #101824 theme token.
  Horizontal track/page/handle/line styling now comes from the shared palette.

[Corrected component captures](../../../screenshots/m4/README.md) are separate. Strict joint
shear equality remains FAIL in both versions; these fixes changed presentation, not engineering.
