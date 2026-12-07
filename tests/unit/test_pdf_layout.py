import base64
import json
from pathlib import Path

import pytest

from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError
from struct_ai.services.pdf_layout import MAX_IMAGE_BYTES, MAX_PDF_BYTES, MAX_PIXELS, MAX_SIDE
from tests.pdf_layout_fixtures import bitmap_pdf, sample_pdf


@pytest.fixture
def pdf(tmp_path):
    path = tmp_path / "synthetic drawing.pdf"
    path.write_bytes(sample_pdf())
    return path


def test_local_two_page_render_text_and_integrity(pdf):
    first = service.inspect_layout_pdf(pdf, 1)
    second = service.inspect_layout_pdf(pdf, 2)
    assert first.page.page_count == second.page.page_count == 2
    assert first.page.document_sha256 == second.page.document_sha256
    assert first.page.page_number == 1 and second.page.page_number == 2
    assert "C1 400 x 400 mm" in first.page.extracted_text
    assert "C2 400 x 400 mm" in second.page.extracted_text
    assert not first.page.text_truncated
    assert first.page.width <= MAX_SIDE and first.page.height <= MAX_SIDE
    assert first.page.width * first.page.height <= MAX_PIXELS
    assert len(base64.b64decode(first.page.image_jpeg_b64)) <= MAX_IMAGE_BYTES
    assert service.validate_layout_page(first) == first
    assert service.layout_pdf_reference(first).document_sha256 == first.page.document_sha256
    payload = first.model_dump(mode="json")
    payload["page"]["extracted_text"] = "forged"
    with pytest.raises(AssistantError):
        service.validate_layout_page(payload)
    payload["page_hash"] = content_hash(payload["page"])
    payload["page"]["width"] = 2
    with pytest.raises(AssistantError):
        service.validate_layout_page(payload)


def test_bitmap_only_does_not_invent_text(tmp_path):
    path = tmp_path / "image.pdf"
    path.write_bytes(bitmap_pdf())
    page = service.inspect_layout_pdf(path, 1)
    assert page.page.extracted_text == ""
    assert page.page.width > 0


@pytest.mark.parametrize("filename", ["password.pdf", "empty-password.pdf"])
def test_encrypted_even_empty_password_is_refused(filename):
    path = Path(__file__).parents[1] / "fixtures/pdf" / filename
    with pytest.raises(AssistantError, match="Encrypted"):
        service.inspect_layout_pdf(path, 1)


def test_invalid_file_page_and_bounds_are_fail_closed(pdf, tmp_path):
    for page in (0, 3, 51, True, "1"):
        with pytest.raises(AssistantError):
            service.inspect_layout_pdf(pdf, page)
    with pytest.raises(AssistantError):
        service.inspect_layout_pdf(tmp_path / "missing.pdf", 1)
    invalid = tmp_path / "bad.pdf"
    invalid.write_bytes(b"not a PDF")
    with pytest.raises(AssistantError):
        service.inspect_layout_pdf(invalid, 1)
    huge = tmp_path / "huge.pdf"
    with huge.open("wb") as stream:
        stream.truncate(MAX_PDF_BYTES + 1)
    with pytest.raises(AssistantError):
        service.inspect_layout_pdf(huge, 1)
    with pytest.raises(AssistantError):
        service.inspect_layout_pdf(tmp_path, 1)


def test_invalid_packet_jpeg_or_unknown_fields_are_rejected(pdf):
    first = service.inspect_layout_pdf(pdf, 1)
    payload = json.loads(first.model_dump_json())
    payload["page"]["image_jpeg_b64"] = base64.b64encode(b"not a jpeg").decode()
    payload["page_hash"] = content_hash(payload["page"])
    with pytest.raises(AssistantError):
        service.validate_layout_page(payload)
    payload = json.loads(first.model_dump_json())
    payload["page"]["invented_building"] = {}
    payload["page_hash"] = content_hash(payload["page"])
    with pytest.raises(AssistantError):
        service.validate_layout_page(payload)


def test_nonregular_pdf_is_refused_without_blocking(tmp_path):
    import os

    if hasattr(os, "mkfifo"):
        fifo = tmp_path / "drawing.pdf"
        os.mkfifo(fifo)
        with pytest.raises(AssistantError):
            service.inspect_layout_pdf(fifo, 1)
