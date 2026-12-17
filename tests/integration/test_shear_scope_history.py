"""Old unclassified shear files stay readable without becoming fresh engineering checks."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.component_reference import shear_request

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/shear-v1"
LEGACY = FIXTURES / "beam.section.json"
OLD_RESULT_HASH = "dcaaf1e224d98a0686f5096b19af605eaaaffffc4fc84880005ad398d67f321a"


def test_original_workspace_is_unchanged_new_choices_blank_and_history_is_marked(tmp_path):
    before = LEGACY.read_bytes()
    assert hashlib.sha256(before).hexdigest() == (
        "9e3849be9abcdfa88694289aa213c3fd6a7894526f6972a524fbfdf6cdc46ea9"
    )
    original = json.loads(before)
    document, _ = service.load_section_workspace(LEGACY)
    assert document.model_dump(mode="json") == original
    fields = service.section_workspace_fields(document)
    added = {"member_role", "action_scope"}
    assert all(fields[key] == "" for key in added)
    assert {key: value for key, value in fields.items() if key not in added} == (
        original["workspace"]["fields"]
    )
    historical = service.validate_section_run(document.workspace.last_run)
    assert historical.result_hash == OLD_RESULT_HASH
    assert historical.result.analysis_revision == "beam-checks-draft-v1"
    old_report = (FIXTURES / "beam-report.md").read_text(encoding="utf-8")
    new_report = service.section_report(historical)
    warning = (
        "> **HISTORICAL UNCLASSIFIED SHEAR: the original result did not record member "
        "role or earthquake-action content. Do not treat it as a current-scope check; "
        "classify both explicitly and rerun.**\n"
    )
    assert warning in new_report
    assert new_report.replace(warning, "", 1) == old_report
    with pytest.raises(InputOutOfRange):
        service.run_section_form("shear_torsion", fields)

    # A save-as can retain old history without attributing newly invented classifications.
    destination = tmp_path / "historical.section.json"
    service.save_section_workspace(destination, "shear_torsion", fields, historical)
    reopened, _ = service.load_section_workspace(destination)
    assert reopened.workspace.schema_revision == "section-workspace-v4"
    assert reopened.workspace.last_run == document.workspace.last_run
    assert service.section_workspace_fields(reopened) == fields
    assert reopened.document_hash != document.document_hash
    assert LEGACY.read_bytes() == before

    # Once the user supplies BOTH declarations the old history cannot follow edited inputs.
    fields.update(member_role="FRAME_BEAM", action_scope="NON_SEISMIC_ONLY")
    with pytest.raises(InputOutOfRange):
        service.save_section_workspace(tmp_path / "stale.json", "shear_torsion", fields, historical)
    assert not (tmp_path / "stale.json").exists()
    current = service.run_section_form("shear_torsion", fields)
    assert current.result.analysis_revision == "beam-shear-scope-draft-v2"
    assert current.result_hash != OLD_RESULT_HASH
    assert current.result.checks == historical.result.checks
    assert current.result.quantities == historical.result.quantities
    # The same actual records were consumed; the global inventory digest changes when
    # unrelated draft seismic records are added. Preserve the historical snapshot intact.
    current_usage = current.result.code_usage.model_dump(mode="json")
    historical_usage = historical.result.code_usage.model_dump(mode="json")
    current_digest = current_usage.pop("data_digest")
    historical_digest = historical_usage.pop("data_digest")
    assert current_digest == service.list_code_constants().data_digest
    assert historical_digest != current_digest
    assert current_usage == historical_usage
    assert historical.result.code_usage.data_digest == (
        "9001a92a524dec780312f22560185a5295aae7b20f20f4bb2e2e3aa55c47e604"
    )
    assert current.result.code_usage.data_digest != historical.result.code_usage.data_digest
    service.save_section_workspace(tmp_path / "current.json", "shear_torsion", fields, current)
    latest, _ = service.load_section_workspace(tmp_path / "current.json")
    assert service.validate_section_run(latest.workspace.last_run) == current


@pytest.mark.parametrize(
    "defect", ["missing", "unknown", "new_field", "changed_input", "changed_revision"]
)
def test_migration_is_not_a_missing_fields_or_unchanged_history_bypass(tmp_path, defect):
    payload = json.loads(LEGACY.read_text(encoding="utf-8"))
    fields = payload["workspace"]["fields"]
    if defect == "missing":
        del fields["factored_shear_kn"]
    elif defect == "unknown":
        fields["unknown"] = "value"
    elif defect == "new_field":
        fields["member_role"] = "FRAME_BEAM"
    elif defect == "changed_input":
        fields["factored_shear_kn"] = "140"
    else:
        payload["workspace"]["schema_revision"] = "section-workspace-v4"
    payload["document_hash"] = content_hash(payload["workspace"])
    target = tmp_path / "changed.section.json"
    target.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(InputOutOfRange):
        service.load_section_workspace(target)


def test_old_partial_draft_can_reopen_without_claiming_a_result(tmp_path):
    payload = json.loads(LEGACY.read_text(encoding="utf-8"))
    payload["workspace"]["last_run"] = None
    payload["document_hash"] = content_hash(payload["workspace"])
    target = tmp_path / "old-draft.section.json"
    target.write_text(json.dumps(payload), encoding="utf-8")
    document, _ = service.load_section_workspace(target)
    fields = service.section_workspace_fields(document)
    assert fields["member_role"] == fields["action_scope"] == ""
    assert document.workspace.last_run is None
    with pytest.raises(InputOutOfRange):
        service.run_section_form("shear_torsion", fields)


def test_legacy_input_import_only_populates_a_draft_and_does_not_infer_scope(tmp_path):
    payload = json.loads(LEGACY.read_text(encoding="utf-8"))["workspace"]["last_run"]["result"][
        "inputs"
    ]
    text = json.dumps(payload)
    fields = service.section_form_from_json("shear_torsion", text)
    assert fields["member_role"] == fields["action_scope"] == ""
    with pytest.raises(InputOutOfRange):
        service.run_section_form("shear_torsion", fields)
    with pytest.raises(InputOutOfRange):
        service.run_beam_checks_json(text)
    input_file = tmp_path / "old-input.json"
    input_file.write_text(text, encoding="utf-8")
    assert service.read_section_input_file(input_file, "shear_torsion") == fields
    for bad in (
        payload | {"member_role": "FRAME_BEAM"},
        payload | {"action_scope": "NON_SEISMIC_ONLY"},
        payload | {"unknown": 123},
    ):
        with pytest.raises(InputOutOfRange):
            service.section_form_from_json("shear_torsion", json.dumps(bad))


@pytest.mark.parametrize(
    "field,value",
    [("member_role", "SHEAR_WALL_COUPLING_BEAM"), ("action_scope", "INCLUDES_EARTHQUAKE")],
)
def test_source_cli_refuses_unsupported_scope_and_writes_no_partial_result(tmp_path, field, value):
    source, output, report, failure = (
        tmp_path / name for name in ("input.json", "result.json", "report.md", "error.json")
    )
    source.write_text(json.dumps(shear_request() | {field: value}), encoding="utf-8")
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "struct_ai",
            "--beam-checks",
            str(source),
            "--output",
            str(output),
            "--report",
            str(report),
            "--error-output",
            str(failure),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=20,
        check=False,
    )
    assert completed.returncode == 2, completed.stderr
    assert json.loads(failure.read_text(encoding="utf-8"))["error"]["type"] == "ScopeRefusal"
    assert not output.exists() and not report.exists()
