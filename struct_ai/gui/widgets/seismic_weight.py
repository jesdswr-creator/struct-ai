"""Native draft seismic weights from user-allocated, non-overlapping loads."""

from __future__ import annotations

import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from struct_ai.exceptions import EngineeringError
from struct_ai.gui.widgets.error_dialog import ErrorDialog
from struct_ai.gui.widgets.primitives import label
from struct_ai.services import engine_service as service


def _button(text: str, action: Callable[[], None]) -> QPushButton:
    control = QPushButton(text)
    control.setAccessibleName(text)
    control.clicked.connect(lambda _checked=False: action())
    return control


class SeismicWeightWidget(QWidget):
    """User-supplied allocated loads only; no automatic take-down or seismic analysis."""

    def __init__(self, arithmetic_target: Callable[[], Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Draft allocated seismic weights")
        self._arithmetic_target = arithmetic_target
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
        layout.addWidget(label("Seismic weights from allocated floor loads", "hero", wrap=True))
        layout.addWidget(
            label("PUBLIC-SOURCE DRAFT · UNVERIFIED · NOT SEISMIC ANALYSIS", "subtitle", wrap=True)
        )
        layout.addWidget(
            label(
                "Enter levels bottom to roof; the LAST row is always the roof. Give each "
                "floor's area, the dead weight already allocated to it, uniform imposed pressure, "
                "fixed equipment weight and partition pressure. Floor live-load fractions and "
                "the minimum partition pressure use unverified IS 1893:2016 draft values. "
                "Roof imposed load is omitted; fixed equipment is not reduced. "
                "This does not calculate or check load take-down or design a building.",
                "caption",
                wrap=True,
            )
        )
        form = QFormLayout()
        self.reference = QLineEdit()
        self.reference.setAccessibleName("Seismic weight allocation and source reference")
        self.reference.setMaxLength(500)
        self.reference.setPlaceholderText("Sources and review of the allocated loads")
        self.reference.textChanged.connect(self._edited)
        form.addRow("Allocation / source note", self.reference)
        layout.addLayout(form)
        layout.addWidget(
            label(
                "Dead weight must include apportioned walls, columns, beams, slab and finishes, "
                "but EXCLUDE the separately entered equipment and partitions. "
                "For partitions, 0 declares none; otherwise enter their actual pressure OR "
                "any higher applicable IS 875 minimum, whichever is greater. "
                "Every cell requires a number, including explicit zeros. Scroll horizontally "
                "to review all columns.",
                "caption",
                wrap=True,
            )
        )
        self.levels_table = QTableWidget(0, 6)
        self.levels_table.setAccessibleName("Allocated seismic weight levels, bottom to roof")
        self.levels_table.setHorizontalHeaderLabels(
            ["Height m", "Area m²", "Dead kN", "Live kN/m²", "Equipment kN", "Partitions kN/m²"]
        )
        self.levels_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.levels_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.levels_table.setMinimumHeight(130)
        for index, width in enumerate((110, 110, 130, 130, 145, 155)):
            self.levels_table.setColumnWidth(index, width)
        self.levels_table.itemChanged.connect(self._edited)
        layout.addWidget(self.levels_table)
        row_controls = QHBoxLayout()
        self.add_level_button = _button("Add level", self.add_level)
        self.remove_level_button = _button("Remove selected level", self.remove_level)
        row_controls.addWidget(self.add_level_button)
        row_controls.addWidget(self.remove_level_button)
        row_controls.addStretch()
        layout.addLayout(row_controls)
        layout.addWidget(
            label(
                "Confirm the loads are independently and completely allocated for this "
                "restricted arithmetic; snow, sand, impact and special-load routes are excluded.",
                "caption",
                wrap=True,
            )
        )
        self.scope = QCheckBox("I confirm these weight-allocation limitations.")
        self.scope.setAccessibleName("Confirm seismic weight arithmetic exclusions")
        self.scope.toggled.connect(self._edited)
        layout.addWidget(self.scope)
        actions = QHBoxLayout()
        self.run_button = _button("Calculate seismic weights", self.start)
        self.run_button.setProperty("primary", True)
        self.new_button = _button("New weights", self.new_calculation)
        self.open_button = _button("Open weight inputs…", self.open_dialog)
        actions.addWidget(self.run_button)
        actions.addWidget(self.new_button)
        actions.addStretch()
        layout.addLayout(actions)
        layout.addWidget(self.open_button, 0)
        self.status = label(
            "Enter allocated loads and review the limitations. Nothing has run.",
            "caption",
            wrap=True,
        )
        layout.addWidget(self.status)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName("Seismic weight draft results")
        self.report_box = QPlainTextEdit()
        self.report_box.setReadOnly(True)
        self.report_box.setAccessibleName("Draft seismic weight report")
        self.json_box = QPlainTextEdit()
        self.json_box.setReadOnly(True)
        self.json_box.setAccessibleName("Draft seismic weight result JSON")
        self.tabs.addTab(self.report_box, "Weight breakdown")
        self.tabs.addTab(self.json_box, "Full JSON")
        self.tabs.setMinimumHeight(230)
        layout.addWidget(self.tabs)
        files = QHBoxLayout()
        self.save_button = _button("Save weights JSON…", self.save_dialog)
        self.report_button = _button("Export weight report…", self.report_dialog)
        self.transfer_button = _button("Review copy to force arithmetic…", self.copy_to_arithmetic)
        files.addWidget(self.save_button)
        files.addWidget(self.report_button)
        files.addStretch()
        layout.addLayout(files)
        layout.addWidget(self.transfer_button, 0)
        layout.addWidget(
            label(
                "Files are new-only. Reopening restores inputs but clears confirmation and "
                "requires recalculation. Copying transfers heights and weights only; it does "
                "not select coefficients or apply loads to a frame. Hashes are not signatures.",
                "caption",
                wrap=True,
            )
        )
        self._setting_fields = True
        try:
            self._set_rows([[""] * 6])
        finally:
            self._setting_fields = False

    def rows(self) -> list[list[str]]:
        return [
            [
                self.levels_table.item(row, col).text()
                if self.levels_table.item(row, col) is not None
                else ""
                for col in range(6)
            ]
            for row in range(self.levels_table.rowCount())
        ]

    def _set_rows(self, rows: list[list[str]]) -> None:
        self.levels_table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for col, text in enumerate(values):
                self.levels_table.setItem(row, col, QTableWidgetItem(text))
        self.levels_table.setVerticalHeaderLabels(
            ["Roof" if row == len(rows) - 1 else f"Floor {row + 1}" for row in range(len(rows))]
        )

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
        self.add_level_button.setEnabled(idle)
        self.remove_level_button.setEnabled(idle)
        self.reference.setEnabled(idle)
        self.levels_table.setEnabled(idle)
        self.scope.setEnabled(idle)
        self.save_button.setEnabled(idle and self.current_run is not None)
        self.report_button.setEnabled(idle and self.current_run is not None)
        self.transfer_button.setEnabled(idle and self.current_run is not None)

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
        self.status.setText("Inputs changed. Review the allocation, confirm and recalculate.")

    def add_level(self) -> None:
        if self._external_busy:
            return
        rows = self.rows()
        if len(rows) >= 8:
            self.status.setText("At most eight levels are supported by this arithmetic.")
            return
        # Keep the former final row as the roof. A new blank floor precedes it.
        rows.insert(len(rows) - 1, [""] * 6)
        self._setting_fields = True
        try:
            self._set_rows(rows)
        finally:
            self._setting_fields = False
        self._edited()

    def remove_level(self) -> None:
        if self._external_busy:
            return
        selected = self.levels_table.currentRow()
        rows = self.rows()
        if len(rows) <= 1 or not 0 <= selected < len(rows):
            self.status.setText("Select a level to remove; at least one roof level is required.")
            return
        rows.pop(selected)
        self._setting_fields = True
        try:
            self._set_rows(rows)
        finally:
            self._setting_fields = False
        self._edited()

    def _parse_current(self) -> Any:
        return service.parse_seismic_weight_fields(
            self.reference.text(), self.rows(), self.scope.isChecked()
        )

    def start(self) -> None:
        if self._external_busy or not self._acknowledged:
            return
        self._clear_result()
        self.last_error = None
        try:
            data = self._parse_current()
            checked = service.validate_seismic_weight_run(service.run_seismic_weight(data))
            if checked.result.inputs != data:
                raise ValueError("Calculated weight does not match the current inputs")
            self.current_run = checked
            self.report_box.setPlainText(service.seismic_weight_report(checked))
            self.json_box.setPlainText(checked.model_dump_json(indent=2))
            self.status.setText(
                "Draft weights calculated only. NOT seismic analysis or building design."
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
                "clause": "SEISMIC WEIGHT UI (software contract)",
                "value": type(error).__name__,
                "limit": "valid explicit inputs and intact separate files",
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
            title="Seismic weight operation failed",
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
                "Discard seismic weight inputs?",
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
            self.reference.clear()
            self._set_rows([[""] * 6])
            self.scope.setChecked(False)
        finally:
            self._setting_fields = False
        self._dirty = False
        self.last_error = None
        self._clear_result()
        self.status.setText("New blank seismic weights. Nothing has run.")

    def open_dialog(self) -> None:
        if self._external_busy or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Open seismic weight inputs", "", "Seismic weight (*.weight.json);;JSON (*.json)"
        )
        if path:
            self.open_from(Path(path), confirmed=True)

    def open_from(self, path: Path, *, confirmed: bool = False) -> bool:
        if self._external_busy or (not confirmed and not self.confirm_discard()):
            return False
        try:
            reference, rows = service.open_seismic_weight_inputs(path)
            self._setting_fields = True
            try:
                self.reference.setText(reference)
                self._set_rows(rows)
                self.scope.setChecked(False)
            finally:
                self._setting_fields = False
            self._dirty = False
            self.last_error = None
            self._clear_result()
            self.status.setText("Inputs opened only. Review the allocation, confirm and rerun.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def _checked_current(self) -> Any:
        data = self._parse_current()
        checked = service.validate_seismic_weight_run(self.current_run)
        if checked.result.inputs != data:
            raise ValueError(
                "Current inputs no longer match the seismic-weight result; rerun required"
            )
        return checked

    def save_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save seismic weights to a NEW file",
            "",
            "Seismic weight (*.weight.json)",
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
            service.save_seismic_weight_result(path, checked)
            self._dirty = False
            self.last_error = None
            self.status.setText("Weights saved to a new file. Not seismic analysis.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def report_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export weight report to a NEW file",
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
            service.save_seismic_weight_report(path, checked)
            self.last_error = None
            self.status.setText("Weight report exported to a new file.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def copy_to_arithmetic(self, *, confirmed: bool = False) -> bool:
        if self._external_busy or self.current_run is None:
            return False
        try:
            checked = self._checked_current()
        except Exception as error:
            self._clear_result()
            self._exception(error, current_unchanged=False)
            return False
        try:
            target = self._arithmetic_target()
            if target._external_busy:
                raise ValueError("The force arithmetic workspace is busy")
            target_before = target.values()
            target_scope = target.scope.isChecked()
            target_result = target.current_run
            heights = ", ".join(str(level.height_m) for level in checked.result.inputs.levels)
            weights = ", ".join(str(level.seismic_weight_kn) for level in checked.result.levels)
            if not confirmed:
                answer = QMessageBox.question(
                    self,
                    "Review weights before copying?",
                    "Replace ONLY the heights and weights in the force-arithmetic calculator?\n\n"
                    f"Heights (m): {heights}\nWeights (kN): {weights}\n\n"
                    "These draft weights depend on your allocation and unverified code values. "
                    "They are NOT a seismic analysis. The other coefficients and source note "
                    "will not be selected or changed, and no frame load is created. "
                    "Save the weight result separately for its full provenance. Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return False
            # Nested modal event loops may process edits before the user accepts.
            if (
                self._external_busy
                or target._external_busy
                or self._checked_current() != checked
                or target.values() != target_before
                or target.scope.isChecked() != target_scope
                or target.current_run != target_result
            ):
                raise ValueError(
                    "The weight or target inputs changed during review; nothing was copied"
                )
            if (
                len(heights) > target.fields["heights_m"].maxLength()
                or len(weights) > target.fields["seismic_weights_kn"].maxLength()
                or any(level.seismic_weight_kn > 10_000_000 for level in checked.result.levels)
            ):
                raise ValueError(
                    "The level data exceed the force-arithmetic destination's software limits"
                )
            target.fields["heights_m"].setText(heights)
            target.fields["seismic_weights_kn"].setText(weights)
            # Even identical values must clear any previous target result and confirmation.
            target._edited()
            target.status.setText(
                "Reviewed draft heights/weights copied. Review the source note and remaining "
                "coefficients, confirm and recalculate; no frame loads were created."
            )
            self.last_error = None
            self.status.setText(
                "Heights and weights copied only. No frame load or analysis was created."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False
