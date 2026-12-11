# ruff: noqa: E402

import json
import shutil

import pytest

from tests.qt_runtime import skip_module_without_qt

skip_module_without_qt()

from tools.smoke_desktop import run_smoke, validate_desktop_evidence


@pytest.fixture(scope="module")
def real_desktop_evidence(tmp_path_factory):
    output = tmp_path_factory.mktemp("desktop-smoke") / "source"
    result = run_smoke(output, None, None)
    assert result["status"] == "PASS"
    return output


def test_real_desktop_entry_runs_all_tools_workers_and_file_flows(real_desktop_evidence):
    folder = real_desktop_evidence
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    assert summary["mode"] == "SOURCE_PYTHON" and summary["case_count"] == 50
    assert summary["counts"] == {
        "result": 18,
        "revise": 13,
        "refusal": 13,
        "cancel": 3,
        "reopen": 3,
    }
    assert len(summary["file_sha256"]) == 167
    assert "eq26-reference.md" in summary["file_sha256"]
    assert "pad-transfer-copy.json" in summary["file_sha256"]
    assert not summary["clean_windows_no_python_accepted"]
    assert not summary["native_windows_dpi_accepted"]
    assert not summary["building_design_available"]
    assert (folder / "desktop.png").read_bytes().startswith(b"\x89PNG")
    with pytest.raises(FileExistsError):
        run_smoke(folder, None, None)


@pytest.mark.parametrize(
    "defect",
    [
        "hash",
        "input",
        "workspace",
        "case_count",
        "claim",
        "cancel",
        "path",
        "report",
        "reference",
        "pad_copy",
    ],
)
def test_desktop_verifier_rejects_tampered_actual_evidence(real_desktop_evidence, tmp_path, defect):
    folder = tmp_path / "tampered"
    shutil.copytree(real_desktop_evidence, folder)
    case = folder / "cases/SAMPLE_beam_rectangular"
    if defect == "report":
        (case / "trace.md").write_text("not the returned trace", encoding="utf-8")
    elif defect == "reference":
        (folder / "eq26-reference.md").write_text("not the recorded reference", encoding="utf-8")
    else:
        path = {
            "hash": case / "result.json",
            "input": case / "input.json",
            "workspace": case / "workspace.section.json",
            "pad_copy": folder / "pad-transfer-copy.json",
        }.get(defect, folder / "desktop.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        if defect == "hash":
            data["result_hash"] = "0" * 64
        elif defect == "input":
            data["factored_moment_kn_m"] = 121.0
        elif defect == "workspace":
            data["workspace"]["fields"]["calculation_label"] = "Altered after save"
        elif defect == "pad_copy":
            data["fields"]["acknowledge_unverified"] = "true"
        elif defect == "case_count":
            data["case_count"] = 13
        elif defect == "claim":
            data["building_design_available"] = True
        elif defect == "cancel":
            next(c for c in data["cases"] if c["expected"] == "cancel")[
                "cancelled_without_result"
            ] = False
        elif defect == "path":
            data["cases"][0]["name"] = ".."
        path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(RuntimeError):
        validate_desktop_evidence(folder, frozen=False)


def test_full_file_comparison_uses_actual_source_outputs(real_desktop_evidence, tmp_path):
    folder = tmp_path / "copy"
    shutil.copytree(real_desktop_evidence, folder)
    result = validate_desktop_evidence(folder, frozen=False, source_evidence=real_desktop_evidence)
    assert result["full_source_export_files_compared"]
    path = folder / "cases/SAMPLE_beam_rectangular/trace.md"
    with path.open("a", encoding="utf-8") as stream:
        stream.write("\nExtra unreturned prose\n")
    with pytest.raises(RuntimeError, match="evidence differs"):
        validate_desktop_evidence(folder, frozen=False, source_evidence=real_desktop_evidence)


def test_source_run_cannot_claim_actual_frozen_execution(real_desktop_evidence):
    with pytest.raises(RuntimeError, match="fifty actual source/frozen"):
        validate_desktop_evidence(real_desktop_evidence, frozen=True)
