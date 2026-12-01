# Column screenshots — actual workers and native widgets

**72 actual Qt grabs**, not generated artwork. The SAMPLE runs use the real isolated section
service; the capture script requires exact equality with a separate direct service call before
saving each result state. Code data remains unverified; these are not construction designs.

| Scale | Logical sizes | Themes / states | Captures |
|---|---|---|---:|
| 1 | 1366×768; 1920×1080 | light/dark; six states | 24 |
| 1.25 | 1100×700; 1366×768 | light/dark; six states | 24 |
| 1.5 | 1100×700; 1366×768 | light/dark; six states | 24 |

States: blank form, conservative X, conservative Y, retained raw curve of that same run,
failed direct-mode checks, and failed direct-mode raw curve. The UI's raw/inner display switch
never changes the actual calculation method. The nonconvex regression is intentionally failed.

[Scale 1 manifest](manifest-scale-1.json) ·
[Scale 1.25 manifest](manifest-scale-1.25.json) ·
[Scale 1.5 manifest](manifest-scale-1.5.json).
Each records actual logical/pixel sizes, pixel ratio, image/result hashes, source-file hashes,
code-data digest and the exact-service-equality flag. Empty states deliberately have no result.
The script refuses existing images/manifests, requires the requested logical window size,
checks visible action labels and requires room for at least one actual coordinate-table row.

## Representative inspected captures

![Light conservative X, 1366×768](light-1366x768-scale-1-pass-x.png)

![Dark failed direct-mode checks](dark-1366x768-scale-1-nonconvex-checks.png)

![Dark 1100×700 logical, 150% scale, conservative Y](dark-1100x700-scale-1.5-pass-y.png)

[Light retained raw curve at 125%](light-1366x768-scale-1.25-pass-raw.png) ·
[1920×1080 raw curve](light-1920x1080-scale-1-pass-raw.png) ·
[Dark raw failure](dark-1366x768-scale-1-nonconvex-curve.png) ·
[Empty form](light-1366x768-scale-1-empty.png).

## Self-review findings and limits

Actual image inspection found a dark-canvas defect: Qt's default `Base` role stayed white while
text inherited a light dark-theme colour. It was fixed using the same tested semantic tokens
for background, text and curve, with theme-change propagation. Two new GUI tests inspect the
**actual painted background and title glyph pixels**, in addition to ≥4.5 contrast checks.
The incorrect captures were moved to ignored development evidence, not presented as acceptance.

Earlier inspection also found a squeezed coordinate table and a clipped method label. The plot
now has compact notes, adaptive tick density, a minimum usable table, shorter explicit labels
and a visible manual-method explanation. Long inputs remain scrollable; full values are in
accessible descriptions, tooltips, JSON and trace. Reopened/edited results clear plot details.

The representative final images above were visually reviewed, not all 72 individually. These
are **Linux/offscreen** captures. They are not native Windows DPI, screen-reader or physical
monitor acceptance. A 1100×700 logical window cannot fit a 1366×768 physical screen at 125%/150%
without a different display/layout choice; this existing M13 trade-off remains open.

Reproduce with `tools/make_column_screenshots.py --output <new-directory>` and the documented
`--scale` / `--sizes` options. Actual Windows runs also completed all three capture steps
(72 images per run), as recorded in [the CI/publication evidence](../../evidence/columns/README.md). Those image bodies were
not retrieved for independent visual inspection here; this gallery remains Linux/offscreen.
