import json
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from struct_ai.exceptions import InputOutOfRange, MissingCodeValue
from struct_ai.serialization import canonical_json
from struct_ai.services import engine_service as service
from struct_ai.services.section_forms import walk
from struct_ai.services.section_samples import SAMPLES

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda sample: sample.id)
def test_actual_form_round_trip_matches_existing_json_service_and_report(sample):
    text = (ROOT / "examples" / f"{sample.id}.json").read_text(encoding="utf-8")
    resource = ROOT / "struct_ai/gui/resources/section_samples" / f"{sample.id}.json"
    assert resource.read_text(encoding="utf-8") == text
    fields = service.load_section_sample(sample.tool_id, sample.id)
    request = service.validate_section_form(sample.tool_id, fields)
    if sample.tool_id.startswith("flexure"):
        expected = service.run_beam_flexure_json(text)
        expected_report = service.beam_flexure_report(expected)
    elif sample.tool_id.startswith("ductile_"):
        expected = service.run_ductile_checks_json(text)
        expected_report = service.ductile_checks_report(expected)
    elif sample.tool_id == "square_footing":
        expected = service.run_footing_json(text)
        expected_report = service.footing_report(expected)
    elif sample.tool_id == "footing_transfer":
        expected = service.run_footing_transfer_json(text)
        expected_report = service.footing_transfer_report(expected)
    elif sample.tool_id == "column_interaction":
        expected = service.run_column_json(text)
        expected_report = service.column_report(expected)
    else:
        expected = service.run_beam_checks_json(text)
        expected_report = service.beam_checks_report(expected)
    stages = []
    actual = service.run_section_form(sample.tool_id, fields, progress=stages.append)
    assert canonical_json(actual) == canonical_json(expected)
    assert request.model_dump() == actual.result.inputs.model_dump()
    report = service.section_report(actual)
    assert report == expected_report
    assert "UNPROVIDED AMENDMENTS" in report
    assert "ENGINEERING REVIEW REQUIRED" in report
    assert len(stages) == 3
    assert actual.result.code_usage.warning in service.section_report(actual)
    assert service.validate_section_run(actual.model_dump(mode="json")) == actual


@pytest.mark.parametrize("tool", service.list_section_tools(), ids=lambda tool: tool.id)
def test_forms_start_empty_and_nullable_choices_are_explicit(tool):
    fields = service.blank_section_form(tool.id)
    assert fields and set(fields.values()) == {""}
    with pytest.raises(InputOutOfRange):
        service.validate_section_form(tool.id, fields)
    nodes = walk(service.section_form_definition(tool.id))
    for node in nodes:
        if node.nullable:
            assert fields[node.path + "?presence"] == ""
        if node.kind == "constant":
            assert node.path not in fields  # displayed fixed tool convention, not editable default
    with pytest.raises(FrozenInstanceError):
        nodes[0].label = "altered"


@pytest.mark.parametrize("text", ["", " ", "1,5", "nan", "NaN", "inf", "1e999", "12mm", "0x20"])
def test_bad_numeric_form_values_are_typed_errors_without_clamping(text):
    fields = service.load_section_sample("flexure_design", "SAMPLE_beam_rectangular")
    fields["geometry.web_width_mm"] = text
    with pytest.raises(InputOutOfRange) as caught:
        service.run_section_form("flexure_design", fields)
    assert caught.value.value == {"field": "geometry.web_width_mm", "entered": text}
    assert caught.value.clause and caught.value.limit


@pytest.mark.parametrize("text", ["yes", "1", "TRUE", ""])
def test_boolean_confirmations_are_not_coerced(text):
    fields = service.load_section_sample("development_length", "SAMPLE_beam_development_length")
    fields["acknowledge_unverified"] = text
    with pytest.raises(InputOutOfRange):
        service.validate_section_form("development_length", fields)


def test_surface_choice_labels_are_manual_and_blocked_in_the_development_form():
    for value, expected in (
        ("UNCOATED", "Uncoated · manually confirm from project documents"),
        ("COATED", "Coated · BLOCKED"),
        ("OTHER", "Other surface condition · BLOCKED"),
        ("UNKNOWN", "Unknown / not confirmed · BLOCKED"),
    ):
        assert (
            service.section_choice_label(
                value, tool_id="development_length", field_path="bar_surface_condition"
            )
            == expected
        )


def test_explicit_false_acknowledgement_still_refuses():
    fields = service.load_section_sample("development_length", "SAMPLE_beam_development_length")
    fields["acknowledge_unverified"] = "false"
    with pytest.raises(InputOutOfRange):
        service.run_section_form("development_length", fields)


def test_unknown_and_missing_form_keys_and_oversized_values_refuse():
    original = service.load_section_sample("development_length", "SAMPLE_beam_development_length")
    for changed in (
        original | {"invented": "1"},
        {k: v for k, v in original.items() if k != "stress_state"},
        original | {"calculation_label": "x" * 2001},
        original | {"bar_diameter_mm": 16},
    ):
        with pytest.raises(InputOutOfRange):
            service.validate_section_form("development_length", changed)


def test_nullable_no_flange_ignores_only_explicitly_inactive_children():
    fields = service.load_section_sample("flexure_design", "SAMPLE_beam_rectangular")
    fields["geometry.flange.thickness_mm"] = "not a number"
    assert service.validate_section_form("flexure_design", fields).geometry.flange is None
    fields["geometry.flange?presence"] = "value"
    with pytest.raises(InputOutOfRange):
        service.validate_section_form("flexure_design", fields)
    fields["geometry.flange?presence"] = ""
    with pytest.raises(InputOutOfRange):
        service.validate_section_form("flexure_design", fields)


def test_fixed_model_conventions_and_wrong_tool_import_cannot_be_overridden():
    text = (ROOT / "examples/SAMPLE_beam_rectangular.json").read_text()
    changed = json.loads(text) | {"method": "INVENTED"}
    with pytest.raises(InputOutOfRange):
        service.section_form_from_json("flexure_design", json.dumps(changed))
    with pytest.raises(InputOutOfRange):
        service.section_form_from_json("development_length", text)
    for unknown in ("building", "../codes", "", None):
        with pytest.raises(InputOutOfRange):
            service.blank_section_form(unknown)
        with pytest.raises(InputOutOfRange):
            service.load_section_sample("flexure_design", unknown)


def test_missing_fire_and_current_amendment_data_still_block_the_ui_service():
    fields = service.load_section_sample("cover_spacing", "SAMPLE_beam_cover_spacing")
    fields["request_fire_check"] = "true"
    with pytest.raises(MissingCodeValue):
        service.run_section_form("cover_spacing", fields)
    fields = service.load_section_sample("flexure_design", "SAMPLE_beam_rectangular")
    fields["source_basis"] = "CURRENT_AMENDED_CODE"
    with pytest.raises(MissingCodeValue):
        service.run_section_form("flexure_design", fields)


def test_failed_check_remains_a_result_not_a_fake_success():
    fields = service.load_section_sample("shear_torsion", "SAMPLE_beam_shear")
    fields["stirrups.spacing_mm"] = "1000"
    run = service.run_section_form("shear_torsion", fields)
    assert run.result.status == "REVISE_SECTION"
    assert any(not check.ok for check in run.result.checks)
    assert "REVISE_SECTION" in service.section_report(run)


def test_tampered_result_is_rejected_before_report_display():
    fields = service.load_section_sample("development_length", "SAMPLE_beam_development_length")
    run = service.run_section_form("development_length", fields)
    payload = run.model_dump(mode="json")
    payload["result"]["checks"][0]["capacity"] *= 2
    with pytest.raises(InputOutOfRange):
        service.section_report(payload)
    for invalid in ({}, {"result": []}, {"result": {"kind": "BUILDING"}}, None):
        with pytest.raises(InputOutOfRange):
            service.validate_section_run(invalid)
