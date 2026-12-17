"""Exercise real desktop forms and spawned services inside source/frozen apps. Units: payload."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import PAGES, DesignerWindow
from struct_ai.services import engine_service


def require(condition: bool, message: str) -> None:
    """Keep smoke verification active even under optimized Python. Units: none."""
    if not condition:
        raise RuntimeError(message)


class _DesktopExercise(QObject):
    """UI automation only: no substituted worker, result, numerical oracle or file service."""

    def __init__(self, app: QApplication, settings: QSettings, output: Path) -> None:
        super().__init__()
        self.app = app
        self.output = output
        self.folder = output.parent / "cases"
        self.folder.mkdir(parents=True, exist_ok=False)
        self.window = DesignerWindow(settings=settings, theme="light")
        self.cases: list[dict[str, Any]] = [
            {"name": sample.id, "tool_id": tool.id, "sample_id": sample.id, "expected": "result"}
            for tool in engine_service.list_section_tools()
            for sample in engine_service.list_section_samples(tool.id)
            if not sample.historical_reference
        ]
        self.cases.extend(
            (
                {
                    "name": "footing_net_allowable",
                    "tool_id": "square_footing",
                    "sample_id": "SAMPLE_square_footing",
                    "expected": "result",
                    "edits": {
                        "soil.bearing_basis": "NET_ALLOWABLE",
                        "soil.allowable_bearing_pressure_kpa": "230",
                    },
                },
                {
                    "name": "footing_site_failure",
                    "tool_id": "square_footing",
                    "sample_id": "SAMPLE_square_footing",
                    "expected": "revise",
                    "edits": {"provision.available_square_width_mm": "2500"},
                },
                {
                    "name": "footing_punching_failure",
                    "tool_id": "square_footing",
                    "sample_id": "SAMPLE_square_footing",
                    "expected": "revise",
                    "edits": {"column.factored_compression_kn": "5000"},
                },
                {
                    "name": "footing_scope_refusal",
                    "tool_id": "square_footing",
                    "sample_id": "SAMPLE_square_footing",
                    "expected": "refusal",
                    "edits": {"axial_only_dry_isolated_scope_confirmed": "false"},
                    "error_type": "ScopeRefusal",
                },
                {
                    "name": "footing_current_code",
                    "tool_id": "square_footing",
                    "sample_id": "SAMPLE_square_footing",
                    "expected": "refusal",
                    "edits": {"source_basis": "CURRENT_AMENDED_CODE"},
                },
                {
                    "name": "footing_cancel",
                    "tool_id": "square_footing",
                    "sample_id": "SAMPLE_square_footing",
                    "expected": "cancel",
                },
                {
                    "name": "transfer_anchor_failure",
                    "tool_id": "footing_transfer",
                    "sample_id": "SAMPLE_footing_transfer",
                    "expected": "revise",
                    "edits": {"bars.straight_embedment_mm": "400"},
                },
                {
                    "name": "transfer_scope_refusal",
                    "tool_id": "footing_transfer",
                    "sample_id": "SAMPLE_footing_transfer",
                    "expected": "refusal",
                    "edits": {"straight_continuous_axial_scope_confirmed": "false"},
                    "error_type": "ScopeRefusal",
                },
                {
                    "name": "footing_reopen",
                    "tool_id": "square_footing",
                    "sample_id": "SAMPLE_square_footing",
                    "expected": "reopen",
                },
                {
                    "name": "eq26_b2001_sizing",
                    "tool_id": "flexure_design",
                    "sample_id": "EQ26_T13_B2001_0250_NEG",
                    "expected": "result",
                },
                {
                    "name": "eq26_hogging_capacity_mismatch",
                    "tool_id": "flexure_assessment",
                    "sample_id": "EQ26_T18_HOGGING",
                    "expected": "revise",
                },
                {
                    "name": "eq26_mixed_a_conservative_failure",
                    "tool_id": "column_interaction",
                    "sample_id": "EQ26_T27_C12_A",
                    "edits": {"method": "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR"},
                    "expected": "revise",
                },
                {
                    "name": "eq26_mixed_b_direct_failure",
                    "tool_id": "column_interaction",
                    "sample_id": "EQ26_T27_C12_B",
                    "edits": {"method": "STRAIN_COMPATIBILITY_WITH_IS456_LOAD_CONTOUR"},
                    "expected": "revise",
                },
                {
                    "name": "failed_shear_checks",
                    "tool_id": "shear_torsion",
                    "sample_id": "SAMPLE_beam_shear",
                    "edits": {"stirrups.spacing_mm": "1000"},
                    "expected": "revise",
                },
                {
                    "name": "shear_scope_slab",
                    "tool_id": "shear_torsion",
                    "sample_id": "SAMPLE_beam_shear",
                    "edits": {"member_role": "SOLID_SLAB_OR_SLAB_STRIP"},
                    "expected": "refusal",
                    "error_type": "ScopeRefusal",
                },
                {
                    "name": "shear_scope_coupling",
                    "tool_id": "shear_torsion",
                    "sample_id": "SAMPLE_beam_shear",
                    "edits": {"member_role": "SHEAR_WALL_COUPLING_BEAM"},
                    "expected": "refusal",
                    "error_type": "ScopeRefusal",
                },
                {
                    "name": "shear_scope_earthquake",
                    "tool_id": "shear_torsion",
                    "sample_id": "SAMPLE_beam_shear",
                    "edits": {"action_scope": "INCLUDES_EARTHQUAKE"},
                    "expected": "refusal",
                    "error_type": "ScopeRefusal",
                },
                {
                    "name": "missing_fire_data",
                    "tool_id": "cover_spacing",
                    "sample_id": "SAMPLE_beam_cover_spacing",
                    "edits": {"request_fire_check": "true"},
                    "expected": "refusal",
                },
                {
                    "name": "column_direct_nonconvex",
                    "tool_id": "column_interaction",
                    "sample_id": "SAMPLE_column_biaxial",
                    "edits": {"method": "STRAIN_COMPATIBILITY_WITH_IS456_LOAD_CONTOUR"},
                    "expected": "revise",
                },
                {
                    "name": "column_slender_refusal",
                    "tool_id": "column_interaction",
                    "sample_id": "SAMPLE_column_biaxial",
                    "edits": {"lengths.effective_length_for_y_bending_mm": "4800"},
                    "expected": "refusal",
                    "error_type": "ScopeRefusal",
                },
                {
                    "name": "ductile_joint_strict_equality",
                    "tool_id": "ductile_joint",
                    "sample_id": "SAMPLE_ductile_joint",
                    "edits": {"x_positive.horizontal_joint_shear_kn": "1125"},
                    "expected": "revise",
                },
                {
                    "name": "ductile_column_single_bar_failure",
                    "tool_id": "ductile_column",
                    "sample_id": "SAMPLE_ductile_column",
                    "edits": {"links.diameter_mm": "10"},
                    "expected": "revise",
                },
                {
                    "name": "ductile_beam_spacing_failure",
                    "tool_id": "ductile_beam",
                    "sample_id": "SAMPLE_ductile_beam",
                    "edits": {"links.end_a_spacing_mm": "200"},
                    "expected": "revise",
                },
                {
                    "name": "beam_confinement_area_failure",
                    "tool_id": "ductile_beam",
                    "sample_id": "SAMPLE_ductile_beam",
                    "edits": {"confinement.effective_link_dimension_mm": "300"},
                    "expected": "revise",
                },
                {
                    "name": "beam_confinement_length_failure",
                    "tool_id": "ductile_beam",
                    "sample_id": "SAMPLE_ductile_beam",
                    "edits": {"geometry.clear_span_mm": "9000"},
                    "expected": "revise",
                },
                {
                    "name": "beam_confinement_missing_h",
                    "tool_id": "ductile_beam",
                    "sample_id": "SAMPLE_ductile_beam",
                    "edits": {"confinement.request_effective_link_h_derivation": "true"},
                    "expected": "refusal",
                },
                {
                    "name": "ductile_current_code",
                    "tool_id": "ductile_beam",
                    "sample_id": "SAMPLE_ductile_beam",
                    "edits": {"source_basis": "CURRENT_AMENDED_CODE"},
                    "expected": "refusal",
                },
                {
                    "name": "ductile_auto_width",
                    "tool_id": "ductile_joint",
                    "sample_id": "SAMPLE_ductile_joint",
                    "edits": {"request_effective_width_derivation": "true"},
                    "expected": "refusal",
                },
                {
                    "name": "ductile_auto_h",
                    "tool_id": "ductile_column",
                    "sample_id": "SAMPLE_ductile_column",
                    "edits": {"geometry.request_effective_link_h_derivation": "true"},
                    "expected": "refusal",
                },
                {
                    "name": "ductile_unconfirmed_capacity",
                    "tool_id": "ductile_beam",
                    "sample_id": "SAMPLE_ductile_beam",
                    "edits": {"actions.capacities_match_supplied_bars_declared": "false"},
                    "expected": "refusal",
                    "error_type": "ScopeRefusal",
                },
                {
                    "name": "ductile_cancel",
                    "tool_id": "ductile_joint",
                    "sample_id": "SAMPLE_ductile_joint",
                    "expected": "cancel",
                },
                {
                    "name": "ductile_reopen",
                    "tool_id": "ductile_column",
                    "sample_id": "SAMPLE_ductile_column",
                    "expected": "reopen",
                },
                {
                    "name": "real_cancel",
                    "tool_id": "flexure_design",
                    "sample_id": "SAMPLE_beam_rectangular",
                    "expected": "cancel",
                },
                {
                    "name": "reopen_and_rerun",
                    "tool_id": "flexure_design",
                    "sample_id": "SAMPLE_beam_rectangular",
                    "expected": "reopen",
                },
            )
        )
        self.index = 0
        self.records: list[dict[str, Any]] = []
        self.report: dict[str, Any] | None = None
        self.reference_report_hash: str | None = None
        self.pad_copy_exercised = False
        self.pdf_intake_toggle_exercised = False
        self.deadline = QTimer(self)
        self.deadline.setSingleShot(True)
        self.deadline.timeout.connect(
            lambda: self.fail(RuntimeError("Desktop smoke exceeded 120 s"))
        )

    def fail(self, error: Exception) -> None:
        """Record failure and leave event loop; cleanup/evidence writing occur outside callbacks."""
        self.deadline.stop()
        self.report = {
            "kind": "SECTION_DESKTOP_SELFTEST",
            "status": "FAIL",
            "frozen": bool(getattr(sys, "frozen", False)),
            "error_type": type(error).__name__,
            "message": str(error),
            "technical_details": traceback.format_exc(),
            "completed_cases": self.records,
        }
        # quit() sends a close request, which correctly opens the unsaved-draft prompt.
        # End only this automation event loop; explicit teardown below closes its test draft.
        self.app.exit(2)

    def begin(self) -> None:
        """Verify the calculation-first workspace, optional PDF card and navigation."""
        try:
            window = self.window
            require(window.page_title.text() == "Calculate", "Startup did not open Calculate")
            require(window.run_button.isEnabled(), "Unexpected global first-run calculation gate")
            require(set(window.form.values().values()) == {""}, "Initial form was not blank")
            require(window.current_run is None, "Unexpected initial result")
            require(window.result_tabs.currentIndex() == 0, "Result overview is not first")
            require(window.intake_card.isHidden(), "Optional PDF intake was not collapsed")
            window.toggle_project_intake()
            require(not window.intake_card.isHidden(), "Optional PDF intake did not open")
            window.toggle_project_intake()
            require(window.intake_card.isHidden(), "Optional PDF intake did not collapse")
            require(
                window.page_title.text() == "Project", "PDF intake changed navigation incorrectly"
            )
            require(window.current_run is None, "Opening PDF intake changed section result")
            self.pdf_intake_toggle_exercised = True
            for page in PAGES:
                window.nav_buttons[page].click()
                require(window.pages.currentWidget() is window.page_widgets[page], "Page mismatch")
                require(window.draft_notice.isVisible(), "Engineer-review notice disappeared")
            window.theme_button.click()
            require(window.theme == "dark", "Dark theme action failed")
            window.theme_button.click()
            require(window.theme == "light", "Light theme action failed")
            window.assistant_button.click()
            require(window.assistant_dock.isVisible(), "Assistant availability notice did not open")
            window.assistant_button.click()
            window.show_page("Outputs")
            window.reference_report_button.click()
            require(window.reference_report_dialog.isVisible(), "EQ26 viewer did not open")
            require(
                "Critical column comparison" in window.reference_report_reading.toPlainText(),
                "Native Markdown reading view did not render the critical discrepancy",
            )
            reference_text = window.reference_report_box.toPlainText()
            require(
                reference_text == engine_service.eq26_reference_report(),
                "EQ26 viewer changed the recorded comparison",
            )
            require(
                "conditional section-model assumption" in reference_text, "Missing scope limits"
            )
            with (self.output.parent / "eq26-reference.md").open(
                "x", encoding="utf-8", newline="\n"
            ) as stream:
                stream.write(reference_text)
            self.reference_report_hash = hashlib.sha256(reference_text.encode("utf-8")).hexdigest()
            require(window.current_run is None, "Viewing a reference manufactured a current run")
            window.reference_report_dialog.close()
            self.start_next()
        except Exception as error:
            self.fail(error)

    def start_next(self) -> None:
        """Load an opt-in packaged SAMPLE with real controls; no values are silently assumed."""
        try:
            if self.index == len(self.cases):
                self.complete()
                return
            case, window = self.cases[self.index], self.window
            # Use visible active-family controls, including consecutive columns.
            window.show_inputs()
            if case["expected"] == "reopen":
                path = self.folder / case["sample_id"] / "workspace.section.json"
                require(window.open_workspace_from(path), "Saved section could not reopen")
                require(window.current_run is None, "Historical run was presented as current")
                require(window.historical_run is not None, "Saved history was lost")
                require(window.checks_model.rowCount() == 0, "Historical checks leaked into table")
                require(not window.export_buttons["report"].isEnabled(), "Stale export enabled")
            else:
                window.tool_combo.setCurrentIndex(window.tool_combo.findData(case["tool_id"]))
                window.show_inputs()
                before_steps = window.form.values()
                for step in range(window.form.step_selector.count()):
                    window.form.step_selector.setCurrentIndex(step)
                window.form.all_inputs.setChecked(True)
                window.form.all_inputs.setChecked(False)
                require(
                    window.form.values() == before_steps, "Navigation changed engineering inputs"
                )
                window.form.step_selector.setCurrentIndex(0)
                require(window.sample_button.isVisible(), "SAMPLE control is not visible")
                window.sample_button.click()
                window.sample_combo.setCurrentIndex(window.sample_combo.findData(case["sample_id"]))
                window.sample_load_button.click()
                require(not window.sample_dialog.isVisible(), "SAMPLE dialog did not complete")
                require(window.current_run is None, "A sample auto-ran")
                if case["sample_id"].startswith("EQ26_"):
                    require(
                        "EQ26" in window.sample_description.toPlainText(),
                        "Historical input lost its interpretation notes",
                    )
                    if case["tool_id"] == "column_interaction":
                        require(
                            window.form.fields["method"].currentData() == "",
                            "A historical reference chose the column method automatically",
                        )
                        window.form.show_field("cage.alternate_bar_diameter_mm")
                        require(
                            window.form.fields["cage.alternate_bar_diameter_mm"].isVisible(),
                            "Mixed diameter control is unavailable",
                        )
                for path, control in window.form.fields.items():
                    if path.endswith("acknowledge_unverified"):
                        require(control.currentData() == "false", "Sample pre-acknowledged data")
                        control.setCurrentIndex(control.findData("true"))
                for path, value in case.get("edits", {}).items():
                    window.form.show_field(path)
                    control = window.form.fields[path]
                    if hasattr(control, "setText"):
                        control.setText(value)
                    else:
                        control.setCurrentIndex(control.findData(value))
            require(
                window.run_button.isVisible(), "Cannot claim a hidden Run control was exercised"
            )
            window.run_button.click()
            require(window.worker is not None and window.worker.running, "Worker did not start")
            window.worker.finished.connect(self.finish_case)
            if case["expected"] == "cancel":
                window.cancel_button.click()
        except Exception as error:
            self.fail(error)

    def finish_case(self) -> None:
        """Check actual UI/worker output, export exact files, and persist the section workspace."""
        try:
            case, window = self.cases[self.index], self.window
            destination = self.folder / case["name"]
            destination.mkdir()
            record = {
                "name": case["name"],
                "tool_id": case["tool_id"],
                "expected": case["expected"],
            }
            require(not window.worker.running, "Finished signal preceded process cleanup")
            require(window.run_button.isEnabled(), "Run did not re-enable")
            if case["expected"] == "refusal":
                require(window.current_run is None, "Refused column/data request produced a result")
                error = window.error_dialog.error
                require(
                    error["type"] == case.get("error_type", "MissingCodeValue"),
                    "Wrong typed refusal",
                )
                require(window.checks_model.rowCount() == 0, "Refusal retained stale checks")
                engine_service.write_diagnostic_evidence(destination / "error.json", error)
                record["error_type"] = error["type"]
                window.error_dialog.close()
            elif case["expected"] == "cancel":
                require(window.current_run is None, "Cancelled worker published a result")
                require(window.state_chip.text() == "CANCELLED", "Cancel action did not finish")
                require(window.checks_model.rowCount() == 0, "Cancellation retained stale checks")
                require(not window.export_buttons["result"].isEnabled(), "Cancelled export enabled")
                record["cancelled_without_result"] = True
            else:
                run = window.current_run
                require(run is not None, "The actual worker did not publish a section result")
                # Expected service result is NOT injected into the window; compare complete objects.
                expected = engine_service.run_section_form(case["tool_id"], window.form.values())
                require(run == expected, "Desktop and direct service results differ")
                require(window.result_tabs.currentIndex() == 0, "Result overview is not first")
                overview = window.result_summary.toPlainText()
                check_count = len(run.result.checks)
                passed_count = sum(check.ok for check in run.result.checks)
                require(
                    f"Returned checks: {passed_count} PASS · "
                    f"{check_count - passed_count} FAIL" in overview,
                    "Result overview did not use the actual service check results",
                )
                require(
                    "not a complete building design" in overview.lower(),
                    "Result overview lost its component-only scope notice",
                )
                require(
                    window.checks_model.checks == run.result.checks, "CheckResult table mismatch"
                )
                if run.result.kind in (
                    "DRAFT_BEAM_COMPONENT_CHECKS",
                    "DRAFT_COLUMN_INTERACTION",
                    "DRAFT_DUCTILE_COMPONENT_CHECKS",
                    "DRAFT_SQUARE_FOOTING_CHECKS",
                    "DRAFT_COLUMN_FOOTING_TRANSFER",
                ):
                    returned = tuple(
                        (q.name, q.value, q.units, q.basis) for q in run.result.quantities
                    )
                    require(window.quantities_model.rows == returned, "Returned quantity mismatch")
                    if not returned:
                        require(
                            window.result_tabs.currentIndex() == 0,
                            "Service result overview is not first",
                        )
                        require(
                            "NO CHECKS RETURNED" not in window.result_summary.toPlainText(),
                            "Checks vanished",
                        )
                else:
                    require(window.quantities_model.rowCount() == 9, "Flexure quantities missing")
                require(
                    window.report_box.toPlainText() == engine_service.section_report(run),
                    "Desktop trace differs from the service report",
                )
                require(
                    json.loads(window.result_json.toPlainText()) == run.model_dump(mode="json"),
                    "Displayed result JSON differs from the service",
                )
                require(
                    window.notice.text() == run.result.code_usage.warning, "Missing use warning"
                )
                if case["tool_id"] == "column_interaction":
                    window.result_tabs.setCurrentIndex(window.curve_tab)
                    plot = window.interaction_plot
                    for i, curve in enumerate(run.result.curves):
                        plot.axis.setCurrentIndex(i)
                        plot.source.setCurrentIndex(plot.source.findData("raw"))
                        require(plot.model.points == curve.coordinates, "Raw curve was changed")
                        plot.source.setCurrentIndex(plot.source.findData("conservative"))
                        require(
                            plot.model.points == curve.conservative_coordinates,
                            "Conservative curve does not match returned coordinates",
                        )
                    require("NONCONVEXITY" in plot.note.text(), "Raw diagnostic is hidden")
                if run.result.kind == "DRAFT_SQUARE_FOOTING_CHECKS":
                    require(window.result_summary.isVisible(), "Footing summary is hidden")
                    require(
                        run.result.summary in window.result_summary.toPlainText(),
                        "UI omitted the service-returned footing summary",
                    )
                    require(
                        len(window.form.values()) == 21, "Footing form lost essential input schema"
                    )
                    require(window.form.step_selector.count() == 4, "Footing step flow changed")
                    require(
                        (run.result.layout is None) == (case["expected"] == "revise"),
                        "Failed pad publishes a layout",
                    )
                if run.result.kind == "DRAFT_COLUMN_FOOTING_TRANSFER":
                    require(window.result_summary.isVisible(), "Transfer summary is hidden")
                    require(
                        run.result.summary in window.result_summary.toPlainText(),
                        "UI omitted the service-returned transfer summary",
                    )
                    require(len(window.form.values()) == 18, "Transfer form field count changed")
                    require(window.form.step_selector.count() == 4, "Transfer step flow changed")
                    require(
                        not run.result.complete_connection_design_available
                        and not run.result.complete_foundation_design_available,
                        "Transfer result overclaims complete design",
                    )
                if run.result.kind == "DRAFT_DUCTILE_COMPONENT_CHECKS":
                    require(
                        not window.result_tabs.isTabVisible(window.curve_tab),
                        "Ductile subchecks claimed a P-M curve",
                    )
                    require(
                        "EXTERNAL" in window.status_line.text(), "External prerequisites hidden"
                    )
                    for row, check in enumerate(run.result.checks):
                        literal = "< (strict)" if check.comparison == "LT" else "≤ (inclusive)"
                        require(
                            window.checks_model.data(window.checks_model.index(row, 6)) == literal,
                            "Displayed comparator differs from returned check",
                        )
                    if case["name"] == "ductile_joint_strict_equality":
                        equal = next(
                            c for c in run.result.checks if c.name == "x_positive joint shear"
                        )
                        require(
                            equal.ratio == 1 and not equal.ok and equal.comparison == "LT",
                            "Equality was rounded into a passing shear result",
                        )
                failed = case["expected"] == "revise"
                require((run.result.status == "REVISE_SECTION") == failed, "Wrong result status")
                if failed:
                    window.show_page("Checks")
                    window.failed_only.click()
                    require(
                        window.all_checks_table.model().rowCount()
                        == sum(not check.ok for check in run.result.checks),
                        "Failed-only filter differs from the returned CheckResult objects",
                    )
                    window.failed_only.click()
                for kind, name in (
                    ("input", "input.json"),
                    ("result", "result.json"),
                    ("report", "trace.md"),
                ):
                    require(window.export_to(destination / name, kind), f"Failed {kind} export")
                record.update(result_hash=run.result_hash, status=run.result.status)
            require(
                window.save_workspace_to(destination / "workspace.section.json"),
                "Actual section workspace save failed",
            )
            require(not window.dirty, "Successful save did not clear dirty state")
            if case["name"] == "SAMPLE_square_footing":
                pad = window.current_run
                window.tool_combo.setCurrentIndex(window.tool_combo.findData("footing_transfer"))
                require(
                    window.copy_pad_button.isVisible() and window.copy_pad_button.isEnabled(),
                    "Explicit pad-to-transfer copy control is not available",
                )

                def confirm_copy() -> None:
                    dialog = QApplication.activeModalWidget()
                    if isinstance(dialog, QMessageBox):
                        dialog.button(QMessageBox.StandardButton.Yes).click()

                QTimer.singleShot(0, confirm_copy)
                window.copy_pad_button.click()
                copied = window.form.values()
                require(
                    copied == engine_service.transfer_draft_from_footing(pad)
                    and window.current_run is None
                    and not copied["acknowledge_unverified"]
                    and not copied["straight_continuous_axial_scope_confirmed"],
                    "Pad copy ran, acknowledged or changed facts",
                )
                with (self.output.parent / "pad-transfer-copy.json").open(
                    "x", encoding="utf-8", newline="\n"
                ) as stream:
                    json.dump(
                        {"source_result_hash": pad.result_hash, "fields": copied},
                        stream,
                        indent=2,
                        ensure_ascii=False,
                    )
                    stream.write("\n")
                self.pad_copy_exercised = True
                window.dirty = False  # Harness-only transition after the explicit copy.
            self.records.append(record)
            self.index += 1
            QTimer.singleShot(0, self.start_next)
        except Exception as error:
            self.fail(error)

    def complete(self) -> None:
        """Capture real returned data, then verify edits invalidate it before ending the smoke."""
        window = self.window
        window.show_page("Calculate")
        self.app.processEvents()
        screenshot = self.output.with_suffix(".png")
        require(window.grab().save(str(screenshot)), "Desktop screenshot could not be saved")
        control = window.form.fields["calculation_label"]
        control.setText(control.text() + " · edited after run")
        require(window.current_run is None, "Editing retained a stale current result")
        require(window.checks_model.rowCount() == 0, "Editing retained stale table rows")
        require(window.report_box.toPlainText() == "", "Editing retained a stale report")
        require(not window.export_buttons["result"].isEnabled(), "Editing retained result export")
        self.deadline.stop()
        self.report = {
            "kind": "SECTION_DESKTOP_SELFTEST",
            "status": "PASS",
            "frozen": bool(getattr(sys, "frozen", False)),
            "platform": platform.system(),
            "python_version": platform.python_version(),
            "qt_platform": self.app.platformName(),
            "case_count": len(self.records),
            "cases": self.records,
            "pages": list(PAGES),
            "themes_exercised": ["light", "dark"],
            "initial_empty_and_calculate_first_exercised": True,
            "pdf_intake_toggle_exercised": self.pdf_intake_toggle_exercised,
            "edit_invalidation_exercised": True,
            "source_service_equality_checked": True,
            "eq26_reference_report_exercised": True,
            "eq26_reference_chooser_exercised": True,
            "eq26_reference_report_sha256": self.reference_report_hash,
            "mixed_cage_cases_exercised": True,
            "ductile_component_cases_exercised": True,
            "strict_comparator_equality_failure_exercised": True,
            "guided_inputs_exercised": True,
            "service_returned_result_overview_and_scope_exercised": True,
            "pad_to_transfer_copy_exercised": self.pad_copy_exercised,
            "complete_foundation_design_available": False,
            "complete_ductile_design_available": False,
            "building_design_available": False,
            "verified_code_compliance": False,
            "ollama_integration_available": True,
            "assistant_protocol_exercised": False,
            "live_model_evidence": False,
            "native_windows_dpi_accepted": False,
            "clean_windows_no_python_accepted": False,
            "note": "Real native widgets/processes/files; not a clean-machine or full-design gate",
        }
        self.app.exit(0)


def run_desktop_selftest(output: Path) -> int:
    """Run fourteen synthetic/four EQ26 samples plus failures/file flows, without mocks."""
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    configure_application(app)
    with tempfile.TemporaryDirectory(prefix="struct-ai-desktop-selftest-") as temporary:
        settings = QSettings(str(Path(temporary) / "settings.ini"), QSettings.Format.IniFormat)
        exercise = _DesktopExercise(app, settings, output)
        exercise.window.show()
        exercise.deadline.start(120_000)
        QTimer.singleShot(0, exercise.begin)
        app.exec()
        # Cleanup outside Qt callbacks so exceptions cannot be swallowed by the event loop.
        if exercise.window.worker is not None:
            exercise.window.worker.close()
        exercise.window.dirty = False
        exercise.window.close()
        require(exercise.report is not None, "Desktop smoke ended without terminal evidence")
        engine_service.write_diagnostic_evidence(output, exercise.report)
        return 0 if exercise.report["status"] == "PASS" else 2
