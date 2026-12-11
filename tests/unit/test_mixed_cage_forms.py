"""Mixed-cage schema branches, manual choices and preserved v1 workspace history. Units: source."""

import json
import shutil
from pathlib import Path

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError
from struct_ai.services.section_assistant import field_specs, proposals
from tests.unit.test_column_mixed_cage import mixed_request
from tests.unit.test_section_assistant import patch, suggestion_request

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("primary,alternate", [(25.0, 22.0), (22.0, 25.0)])
def test_both_mixed_patterns_roundtrip_exactly_and_keep_selected_method(primary, alternate):
    payload = mixed_request(primary, alternate)
    fields = service.section_form_from_json("column_interaction", json.dumps(payload))
    assert fields["cage.arrangement"] == "SYMMETRIC_ALTERNATING_PERIMETER"
    assert fields["cage.alternate_bar_diameter_mm"] == str(alternate)
    assert service.validate_section_form("column_interaction", fields).model_dump() == payload
    assert service.run_section_form("column_interaction", fields) == service.assess_column(payload)
    assert fields["method"] == payload["method"]


def test_blank_form_does_not_pick_a_pattern_or_alternate_diameter():
    fields = service.blank_section_form("column_interaction")
    assert fields["cage.arrangement"] == ""
    assert fields["cage.alternate_bar_diameter_mm"] == ""


def test_only_explicitly_inactive_alternate_text_is_ignored():
    fields = service.load_section_sample("column_interaction", "SAMPLE_column_biaxial")
    assert fields["cage.arrangement"] == "SYMMETRIC_RECTANGULAR_PERIMETER"
    fields["cage.alternate_bar_diameter_mm"] = "unparsed inactive draft"
    request = service.validate_section_form("column_interaction", fields)
    assert "alternate_bar_diameter_mm" not in request.cage.model_dump()
    fields["cage.arrangement"] = "SYMMETRIC_ALTERNATING_PERIMETER"
    with pytest.raises(InputOutOfRange) as caught:
        service.validate_section_form("column_interaction", fields)
    assert caught.value.value["field"] == "cage.alternate_bar_diameter_mm"
    fields["cage.arrangement"] = ""
    with pytest.raises(InputOutOfRange) as caught:
        service.validate_section_form("column_interaction", fields)
    assert caught.value.value["field"] == "cage.arrangement"


def test_missing_new_form_keys_do_not_get_a_silent_uniform_default():
    fields = service.load_section_sample("column_interaction", "SAMPLE_column_biaxial")
    del fields["cage.arrangement"]
    with pytest.raises(InputOutOfRange):
        service.validate_section_form("column_interaction", fields)


def test_assistant_cannot_choose_pattern_but_can_copy_an_explicit_diameter():
    specs = field_specs("column_interaction")
    assert "cage.arrangement" not in specs
    assert specs["cage.alternate_bar_diameter_mm"]["minimum"] == 1
    assert specs["cage.alternate_bar_diameter_mm"]["maximum"] == 50
    request = suggestion_request(
        "SYMMETRIC_ALTERNATING_PERIMETER; alternate diameter 22 mm", "column_interaction"
    )
    with pytest.raises(AssistantError):
        proposals(
            request,
            {
                "patches": [
                    patch(
                        "cage.arrangement",
                        "SYMMETRIC_ALTERNATING_PERIMETER",
                        "SYMMETRIC_ALTERNATING_PERIMETER",
                    )
                ]
            },
        )
    accepted = proposals(
        request,
        {"patches": [patch("cage.alternate_bar_diameter_mm", "22", "alternate diameter 22 mm")]},
    )
    assert len(accepted) == 1 and accepted[0].value == "22"
    assert request.fields["cage.arrangement"] == ""


def legacy_column_document(*, history=True):
    """Actual archived pre-change run and its old fixed-arrangement form, not a fake result."""
    run = service.validate_section_run(
        json.loads((ROOT / "docs/evidence/columns/sample-run.json").read_text(encoding="utf-8"))
    )
    fields = service.section_form_from_json(
        "column_interaction", run.result.inputs.model_dump_json()
    )
    del fields["cage.arrangement"]
    del fields["cage.alternate_bar_diameter_mm"]
    workspace = {
        "kind": "DRAFT_SECTION_WORKSPACE",
        "schema_revision": "section-workspace-v1",
        "engine_version": run.result.engine_version,
        "building_project": False,
        "tool_id": "column_interaction",
        "fields": fields,
        "last_run": run.model_dump(mode="json") if history else None,
    }
    return {"workspace": workspace, "document_hash": content_hash(workspace)}, run


@pytest.mark.parametrize("history", [True, False])
def test_legacy_uniform_workspace_preserves_both_original_hashes_and_actual_numbers(
    tmp_path, history
):
    payload, original = legacy_column_document(history=history)
    path = tmp_path / "legacy.section.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    before = path.read_bytes()
    document, _digest = service.load_section_workspace(path)
    assert document.model_dump(mode="json") == payload
    fields = service.section_workspace_fields(document)
    assert fields["cage.arrangement"] == "SYMMETRIC_RECTANGULAR_PERIMETER"
    assert fields["cage.alternate_bar_diameter_mm"] == ""
    assert fields == payload["workspace"]["fields"] | {
        "cage.arrangement": "SYMMETRIC_RECTANGULAR_PERIMETER",
        "cage.alternate_bar_diameter_mm": "",
    }
    rerun = service.run_section_form("column_interaction", fields)
    # The catalogue digest is GLOBAL: adding M4/footing records changes NEW run metadata,
    # not any archived bytes, numbers, checks, used records or old result hashes.
    current_payload = rerun.result.model_dump()
    archived_payload = original.result.model_dump()
    assert (
        current_payload["code_usage"].pop("data_digest")
        == service.list_code_constants().data_digest
    )
    assert archived_payload["code_usage"].pop("data_digest") == (
        "182f5cd70facd992e854d33db6ce1e52b40df932230299d9bb895c886175d3f2"
    )
    assert current_payload == archived_payload  # ALL other fields, not selected numeric values.
    assert rerun.result_hash != original.result_hash
    assert path.read_bytes() == before
    # Replay against the exact old data catalogue, not mocked hashes or changed expectations.
    old_data = tmp_path / "legacy-codes"
    shutil.copytree(
        ROOT / "struct_ai/codes", old_data, ignore=shutil.ignore_patterns("__pycache__")
    )
    (old_data / "is13920_2016/data/ductile_draft.json").unlink()
    (old_data / "is456_2000/data/transverse_draft.json").unlink()
    (old_data / "is456_2000/data/footing_draft.json").unlink()
    (old_data / "is456_2000/data/footing_transfer_draft.json").unlink()
    (old_data / "is456_2000/data/load_combinations_draft.json").unlink()
    # Reconstruct the historical inventory, excluding later unrelated seismic additions.
    (old_data / "is456_2000/data/seismic_combination_draft.json").unlink()
    (old_data / "is1893_2016/data/seismic_weight_combination_draft.json").unlink()
    (old_data / "is1893_2016/data/horizontal_spectrum_draft.json").unlink()
    assert service.list_code_constants(data_root=old_data).data_digest == (
        "182f5cd70facd992e854d33db6ce1e52b40df932230299d9bb895c886175d3f2"
    )
    assert service.assess_column(original.result.inputs, data_root=old_data) == original
    new = tmp_path / "v2.section.json"
    service.save_section_workspace(new, "column_interaction", fields, rerun)
    restored, _ = service.load_section_workspace(new)
    assert restored.workspace.schema_revision == "section-workspace-v2"
    assert restored.workspace.last_run == rerun.model_dump(mode="json")


def test_legacy_hash_tampering_unknown_fields_and_missing_fields_refuse(tmp_path):
    original, _ = legacy_column_document()
    for index, mutation in enumerate(("tamper", "missing", "extra", "forged_variant")):
        payload = json.loads(json.dumps(original))
        fields = payload["workspace"]["fields"]
        if mutation == "missing":
            del fields["cage.bar_diameter_mm"]
        elif mutation == "extra":
            fields["surprise"] = "25"
        elif mutation == "forged_variant":
            fields["cage.arrangement"] = "SYMMETRIC_ALTERNATING_PERIMETER"
        else:
            fields["cage.bar_diameter_mm"] = "25"
        if mutation != "tamper":
            payload["document_hash"] = content_hash(payload["workspace"])
        path = tmp_path / f"bad-{index}.section.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(InputOutOfRange):
            service.load_section_workspace(path)


def test_new_mixed_workspace_and_trace_keep_positions_diameters_and_history(tmp_path):
    payload = mixed_request()
    fields = service.section_form_from_json("column_interaction", json.dumps(payload))
    run = service.run_section_form("column_interaction", fields)
    path = tmp_path / "mixed.section.json"
    service.save_section_workspace(path, "column_interaction", fields, run)
    doc, _ = service.load_section_workspace(path)
    assert service.section_workspace_fields(doc) == fields
    assert service.validate_section_run(doc.workspace.last_run) == run
    report = service.section_report(run)
    assert "Declared cage" in report and "Area (mm²)" in report
    for bar in run.result.bars:
        assert f"{bar.area_mm2:.15g}" in report
        assert f"{bar.x_mm:.15g}" in report
    assert run.result.code_usage.warning in report
