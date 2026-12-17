"""Command failure artifacts preserve explicit assistant-test evidence limits."""

from __future__ import annotations

import json

from struct_ai.app_entry import main
from struct_ai.services import engine_service


def test_assistant_selftest_failure_never_claims_live_model_evidence(monkeypatch, tmp_path):
    output_dir = tmp_path / "new-evidence"
    output_dir.mkdir()

    def fail_before_ui(*_args, **_kwargs):
        raise ValueError("synthetic pre-UI failure")

    monkeypatch.setattr(engine_service, "make_assistant_request", fail_before_ui)
    output = output_dir / "assistant.json"
    result = main(
        [
            "--assistant-selftest",
            "--assistant-test-endpoint",
            "http://127.0.0.1:12345",
            "--output",
            str(output),
        ]
    )
    assert result == 2
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["status"] == "FAIL"
    assert report["kind"] == "LOCAL_ASSISTANT_PROTOCOL_SELFTEST_FAILURE"
    assert report["protocol_fixture_only"] is True
    assert report["live_model_evidence"] is False
    assert report["building_design_available"] is False
    assert "must NOT query a live model" in report["message"]
