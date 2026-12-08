"""PDF-first intake: local preview, consented observations, human facts and blocked review."""

from __future__ import annotations

import base64
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from struct_ai.exceptions import EngineeringError
from struct_ai.gui.widgets.error_dialog import ErrorDialog
from struct_ai.gui.widgets.primitives import label
from struct_ai.gui.workers.pdf_intake_worker import PDFIntakeWorker
from struct_ai.services import engine_service


def _button(text: str, callback: Callable[[], Any]) -> QPushButton:
    result = QPushButton(text)
    result.setAccessibleName(text)
    result.clicked.connect(lambda _checked=False: callback())
    return result


def _box(name: str, height: int = 110) -> QPlainTextEdit:
    result = QPlainTextEdit()
    result.setReadOnly(True)
    result.setAccessibleName(name)
    result.setMinimumHeight(height)
    return result


class PagePreview(QScrollArea):
    """Fit by default; 100% deliberately offers scrollbars for the rendered image."""

    def __init__(self) -> None:
        super().__init__()
        self.setAccessibleName("Rendered PDF page preview")
        self.setMinimumHeight(260)
        self.setMinimumWidth(0)
        self.image = QLabel("No PDF page loaded.")
        self.image.setAccessibleName("Selected rendered PDF page")
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setMinimumSize(0, 0)
        self.image.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setWidget(self.image)
        self.setWidgetResizable(True)
        self.original: QPixmap | None = None
        self.fit = True

    def set_page(self, jpeg_base64: str) -> None:
        pixmap = QPixmap()
        if not pixmap.loadFromData(base64.b64decode(jpeg_base64, validate=True), "JPEG"):
            raise ValueError("Could not display the verified rendered JPEG")
        self.original = pixmap
        self.refresh()

    def clear_page(self) -> None:
        self.original = None
        self.image.clear()
        self.image.setText("No PDF page loaded.")
        self.setWidgetResizable(True)

    def set_fit(self, fit: bool) -> None:
        self.fit = fit
        self.refresh()

    def refresh(self) -> None:
        if self.original is None:
            return
        if self.fit:
            self.setWidgetResizable(True)
            target = self.viewport().size()
            self.image.setPixmap(
                self.original.scaled(
                    max(1, target.width() - 4),
                    max(1, target.height() - 4),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            self.setWidgetResizable(False)
            self.image.setPixmap(self.original)
            self.image.resize(self.original.size())

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        if self.fit:
            self.refresh()


class BuildingIntake(QWidget):
    """Independent intake draft. No text or AI observation ever enters a section form."""

    busy_changed = Signal(bool)

    def __init__(
        self,
        show_connection: Callable[[], None],
        selected_model: Callable[[], tuple[str, Any | None]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.show_connection = show_connection
        self.selected_model = selected_model
        self.worker: PDFIntakeWorker | None = None
        self.page: Any | None = None
        self.review: Any | None = None
        self.request: Any | None = None
        self.reference: Any | None = None
        self._path: Path | None = None
        self._pending_path: Path | None = None
        self._pending_replace = False
        self._operation = ""
        self._external_busy = False
        self._dirty = False
        self._setting_fields = False
        self._closing = False
        self._draft_path: Path | None = None
        self.last_error: tuple[dict[str, Any], str] | None = None
        self.error_dialog: ErrorDialog | None = None
        self.setAccessibleName("Building intake draft · not building design")
        self.setMinimumWidth(0)
        self._build()
        self._refresh_review()
        self._controls()

    @property
    def running(self) -> bool:
        return self.worker is not None and self.worker.running

    @property
    def dirty(self) -> bool:
        return self._dirty

    def values(self) -> dict[str, str]:
        return {key: field.text() for key, field in self.fields.items()}

    def _tab(self, title: str) -> QVBoxLayout:
        scroll = QScrollArea()
        scroll.setAccessibleName(title + " intake controls")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setMinimumWidth(0)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        scroll.setWidget(content)
        self.tabs.addTab(scroll, title)
        return layout

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label("Start with your column-layout PDF", "subtitle", wrap=True))
        layout.addWidget(
            label(
                "Collect a local draft and review the page. Building analysis and design are "
                "not yet "
                "implemented; this workflow cannot produce a construction design.",
                "caption",
                wrap=True,
            )
        )
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName("PDF-first intake steps")
        self.tabs.setMinimumHeight(530)
        self.tabs.setMinimumWidth(0)
        layout.addWidget(self.tabs)
        connect = self._tab("1  Ollama")
        connect.addWidget(label("Connect locally, or continue without AI", "subtitle", wrap=True))
        connect.addWidget(
            label(
                "Install and start Ollama separately. Open Connection, explicitly connect "
                "and choose "
                "an installed local vision model. No model or PDF is sent on startup. Text-only "
                "models cannot inspect images. You can review the PDF and enter facts without AI.",
                "caption",
                wrap=True,
            )
        )
        self.connect_button = _button("Open Ollama connection…", self.show_connection)
        connect.addWidget(self.connect_button)
        connect.addWidget(_button("Next: choose PDF", lambda: self.tabs.setCurrentIndex(1)))
        connect.addStretch()

        pdf = self._tab("2  PDF")
        pdf.addWidget(label("One page at a time · local preview", "subtitle", wrap=True))
        pdf.addWidget(
            label(
                "Unencrypted PDFs only, up to 20 MB and 50 pages. Rendered text may be incomplete; "
                "scanned drawings have no text layer and are not OCR'd. Original PDF bytes "
                "are not saved.",
                "caption",
                wrap=True,
            )
        )
        row = QHBoxLayout()
        self.choose_button = _button("Choose / reattach PDF…", self.choose_pdf)
        self.replace_button = _button("Replace PDF…", self.replace_pdf)
        row.addWidget(self.choose_button)
        row.addWidget(self.replace_button)
        pdf.addLayout(row)
        self.pdf_info = label("No PDF attached.", "caption", wrap=True)
        self.pdf_info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        pdf.addWidget(self.pdf_info)
        page_row = QHBoxLayout()
        page_row.addWidget(label("Page", "caption"))
        self.page_number = QSpinBox()
        self.page_number.setAccessibleName("Selected PDF page number")
        self.page_number.setRange(1, 1)
        self.page_number.valueChanged.connect(self._page_choice_changed)
        page_row.addWidget(self.page_number)
        self.load_page_button = _button("Load page", self.load_page)
        page_row.addWidget(self.load_page_button)
        self.zoom = QComboBox()
        self.zoom.setAccessibleName("PDF preview zoom")
        self.zoom.addItem("Fit page", True)
        self.zoom.addItem("100% rendered pixels", False)
        self.zoom.currentIndexChanged.connect(
            lambda: self.preview.set_fit(bool(self.zoom.currentData()))
        )
        page_row.addWidget(self.zoom)
        pdf.addLayout(page_row)
        self.preview = PagePreview()
        pdf.addWidget(self.preview)
        pdf.addWidget(
            label("Extracted text layer · may be missing or truncated", "caption", wrap=True)
        )
        self.text = _box("Selected PDF extracted text layer", 90)
        self.text.setMaximumHeight(150)
        pdf.addWidget(self.text)
        self.consent = QCheckBox("Send this page image and text excerpt to my local Ollama")
        self.consent.setAccessibleName("Consent to send the selected PDF page to local Ollama")
        self.consent.toggled.connect(self._consent_changed)
        pdf.addWidget(self.consent)
        pdf.addWidget(
            label(
                "Only on your click, to the selected literal-loopback server. Ollama "
                "controls its own "
                "logs and storage. Changing page, model or address clears consent and "
                "observations.",
                "caption",
                wrap=True,
            )
        )
        vision_actions = QHBoxLayout()
        self.observe_button = _button("Review page with local vision", self.observe)
        self.cancel_button = _button("Cancel task", self.cancel)
        vision_actions.addWidget(self.observe_button)
        vision_actions.addWidget(self.cancel_button)
        pdf.addLayout(vision_actions)
        self.observations = _box("Untrusted PDF vision observations", 110)
        pdf.addWidget(self.observations)
        self.details_button = _button("Task error details", self.show_error_details)
        pdf.addWidget(self.details_button)
        pdf.addWidget(_button("Next: enter facts", lambda: self.tabs.setCurrentIndex(2)))
        pdf.addStretch()

        facts = self._tab("3  Facts")
        facts.addWidget(label("Enter only facts you know", "subtitle", wrap=True))
        facts.addWidget(
            label(
                "Leave unknowns blank. Values are human-entered notes, not validated engineering "
                "inputs. The list is not a complete design checklist; AI cannot fill these fields.",
                "caption",
                wrap=True,
            )
        )
        self.fields: dict[str, QLineEdit] = {}
        for key, title in engine_service.pdf_intake_fields():
            facts.addWidget(label(title, "caption", wrap=True))
            field = QLineEdit()
            field.setAccessibleName(title)
            field.setMaxLength(2000)
            field.setPlaceholderText("Unknown — leave blank")
            field.textChanged.connect(self._facts_changed)
            facts.addWidget(field)
            self.fields[key] = field
        facts.addWidget(_button("Next: review and save", self.show_review))
        facts.addStretch()

        review = self._tab("4  Review && save")
        review.addWidget(label("Intake only · no building design", "subtitle", wrap=True))
        self.blockers = _box("Building intake blockers", 150)
        review.addWidget(self.blockers)
        self.intake_info = label("Unsaved intake draft.", "caption", wrap=True)
        review.addWidget(self.intake_info)
        review.addWidget(
            label(
                "Save creates a new file and never replaces an existing file. It contains only "
                "your typed facts and a document hash/page count—not the PDF, its path, extracted "
                "text, page image, AI observations or any design result. Reattach the same PDF "
                "after reopening.",
                "caption",
                wrap=True,
            )
        )
        self.save_button = _button("Save intake to new file…", self.save_dialog)
        self.open_button = _button("Open intake draft…", self.open_dialog)
        self.new_button = _button("New blank intake…", self.new_intake)
        for item in (self.save_button, self.open_button, self.new_button):
            review.addWidget(item)
        self.build_button = _button("Generate building design · unavailable", lambda: None)
        self.build_button.setEnabled(False)
        self.build_button.setToolTip("Whole-building design has not been implemented.")
        review.addWidget(self.build_button)
        review.addStretch()
        self.status = label("Ready. No PDF or Ollama request has been made.", "caption", wrap=True)
        layout.addWidget(self.status)
        # Long labels must wrap inside a narrowed workspace rather than forcing a clipped tab.
        for caption in self.findChildren(QLabel):
            if caption.wordWrap():
                policy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
                policy.setHeightForWidth(True)
                caption.setSizePolicy(policy)
                caption.setMinimumWidth(0)

    def _controls(self) -> None:
        idle = not self.running and not self._external_busy and not self._closing
        for item in (
            self.connect_button,
            self.choose_button,
            self.page_number,
            self.zoom,
            self.save_button,
            self.open_button,
            self.new_button,
            *self.fields.values(),
        ):
            item.setEnabled(idle)
        self.replace_button.setEnabled(idle and self.reference is not None)
        self.load_page_button.setEnabled(idle and self._path is not None)
        endpoint, model = self.selected_model()
        ready = (
            idle
            and self.page is not None
            and self.consent.isChecked()
            and self.page_number.value() == self.page.page.page_number
            and bool(endpoint)
            and model is not None
        )
        self.consent.setEnabled(
            idle
            and self.page is not None
            and model is not None
            and self.page_number.value() == self.page.page.page_number
        )
        self.observe_button.setEnabled(bool(ready))
        self.cancel_button.setVisible(self.running)
        self.cancel_button.setEnabled(self.running)
        self.details_button.setEnabled(self.last_error is not None)

    def set_external_busy(self, busy: bool) -> None:
        self._external_busy = busy
        self._controls()

    def model_changed(self) -> None:
        self._invalidate_review()
        if self.running and self._operation == "vision":
            self.worker.cancel()
        self._controls()

    def _invalidate_review(self) -> None:
        self.review = None
        self.request = None
        self.observations.clear()
        self.consent.blockSignals(True)
        self.consent.setChecked(False)
        self.consent.blockSignals(False)

    def _page_choice_changed(self) -> None:
        self._invalidate_review()
        if self.page is not None and self.page_number.value() != self.page.page.page_number:
            self.status.setText(
                "Page selection changed. Load the page and renew consent before vision."
            )
        self._controls()

    def _consent_changed(self, checked: bool) -> None:
        if not checked:
            self.review = None
            self.request = None
            self.observations.clear()
            if self.running and self._operation == "vision":
                self.worker.cancel()
        self._controls()

    def _facts_changed(self) -> None:
        if not self._setting_fields:
            self._dirty = True
            self._refresh_review()

    def _refresh_review(self) -> None:
        self.blockers.setPlainText(
            "\n\n".join(engine_service.building_intake_blockers(self.values(), self.reference))
        )
        name = self._draft_path.name if self._draft_path else "Unsaved intake draft"
        self.intake_info.setText(name + (" · unsaved changes" if self._dirty else ""))

    def show_review(self) -> None:
        self._refresh_review()
        self.tabs.setCurrentIndex(3)

    def _question(
        self, title: str, text: str, buttons: QMessageBox.StandardButton
    ) -> QMessageBox.StandardButton:
        dialog = QMessageBox(self)
        dialog.setWindowTitle(title)
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(text)
        dialog.setStandardButtons(buttons)
        dialog.setDefaultButton(
            QMessageBox.StandardButton.Cancel
            if buttons & QMessageBox.StandardButton.Cancel
            else QMessageBox.StandardButton.No
        )
        return QMessageBox.StandardButton(dialog.exec())

    def choose_pdf(self) -> None:
        if self.running or self._external_busy:
            return
        if self.reference is not None and self._path is not None:
            self.replace_pdf()
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose or reattach a column-layout PDF", "", "PDF (*.pdf)"
        )
        if path:
            self.inspect_path(Path(path), 1)

    def replace_pdf(self) -> None:
        if self.running or self._external_busy:
            return
        answer = self._question(
            "Replace the PDF reference?",
            "A different PDF may make your existing facts wrong. They will be retained for you "
            "to recheck, but previous AI observations will be cleared. Replace the reference?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Choose replacement PDF", "", "PDF (*.pdf)")
        if path:
            self.inspect_path(Path(path), 1, replace=True)

    def load_page(self) -> None:
        if self._path is not None:
            self.inspect_path(self._path, self.page_number.value())

    def inspect_path(self, path: Path, page_number: int, *, replace: bool = False) -> None:
        if self.running or self._external_busy or self._closing:
            return
        self._invalidate_review()
        self._pending_path = path
        self._pending_replace = replace
        self._start("inspect", path=path, page_number=page_number)

    def observe(self) -> None:
        if not self.observe_button.isEnabled() or self.page is None:
            return
        endpoint, model = self.selected_model()
        try:
            request = engine_service.make_layout_vision_request(
                endpoint, model.name, model.digest, self.page, self.consent.isChecked()
            )
            self.review = None
            self.observations.clear()
            self.request = request
            self._start("vision", request=request)
        except Exception as error:
            self._exception(error)

    def _start(self, action: str, **kwargs: Any) -> None:
        if self.running or self._external_busy or self._closing:
            return
        if self.worker is not None:
            self.worker.close()
            self.worker.deleteLater()
        self._operation = action
        self.last_error = None
        worker = PDFIntakeWorker(action, parent=self, **kwargs)
        self.worker = worker
        worker.progressed.connect(self.status.setText)
        worker.succeeded.connect(self._receive)
        worker.failed.connect(self._failed)
        worker.cancelled.connect(self._cancelled)
        worker.finished.connect(self._finished)
        try:
            worker.start()
            self.busy_changed.emit(True)
            self._controls()
        except Exception as error:
            self._exception(error)
            self.busy_changed.emit(False)
            self._controls()

    def _receive(self, payload: Any) -> None:
        try:
            if self._operation == "inspect":
                page = engine_service.validate_layout_page(payload)
                reference = engine_service.layout_pdf_reference(page)
                if (
                    self.reference is not None
                    and reference != self.reference
                    and not self._pending_replace
                ):
                    raise ValueError(
                        "This PDF does not match the saved document hash. Reattach the original "
                        "or explicitly replace it."
                    )
                # Ensure the preview is decodable before changing any reference or facts.
                self.preview.set_page(page.page.image_jpeg_b64)
                changed = self.reference != reference
                self.page, self.reference, self._path = page, reference, self._pending_path
                self.page_number.blockSignals(True)
                self.page_number.setRange(1, page.page.page_count)
                self.page_number.setValue(page.page.page_number)
                self.page_number.blockSignals(False)
                self.text.setPlainText(page.page.extracted_text)
                self.pdf_info.setText(
                    f"Page {page.page.page_number} of {page.page.page_count} · SHA-256:\n"
                    f"{reference.document_sha256[:32]}\n{reference.document_sha256[32:]}"
                    + ("\nText layer truncated." if page.page.text_truncated else "")
                )
                if changed:
                    self._dirty = True
                self._refresh_review()
                self.status.setText(
                    "PDF loaded locally. Facts retained; recheck them against this drawing. "
                    "No page was sent to a model."
                )
            else:
                if self.page is None or self.request is None or not self.consent.isChecked():
                    raise ValueError(
                        "The page or consent changed; late observations were discarded."
                    )
                endpoint, model = self.selected_model()
                if (
                    model is None
                    or engine_service.make_assistant_request("connect", endpoint).endpoint
                    != self.request.endpoint
                    or model.name != self.request.model_name
                    or model.digest != self.request.model_digest
                    or self.page.page_hash != self.request.source.page_hash
                    or self.page_number.value() != self.page.page.page_number
                ):
                    raise ValueError("Page or model changed; late observations were discarded.")
                packet = engine_service.validate_layout_review(payload, self.request)
                self.review = packet
                lines = [
                    "UNTRUSTED AI OBSERVATIONS — verify against the actual drawing. "
                    "No facts were filled."
                ]
                for item in packet.review.observations:
                    match = (
                        "text-layer substring match"
                        if item.exact_text_layer_match
                        else "not found in text layer (not proof of error)"
                    )
                    lines.append(f"\n{item.category}: {item.text} · {item.location}\n{match}")
                if not packet.review.observations:
                    lines.append("\nNo observations returned.")
                for uncertainty in packet.review.uncertainties:
                    lines.append("\nUncertainty: " + uncertainty)
                self.observations.setPlainText("\n".join(lines))
                self.status.setText(
                    "Review only. No engineering facts changed and no design was run."
                )
        except Exception as error:
            self._exception(error)

    def _failed(self, error: dict[str, Any], details: str) -> None:
        self.review = None
        self.observations.clear()
        self.last_error = (error, details)
        self.status.setText(error.get("message", "PDF task failed. No result was applied."))
        self._controls()

    def _exception(self, error: Exception) -> None:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "PDF INTAKE (software constraint)",
                "value": type(error).__name__,
                "limit": "valid bounded document and explicit action",
            }
        )
        self._failed(
            details, "PDF intake action failed; private document text and images are not logged."
        )

    def show_error_details(self) -> None:
        if self.last_error is not None:
            self.error_dialog = ErrorDialog(
                *self.last_error,
                self,
                title="PDF intake could not complete",
                headline="No result was applied",
            )
            self.error_dialog.show()

    def _cancelled(self, message: str) -> None:
        self._invalidate_review()
        self.status.setText(message)

    def _finished(self) -> None:
        self.busy_changed.emit(False)
        self._controls()

    def cancel(self) -> None:
        if self.running:
            self.worker.cancel()
            self.status.setText("Cancelling; waiting for local task cleanup…")

    def save_dialog(self) -> bool:
        if self.running or self._external_busy:
            return False
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save intake to a NEW file",
            "",
            "Intake draft (*.intake.json)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        return self.save_to(Path(path)) if path else False

    def save_to(self, path: Path) -> bool:
        if self.running or self._external_busy:
            return False
        try:
            document = engine_service.make_building_intake(self.values(), self.reference)
            engine_service.save_building_intake(path, document)
            self._draft_path = path
            self._dirty = False
            self._refresh_review()
            self.status.setText(
                "Intake saved. This is not a building design or construction document."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False

    def confirm_discard(self) -> bool:
        if not self._dirty:
            return True
        answer = self._question(
            "Unsaved building intake",
            "Save the human-entered intake draft before discarding it?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.save_dialog()
        return answer == QMessageBox.StandardButton.Discard

    def open_dialog(self) -> None:
        if self.running or self._external_busy or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Open intake draft", "", "Intake draft (*.intake.json);;JSON (*.json)"
        )
        if path:
            self.open_from(Path(path), confirmed=True)

    def open_from(self, path: Path, *, confirmed: bool = False) -> bool:
        if self.running or self._external_busy or (not confirmed and not self.confirm_discard()):
            return False
        try:
            saved = engine_service.open_building_intake(path)
            self._setting_fields = True
            try:
                for key, value in saved.intake.fields.items():
                    self.fields[key].setText(value)
            finally:
                self._setting_fields = False
            self.reference = saved.intake.pdf_reference
            self.page, self._path, self._draft_path = None, None, path
            self._invalidate_review()
            self.preview.clear_page()
            self.text.clear()
            self.page_number.setRange(1, 1)
            self.pdf_info.setText(
                "Reattach the PDF matching this SHA-256:\n"
                + self.reference.document_sha256[:32]
                + "\n"
                + self.reference.document_sha256[32:]
                if self.reference
                else "No PDF was referenced."
            )
            self._dirty = False
            self._refresh_review()
            self._controls()
            self.status.setText(
                "Intake opened. PDF and AI observations were not stored; reattach the exact PDF."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False

    def new_intake(self) -> None:
        if self.running or self._external_busy or not self.confirm_discard():
            return
        self._setting_fields = True
        try:
            for field in self.fields.values():
                field.clear()
        finally:
            self._setting_fields = False
        self.reference = self.page = self._path = self._draft_path = None
        self._invalidate_review()
        self.preview.clear_page()
        self.text.clear()
        self.pdf_info.setText("No PDF attached.")
        self.page_number.setRange(1, 1)
        self._dirty = False
        self._refresh_review()
        self._controls()
        self.status.setText("New blank intake. Nothing was sent or designed.")

    def resume_after_failed_shutdown(self, *, task_cancelled: bool = False) -> None:
        """Restore controls if another window or worker prevented the main window closing."""
        self._closing = False
        if task_cancelled:
            self._cancelled("PDF task cancelled during the attempted close; no result was applied.")
        self._controls()

    def shutdown(self) -> None:
        self._closing = True
        try:
            if self.worker is not None:
                self.worker.close()
        except Exception:
            self._closing = False
            self._controls()
            raise
