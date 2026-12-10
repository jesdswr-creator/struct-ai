"""Native manual-input seismic-force arithmetic, explicitly separate from frame analysis."""

from __future__ import annotations

import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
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


class SeismicArithmeticWidget(QWidget):
    """A scalar calculator: no code selection, seismic analysis or frame load transfer."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Experimental seismic force arithmetic")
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
        layout.addWidget(label("Horizontal seismic-force arithmetic", "hero", wrap=True))
        layout.addWidget(
            label(
                "EXPERIMENTAL ARITHMETIC · NOT SEISMIC ANALYSIS OR BUILDING DESIGN",
                "subtitle",
                wrap=True,
            )
        )
        layout.addWidget(
            label(
                "Supply independently established Z, I, R, Sa/g for each direction, the "
                "applicable minimum coefficient and each level's seismic weight and height. "
                "No site, soil, period, spectrum, weight fraction, code edition or method "
                "is selected or verified. This calculator itself does NOT apply frame loads. "
                "A snapshot can be explicitly attached to a separate rigid-floor mechanics "
                "experiment; it is not seismic code analysis. Vertical shaking, dynamic "
                "analysis, drift checks, combinations and member design are not provided "
                "by this calculator.",
                "caption",
                wrap=True,
            )
        )
        self.fields: dict[str, QLineEdit] = {}
        basis = QGroupBox("Independently selected basis and coefficients")
        basis.setAccessibleName("Seismic arithmetic coefficients and source")
        form = QFormLayout(basis)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        for key, caption, hint, length in (
            (
                "source_reference",
                "Basis / source note",
                "Reference, edition, amendments and review",
                500,
            ),
            ("zone_factor_z", "Zone factor Z", "Explicit positive number", 160),
            ("importance_factor_i", "Importance I", "Explicit positive number", 160),
            ("response_factor_r", "Response factor R", "Explicit positive number", 160),
            ("spectrum_x", "Sa/g, X direction", "Independently established positive number", 160),
            ("spectrum_y", "Sa/g, Y direction", "Independently established positive number", 160),
            (
                "minimum_horizontal_coefficient",
                "Minimum Ah",
                "Explicit reviewed minimum; 0 only if independently justified",
                160,
            ),
        ):
            self._field(form, key, caption, hint, length)
        layout.addWidget(basis)
        levels = QGroupBox("Independently established level data")
        levels.setAccessibleName("Seismic arithmetic level heights and weights")
        level_form = QFormLayout(levels)
        level_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        level_form.addRow(
            label(
                "Bottom to roof, one value per elevated level. Heights are measured from the "
                "seismic base; supply complete seismic weights including whatever live-load "
                "fraction the project basis actually requires. No mass is calculated here. "
                "One to eight levels and heights up to 30 m are software bounds, not method "
                "eligibility or building-scope approval.",
                "caption",
                wrap=True,
            )
        )
        self._field(level_form, "heights_m", "Heights (m)", "For example: 3, 6, 9", 320)
        self._field(
            level_form,
            "seismic_weights_kn",
            "Seismic weights (kN)",
            "One per height; include any zero",
            320,
        )
        layout.addWidget(levels)
        self.scope = QCheckBox("I confirm these arithmetic-only limitations.")
        self.scope.setAccessibleName("Confirm seismic arithmetic limitations")
        self.scope.toggled.connect(self._edited)
        layout.addWidget(self.scope)
        actions = QHBoxLayout()
        self.run_button = _button("Calculate arithmetic", self.start)
        self.run_button.setProperty("primary", True)
        self.new_button = _button("New calculation", self.new_calculation)
        actions.addWidget(self.run_button)
        actions.addWidget(self.new_button)
        actions.addStretch()
        layout.addLayout(actions)
        self.open_button = _button("Open arithmetic inputs…", self.open_dialog)
        layout.addWidget(self.open_button, 0)
        self.status = label(
            "Enter explicit inputs and confirm the limitations. Nothing has run.",
            "caption",
            wrap=True,
        )
        layout.addWidget(self.status)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName("Seismic arithmetic results")
        self.report_box = QPlainTextEdit()
        self.report_box.setReadOnly(True)
        self.report_box.setAccessibleName("Seismic arithmetic report")
        self.json_box = QPlainTextEdit()
        self.json_box.setReadOnly(True)
        self.json_box.setAccessibleName("Seismic arithmetic result JSON")
        self.tabs.addTab(self.report_box, "Readable result")
        self.tabs.addTab(self.json_box, "Full JSON")
        self.tabs.setMinimumHeight(240)
        layout.addWidget(self.tabs)
        exports = QHBoxLayout()
        self.save_button = _button("Save JSON…", self.save_dialog)
        self.report_button = _button("Export report…", self.report_dialog)
        exports.addWidget(self.save_button)
        exports.addWidget(self.report_button)
        exports.addStretch()
        layout.addLayout(exports)
        layout.addWidget(
            label(
                "Files are new-only. Reopening restores only inputs, unconfirms scope and "
                "requires a fresh calculation. The hash is not an engineering approval.",
                "caption",
                wrap=True,
            )
        )

    def _field(self, form: QFormLayout, key: str, caption: str, hint: str, length: int) -> None:
        control = QLineEdit()
        control.setAccessibleName(caption)
        control.setPlaceholderText(hint)
        control.setToolTip(hint + "; software bounds are not code limits")
        control.setMaxLength(length)
        control.textChanged.connect(self._edited)
        self.fields[key] = control
        form.addRow(caption, control)

    def values(self) -> dict[str, str]:
        return {key: field.text() for key, field in self.fields.items()}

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
            data = service.parse_seismic_arithmetic_fields(self.values(), self.scope.isChecked())
            checked = service.validate_seismic_arithmetic_run(service.run_seismic_arithmetic(data))
            if checked.result.inputs != data:
                raise ValueError("Calculated result does not match the current explicit inputs")
            self.current_run = checked
            self.report_box.setPlainText(service.seismic_arithmetic_report(checked))
            self.json_box.setPlainText(checked.model_dump_json(indent=2))
            self.status.setText(
                "Arithmetic calculated only. Not seismic analysis or a building design."
            )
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
                "clause": "SEISMIC ARITHMETIC UI (software contract)",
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
            title="Seismic arithmetic operation failed",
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
                "Discard seismic arithmetic inputs?",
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
            self.scope.setChecked(False)
        finally:
            self._setting_fields = False
        self._dirty = False
        self.last_error = None
        self._clear_result()
        self.status.setText("New blank arithmetic calculation. Nothing has run.")

    def open_dialog(self) -> None:
        if self._external_busy or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open seismic arithmetic inputs",
            "",
            "Arithmetic result (*.seismic.json);;JSON (*.json)",
        )
        if path:
            self.open_from(Path(path), confirmed=True)

    def open_from(self, path: Path, *, confirmed: bool = False) -> bool:
        if self._external_busy or (not confirmed and not self.confirm_discard()):
            return False
        try:
            fields = service.open_seismic_arithmetic_inputs(path)
            self._setting_fields = True
            try:
                for key, control in self.fields.items():
                    control.setText(fields[key])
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
        data = service.parse_seismic_arithmetic_fields(self.values(), self.scope.isChecked())
        checked = service.validate_seismic_arithmetic_run(self.current_run)
        if checked.result.inputs != data:
            raise InputOutOfRange(
                "Current inputs do not match the displayed result; rerun required.",
                clause="SEISMIC ARITHMETIC UI (software contract)",
                value="inputs changed after calculation",
                limit="reviewed inputs and matching current result",
            )
        return checked

    def save_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save arithmetic result to a NEW file",
            "",
            "Arithmetic result (*.seismic.json)",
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
            service.save_seismic_arithmetic_result(path, checked)
            self._dirty = False
            self.last_error = None
            self.status.setText("Arithmetic saved to a new file. Not seismic analysis.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def report_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export arithmetic report to a NEW file",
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
            service.save_seismic_arithmetic_report(path, checked)
            self.last_error = None
            self.status.setText("Arithmetic report exported to a new file.")
            return True
        except Exception as error:
            self._exception(error)
            return False
