"""Native input and results for an explicit one-way load-path arithmetic experiment."""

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
from struct_ai.services import engine_service

_GRID_FIELDS = ("x_bays", "y_bays", "storeys", "bay_x_m", "bay_y_m")


def _button(text: str, action: Callable[[], None]) -> QPushButton:
    control = QPushButton(text)
    control.setAccessibleName(text)
    control.clicked.connect(lambda _checked=False: action())
    return control


class SurfaceLoadsWidget(QWidget):
    """A separate statics calculation; it never changes the frame or building workspace."""

    def __init__(
        self, frame_fields: Callable[[], dict[str, str]], parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setAccessibleName("Experimental one-way surface load take-down")
        self._frame_fields = frame_fields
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
        layout.addWidget(label("One-way surface-load take-down", "hero", wrap=True))
        layout.addWidget(
            label(
                "EXPERIMENTAL UNFACTORED STATICS · NOT A SLAB OR BUILDING DESIGN",
                "subtitle",
                wrap=True,
            )
        )
        layout.addWidget(
            label(
                "Uniform rectangular centreline grid, fully loaded on every elevated level. "
                "Choose the actual one-way span: each panel is idealised as simply supported "
                "on two opposite beams, each receiving half its load. X-spanning panels load "
                "Y beams; Y-spanning panels load X beams. We do not infer slab behaviour. "
                "No two-way action, continuity, cantilevers, openings, walls or irregular "
                "pressures are represented. Verify the real load path independently.",
                "caption",
                wrap=True,
            )
        )
        self.form = QWidget()
        form_layout = QVBoxLayout(self.form)
        form_layout.setContentsMargins(0, 0, 0, 0)
        geometry = QGroupBox("Regular centreline grid")
        geometry.setAccessibleName("Surface load grid inputs")
        grid_layout = QFormLayout(geometry)
        grid_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        grid_layout.addRow(
            label("The ranges below are software bounds, not code limits.", "caption", wrap=True)
        )
        self.fields: dict[str, QLineEdit] = {}
        for key, caption, hint in (
            ("x_bays", "X bays", "Explicit whole number, 1 to 3"),
            ("y_bays", "Y bays", "Explicit whole number, 1 to 3"),
            ("storeys", "Elevated levels", "Explicit whole number, 1 to 4"),
            ("bay_x_m", "X bay spacing (m)", "Equal spacing, 1 to 12 m"),
            ("bay_y_m", "Y bay spacing (m)", "Equal spacing, 1 to 12 m"),
        ):
            self._add_field(grid_layout, key, caption, hint)
        self.copy_button = _button("Copy only grid text from frame", self.copy_grid)
        grid_layout.addRow(self.copy_button)
        grid_layout.addRow(
            label(
                "Optional: copy the five visible grid fields from Analysis; review them here. "
                "This grid-text copy transfers no pressures or loads.",
                "caption",
                wrap=True,
            )
        )
        form_layout.addWidget(geometry)
        pressures = QGroupBox("One-way panel direction and pressures")
        pressures.setAccessibleName("Surface load direction and level pressures")
        pressure_layout = QFormLayout(pressures)
        pressure_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        pressure_layout.addRow(
            label(
                "One uniform pressure per level, bottom to roof, as comma-separated values. "
                "Enter dead and imposed separately in kN/m², including explicit zeros. "
                "Each pressure must be 0 to 100; this is a software bound, not a code value. "
                "Supply the intended panel pressure components; no slab weight or finishes "
                "are added. Beam/column weight and wall loads require separate treatment. "
                "Avoid double counting.",
                "caption",
                wrap=True,
            )
        )
        self.direction = QComboBox()
        self.direction.setAccessibleName("One-way panel span direction")
        self.direction.addItem("Choose X or Y", "")
        self.direction.addItem("X (loads Y beams)", "X")
        self.direction.addItem("Y (loads X beams)", "Y")
        self.direction.currentIndexChanged.connect(self._edited)
        pressure_layout.addRow("Panel span direction", self.direction)
        self._add_field(
            pressure_layout,
            "dead_kn_m2",
            "Dead (kN/m²)",
            "Bottom to roof; one per level, include 0",
        )
        self._add_field(
            pressure_layout,
            "imposed_kn_m2",
            "Imposed (kN/m²)",
            "Bottom to roof; one per level, include 0",
        )
        form_layout.addWidget(pressures)
        layout.addWidget(self.form)
        layout.addWidget(
            label(
                "Loads are unfactored and separate. There is no code load catalogue, "
                "load combination, seismic weight or automatic frame transfer. The uniform "
                "frame inputs cannot represent edge/interior and per-level differences. "
                "A separate, explicit snapshot mode on Analysis can solve one component. "
                "Results are not a slab design or building approval.",
                "caption",
                wrap=True,
            )
        )
        self.scope = QCheckBox("I confirm the one-way panel load-path assumptions")
        self.scope.setAccessibleName("Confirm one-way surface load assumptions and limitations")
        self.scope.toggled.connect(self._edited)
        layout.addWidget(self.scope)
        actions = QHBoxLayout()
        self.run_button = _button("Calculate take-down", self.start)
        self.run_button.setProperty("primary", True)
        self.new_button = _button("New take-down", self.new_takedown)
        self.open_button = _button("Open take-down inputs…", self.open_dialog)
        actions.addWidget(self.run_button)
        actions.addWidget(self.new_button)
        actions.addStretch()
        layout.addLayout(actions)
        open_row = QHBoxLayout()
        open_row.addWidget(self.open_button)
        open_row.addStretch()
        layout.addLayout(open_row)
        self.status = label(
            "Enter explicit inputs and confirm the assumptions. Nothing has run.",
            "caption",
            wrap=True,
        )
        layout.addWidget(self.status)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName("One-way surface load results")
        self.report_box = QPlainTextEdit()
        self.report_box.setReadOnly(True)
        self.report_box.setAccessibleName("Surface loads and force balance report")
        self.json_box = QPlainTextEdit()
        self.json_box.setReadOnly(True)
        self.json_box.setAccessibleName("Complete surface load result JSON and integrity hash")
        self.tabs.addTab(self.report_box, "Readable result")
        self.tabs.addTab(self.json_box, "Full JSON")
        self.tabs.setMinimumHeight(300)
        layout.addWidget(self.tabs)
        exports = QHBoxLayout()
        self.save_button = _button("Save load JSON…", self.save_dialog)
        self.report_button = _button("Export load report…", self.report_dialog)
        exports.addWidget(self.save_button)
        exports.addWidget(self.report_button)
        exports.addStretch()
        layout.addLayout(exports)
        layout.addWidget(
            label(
                "Separate evidence files are new-only. Reopening restores inputs only, "
                "clears confirmation and requires a fresh run. A hash detects changes, "
                "but is not a signature or engineering approval.",
                "caption",
                wrap=True,
            )
        )

    def _add_field(self, form: QFormLayout, key: str, caption: str, hint: str) -> None:
        control = QLineEdit()
        control.setAccessibleName(caption)
        control.setPlaceholderText(hint)
        control.setToolTip(hint + "; software limits are not code rules")
        control.setMaxLength(160)
        control.textChanged.connect(self._edited)
        self.fields[key] = control
        form.addRow(caption, control)

    def values(self) -> dict[str, str]:
        return {
            **{key: field.text() for key, field in self.fields.items()},
            "span_direction": self.direction.currentData(),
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
        self.copy_button.setEnabled(idle)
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
        # Scope approval applies to the inputs that were reviewed, not later edits.
        if self.sender() is not self.scope and self.scope.isChecked():
            self._setting_fields = True
            try:
                self.scope.setChecked(False)
            finally:
                self._setting_fields = False
        self._dirty = True
        self._clear_result()
        self.status.setText(
            "Inputs or confirmation changed. Review and rerun; no result is current."
        )

    def start(self) -> None:
        if self._external_busy or not self._acknowledged:
            return
        self._clear_result()
        self.last_error = None
        try:
            inputs = engine_service.parse_surface_load_fields(self.values(), self.scope.isChecked())
            checked = engine_service.validate_surface_load_run(
                engine_service.run_surface_load_takedown(inputs)
            )
            if checked.result.inputs != inputs:
                raise ValueError("Take-down result does not match the current explicit inputs")
            text = engine_service.surface_load_report(checked)
            self.current_run = checked
            self.report_box.setPlainText(text)
            self.json_box.setPlainText(checked.model_dump_json(indent=2))
            self.status.setText(
                "Unfactored take-down calculated and balanced. Not applied to the frame; "
                "not a slab, seismic or building design."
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
                "clause": "ONE-WAY SURFACE LOAD UI (software contract)",
                "value": type(error).__name__,
                "limit": "explicit inputs and intact, separate result files",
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
            title="Surface load operation failed",
            headline=(
                "Operation failed; current inputs and result are unchanged"
                if current_unchanged
                else "No result was published"
            ),
        )
        self.error_dialog.open()

    def confirm_discard(self) -> bool:
        if not self._dirty:
            return True
        answer = QMessageBox.question(
            self,
            "Discard surface take-down inputs?",
            "These inputs may not be saved. Save a completed take-down JSON to keep them, "
            "or discard them. The frame and section workspaces are separate.",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return answer == QMessageBox.StandardButton.Discard

    def copy_grid(self, *, confirmed: bool = False) -> bool:
        if self._external_busy:
            return False
        try:
            source = self._frame_fields()
            if not isinstance(source, dict) or any(
                not isinstance(source.get(key), str) or not source[key].strip()
                for key in _GRID_FIELDS
            ):
                self.status.setText("Enter all five frame grid fields first; nothing was copied.")
                return False
            old = {key: self.fields[key].text() for key in _GRID_FIELDS}
            new = {key: source[key] for key in _GRID_FIELDS}
            if old == new:
                self.status.setText("Grid text already matches the frame; nothing was changed.")
                return True
            if any(old.values()) and not confirmed:
                answer = QMessageBox.question(
                    self,
                    "Replace surface grid text?",
                    "Replace these five grid fields with the visible frame grid text? "
                    "Pressures and direction will not be changed. Review every value here.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return False
            for key, text in new.items():
                self.fields[key].setText(text)
            self.status.setText(
                "Only grid text copied from the frame. Review inputs and confirm the assumptions."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False

    def new_takedown(self) -> None:
        if self._external_busy or not self.confirm_discard():
            return
        self._setting_fields = True
        try:
            for field in self.fields.values():
                field.clear()
            self.direction.setCurrentIndex(0)
            self.scope.setChecked(False)
        finally:
            self._setting_fields = False
        self._dirty = False
        self.last_error = None
        self._clear_result()
        self.status.setText("New blank take-down. Nothing has run.")

    def open_dialog(self) -> None:
        if self._external_busy or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open surface take-down inputs",
            "",
            "Surface result (*.surface.json);;JSON (*.json)",
        )
        if path:
            self.open_from(Path(path), confirmed=True)

    def open_from(self, path: Path, *, confirmed: bool = False) -> bool:
        if self._external_busy or (not confirmed and not self.confirm_discard()):
            return False
        try:
            fields = engine_service.open_surface_load_inputs(path)
            index = self.direction.findData(fields["span_direction"])
            if index < 1:
                raise ValueError("Saved panel direction is unavailable")
            self._setting_fields = True
            try:
                for key, control in self.fields.items():
                    control.setText(fields[key])
                self.direction.setCurrentIndex(index)
                self.scope.setChecked(False)
            finally:
                self._setting_fields = False
            self._dirty = False
            self.last_error = None
            self._clear_result()
            self.status.setText("Inputs opened only. Review, confirm the assumptions, and rerun.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def _checked_current(self) -> Any:
        """Defend export even if an out-of-band edit suppressed Qt's change signal."""
        inputs = engine_service.parse_surface_load_fields(self.values(), self.scope.isChecked())
        checked = engine_service.validate_surface_load_run(self.current_run)
        if checked.result.inputs != inputs:
            raise InputOutOfRange(
                "Current inputs do not match the displayed result; rerun required.",
                clause="ONE-WAY SURFACE LOAD UI (software contract)",
                value="inputs changed after calculation",
                limit="reviewed inputs and matching current result",
            )
        return checked

    def frame_snapshot(self) -> Any:
        """Provide only a matching current result after an explicit frame attachment action."""
        if self.current_run is None:
            raise InputOutOfRange(
                "Calculate and review a current surface take-down first.",
                clause="ONE-WAY SURFACE SNAPSHOT (software contract)",
                value="no current take-down result",
                limit="an intact result matching the currently confirmed inputs",
            )
        return self._checked_current()

    def save_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save take-down result to a NEW file",
            "",
            "Surface result (*.surface.json)",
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
            engine_service.save_surface_load_result(path, checked)
            self._dirty = False
            self.last_error = None
            self.status.setText("Take-down saved to a new file. Not a building design.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def report_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export take-down report to a NEW file",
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
            engine_service.save_surface_load_report(path, checked)
            self.last_error = None
            self.status.setText("Take-down report exported to a new file.")
            return True
        except Exception as error:
            self._exception(error)
            return False
