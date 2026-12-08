"""Check experimental frame selftest mode and source/frozen evidence refusal paths."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from struct_ai.app_entry import main
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input
from tools.compare_source_records import compare_records
from tools.smoke_grid_frame import validate_evidence


def test_selftest_mode_requires_new_output_and_directory(tmp_path):
    with pytest.raises(SystemExit) as missing:
        main(["--frame-selftest"])
    assert missing.value.code == 2
    existing = tmp_path / "existing.json"
    existing.write_text("kept", encoding="utf-8")
    with pytest.raises(SystemExit) as present:
        main(["--frame-selftest", "--output", str(existing)])
    assert present.value.code == 2
    assert existing.read_text(encoding="utf-8") == "kept"
    with pytest.raises(SystemExit) as nonempty:
        main(["--frame-selftest", "--output", str(tmp_path / "new.json")])
    assert nonempty.value.code == 2


def test_checked_in_record_comparison_is_exactly_reproducible():
    root = Path(__file__).resolve().parents[2]
    stored = json.loads(
        (root / "docs/evidence/code-review/record-comparison.json").read_text(encoding="utf-8")
    )
    assert stored == compare_records()
    assert stored["record_count"] == stored["match_count"] == 257
    assert stored["null_count"] == 7
    assert not any(record["professionally_verified"] for record in stored["records"])


def test_packaging_evidence_checks_refuse_forgery_and_compare_source(tmp_path):
    folder = tmp_path / "source"
    folder.mkdir()
    run = service.run_grid_frame(frame_input(joint_fz_kn=-10))
    service.save_grid_frame_result(folder / "case.frame.json", run)
    service.save_grid_frame_report(folder / "case.txt", run)
    pair = service.run_grid_frame_pair(
        {
            "case_a": frame_input(joint_fz_kn=-10),
            "case_b": {
                "x_beam_down_kn_m": -5,
                "y_beam_down_kn_m": 12,
                "joint_fx_kn": -9,
                "joint_fy_kn": 4,
                "joint_fz_kn": 7,
            },
        }
    )
    service.save_grid_frame_result(folder / "two-case.frame.json", pair)
    service.save_grid_frame_report(folder / "two-case.txt", pair)
    combination = service.run_grid_frame_combination(
        {"pair": pair.result.inputs.model_dump(), "factor_a": 1.2, "factor_b": -0.5}
    )
    service.save_grid_frame_result(folder / "combination.frame.json", combination)
    service.save_grid_frame_report(folder / "combination.txt", combination)
    lateral = service.run_prescribed_lateral(
        {
            "grid": frame_input(joint_fz_kn=-10),
            "direction": "X",
            "signed_total_force_kn": 20,
            "eccentricity_m": 0.5,
            "height_exponent": 2,
            "storey_weights_kn": [100],
        }
    )
    service.save_grid_frame_result(folder / "lateral.frame.json", lateral)
    service.save_grid_frame_report(folder / "lateral.txt", lateral)
    (folder / "frame.png").write_bytes(b"synthetic image placeholder for validator test")
    report = {
        "kind": "EXPERIMENTAL_FRAME_SELFTEST",
        "status": "PASS",
        "frozen": False,
        "qt_platform": "windows" if os.name == "nt" else "offscreen",
        **{
            key: True
            for key in (
                "blank_initial_state",
                "first_run_scope_review",
                "real_spawned_analysis",
                "hand_resultant_checked",
                "six_equilibrium_checks",
                "single_case_station_checks",
                "repeat_run_equality",
                "two_case_explicit_analysis",
                "two_case_hand_resultant_checked",
                "two_case_nonconcurrent_warning",
                "two_case_reopen_repeat_and_cancel",
                "manual_combination_solved_and_hand_checked",
                "manual_combination_reopen_repeat_and_cancel",
                "prescribed_lateral_solved_and_hand_checked",
                "prescribed_lateral_reopen_repeat_and_cancel",
                "new_only_export",
                "reopen_inputs_only",
                "cancellation_exercised",
            )
        },
        **{
            key: False
            for key in (
                "building_design_available",
                "verified_code_compliance",
                "clean_machine_accepted",
                "native_dpi_accepted",
            )
        },
    }
    (folder / "frame.json").write_text(json.dumps(report), encoding="utf-8")
    summary = validate_evidence(folder, frozen=False, source_evidence=folder)
    assert summary["status"] == "PASS" and summary["exact_source_result_and_report_compared"]
    report["verified_code_compliance"] = True
    (folder / "frame.json").write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(RuntimeError, match="Unsupported"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    report["verified_code_compliance"] = False
    (folder / "frame.json").write_text(json.dumps(report), encoding="utf-8")
    (folder / "case.txt").write_text("altered", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable result differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "case.txt").write_text(service.grid_frame_report(run), encoding="utf-8")
    (folder / "two-case.txt").write_text("altered pair", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable two-case result differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "two-case.txt").write_text(service.grid_frame_report(pair), encoding="utf-8")
    (folder / "combination.txt").write_text("altered combination", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable manual combination differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "combination.txt").write_text(
        service.grid_frame_report(combination), encoding="utf-8"
    )
    (folder / "lateral.txt").write_text("altered lateral", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable prescribed lateral response differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
