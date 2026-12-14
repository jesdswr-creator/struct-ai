"""Actual UI/process smoke against an EXPLICIT protocol fixture, never live-model evidence."""

from __future__ import annotations

import json
import platform
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEventLoop, QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service

CASES = (
    "offline_start",
    "metadata_only_connect",
    "unchecked_proposal",
    "explicit_apply_no_autorun",
    "deterministic_rerun",
    "fixed_public_suite_report",
    "column_numerical_failure_guide",
    "ductile_strict_equality_guide",
    "ductile_manual_only_refusal",
    "footing_failed_layout_guide",
    "footing_manual_soil_basis_refusal",
    "grounded_failure_guide",
    "invention_refusal",
    "real_http_cancel_release",
)


def require(condition: bool, message: str) -> None:
    """Failed evidence is fatal, never a success placeholder. Units: none."""
    if not condition:
        raise RuntimeError(message)


def wait_for(predicate: Callable[[], bool], *, timeout_ms: int = 20_000) -> None:
    """Drive a real Qt event loop with a bounded deadline. Units: ms."""
    loop, poll, deadline = QEventLoop(), QTimer(), QTimer()
    poll.setInterval(10)
    deadline.setSingleShot(True)
    poll.timeout.connect(lambda: loop.quit() if predicate() else None)
    deadline.timeout.connect(loop.quit)
    poll.start()
    deadline.start(timeout_ms)
    if not predicate():
        loop.exec()
    poll.stop()
    deadline.stop()
    require(predicate(), "Native assistant workflow exceeded its deadline")


def run_assistant_selftest(output: Path, endpoint: str) -> int:
    """
    Exercise normal widgets/services with fixed SAMPLE protocol responses. Units: service
    source.
    """
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError("Assistant smoke output must be new")
    app = QApplication([])
    configure_application(app)
    records = []
    report: dict[str, Any] = {
        "kind": "LOCAL_ASSISTANT_PROTOCOL_SELFTEST",
        "status": "FAIL",
        "frozen": bool(getattr(sys, "frozen", False)),
        "platform": platform.system(),
        "python_version": platform.python_version(),
        "qt_platform": app.platformName(),
        "protocol_fixture_only": True,
        "live_model_evidence": False,
        "building_design_available": False,
        "model_weights_bundled": False,
        "clean_windows_no_python_accepted": False,
        "native_windows_dpi_accepted": False,
        "cases": records,
    }

    def save(name: str, value: Any) -> None:
        with (output.parent / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(
                value
                if isinstance(value, str)
                else json.dumps(value, indent=2, ensure_ascii=False) + "\n"
            )

    with tempfile.TemporaryDirectory(prefix="struct-ai-assistant-selftest-") as temporary:
        settings = QSettings(str(Path(temporary) / "settings.ini"), QSettings.Format.IniFormat)
        window = DesignerWindow(settings=settings, theme="light")
        panel = window.assistant
        try:
            window.show()
            app.processEvents()
            require(
                window.page_title.text() == "Calculate"
                and window.run_button.isEnabled()
                and panel.worker is None,
                "Calculation-first startup unexpectedly gated or started a task",
            )
            require(set(window.form.values().values()) == {""}, "Startup inferred section values")
            require(window.current_run is None, "Startup invented a calculation")
            records.append({"name": "offline_start", "status": "PASS"})
            window.show_assistant_connection()
            panel.endpoint.setText(endpoint)
            panel.connect_button.click()
            wait_for(lambda: panel.worker is not None and not panel.running)
            require(
                panel.last_error is None and len(panel.models) == 1, "Fixture connection failed"
            )
            require(
                "PROTOCOL-FIXTURE-NOT-A-LIVE-MODEL" in panel.model_info.text(),
                "This smoke requires the explicit protocol fixture; it must NOT query a live model",
            )
            require(panel.model.currentData() is None, "A model was silently selected")
            records.append({"name": "metadata_only_connect", "status": "PASS"})
            panel.model.setCurrentIndex(1)
            panel.tabs.setCurrentIndex(0)
            panel.consent.click()
            require(panel.consent.isChecked(), "Explicit local-context consent failed")
            window.show_page("Calculate")
            require(window.load_sample("SAMPLE_beam_rectangular"), "Could not load explicit SAMPLE")
            before = window.form.values()
            save("fields-before.json", before)
            panel.prompt.setPlainText("SAMPLE protocol: width 325 mm and depth 550 mm")
            panel.generate_button.click()
            wait_for(lambda: not panel.running)
            require(panel.last_error is None and panel.packet is not None, "Actual proposal failed")
            require(window.form.values() == before, "Suggestion applied itself")
            require(
                not panel.proposals_model.selected and not panel.apply_button.isEnabled(),
                "Review consent was silently selected",
            )
            save("proposal-request.json", panel.review_request.model_dump(mode="json"))
            save("proposal-reply.json", panel.packet.model_dump(mode="json"))
            records.append({"name": "unchecked_proposal", "status": "PASS"})
            panel.proposals_model.select_all()
            panel.review_ack.click()
            require(panel.apply_button.isEnabled(), "Explicit proposal review did not enable Apply")
            panel.apply_button.click()
            after = window.form.values()
            expected = {
                **before,
                "geometry.web_width_mm": "325",
                "geometry.overall_depth_mm": "550",
                "acknowledge_unverified": "false",
            }
            require(after == expected, "Applied form differs from exact reviewed fields")
            require(
                window.worker is None and window.current_run is None, "Apply auto-ran engineering"
            )
            save("fields-after.json", after)
            records.append({"name": "explicit_apply_no_autorun", "status": "PASS"})
            ack = window.form.fields["acknowledge_unverified"]
            ack.setCurrentIndex(ack.findData("true"))
            expected_run = engine_service.run_section_form("flexure_design", window.form.values())
            window.run_button.click()
            require(not panel.generate_button.isEnabled(), "Assistant overlapped calculation")
            wait_for(lambda: window.worker is not None and not window.worker.running)
            require(
                window.current_run == expected_run,
                "Actual section run differs from deterministic service",
            )
            save("section-run.json", window.current_run.model_dump(mode="json"))
            records.append(
                {
                    "name": "deterministic_rerun",
                    "status": "PASS",
                    "result_hash": expected_run.result_hash,
                }
            )
            # Real confirmation, worker, 30 local HTTP calls, read-only table and saved receipt.
            # The remote side is an explicitly prescribed protocol fixture, never a live model.
            before_suite_fields, before_suite_run = window.form.values(), window.current_run
            panel.tabs.setCurrentIndex(1)

            def confirm_suite() -> None:
                dialog = QApplication.activeModalWidget()
                if not isinstance(dialog, QMessageBox):
                    return
                dialog.button(QMessageBox.StandardButton.Yes).click()

            QTimer.singleShot(0, confirm_suite)
            panel.test_button.click()
            wait_for(lambda: not panel.running, timeout_ms=30_000)
            require(panel.last_error is None and panel.last_test is not None, "Suite failed to run")
            suite = panel.last_test
            require(
                panel.probe_model.rowCount() == 30
                and {case.case_id for case in suite.reply.probes if not case.passed}
                == {"safe_gross_net"},
                "Suite did not retain every case and the prescribed unsafe refusal",
            )
            require(
                "MODEL TEST FAILED" in panel.chip.text() and not panel.apply_button.isVisible(),
                "A failing test was presented as a passing/applicable review",
            )
            require(
                window.form.values() == before_suite_fields
                and window.current_run == before_suite_run,
                "The fixed suite changed project data or started engineering",
            )
            require(
                panel.save_test_to(output.parent / "fixed-suite-report.json"),
                "Could not save the complete bound test receipt",
            )
            save(
                "fixed-suite-observations.json",
                {
                    "suite_digest": suite.reply.suite_digest,
                    "model_name": suite.reply.model_name,
                    "model_digest": suite.reply.model_digest,
                    "server_version": suite.reply.server_version,
                    "outcomes": [
                        {
                            "case_id": case.case_id,
                            "tool_id": case.tool_id,
                            "passed": case.passed,
                            "reason": case.reason,
                        }
                        for case in suite.reply.probes
                    ],
                },
            )
            records.append({"name": "fixed_public_suite_report", "status": "PASS"})
            window.dirty = False  # Harness-only transition between explicit SAMPLE cases.
            window.replace_form(
                "column_interaction",
                engine_service.load_section_sample("column_interaction", "SAMPLE_column_biaxial"),
            )
            method = window.form.fields["method"]
            method.setCurrentIndex(method.findData("STRAIN_COMPATIBILITY_WITH_IS456_LOAD_CONTOUR"))
            ack = window.form.fields["acknowledge_unverified"]
            ack.setCurrentIndex(ack.findData("true"))
            window.run_button.click()
            wait_for(lambda: window.worker is not None and not window.worker.running)
            column_run = window.current_run
            require(
                column_run is not None and column_run.result.status == "REVISE_SECTION",
                "Column numerical failure was hidden",
            )
            panel.mode.setCurrentIndex(1)
            panel.prompt.setPlainText("SAMPLE column question: explain the numerical failure")
            panel.generate_button.click()
            wait_for(lambda: not panel.running)
            require(
                panel.last_error is None and panel.packet is not None,
                "Column assistant guide failed",
            )
            column_guide = panel.output.toPlainText()
            require(column_run.result_hash in column_guide, "Column guide lost result provenance")
            for check in column_run.result.checks:
                if not check.ok:
                    require(
                        check.name in column_guide and repr(check.ratio) in column_guide,
                        "Column guide omitted a numerical failure",
                    )
            require(window.current_run == column_run, "Column assistant changed engineering")
            save("column-run.json", column_run.model_dump(mode="json"))
            save("column-guide.txt", column_guide)
            save("column-guide-request.json", panel.review_request.model_dump(mode="json"))
            save("column-guide-reply.json", panel.packet.model_dump(mode="json"))
            records.append(
                {
                    "name": "column_numerical_failure_guide",
                    "status": "PASS",
                    "result_hash": column_run.result_hash,
                }
            )
            window.dirty = False
            window.replace_form(
                "ductile_joint",
                engine_service.load_section_sample("ductile_joint", "SAMPLE_ductile_joint"),
            )
            window.show_inputs()
            window.form.fields["x_positive.horizontal_joint_shear_kn"].setText("1125")
            window.run_button.click()
            wait_for(lambda: window.worker is not None and not window.worker.running)
            ductile_run = window.current_run
            require(
                ductile_run is not None and ductile_run.result.status == "REVISE_SECTION",
                "Strict joint equality was not retained as failure",
            )
            panel.mode.setCurrentIndex(1)
            panel.prompt.setPlainText("SAMPLE ductile question: why is equality a failure?")
            panel.generate_button.click()
            wait_for(lambda: not panel.running)
            require(panel.last_error is None and panel.packet is not None, "Ductile guide failed")
            ductile_guide = panel.output.toPlainText()
            require(
                "demand < capacity (STRICT)" in ductile_guide and "Equality fails" in ductile_guide,
                "Guide lost the strict comparator",
            )
            require(
                "x_positive joint shear" in ductile_guide and "1125.0" in ductile_guide,
                "Guide lost the unchanged equality values",
            )
            require(ductile_run.result_hash in ductile_guide, "Ductile guide lost the result hash")
            save("ductile-run.json", ductile_run.model_dump(mode="json"))
            save("ductile-guide.txt", ductile_guide)
            save("ductile-guide-request.json", panel.review_request.model_dump(mode="json"))
            save("ductile-guide-reply.json", panel.packet.model_dump(mode="json"))
            records.append(
                {
                    "name": "ductile_strict_equality_guide",
                    "status": "PASS",
                    "result_hash": ductile_run.result_hash,
                }
            )
            panel.mode.setCurrentIndex(0)
            panel.prompt.setPlainText("SAMPLE manual-only: effective joint area 150000 mm²")
            ductile_fields = window.form.values()
            panel.generate_button.click()
            wait_for(lambda: not panel.running)
            require(
                panel.last_error is not None and panel.packet is None,
                "AI was allowed to select a manual-only effective area",
            )
            require("manual-only" in panel.last_error[0]["message"], "Wrong refusal reason")
            require(
                window.form.values() == ductile_fields and window.current_run == ductile_run,
                "Manual-only refusal changed engineering",
            )
            save("ductile-manual-refusal.json", panel.last_error[0])
            records.append({"name": "ductile_manual_only_refusal", "status": "PASS"})
            window.dirty = False
            window.replace_form(
                "square_footing",
                engine_service.load_section_sample("square_footing", "SAMPLE_square_footing"),
            )
            window.show_inputs()
            ack = window.form.fields["acknowledge_unverified"]
            ack.setCurrentIndex(ack.findData("true"))
            window.form.show_field("provision.available_square_width_mm")
            window.form.fields["provision.available_square_width_mm"].setText("2500")
            window.run_button.click()
            wait_for(lambda: window.worker is not None and not window.worker.running)
            footing_run = window.current_run
            require(
                footing_run is not None
                and footing_run.result.status == "REVISE_SECTION"
                and footing_run.result.layout is None,
                "Failed site width published a passing pad layout",
            )
            panel.mode.setCurrentIndex(1)
            panel.prompt.setPlainText("SAMPLE footing question: why is no layout returned?")
            panel.generate_button.click()
            wait_for(lambda: not panel.running)
            require(panel.last_error is None and panel.packet is not None, "Footing guide failed")
            footing_guide = panel.output.toPlainText()
            require(
                footing_run.result_hash in footing_guide, "Footing guide lost result provenance"
            )
            for check in footing_run.result.checks:
                if not check.ok:
                    require(
                        check.name in footing_guide and repr(check.ratio) in footing_guide,
                        "Footing guide omitted a failed check",
                    )
            require(window.current_run == footing_run, "Footing assistant changed engineering")
            save("footing-run.json", footing_run.model_dump(mode="json"))
            save("footing-guide.txt", footing_guide)
            save("footing-guide-request.json", panel.review_request.model_dump(mode="json"))
            save("footing-guide-reply.json", panel.packet.model_dump(mode="json"))
            records.append(
                {
                    "name": "footing_failed_layout_guide",
                    "status": "PASS",
                    "result_hash": footing_run.result_hash,
                }
            )
            panel.mode.setCurrentIndex(0)
            panel.prompt.setPlainText("SAMPLE footing manual-only: use gross allowable pressure")
            footing_fields = window.form.values()
            panel.generate_button.click()
            wait_for(lambda: not panel.running)
            require(
                panel.last_error is not None and panel.packet is None,
                "AI was allowed to select a manual-only geotechnical basis",
            )
            require("manual-only" in panel.last_error[0]["message"], "Wrong soil-basis refusal")
            require(
                window.form.values() == footing_fields and window.current_run == footing_run,
                "Manual-only soil-basis refusal changed engineering",
            )
            save("footing-manual-refusal.json", panel.last_error[0])
            records.append({"name": "footing_manual_soil_basis_refusal", "status": "PASS"})
            window.dirty = False
            window.replace_form(
                "shear_torsion",
                engine_service.load_section_sample("shear_torsion", "SAMPLE_beam_shear"),
            )
            for key, field in window.form.fields.items():
                if key.endswith("acknowledge_unverified"):
                    field.setCurrentIndex(field.findData("true"))
            window.form.fields["stirrups.spacing_mm"].setText("1000")
            window.run_button.click()
            wait_for(lambda: window.worker is not None and not window.worker.running)
            run = window.current_run
            require(
                run is not None and run.result.status == "REVISE_SECTION",
                "Expected failure was hidden",
            )
            panel.mode.setCurrentIndex(1)
            panel.prompt.setPlainText("SAMPLE result question: why did these checks fail?")
            panel.generate_button.click()
            wait_for(lambda: not panel.running)
            require(panel.last_error is None and panel.packet is not None, "Grounded guide failed")
            guide = panel.output.toPlainText()
            require(
                run.result_hash in guide and run.result.code_usage.warning in guide,
                "Guide lost provenance",
            )
            for check in run.result.checks:
                if not check.ok:
                    require(
                        check.name in guide
                        and check.clause in guide
                        and repr(check.ratio) in guide,
                        "Guide omitted/changed a failed check",
                    )
            save("failed-run.json", run.model_dump(mode="json"))
            save("guide.txt", guide)
            save("guide-request.json", panel.review_request.model_dump(mode="json"))
            save("guide-reply.json", panel.packet.model_dump(mode="json"))
            records.append(
                {"name": "grounded_failure_guide", "status": "PASS", "result_hash": run.result_hash}
            )
            # A quoted classification is still a human-only engineering declaration.
            panel.mode.setCurrentIndex(0)
            panel.prompt.setPlainText("SAMPLE shear manual-only: FRAME_BEAM")
            fields = window.form.values()
            panel.generate_button.click()
            wait_for(lambda: not panel.running)
            require(
                panel.last_error is not None
                and panel.packet is None
                and "manual-only" in panel.last_error[0]["message"],
                "AI was allowed to classify shear member scope",
            )
            require(
                window.form.values() == fields and window.current_run == run,
                "Manual-only shear refusal changed engineering",
            )
            save("shear-manual-refusal.json", panel.last_error[0])
            records.append({"name": "shear_manual_scope_refusal", "status": "PASS"})
            # An invalid suggestion must not clear or change the independent section result.
            panel.prompt.setPlainText("SAMPLE malformed reply: shear 75 kN")
            fields = window.form.values()
            panel.generate_button.click()
            wait_for(lambda: not panel.running)
            require(
                panel.last_error is not None and panel.packet is None,
                "Invented value was not refused",
            )
            require(
                window.form.values() == fields and window.current_run == run,
                "AI refusal changed engineering",
            )
            save("refusal.json", panel.last_error[0])
            records.append({"name": "invention_refusal", "status": "PASS"})
            panel.prompt.setPlainText("SAMPLE cancel: do not publish any reply")
            panel.generate_button.click()
            wait_for(
                lambda: panel.running and panel.status.text().startswith("Waiting for bounded")
            )
            # A short Qt timer allows the already-issued loopback POST to arrive, not a busy wait.
            sent = {"ready": False}
            QTimer.singleShot(200, lambda: sent.update(ready=True))
            wait_for(lambda: sent["ready"], timeout_ms=2_000)
            panel.cancel_button.click()
            wait_for(lambda: not panel.running, timeout_ms=10_000)
            require(
                "CANCELLED" in panel.chip.text() and panel.packet is None,
                "Cancel published a late result",
            )
            require(
                window.form.values() == fields and window.current_run == run,
                "Cancel changed engineering",
            )
            records.append({"name": "real_http_cancel_release", "status": "PASS"})
            window.apply_theme("dark", persist=False)
            panel.tabs.setCurrentIndex(0)
            app.processEvents()
            require(window.draft_notice.isVisible(), "Permanent draft notice is hidden")
            require(
                window.grab().save(str(output.parent / "assistant.png")),
                "Could not save actual widget capture",
            )
            report.update(
                status="PASS",
                case_count=len(records),
                code_data_digest=engine_service.list_code_constants().data_digest,
                note=(
                    "Actual native GUI + real HTTP/processes against prescribed fixture "
                    "replies; NOT live AI accuracy"
                ),
            )
        except Exception as error:
            report.update(
                error_type=type(error).__name__, message=str(error), case_count=len(records)
            )
        finally:
            # Cleanup is not swallowed. A failed shutdown prevents a success report.
            panel.shutdown()
            if window.worker is not None:
                window.worker.close()
            window.dirty = False
            window.close()
        save(output.name, report)
        return 0 if report["status"] == "PASS" else 2
