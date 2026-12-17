# ruff: noqa: E402

import json
import shutil
import subprocess
import sys

import pytest

from tests.qt_runtime import skip_module_without_qt

skip_module_without_qt()

from struct_ai.services.assistant_models import AssistantError
from tests.pdf_layout_fixtures import sample_pdf
from tools.assistant_fixture import OllamaProtocolFixture
from tools.smoke_pdf_intake import (
    PDF_NOTICE_FILES,
    run_smoke,
    validate_evidence,
    validate_frozen_notices,
)


@pytest.fixture(scope="module")
def pdf_evidence(tmp_path_factory):
    folder = tmp_path_factory.mktemp("pdf-smoke") / "source"
    summary = run_smoke(folder, None, None)
    assert summary["status"] == "PASS"
    return folder


def test_actual_source_pdf_ui_and_spawned_process_flow(pdf_evidence):
    summary = json.loads((pdf_evidence / "summary.json").read_text(encoding="utf-8"))
    assert summary["mode"] == "SOURCE_PYTHON" and summary["case_count"] == 8
    assert summary["protocol_fixture_only"] is True
    assert not summary["live_model_evidence"]
    assert not summary["real_project_pdf_evidence"]
    assert not summary["building_design_available"]
    with pytest.raises(FileExistsError):
        run_smoke(pdf_evidence, None, None)
    with pytest.raises(RuntimeError, match="source/frozen"):
        validate_evidence(pdf_evidence, frozen=True)


@pytest.mark.parametrize("defect", ["claim", "page", "review", "intake", "traffic", "extra-pull"])
def test_verifier_rejects_altered_evidence(pdf_evidence, tmp_path, defect):
    folder = tmp_path / "copy"
    shutil.copytree(pdf_evidence, folder)
    file = {
        "claim": folder / "evidence/pdf.json",
        "page": folder / "evidence/page.json",
        "review": folder / "evidence/vision-review.json",
        "intake": folder / "evidence/project.intake.json",
        "traffic": folder / "http.json",
        "extra-pull": folder / "http.json",
    }[defect]
    data = json.loads(file.read_text(encoding="utf-8"))
    if defect == "claim":
        data["live_model_evidence"] = True
    elif defect == "page":
        data["page"]["page_number"] = 2
    elif defect == "review":
        data["review"]["observations"][0]["text"] = "invented"
    elif defect == "intake":
        data["intake"]["fields"]["project_name"] = "tampered"
    elif defect == "traffic":
        data["requests"] = [request for request in data["requests"] if request[1] != "/api/chat"]
    else:
        pull = next(request for request in data["requests"] if request[1] == "/api/pull")
        data["requests"].insert(2, pull)
    file.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises((RuntimeError, AssistantError)):
        validate_evidence(folder, frozen=False)


def test_source_comparison_checks_complete_page_and_intake(pdf_evidence, tmp_path):
    folder = tmp_path / "copy"
    shutil.copytree(pdf_evidence, folder)
    assert validate_evidence(folder, frozen=False, source_evidence=pdf_evidence)[
        "source_frozen_compared"
    ]
    file = folder / "evidence/project.intake.json"
    data = json.loads(file.read_text(encoding="utf-8"))
    data["intake"]["fields"]["notes"] = "different"
    file.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises((RuntimeError, AssistantError)):
        validate_evidence(folder, frozen=False, source_evidence=pdf_evidence)


def test_selftest_rejects_nonfixture_pdf_before_network(tmp_path):
    # One-page data differs from the ONLY accepted two-page fixture. No actual project data.
    pdf = tmp_path / "other.pdf"
    pdf.write_bytes(sample_pdf(1))
    with OllamaProtocolFixture() as server:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "struct_ai",
                "--pdf-intake-selftest",
                "--pdf-test-pdf",
                str(pdf),
                "--pdf-test-endpoint",
                server.endpoint,
                "--output",
                str(tmp_path / "evidence/result.json"),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            check=False,
        )
        assert result.returncode != 0
        assert server.requests == []
        report = json.loads((tmp_path / "evidence/result.json").read_text(encoding="utf-8"))
        assert (
            report["status"] == "FAIL" and report["kind"] == "SYNTHETIC_PDF_INTAKE_SELFTEST_FAILURE"
        )


def test_pdf_selftest_flags_reject_wrong_mode_or_incomplete_arguments(tmp_path):
    for args in (["--pdf-test-endpoint", "http://127.0.0.1:1234"], ["--pdf-intake-selftest"]):
        result = subprocess.run(
            [sys.executable, "-m", "struct_ai", *args], capture_output=True, timeout=30, check=False
        )
        assert result.returncode != 0


def test_frozen_notice_gate_rejects_missing_and_empty_licences(tmp_path):
    executable = tmp_path / "struct_ai.exe"
    executable.write_bytes(b"test executable, never run")
    with pytest.raises(RuntimeError, match="notice"):
        validate_frozen_notices(executable)
    for name in PDF_NOTICE_FILES:
        file = tmp_path / "_internal" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("nonempty synthetic notice", encoding="utf-8")
    validate_frozen_notices(executable)
    (tmp_path / "_internal" / PDF_NOTICE_FILES[-1]).write_bytes(b"")
    with pytest.raises(RuntimeError, match="empty"):
        validate_frozen_notices(executable)
