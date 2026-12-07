# PDF intake — actual source/offscreen captures

These images show the actual Qt Project/PDF controls and the page produced by the real PDF
worker from a fixed synthetic two-page vector PDF. No real drawing, project data, Ollama or
model inference was used. The source UI's light and dark themes were captured at 1366 × 768
logical pixels, device-pixel ratio 1, with Linux offscreen Qt. A visual review of the first dark
capture found an unreadable page-number control; it was corrected and covered by a painted-pixel
regression test before these images were captured.

- [Light PDF preview](light-1366x768-synthetic-pdf.png)
- [Dark PDF preview](dark-1366x768-synthetic-pdf.png)
- [Manifest with image/document/page hashes](manifest.json)

Reproduce with `QT_QPA_PLATFORM=offscreen python tools/make_pdf_screenshots.py --output NEW_DIR`.
The script requires a new directory, verifies the fixed fixture and its page, uses the spawned
worker, and confirms no consent or engineering run. These are not native Windows, physical-DPI,
accessibility, live-model, real-drawing or engineering acceptance evidence.
