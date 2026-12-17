"""Report and new-only artifact boundaries for the draft M5 load combiner."""

from __future__ import annotations

import hashlib
import json

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.services import engine_service
from tests.unit.test_load_combination_forms import _request


def test_report_contains_exact_supplied_responses_factors_actual_records_and_limits():
    run = engine_service.combine_load_effects(
        _request(
            lateral_cases=(
                {
                    "case_id": "wind-x-plus",
                    "action_kind": "WIND",
                    "direction": "X_POSITIVE",
                    "fx_kn": "10",
                    "fy_kn": "0",
                    "fz_kn": "-4",
                    "mx_kn_m": "1.5",
                    "my_kn_m": "0",
                    "mz_kn_m": "0",
                },
            )
        )
    )
    report = engine_service.load_combination_report(run)
    assert "NOT A BUILDING ANALYSIS" in report
    assert "beam-12-midspan" in report
    assert "wind-x-plus: WIND / X_POSITIVE" in report
    assert "1.2 * DEAD" in report
    assert "ACTUALLY CONSUMED SOURCE RECORDS" in report
    assert "UNVERIFIED" in report
    assert "No analysis, load-pattern search" in report


def test_report_rejects_mutated_hash_and_incomplete_or_unknown_object():
    run = engine_service.combine_load_effects(_request())
    payload = run.model_dump(mode="json")
    payload["result_hash"] = "0" * 64
    with pytest.raises(InputOutOfRange, match="invalid or changed"):
        engine_service.load_combination_report(payload)
    with pytest.raises(InputOutOfRange, match="invalid or changed"):
        engine_service.load_combination_report({"result": {}})
    with pytest.raises(InputOutOfRange, match="requires a completed result"):
        engine_service.load_combination_report(object())


def test_json_and_report_exports_are_new_only_and_include_integrity_context(tmp_path):
    run = engine_service.combine_load_effects(_request())
    json_path = tmp_path / "draft.json"
    report_path = tmp_path / "draft.md"
    json_digest = engine_service.save_load_combination_artifact(json_path, "json", run)
    report_digest = engine_service.save_load_combination_artifact(report_path, "report", run)
    assert json_digest == hashlib.sha256(json_path.read_bytes()).hexdigest()
    assert report_digest == hashlib.sha256(report_path.read_bytes()).hexdigest()
    saved = json.loads(json_path.read_text(encoding="utf-8"))
    assert saved["result_hash"] == run.result_hash
    assert "MANDATORY LIMITATIONS" in report_path.read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        engine_service.save_load_combination_artifact(json_path, "json", run)
    assert json.loads(json_path.read_text(encoding="utf-8")) == saved
    with pytest.raises(InputOutOfRange, match="Unsupported load-combination export"):
        engine_service.save_load_combination_artifact(tmp_path / "bad.txt", "pdf", run)
