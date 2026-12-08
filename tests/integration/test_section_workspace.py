import json
from pathlib import Path

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service


def sample():
    fields = service.load_section_sample("flexure_design", "SAMPLE_beam_rectangular")
    return fields, service.run_section_form("flexure_design", fields)


def test_blank_draft_save_load_is_not_a_building_project(tmp_path):
    fields = service.blank_section_form("flexure_design")
    path = tmp_path / "empty.section.json"
    digest = service.save_section_workspace(path, "flexure_design", fields, None)
    document, loaded_digest = service.load_section_workspace(path)
    assert digest == loaded_digest
    assert document.workspace.fields == fields
    assert document.workspace.last_run is None
    assert document.workspace.building_project is False
    assert document.workspace.kind == "DRAFT_SECTION_WORKSPACE"


def test_save_load_preserves_validated_inputs_history_engine_and_hash(tmp_path):
    fields, run = sample()
    path = tmp_path / "beam.section.json"
    digest = service.save_section_workspace(path, "flexure_design", fields, run)
    doc, loaded_digest = service.load_section_workspace(path)
    assert digest == loaded_digest
    assert doc.workspace.fields == fields
    assert doc.workspace.engine_version == run.result.engine_version
    assert service.validate_section_run(doc.workspace.last_run) == run
    assert doc.document_hash == content_hash(doc.workspace)
    rerun = service.run_section_form(doc.workspace.tool_id, doc.workspace.fields)
    assert rerun == run


def test_new_only_write_and_optimistic_conflict_preserve_existing_file(tmp_path):
    fields, run = sample()
    path = tmp_path / "beam.section.json"
    digest = service.save_section_workspace(path, "flexure_design", fields, run)
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        service.save_section_workspace(path, "flexure_design", fields, run)
    assert path.read_bytes() == original
    fields["calculation_label"] = "Edited explicit label"
    new_digest = service.save_section_workspace(
        path, "flexure_design", fields, None, expected_file_digest=digest
    )
    assert new_digest != digest
    path.write_text("Externally changed; do not overwrite me", encoding="utf-8")
    with pytest.raises(InputOutOfRange, match="changed"):
        service.save_section_workspace(
            path, "flexure_design", fields, None, expected_file_digest=new_digest
        )
    assert path.read_text() == "Externally changed; do not overwrite me"


def test_stale_run_cannot_be_saved_with_changed_inputs(tmp_path):
    fields, run = sample()
    fields["geometry.overall_depth_mm"] = "600"
    path = tmp_path / "stale.section.json"
    with pytest.raises(InputOutOfRange):
        service.save_section_workspace(path, "flexure_design", fields, run)
    assert not path.exists()


def test_tampering_is_detected_even_if_only_one_of_two_hashes_is_recomputed(tmp_path):
    fields, run = sample()
    path = tmp_path / "tampered.section.json"
    service.save_section_workspace(path, "flexure_design", fields, run)
    original = json.loads(path.read_text())
    altered = json.loads(path.read_text())
    altered["workspace"]["fields"]["calculation_label"] = "Changed"
    path.write_text(json.dumps(altered))
    with pytest.raises(InputOutOfRange):
        service.load_section_workspace(path)
    altered["document_hash"] = content_hash(altered["workspace"])
    path.write_text(json.dumps(altered))
    with pytest.raises(InputOutOfRange):
        service.load_section_workspace(path)
    original["workspace"]["schema_revision"] = "invented-v200"
    path.write_text(json.dumps(original))
    with pytest.raises(InputOutOfRange):
        service.load_section_workspace(path)


@pytest.mark.parametrize(
    "text",
    [
        '{"workspace":{},"workspace":{}}',
        "[]",
        '{"a":NaN}',
        "[" * 2000 + "0" + "]" * 2000,
        "é" * 1000001,
    ],
    ids=["duplicate", "array", "nonfinite", "deep", "oversize-utf8"],
)
def test_invalid_workspace_transport_refuses_without_large_pytest_ids(tmp_path, text):
    path = tmp_path / "invalid.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(InputOutOfRange):
        service.load_section_workspace(path)


def test_all_three_exports_are_exact_and_new_file_only(tmp_path):
    fields, run = sample()
    for kind, suffix in (("input", "json"), ("result", "json"), ("report", "md")):
        path = tmp_path / f"{kind}.{suffix}"
        service.export_section_file(path, kind, "flexure_design", fields, run)
        if kind == "input":
            assert service.read_section_input_file(path, "flexure_design") == fields
        elif kind == "result":
            assert service.validate_section_run(json.loads(path.read_text())) == run
        else:
            assert path.read_text(encoding="utf-8") == service.section_report(run)
        original = path.read_bytes()
        with pytest.raises(FileExistsError):
            service.export_section_file(path, kind, "flexure_design", fields, run)
        assert path.read_bytes() == original


def test_result_export_requires_completed_unchanged_inputs(tmp_path):
    fields, run = sample()
    with pytest.raises(InputOutOfRange):
        service.export_section_file(
            tmp_path / "none.json", "result", "flexure_design", fields, None
        )
    fields["factored_moment_kn_m"] = "121"
    with pytest.raises(InputOutOfRange):
        service.export_section_file(tmp_path / "stale.md", "report", "flexure_design", fields, run)
    assert not list(tmp_path.iterdir())


def test_directory_and_non_utf8_files_are_not_silently_accepted(tmp_path):
    with pytest.raises(InputOutOfRange):
        service.load_section_workspace(tmp_path)
    path = tmp_path / "bad.json"
    path.write_bytes(b"\xff\xfe")
    with pytest.raises(InputOutOfRange):
        service.read_section_input_file(path, "flexure_design")
    with pytest.raises(InputOutOfRange):
        service.load_section_workspace(Path(tmp_path / "missing.json"))
