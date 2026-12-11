"""Actual UI/process smoke against one synthetic PDF and a protocol fixture only."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
import tempfile
from pathlib import Path
from typing import Any

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from struct_ai.gui.app import configure_application
from struct_ai.gui.assistant_smoke import require, wait_for
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service

# This test refuses every other document, including actual project PDFs.
SYNTHETIC_PDF_SHA256 = "e907e535006e808ef36c88ae0bfaa3ff33f66d4fd5c5d5d00ea26acacfce7b8c"
CASES = (
    "offline_blank_start",
    "explicit_fixture_connection",
    "vision_download_declined_by_default",
    "vision_download_confirmed_not_selected",
    "local_pdf_preview",
    "explicit_vision_observations",
    "save_and_reopen_intake",
    "exact_pdf_reattachment",
)


def run_pdf_intake_selftest(output: Path, pdf: Path, endpoint: str) -> int:
    """Exercise real widgets and child processes; no live model or engineering design."""
    if not pdf.is_file():
        raise ValueError("Only the exact synthetic PDF fixture is allowed in this selftest")
    with pdf.open("rb") as source:
        data = source.read(100_001)
    if len(data) > 100_000 or hashlib.sha256(data).hexdigest() != SYNTHETIC_PDF_SHA256:
        raise ValueError("This selftest accepts only the exact bounded synthetic PDF fixture")
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise FileExistsError("PDF intake selftest output must be new")
    app = QApplication([])
    configure_application(app)
    cases: list[str] = []

    def save(name: str, value: Any) -> None:
        with (output.parent / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")

    with tempfile.TemporaryDirectory(prefix="struct-ai-pdf-selftest-") as temporary:
        settings = QSettings(str(Path(temporary) / "settings.ini"), QSettings.Format.IniFormat)
        window = DesignerWindow(settings=settings, theme="light")
        panel, assistant = window.building_intake, window.assistant
        try:
            window.show()
            app.processEvents()
            require(
                window.acknowledgement_dialog is not None, "Scope acknowledgement did not appear"
            )
            window.ack_checkbox.click()
            window.ack_continue.click()
            require(window.acknowledged, "Initial scope acknowledgement failed")
            window.toggle_project_intake()
            require(not window.intake_card.isHidden(), "Optional PDF intake did not expand")
            require(
                panel.tabs.currentIndex() == 0
                and panel.worker is None
                and not any(panel.values().values())
                and window.current_run is None,
                "PDF intake startup was not blank and offline",
            )
            cases.append(CASES[0])
            window.show_assistant_connection()
            assistant.endpoint.setText(endpoint)
            assistant.connect_button.click()
            wait_for(lambda: assistant.worker is not None and not assistant.running)
            require(
                assistant.last_error is None
                and "PROTOCOL-FIXTURE-NOT-A-LIVE-MODEL" in assistant.model_info.text()
                and len(assistant.models) == 1
                and assistant.model.currentData() is None,
                "Only the explicit protocol fixture may be used for this selftest",
            )
            cases.append(CASES[1])

            # Both choices use the actual confirmation dialog. The enclosing fixture records
            # HTTP and checks that only one pull occurred, after the explicit Yes.
            modal_defaults: list[QMessageBox.StandardButton] = []

            def answer_download(answer: QMessageBox.StandardButton) -> None:
                modal = app.activeModalWidget()
                if isinstance(modal, QMessageBox):
                    modal_defaults.append(modal.standardButton(modal.defaultButton()))
                    modal.done(answer)

            previous_worker = assistant.worker
            QTimer.singleShot(0, lambda: answer_download(QMessageBox.StandardButton.No))
            assistant.vision_pull_button.click()
            require(
                modal_defaults == [QMessageBox.StandardButton.No]
                and assistant.worker is previous_worker
                and not assistant.running,
                "Declining the default-No vision download started a worker",
            )
            cases.append(CASES[2])
            QTimer.singleShot(0, lambda: answer_download(QMessageBox.StandardButton.Yes))
            assistant.vision_pull_button.click()
            wait_for(lambda: assistant.worker is not previous_worker and not assistant.running)
            require(
                modal_defaults == [QMessageBox.StandardButton.No, QMessageBox.StandardButton.No]
                and assistant.last_error is None
                and assistant.model.currentData() is None
                and window.current_run is None,
                "Approved fixture download failed or automatically selected/ran a model",
            )
            cases.append(CASES[3])
            assistant.model.setCurrentIndex(1)
            window.assistant_dock.hide()
            panel.tabs.setCurrentIndex(1)
            panel.inspect_path(pdf, 1)
            wait_for(lambda: panel.worker is not None and not panel.running)
            require(
                panel.page is not None
                and panel.page.page.document_sha256 == SYNTHETIC_PDF_SHA256
                and panel.page.page.page_count == 2
                and "C1 400 x 400 mm" in panel.text.toPlainText()
                and not panel.consent.isChecked()
                and not panel.observe_button.isEnabled(),
                "Synthetic PDF preview/text or consent was incorrect",
            )
            save("page.json", panel.page.model_dump(mode="json"))
            cases.append(CASES[4])
            panel.consent.click()
            require(panel.observe_button.isEnabled(), "Explicit local-page consent was not applied")
            panel.observe_button.click()
            wait_for(lambda: not panel.running)
            require(
                panel.review is not None
                and panel.review.review.model_assertions_verified is False
                and panel.review.review.building_design_available is False
                and "UNTRUSTED" in panel.observations.toPlainText()
                and not any(panel.values().values())
                and window.current_run is None,
                "Fixture observations were not displayed safely, or were applied as facts",
            )
            save("vision-request.json", panel.request.model_dump(mode="json"))
            save("vision-review.json", panel.review.model_dump(mode="json"))
            cases.append(CASES[5])
            panel.fields["project_name"].setText("SYNTHETIC PDF SELFTEST")
            panel.fields["location"].setText("SYNTHETIC FIXTURE ONLY")
            panel.show_review()
            require(
                not panel.build_button.isEnabled()
                and "not implemented" in panel.blockers.toPlainText(),
                "Unavailable building generation was not blocked",
            )
            intake_path = output.parent / "project.intake.json"
            require(panel.save_to(intake_path) and not panel.dirty, "Intake save failed")
            panel.fields["project_name"].setText("UNSAVED CHANGE")
            require(panel.open_from(intake_path, confirmed=True), "Intake reopen failed")
            require(
                panel.fields["project_name"].text() == "SYNTHETIC PDF SELFTEST"
                and panel.page is None
                and panel.review is None
                and not panel.build_button.isEnabled(),
                "Reopen silently restored an AI result or lost the saved human facts",
            )
            cases.append(CASES[6])
            panel.tabs.setCurrentIndex(1)
            panel.inspect_path(pdf, 1)
            wait_for(lambda: panel.worker is not None and not panel.running)
            require(
                panel.page is not None
                and panel.page.page.document_sha256 == SYNTHETIC_PDF_SHA256
                and not panel.dirty
                and window.current_run is None,
                "Exact PDF reattachment failed or ran engineering",
            )
            cases.append(CASES[7])
            require(tuple(cases) == CASES, "Incomplete PDF intake selftest")
            save(
                output.name,
                {
                    "kind": "SYNTHETIC_PDF_INTAKE_SELFTEST",
                    "status": "PASS",
                    "frozen": bool(getattr(sys, "frozen", False)),
                    "platform": platform.system(),
                    "qt_platform": app.platformName(),
                    "protocol_fixture_only": True,
                    "live_model_evidence": False,
                    "building_design_available": False,
                    "real_project_pdf_evidence": False,
                    "clean_windows_no_python_accepted": False,
                    "code_data_digest": engine_service.list_code_constants().data_digest,
                    "cases": cases,
                },
            )
            return 0
        finally:
            # Failed assertions must not leave a modal unsaved/active-task prompt hanging CI.
            window.dirty = False
            panel._dirty = False
            if panel.running:
                panel.shutdown()
            if assistant.running:
                assistant.shutdown()
            window.close()
            app.processEvents()
            app.quit()
