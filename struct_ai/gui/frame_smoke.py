"""Real UI/process/file smoke for the experimental frame and surface load calculator."""

from __future__ import annotations

import json
import math
import platform
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service

# Synthetic software fixture only. The actual UI starts blank and never prefills it.
_FIXTURE = {
    "x_bays": "1",
    "y_bays": "1",
    "storeys": "1",
    "bay_x_m": "4",
    "bay_y_m": "5",
    "storey_height_m": "3",
    "beam_width_mm": "300",
    "beam_depth_mm": "500",
    "column_x_mm": "400",
    "column_y_mm": "500",
    "elastic_modulus_mpa": "25000",
    "poisson_ratio": "0.2",
    "x_beam_down_kn_m": "10",
    "y_beam_down_kn_m": "20",
    "joint_fx_kn": "5",
    "joint_fy_kn": "-3",
    "joint_fz_kn": "-10",
}
_SURFACE_FIXTURE = {
    "x_bays": "2",
    "y_bays": "2",
    "storeys": "2",
    "bay_x_m": "4",
    "bay_y_m": "5",
    "dead_kn_m2": "6, 4",
    "imposed_kn_m2": "2, 1",
}
_PAIR_FIXTURE = {
    "x_beam_down_kn_m": "-5",
    "y_beam_down_kn_m": "12",
    "joint_fx_kn": "-9",
    "joint_fy_kn": "4",
    "joint_fz_kn": "7",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


class _Exercise(QObject):
    def __init__(self, app: QApplication, settings: QSettings, output: Path) -> None:
        super().__init__()
        self.app, self.output = app, output
        self.window = DesignerWindow(settings=settings, theme="light")
        self.report: dict[str, Any] | None = None
        self.first_run: Any | None = None
        self.pair_run: Any | None = None
        self.combination_run: Any | None = None
        self.lateral_run: Any | None = None
        self.rigid_run: Any | None = None
        self.modal_run: Any | None = None
        self.surface_frame_run: Any | None = None
        self.multicase_run: Any | None = None
        self.deadline = QTimer(self)
        self.deadline.setSingleShot(True)
        self.deadline.timeout.connect(lambda: self.fail(RuntimeError("Frame selftest timed out")))

    def fail(self, error: Exception) -> None:
        self.report = {
            "kind": "EXPERIMENTAL_FRAME_SELFTEST",
            "status": "FAIL",
            "error": str(error),
            "traceback": traceback.format_exc(),
        }
        self.deadline.stop()
        self.app.exit(2)

    def begin(self) -> None:
        try:
            w = self.window
            p, surface = w.grid_frame, w.surface_loads
            _require(
                not w.acknowledged
                and not p.run_button.isEnabled()
                and not surface.run_button.isEnabled(),
                "Initial scope not blocked",
            )
            _require(not any(p.values().values()) and not p.scope.isChecked(), "Frame not blank")
            _require(
                not any(surface.values().values()) and not surface.scope.isChecked(),
                "Surface form not blank or initially confirmed",
            )
            _require(w.acknowledgement_dialog is not None, "First-run review did not open")
            w.ack_checkbox.setChecked(True)
            w.ack_continue.click()
            _require(w.acknowledged, "First-run acknowledgement failed")
            self.exercise_surface()
            w.show_page("Analysis")
            for key, value in _FIXTURE.items():
                p.fields[key].setText(value)
            before = p.values()
            _require(surface.copy_grid(confirmed=True), "Explicit frame-grid copy failed")
            _require(
                surface.current_run is None
                and not surface.scope.isChecked()
                and surface.fields["dead_kn_m2"].text() == "6.0, 4.0"
                and p.values() == before,
                "Frame-grid copy changed loads or retained a stale result",
            )
            p.scope.setChecked(True)
            _require(p.run_button.isEnabled(), "Frame run control not enabled")
            p.run_button.click()
            _require(
                p.running and not w.run_button.isEnabled() and not surface.run_button.isEnabled(),
                "Frame did not isolate tasks",
            )
            p.worker.finished.connect(self.completed_run)
        except Exception as error:
            self.fail(error)

    def exercise_surface(self) -> None:
        """Use actual native controls/files; reference is a hand-worked two-level grid."""
        w, panel = self.window, self.window.surface_loads
        frame_before = w.grid_frame.values()
        w.show_page("Loads & seismic")
        for key, value in _SURFACE_FIXTURE.items():
            panel.fields[key].setText(value)
        panel.direction.setCurrentIndex(panel.direction.findData("X"))
        panel.scope.setChecked(True)
        _require(panel.run_button.isEnabled(), "Surface run control not enabled")
        panel.run_button.click()
        _require(panel.last_error is None and panel.current_run is not None, "Surface run failed")
        run = engine_service.validate_surface_load_run(panel.current_run)
        lower, roof = run.result.levels
        _require(
            lower.area_m2 == 80.0
            and lower.dead_total_kn == 480.0
            and lower.imposed_total_kn == 160.0
            and lower.dead_first_moment_x_kn_m == 1920.0
            and lower.dead_first_moment_y_kn_m == 2400.0
            and roof.dead_total_kn == 320.0
            and roof.imposed_total_kn == 80.0
            and [beam.dead_kn_m for beam in lower.beams] == [12, 24, 12, 12, 24, 12]
            and [beam.imposed_kn_m for beam in lower.beams] == [4, 8, 4, 4, 8, 4],
            "Surface reactions/forces differ from the independent hand fixture",
        )
        _require(
            not run.result.frame_loads_applied
            and not run.result.seismic_weight_calculated
            and not run.result.building_design_available
            and not run.result.verified_code_compliance
            and w.grid_frame.values() == frame_before
            and w.grid_frame.current_run is None
            and "NOT APPLIED TO FRAME" in panel.report_box.toPlainText(),
            "Surface result made an unsupported claim or modified the frame",
        )
        result_path = self.output.parent / "surface.surface.json"
        _require(panel.save_to(result_path), "Surface save failed")
        _require(panel.report_to(self.output.parent / "surface.txt"), "Surface report failed")
        _require(
            not panel.save_to(result_path) and panel.current_run == run,
            "Surface existing file was overwritten or current result destroyed",
        )
        if panel.error_dialog is not None:
            panel.error_dialog.close()
        panel.fields["dead_kn_m2"].setText("7, 4")
        _require(
            panel.current_run is None and not panel.scope.isChecked(),
            "Edited surface input retained old result or confirmation",
        )
        _require(panel.open_from(result_path, confirmed=True), "Surface reopen failed")
        _require(
            panel.current_run is None
            and not panel.scope.isChecked()
            and panel.fields["dead_kn_m2"].text() == "6.0, 4.0",
            "Surface reopen did not restore only unconfirmed inputs",
        )
        panel.run_button.click()
        _require(
            panel.current_run is None and panel.last_error is not None, "Unconfirmed run passed"
        )
        if panel.error_dialog is not None:
            panel.error_dialog.close()
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(panel.last_error is None and panel.current_run == run, "Surface rerun differs")
        _require(w.grid_frame.values() == frame_before, "Surface rerun changed the frame")

    def completed_run(self) -> None:
        try:
            p = self.window.grid_frame
            _require(p.last_error is None and p.current_run is not None, "Frame run failed")
            run = engine_service.validate_grid_frame_run(p.current_run)
            _require(
                not run.result.building_design_available
                and not run.result.verified_code_compliance,
                "Unexpected building/compliance claim",
            )
            _require(
                len(run.result.nodes) == 8 and len(run.result.members) == 8, "Wrong frame topology"
            )
            expected = (20.0, -12.0, -320.0, -764.0, 700.0, -74.0)
            _require(
                all(
                    math.isclose(a, b, abs_tol=1e-8)
                    for a, b in zip(run.result.applied_resultant, expected, strict=True)
                ),
                "Applied resultant/moment differs from hand equilibrium",
            )
            _require(
                all(abs(item.residual) <= item.tolerance for item in run.result.equilibrium),
                "Global equilibrium check failed",
            )
            member = next(item for item in run.result.members if item.kind == "x_beam")
            stations = next(
                item for item in run.result.member_stations if item.member_tag == member.tag
            )
            root = member.local_end_actions[2] / 10.0
            min_moment = next(item for item in stations.component_extrema if item.component == "My")
            expected_moment = (
                -member.local_end_actions[4] - member.local_end_actions[2] * root + 5.0 * root**2
            )
            _require(
                run.result.analysis_revision == "regular-elastic-grid-v2"
                and stations.local_z_load_kn_m == -10.0
                and 0.0 < root < member.length_m
                and math.isclose(min_moment.minimum_x_m, root, abs_tol=1e-10)
                and math.isclose(min_moment.minimum, expected_moment, abs_tol=1e-8)
                and "SINGLE-CASE LOCAL SECTION CUTS" in p.report_box.toPlainText(),
                "Single-case member station check failed",
            )
            self.first_run = run
            _require(p.save_to(self.output.parent / "case.frame.json"), "Result save failed")
            _require(p.report_to(self.output.parent / "case.txt"), "Readable export failed")
            _require(
                not p.save_to(self.output.parent / "case.frame.json") and p.current_run == run,
                "Existing file overwrite did not refuse safely",
            )
            if p.error_dialog is not None:
                p.error_dialog.close()
            _require(
                p.open_from(self.output.parent / "case.frame.json", confirmed=True), "Open failed"
            )
            _require(
                p.current_run is None and not p.scope.isChecked(), "Old result or scope restored"
            )
            p.scope.setChecked(True)
            p.run_button.click()
            _require(p.running, "Repeat run did not start")
            p.worker.finished.connect(self.completed_repeat)
        except Exception as error:
            self.fail(error)

    def completed_repeat(self) -> None:
        try:
            p = self.window.grid_frame
            _require(
                p.last_error is None and p.current_run == self.first_run,
                "Reopened repeat result differs",
            )
            p.case_b_enabled.setChecked(True)
            _require(not p.current_run, "Changing case mode retained the previous result")
            for key, value in _PAIR_FIXTURE.items():
                p.case_b_fields[key].setText(value)
            p.run_button.click()
            _require(p.running, "Two-case run did not start")
            p.worker.finished.connect(self.completed_pair)
        except Exception as error:
            self.fail(error)

    def completed_pair(self) -> None:
        try:
            p = self.window.grid_frame
            _require(p.last_error is None and p.current_run is not None, "Two-case run failed")
            pair = engine_service.validate_grid_frame_run(p.current_run)
            result = pair.result
            _require(
                result.analysis_revision == "regular-elastic-grid-two-case-v1"
                and result.case_a == self.first_run
                and not result.building_design_available
                and not result.verified_code_compliance,
                "Two-case identity or scope differs",
            )
            expected = (-36.0, 16.0, -52.0, -178.0, -4.0, 122.0)
            _require(
                all(
                    math.isclose(a, b, abs_tol=1e-8)
                    for a, b in zip(result.case_b.result.applied_resultant, expected, strict=True)
                ),
                "Case B applied resultant/moment differs from hand equilibrium",
            )
            _require(
                len(result.member_envelopes) == len(result.case_a.result.members)
                and "NOT a simultaneous force vector" in p.report_box.toPlainText(),
                "Two-case comparison or safety notice missing",
            )
            self.pair_run = pair
            _require(p.save_to(self.output.parent / "two-case.frame.json"), "Pair save failed")
            _require(p.report_to(self.output.parent / "two-case.txt"), "Pair report failed")
            _require(
                p.open_from(self.output.parent / "two-case.frame.json", confirmed=True),
                "Pair reopen failed",
            )
            _require(
                p.current_run is None
                and not p.scope.isChecked()
                and p.case_b_enabled.isChecked()
                and float(p.case_b_fields["joint_fx_kn"].text()) == -9.0,
                "Pair reopen did not restore only unconfirmed case inputs",
            )
            p.scope.setChecked(True)
            p.run_button.click()
            _require(p.running, "Reopened two-case run did not start")
            p.worker.finished.connect(self.completed_pair_repeat)
        except Exception as error:
            self.fail(error)

    def completed_pair_repeat(self) -> None:
        try:
            p = self.window.grid_frame
            _require(
                p.last_error is None and p.current_run == self.pair_run,
                "Reopened two-case result differs",
            )
            p.run_button.click()
            _require(p.running, "Two-case cancellation run did not start")
            p.worker.finished.connect(self.completed_pair_cancel)
            p.cancel_button.click()
        except Exception as error:
            self.fail(error)

    def completed_pair_cancel(self) -> None:
        try:
            p = self.window.grid_frame
            _require(
                p.current_run is None and "cancel" in p.status.text().lower(),
                "Two-case cancellation published a result",
            )
            _require(
                not p.combination_enabled.isChecked(), "Combination was not initially disabled"
            )
            _require(not any(p.factor_values().values()), "Combination factors were not blank")
            p.combination_enabled.setChecked(True)
            p.factor_fields["factor_a"].setText("1.2")
            p.factor_fields["factor_b"].setText("-0.5")
            p.run_button.click()
            _require(p.running, "Manual combination run did not start")
            p.worker.finished.connect(self.completed_combination)
        except Exception as error:
            self.fail(error)

    def completed_combination(self) -> None:
        try:
            p = self.window.grid_frame
            _require(p.last_error is None and p.current_run is not None, "Combination run failed")
            combination = engine_service.validate_grid_frame_run(p.current_run)
            result = combination.result
            _require(
                result.analysis_revision == "regular-elastic-grid-manual-combination-v1"
                and result.pair == self.pair_run
                and not result.building_design_available
                and not result.verified_code_compliance,
                "Combination identity or scope differs",
            )
            expected = (42.0, -22.4, -358.0, -827.8, 842.0, -149.8)
            _require(
                all(
                    math.isclose(a, b, abs_tol=1e-8)
                    for a, b in zip(result.combined.result.applied_resultant, expected, strict=True)
                ),
                "Combined loads do not match hand-factored resultants",
            )
            _require(
                "concurrent at that location" in p.report_box.toPlainText()
                and "NOT a concurrent vector" in p.report_box.toPlainText(),
                "Combination concurrent-vector and extrema warnings missing",
            )
            self.combination_run = combination
            _require(
                p.save_to(self.output.parent / "combination.frame.json"), "Combination save failed"
            )
            _require(
                p.report_to(self.output.parent / "combination.txt"), "Combination report failed"
            )
            _require(
                p.open_from(self.output.parent / "combination.frame.json", confirmed=True),
                "Combination reopen failed",
            )
            _require(
                p.current_run is None
                and not p.scope.isChecked()
                and p.case_b_enabled.isChecked()
                and p.combination_enabled.isChecked()
                and p.factor_values() == {"factor_a": "1.2", "factor_b": "-0.5"},
                "Combination reopen did not restore only unconfirmed inputs",
            )
            p.scope.setChecked(True)
            p.run_button.click()
            _require(p.running, "Reopened combination run did not start")
            p.worker.finished.connect(self.completed_combination_repeat)
        except Exception as error:
            self.fail(error)

    def completed_combination_repeat(self) -> None:
        try:
            p = self.window.grid_frame
            _require(
                p.last_error is None and p.current_run == self.combination_run,
                "Reopened combination result differs",
            )
            p.run_button.click()
            _require(p.running, "Combination cancellation run did not start")
            p.worker.finished.connect(self.completed_combination_cancel)
            p.cancel_button.click()
        except Exception as error:
            self.fail(error)

    def completed_combination_cancel(self) -> None:
        try:
            p = self.window.grid_frame
            _require(
                p.current_run is None and "cancel" in p.status.text().lower(),
                "Combination cancellation published a result",
            )
            _require(not p.lateral_enabled.isChecked(), "Lateral experiment was not disabled")
            p.fields["storeys"].setText("3")
            p.lateral_enabled.setChecked(True)
            _require(
                not p.case_b_enabled.isChecked(), "Lateral and two-case modes are not exclusive"
            )
            p.lateral_direction.setCurrentIndex(p.lateral_direction.findData("X"))
            p.lateral_fields["signed_total_force_kn"].setText("140")
            p.lateral_fields["eccentricity_m"].setText("0.5")
            p.lateral_fields["height_exponent"].setText("2")
            p.lateral_fields["storey_weights_kn"].setText("100, 100, 100")
            p.run_button.click()
            _require(p.running, "Prescribed lateral run did not start")
            p.worker.finished.connect(self.completed_lateral)
        except Exception as error:
            self.fail(error)

    def completed_lateral(self) -> None:
        try:
            p = self.window.grid_frame
            _require(p.last_error is None and p.current_run is not None, "Lateral run failed")
            run = engine_service.validate_grid_frame_run(p.current_run)
            r = run.result
            _require(
                r.analysis_revision == "regular-elastic-grid-prescribed-lateral-v1"
                and not r.seismic_code_analysis_available
                and not r.building_design_available
                and not r.verified_code_compliance,
                "Prescribed lateral scope differs",
            )
            _require(
                [floor.lateral_force_kn for floor in r.storey_forces] == [10.0, 40.0, 90.0],
                "Three-storey assumed lateral forces differ from hand calculation",
            )
            expected = (200.0, -36.0, -960.0, -2184.0, 3360.0, -642.0)
            _require(
                all(
                    math.isclose(a, b, abs_tol=1e-8)
                    for a, b in zip(r.case.result.applied_resultant, expected, strict=True)
                ),
                "Lateral applied resultant differs from hand equilibrium",
            )
            _require(
                len(r.storey_translations) == 12
                and max(abs(member.local_end_actions[3]) for member in r.case.result.members) > 1e-6
                and "NOT SEISMIC CODE ANALYSIS" in p.report_box.toPlainText()
                and "NOT CODE DRIFT CHECKS" in p.report_box.toPlainText(),
                "Lateral translations or limitations missing",
            )
            self.lateral_run = run
            _require(p.save_to(self.output.parent / "lateral.frame.json"), "Lateral save failed")
            _require(p.report_to(self.output.parent / "lateral.txt"), "Lateral report failed")
            _require(
                p.open_from(self.output.parent / "lateral.frame.json", confirmed=True),
                "Lateral reopen failed",
            )
            _require(
                p.current_run is None
                and not p.scope.isChecked()
                and p.lateral_enabled.isChecked()
                and p.lateral_values()["direction"] == "X"
                and p.lateral_values()["eccentricity_m"] == "0.5"
                and p.lateral_values()["storey_weights_kn"] == "100.0, 100.0, 100.0",
                "Lateral reopen did not restore only unconfirmed inputs",
            )
            p.scope.setChecked(True)
            p.run_button.click()
            _require(p.running, "Reopened lateral run did not start")
            p.worker.finished.connect(self.completed_lateral_repeat)
        except Exception as error:
            self.fail(error)

    def completed_lateral_repeat(self) -> None:
        try:
            p = self.window.grid_frame
            _require(
                p.last_error is None and p.current_run == self.lateral_run,
                "Reopened lateral result differs",
            )
            p.run_button.click()
            _require(p.running, "Lateral cancellation run did not start")
            p.worker.finished.connect(self.completed_cancel)
            p.cancel_button.click()
        except Exception as error:
            self.fail(error)

    def completed_cancel(self) -> None:
        try:
            w, p, surface = self.window, self.window.grid_frame, self.window.surface_loads
            _require(
                p.current_run is None and "cancel" in p.status.text().lower(),
                "Cancel published a result",
            )
            _require(w.run_button.isEnabled(), "Task coordination did not return to idle")
            # The earlier grid-text copy invalidated the standalone take-down. Reopen and
            # explicitly rerun it before attaching anything to the frame.
            _require(
                surface.open_from(self.output.parent / "surface.surface.json", confirmed=True),
                "Surface inputs could not be reopened for the frame snapshot",
            )
            surface.scope.setChecked(True)
            surface.run_button.click()
            _require(surface.current_run is not None, "Surface snapshot source did not rerun")
            p.lateral_enabled.setChecked(False)
            for key in ("x_bays", "y_bays", "storeys", "bay_x_m", "bay_y_m"):
                p.fields[key].setText(_SURFACE_FIXTURE[key])
            for key in (
                "x_beam_down_kn_m",
                "y_beam_down_kn_m",
                "joint_fx_kn",
                "joint_fy_kn",
                "joint_fz_kn",
            ):
                p.fields[key].setText("0")
            _require(
                p.attached_surface is None and p.attach_surface(), "Explicit attachment failed"
            )
            _require(
                not p.scope.isChecked()
                and p.surface_component.currentData() == ""
                and not p.case_b_enabled.isEnabled()
                and not p.lateral_enabled.isEnabled(),
                "Attachment retained a confirmation or enabled an incompatible mode",
            )
            p.surface_component.setCurrentIndex(p.surface_component.findData("DEAD"))
            p.scope.setChecked(True)
            p.run_button.click()
            _require(p.running, "Surface-frame analysis did not start")
            p.worker.finished.connect(self.completed_surface_frame)
        except Exception as error:
            self.fail(error)

    def completed_surface_frame(self) -> None:
        try:
            p, surface = self.window.grid_frame, self.window.surface_loads
            _require(p.last_error is None and p.current_run is not None, "Surface-frame run failed")
            run = engine_service.validate_grid_frame_run(p.current_run)
            result, case = run.result, run.result.case.result
            _require(
                result.analysis_revision == "regular-elastic-grid-surface-load-v1"
                and result.surface_applied_to_frame
                and not result.building_design_available
                and not result.verified_code_compliance
                and not result.seismic_weight_calculated
                and result.inputs.component == "DEAD",
                "Surface-frame result scope differs",
            )
            _require(
                all(
                    math.isclose(a, b, abs_tol=1e-8)
                    for a, b in zip(
                        case.applied_resultant, (0, 0, -800, -4000, 3200, 0), strict=True
                    )
                ),
                "Surface-frame resultant differs from the hand fixture",
            )
            _require(
                [load.down_kn_m for load in case.inputs.beam_line_loads]
                == [0, 0, 0, 0, 0, 0, 12, 24, 12, 12, 24, 12, 0, 0, 0, 0, 0, 0, 8, 16, 8, 8, 16, 8]
                and all(abs(item.residual) <= item.tolerance for item in case.equilibrium)
                and "DEAD ONLY" in p.report_box.toPlainText(),
                "Per-beam pattern or surface-frame equilibrium differs",
            )
            self.surface_frame_run = run
            _require(
                p.save_to(self.output.parent / "surface-frame.frame.json"),
                "Surface-frame save failed",
            )
            _require(
                p.report_to(self.output.parent / "surface-frame.txt"), "Surface-frame report failed"
            )
            surface.fields["dead_kn_m2"].setText("7, 4")
            _require(
                surface.current_run is None
                and p.current_run == run
                and p.attached_surface == result.inputs.surface_run,
                "A later surface edit changed the attached immutable snapshot",
            )
            _require(
                p.open_from(self.output.parent / "surface-frame.frame.json", confirmed=True),
                "Surface-frame reopen failed",
            )
            _require(
                p.current_run is None
                and not p.scope.isChecked()
                and p.attached_surface == result.inputs.surface_run
                and p.surface_component.currentData() == "DEAD",
                "Reopen did not restore an unconfirmed snapshot and inputs only",
            )
            p.scope.setChecked(True)
            p.run_button.click()
            _require(p.running, "Reopened surface-frame analysis did not start")
            p.worker.finished.connect(self.completed_surface_frame_repeat)
        except Exception as error:
            self.fail(error)

    def completed_surface_frame_repeat(self) -> None:
        try:
            p = self.window.grid_frame
            _require(
                p.last_error is None and p.current_run == self.surface_frame_run,
                "Reopened surface-frame result differs",
            )
            p.run_button.click()
            _require(p.running, "Surface-frame cancellation run did not start")
            p.worker.finished.connect(self.completed_surface_frame_cancel)
            p.cancel_button.click()
        except Exception as error:
            self.fail(error)

    def completed_surface_frame_cancel(self) -> None:
        try:
            w, p = self.window, self.window.grid_frame
            _require(
                p.current_run is None and "cancel" in p.status.text().lower(),
                "Surface-frame cancellation published a result",
            )
            _require(p.clear_surface(confirmed=True), "Explicit snapshot clearing failed")
            _require(
                p.attached_surface is None
                and not p.scope.isChecked()
                and p.case_b_enabled.isEnabled()
                and p.lateral_enabled.isEnabled(),
                "Clearing the snapshot left a result or incompatible controls blocked",
            )
            _require(w.run_button.isEnabled(), "Task coordination did not return to idle")
            self.exercise_seismic_arithmetic()
            self.exercise_horizontal_spectrum()
            self.exercise_weight_and_template()
            self.start_multicase()
        except Exception as error:
            self.fail(error)

    def exercise_seismic_arithmetic(self) -> None:
        """Bentley scalar numbers as arithmetic only; no applicability is asserted."""
        w, panel = self.window, self.window.seismic_arithmetic
        frame_before = w.grid_frame.values()
        _require(not any(panel.values().values()) and not panel.scope.isChecked(), "Not blank")
        w.show_page("Loads & seismic")
        for key, value in {
            "source_reference": "Bentley arithmetic only; synthetic, not applicability",
            "zone_factor_z": "0.36",
            "importance_factor_i": "1.2",
            "response_factor_r": "5",
            "spectrum_x": "2.5",
            "spectrum_y": "2.5",
            "minimum_horizontal_coefficient": "0.024",
            "heights_m": "3, 6, 9",
            "seismic_weights_kn": "100, 100, 100",
        }.items():
            panel.fields[key].setText(value)
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(panel.current_run is not None and panel.last_error is None, "Arithmetic failed")
        run = engine_service.validate_seismic_arithmetic_run(panel.current_run)
        _require(
            math.isclose(run.result.x.positive_base_shear_kn, 32.4, abs_tol=1e-10)
            and math.isclose(run.result.y.positive_base_shear_kn, 32.4, abs_tol=1e-10)
            and not run.result.seismic_analysis_available
            and not run.result.applied_to_frame
            and w.grid_frame.values() == frame_before,
            "Arithmetic or separation from frame differs",
        )
        path = self.output.parent / "arithmetic.seismic.json"
        _require(panel.save_to(path), "Arithmetic save failed")
        _require(panel.report_to(self.output.parent / "arithmetic.txt"), "Arithmetic report failed")
        panel.fields["spectrum_x"].setText("1")
        _require(panel.current_run is None and not panel.scope.isChecked(), "Arithmetic stale")
        _require(panel.open_from(path, confirmed=True), "Arithmetic reopen failed")
        _require(
            panel.current_run is None and not panel.scope.isChecked(), "Arithmetic restored run"
        )
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(panel.current_run == run, "Arithmetic rerun differs")

    def exercise_horizontal_spectrum(self) -> None:
        """Run a synthetic source-anchored ordinate fixture without applying any loads."""
        w, panel = self.window, self.window.seismic_spectrum
        frame_before, arithmetic_before = w.grid_frame.values(), w.seismic_arithmetic.values()
        _require(
            not any(panel.values().values()) and not panel.scope.isChecked(), "Spectrum not blank"
        )
        w.show_page("Loads & seismic")
        for key, value in {
            "source_reference": "Synthetic spectrum fixture; not a project",
            "importance_factor_i": "1.2",
            "response_factor_r": "5",
            "period_x_s": "0.05",
            "period_y_s": "1",
        }.items():
            panel.fields[key].setText(value)
        for key, value in {"method": "RESPONSE_SPECTRUM", "soil": "II", "zone": "V"}.items():
            panel.selectors[key].setCurrentIndex(panel.selectors[key].findData(value))
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(panel.last_error is None and panel.current_run is not None, "Spectrum run failed")
        run = engine_service.validate_horizontal_spectrum_run(panel.current_run)
        result = run.result
        _require(
            math.isclose(result.x.sa_over_g, 1.75, abs_tol=1e-12)
            and math.isclose(result.y.sa_over_g, 1.36, abs_tol=1e-12)
            and math.isclose(result.x.raw_horizontal_coefficient, 0.0756, abs_tol=1e-12)
            and math.isclose(result.y.raw_horizontal_coefficient, 0.058752, abs_tol=1e-12)
            and not result.minimum_shear_applied
            and not result.seismic_analysis_available
            and not result.applied_to_frame
            and w.grid_frame.values() == frame_before
            and w.seismic_arithmetic.values() == arithmetic_before,
            "Spectrum hand fixture or separation differs",
        )
        path = self.output.parent / "spectrum.spectrum.json"
        _require(panel.save_to(path), "Spectrum save failed")
        _require(panel.report_to(self.output.parent / "spectrum.txt"), "Spectrum report failed")
        panel.fields["period_x_s"].setText("0.2")
        _require(panel.current_run is None and not panel.scope.isChecked(), "Spectrum stale")
        _require(panel.open_from(path, confirmed=True), "Spectrum reopen failed")
        _require(panel.current_run is None and not panel.scope.isChecked(), "Spectrum restored run")
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(panel.current_run == run, "Spectrum rerun differs")

    def exercise_weight_and_template(self) -> None:
        """Exercise actual GUI, modal and data files; draft arithmetic only."""
        w, panel = self.window, self.window.seismic_weight
        target = w.seismic_arithmetic
        frame_before = w.grid_frame.values()
        target_before = target.values()
        _require(
            not panel.reference.text()
            and panel.rows() == [[""] * 6]
            and not panel.scope.isChecked(),
            "Weight workspace was not blank",
        )
        panel.reference.setText("IITGN EQ03 arithmetic allocation, not design")
        panel._set_rows(
            [
                ["4.2", "300", "3600", "4", "0", "0"],
                ["7.4", "300", "3600", "4", "0", "0"],
                ["10.6", "300", "3600", "4", "0", "0"],
                ["13.8", "300", "3000", "1.5", "0", "0"],
            ]
        )
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(panel.current_run is not None and panel.last_error is None, "Weight run failed")
        weight = engine_service.validate_seismic_weight_run(panel.current_run)
        _require(
            [level.seismic_weight_kn for level in weight.result.levels] == [4200, 4200, 4200, 3000]
            and weight.result.total_seismic_weight_kn == 15600
            and not weight.result.seismic_analysis_available
            and not weight.result.applied_to_frame
            and "UNVERIFIED CODE CONSTANTS USED: 3" in panel.report_box.toPlainText(),
            "Weight hand arithmetic or scope differs",
        )
        weight_path = self.output.parent / "weight.weight.json"
        _require(panel.save_to(weight_path), "Weight save failed")
        _require(panel.report_to(self.output.parent / "weight.txt"), "Weight report failed")
        QTimer.singleShot(0, lambda: self.answer_weight_review(QMessageBox.StandardButton.Cancel))
        panel.transfer_button.click()
        _require(target.values() == target_before, "Cancelled weight copy changed target")
        QTimer.singleShot(0, lambda: self.answer_weight_review(QMessageBox.StandardButton.Yes))
        panel.transfer_button.click()
        _require(
            target.fields["heights_m"].text() == "4.2, 7.4, 10.6, 13.8"
            and target.fields["seismic_weights_kn"].text() == "4200.0, 4200.0, 4200.0, 3000.0"
            and target.fields["source_reference"].text() == target_before["source_reference"]
            and not target.scope.isChecked()
            and target.current_run is None
            and w.grid_frame.values() == frame_before,
            "Weight copy changed coefficients/frame or retained a stale result",
        )
        panel.levels_table.item(0, 2).setText("3601")
        _require(panel.current_run is None and not panel.scope.isChecked(), "Weight stale")
        _require(panel.open_from(weight_path, confirmed=True), "Weight reopen failed")
        _require(panel.current_run is None and not panel.scope.isChecked(), "Weight restored run")
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(panel.current_run == weight, "Weight rerun differs")

        # The generator creates factor rows, not seismic actions; source semantics are external.
        plan = engine_service.generate_seismic_combination_template(
            "THREE_100_30_30", ["DL", "LL", "EQX", "EQY", "EQZ"], True
        )
        _require(
            len(plan.result.rows) == 73
            and plan.result.code_usage.warning == "UNVERIFIED CODE CONSTANTS USED: 5"
            and not plan.result.complete_combinations_available
            and not plan.result.building_design_available,
            "Directional draft factors or scope differ",
        )
        engine_service.save_seismic_combination_template(
            self.output.parent / "directional.template.json", plan
        )
        engine_service.save_seismic_combination_template_report(
            self.output.parent / "directional.txt", plan
        )

    def answer_weight_review(self, answer: QMessageBox.StandardButton) -> None:
        """Click the actual default-cancel weight-review dialog in the native UI."""
        dialog = self.app.activeModalWidget()
        try:
            _require(isinstance(dialog, QMessageBox), "Expected the weight review dialog")
            _require(
                dialog.windowTitle() == "Review weights before copying?"
                and "NOT a seismic analysis" in dialog.text()
                and dialog.defaultButton() == dialog.button(QMessageBox.StandardButton.Cancel),
                "Weight review did not show scope and default-cancel choice",
            )
            button = dialog.button(answer)
            _require(button is not None, "Weight review response is missing")
            button.click()
        except Exception as error:
            if isinstance(dialog, QMessageBox):
                dialog.reject()
            self.fail(error)

    def start_multicase(self) -> None:
        w, panel = self.window, self.window.multi_frame
        w.show_page("Analysis")
        _require(panel.source_names() == [] and not panel.scope.isChecked(), "Multi-case not blank")
        # Reuse individually solved cases from the earlier manual-pair exercise. These names
        # are deliberately generic: the synthetic sources are not classified as code loads.
        engine_service.save_grid_frame_result(
            self.output.parent / "case-b.frame.json", self.pair_run.result.case_b
        )
        _require(panel.add_source(self.output.parent / "case.frame.json", "A"), "A source failed")
        _require(panel.add_source(self.output.parent / "case-b.frame.json", "B"), "B source failed")
        panel.add_row()
        for column, text in enumerate(("MANUAL", "1.2", "-0.5")):
            panel.factor_table.item(0, column).setText(text)
        panel.basis.setText("Synthetic manual pair only; not a code set")
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(
            panel.running and not w.grid_frame.run_button.isEnabled(), "Multi-case did not start"
        )
        panel.worker.finished.connect(self.completed_multicase)

    def answer_column_review(self, answer: QMessageBox.StandardButton) -> None:
        """Click the actual default-cancel modal in the native UI smoke, not a stub."""
        dialog = self.app.activeModalWidget()
        try:
            _require(isinstance(dialog, QMessageBox), "Expected the column review dialog")
            _require(
                dialog.windowTitle() == "Review experimental cut for a draft section?"
                and "NOT verified as code-complete" in dialog.text()
                and dialog.defaultButton() == dialog.button(QMessageBox.StandardButton.Cancel),
                "Column review did not present its warnings and default-cancel choice",
            )
            button = dialog.button(answer)
            _require(button is not None, "Column review response is missing")
            button.click()
        except Exception as error:
            if isinstance(dialog, QMessageBox):
                dialog.reject()
            self.fail(error)

    def completed_multicase(self) -> None:
        try:
            panel = self.window.multi_frame
            _require(
                panel.current_run is not None and panel.last_error is None, "Multi-case failed"
            )
            run = engine_service.validate_multicase_frame_run(panel.current_run)
            combined = run.result.combinations[0]
            direct = self.combination_run.result.combined.result
            _require(
                not run.result.complete_combinations_available
                and not run.result.seismic_analysis_available
                and not run.result.member_design_available
                and all(
                    math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-7)
                    for a, b in zip(
                        combined.applied_resultant, direct.applied_resultant, strict=True
                    )
                )
                and all(
                    math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-7)
                    for left, right in zip(combined.members, direct.members, strict=True)
                    for a, b in zip(left.local_end_actions, right.local_end_actions, strict=True)
                ),
                "Multi-case differs from the separately solved manual combination",
            )
            relative = engine_service.multicase_relative_translations(run)
            direct_nodes = {node.tag: node for node in direct.nodes}
            _require(
                len(relative.records) == 4
                and all(
                    math.isclose(
                        record.dx_m,
                        direct_nodes[record.upper_node].displacement[0]
                        - direct_nodes[record.lower_node].displacement[0],
                        rel_tol=1e-8,
                        abs_tol=1e-11,
                    )
                    and math.isclose(
                        record.dy_m,
                        direct_nodes[record.upper_node].displacement[1]
                        - direct_nodes[record.lower_node].displacement[1],
                        rel_tol=1e-8,
                        abs_tol=1e-11,
                    )
                    and math.isclose(record.dx_over_height, record.dx_m / 3.0, abs_tol=1e-14)
                    and math.isclose(record.dy_over_height, record.dy_m / 3.0, abs_tol=1e-14)
                    for record in relative.records
                )
                and "NOT CODE DRIFT CHECKS" in panel.translations_box.toPlainText(),
                "Relative joint translations differ from the direct manual-combination solve",
            )
            panel.member_tag.setText("5")
            panel.position.setText("2")
            panel.inspect_button.click()
            _require(
                "All six entries in each line are concurrent" in panel.member_box.toPlainText()
                and "MANUAL" in panel.member_box.toPlainText(),
                "Concurrent cut report missing",
            )
            self.multicase_run = run
            path = self.output.parent / "multicase.combinations.json"
            _require(panel.save_to(path), "Multi-case save failed")
            _require(
                panel.report_to(self.output.parent / "multicase.txt"), "Multi-case report failed"
            )
            _require(
                panel.member_report_to(self.output.parent / "multicase-member.txt"),
                "Cut export failed",
            )
            _require(
                panel.translation_report_to(self.output.parent / "multicase-translations.txt"),
                "Relative translations export failed",
            )
            # Exercise both real modal choices. Nothing except the reviewed actions/label
            # may be copied to the blank section form; the section calculation stays idle.
            panel.member_tag.setText("1")
            panel.position.setText("1.5")
            panel.inspect_button.click()
            panel.section_combination.setCurrentIndex(panel.section_combination.findData("MANUAL"))
            draft = engine_service.prepare_multicase_section_action_draft(run, "MANUAL", 1, 1.5)
            w = self.window
            old_tool, old_fields = w._active_tool, w.form.values()
            QTimer.singleShot(
                0, lambda: self.answer_column_review(QMessageBox.StandardButton.Cancel)
            )
            panel.section_button.click()
            _require(
                w._active_tool == old_tool
                and w.form.values() == old_fields
                and w.current_run is None,
                "Cancelling the actual review dialog changed the section workspace",
            )
            QTimer.singleShot(0, lambda: self.answer_column_review(QMessageBox.StandardButton.Yes))
            panel.section_button.click()
            expected_fields = engine_service.blank_section_form("column_interaction")
            expected_fields.update(draft["fields"])
            _require(
                w._active_tool == "column_interaction"
                and w.form.values() == expected_fields
                and w.current_run is None
                and w.dirty,
                "Reviewed column copy changed other fields or ran a section calculation",
            )
            with (self.output.parent / "multicase-reviewed-column.json").open(
                "x", encoding="utf-8"
            ) as stream:
                json.dump(
                    {"tool_id": w._active_tool, "fields": w.form.values()},
                    stream,
                    indent=2,
                    sort_keys=True,
                )
                stream.write("\n")
            w.show_page("Analysis")
            _require(panel.open_from(path, confirmed=True), "Multi-case reopen failed")
            _require(panel.current_run is None and not panel.scope.isChecked(), "Multi-case stale")
            panel.scope.setChecked(True)
            panel.run_button.click()
            _require(panel.running, "Multi-case repeat did not start")
            panel.worker.finished.connect(self.completed_multicase_repeat)
        except Exception as error:
            self.fail(error)

    def completed_multicase_repeat(self) -> None:
        try:
            panel = self.window.multi_frame
            _require(panel.current_run == self.multicase_run, "Multi-case repeat differs")
            panel.run_button.click()
            _require(panel.running, "Multi-case cancellation did not start")
            panel.worker.finished.connect(self.completed_multicase_cancel)
            panel.cancel_button.click()
        except Exception as error:
            self.fail(error)

    def completed_multicase_cancel(self) -> None:
        try:
            w, panel = self.window, self.window.multi_frame
            _require(
                panel.current_run is None and "cancel" in panel.status.text().lower(),
                "Multi-case cancellation published a result",
            )
            _require(
                w.grid_frame.run_button.isEnabled(), "Task coordination did not return to idle"
            )
            self.start_rigid_case()
        except Exception as error:
            self.fail(error)

    def start_rigid_case(self) -> None:
        """Attach a separately reviewed arithmetic snapshot and launch one isolated case."""
        panel, arithmetic = self.window.grid_frame, self.window.seismic_arithmetic
        _require(
            arithmetic.open_from(self.output.parent / "arithmetic.seismic.json", confirmed=True),
            "Arithmetic could not be reopened after the weight copy",
        )
        arithmetic.scope.setChecked(True)
        arithmetic.run_button.click()
        _require(arithmetic.current_run is not None, "Arithmetic source did not rerun")
        for key, value in _FIXTURE.items():
            panel.fields[key].setText(value)
        panel.fields["storeys"].setText("3")
        for key in (
            "x_beam_down_kn_m",
            "y_beam_down_kn_m",
            "joint_fx_kn",
            "joint_fy_kn",
            "joint_fz_kn",
        ):
            panel.fields[key].setText("0")
        panel.rigid_enabled.setChecked(True)
        _require(panel.attach_arithmetic(), "Rigid frame arithmetic attachment failed")
        panel.rigid_direction.setCurrentIndex(panel.rigid_direction.findData("X"))
        panel.rigid_sign.setCurrentIndex(panel.rigid_sign.findData("1"))
        for key, value in {
            "offset_m": "0.5",
            "beam_inertia_factor": "0.35",
            "column_inertia_factor": "0.7",
        }.items():
            panel.rigid_fields[key].setText(value)
        _require(not panel.scope.isChecked(), "Rigid scenario retained a confirmation")
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(panel.running, "Rigid frame job did not start")
        panel.worker.finished.connect(self.completed_rigid)

    def completed_rigid(self) -> None:
        try:
            panel = self.window.grid_frame
            _require(panel.current_run is not None and panel.last_error is None, "Rigid run failed")
            run = engine_service.validate_grid_frame_run(panel.current_run)
            r = run.result
            _require(
                r.analysis_revision == "regular-elastic-rigid-diaphragm-arithmetic-v1"
                and not r.seismic_code_analysis_available
                and not r.building_design_available
                and not r.verified_code_compliance
                and math.isclose(r.applied_resultant[0], 32.4, abs_tol=1e-9)
                and math.isclose(r.applied_resultant[5], -97.2, abs_tol=1e-9)
                and len(r.floor_motions) == 3
                and max(abs(f.rz_rad) for f in r.floor_motions) > 1e-8
                and "NOT SEISMIC CODE ANALYSIS" in panel.report_box.toPlainText(),
                "Rigid case, hand resultant or scope differs",
            )
            self.rigid_run = run
            path = self.output.parent / "rigid.frame.json"
            _require(panel.save_to(path), "Rigid result save failed")
            _require(panel.report_to(self.output.parent / "rigid.txt"), "Rigid report failed")
            _require(panel.open_from(path, confirmed=True), "Rigid case reopen failed")
            _require(
                panel.current_run is None
                and not panel.scope.isChecked()
                and panel.rigid_enabled.isChecked()
                and panel.attached_arithmetic == r.inputs.arithmetic,
                "Rigid reopen did not restore unconfirmed inputs and the source snapshot",
            )
            panel.scope.setChecked(True)
            panel.run_button.click()
            _require(panel.running, "Rigid rerun did not start")
            panel.worker.finished.connect(self.completed_rigid_repeat)
        except Exception as error:
            self.fail(error)

    def completed_rigid_repeat(self) -> None:
        try:
            panel = self.window.grid_frame
            _require(panel.current_run == self.rigid_run, "Rigid rerun differs")
            panel.run_button.click()
            _require(panel.running, "Rigid cancellation run did not start")
            panel.worker.finished.connect(self.completed_rigid_cancel)
            panel.cancel_button.click()
        except Exception as error:
            self.fail(error)

    def completed_rigid_cancel(self) -> None:
        try:
            panel = self.window.grid_frame
            _require(
                panel.current_run is None and "cancel" in panel.status.text().lower(),
                "Rigid cancellation published a result",
            )
            self.start_modal_case()
        except Exception as error:
            self.fail(error)

    def start_modal_case(self) -> None:
        panel = self.window.grid_frame
        panel.rigid_enabled.setChecked(False)
        panel.fields["storeys"].setText("2")
        panel.modal_enabled.setChecked(True)
        for key, value in {
            "mass_kn_s2_per_m": "80, 105",
            "polar_mass_kn_m_s2": "550, 640",
            "centre_x_m": "2, 2.2",
            "centre_y_m": "2.5, 2.4",
            "beam_inertia_factor": "0.35, 0.45",
            "column_inertia_factor": "0.7, 0.65",
        }.items():
            panel.modal_fields[key].setText(value)
        _require(not panel.scope.isChecked(), "Modal scenario retained a confirmation")
        panel.scope.setChecked(True)
        panel.run_button.click()
        _require(panel.running, "Modal frame job did not start")
        panel.worker.finished.connect(self.completed_modal)

    def completed_modal(self) -> None:
        try:
            panel = self.window.grid_frame
            _require(panel.current_run is not None and panel.last_error is None, "Modal run failed")
            run = engine_service.validate_grid_frame_run(panel.current_run)
            r = run.result
            _require(
                r.analysis_revision == "regular-elastic-rigid-floor-modal-v1"
                and not r.seismic_code_analysis_available
                and not r.response_spectrum_available
                and not r.building_design_available
                and not r.verified_code_compliance
                and len(r.modes) == 6
                and math.isclose(r.total_mass_kn_s2_per_m, 185, abs_tol=1e-10)
                and math.isclose(r.cumulative_effective_mass_ratio_x, 1, abs_tol=2e-6)
                and math.isclose(r.cumulative_effective_mass_ratio_y, 1, abs_tol=2e-6)
                and "NOT SEISMIC CODE ANALYSIS" in panel.report_box.toPlainText(),
                "Modal fixture, mass participation or scope differs",
            )
            self.modal_run = run
            path = self.output.parent / "modal.frame.json"
            _require(panel.save_to(path), "Modal result save failed")
            _require(panel.report_to(self.output.parent / "modal.txt"), "Modal report failed")
            _require(panel.open_from(path, confirmed=True), "Modal case reopen failed")
            _require(
                panel.current_run is None
                and not panel.scope.isChecked()
                and panel.modal_enabled.isChecked()
                and panel.modal_values()
                == engine_service.grid_frame_modal_fields_for_open(r.inputs),
                "Modal reopen did not restore unconfirmed inputs only",
            )
            panel.scope.setChecked(True)
            panel.run_button.click()
            _require(panel.running, "Modal rerun did not start")
            panel.worker.finished.connect(self.completed_modal_repeat)
        except Exception as error:
            self.fail(error)

    def completed_modal_repeat(self) -> None:
        try:
            panel = self.window.grid_frame
            _require(panel.current_run == self.modal_run, "Modal rerun differs")
            panel.run_button.click()
            _require(panel.running, "Modal cancellation run did not start")
            panel.worker.finished.connect(self.completed_modal_cancel)
            panel.cancel_button.click()
        except Exception as error:
            self.fail(error)

    def completed_modal_cancel(self) -> None:
        try:
            w, panel = self.window, self.window.grid_frame
            _require(
                panel.current_run is None and "cancel" in panel.status.text().lower(),
                "Modal cancellation published a result",
            )
            _require(
                w.grab().save(str(self.output.with_suffix(".png"))),
                "Could not capture UI screenshot",
            )
            self.deadline.stop()
            self.report = {
                "kind": "EXPERIMENTAL_FRAME_SELFTEST",
                "status": "PASS",
                "frozen": bool(getattr(sys, "frozen", False)),
                "platform": platform.system(),
                "qt_platform": self.app.platformName(),
                "blank_initial_state": True,
                "first_run_scope_review": True,
                "real_spawned_analysis": True,
                "hand_resultant_checked": True,
                "six_equilibrium_checks": True,
                "single_case_station_checks": True,
                "repeat_run_equality": True,
                "two_case_explicit_analysis": True,
                "two_case_hand_resultant_checked": True,
                "two_case_nonconcurrent_warning": True,
                "two_case_reopen_repeat_and_cancel": True,
                "manual_combination_solved_and_hand_checked": True,
                "manual_combination_reopen_repeat_and_cancel": True,
                "prescribed_lateral_solved_and_hand_checked": True,
                "prescribed_lateral_reopen_repeat_and_cancel": True,
                "surface_blank_and_scope": True,
                "surface_hand_checks_and_frame_separation": True,
                "surface_new_only_edit_reopen_repeat": True,
                "surface_explicit_grid_copy_only": True,
                "surface_frame_explicit_attach_and_hand_check": True,
                "surface_frame_snapshot_not_live": True,
                "surface_frame_reopen_repeat_cancel_and_clear": True,
                "seismic_arithmetic_hand_check_and_separation": True,
                "seismic_arithmetic_stale_reopen_repeat": True,
                "draft_spectrum_hand_separation_and_reopen": True,
                "draft_weight_hand_review_copy_and_reopen": True,
                "draft_directional_template_generated": True,
                "multicase_manual_direct_compare_and_concurrent_cuts": True,
                "multicase_translations_direct_compare_and_export": True,
                "multicase_reviewed_column_copy": True,
                "multicase_reopen_repeat_and_cancel": True,
                "rigid_arithmetic_snapshot_and_hand_resultant": True,
                "rigid_reopen_repeat_and_cancel": True,
                "modal_mass_and_eigenchecks": True,
                "modal_reopen_repeat_and_cancel": True,
                "new_only_export": True,
                "reopen_inputs_only": True,
                "cancellation_exercised": True,
                "building_design_available": False,
                "verified_code_compliance": False,
                "clean_machine_accepted": False,
                "native_dpi_accepted": False,
            }
            self.app.exit(0)
        except Exception as error:
            self.fail(error)


def run_frame_selftest(output: Path) -> int:
    """Synthetic UI/process/file smoke; not structural or clean-machine acceptance."""
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    configure_application(app)
    with tempfile.TemporaryDirectory(prefix="struct-ai-frame-selftest-") as temporary:
        settings = QSettings(str(Path(temporary) / "settings.ini"), QSettings.Format.IniFormat)
        exercise = _Exercise(app, settings, output)
        exercise.window.show()
        exercise.deadline.start(120_000)
        QTimer.singleShot(0, exercise.begin)
        app.exec()
        if exercise.window.grid_frame.worker is not None:
            exercise.window.grid_frame.worker.close()
        if exercise.window.multi_frame.worker is not None:
            exercise.window.multi_frame.worker.close()
        exercise.window.grid_frame._dirty = False  # Harness-only cleanup after explicit checks.
        exercise.window.multi_frame._dirty = False
        exercise.window.seismic_arithmetic._dirty = False
        exercise.window.seismic_spectrum._dirty = False
        exercise.window.seismic_weight._dirty = False
        exercise.window.surface_loads._dirty = False
        exercise.window.dirty = False
        exercise.window.close()
        _require(exercise.report is not None, "Frame smoke ended without terminal evidence")
        engine_service.write_diagnostic_evidence(output, exercise.report)
        return 0 if exercise.report["status"] == "PASS" else 2
