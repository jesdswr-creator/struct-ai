import json
from pathlib import Path

import pytest

from struct_ai.exceptions import InputOutOfRange, ScopeRefusal
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service
from struct_ai.services.section_workspace import (
    WorkspaceFile,
    editable_workspace_fields,
    make_workspace,
)

ROOT = Path(__file__).resolve().parents[2]
LEGACY_RUN = ROOT / "tests/fixtures/development-length-v1/beam-checks.json"
LEGACY_WORKSPACE = ROOT / "tests/fixtures/development-length-v1/workspace.json"


def test_new_development_length_requires_manual_uncoated_and_records_it():
    fields = engine_service.load_section_sample(
        "development_length", "SAMPLE_beam_development_length"
    )
    run = engine_service.run_section_form("development_length", fields)

    assert run.result.analysis_revision == "beam-development-coating-scope-draft-v2"
    assert run.result.inputs.bar_surface_condition == "UNCOATED"
    assert "BAR SURFACE DECLARATION" in run.result.warnings[-1]
    report = engine_service.section_report(run)
    assert "UNCOATED" in report
    assert "UNPROVIDED AMENDMENTS" in report
    assert "ENGINEERING REVIEW REQUIRED" in report

    with pytest.raises(ScopeRefusal, match="manually confirmed UNCOATED"):
        engine_service.run_beam_checks_json(
            json.dumps(
                {
                    **run.result.inputs.model_dump(),
                    "bar_surface_condition": None,
                }
            )
        )


@pytest.mark.parametrize("condition", ["COATED", "OTHER", "UNKNOWN"])
def test_non_uncoated_development_bars_refuse_without_result(condition):
    fields = engine_service.load_section_sample(
        "development_length", "SAMPLE_beam_development_length"
    )
    fields["bar_surface_condition"] = condition
    with pytest.raises(ScopeRefusal, match="no result was produced"):
        engine_service.run_section_form("development_length", fields)


def test_missing_surface_in_new_json_input_refuses_without_a_result():
    fields = engine_service.load_section_sample(
        "development_length", "SAMPLE_beam_development_length"
    )
    valid = engine_service.run_section_form("development_length", fields)
    payload = valid.result.inputs.model_dump()
    del payload["bar_surface_condition"]

    with pytest.raises(ScopeRefusal, match="unclassified surface conditions are refused"):
        engine_service.run_beam_checks_json(json.dumps(payload))


def test_imported_pre_safeguard_input_keeps_surface_blank_and_cannot_run():
    payload = json.loads(LEGACY_RUN.read_text(encoding="utf-8"))
    historical_inputs = payload["result"]["inputs"]
    fields = engine_service.section_form_from_json(
        "development_length", json.dumps(historical_inputs)
    )

    assert fields["bar_surface_condition"] == ""
    with pytest.raises(InputOutOfRange):
        engine_service.run_section_form("development_length", fields)


def test_pre_safeguard_result_is_historical_with_stable_hash_and_warning():
    payload = json.loads(LEGACY_RUN.read_text(encoding="utf-8"))
    run = engine_service.validate_section_run(payload)

    assert run.result.analysis_revision == "beam-checks-draft-v1"
    assert run.result_hash == "56d9c1f10f3cfbf21dfc81b1dcde3872ac32315fdfe5d6a074ed4fc09bea1c38"
    assert run.result.inputs.bar_surface_condition is None
    assert "bar_surface_condition" not in run.model_dump(mode="json")["result"]["inputs"]
    report = engine_service.section_report(run)
    assert "HISTORICAL DEVELOPMENT RESULT" in report
    assert "bar-surface condition" in report
    assert "UNPROVIDED AMENDMENTS" in report


def test_old_workspace_opens_with_new_field_blank_and_preserves_old_result():
    document = WorkspaceFile.model_validate_json(LEGACY_WORKSPACE.read_text(encoding="utf-8"))
    fields = editable_workspace_fields(document)

    assert document.workspace.schema_revision == "section-workspace-v2"
    assert fields["bar_surface_condition"] == ""
    assert document.workspace.last_run["result"]["analysis_revision"] == "beam-checks-draft-v1"


def test_old_history_cannot_be_reclassified_and_new_workspace_has_new_revision():
    old = json.loads(LEGACY_WORKSPACE.read_text(encoding="utf-8"))
    old_workspace = old["workspace"]
    old_workspace["fields"]["bar_surface_condition"] = "UNCOATED"
    old["document_hash"] = content_hash(old_workspace)
    with pytest.raises(InputOutOfRange, match="exact pre-surface schema"):
        WorkspaceFile.model_validate(old)

    fields = engine_service.load_section_sample(
        "development_length", "SAMPLE_beam_development_length"
    )
    run = engine_service.run_section_form("development_length", fields)
    current = make_workspace("development_length", fields, run)
    assert current.workspace.schema_revision == "section-workspace-v5"
    assert current.workspace.last_run["result"]["analysis_revision"] == (
        "beam-development-coating-scope-draft-v2"
    )
