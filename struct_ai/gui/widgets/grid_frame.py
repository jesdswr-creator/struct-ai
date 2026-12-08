"""Native, explicitly scoped regular-grid mechanics experiment; not a building workspace."""

from __future__ import annotations

import traceback
from pathlib import Path
from typing import Any

from PySide6.QtCore import Signal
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
    QProgressBar,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from struct_ai.exceptions import EngineeringError
from struct_ai.gui.widgets.error_dialog import ErrorDialog
from struct_ai.gui.widgets.primitives import label
from struct_ai.gui.workers.frame_worker import FrameWorker
from struct_ai.services import engine_service


def _button(text: str, handler: Any) -> QPushButton:
    control = QPushButton(text)
    control.setAccessibleName(text)
    control.clicked.connect(lambda _checked=False: handler())
    return control


class GridFrameWidget(QWidget):
    """One or two explicit static cases; no PDF facts or section forces are auto-copied."""

    busy_changed = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Experimental regular 3D frame analysis")
        self.worker: FrameWorker | None = None
        self.current_run: Any | None = None
        self.error_dialog: ErrorDialog | None = None
        self.last_error: tuple[dict[str, Any], str] | None = None
        self._external_busy = False
        self._acknowledged = False
        self._closing = False
        self._setting_fields = False
        self._dirty = False
        self._revision = 0
        self._started_revision = -1
        self._build()
        self._controls()

    @property
    def running(self) -> bool:
        return self.worker is not None and self.worker.running

    @property
    def dirty(self) -> bool:
        return self._dirty

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(label("Experimental 3D regular-frame analysis", "hero", wrap=True))
        layout.addWidget(
            label(
                "MECHANICS EXPERIMENT ONLY · NOT A BUILDING DESIGN · NOT FOR CONSTRUCTION",
                "subtitle",
                wrap=True,
            )
        )
        layout.addWidget(
            label(
                "One uniform rectangular grid with fixed bases and rigid centreline joints. "
                "Enter every value, including zeros. The same joint force applies at every "
                "elevated joint and line load to all beams in that direction on every level. "
                "No self-weight, slab loads, soil, code combinations, wind or earthquake is added. "
                "No diaphragm, P-delta, cracking, code checks or detailing. Optionally compare "
                "two cases, solve one manual combination, or apply a separately prescribed "
                "lateral-force pattern. None provides code seismic loading. Component extrema "
                "are not simultaneous forces or design envelopes. Do not use this model "
                "for a building design.",
                "caption",
                wrap=True,
            )
        )
        self.form = QWidget()
        form_layout = QVBoxLayout(self.form)
        form_layout.setContentsMargins(0, 0, 0, 0)
        self.fields: dict[str, QLineEdit] = {}
        current_group = ""
        group_layout: QFormLayout | None = None
        for field in engine_service.grid_frame_fields():
            if field.group != current_group:
                current_group = field.group
                group = QGroupBox(current_group)
                group.setAccessibleName(current_group + " frame inputs")
                group_layout = QFormLayout(group)
                group_layout.setFieldGrowthPolicy(
                    QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
                )
                form_layout.addWidget(group)
            assert group_layout is not None
            control = QLineEdit()
            control.setAccessibleName(field.label)
            control.setPlaceholderText(field.hint)
            control.setToolTip(
                field.hint + "; numerical range is a software limit, not a code limit"
            )
            control.setMaxLength(80)
            control.textChanged.connect(self._edited)
            self.fields[field.key] = control
            group_layout.addRow(field.label, control)
        self.case_b_enabled = QCheckBox("Compare a second explicit load case (experimental)")
        self.case_b_enabled.setAccessibleName("Enable second explicit frame load case")
        form_layout.addWidget(self.case_b_enabled)
        self.case_b_group = QGroupBox("Case B — separate loads on the same model")
        self.case_b_group.setAccessibleName("Case B frame load inputs")
        case_b_layout = QFormLayout(self.case_b_group)
        case_b_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        case_b_layout.addRow(
            label(
                "Enter all five values, including zeros. Cases are solved separately; "
                "component extrema are not simultaneous or code-combination forces.",
                "caption",
                wrap=True,
            )
        )
        self.case_b_fields: dict[str, QLineEdit] = {}
        for field in engine_service.grid_frame_case_b_fields():
            control = QLineEdit()
            control.setAccessibleName("Case B " + field.label)
            control.setPlaceholderText(field.hint)
            control.setToolTip(field.hint + "; required explicitly for case B")
            control.setMaxLength(80)
            control.textChanged.connect(self._edited)
            self.case_b_fields[field.key] = control
            case_b_layout.addRow(field.label, control)
        self.case_b_group.setVisible(False)
        form_layout.addWidget(self.case_b_group)
        self.combination_enabled = QCheckBox("Solve one manually factored combination")
        self.combination_enabled.setAccessibleName("Enable manual frame load combination")
        self.combination_enabled.setVisible(False)
        form_layout.addWidget(self.combination_enabled)
        self.combination_group = QGroupBox("Manual combination — factor A * A + factor B * B")
        self.combination_group.setAccessibleName("Manual frame combination factors")
        combination_layout = QFormLayout(self.combination_group)
        combination_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        combination_layout.addRow(
            label(
                "Enter both signed factors, including zero. No code factors or required cases "
                "are supplied. The solved cut vector is concurrent at each location; "
                "separate extrema are not a concurrent vector or a design envelope.",
                "caption",
                wrap=True,
            )
        )
        self.factor_fields: dict[str, QLineEdit] = {}
        for key, caption in (("factor_a", "Factor for case A"), ("factor_b", "Factor for case B")):
            control = QLineEdit()
            control.setAccessibleName(caption)
            control.setPlaceholderText("Signed factor, -10 to 10; enter 0 explicitly if unused")
            control.setMaxLength(80)
            control.textChanged.connect(self._edited)
            self.factor_fields[key] = control
            combination_layout.addRow(caption, control)
        self.combination_group.setVisible(False)
        form_layout.addWidget(self.combination_group)
        self.lateral_enabled = QCheckBox("Apply a manually prescribed lateral-force pattern")
        self.lateral_enabled.setAccessibleName("Enable prescribed lateral force experiment")
        form_layout.addWidget(self.lateral_enabled)
        self.lateral_group = QGroupBox("Prescribed lateral-force mechanics — not seismic design")
        self.lateral_group.setAccessibleName("Prescribed lateral force inputs")
        lateral_layout = QFormLayout(self.lateral_group)
        lateral_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        lateral_layout.addRow(
            label(
                "Enter the signed total force, direction, manual offset, exponent and each "
                "storey weight. A chosen linear joint-force pattern is added to case A. "
                "Positive offset is +Y for X force and +X for Y force. No earthquake spectrum, "
                "code forces or eccentricity, diaphragm or code drift check is provided. "
                "Cannot be combined with case B in this mode.",
                "caption",
                wrap=True,
            )
        )
        self.lateral_direction = QComboBox()
        self.lateral_direction.setAccessibleName("Prescribed lateral direction")
        self.lateral_direction.addItem("Select direction", "")
        self.lateral_direction.addItem("Global X", "X")
        self.lateral_direction.addItem("Global Y", "Y")
        self.lateral_direction.currentIndexChanged.connect(self._edited)
        lateral_layout.addRow("Direction", self.lateral_direction)
        self.lateral_fields: dict[str, QLineEdit] = {}
        for key, caption, hint in (
            (
                "signed_total_force_kn",
                "Signed total force (kN)",
                "Manual total force, -100000 to 100000",
            ),
            ("eccentricity_m", "Manual offset (m)", "Signed offset; explicit 0 if centred"),
            ("height_exponent", "Chosen height exponent", "Manual exponent from 0 to 4"),
            (
                "storey_weights_kn",
                "Storey weights (kN)",
                "Comma-separated, bottom to top; include zeros",
            ),
        ):
            control = QLineEdit()
            control.setAccessibleName(caption)
            control.setPlaceholderText(hint)
            control.setMaxLength(160)
            control.textChanged.connect(self._edited)
            self.lateral_fields[key] = control
            lateral_layout.addRow(caption, control)
        self.lateral_group.setVisible(False)
        form_layout.addWidget(self.lateral_group)
        self.case_b_enabled.toggled.connect(self._case_b_toggled)
        self.combination_enabled.toggled.connect(self._combination_toggled)
        self.lateral_enabled.toggled.connect(self._lateral_toggled)
        self.scope = QCheckBox(
            "I understand this is a restricted elastic experiment, not a building design."
        )
        self.scope.setAccessibleName("Confirm experimental frame limitations")
        self.scope.toggled.connect(self._edited)
        form_layout.addWidget(self.scope)
        layout.addWidget(self.form)
        controls = QHBoxLayout()
        self.run_button = _button("Run experimental frame", self.start)
        self.run_button.setProperty("primary", True)
        self.cancel_button = _button("Cancel frame run", self.cancel)
        self.new_button = _button("New frame", self.new_frame)
        self.open_button = _button("Open frame inputs…", self.open_dialog)
        for control in (self.run_button, self.cancel_button, self.new_button, self.open_button):
            controls.addWidget(control)
        layout.addLayout(controls)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Experimental frame analysis progress")
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)
        self.status = label(
            "Enter explicit inputs and confirm the limitations. Nothing has run.",
            "caption",
            wrap=True,
        )
        layout.addWidget(self.status)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName("Experimental frame results")
        self.report_box = QPlainTextEdit()
        self.report_box.setReadOnly(True)
        self.report_box.setAccessibleName(
            "Frame mechanics report including per-case stations and component extrema"
        )
        self.json_box = QPlainTextEdit()
        self.json_box.setReadOnly(True)
        self.json_box.setAccessibleName("Complete frame result JSON and integrity hash")
        self.tabs.addTab(self.report_box, "Readable result")
        self.tabs.addTab(self.json_box, "Full JSON")
        self.tabs.setMinimumHeight(340)
        layout.addWidget(self.tabs)
        exports = QHBoxLayout()
        self.save_button = _button("Save frame result JSON…", self.save_dialog)
        self.report_button = _button("Export readable frame result…", self.report_dialog)
        exports.addWidget(self.save_button)
        exports.addWidget(self.report_button)
        exports.addStretch()
        layout.addLayout(exports)
        layout.addWidget(
            label(
                "Saved result files are separate from section workspaces. Opening one restores "
                "inputs only: review, confirm the scope again and rerun. Existing files "
                "are never overwritten.",
                "caption",
                wrap=True,
            )
        )

    def values(self) -> dict[str, str]:
        return {key: field.text() for key, field in self.fields.items()}

    def case_b_values(self) -> dict[str, str]:
        return {key: field.text() for key, field in self.case_b_fields.items()}

    def factor_values(self) -> dict[str, str]:
        return {key: field.text() for key, field in self.factor_fields.items()}

    def lateral_values(self) -> dict[str, str]:
        return {
            "direction": self.lateral_direction.currentData(),
            **{key: field.text() for key, field in self.lateral_fields.items()},
        }

    def _case_b_toggled(self, enabled: bool) -> None:
        if enabled:
            self.lateral_enabled.setChecked(False)
        self.case_b_group.setVisible(enabled)
        self.combination_enabled.setVisible(enabled)
        if not enabled:
            self.combination_enabled.setChecked(False)
        self.combination_group.setVisible(enabled and self.combination_enabled.isChecked())
        self._edited()

    def _combination_toggled(self, enabled: bool) -> None:
        self.combination_group.setVisible(enabled and self.case_b_enabled.isChecked())
        self._edited()

    def _lateral_toggled(self, enabled: bool) -> None:
        if enabled:
            self.case_b_enabled.setChecked(False)
        self.lateral_group.setVisible(enabled)
        self._edited()

    def _parse_current_inputs(self) -> Any:
        if self.lateral_enabled.isChecked():
            return engine_service.parse_prescribed_lateral_fields(
                self.values(), self.lateral_values(), self.scope.isChecked()
            )
        if self.case_b_enabled.isChecked() and self.combination_enabled.isChecked():
            return engine_service.parse_grid_frame_combination_fields(
                self.values(), self.case_b_values(), self.factor_values(), self.scope.isChecked()
            )
        if self.case_b_enabled.isChecked():
            return engine_service.parse_grid_frame_pair_fields(
                self.values(), self.case_b_values(), self.scope.isChecked()
            )
        return engine_service.parse_grid_frame_fields(self.values(), self.scope.isChecked())

    def set_external_busy(self, busy: bool) -> None:
        self._external_busy = busy
        self._controls()

    def set_acknowledged(self, acknowledged: bool) -> None:
        self._acknowledged = acknowledged
        self._controls()

    def _controls(self) -> None:
        running = self.running
        idle = not running and not self._external_busy and not self._closing
        self.form.setEnabled(not running and not self._closing)
        self.run_button.setEnabled(idle and self._acknowledged)
        self.new_button.setEnabled(idle)
        self.open_button.setEnabled(idle)
        self.cancel_button.setVisible(running)
        self.cancel_button.setEnabled(running)
        self.progress.setVisible(running)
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
        self._revision += 1
        self._dirty = True
        self._clear_result()
        self.status.setText(
            "Inputs or scope changed. Previous frame result discarded; rerun required."
        )

    def start(self) -> None:
        if self.running or self._external_busy or self._closing or not self._acknowledged:
            return
        try:
            inputs = self._parse_current_inputs()
            if self.worker is not None:
                self.worker.close()
                self.worker.deleteLater()
            self._clear_result()
            self.last_error = None
            self._started_revision = self._revision
            worker = FrameWorker(inputs, self)
            self.worker = worker
            worker.progressed.connect(self.status.setText)
            worker.succeeded.connect(self._receive)
            worker.failed.connect(self._failed)
            worker.cancelled.connect(self._cancelled)
            worker.finished.connect(self._finished)
            worker.start()
            self.status.setText("Starting isolated experimental frame analysis…")
            self.busy_changed.emit(True)
            self._controls()
        except Exception as error:
            self._exception(error)
            self.busy_changed.emit(False)
            self._controls()

    def cancel(self) -> None:
        if self.worker is not None and self.worker.running:
            self.worker.cancel()
            self.status.setText("Cancelling and cleaning up the isolated frame solver…")

    def _receive(self, run: Any) -> None:
        try:
            if self._revision != self._started_revision:
                raise ValueError("Inputs changed during the run; the late result was discarded")
            checked = engine_service.validate_grid_frame_run(run)
            inputs = self._parse_current_inputs()
            if inputs != checked.result.inputs:
                raise ValueError("Returned frame result does not match the current inputs")
            report = engine_service.grid_frame_report(checked)
            self.current_run = checked
            self.report_box.setPlainText(report)
            self.json_box.setPlainText(checked.model_dump_json(indent=2))
            self.status.setText(
                "Experimental analysis complete; six equilibrium residuals checked for each case. "
                "Extrema are not simultaneous design forces. NOT a building or code result."
            )
        except Exception as error:
            self._clear_result()
            self._exception(error)

    def _failed(self, error: dict[str, Any], technical: str, *, clear_result: bool = True) -> None:
        if clear_result:
            self._clear_result()
        self.last_error = error, technical
        self.status.setText(
            "Frame operation failed; no result published."
            if clear_result
            else "Frame operation failed. Existing result, if any, is unchanged."
        )
        if not self._closing:
            self.error_dialog = ErrorDialog(
                error, technical, self, title="Experimental frame failed"
            )
            self.error_dialog.open()

    def _exception(self, error: Exception) -> None:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "EXPERIMENTAL FRAME UI (software constraint)",
                "value": type(error).__name__,
                "limit": "valid inputs and intact isolated result",
            }
        )
        self._failed(details, traceback.format_exc(), clear_result=False)

    def _cancelled(self, message: str) -> None:
        self._clear_result()
        self.status.setText(message)

    def _finished(self) -> None:
        self._controls()
        self.busy_changed.emit(False)

    def confirm_discard(self) -> bool:
        if not self._dirty:
            return True
        result = QMessageBox.question(
            self,
            "Discard experimental frame inputs?",
            "These frame inputs may not be saved. Save a completed result JSON to keep them, "
            "or discard the inputs. This does not affect the section workspace.",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return result == QMessageBox.StandardButton.Discard

    def new_frame(self) -> None:
        if self.running or self._external_busy or not self.confirm_discard():
            return
        self._setting_fields = True
        try:
            for field in (
                *self.fields.values(),
                *self.case_b_fields.values(),
                *self.factor_fields.values(),
                *self.lateral_fields.values(),
            ):
                field.clear()
            self.lateral_direction.setCurrentIndex(0)
            self.lateral_enabled.setChecked(False)
            self.combination_enabled.setChecked(False)
            self.case_b_enabled.setChecked(False)
            self.scope.setChecked(False)
        finally:
            self._setting_fields = False
        self._revision += 1
        self._dirty = False
        self._clear_result()
        self.status.setText("New blank experimental frame. Nothing has run.")

    def open_dialog(self) -> None:
        if self.running or self._external_busy or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Open frame result inputs", "", "Frame result (*.frame.json);;JSON (*.json)"
        )
        if path:
            self.open_from(Path(path), confirmed=True)

    def open_from(self, path: Path, *, confirmed: bool = False) -> bool:
        if self.running or self._external_busy or (not confirmed and not self.confirm_discard()):
            return False
        try:
            inputs = engine_service.open_grid_frame_inputs(path)
            fields, case_b = engine_service.grid_frame_fields_for_open(inputs)
            factors = engine_service.grid_frame_factors_for_open(inputs)
            lateral = engine_service.grid_frame_lateral_fields_for_open(inputs)
            self._setting_fields = True
            try:
                for key, text in fields.items():
                    self.fields[key].setText(text)
                for key, field in self.case_b_fields.items():
                    field.setText(case_b[key] if case_b is not None else "")
                for key, field in self.factor_fields.items():
                    field.setText(factors[key] if factors is not None else "")
                for key, field in self.lateral_fields.items():
                    field.setText(lateral[key] if lateral is not None else "")
                direction = lateral["direction"] if lateral is not None else ""
                self.lateral_direction.setCurrentIndex(self.lateral_direction.findData(direction))
                self.lateral_enabled.setChecked(False)
                self.case_b_enabled.setChecked(case_b is not None)
                self.combination_enabled.setChecked(factors is not None)
                self.lateral_enabled.setChecked(lateral is not None)
                self.scope.setChecked(False)
            finally:
                self._setting_fields = False
            self._revision += 1
            self._dirty = False
            self._clear_result()
            self.status.setText("Inputs opened only. Review, confirm the scope again, and rerun.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def save_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save frame result to a NEW file",
            "",
            "Frame result (*.frame.json)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.save_to(Path(path))

    def save_to(self, path: Path) -> bool:
        if self.running or self.current_run is None or self._external_busy:
            return False
        try:
            engine_service.save_grid_frame_result(path, self.current_run)
            self._dirty = False
            self.status.setText("Frame result saved to a new file. Not a building design.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def report_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export readable frame result to a NEW file",
            "",
            "Text (*.txt)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.report_to(Path(path))

    def report_to(self, path: Path) -> bool:
        if self.running or self.current_run is None or self._external_busy:
            return False
        try:
            engine_service.save_grid_frame_report(path, self.current_run)
            self.status.setText("Readable experimental result exported to a new file.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def resume_after_failed_shutdown(self, *, task_cancelled: bool = False) -> None:
        self._closing = False
        if task_cancelled:
            self._cancelled("Frame run cancelled during attempted close; no result published.")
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
