"""Deterministic, public synthetic PDF drawings; never derived from a real project."""

from __future__ import annotations

import io


def sample_pdf(pages: int = 2) -> bytes:
    """Build a tiny valid vector PDF independently of the PDF renderer."""
    if not 1 <= pages <= 50:
        raise ValueError("fixture page count")
    # PDF objects: catalog, pages, font, then page/stream pairs. Fixed bytes and xref.
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(pages))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {pages} /Kids [{kids}] >>".encode("ascii"),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for i in range(pages):
        stream = (
            f"BT /F1 16 Tf 45 740 Td (C{i + 1} 400 x 400 mm) Tj "
            "0 -32 Td (GRID A 6000 mm) Tj ET\n"
            "0 0 0 RG 1 w 45 500 480 180 re S 100 500 m 100 680 l S\n"
        ).encode("ascii")
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>"
            ).encode("ascii")
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"endstream")
    output = io.BytesIO()
    output.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(output.tell())
        output.write(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = output.tell()
    output.write(f"xref\n0 {len(offsets)}\n".encode())
    output.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.write(f"{offset:010d} 00000 n \n".encode())
    output.write(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    return output.getvalue()


def bitmap_pdf() -> bytes:
    """Image-only page with no text layer, for testing no invented OCR."""
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (320, 240), "white")
    ImageDraw.Draw(image).text((30, 30), "C1 400", fill="black")
    output = io.BytesIO()
    image.save(output, format="PDF", resolution=72)
    return output.getvalue()
