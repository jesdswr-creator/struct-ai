import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.qt_runtime import qt_import_error
from tools.assistant_fixture import OllamaProtocolFixture

QT_IMPORT_ERROR = qt_import_error()
ROOT = Path(__file__).resolve().parents[2]
LOCAL = "http://127.0.0.1:11434"


def invoke(tmp_path, *arguments):
    environment = dict(os.environ)
    environment.update(
        APPDATA=str(tmp_path / "profile"),
        XDG_STATE_HOME=str(tmp_path / "profile"),
        XDG_CONFIG_HOME=str(tmp_path / "profile"),
    )
    return subprocess.run(
        [sys.executable, "-m", "struct_ai", *arguments],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=20,
    )


@pytest.mark.parametrize(
    "arguments,message",
    [
        (["--assistant-test-endpoint", LOCAL], "only for the explicit protocol selftest"),
        (["--assistant-test-endpoint", ""], "only for the explicit protocol selftest"),
        (
            ["--diagnostics", "--assistant-test-endpoint", LOCAL],
            "only for the explicit protocol selftest",
        ),
        (
            ["--selftest", "--assistant-test-endpoint", LOCAL],
            "only for the explicit protocol selftest",
        ),
        (
            ["--desktop-selftest", "--assistant-test-endpoint", LOCAL],
            "only for the explicit protocol selftest",
        ),
        (["--assistant-selftest", "--diagnostics"], "not allowed with argument"),
        (["--assistant-selftest"], "requires --assistant-test-endpoint and a new --output"),
        (
            ["--assistant-selftest", "--assistant-test-endpoint", LOCAL],
            "requires --assistant-test-endpoint and a new --output",
        ),
        (
            ["--assistant-selftest", "--output", "new/evidence.json"],
            "requires --assistant-test-endpoint and a new --output",
        ),
        (
            [
                "--assistant-selftest",
                "--assistant-test-endpoint",
                LOCAL,
                "--output",
                "new/evidence.json",
                "--report",
                "trace.md",
            ],
            "require a section command",
        ),
    ],
    ids=[
        "endpoint-only",
        "empty-endpoint",
        "diagnostics",
        "solver",
        "desktop",
        "conflicting-modes",
        "missing-both",
        "missing-output",
        "missing-endpoint",
        "report",
    ],
)
def test_assistant_cli_guards_refuse_before_ui_network_logs_or_file_writes(
    tmp_path, arguments, message
):
    completed = invoke(tmp_path, *arguments)
    assert completed.returncode == 2, completed.stdout + completed.stderr
    assert message in completed.stderr
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("mode", ["--assistant-selftest", "--desktop-selftest"])
@pytest.mark.parametrize("existing", ["output", "other-evidence"])
def test_ui_selftest_rejection_cannot_replace_preexisting_evidence(tmp_path, mode, existing):
    folder = tmp_path / "evidence"
    folder.mkdir()
    output = folder / "report.json"
    sentinel = output if existing == "output" else folder / "guide.txt"
    sentinel.write_bytes(b"Existing independent evidence: do not change.\n")
    before = sentinel.read_bytes()
    arguments = [mode, "--output", str(output)]
    if mode == "--assistant-selftest":
        arguments += ["--assistant-test-endpoint", LOCAL]
    completed = invoke(tmp_path, *arguments)
    assert completed.returncode == 2
    assert "evidence" in completed.stderr
    assert sentinel.read_bytes() == before
    assert list(folder.iterdir()) == [sentinel]
    assert not (tmp_path / "profile").exists()


@pytest.mark.parametrize("endpoint", ["https://127.0.0.1:11434", "http://192.0.2.1:11434"])
def test_protocol_endpoint_scope_is_validated_before_ui_or_connection(tmp_path, endpoint):
    output = tmp_path / "new" / "report.json"
    completed = invoke(
        tmp_path,
        "--assistant-selftest",
        "--assistant-test-endpoint",
        endpoint,
        "--output",
        str(output),
    )
    assert completed.returncode == 2
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["status"] == "FAIL"
    assert report["kind"] == "LOCAL_ASSISTANT_PROTOCOL_SELFTEST_FAILURE"
    assert report["error"]["type"] == "AssistantError"
    assert report["error"]["value"] == "invalid endpoint"
    assert not (tmp_path / "profile").exists()


@pytest.mark.skipif(
    QT_IMPORT_ERROR is not None,
    reason=f"Native Qt runtime unavailable for the protocol GUI selftest: {QT_IMPORT_ERROR}",
)
def test_protocol_selftest_refuses_nonfixture_metadata_before_any_generation(tmp_path):
    with OllamaProtocolFixture() as fixture:
        fixture.overrides["/api/version"] = (
            200,
            {"Content-Type": "application/json"},
            b'{"version":"0.40.19"}',
        )
        output = tmp_path / "new" / "assistant.json"
        completed = invoke(
            tmp_path,
            "--assistant-selftest",
            "--assistant-test-endpoint",
            fixture.endpoint,
            "--output",
            str(output),
        )
        assert completed.returncode == 2
        report = json.loads(output.read_text(encoding="utf-8"))
        assert report["status"] == "FAIL" and report["live_model_evidence"] is False
        assert "must NOT query a live model" in report["message"]
        assert [path for _, path, _ in fixture.requests] == ["/api/version", "/api/tags"]


def test_runner_comparison_requires_a_real_executable(tmp_path):
    output = tmp_path / "new"
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools/smoke_assistant.py"),
            "--output",
            str(output),
            "--source-evidence",
            str(tmp_path / "source"),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )
    assert completed.returncode == 2
    assert "requires an actual frozen executable" in completed.stderr
    assert not output.exists()
