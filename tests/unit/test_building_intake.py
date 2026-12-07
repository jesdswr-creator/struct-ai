import json
import os

import pytest

from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError
from tests.pdf_layout_fixtures import sample_pdf


def test_blank_facts_and_unconditional_building_block():
    fields = service.blank_building_facts()
    assert fields and all(value == "" for value in fields.values())
    assert "not implemented" in " ".join(service.building_intake_blockers(fields, None))
    with pytest.raises(NotImplementedError):
        service.design_building(fields)
    all_filled = dict.fromkeys(fields, "human text")
    assert "not implemented" in " ".join(service.building_intake_blockers(all_filled, None))


def test_save_reopen_minimal_intake_and_refuse_overwrite(tmp_path):
    pdf = tmp_path / "private-project-name.pdf"
    pdf.write_bytes(sample_pdf())
    page = service.inspect_layout_pdf(pdf, 1)
    reference = service.layout_pdf_reference(page)
    fields = service.blank_building_facts()
    fields["project_name"] = "only human-entered project label"
    document = service.make_building_intake(fields, reference)
    path = tmp_path / "draft.intake.json"
    service.save_building_intake(path, document)
    text = path.read_text()
    assert "only human-entered project label" in text
    assert "private-project-name" not in text
    assert "C1 400 x 400 mm" not in text
    assert page.page.image_jpeg_b64 not in text
    assert "observations" not in text
    assert service.open_building_intake(path) == document
    old = path.read_bytes()
    with pytest.raises(AssistantError):
        service.save_building_intake(path, document)
    assert path.read_bytes() == old
    assert not document.intake.building_design_available


def test_intake_rejects_extra_fields_coercion_tampering_and_ambiguous_json(tmp_path):
    fields = service.blank_building_facts()
    fields["location"] = 123
    with pytest.raises(AssistantError):
        service.make_building_intake(fields, None)
    fields = service.blank_building_facts()
    fields["extra"] = "injected"
    with pytest.raises(AssistantError):
        service.make_building_intake(fields, None)
    fields = service.blank_building_facts()
    fields["project_name"] = "x" * 2001
    with pytest.raises(AssistantError):
        service.make_building_intake(fields, None)
    document = service.make_building_intake(service.blank_building_facts(), None)
    payload = document.model_dump(mode="json")
    payload["intake"]["fields"]["project_name"] = "tampered"
    path = tmp_path / "tampered.json"
    path.write_text(json.dumps(payload))
    with pytest.raises(AssistantError):
        service.open_building_intake(path)
    payload["document_hash"] = content_hash(payload["intake"])
    payload["intake"]["building_design_available"] = True
    path.write_text(json.dumps(payload))
    with pytest.raises(AssistantError):
        service.open_building_intake(path)
    path.write_text('{"intake": {}, "intake": {}, "document_hash":"' + "0" * 64 + '"}')
    with pytest.raises(AssistantError):
        service.open_building_intake(path)
    path.write_bytes(b"x" * 100_001)
    with pytest.raises(AssistantError):
        service.open_building_intake(path)


def test_existing_symlink_and_nonregular_open_are_refused(tmp_path):
    target = tmp_path / "target"
    target.write_text("untouched")
    link = tmp_path / "link"
    try:
        link.symlink_to(target)
    except OSError:
        link = None  # Windows CI may not grant symlink creation rights.
    if link is not None:
        with pytest.raises(AssistantError):
            service.save_building_intake(
                link, service.make_building_intake(service.blank_building_facts(), None)
            )
        assert target.read_text() == "untouched"
    if hasattr(os, "mkfifo"):
        fifo = tmp_path / "pipe"
        os.mkfifo(fifo)
        with pytest.raises(AssistantError):
            service.open_building_intake(fifo)
