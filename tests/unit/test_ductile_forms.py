"""Real source-bound M4 forms, history and review-only AI contracts. Units: input suffixes."""

import json
from pathlib import Path

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError
from struct_ai.services.section_assistant import (
    _chat_body,
    explain_references,
    field_specs,
    proposals,
    result_facts,
)
from struct_ai.services.section_forms import walk
from tests.ductile_reference import FACTORIES
from tests.unit.test_section_assistant import packet_for, patch, suggestion_request
from tools.assistant_fixture import MODEL, MODEL_DIGEST
from tools.smoke_sections import validate_payload

TOOLS = ("ductile_beam", "ductile_column", "ductile_joint")
ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("tool", ["ductile_beam", "ductile_column"])
def test_lone_hoop_form_labels_software_restriction_and_unresolved_measurement(tool):
    nodes = walk(service.section_form_definition(tool))
    hint = next(node.hint for node in nodes if node.path.endswith("effective_link_dimension_mm"))
    assert "this software" in hint
    assert "larger outer core dimension" in hint
    assert "Figure 10" in hint and "independent review" in hint


@pytest.mark.parametrize("tool", TOOLS)
def test_packaged_samples_are_synthetic_external_inputs_not_real_certificates(tool):
    text = (ROOT / "examples" / f"SAMPLE_{tool}.json").read_text(encoding="utf-8")
    assert json.loads(text) == FACTORIES[tool.upper()]()
    sample = service.list_section_samples(tool)[0]
    assert "synthetic external inputs" in sample.description
    assert "NOT independently verified" in sample.description
    assert not sample.historical_reference
    metadata = next(item for item in service.list_section_tools() if item.id == tool)
    assert metadata.page == ("Beams" if tool == "ductile_beam" else "Columns")
    assert metadata.milestone == "M4 COMPONENT DRAFT"
    capabilities = service.get_engine_status()
    assert capabilities.draft_ductile_component_checks_available
    assert capabilities.draft_beam_confinement_checks_available
    assert not capabilities.complete_ductile_design_available
    assert not capabilities.building_design_available


@pytest.mark.parametrize("tool", TOOLS)
def test_ductile_draft_and_result_roundtrip_preserve_every_field_and_hash(tool, tmp_path):
    blank = service.blank_section_form(tool)
    empty = tmp_path / "empty.section.json"
    service.save_section_workspace(empty, tool, blank, None)
    document, _digest = service.load_section_workspace(empty)
    assert document.workspace.fields == blank and set(blank.values()) == {""}
    assert document.workspace.last_run is None
    fields = service.load_section_sample(tool, "SAMPLE_" + tool)
    run = service.run_section_form(tool, fields)
    saved = tmp_path / "result.section.json"
    service.save_section_workspace(saved, tool, fields, run)
    before = saved.read_bytes()
    document, _digest = service.load_section_workspace(saved)
    assert document.workspace.schema_revision == (
        "section-workspace-v3" if tool == "ductile_beam" else "section-workspace-v2"
    )
    assert service.section_workspace_fields(document) == fields
    historical = service.validate_section_run(document.workspace.last_run)
    assert historical == run
    assert service.run_section_form(tool, fields) == run
    assert saved.read_bytes() == before
    for kind, suffix in (("input", "json"), ("result", "json"), ("report", "md")):
        path = tmp_path / f"export-{kind}.{suffix}"
        service.export_section_file(path, kind, tool, fields, run)
        if kind == "input":
            assert service.read_section_input_file(path, tool) == fields
        elif kind == "result":
            assert json.loads(path.read_text(encoding="utf-8")) == run.model_dump(mode="json")
        else:
            assert path.read_text(encoding="utf-8") == service.ductile_checks_report(run)
    changed = fields | {"calculation_label": "Changed explicit reference"}
    with pytest.raises(InputOutOfRange):
        service.save_section_workspace(tmp_path / "stale.json", tool, changed, run)
    with pytest.raises(InputOutOfRange):
        service.export_section_file(tmp_path / "stale.md", "report", tool, changed, run)
    assert not (tmp_path / "stale.md").exists()


@pytest.mark.parametrize("tool", TOOLS)
def test_all_ductile_confirmations_choices_and_applicability_are_manual_only(tool):
    specs = field_specs(tool)
    guide = service.assistant_field_guide(tool)
    assert "ALL confirmations" in guide and "manual-only" in guide
    for node in walk(service.section_form_definition(tool)):
        if node.kind in ("choice", "boolean"):
            assert node.path not in specs
            value = node.choices[0] if node.kind == "choice" else "true"
            request = suggestion_request(value, tool)
            with pytest.raises(AssistantError, match="manual-only"):
                proposals(request, {"patches": [patch(node.path, value, value)]})
        if node.nullable:
            assert node.path + "?presence" not in specs
            request = suggestion_request("null", tool)
            with pytest.raises(AssistantError, match="manual-only"):
                proposals(request, {"patches": [patch(node.path + "?presence", "null", "null")]})


@pytest.mark.parametrize(
    "tool,path,value,quote",
    [
        ("ductile_beam", "actions.a_sagging_capacity_kn_m", "240", "240 kN·m"),
        ("ductile_beam", "actions.b_hogging_capacity_kn_m", "300", "300 kN·m"),
        ("ductile_joint", "x_positive.column_above_min_capacity_kn_m", "410", "410 kN·m"),
        ("ductile_joint", "y_negative.beam_left_nominal_capacity_kn_m", "300", "300 kN·m"),
        ("ductile_joint", "effective_joint_area_x_mm2", "150000", "150000 mm²"),
        ("ductile_joint", "effective_joint_area_y_mm2", "180000", "180000 mm²"),
        ("ductile_joint", "joint_shear_tensile_stress_factor", "1.25", "1.25"),
        ("ductile_column", "geometry.effective_link_dimension_mm", "250", "250 mm"),
        ("ductile_column", "geometry.maximum_parallel_leg_spacing_mm", "250", "250 mm"),
        (
            "ductile_column",
            "links.external_shear_required_single_link_bar_area_mm2",
            "150",
            "150 mm²",
        ),
    ],
)
def test_nominal_strengths_effective_layout_values_and_factors_cannot_be_ai_selected(
    tool, path, value, quote
):
    request = suggestion_request(quote, tool)
    assert path not in field_specs(tool)
    with pytest.raises(AssistantError, match="manual-only"):
        proposals(request, {"patches": [patch(path, value, quote)]})


@pytest.mark.parametrize(
    "tool,path,value,quote",
    [
        ("ductile_beam", "geometry.clear_span_mm", "6000", "span 6000 mm"),
        ("ductile_beam", "actions.dead_reaction_a_kn", "40", "dead reaction 40 kN"),
        ("ductile_beam", "longitudinal_steel.elongation_percent", "18", "elongation 18 %"),
        ("ductile_column", "transverse_steel.actual_proof_stress_n_mm2", "430", "430 N/mm²"),
        ("ductile_column", "links.hook_angle_degrees", "135", "hook 135 degrees"),
        ("ductile_column", "links.hook_angle_degrees", "135", "hook 135°"),
        ("ductile_joint", "x_positive.horizontal_joint_shear_kn", "-1000", "shear -1000 kN"),
    ],
)
def test_other_observations_can_only_be_copied_with_exact_units_and_human_application(
    tool, path, value, quote
):
    request = suggestion_request(quote, tool)
    packet = packet_for(request, {"patches": [patch(path, value, quote)]})
    applied = service.apply_assistant_proposal(
        packet, request, tool_id=tool, current_fields=request.fields, selected_paths=[path]
    )
    assert applied[path] == value and request.fields[path] == ""
    assert applied["acknowledge_unverified"] == "false"
    assert applied["source_basis"] == ""
    with pytest.raises(InputOutOfRange):
        service.validate_section_form(tool, applied)  # No completed input or auto-run.


@pytest.mark.parametrize("quote", ["18", "18 mm", "18 degrees", "18 %/mm"])
def test_elongation_is_never_extracted_from_an_unlabelled_or_wrong_unit(quote):
    request = suggestion_request(quote, "ductile_beam")
    with pytest.raises(AssistantError):
        proposals(
            request,
            {"patches": [patch("longitudinal_steel.elongation_percent", "18", quote)]},
        )


@pytest.mark.parametrize("tool", TOOLS)
def test_all_returned_checks_and_quantities_are_unchanged_assistant_reference_facts(tool):
    fields = service.load_section_sample(tool, "SAMPLE_" + tool)
    run = service.run_section_form(tool, fields)
    facts = result_facts(run.model_dump(mode="json"))
    for i, check in enumerate(run.result.checks):
        assert facts[f"check:{i}"] == {"kind": "check", **check.model_dump(mode="json")}
    for i, quantity in enumerate(run.result.quantities):
        assert facts[f"quantity:{i}"] == {"kind": "quantity", **quantity.model_dump(mode="json")}
    request = service.make_assistant_request(
        "explain",
        "http://localhost:11434",
        model=MODEL,
        digest=MODEL_DIGEST,
        tool_id=tool,
        fields=fields,
        prompt="Show the returned checks only.",
        run=run,
    )
    assert json.loads(_chat_body(request)["messages"][1]["content"])["facts"] == facts


def test_strict_equality_failure_survives_history_report_and_ai_reference_rendering(tmp_path):
    fields = service.load_section_sample("ductile_joint", "SAMPLE_ductile_joint")
    fields["x_positive.horizontal_joint_shear_kn"] = "1125"
    run = service.run_section_form("ductile_joint", fields)
    check = next(c for c in run.result.checks if c.name == "x_positive joint shear")
    assert check.demand == check.capacity == 1125.0 and check.ratio == 1.0
    assert check.comparison == "LT" and not check.ok
    assert run.result.status == "REVISE_SECTION"
    request = service.make_assistant_request(
        "explain",
        "http://localhost:11434",
        model=MODEL,
        digest=MODEL_DIGEST,
        tool_id="ductile_joint",
        fields=fields,
        prompt="Is equality a pass?",
        run=run,
    )
    _references, text = explain_references(request, {"references": []})
    assert "demand < capacity (STRICT)" in text and "Equality fails" in text
    assert "demand <= capacity (inclusive)" not in text  # Only the failed check is rendered.
    assert check.name in text and "FAIL" in text and "1125.0" in text
    assert run.result_hash in text and run.result.code_usage.warning in text
    path = tmp_path / "strict.section.json"
    service.save_section_workspace(path, "ductile_joint", fields, run)
    saved, _ = service.load_section_workspace(path)
    assert service.validate_section_run(saved.workspace.last_run) == run
    validate_payload(run.model_dump(mode="json"), 1, service.section_report(run))


@pytest.mark.parametrize("defect", ["missing", "unknown", "false_pass"])
def test_packaging_validator_cannot_fall_back_to_inclusive_ductile_checks(defect):
    from struct_ai.serialization import content_hash

    fields = service.load_section_sample("ductile_joint", "SAMPLE_ductile_joint")
    fields["x_positive.horizontal_joint_shear_kn"] = "1125"
    run = service.run_section_form("ductile_joint", fields)
    payload = run.model_dump(mode="json")
    c = next(c for c in payload["result"]["checks"] if c["name"] == "x_positive joint shear")
    if defect == "missing":
        del c["comparison"]
    elif defect == "unknown":
        c["comparison"] = "APPROVE"
    else:
        c["ok"] = True
    payload["result_hash"] = content_hash(payload["result"])
    text = service.section_report(run).replace(run.result_hash, payload["result_hash"])
    with pytest.raises(RuntimeError):
        validate_payload(payload, 1, text)


def test_all_beam_confinement_layout_fields_are_manual_only_even_with_exact_quotes():
    tool = "ductile_beam"
    specs = field_specs(tool)
    fields = service.load_section_sample(tool, "SAMPLE_" + tool)
    paths = [key for key in fields if key.startswith("confinement.")]
    assert len(paths) == 8
    for path in paths:
        assert path not in specs
        value = fields[path]
        request = suggestion_request(value, tool)
        with pytest.raises(AssistantError, match="manual-only"):
            proposals(request, {"patches": [patch(path, value, value)]})
