"""Run real frame and surface-load UIs in source or frozen form; compare exact evidence."""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from struct_ai.services import engine_service  # noqa: E402
from tools.smoke_frozen import file_sha256, isolated_environment  # noqa: E402


def validate_evidence(
    folder: Path, *, frozen: bool, source_evidence: Path | None
) -> dict[str, Any]:
    report = json.loads((folder / "frame.json").read_text(encoding="utf-8"))
    if report.get("kind") != "EXPERIMENTAL_FRAME_SELFTEST" or report.get("status") != "PASS":
        raise RuntimeError("Frame selftest did not pass")
    if report.get("frozen") is not frozen:
        raise RuntimeError("Frame smoke did not exercise the requested source/frozen mode")
    platform_name = "windows" if os.name == "nt" else "offscreen"
    if report.get("qt_platform") != platform_name:
        raise RuntimeError(f"Frame smoke did not use the {platform_name} Qt platform")
    for field in (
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
    ):
        if report.get(field) is not True:
            raise RuntimeError(f"Missing experimental frame evidence: {field}")
    for field in (
        "building_design_available",
        "verified_code_compliance",
        "clean_machine_accepted",
        "native_dpi_accepted",
    ):
        if report.get(field) is not False:
            raise RuntimeError(f"Unsupported frame smoke claim: {field}")
    result_path = folder / "case.frame.json"
    payload = json.loads(result_path.read_text(encoding="utf-8"))
    run = engine_service.validate_grid_frame_run(payload)
    if (
        run.result.building_design_available
        or run.result.verified_code_compliance
        or run.result.code_usage.constants
        or len(run.result.equilibrium) != 6
        or run.result.analysis_revision != "regular-elastic-grid-v2"
        or len(run.result.member_stations) != len(run.result.members)
    ):
        raise RuntimeError("Invalid scope or equilibrium metadata in experimental result")
    report_path = folder / "case.txt"
    if report_path.read_text(encoding="utf-8") != engine_service.grid_frame_report(run):
        raise RuntimeError("Readable result differs from integrity-checked frame data")
    pair_path = folder / "two-case.frame.json"
    pair = engine_service.validate_grid_frame_run(json.loads(pair_path.read_text(encoding="utf-8")))
    if (
        pair.result.analysis_revision != "regular-elastic-grid-two-case-v1"
        or pair.result.case_a != run
        or pair.result.building_design_available
        or pair.result.verified_code_compliance
        or len(pair.result.member_envelopes) != len(run.result.members)
    ):
        raise RuntimeError("Invalid two-case scope, evidence or member count")
    pair_report_path = folder / "two-case.txt"
    pair_report = pair_report_path.read_text(encoding="utf-8")
    if pair_report != engine_service.grid_frame_report(pair):
        raise RuntimeError("Readable two-case result differs from checked data")
    if "NOT a simultaneous force vector" not in pair_report:
        raise RuntimeError("Two-case non-concurrent force warning is missing")
    combination_path = folder / "combination.frame.json"
    combination = engine_service.validate_grid_frame_run(
        json.loads(combination_path.read_text(encoding="utf-8"))
    )
    if (
        combination.result.analysis_revision != "regular-elastic-grid-manual-combination-v1"
        or combination.result.pair != pair
        or combination.result.building_design_available
        or combination.result.verified_code_compliance
    ):
        raise RuntimeError("Invalid manual combination or source cases")
    combination_report_path = folder / "combination.txt"
    combination_report = combination_report_path.read_text(encoding="utf-8")
    if combination_report != engine_service.grid_frame_report(combination):
        raise RuntimeError("Readable manual combination differs from checked data")
    if "concurrent at that location" not in combination_report:
        raise RuntimeError("Manual combination concurrent-vector explanation is missing")
    lateral_path = folder / "lateral.frame.json"
    lateral = engine_service.validate_grid_frame_run(
        json.loads(lateral_path.read_text(encoding="utf-8"))
    )
    if (
        lateral.result.analysis_revision != "regular-elastic-grid-prescribed-lateral-v1"
        or lateral.result.seismic_code_analysis_available
        or lateral.result.building_design_available
        or lateral.result.verified_code_compliance
    ):
        raise RuntimeError("Invalid prescribed-lateral scope or evidence")
    lateral_report_path = folder / "lateral.txt"
    lateral_report = lateral_report_path.read_text(encoding="utf-8")
    if lateral_report != engine_service.grid_frame_report(lateral):
        raise RuntimeError("Readable prescribed lateral response differs from checked data")
    if (
        "NOT SEISMIC CODE ANALYSIS" not in lateral_report
        or "NOT CODE DRIFT CHECKS" not in lateral_report
    ):
        raise RuntimeError("Prescribed lateral scope warnings are missing")
    surface_path = folder / "surface.surface.json"
    surface = engine_service.validate_surface_load_run(
        json.loads(surface_path.read_text(encoding="utf-8"))
    )
    sr = surface.result
    expected_input = engine_service.validate_surface_load_input(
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
    if (
        sr.inputs != expected_input
        or sr.frame_loads_applied
        or sr.seismic_weight_calculated
        or sr.building_design_available
        or sr.verified_code_compliance
        or [b.dead_kn_m for b in sr.levels[0].beams] != [12, 24, 12, 12, 24, 12]
        or [b.imposed_kn_m for b in sr.levels[0].beams] != [4, 8, 4, 4, 8, 4]
        or (sr.levels[0].dead_total_kn, sr.levels[0].imposed_total_kn) != (480, 160)
        or (sr.levels[1].dead_total_kn, sr.levels[1].imposed_total_kn) != (320, 80)
    ):
        raise RuntimeError("Invalid surface hand fixture or unsupported scope")
    surface_report_path = folder / "surface.txt"
    surface_report = surface_report_path.read_text(encoding="utf-8")
    if surface_report != engine_service.surface_load_report(surface):
        raise RuntimeError("Readable surface result differs from checked data")
    if "NOT APPLIED TO FRAME" not in surface_report or "NOT A SEISMIC WEIGHT" not in surface_report:
        raise RuntimeError("Standalone surface load separation warnings are missing")
    surface_frame_path = folder / "surface-frame.frame.json"
    surface_frame = engine_service.validate_grid_frame_run(
        json.loads(surface_frame_path.read_text(encoding="utf-8"))
    )
    sf, case = surface_frame.result, surface_frame.result.case.result
    if (
        sf.analysis_revision != "regular-elastic-grid-surface-load-v1"
        or not sf.surface_applied_to_frame
        or sf.building_design_available
        or sf.verified_code_compliance
        or sf.seismic_weight_calculated
        or sf.inputs.surface_run != surface
        or sf.inputs.component != "DEAD"
        or case.applied_resultant != (0.0, 0.0, -800.0, -4000.0, 3200.0, 0.0)
        or [load.down_kn_m for load in case.inputs.beam_line_loads]
        != [0, 0, 0, 0, 0, 0, 12, 24, 12, 12, 24, 12, 0, 0, 0, 0, 0, 0, 8, 16, 8, 8, 16, 8]
    ):
        raise RuntimeError("Invalid explicit surface-frame fixture or unsupported scope")
    surface_frame_report_path = folder / "surface-frame.txt"
    surface_frame_report = surface_frame_report_path.read_text(encoding="utf-8")
    if surface_frame_report != engine_service.grid_frame_report(surface_frame):
        raise RuntimeError("Readable surface-frame result differs from checked data")
    if (
        "DEAD ONLY" not in surface_frame_report
        or "EXPLICIT SEGMENT LOADS" not in surface_frame_report
    ):
        raise RuntimeError("Selected surface component or beam mapping warning is missing")
    arithmetic_path = folder / "arithmetic.seismic.json"
    arithmetic = engine_service.validate_seismic_arithmetic_run(
        json.loads(arithmetic_path.read_text(encoding="utf-8"))
    )
    if (
        arithmetic.result.seismic_analysis_available
        or arithmetic.result.applied_to_frame
        or arithmetic.result.building_design_available
        or arithmetic.result.verified_code_compliance
        or not math.isclose(arithmetic.result.x.positive_base_shear_kn, 32.4, abs_tol=1e-10)
        or not math.isclose(arithmetic.result.y.positive_base_shear_kn, 32.4, abs_tol=1e-10)
    ):
        raise RuntimeError("Invalid scalar arithmetic or unsupported scope")
    arithmetic_report_path = folder / "arithmetic.txt"
    if arithmetic_report_path.read_text(
        encoding="utf-8"
    ) != engine_service.seismic_arithmetic_report(arithmetic):
        raise RuntimeError("Readable arithmetic report differs from checked data")
    rigid_path = folder / "rigid.frame.json"
    rigid = engine_service.validate_grid_frame_run(
        json.loads(rigid_path.read_text(encoding="utf-8"))
    )
    rr = rigid.result
    if (
        rr.analysis_revision != "regular-elastic-rigid-diaphragm-arithmetic-v1"
        or rr.inputs.arithmetic != arithmetic
        or rr.inputs.direction != "X"
        or rr.inputs.sign != 1
        or rr.inputs.offset_m != 0.5
        or rr.inputs.beam_inertia_factor != 0.35
        or rr.inputs.column_inertia_factor != 0.7
        or rr.seismic_code_analysis_available
        or rr.building_design_available
        or rr.verified_code_compliance
        or len(rr.floor_motions) != 3
        or not math.isclose(rr.applied_resultant[0], 32.4, abs_tol=1e-9)
        or not math.isclose(rr.applied_resultant[5], -97.2, abs_tol=1e-9)
    ):
        raise RuntimeError("Invalid rigid-floor fixture or unsupported scope")
    rigid_report_path = folder / "rigid.txt"
    rigid_report = rigid_report_path.read_text(encoding="utf-8")
    if rigid_report != engine_service.grid_frame_report(rigid):
        raise RuntimeError("Readable rigid-floor response differs from checked data")
    if (
        "NOT SEISMIC CODE ANALYSIS" not in rigid_report
        or "NOT CODE DRIFT CHECKS" not in rigid_report
    ):
        raise RuntimeError("Rigid-floor scope warnings are missing")
    modal_path = folder / "modal.frame.json"
    modal = engine_service.validate_grid_frame_run(
        json.loads(modal_path.read_text(encoding="utf-8"))
    )
    mr_modal = modal.result
    if (
        mr_modal.analysis_revision != "regular-elastic-rigid-floor-modal-v1"
        or mr_modal.seismic_code_analysis_available
        or mr_modal.response_spectrum_available
        or mr_modal.building_design_available
        or mr_modal.verified_code_compliance
        or len(mr_modal.modes) != 6
        or not math.isclose(mr_modal.total_mass_kn_s2_per_m, 185, abs_tol=1e-10)
        or not math.isclose(mr_modal.cumulative_effective_mass_ratio_x, 1, abs_tol=2e-6)
        or not math.isclose(mr_modal.cumulative_effective_mass_ratio_y, 1, abs_tol=2e-6)
    ):
        raise RuntimeError("Invalid modal fixture or unsupported scope")
    modal_report_path = folder / "modal.txt"
    modal_report = modal_report_path.read_text(encoding="utf-8")
    if modal_report != engine_service.grid_frame_report(modal):
        raise RuntimeError("Readable modal response differs from checked data")
    if (
        "NOT SEISMIC CODE ANALYSIS" not in modal_report
        or "NOT physical displacements" not in modal_report
    ):
        raise RuntimeError("Modal scope warnings are missing")
    spectrum_path = folder / "spectrum.spectrum.json"
    spectrum = engine_service.validate_horizontal_spectrum_run(
        json.loads(spectrum_path.read_text(encoding="utf-8"))
    )
    ss = spectrum.result
    if (
        ss.inputs.source_reference != "Synthetic spectrum fixture; not a project"
        or ss.inputs.method != "RESPONSE_SPECTRUM"
        or ss.inputs.soil != "II"
        or ss.inputs.zone != "V"
        or ss.inputs.importance_factor_i != 1.2
        or ss.inputs.response_factor_r != 5
        or (ss.inputs.period_x_s, ss.inputs.period_y_s) != (0.05, 1.0)
        or not math.isclose(ss.x.sa_over_g, 1.75, abs_tol=1e-12)
        or not math.isclose(ss.y.sa_over_g, 1.36, abs_tol=1e-12)
        or not math.isclose(ss.x.raw_horizontal_coefficient, 0.0756, abs_tol=1e-12)
        or not math.isclose(ss.y.raw_horizontal_coefficient, 0.058752, abs_tol=1e-12)
        or ss.code_usage.warning != "UNVERIFIED CODE CONSTANTS USED: 8"
        or ss.seismic_analysis_available
        or ss.minimum_shear_applied
        or ss.applied_to_frame
        or ss.building_design_available
        or ss.verified_code_compliance
    ):
        raise RuntimeError("Invalid draft spectrum fixture or unsupported scope")
    spectrum_report_path = folder / "spectrum.txt"
    spectrum_report = spectrum_report_path.read_text(encoding="utf-8")
    if spectrum_report != engine_service.horizontal_spectrum_report(spectrum):
        raise RuntimeError("Readable spectrum report differs from checked data")
    if (
        "NO minimum base shear" not in spectrum_report
        or "NOT SEISMIC ANALYSIS" not in spectrum_report
    ):
        raise RuntimeError("Spectrum scope warnings are missing")
    weight_path = folder / "weight.weight.json"
    weight = engine_service.validate_seismic_weight_run(
        json.loads(weight_path.read_text(encoding="utf-8"))
    )
    if (
        [level.seismic_weight_kn for level in weight.result.levels] != [4200, 4200, 4200, 3000]
        or weight.result.total_seismic_weight_kn != 15600
        or weight.result.code_usage.warning != "UNVERIFIED CODE CONSTANTS USED: 3"
        or weight.result.seismic_analysis_available
        or weight.result.applied_to_frame
        or weight.result.verified_code_compliance
    ):
        raise RuntimeError("Invalid draft weight arithmetic or unsupported scope")
    weight_report_path = folder / "weight.txt"
    if weight_report_path.read_text(encoding="utf-8") != engine_service.seismic_weight_report(
        weight
    ):
        raise RuntimeError("Readable weight report differs from checked data")
    template_path = folder / "directional.template.json"
    template = engine_service.validate_seismic_combination_template(
        json.loads(template_path.read_text(encoding="utf-8"))
    )
    if (
        template.result.inputs.mode != "THREE_100_30_30"
        or len(template.result.rows) != 73
        or template.result.code_usage.warning != "UNVERIFIED CODE CONSTANTS USED: 5"
        or template.result.complete_combinations_available
        or template.result.verified_code_compliance
    ):
        raise RuntimeError("Invalid draft directional factors or unsupported scope")
    template_report_path = folder / "directional.txt"
    if template_report_path.read_text(
        encoding="utf-8"
    ) != engine_service.seismic_combination_template_report(template):
        raise RuntimeError("Readable draft template report differs from checked data")
    case_b_path = folder / "case-b.frame.json"
    case_b = engine_service.validate_grid_frame_run(
        json.loads(case_b_path.read_text(encoding="utf-8"))
    )
    if case_b != pair.result.case_b:
        raise RuntimeError("Multi-case source B differs from the separately solved case B")
    multi_path = folder / "multicase.combinations.json"
    multi = engine_service.validate_multicase_frame_run(
        json.loads(multi_path.read_text(encoding="utf-8"))
    )
    mr = multi.result
    if (
        mr.seismic_analysis_available
        or mr.complete_combinations_available
        or mr.member_design_available
        or mr.building_design_available
        or mr.verified_code_compliance
        or tuple(s.name for s in mr.inputs.sources) != ("A", "B")
        or mr.inputs.sources[0].source != run
        or mr.inputs.sources[1].source != case_b
        or len(mr.combinations) != 1
        or mr.inputs.combinations[0].name != "MANUAL"
        or mr.inputs.combinations[0].factors != (1.2, -0.5)
        or any(
            not math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-7)
            for got, expected in zip(
                mr.combinations[0].members, combination.result.combined.result.members, strict=True
            )
            for a, b in zip(got.local_end_actions, expected.local_end_actions, strict=True)
        )
    ):
        raise RuntimeError("Invalid multi-case scope, source or direct-combination comparison")
    multi_report_path = folder / "multicase.txt"
    if multi_report_path.read_text(encoding="utf-8") != engine_service.multicase_frame_report(
        multi
    ):
        raise RuntimeError("Readable multi-case report differs from checked data")
    member_report_path = folder / "multicase-member.txt"
    if member_report_path.read_text(encoding="utf-8") != engine_service.multicase_member_report(
        multi, 5, 2.0
    ):
        raise RuntimeError("Readable concurrent member report differs from checked data")
    translation_report_path = folder / "multicase-translations.txt"
    translation_report = translation_report_path.read_text(encoding="utf-8")
    if translation_report != engine_service.multicase_translation_report(multi):
        raise RuntimeError("Readable relative-translation report differs from checked data")
    if "NOT CODE DRIFT CHECKS" not in translation_report:
        raise RuntimeError("Relative-translation scope warning is missing")
    reviewed_column_path = folder / "multicase-reviewed-column.json"
    reviewed_column = json.loads(reviewed_column_path.read_text(encoding="utf-8"))
    draft = engine_service.prepare_multicase_section_action_draft(multi, "MANUAL", 1, 1.5)
    expected_fields = engine_service.blank_section_form("column_interaction")
    expected_fields.update(draft["fields"])
    if reviewed_column != {"tool_id": "column_interaction", "fields": expected_fields}:
        raise RuntimeError("Reviewed column form does not match the selected cut and blank fields")
    files = {}
    for path in (
        result_path,
        report_path,
        pair_path,
        pair_report_path,
        combination_path,
        combination_report_path,
        lateral_path,
        lateral_report_path,
        surface_path,
        surface_report_path,
        surface_frame_path,
        surface_frame_report_path,
        arithmetic_path,
        arithmetic_report_path,
        rigid_path,
        rigid_report_path,
        modal_path,
        modal_report_path,
        spectrum_path,
        spectrum_report_path,
        weight_path,
        weight_report_path,
        template_path,
        template_report_path,
        case_b_path,
        multi_path,
        multi_report_path,
        member_report_path,
        translation_report_path,
        reviewed_column_path,
    ):
        files[path.name] = file_sha256(path)
        if (
            source_evidence is not None
            and path.read_bytes() != (source_evidence / path.name).read_bytes()
        ):
            raise RuntimeError(f"Source/frozen frame evidence differs: {path.name}")
    return {
        "kind": "EXPERIMENTAL_FRAME_SMOKE",
        "status": "PASS",
        "mode": "FROZEN_EXECUTABLE" if frozen else "SOURCE_PYTHON",
        "qt_platform": report["qt_platform"],
        "exact_source_result_and_report_compared": source_evidence is not None,
        "two_case_result_and_report_compared": source_evidence is not None,
        "manual_combination_result_and_report_compared": source_evidence is not None,
        "prescribed_lateral_result_and_report_compared": source_evidence is not None,
        "surface_result_and_report_compared": source_evidence is not None,
        "surface_not_applied_to_frame": True,
        "surface_frame_explicitly_applied": True,
        "surface_frame_result_and_report_compared": source_evidence is not None,
        "seismic_arithmetic_result_and_report_compared": source_evidence is not None,
        "rigid_frame_result_and_report_compared": source_evidence is not None,
        "modal_frame_result_and_report_compared": source_evidence is not None,
        "draft_spectrum_result_and_report_compared": source_evidence is not None,
        "draft_weight_and_template_result_and_report_compared": source_evidence is not None,
        "multicase_result_and_concurrent_cuts_compared": source_evidence is not None,
        "multicase_translations_and_reviewed_column_compared": source_evidence is not None,
        "explicit_case_count": 2,
        "file_sha256": files,
        "selftest_sha256": file_sha256(folder / "frame.json"),
        "screenshot_sha256": file_sha256(folder / "frame.png"),
        "building_design_available": False,
        "verified_code_compliance": False,
        "clean_windows_no_python_accepted": False,
        "native_windows_dpi_accepted": False,
    }


def run_smoke(
    output: Path, executable: Path | None, source_evidence: Path | None
) -> dict[str, Any]:
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    prefix = (
        [str(executable.resolve(strict=True))]
        if executable
        else [sys.executable, "-m", "struct_ai"]
    )
    environment = isolated_environment(os.environ, windows=os.name == "nt")
    if executable is None and os.name != "nt" and "LD_LIBRARY_PATH" in os.environ:
        environment["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
    with tempfile.TemporaryDirectory(prefix="struct ai frame smoke ") as temporary:
        state = Path(temporary) / "profile"
        environment.update(
            APPDATA=str(state), XDG_STATE_HOME=str(state), XDG_CONFIG_HOME=str(state)
        )
        try:
            completed = subprocess.run(
                [*prefix, "--frame-selftest", "--output", str(output / "frame.json")],
                cwd=temporary,
                env=environment,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=135,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise RuntimeError("Actual frame UI smoke timed out") from error
        finally:
            for app_log in sorted(state.rglob("*.log")):
                shutil.copyfile(app_log, output / ("app-" + app_log.name))
        (output / "console.log").write_text(
            completed.stdout + "\n" + completed.stderr, encoding="utf-8"
        )
        if completed.returncode:
            for log in output.glob("*.log"):
                print(log.read_text(encoding="utf-8", errors="replace")[-12000:])
            raise RuntimeError(f"Actual frame UI smoke exited {completed.returncode}: {output}")
    result = validate_evidence(
        output, frozen=executable is not None, source_evidence=source_evidence
    )
    result["executable_sha256"] = file_sha256(executable) if executable is not None else None
    (output / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--executable", type=Path)
    parser.add_argument("--source-evidence", type=Path)
    args = parser.parse_args()
    if args.source_evidence is not None and args.executable is None:
        parser.error("--source-evidence requires the actual frozen executable")
    result = run_smoke(args.output, args.executable, args.source_evidence)
    print(json.dumps(result, sort_keys=True))
    print("Synthetic mechanics exercise only: NOT building or clean-machine acceptance.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
