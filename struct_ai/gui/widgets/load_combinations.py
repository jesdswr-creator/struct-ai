"""Native one-location M5 factor form; not a load generator or building-analysis page."""

from __future__ import annotations

import traceback
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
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

from struct_ai.design.load_combination_models import LoadCombinationRun
from struct_ai.exceptions import EngineeringError
from struct_ai.gui.widgets.error_dialog import ErrorDialog
from struct_ai.gui.widgets.primitives import label
from struct_ai.services import engine_service

_COMPONENTS = (
    ("fx_kn", "Fx (kN)"),
    ("fy_kn", "Fy (kN)"),
    ("fz_kn", "Fz (kN)"),
    ("mx_kn_m", "Mx (kN·m)"),
    ("my_kn_m", "My (kN·m)"),
    ("mz_kn_m", "Mz (kN·m)"),
)
_DIRECTIONS = ("X_POSITIVE", "X_NEGATIVE", "Y_POSITIVE", "Y_NEGATIVE")


def _action_group(title: str, parent: QWidget) -> tuple[QGroupBox, dict[str, QLineEdit]]:
    """Create six blank signed global response fields; blank never means zero."""
    group = QGroupBox(title, parent)
    group.setAccessibleName(title + " unfactored action effects")
    layout = QGridLayout(group)
    fields: dict[str, QLineEdit] = {}
    for index, (key, caption) in enumerate(_COMPONENTS):
        row, col = divmod(index, 2)
        control = QLineEdit()
        control.setAccessibleName(f"{title} {caption}")
        control.setPlaceholderText("Required; enter 0 explicitly when applicable")
        control.setMaxLength(80)
        control.textChanged.connect(lambda _text: parent.edited.emit())
        fields[key] = control
        layout.addWidget(label(caption), row, col * 2)
        layout.addWidget(control, row, col * 2 + 1)
    return group, fields


class LateralCaseRow(QWidget):
    """One explicitly named wind or earthquake response case at one target location."""

    edited = Signal()
    remove_requested = Signal(object)

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAccessibleName("Additional explicit lateral load-effect case")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        heading = QHBoxLayout()
        self.case_id = QLineEdit()
        self.case_id.setAccessibleName("Lateral case identifier")
        self.case_id.setPlaceholderText("Unique case identifier")
        self.case_id.setMaxLength(120)
        self.kind = QComboBox()
        self.kind.setAccessibleName("Lateral case action kind")
        self.kind.addItem("Select wind or earthquake…", "")
        self.kind.addItem("Wind", "WIND")
        self.kind.addItem("Earthquake", "EARTHQUAKE")
        self.direction = QComboBox()
        self.direction.setAccessibleName("Lateral case global direction")
        self.direction.addItem("Select signed global direction…", "")
        for direction in _DIRECTIONS:
            self.direction.addItem(direction.replace("_", " "), direction)
        self.remove_button = QPushButton("Remove case")
        self.remove_button.setAccessibleName("Remove this lateral case row")
        self.remove_button.clicked.connect(lambda: self.remove_requested.emit(self))
        heading.addWidget(self.case_id, 2)
        heading.addWidget(self.kind, 1)
        heading.addWidget(self.direction, 1)
        heading.addWidget(self.remove_button)
        layout.addLayout(heading)
        self.fields: dict[str, QLineEdit] = {}
        grid = QGridLayout()
        for index, (key, caption) in enumerate(_COMPONENTS):
            row, col = divmod(index, 2)
            control = QLineEdit()
            control.setAccessibleName(f"Lateral {caption}")
            control.setPlaceholderText("Required; enter 0 explicitly when applicable")
            control.setMaxLength(80)
            control.textChanged.connect(lambda _text: self.edited.emit())
            self.fields[key] = control
            grid.addWidget(label(caption), row, col * 2)
            grid.addWidget(control, row, col * 2 + 1)
        layout.addLayout(grid)
        self.case_id.textChanged.connect(lambda _text: self.edited.emit())
        self.kind.currentIndexChanged.connect(lambda _index: self.edited.emit())
        self.direction.currentIndexChanged.connect(lambda _index: self.edited.emit())

    def values(self) -> dict[str, str]:
        """Return exactly the currently visible text and explicit case choices."""
        return {
            "case_id": self.case_id.text(),
            "action_kind": self.kind.currentData(),
            "direction": self.direction.currentData(),
            **{key: field.text() for key, field in self.fields.items()},
        }


class LoadCombinationWidget(QWidget):
    """Expose the bounded M5 arithmetic in the desktop without implying design completion."""

    edited = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Draft ULS load-effect combinations")
        self.current_run: LoadCombinationRun | None = None
        self.error_dialog: ErrorDialog | None = None
        self.lateral_rows: list[LateralCaseRow] = []
        self._loading = False
        self._dirty = False
        self._result_exported = False
        self.edited.connect(self._invalidate)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(label("Draft ULS load-effect combinations", "hero", wrap=True))
        self.scope_notice = label(
            "This applies unverified IS 456:2000 Table 18 draft factors to externally "
            "established, characteristic/unfactored response effects at ONE named global "
            "location. It does not generate gravity, wind or seismic loads, analyze a frame, "
            "or design a building. The experimental frame is not connected to this form.",
            "caption",
            wrap=True,
        )
        layout.addWidget(self.scope_notice)
        layout.addWidget(
            label(
                "Source: IS 456:2000 36.4.2 / Table 18, public Internet Archive OCR; "
                "unverified, amendments/current applicability not established. "
                "Current-amended-code requests remain blocked.",
                "muted",
                wrap=True,
            )
        )
        identity = QGroupBox("Calculation and response location")
        identity.setAccessibleName("Load-combination calculation identity inputs")
        identity_form = QFormLayout(identity)
        self.calculation_label = QLineEdit()
        self.calculation_label.setAccessibleName("Load-combination calculation label")
        self.calculation_label.setPlaceholderText("Required descriptive reference")
        self.calculation_label.setMaxLength(120)
        self.location_id = QLineEdit()
        self.location_id.setAccessibleName("Single response location identifier")
        self.location_id.setPlaceholderText("Required node/response-point ID")
        self.location_id.setMaxLength(160)
        self.calculation_label.textChanged.connect(self._invalidate)
        self.location_id.textChanged.connect(self._invalidate)
        identity_form.addRow("Calculation label", self.calculation_label)
        identity_form.addRow("One response location", self.location_id)
        identity_form.addRow(
            "Action basis",
            label("Characteristic, unfactored global XYZ forces/moments only", wrap=True),
        )
        layout.addWidget(identity)
        dead_group, self.dead_fields = _action_group("DEAD · gravity", self)
        imposed_group, self.imposed_fields = _action_group("IMPOSED · gravity", self)
        layout.addWidget(dead_group)
        layout.addWidget(imposed_group)
        lateral_group = QGroupBox("Optional explicit wind / earthquake response cases")
        lateral_group.setAccessibleName("Optional explicit lateral response cases")
        lateral_layout = QVBoxLayout(lateral_group)
        lateral_layout.addWidget(
            label(
                "Each case is separate; at most one case per type and signed X/Y direction. "
                "No orthogonal combinations are generated. Add no case unless the action "
                "effects are externally available and independently established.",
                "caption",
                wrap=True,
            )
        )
        self.lateral_rows_layout = QVBoxLayout()
        lateral_layout.addLayout(self.lateral_rows_layout)
        self.add_lateral_button = QPushButton("Add explicit lateral case")
        self.add_lateral_button.setAccessibleName("Add explicit wind or earthquake case")
        self.add_lateral_button.clicked.connect(self.add_lateral_case)
        lateral_layout.addWidget(self.add_lateral_button)
        layout.addWidget(lateral_group)
        confirmations = QVBoxLayout()
        self.acknowledge = QCheckBox("I acknowledge the factors are unverified.")
        self.acknowledge.setAccessibleName(
            "Acknowledge that the public-source factors are unverified and are not current-code "
            "approval"
        )
        self.acknowledge.setToolTip(
            "These public-source factors are unverified and do not establish current-code approval."
        )
        self.linear_confirm = QCheckBox("I confirm a common basis and valid superposition.")
        self.linear_confirm.setAccessibleName(
            "Confirm all supplied effects use a common global basis and valid linear superposition"
        )
        self.linear_confirm.setToolTip(
            "All supplied effects must use a common global basis and valid linear superposition."
        )
        self.acknowledge.toggled.connect(self._invalidate)
        self.linear_confirm.toggled.connect(self._invalidate)
        confirmations.addWidget(self.acknowledge)
        confirmations.addWidget(self.linear_confirm)
        layout.addLayout(confirmations)
        self.new_input_button = QPushButton("New draft")
        self.new_input_button.setAccessibleName("Start a blank load-combination draft")
        self.new_input_button.clicked.connect(self.new_inputs)
        self.open_input_button = QPushButton("Open inputs…")
        self.open_input_button.setAccessibleName("Open a saved load-combination input")
        self.open_input_button.clicked.connect(self.open_input_dialog)
        self.save_input_button = QPushButton("Save inputs…")
        self.save_input_button.setAccessibleName("Save load-combination inputs to a new file")
        self.save_input_button.clicked.connect(self.save_input_dialog)
        self.run_button = QPushButton("Calculate draft combinations")
        self.run_button.setAccessibleName("Calculate draft load combinations")
        self.run_button.setProperty("primary", True)
        self.run_button.clicked.connect(self.run_calculation)
        self.save_json_button = QPushButton("Save JSON…")
        self.save_json_button.setAccessibleName("Save load-combination JSON")
        self.save_json_button.setEnabled(False)
        self.save_json_button.clicked.connect(lambda: self.save_artifact("json"))
        self.save_report_button = QPushButton("Save report…")
        self.save_report_button.setAccessibleName("Save load-combination report")
        self.save_report_button.setEnabled(False)
        self.save_report_button.clicked.connect(lambda: self.save_artifact("report"))
        buttons = QGridLayout()
        for row, controls in enumerate(
            (
                (self.new_input_button, self.open_input_button),
                (self.save_input_button, self.run_button),
                (self.save_json_button, self.save_report_button),
            )
        ):
            for column, control in enumerate(controls):
                buttons.addWidget(control, row, column)
        buttons.setColumnStretch(0, 1)
        buttons.setColumnStretch(1, 1)
        layout.addLayout(buttons)
        self.status = label(
            "No current combination result. All fields start blank.", "caption", wrap=True
        )
        self.status.setAccessibleName("Load-combination run status")
        layout.addWidget(self.status)
        self.results = QTabWidget()
        self.results.setAccessibleName("Load-combination report and JSON results")
        self.report_box = QPlainTextEdit()
        self.report_box.setReadOnly(True)
        self.report_box.setAccessibleName("Exact load-combination Markdown report")
        self.json_box = QPlainTextEdit()
        self.json_box.setReadOnly(True)
        self.json_box.setAccessibleName("Complete load-combination JSON result and hash")
        self.results.addTab(self.report_box, "Readable trace")
        self.results.addTab(self.json_box, "Full JSON")
        self.results.setMinimumHeight(360)
        layout.addWidget(self.results)
        self.layout().addStretch(1)
        for field in (*self.dead_fields.values(), *self.imposed_fields.values()):
            field.textChanged.connect(self._invalidate)

    def add_lateral_case(self) -> None:
        """Add one blank row; never preselect its type, direction or numeric values."""
        if len(self.lateral_rows) >= 8:
            self.status.setText(
                "At most eight lateral rows (four directions per action kind) are supported."
            )
            return
        row = LateralCaseRow(self)
        row.edited.connect(self._invalidate)
        row.remove_requested.connect(self.remove_lateral_case)
        self.lateral_rows.append(row)
        self.lateral_rows_layout.addWidget(row)
        self._invalidate()

    def remove_lateral_case(self, row: LateralCaseRow) -> None:
        if row in self.lateral_rows:
            self.lateral_rows.remove(row)
            self.lateral_rows_layout.removeWidget(row)
            row.deleteLater()
            self._invalidate()

    def _clear_result(self) -> None:
        """Clear every derived field and disable result-only exports."""
        self.current_run = None
        self._result_exported = False
        self.report_box.clear()
        self.json_box.clear()
        self.save_json_button.setEnabled(False)
        self.save_report_button.setEnabled(False)

    def _invalidate(self, *_args: object) -> None:
        """Never leave an old result exportable after any input/confirmation edit."""
        if self._loading:
            return
        self._dirty = True
        if self.current_run is not None:
            self._clear_result()
            self.status.setText(
                "Inputs changed; prior result cleared. Recalculate to produce a current result."
            )

    def _request_from_form(self) -> Any:
        """Validate the exact visible values; no blank field or missing case becomes zero."""
        return engine_service.make_load_combination_input(
            calculation_label=self.calculation_label.text(),
            location_id=self.location_id.text(),
            dead={key: field.text() for key, field in self.dead_fields.items()},
            imposed={key: field.text() for key, field in self.imposed_fields.items()},
            lateral_cases=tuple(row.values() for row in self.lateral_rows),
            acknowledge_unverified=self.acknowledge.isChecked(),
            linear_superposition_confirmed=self.linear_confirm.isChecked(),
        )

    @property
    def dirty(self) -> bool:
        """Unsaved inputs or a current result not yet exported exist. Units: bool."""
        return self._dirty or (self.current_run is not None and not self._result_exported)

    def confirm_discard(self) -> bool:
        """Ask before closing the desktop with M5 edits or a current result in memory."""
        if not self.dirty:
            return True
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Discard load-combination draft/results?")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(
            "Closing the workspace discards unsaved M5 inputs and any current result "
            "not exported to a file."
        )
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
        )
        dialog.setDefaultButton(QMessageBox.StandardButton.Cancel)
        return dialog.exec() == QMessageBox.StandardButton.Discard

    def _confirm_replace(self) -> bool:
        """Ask before replacing dirty inputs or discarding a visible result."""
        if not self._dirty and self.current_run is None:
            return True
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Replace load-combination draft?")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText("Replace the current M5 inputs and discard any current result?")
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
        )
        dialog.setDefaultButton(QMessageBox.StandardButton.Cancel)
        return dialog.exec() == QMessageBox.StandardButton.Discard

    def new_inputs(self) -> None:
        """Clear the draft only after an explicit discard confirmation when needed."""
        if not self._confirm_replace():
            return
        self._loading = True
        try:
            self.calculation_label.clear()
            self.location_id.clear()
            for field in (*self.dead_fields.values(), *self.imposed_fields.values()):
                field.clear()
            for row in tuple(self.lateral_rows):
                self.remove_lateral_case(row)
            self.acknowledge.setChecked(False)
            self.linear_confirm.setChecked(False)
        finally:
            self._loading = False
        self._dirty = False
        self._clear_result()
        self.status.setText("Blank M5 draft. Enter all explicit effects; nothing is inferred.")

    def save_input_dialog(self) -> None:
        """Save complete acknowledged inputs to a new file, never overwrite."""
        path_text, _selected = QFileDialog.getSaveFileName(
            self,
            "Save load-combination input",
            "load-combination-input.json",
            "JSON files (*.json)",
        )
        if not path_text:
            return
        try:
            self.save_inputs_to(Path(path_text))
        except Exception as error:
            self._show_error(error, calculation=False)

    def save_inputs_to(self, path: Path) -> str:
        """Save the current validated input document; outputs/results are never embedded."""
        digest = engine_service.save_load_combination_input(path, self._request_from_form())
        self._dirty = False
        self.status.setText(f"New input file saved · SHA-256 {digest} · no result is stored")
        return digest

    def open_input_dialog(self) -> None:
        """Open only a validated input document; confirmations and results reset."""
        path_text, _selected = QFileDialog.getOpenFileName(
            self, "Open load-combination input", "", "JSON files (*.json)"
        )
        if path_text:
            self.open_inputs_from(Path(path_text))

    def open_inputs_from(self, path: Path, *, confirmed: bool = False) -> bool:
        """Restore an input draft only; never restore saved declarations or calculation results."""
        if not confirmed and not self._confirm_replace():
            return False
        try:
            request = engine_service.open_load_combination_input(path)
            values = engine_service.load_combination_form_values(request)
        except Exception as error:
            self._show_error(error, calculation=False)
            return False
        self._clear_result()
        self._loading = True
        try:
            self.calculation_label.setText(values["calculation_label"])
            self.location_id.setText(values["location_id"])
            for key, field in self.dead_fields.items():
                field.setText(values["dead"][key])
            for key, field in self.imposed_fields.items():
                field.setText(values["imposed"][key])
            for row in tuple(self.lateral_rows):
                self.remove_lateral_case(row)
            for case in values["lateral_cases"]:
                self.add_lateral_case()
                row = self.lateral_rows[-1]
                row.case_id.setText(case["case_id"])
                row.kind.setCurrentIndex(row.kind.findData(case["action_kind"]))
                row.direction.setCurrentIndex(row.direction.findData(case["direction"]))
                for key, field in row.fields.items():
                    field.setText(case[key])
            # A saved checkbox is a historical user statement, not fresh confirmation.
            self.acknowledge.setChecked(False)
            self.linear_confirm.setChecked(False)
        finally:
            self._loading = False
        self._dirty = False
        self._clear_result()
        self.status.setText(
            "Inputs restored. Reconfirm unverified factors and linear superposition, then rerun."
        )
        return True

    def run_calculation(self) -> None:
        """Run the deterministic service synchronously; this bounded one-point sum is small."""
        try:
            request = self._request_from_form()
            run = engine_service.combine_load_effects(request)
            report = engine_service.load_combination_report(run)
            self.current_run = run
            self._result_exported = False
            self.report_box.setPlainText(report)
            self.json_box.setPlainText(run.model_dump_json(indent=2))
            self.status.setText(
                f"DRAFT COMBINATIONS ONLY · {len(run.result.combinations)} combination(s) · "
                f"{run.result.code_usage.warning or 'source warning unavailable'} · "
                "not a building design"
            )
            self.save_json_button.setEnabled(True)
            self.save_report_button.setEnabled(True)
        except Exception as error:
            self._clear_result()
            self.status.setText(
                "No result was produced. Review the error and correct explicit inputs."
            )
            self._show_error(error, calculation=True)

    def save_artifact(self, kind: str) -> None:
        """Export current input-bound output to a new file; never overwrite."""
        if self.current_run is None:
            return
        suffix = "json" if kind == "json" else "md"
        title = "Save load-combination JSON" if kind == "json" else "Save load-combination report"
        path_text, _selected = QFileDialog.getSaveFileName(
            self, title, f"load-combinations.{suffix}", f"{suffix.upper()} files (*.{suffix})"
        )
        if not path_text:
            return
        try:
            digest = engine_service.save_load_combination_artifact(
                Path(path_text), kind, self.current_run
            )
            self._result_exported = True
            self.status.setText(f"New {kind.upper()} file saved · SHA-256 {digest}")
        except Exception as error:
            self._show_error(error, calculation=False)

    def _show_error(self, error: Exception, *, calculation: bool) -> None:
        details = traceback.format_exc()
        payload = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "M5 DESKTOP LOAD-COMBINATION CONTRACT (software, not code)",
                "value": type(error).__name__,
                "limit": "valid explicit fields and successful new-file operation",
            }
        )
        dialog = ErrorDialog(
            payload,
            details,
            self,
            title="Load-combination calculation could not complete"
            if calculation
            else "Load-combination export failed",
            headline="No result was published"
            if calculation
            else "No successful export is claimed",
        )
        self.error_dialog = dialog
        dialog.show()
