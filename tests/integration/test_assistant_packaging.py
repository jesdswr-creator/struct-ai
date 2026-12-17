# ruff: noqa: E402

import json
import shutil

import pytest

from tests.qt_runtime import skip_module_without_qt

skip_module_without_qt()

from struct_ai.exceptions import EngineeringError
from tools.smoke_assistant import COMPARE_FILES, run_smoke, validate_assistant_evidence


@pytest.fixture(scope="module")
def actual_assistant_evidence(tmp_path_factory):
    output = tmp_path_factory.mktemp("assistant-protocol") / "source"
    summary = run_smoke(output, None, None)
    assert summary["status"] == "PASS"
    return output


def test_actual_source_gui_http_process_workflows_are_fixture_not_live_evidence(
    actual_assistant_evidence,
):
    folder = actual_assistant_evidence
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    assert summary["mode"] == "SOURCE_PYTHON"
    assert summary["case_count"] == 15
    assert summary["protocol_fixture_only"] and not summary["live_model_evidence"]
    assert set(summary["file_sha256"]) == set(COMPARE_FILES)
    assert not summary["building_design_available"]
    assert not summary["clean_windows_no_python_accepted"]
    with pytest.raises(FileExistsError):
        run_smoke(folder, None, None)
    with pytest.raises(RuntimeError, match="source/frozen"):
        validate_assistant_evidence(folder, frozen=True)


@pytest.mark.parametrize(
    "defect",
    [
        "live_claim",
        "case_count",
        "fixture_flag",
        "packet_hash",
        "suite_hash",
        "suite_observations",
        "suite_http_context",
        "suite_missing_chat",
        "form_values",
        "guide_prose",
        "ductile_guide_prose",
        "ductile_run_hash",
        "manual_only_refusal",
        "footing_guide_prose",
        "footing_run_hash",
        "footing_manual_only_refusal",
        "shear_manual_only_refusal",
        "run_hash",
        "http_keep_alive",
        "http_cancel",
        "code_digest",
        "screenshot",
    ],
)
def test_verifier_refuses_tampered_protocol_evidence(actual_assistant_evidence, tmp_path, defect):
    folder = tmp_path / "altered"
    shutil.copytree(actual_assistant_evidence, folder)
    name = {
        "packet_hash": "proposal-reply.json",
        "suite_hash": "fixed-suite-report.json",
        "suite_observations": "fixed-suite-observations.json",
        "suite_http_context": "http-protocol.json",
        "suite_missing_chat": "http-protocol.json",
        "form_values": "fields-after.json",
        "run_hash": "section-run.json",
        "ductile_run_hash": "ductile-run.json",
        "manual_only_refusal": "ductile-manual-refusal.json",
        "footing_manual_only_refusal": "footing-manual-refusal.json",
        "shear_manual_only_refusal": "shear-manual-refusal.json",
        "footing_run_hash": "footing-run.json",
        "http_keep_alive": "http-protocol.json",
        "http_cancel": "http-protocol.json",
    }.get(defect, "assistant.json")
    if defect == "guide_prose":
        (folder / "guide.txt").write_text("Approved safe building", encoding="utf-8")
    elif defect == "ductile_guide_prose":
        (folder / "ductile-guide.txt").write_text("Equality passes", encoding="utf-8")
    elif defect == "footing_guide_prose":
        (folder / "footing-guide.txt").write_text("Soil capacity is assumed safe", encoding="utf-8")
    elif defect == "screenshot":
        (folder / "assistant.png").write_bytes(b"not a screenshot")
    else:
        data = json.loads((folder / name).read_text(encoding="utf-8"))
        if defect == "live_claim":
            data["live_model_evidence"] = True
        elif defect == "case_count":
            data["case_count"] = 7
        elif defect == "fixture_flag":
            data["protocol_fixture_only"] = False
        elif defect == "packet_hash":
            data["reply_hash"] = "0" * 64
        elif defect == "suite_hash":
            data["packet"]["reply_hash"] = "0" * 64
        elif defect == "suite_observations":
            data["outcomes"][0]["passed"] = False
        elif defect == "suite_http_context":
            body = next(
                body
                for _, path, body in data["requests"]
                if path == "/api/chat" and body["keep_alive"] == "5m"
            )
            context = json.loads(body["messages"][1]["content"])
            context["current_form"]["geometry.web_width_mm"] = "PRIVATE PROJECT"
            body["messages"][1]["content"] = json.dumps(context)
        elif defect == "suite_missing_chat":
            index = next(
                i
                for i, (_, path, body) in enumerate(data["requests"])
                if path == "/api/chat" and body["keep_alive"] == "5m"
            )
            data["requests"].pop(index)
        elif defect == "form_values":
            data["geometry.web_width_mm"] = "999"
        elif defect in ("run_hash", "ductile_run_hash", "footing_run_hash"):
            data["result_hash"] = "0" * 64
        elif defect in (
            "manual_only_refusal",
            "footing_manual_only_refusal",
            "shear_manual_only_refusal",
        ):
            data["message"] = "An unrelated refusal"
        elif defect == "http_keep_alive":
            next(body for _, path, body in data["requests"] if path == "/api/chat")[
                "keep_alive"
            ] = 600
        elif defect == "http_cancel":
            data["requests"] = data["requests"][:-2]
        else:
            data["code_data_digest"] = "0" * 64
        (folder / name).write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises((RuntimeError, EngineeringError)):
        validate_assistant_evidence(folder, frozen=False)


def test_source_semantic_file_parity_is_checked_without_claiming_frozen_execution(
    actual_assistant_evidence, tmp_path
):
    folder = tmp_path / "copy"
    shutil.copytree(actual_assistant_evidence, folder)
    summary = validate_assistant_evidence(
        folder, frozen=False, source_evidence=actual_assistant_evidence
    )
    assert summary["full_semantic_files_compared"]
    assert summary["mode"] == "SOURCE_PYTHON"
    path = folder / "refusal.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["message"] += " Still refused, but not the actual source text."
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(RuntimeError, match="semantic evidence differs"):
        validate_assistant_evidence(folder, frozen=False, source_evidence=actual_assistant_evidence)
