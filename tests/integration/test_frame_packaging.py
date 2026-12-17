"""Check experimental frame selftest mode and source/frozen evidence refusal paths."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from struct_ai.app_entry import main
from struct_ai.exceptions import InputOutOfRange
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input
from tests.modal_fixture import modal_input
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


def test_historical_record_comparison_stays_exact_when_catalogue_adds_records():
    root = Path(__file__).resolve().parents[2]
    stored = json.loads(
        (root / "docs/evidence/code-review/record-comparison.json").read_text(encoding="utf-8")
    )
    current = compare_records()
    assert stored["record_count"] == stored["match_count"] == 257
    assert stored["null_count"] == 7
    assert not any(record["professionally_verified"] for record in stored["records"])
    assert current["records"] == stored["records"]
    assert current["record_count"] == current["match_count"] == 257
    assert current["catalogue_record_count"] == len(service.list_code_constants().records) == 296
    assert len(current["additional_catalogue_records"]) == 39
    assert current["data_digest"] == service.list_code_constants().data_digest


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
    surface = service.run_surface_load_takedown(
        {
            "x_bays": 2,
            "y_bays": 2,
            "storeys": 2,
            "bay_x_m": 4.0,
            "bay_y_m": 5.0,
            "span_direction": "X",
            "dead_kn_m2": [6.0, 4.0],
            "imposed_kn_m2": [2.0, 1.0],
            "scope_confirmed": True,
        }
    )
    service.save_surface_load_result(folder / "surface.surface.json", surface)
    service.save_surface_load_report(folder / "surface.txt", surface)
    surface_frame = service.run_surface_frame(
        {
            "grid": frame_input(x_bays=2, y_bays=2, storeys=2),
            "surface_run": surface.model_dump(mode="json"),
            "component": "DEAD",
        }
    )
    service.save_grid_frame_result(folder / "surface-frame.frame.json", surface_frame)
    service.save_grid_frame_report(folder / "surface-frame.txt", surface_frame)
    arithmetic = service.run_seismic_arithmetic(
        {
            "source_reference": "Bentley arithmetic only; synthetic, not applicability",
            "zone_factor_z": 0.36,
            "importance_factor_i": 1.2,
            "response_factor_r": 5,
            "spectrum_x": 2.5,
            "spectrum_y": 2.5,
            "minimum_horizontal_coefficient": 0.024,
            "heights_m": [3, 6, 9],
            "seismic_weights_kn": [100, 100, 100],
            "scope_confirmed": True,
        }
    )
    service.save_seismic_arithmetic_result(folder / "arithmetic.seismic.json", arithmetic)
    service.save_seismic_arithmetic_report(folder / "arithmetic.txt", arithmetic)
    rigid = service.run_rigid_frame(
        {
            "grid": frame_input(storeys=3),
            "arithmetic": arithmetic.model_dump(mode="json"),
            "direction": "X",
            "sign": 1,
            "offset_m": 0.5,
            "beam_inertia_factor": 0.35,
            "column_inertia_factor": 0.7,
            "scope_confirmed": True,
        }
    )
    service.save_grid_frame_result(folder / "rigid.frame.json", rigid)
    service.save_grid_frame_report(folder / "rigid.txt", rigid)
    modal = service.run_modal_frame(modal_input(2))
    service.save_grid_frame_result(folder / "modal.frame.json", modal)
    service.save_grid_frame_report(folder / "modal.txt", modal)
    spectrum = service.run_horizontal_spectrum(
        {
            "source_reference": "Synthetic spectrum fixture; not a project",
            "method": "RESPONSE_SPECTRUM",
            "soil": "II",
            "zone": "V",
            "importance_factor_i": 1.2,
            "response_factor_r": 5,
            "period_x_s": 0.05,
            "period_y_s": 1.0,
            "scope_confirmed": True,
        }
    )
    service.save_horizontal_spectrum_result(folder / "spectrum.spectrum.json", spectrum)
    service.save_horizontal_spectrum_report(folder / "spectrum.txt", spectrum)
    weight = service.run_seismic_weight(
        {
            "source_reference": "IITGN EQ03 arithmetic allocation, not design",
            "levels": [
                {
                    "height_m": height,
                    "area_m2": 300,
                    "allocated_dead_kn": dead,
                    "imposed_kn_m2": live,
                    "fixed_equipment_kn": 0,
                    "partition_kn_m2": 0,
                }
                for height, dead, live in [
                    (4.2, 3600, 4),
                    (7.4, 3600, 4),
                    (10.6, 3600, 4),
                    (13.8, 3000, 1.5),
                ]
            ],
            "scope_confirmed": True,
        }
    )
    service.save_seismic_weight_result(folder / "weight.weight.json", weight)
    service.save_seismic_weight_report(folder / "weight.txt", weight)
    template = service.generate_seismic_combination_template(
        "THREE_100_30_30", ["DL", "LL", "EQX", "EQY", "EQZ"], True
    )
    service.save_seismic_combination_template(folder / "directional.template.json", template)
    service.save_seismic_combination_template_report(folder / "directional.txt", template)
    service.save_grid_frame_result(folder / "case-b.frame.json", pair.result.case_b)
    multi = service.run_multicase_frame(
        {
            "basis_reference": "Synthetic manual pair only; not a code set",
            "sources": [
                {"name": "A", "source": run.model_dump(mode="json")},
                {"name": "B", "source": pair.result.case_b.model_dump(mode="json")},
            ],
            "combinations": [{"name": "MANUAL", "factors": [1.2, -0.5]}],
            "scope_confirmed": True,
        }
    )
    service.save_multicase_frame_result(folder / "multicase.combinations.json", multi)
    service.save_multicase_frame_report(folder / "multicase.txt", multi)
    service.save_multicase_member_report(folder / "multicase-member.txt", multi, 5, 2.0)
    service.save_multicase_translation_report(folder / "multicase-translations.txt", multi)
    draft = service.prepare_multicase_section_action_draft(multi, "MANUAL", 1, 1.5)
    reviewed_fields = service.blank_section_form("column_interaction")
    reviewed_fields.update(draft["fields"])
    (folder / "multicase-reviewed-column.json").write_text(
        json.dumps({"tool_id": "column_interaction", "fields": reviewed_fields}), encoding="utf-8"
    )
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
                "surface_blank_and_scope",
                "surface_hand_checks_and_frame_separation",
                "surface_new_only_edit_reopen_repeat",
                "surface_explicit_grid_copy_only",
                "surface_frame_explicit_attach_and_hand_check",
                "surface_frame_snapshot_not_live",
                "surface_frame_reopen_repeat_cancel_and_clear",
                "seismic_arithmetic_hand_check_and_separation",
                "seismic_arithmetic_stale_reopen_repeat",
                "draft_spectrum_hand_separation_and_reopen",
                "draft_weight_hand_review_copy_and_reopen",
                "draft_directional_template_generated",
                "multicase_manual_direct_compare_and_concurrent_cuts",
                "multicase_translations_direct_compare_and_export",
                "multicase_reviewed_column_copy",
                "multicase_reopen_repeat_and_cancel",
                "rigid_arithmetic_snapshot_and_hand_resultant",
                "rigid_reopen_repeat_and_cancel",
                "modal_mass_and_eigenchecks",
                "modal_reopen_repeat_and_cancel",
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
    assert summary["surface_result_and_report_compared"]
    assert summary["surface_frame_explicitly_applied"]
    assert summary["surface_frame_result_and_report_compared"]
    assert summary["seismic_arithmetic_result_and_report_compared"]
    assert summary["rigid_frame_result_and_report_compared"]
    assert summary["modal_frame_result_and_report_compared"]
    assert summary["draft_spectrum_result_and_report_compared"]
    assert summary["draft_weight_and_template_result_and_report_compared"]
    (folder / "spectrum.txt").write_text("altered", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable spectrum report differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "spectrum.txt").write_text(
        service.horizontal_spectrum_report(spectrum), encoding="utf-8"
    )
    assert summary["multicase_result_and_concurrent_cuts_compared"]
    assert summary["multicase_translations_and_reviewed_column_compared"]
    (folder / "multicase-translations.txt").write_text("altered", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable relative-translation report differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "multicase-translations.txt").write_text(
        service.multicase_translation_report(multi), encoding="utf-8"
    )
    reviewed_fields["geometry.width_x_mm"] = "400"
    (folder / "multicase-reviewed-column.json").write_text(
        json.dumps({"tool_id": "column_interaction", "fields": reviewed_fields}), encoding="utf-8"
    )
    with pytest.raises(RuntimeError, match="Reviewed column form does not match"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    reviewed_fields["geometry.width_x_mm"] = ""
    (folder / "multicase-reviewed-column.json").write_text(
        json.dumps({"tool_id": "column_interaction", "fields": reviewed_fields}), encoding="utf-8"
    )
    (folder / "modal.txt").write_text("altered", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable modal response differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "modal.txt").write_text(service.grid_frame_report(modal), encoding="utf-8")
    (folder / "rigid.txt").write_text("altered", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable rigid-floor response differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "rigid.txt").write_text(service.grid_frame_report(rigid), encoding="utf-8")
    (folder / "arithmetic.txt").write_text("altered", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable arithmetic report differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "arithmetic.txt").write_text(
        service.seismic_arithmetic_report(arithmetic), encoding="utf-8"
    )
    (folder / "multicase-member.txt").write_text("altered", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable concurrent member report differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "multicase-member.txt").write_text(
        service.multicase_member_report(multi, 5, 2.0), encoding="utf-8"
    )
    report["surface_hand_checks_and_frame_separation"] = False
    (folder / "frame.json").write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(RuntimeError, match="Missing experimental frame evidence"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    report["surface_hand_checks_and_frame_separation"] = True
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
    (folder / "lateral.txt").write_text(service.grid_frame_report(lateral), encoding="utf-8")
    (folder / "surface.txt").write_text("altered surface", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable surface result differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "surface.txt").write_text(service.surface_load_report(surface), encoding="utf-8")
    (folder / "surface-frame.txt").write_text("altered frame pattern", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Readable surface-frame result differs"):
        validate_evidence(folder, frozen=False, source_evidence=None)
    (folder / "surface-frame.txt").write_text(
        service.grid_frame_report(surface_frame), encoding="utf-8"
    )
    surface_file = folder / "surface.surface.json"
    altered = json.loads(surface_file.read_text(encoding="utf-8"))
    altered["result"]["levels"][0]["beams"][0]["dead_kn_m"] = 99
    surface_file.write_text(json.dumps(altered), encoding="utf-8")
    with pytest.raises(InputOutOfRange, match="Invalid or altered surface-load result"):
        validate_evidence(folder, frozen=False, source_evidence=None)
