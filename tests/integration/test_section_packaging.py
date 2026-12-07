import json
import os
import subprocess
import sysconfig
from pathlib import Path

import pytest

from struct_ai.cli import beam_checks
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service
from tests.component_reference import cover_request, development_request, shear_request
from tools.package_manifest import write_manifest
from tools.smoke_frozen import isolated_environment
from tools.smoke_sections import run_smoke, validate_payload


@pytest.mark.parametrize(
    ("case", "overrides", "expected_exit", "error_type"),
    [
        ("conservative", {}, 0, None),
        (
            "direct_nonconvex",
            {"method": "STRAIN_COMPATIBILITY_WITH_IS456_LOAD_CONTOUR"},
            1,
            None,
        ),
        ("current_code", {"source_basis": "CURRENT_AMENDED_CODE"}, 2, "MissingCodeValue"),
    ],
)
def test_installed_column_command_matches_service_and_protects_evidence(
    tmp_path, case, overrides, expected_exit, error_type
):
    """Actually execute the installed entry point, not -m or an imported main callback."""
    script = Path(sysconfig.get_path("scripts")) / (
        "struct-ai-column.exe" if os.name == "nt" else "struct-ai-column"
    )
    assert script.is_file(), "Install the project before running the no-skip packaging gate"
    root = Path(__file__).resolve().parents[2]
    request = json.loads((root / "examples/SAMPLE_column_biaxial.json").read_text(encoding="utf-8"))
    request.update(overrides)
    request["calculation_label"] = f"SAMPLE installed entry-point regression: {case}"
    cwd = tmp_path / "unrelated working directory"
    cwd.mkdir()
    source, result, trace, failure = (
        cwd / name for name in ("input.json", "result.json", "trace.md", "error.json")
    )
    source.write_text(json.dumps(request), encoding="utf-8")
    command = [
        str(script),
        str(source),
        "--output",
        str(result),
        "--report",
        str(trace),
        "--error-output",
        str(failure),
    ]
    environment = isolated_environment(os.environ, windows=os.name == "nt")
    environment.update(
        PYTHONUTF8="1", APPDATA=str(cwd / "state"), XDG_STATE_HOME=str(cwd / "state")
    )
    completed = subprocess.run(
        command, cwd=cwd, env=environment, capture_output=True, timeout=60, check=False
    )
    assert completed.returncode == expected_exit, completed.stderr.decode("utf-8", errors="replace")
    if expected_exit in (0, 1):
        expected = engine_service.run_column_json(source.read_text(encoding="utf-8"))
        payload = json.loads(result.read_text(encoding="utf-8"))
        report = trace.read_text(encoding="utf-8")
        assert payload == expected.model_dump(mode="json")
        assert report == engine_service.column_report(expected)
        validate_payload(payload, expected_exit, report)
        assert not failure.exists()
    else:
        assert not result.exists() and not trace.exists()
        assert json.loads(failure.read_text(encoding="utf-8"))["error"]["type"] == error_type
    protected = {p: p.read_bytes() for p in (source, result, trace, failure) if p.exists()}
    repeated = subprocess.run(
        command, cwd=cwd, env=environment, capture_output=True, timeout=60, check=False
    )
    assert repeated.returncode == 2
    assert all(path.read_bytes() == before for path, before in protected.items())


def test_real_source_smoke_exercises_all_49_paths_from_unrelated_working_directory(tmp_path):
    summary = run_smoke(tmp_path / "source", None, None)
    assert summary["status"] == "PASS" and summary["case_count"] == 49
    assert summary["mode"] == "SOURCE_PYTHON"
    assert not summary["clean_windows_no_python_accepted"]
    assert [c["exit_code"] for c in summary["cases"]].count(0) == 16
    assert [c["exit_code"] for c in summary["cases"]].count(1) == 12
    assert [c["exit_code"] for c in summary["cases"]].count(2) == 21
    assert {
        case["name"] for case in summary["cases"] if case["name"].startswith("shear_scope_")
    } == {
        "shear_scope_slab",
        "shear_scope_coupling",
        "shear_scope_earthquake",
        "shear_scope_legacy_unclassified",
    }
    with pytest.raises(FileExistsError):
        run_smoke(tmp_path / "source", None, None)


@pytest.mark.parametrize("defect", ["hash", "warning", "false_ok", "empty_checks"])
def test_smoke_verifier_does_not_accept_tampered_result(defect):
    run = engine_service.assess_beam_checks(development_request())
    payload = json.loads(run.model_dump_json())
    report = engine_service.beam_checks_report(run)
    if defect == "hash":
        payload["result_hash"] = "0" * 64
    if defect == "warning":
        payload["result"]["warnings"] = []
    if defect == "false_ok":
        payload["result"]["checks"][0]["ok"] = False
    if defect == "empty_checks":
        payload["result"]["checks"] = []
    if defect != "hash":
        new_hash = content_hash(payload["result"])
        report = report.replace(payload["result_hash"], new_hash)
        payload["result_hash"] = new_hash
    with pytest.raises(RuntimeError):
        validate_payload(payload, 0, report)


@pytest.mark.parametrize("defect", ["role", "actions", "revision", "limitations"])
def test_smoke_verifier_rejects_fresh_shear_scope_tampering(defect):
    run = engine_service.assess_beam_checks(shear_request())
    payload = json.loads(run.model_dump_json())
    report = engine_service.beam_checks_report(run)
    if defect == "role":
        payload["result"]["inputs"]["member_role"] = "SOLID_SLAB_OR_SLAB_STRIP"
    elif defect == "actions":
        payload["result"]["inputs"]["action_scope"] = "INCLUDES_EARTHQUAKE"
    elif defect == "revision":
        payload["result"]["analysis_revision"] = "beam-checks-draft-v1"
    else:
        payload["result"]["limitations"] = []
    new_hash = content_hash(payload["result"])
    report = report.replace(payload["result_hash"], new_hash)
    payload["result_hash"] = new_hash
    with pytest.raises(RuntimeError, match="explicit unverified scope"):
        validate_payload(payload, 0, report)


def test_windowed_no_console_saves_failure_json_without_fabricated_result(tmp_path, monkeypatch):
    source, failure, output = (tmp_path / n for n in ("input.json", "failure.json", "result.json"))
    source.write_text(json.dumps(cover_request() | {"request_fire_check": True}))
    monkeypatch.setattr("sys.stdout", None)
    monkeypatch.setattr("sys.stderr", None)
    assert (
        beam_checks.main([str(source), "--output", str(output), "--error-output", str(failure)])
        == 2
    )
    assert not output.exists()
    assert json.loads(failure.read_text())["error"]["type"] == "MissingCodeValue"


def test_windowed_no_console_requires_explicit_result_path(tmp_path, monkeypatch):
    source, failure = tmp_path / "input.json", tmp_path / "failure.json"
    source.write_text(json.dumps(development_request()))
    monkeypatch.setattr("sys.stdout", None)
    monkeypatch.setattr("sys.stderr", None)
    assert beam_checks.main([str(source), "--error-output", str(failure)]) == 2
    assert json.loads(failure.read_text())["error"]["type"] == "FileContractError"


def test_windowed_real_calculation_retains_warnings_in_saved_result_and_report(
    tmp_path, monkeypatch
):
    source, output, trace = (tmp_path / n for n in ("input.json", "result.json", "trace.md"))
    source.write_text(json.dumps(development_request()))
    monkeypatch.setattr("sys.stdout", None)
    monkeypatch.setattr("sys.stderr", None)
    assert beam_checks.main([str(source), "--output", str(output), "--report", str(trace)]) == 0
    payload = json.loads(output.read_text())
    assert payload["result"]["warnings"][0] in trace.read_text(encoding="utf-8")


def test_final_bundle_manifest_includes_evidence_and_refuses_overwrite(tmp_path):
    (tmp_path / "README.md").write_text("DRAFT")
    (tmp_path / "ci-evidence").mkdir()
    (tmp_path / "ci-evidence/summary.json").write_text('{"status":"PASS"}')
    manifest = write_manifest(tmp_path, "f" * 40)
    assert {r["path"] for r in manifest["files"]} == {"README.md", "ci-evidence/summary.json"}
    assert not manifest["building_design_available"] and not manifest["verified_code_compliance"]
    assert manifest["draft_column_interaction_available"]
    assert manifest["draft_ductile_component_checks_available"]
    assert manifest["draft_beam_confinement_checks_available"]
    assert not manifest["complete_ductile_design_available"]
    assert manifest["draft_square_footing_checks_available"]
    assert "twelve-tool" in manifest["scope"] and "axial square-pad" in manifest["scope"]
    assert manifest["draft_footing_transfer_checks_available"]
    assert manifest["ollama_fixed_prompt_test_available"]
    assert not manifest["complete_connection_design_available"]
    assert not manifest["live_model_acceptance_passed"]
    assert not manifest["complete_foundation_design_available"]
    assert not manifest["column_full_scope_acceptance_passed"]
    assert manifest["symmetric_mixed_diameter_cage_available"]
    assert manifest["eq26_reference_case_count"] == 128
    assert not manifest["eq26_full_building_reproduction_available"]
    assert not manifest["digitally_signed"] and not manifest["installer"]
    before = (tmp_path / "DRAFT-BUNDLE-MANIFEST.json").read_bytes()
    with pytest.raises(FileExistsError):
        write_manifest(tmp_path, "f" * 40)
    assert (tmp_path / "DRAFT-BUNDLE-MANIFEST.json").read_bytes() == before
    with pytest.raises(ValueError):
        write_manifest(tmp_path, "latest")


@pytest.mark.parametrize(
    "family,case,expected_exit,error_type",
    [
        ("beam", "sample", 0, None),
        ("column", "sample", 0, None),
        ("joint", "sample", 0, None),
        ("joint", "equality", 1, None),
        ("beam", "current_code", 2, "MissingCodeValue"),
        ("joint", "auto_width", 2, "MissingCodeValue"),
        ("column", "auto_h", 2, "MissingCodeValue"),
        ("beam", "unconfirmed", 2, "ScopeRefusal"),
    ],
)
def test_installed_ductile_command_matches_ui_service_and_protects_all_files(
    tmp_path, family, case, expected_exit, error_type
):
    script = Path(sysconfig.get_path("scripts")) / (
        "struct-ai-ductile.exe" if os.name == "nt" else "struct-ai-ductile"
    )
    assert script.is_file(), "Install the project; this acceptance test never skips"
    root = Path(__file__).resolve().parents[2]
    request = json.loads(
        (root / f"examples/SAMPLE_ductile_{family}.json").read_text(encoding="utf-8")
    )
    if case == "equality":
        request["x_positive"]["horizontal_joint_shear_kn"] = 1125.0
    elif case == "current_code":
        request["source_basis"] = "CURRENT_AMENDED_CODE"
    elif case == "auto_width":
        request["request_effective_width_derivation"] = True
    elif case == "auto_h":
        request["geometry"]["request_effective_link_h_derivation"] = True
    elif case == "unconfirmed":
        request["actions"]["capacities_match_supplied_bars_declared"] = False
    folder = tmp_path / "unrelated ductile input folder"
    folder.mkdir()
    source, result, report, error = (
        folder / name for name in ("input.json", "result.json", "trace.md", "error.json")
    )
    source.write_text(json.dumps(request), encoding="utf-8")
    command = [
        str(script),
        str(source),
        "--output",
        str(result),
        "--report",
        str(report),
        "--error-output",
        str(error),
    ]
    environment = isolated_environment(os.environ, windows=os.name == "nt")
    environment.update(APPDATA=str(folder / "profile"), XDG_STATE_HOME=str(folder / "profile"))
    completed = subprocess.run(
        command, cwd=folder, env=environment, capture_output=True, timeout=60, check=False
    )
    assert completed.returncode == expected_exit, completed.stderr.decode("utf-8", errors="replace")
    if expected_exit in (0, 1):
        fields = engine_service.section_form_from_json("ductile_" + family, json.dumps(request))
        expected = engine_service.run_section_form("ductile_" + family, fields)
        payload = json.loads(result.read_text(encoding="utf-8"))
        text = report.read_text(encoding="utf-8")
        assert payload == expected.model_dump(mode="json")
        assert text == engine_service.section_report(expected)
        validate_payload(payload, expected_exit, text)
        assert not error.exists()
    else:
        assert json.loads(error.read_text(encoding="utf-8"))["error"]["type"] == error_type
        assert not result.exists() and not report.exists()
    protected = {p: p.read_bytes() for p in (source, result, report, error) if p.exists()}
    repeated = subprocess.run(
        command, cwd=folder, env=environment, capture_output=True, timeout=60, check=False
    )
    assert repeated.returncode == 2
    assert all(path.read_bytes() == before for path, before in protected.items())
