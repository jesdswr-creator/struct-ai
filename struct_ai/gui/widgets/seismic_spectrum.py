"""Native UI for draft horizontal spectrum ordinates, not a seismic analysis."""

from __future__ import annotations

import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from struct_ai.exceptions import EngineeringError, InputOutOfRange
from struct_ai.gui.widgets.error_dialog import ErrorDialog
from struct_ai.gui.widgets.primitives import label
from struct_ai.services import engine_service as service


def _button(text: str, action: Callable[[], None]) -> QPushButton:
    control = QPushButton(text)
    control.setAccessibleName(text)
    control.clicked.connect(lambda _checked=False: action())
    return control


class SeismicSpectrumWidget(QWidget):
    """A separately confirmed two-period calculator; no frame or design transfer."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Draft horizontal spectrum")
        self._acknowledged = False
        self._external_busy = False
        self._setting_fields = False
        self._dirty = False
        self.current_run: Any | None = None
        self.last_error: tuple[dict[str, Any], str] | None = None
        self.error_dialog: ErrorDialog | None = None
        self._build()
        self._controls()

    @property
    def dirty(self) -> bool:
        return self._dirty

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(label("Draft horizontal spectrum ordinates", "hero", wrap=True))
        layout.addWidget(
            label(
                "IS 1893:2016 DRAFT · UNVERIFIED · NOT SEISMIC ANALYSIS OR BUILDING DESIGN",
                "subtitle",
                wrap=True,
            )
        )
        layout.addWidget(
            label(
                "Select the independently established method, soil and seismic zone; enter the "
                "reviewed periods, importance and response factors. This calculates the 5% "
                "horizontal Sa/g and raw Ah ONLY. It does not select a method, assess soil, "
                "apply minimum base shear, analyse modes, generate loads, or design a building. "
                "It excludes site-specific spectra and embedded-base modifications. The "
                "source omits exact breakpoint equality: those periods are refused.",
                "caption",
                wrap=True,
            )
        )
        self.form = QFormLayout()
        form = self.form
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.fields: dict[str, QLineEdit] = {}
        self.selectors: dict[str, QComboBox] = {}
        self._text(
            form,
            "source_reference",
            "Basis / source note",
            "Project-reviewed source and assumptions",
            500,
        )
        self._select(
            form,
            "method",
            "Spectrum method",
            (
                ("Equivalent static", "EQUIVALENT_STATIC"),
                ("Response spectrum", "RESPONSE_SPECTRUM"),
            ),
        )
        self._select(
            form,
            "soil",
            "Soil type",
            (("I · rock / hard", "I"), ("II · medium / stiff", "II"), ("III · soft", "III")),
        )
        self._select(
            form, "zone", "Seismic zone", tuple((zone, zone) for zone in ("II", "III", "IV", "V"))
        )
        self._text(
            form,
            "importance_factor_i",
            "Importance factor I",
            "Explicit reviewed positive value",
            80,
        )
        self._text(
            form, "response_factor_r", "Response factor R", "Explicit reviewed positive value", 80
        )
        self._text(form, "period_x_s", "X period (s)", "Explicit positive period in seconds", 80)
        self._text(form, "period_y_s", "Y period (s)", "Explicit positive period in seconds", 80)
        layout.addLayout(form)
        self.scope = QCheckBox("I confirm these spectrum-only limitations.")
        self.scope.setAccessibleName("Confirm spectrum-only limitations")
        self.scope.toggled.connect(self._edited)
        layout.addWidget(self.scope)
        actions = QHBoxLayout()
        self.run_button = _button("Calculate spectrum", self.start)
        self.new_button = _button("New", self.new_calculation)
        self.open_button = _button("Open inputs…", self.open_dialog)
        actions.addWidget(self.run_button)
        actions.addWidget(self.new_button)
        actions.addWidget(self.open_button)
        actions.addStretch()
        layout.addLayout(actions)
        self.status = label("Blank inputs. No spectrum has been calculated.", "caption", wrap=True)
        layout.addWidget(self.status)
        self.tabs = QTabWidget()
        self.report_box = QPlainTextEdit()
        self.report_box.setReadOnly(True)
        self.report_box.setAccessibleName("Spectrum readable result")
        self.json_box = QPlainTextEdit()
        self.json_box.setReadOnly(True)
        self.json_box.setAccessibleName("Spectrum result JSON")
        self.tabs.addTab(self.report_box, "Readable result")
        self.tabs.addTab(self.json_box, "Full JSON")
        self.tabs.setMinimumHeight(240)
        layout.addWidget(self.tabs)
        exports = QHBoxLayout()
        self.save_button = _button("Save spectrum JSON…", self.save_dialog)
        self.report_button = _button("Export spectrum report…", self.report_dialog)
        exports.addWidget(self.save_button)
        exports.addWidget(self.report_button)
        exports.addStretch()
        layout.addLayout(exports)
        layout.addWidget(
            label(
                "Files are new-only; reopening restores inputs only and requires a fresh scope "
                "confirmation. No spectrum output is automatically applied to any frame.",
                "caption",
                wrap=True,
            )
        )

    def _text(self, form: QFormLayout, key: str, caption: str, hint: str, length: int) -> None:
        control = QLineEdit()
        control.setAccessibleName(caption)
        control.setPlaceholderText(hint)
        control.setMaxLength(length)
        control.textChanged.connect(self._edited)
        self.fields[key] = control
        form.addRow(caption, control)

    def _select(
        self, form: QFormLayout, key: str, caption: str, choices: tuple[tuple[str, str], ...]
    ) -> None:
        control = QComboBox()
        control.setAccessibleName(caption)
        control.addItem("Select explicitly…", "")
        for text, value in choices:
            control.addItem(text, value)
        control.currentIndexChanged.connect(self._edited)
        self.selectors[key] = control
        form.addRow(caption, control)

    def values(self) -> dict[str, str]:
        return {key: field.text() for key, field in self.fields.items()} | {
            key: str(control.currentData()) for key, control in self.selectors.items()
        }

    def set_acknowledged(self, acknowledged: bool) -> None:
        self._acknowledged = acknowledged
        self._controls()

    def set_external_busy(self, busy: bool) -> None:
        self._external_busy = busy
        self._controls()

    def _controls(self) -> None:
        idle = not self._external_busy
        self.run_button.setEnabled(idle and self._acknowledged)
        self.new_button.setEnabled(idle)
        self.open_button.setEnabled(idle)
        self.save_button.setEnabled(idle and self.current_run is not None)
        self.report_button.setEnabled(idle and self.current_run is not None)

    def _clear_result(self) -> None:
        self.current_run = None
        self.report_box.clear()
        self.json_box.clear()
        self._controls()

    def _edited(self, *_args: Any) -> None:
        if self._setting_fields:
            return
        if self.sender() is not self.scope and self.scope.isChecked():
            self._setting_fields = True
            try:
                self.scope.setChecked(False)
            finally:
                self._setting_fields = False
        self._dirty = True
        self._clear_result()
        self.status.setText(
            "Inputs changed. Review the basis and recalculate; no result is current."
        )

    def start(self) -> None:
        if self._external_busy or not self._acknowledged:
            return
        self._clear_result()
        self.last_error = None
        try:
            data = service.parse_horizontal_spectrum_fields(self.values(), self.scope.isChecked())
            checked = service.validate_horizontal_spectrum_run(
                service.run_horizontal_spectrum(data)
            )
            if checked.result.inputs != data:
                raise ValueError("Calculated spectrum does not match the current inputs")
            self.current_run = checked
            self.report_box.setPlainText(service.horizontal_spectrum_report(checked))
            self.json_box.setPlainText(checked.model_dump_json(indent=2))
            self.status.setText("Draft ordinates only. Not seismic analysis or a building design.")
            self._controls()
        except Exception as error:
            self._clear_result()
            self._exception(error, current_unchanged=False)

    def _exception(self, error: Exception, *, current_unchanged: bool = True) -> None:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "SPECTRUM UI (software contract)",
                "value": type(error).__name__,
                "limit": "explicit inputs and intact separate files",
            }
        )
        technical = traceback.format_exc()
        self.last_error = details, technical
        self.status.setText(
            "Operation failed. Existing inputs and current result, if any, are unchanged."
            if current_unchanged
            else "Calculation failed; no result published."
        )
        self.error_dialog = ErrorDialog(
            details,
            technical,
            self,
            title="Spectrum operation failed",
            headline="Operation failed; review the details"
            if current_unchanged
            else "No result was published",
        )
        self.error_dialog.open()

    def confirm_discard(self) -> bool:
        if not self._dirty:
            return True
        return (
            QMessageBox.question(
                self,
                "Discard spectrum inputs?",
                "These separate inputs may not be saved. Discard them?",
                QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            == QMessageBox.StandardButton.Discard
        )

    def new_calculation(self) -> None:
        if self._external_busy or not self.confirm_discard():
            return
        self._setting_fields = True
        try:
            for field in self.fields.values():
                field.clear()
            for control in self.selectors.values():
                control.setCurrentIndex(0)
            self.scope.setChecked(False)
        finally:
            self._setting_fields = False
        self._dirty = False
        self.last_error = None
        self._clear_result()
        self.status.setText("Blank inputs. No spectrum has been calculated.")

    def open_dialog(self) -> None:
        if self._external_busy or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Open spectrum inputs", "", "Spectrum result (*.spectrum.json);;JSON (*.json)"
        )
        if path:
            self.open_from(Path(path), confirmed=True)

    def open_from(self, path: Path, *, confirmed: bool = False) -> bool:
        if self._external_busy or (not confirmed and not self.confirm_discard()):
            return False
        try:
            fields = service.open_horizontal_spectrum_inputs(path)
            # Validate every selection before changing the current form.
            indices = {
                key: control.findData(fields[key]) for key, control in self.selectors.items()
            }
            if any(index <= 0 for index in indices.values()):
                raise ValueError("Saved spectrum contains an unsupported selection")
            self._setting_fields = True
            try:
                for key, control in self.fields.items():
                    control.setText(fields[key])
                for key, index in indices.items():
                    self.selectors[key].setCurrentIndex(index)
                self.scope.setChecked(False)
            finally:
                self._setting_fields = False
            self._dirty = False
            self.last_error = None
            self._clear_result()
            self.status.setText(
                "Inputs opened only. Review all values, confirm the scope, and rerun."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False

    def _checked_current(self) -> Any:
        data = service.parse_horizontal_spectrum_fields(self.values(), self.scope.isChecked())
        checked = service.validate_horizontal_spectrum_run(self.current_run)
        if checked.result.inputs != data:
            raise InputOutOfRange(
                "Current inputs do not match the displayed spectrum; rerun required.",
                clause="SPECTRUM UI (software contract)",
                value="inputs changed after calculation",
                limit="reviewed inputs and matching current result",
            )
        return checked

    def save_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save spectrum result to a NEW file",
            "",
            "Spectrum result (*.spectrum.json)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.save_to(Path(path))

    def save_to(self, path: Path) -> bool:
        if self._external_busy or self.current_run is None:
            return False
        try:
            checked = self._checked_current()
        except Exception as error:
            self._clear_result()
            self._exception(error, current_unchanged=False)
            return False
        try:
            service.save_horizontal_spectrum_result(path, checked)
            self._dirty = False
            self.last_error = None
            self.status.setText("Spectrum saved to a new file. Not seismic analysis.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def report_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export spectrum report to a NEW file",
            "",
            "Text (*.txt)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.report_to(Path(path))

    def report_to(self, path: Path) -> bool:
        if self._external_busy or self.current_run is None:
            return False
        try:
            checked = self._checked_current()
        except Exception as error:
            self._clear_result()
            self._exception(error, current_unchanged=False)
            return False
        try:
            service.save_horizontal_spectrum_report(path, checked)
            self.last_error = None
            self.status.setText("Spectrum report exported to a new file.")
            return True
        except Exception as error:
            self._exception(error)
            return False
