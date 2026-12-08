"""Essential-input footing through the same form/history/assistant contracts as other tools."""

from __future__ import annotations

import json

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError
from struct_ai.services.section_assistant import field_specs, proposals, result_facts
from struct_ai.services.section_forms import walk
from tests.footing_reference import axial_pad
from tests.unit.test_section_assistant import patch, suggestion_request


def test_footing_form_is_blank_essential_project_facts_not_derived_engineering_questions():
    tool = next(t for t in service.list_section_tools() if t.id == "square_footing")
    assert tool.page == "Columns"
    blank = service.blank_section_form(tool.id)
    assert blank and set(blank.values()) == {""}
    assert len(blank) == 21
    assert "soil.allowable_bearing_pressure_kpa" in blank
    assert "soil.bearing_basis" in blank
    for derived in (
        "effective_depth",
        "punching_perimeter",
        "required_steel",
        "shear_stress",
        "spacing",
        "bar_count",
        "plan_width",
    ):
        assert not any(derived in path for path in blank)
    with pytest.raises(InputOutOfRange):
        service.validate_section_form(tool.id, blank)
    capabilities = service.get_engine_status()
    assert capabilities.draft_square_footing_checks_available
    assert not capabilities.complete_foundation_design_available
    assert not capabilities.building_design_available


def test_footing_roundtrip_worker_payload_reports_and_saved_history_match(tmp_path):
    fields = service.section_form_from_json("square_footing", json.dumps(axial_pad()))
    samples = service.list_section_samples("square_footing")
    assert samples and "SAMPLE" in samples[0].title
    assert "settlement" in samples[0].description
    assert service.load_section_sample("square_footing", samples[0].id) == fields
    run = service.run_section_form("square_footing", fields)
    assert run == service.calculate_footing(axial_pad())
    path = tmp_path / "footing.section.json"
    service.save_section_workspace(path, "square_footing", fields, run)
    saved, _ = service.load_section_workspace(path)
    assert service.section_workspace_fields(saved) == fields
    assert service.validate_section_run(saved.workspace.last_run) == run
    for kind, suffix in (("input", "json"), ("result", "json"), ("report", "md")):
        destination = tmp_path / (kind + "." + suffix)
        service.export_section_file(destination, kind, "square_footing", fields, run)
        if kind == "report":
            assert destination.read_text() == service.footing_report(run)
        elif kind == "input":
            assert service.read_section_input_file(destination, "square_footing") == fields
        else:
            assert service.validate_section_run(json.loads(destination.read_text())) == run
    with pytest.raises(InputOutOfRange):
        service.save_section_workspace(
            tmp_path / "stale.json",
            "square_footing",
            fields | {"soil.allowable_bearing_pressure_kpa": "100"},
            run,
        )
    facts = result_facts(run.model_dump(mode="json"))
    for i, quantity in enumerate(run.result.quantities):
        assert facts[f"quantity:{i}"] == {"kind": "quantity", **quantity.model_dump(mode="json")}


def test_all_footing_scope_code_material_and_geotechnical_basis_choices_are_manual():
    specs = field_specs("square_footing")
    for node in walk(service.section_form_definition("square_footing")):
        if node.kind in ("choice", "boolean"):
            assert node.path not in specs
            value = node.choices[0] if node.kind == "choice" else "true"
            request = suggestion_request(value, "square_footing")
            with pytest.raises(AssistantError, match="manual-only"):
                proposals(request, {"patches": [patch(node.path, value, value)]})
    assert "Footing" in service.assistant_field_guide("square_footing")


@pytest.mark.parametrize(
    "path,value,quote",
    [
        ("soil.allowable_bearing_pressure_kpa", "250", "250 kPa"),
        ("soil.dry_soil_unit_weight_kn_m3", "20", "20 kN/m³"),
        ("soil.dry_soil_unit_weight_kn_m3", "20", "20 kN/m3"),
        ("column.service_compression_kn", "1500", "1500 kN"),
    ],
)
def test_footing_extraction_can_copy_only_explicit_matching_units(path, value, quote):
    request = suggestion_request(quote, "square_footing")
    items = proposals(request, {"patches": [patch(path, value, quote)]})
    assert len(items) == 1 and items[0].value == value
    for wrong in (value, value + " mm", value + " kN·m", value + " kPa/mm"):
        request = suggestion_request(wrong, "square_footing")
        with pytest.raises(AssistantError):
            proposals(request, {"patches": [patch(path, value, wrong)]})
