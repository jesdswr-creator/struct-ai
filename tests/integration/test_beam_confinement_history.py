"""Exact historical beam files remain readable; new engineering inputs are never inferred."""

import json
from pathlib import Path

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service

LEGACY = Path(__file__).resolve().parents[1] / "fixtures/ductile-v1/beam.section.json"


def test_legacy_workspace_hash_and_result_unchanged_new_controls_blank_then_saved_as_v3(tmp_path):
    before = LEGACY.read_bytes()
    original = json.loads(before)
    document, _ = service.load_section_workspace(LEGACY)
    assert document.model_dump(mode="json") == original
    fields = service.section_workspace_fields(document)
    added = {key for key in fields if key.startswith("confinement.")}
    assert len(added) == 8 and all(fields[key] == "" for key in added)
    assert {key: value for key, value in fields.items() if key not in added} == (
        original["workspace"]["fields"]
    )
    historical = service.validate_section_run(document.workspace.last_run)
    with pytest.raises(InputOutOfRange):
        service.run_section_form("ductile_beam", fields)
    destination = tmp_path / "new.section.json"
    service.save_section_workspace(destination, "ductile_beam", fields, historical)
    fresh, _ = service.load_section_workspace(destination)
    assert fresh.workspace.schema_revision == "section-workspace-v3"
    assert fresh.workspace.last_run == document.workspace.last_run
    assert fresh.document_hash != document.document_hash
    assert service.section_workspace_fields(fresh) == fields
    assert LEGACY.read_bytes() == before


@pytest.mark.parametrize(
    "field,value", [("confinement.core_outer_width_mm", "260"), ("calculation_label", "changed")]
)
def test_old_result_cannot_be_attached_to_changed_or_new_engineering_inputs(tmp_path, field, value):
    document, _ = service.load_section_workspace(LEGACY)
    fields = service.section_workspace_fields(document) | {field: value}
    run = service.validate_section_run(document.workspace.last_run)
    target = tmp_path / "not-written.json"
    with pytest.raises(InputOutOfRange):
        service.save_section_workspace(target, "ductile_beam", fields, run)
    assert not target.exists()
    # Explicit draft-only save remains possible, without misleading old results.
    service.save_section_workspace(target, "ductile_beam", fields, None)
    draft, _ = service.load_section_workspace(target)
    assert draft.workspace.last_run is None and draft.workspace.fields == fields


@pytest.mark.parametrize(
    "defect", ["missing", "unknown", "new_field", "changed_value", "changed_revision"]
)
def test_legacy_workspace_migration_is_not_a_general_missing_field_or_hash_bypass(tmp_path, defect):
    payload = json.loads(LEGACY.read_text(encoding="utf-8"))
    fields = payload["workspace"]["fields"]
    if defect == "missing":
        del fields["geometry.clear_span_mm"]
    elif defect == "unknown":
        fields["unknown"] = "value"
    elif defect == "new_field":
        fields["confinement.core_outer_width_mm"] = "260"
    elif defect == "changed_value":
        fields["geometry.clear_span_mm"] = "8000"
    else:
        payload["workspace"]["schema_revision"] = "section-workspace-v3"
    payload["document_hash"] = content_hash(payload["workspace"])
    target = tmp_path / "changed.section.json"
    target.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(InputOutOfRange):
        service.load_section_workspace(target)


def test_missing_confinement_from_a_fresh_result_cannot_be_relabelled_as_old_scope():
    fields = service.load_section_sample("ductile_beam", "SAMPLE_ductile_beam")
    run = service.run_section_form("ductile_beam", fields)
    raw = run.model_dump(mode="json")
    del raw["result"]["inputs"]["confinement"]
    raw["result_hash"] = content_hash(raw["result"])
    with pytest.raises(InputOutOfRange):
        service.validate_section_run(raw)
