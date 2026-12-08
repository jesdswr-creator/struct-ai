# Synthetic encrypted PDF fixtures

These tiny test-only PDFs were generated from a synthetic, empty page using `pypdf==5.9.0`.
They contain no user or project data. `password.pdf` is password-protected;
`empty-password.pdf` is encrypted with an empty user password and can otherwise open without
prompting. Both must be refused by the intake, including the latter. pypdf is a fixture
creation tool only and is not an application dependency.

SHA-256:

- `password.pdf`: `0738edc51ba448d3d2869cc594e3e74af68dc0a86a6d7570081f1624083c21a5`
- `empty-password.pdf`: `b621e003e6b0fc263e38626b962aa7f283f7731885ffe22274836d392ecda9e5`

Vector and image-only examples are generated separately by `tests/pdf_layout_fixtures.py`.
