"""Native explicit multi-case frame mechanics; no code or member-design claim."""

from __future__ import annotations

import traceback
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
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
from struct_ai.gui.workers.multicase_worker import MultiFrameWorker
from struct_ai.services import engine_service as service


def _button(text: str, action: Any) -> QPushButton:
    control = QPushButton(text)
    control.setAccessibleName(text)
    control.clicked.connect(lambda _checked=False: action())
    return control


def _item(text: str, *, editable: bool = True) -> QTableWidgetItem:
    result = QTableWidgetItem(text)
    if not editable:
        result.setFlags(result.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return result


class MultiFrameWidget(QWidget):
    """Import explicit single-case snapshots, factor them and inspect concurrent cuts."""

    busy_changed = Signal(bool)
    section_action_requested = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Experimental multi-case frame combinations")
        self._sources: list[dict[str, Any]] = []
        self._acknowledged = False
        self._external_busy = False
        self._closing = False
        self._setting_fields = False
        self._dirty = False
        self._revision = 0
        self._started_revision = -1
        self._inspected: tuple[int, float] | None = None
        self.current_run: Any | None = None
        self._draft_template: Any | None = None
        self.worker: MultiFrameWorker | None = None
        self.last_error: tuple[dict[str, Any], str] | None = None
        self.error_dialog: ErrorDialog | None = None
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
        layout.addWidget(label("Concurrent multi-case frame combinations", "hero", wrap=True))
        layout.addWidget(
            label(
                "EXPERIMENTAL MECHANICS · NOT CODE-COMPLETE OR MEMBER DESIGN", "subtitle", wrap=True
            )
        )
        layout.addWidget(
            label(
                "First save separate single-case frame results on this identical grid, then add "
                "them here. Source cases are replayed before combining. Their physical loading, "
                "independence, classification and all factors remain your responsibility. "
                "No code-required cases, wind, seismic forces, torsion or vertical effects are "
                "inferred. Up to 12 sources and 80 rows are software bounds, not a complete "
                "design set. The underlying model has no diaphragm or cracked stiffness. "
                "The Translations tab shows unamplified joint differences, NOT code drift checks.",
                "caption",
                wrap=True,
            )
        )
        self.form = QWidget()
        form = QVBoxLayout(self.form)
        form.setContentsMargins(0, 0, 0, 0)
        source_group = QGroupBox("1 · Add separately solved single cases")
        source_group.setAccessibleName("Multi-case source snapshots")
        source_layout = QVBoxLayout(source_group)
        self.sources_table = QTableWidget(0, 3)
        self.sources_table.setAccessibleName("Named source frame snapshots")
        self.sources_table.setHorizontalHeaderLabels(["Name", "Case type", "Source SHA-256"])
        self.sources_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.sources_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.sources_table.setColumnWidth(0, 100)
        self.sources_table.setColumnWidth(1, 220)
        self.sources_table.setColumnWidth(2, 230)
        self.sources_table.setMinimumHeight(150)
        source_layout.addWidget(self.sources_table)
        source_actions = QHBoxLayout()
        self.add_source_button = _button("Add source file…", self.add_source_dialog)
        self.remove_source_button = _button("Remove selected source", self.remove_source)
        source_actions.addWidget(self.add_source_button)
        source_actions.addWidget(self.remove_source_button)
        source_actions.addStretch()
        source_layout.addLayout(source_actions)
        source_layout.addWidget(
            label(
                "Only single, surface-frame or prescribed-lateral results are accepted; pairs "
                "and already combined cases are refused. Check that each source is an independent "
                "load contribution: the names DL/LL/EQX/EQY do not validate its content.",
                "caption",
                wrap=True,
            )
        )
        form.addWidget(source_group)
        matrix = QGroupBox("2 · Enter every signed factor")
        matrix.setAccessibleName("Explicit combination factor table")
        matrix_layout = QVBoxLayout(matrix)
        basis_form = QFormLayout()
        self.basis = QLineEdit()
        self.basis.setAccessibleName("Combination basis reference")
        self.basis.setPlaceholderText("Reference, edition, amendments, source and review")
        self.basis.setMaxLength(500)
        self.basis.textChanged.connect(self._edited)
        basis_form.addRow("Basis / source note", self.basis)
        matrix_layout.addLayout(basis_form)
        matrix_layout.addWidget(
            label(
                "Enter one unique combination name and a number in EVERY source column, "
                "including explicit zero. Negative factors reverse the source response. "
                "Adding a source creates blank cells, never implicit zeros. Scroll the table "
                "horizontally if needed.",
                "caption",
                wrap=True,
            )
        )
        self.factor_table = QTableWidget(0, 1)
        self.factor_table.setAccessibleName("Combination names and explicit factors")
        self.factor_table.setHorizontalHeaderLabels(["Combination"])
        self.factor_table.setColumnWidth(0, 150)
        self.factor_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.factor_table.setMinimumHeight(180)
        self.factor_table.itemChanged.connect(self._edited)
        matrix_layout.addWidget(self.factor_table)
        rows = QHBoxLayout()
        self.add_row_button = _button("Add combination row", self.add_row)
        self.remove_row_button = _button("Remove selected row", self.remove_row)
        rows.addWidget(self.add_row_button)
        rows.addWidget(self.remove_row_button)
        rows.addStretch()
        matrix_layout.addLayout(rows)
        self.template_button = _button("Load IITGN 13-row illustration…", self.load_template)
        matrix_layout.addWidget(self.template_button, 0)
        matrix_layout.addWidget(
            label(
                "The optional IITGN EQ06 Table 1.2 illustration needs exactly DL, LL, EQX, "
                "EQY. It explicitly omits 100:30, wind, torsion and vertical shaking; it is "
                "NOT a full project combination set. You may instead enter your own rows.",
                "caption",
                wrap=True,
            )
        )
        template = QGroupBox("Optional · Draft directional factor template")
        template.setAccessibleName("Draft directional seismic factor template")
        template_layout = QVBoxLayout(template)
        template_layout.addWidget(
            label(
                "Select an explicit directional rule for ONE scenario of independent, signed "
                "linear sources. The factors are public-source, UNVERIFIED draft data. "
                "They do not generate the seismic cases or establish code applicability, "
                "accidental-torsion variants, wind, service cases or a complete design set.",
                "caption",
                wrap=True,
            )
        )
        self.draft_mode = QComboBox()
        self.draft_mode.setAccessibleName("Draft directional combination mode")
        self.draft_mode.addItem("Choose a directional rule…", "")
        self.draft_mode.addItem("One horizontal direction at a time · 13 rows", "SINGLE")
        self.draft_mode.addItem("Horizontal 100:30 · 25 rows", "HORIZONTAL_100_30")
        self.draft_mode.addItem("Three-direction 100:30:30 · 73 rows", "THREE_100_30_30")
        self.draft_mode.currentIndexChanged.connect(self._draft_mode_changed)
        template_layout.addWidget(self.draft_mode)
        self.draft_button = _button("Generate draft directional rows…", self.load_draft_template)
        template_layout.addWidget(self.draft_button, 0)
        template_layout.addWidget(
            label(
                "Requires exactly DL, LL, EQX, EQY; three-direction mode also requires EQZ. "
                "Named snapshots are not checked for physical meaning. Export the separate "
                "template evidence before editing rows; it is not embedded in the frame result.",
                "caption",
                wrap=True,
            )
        )
        form.addWidget(matrix)
        form.addWidget(template)
        self.scope = QCheckBox("I confirm these experimental assumptions.")
        self.scope.setAccessibleName("Confirm multi-case frame limitations")
        self.scope.toggled.connect(self._edited)
        form.addWidget(self.scope)
        layout.addWidget(self.form)
        actions = QHBoxLayout()
        self.run_button = _button("Replay and combine", self.start)
        self.run_button.setProperty("primary", True)
        self.cancel_button = _button("Cancel combination", self.cancel)
        self.new_button = _button("New set", self.new_set)
        actions.addWidget(self.run_button)
        actions.addWidget(self.cancel_button)
        actions.addStretch()
        layout.addLayout(actions)
        files = QHBoxLayout()
        self.open_button = _button("Open inputs…", self.open_dialog)
        files.addWidget(self.new_button)
        files.addWidget(self.open_button)
        files.addStretch()
        layout.addLayout(files)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Multi-case source replay progress")
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)
        self.status = label(
            "Add explicit sources and factors. Nothing has run.", "caption", wrap=True
        )
        layout.addWidget(self.status)
        inspect = QGroupBox("3 · Inspect a member cut")
        inspect.setAccessibleName("Concurrent member cut selector")
        inspect_form = QFormLayout(inspect)
        inspect_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.member_tag = QLineEdit()
        self.member_tag.setAccessibleName("Member tag to inspect")
        self.member_tag.setPlaceholderText("Whole-number member tag from the frame report")
        self.member_tag.setMaxLength(20)
        self.position = QLineEdit()
        self.position.setAccessibleName("Centreline position from member i end in metres")
        self.position.setPlaceholderText("Explicit x (m), between 0 and the member length")
        self.position.setMaxLength(80)
        self.member_tag.textChanged.connect(self._clear_inspection)
        self.position.textChanged.connect(self._clear_inspection)
        inspect_form.addRow("Member tag", self.member_tag)
        inspect_form.addRow("Position from i (m)", self.position)
        self.inspect_button = _button("Inspect concurrent cuts", self.inspect_member)
        inspect_form.addRow(self.inspect_button)
        self.section_combination = QComboBox()
        self.section_combination.setAccessibleName("Select one combination for section action copy")
        self.section_combination.addItem("Choose a combination…", "")
        self.section_combination.currentIndexChanged.connect(lambda _index: self._controls())
        inspect_form.addRow("Combination", self.section_combination)
        self.section_button = _button("Review cut for section form…", self.request_section_action)
        inspect_form.addRow(self.section_button)
        inspect_form.addRow(
            label(
                "Each line is one full simultaneous local cut vector. Component extrema are "
                "reported with their own governing combination, position and concurrent vector; "
                "never join unrelated extrema. Centrelines are not physical member faces. "
                "You may explicitly review a selected cut for a limited section form; "
                "this is not automatic member design and all other checks remain open.",
                "caption",
                wrap=True,
            )
        )
        layout.addWidget(inspect)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName("Concurrent multi-case results")
        self.report_box = QPlainTextEdit()
        self.report_box.setReadOnly(True)
        self.report_box.setAccessibleName("Multi-case combination summary")
        self.member_box = QPlainTextEdit()
        self.member_box.setReadOnly(True)
        self.member_box.setAccessibleName("Concurrent member cuts and component extrema")
        self.translations_box = QPlainTextEdit()
        self.translations_box.setReadOnly(True)
        self.translations_box.setAccessibleName(
            "Unamplified relative joint translations, not code drift checks"
        )
        self.json_box = QPlainTextEdit()
        self.json_box.setReadOnly(True)
        self.json_box.setAccessibleName("Multi-case result JSON or export notice")
        self.template_box = QPlainTextEdit()
        self.template_box.setReadOnly(True)
        self.template_box.setAccessibleName("Unverified directional template basis")
        self.tabs.addTab(self.report_box, "Combination summary")
        self.tabs.addTab(self.member_box, "Member cuts")
        self.tabs.addTab(self.translations_box, "Translations")
        self.tabs.addTab(self.json_box, "JSON")
        self.tabs.addTab(self.template_box, "Template basis")
        self.tabs.setMinimumHeight(300)
        layout.addWidget(self.tabs)
        export1 = QHBoxLayout()
        self.save_button = _button("Save combinations JSON…", self.save_dialog)
        self.report_button = _button("Export summary…", self.report_dialog)
        export1.addWidget(self.save_button)
        export1.addWidget(self.report_button)
        export1.addStretch()
        layout.addLayout(export1)
        self.member_report_button = _button("Export inspected member…", self.member_report_dialog)
        layout.addWidget(self.member_report_button, 0)
        self.translation_report_button = _button(
            "Export relative translations…", self.translation_report_dialog
        )
        layout.addWidget(self.translation_report_button, 0)
        template_exports = QHBoxLayout()
        self.template_save_button = _button("Save template evidence…", self.template_save_dialog)
        self.template_report_button = _button("Export template basis…", self.template_report_dialog)
        template_exports.addWidget(self.template_save_button)
        template_exports.addWidget(self.template_report_button)
        template_exports.addStretch()
        layout.addLayout(template_exports)
        layout.addWidget(
            label(
                "New-only evidence is separate from other workspaces. Opening restores "
                "inputs only and clears scope confirmation; source snapshots do not live-update. "
                "A hash is a change detector, not an engineering signature.",
                "caption",
                wrap=True,
            )
        )

    def set_external_busy(self, busy: bool) -> None:
        self._external_busy = busy
        self._controls()

    def set_acknowledged(self, acknowledged: bool) -> None:
        self._acknowledged = acknowledged
        self._controls()

    def _controls(self) -> None:
        running = self.running
        idle = not running and not self._external_busy and not self._closing
        self.form.setEnabled(idle)
        self.run_button.setEnabled(idle and self._acknowledged)
        self.cancel_button.setVisible(running)
        self.cancel_button.setEnabled(running)
        self.progress.setVisible(running)
        self.new_button.setEnabled(idle)
        self.open_button.setEnabled(idle)
        self.inspect_button.setEnabled(idle and self.current_run is not None)
        self.section_combination.setEnabled(idle and self.current_run is not None)
        self.section_button.setEnabled(
            idle
            and self.current_run is not None
            and self._inspected is not None
            and bool(self.section_combination.currentData())
        )
        self.save_button.setEnabled(idle and self.current_run is not None)
        self.report_button.setEnabled(idle and self.current_run is not None)
        self.translation_report_button.setEnabled(idle and self.current_run is not None)
        self.template_save_button.setEnabled(idle and self._draft_template is not None)
        self.template_report_button.setEnabled(idle and self._draft_template is not None)
        self.member_report_button.setEnabled(
            idle and self.current_run is not None and self._inspected is not None
        )

    def _clear_inspection(self, *_args: Any) -> None:
        self._inspected = None
        self.member_box.clear()
        self._controls()

    def _clear_result(self) -> None:
        self.current_run = None
        self.report_box.clear()
        self.translations_box.clear()
        self.json_box.clear()
        self.section_combination.blockSignals(True)
        try:
            self.section_combination.clear()
            self.section_combination.addItem("Choose a combination…", "")
        finally:
            self.section_combination.blockSignals(False)
        self._clear_inspection()

    def _edited(self, *_args: Any) -> None:
        if self._setting_fields:
            return
        if self.sender() is not self.scope and self.scope.isChecked():
            self._setting_fields = True
            try:
                self.scope.setChecked(False)
            finally:
                self._setting_fields = False
        self._revision += 1
        self._dirty = True
        self._discard_stale_template()
        self._clear_result()
        if self.running:
            self.cancel()
        self.status.setText("Inputs changed. Review sources/factors, confirm and rerun.")

    def _show_sources(self) -> None:
        self.sources_table.setRowCount(len(self._sources))
        for index, entry in enumerate(self._sources):
            source = entry["source"]
            for col, text in enumerate(
                (entry["name"], source.result.analysis_revision, source.result_hash)
            ):
                self.sources_table.setItem(index, col, _item(str(text), editable=False))

    def source_names(self) -> list[str]:
        return [entry["name"] for entry in self._sources]

    def rows(self) -> list[list[str]]:
        return [
            [
                self.factor_table.item(row, col).text() if self.factor_table.item(row, col) else ""
                for col in range(self.factor_table.columnCount())
            ]
            for row in range(self.factor_table.rowCount())
        ]

    def _set_table(self, rows: list[list[str]]) -> None:
        self.factor_table.setColumnCount(len(self._sources) + 1)
        self.factor_table.setHorizontalHeaderLabels(["Combination", *self.source_names()])
        self.factor_table.setRowCount(len(rows))
        self.factor_table.setColumnWidth(0, 150)
        for col in range(1, len(self._sources) + 1):
            self.factor_table.setColumnWidth(col, 100)
        for row_index, row in enumerate(rows):
            for col_index, text in enumerate(row):
                self.factor_table.setItem(row_index, col_index, _item(text))

    def add_source_dialog(self) -> None:
        if self.running or self._external_busy:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Add a single-case frame result", "", "Frame result (*.frame.json);;JSON (*.json)"
        )
        if not path:
            return
        name, ok = QInputDialog.getText(
            self,
            "Name this independent source",
            "Name (letters, digits or underscore; starts with a letter):",
        )
        if ok:
            self.add_source(Path(path), name)

    def add_source(self, path: Path, name: str) -> bool:
        if self.running or self._external_busy or self._closing:
            return False
        try:
            source = service.open_multicase_source(path)
            proposed = [*self._sources, {"name": name, "source": source}]
            # Preflight all topology, section and source bounds without inventing any row.
            service.validate_multicase_frame_input(
                {
                    "basis_reference": "Compatibility preflight only",
                    "sources": [
                        dict(entry, source=entry["source"].model_dump(mode="json"))
                        for entry in proposed
                    ],
                    "combinations": [{"name": "PREFLIGHT", "factors": [1.0] * len(proposed)}],
                    "scope_confirmed": True,
                }
            )
            rows = [[*row, ""] for row in self.rows()]
            self._setting_fields = True
            try:
                self._sources = proposed
                self._show_sources()
                self._set_table(rows)
            finally:
                self._setting_fields = False
            self._edited()
            self.status.setText(
                "Source snapshot added. Review its contents and enter every factor explicitly."
            )
            self.last_error = None
            return True
        except Exception as error:
            self._exception(error)
            return False

    def remove_source(self) -> None:
        if self.running or self._external_busy:
            return
        index = self.sources_table.currentRow()
        if not 0 <= index < len(self._sources):
            self.status.setText("Select a source row to remove.")
            return
        rows = [[value for col, value in enumerate(row) if col != index + 1] for row in self.rows()]
        self._setting_fields = True
        try:
            self._sources.pop(index)
            self._show_sources()
            self._set_table(rows)
        finally:
            self._setting_fields = False
        self._edited()

    def add_row(self) -> None:
        if self.running or self._external_busy:
            return
        if self.factor_table.rowCount() >= service.max_multicase_frame_rows():
            self.status.setText(
                f"At most {service.max_multicase_frame_rows()} rows are supported "
                "by this experiment."
            )
            return
        self._setting_fields = True
        try:
            self._set_table([*self.rows(), [""] * (len(self._sources) + 1)])
        finally:
            self._setting_fields = False
        self._edited()

    def remove_row(self) -> None:
        if self.running or self._external_busy:
            return
        selected = self.factor_table.currentRow()
        if selected < 0:
            self.status.setText("Select a combination row to remove.")
            return
        rows = [row for index, row in enumerate(self.rows()) if index != selected]
        self._setting_fields = True
        try:
            self._set_table(rows)
        finally:
            self._setting_fields = False
        self._edited()

    def load_template(self, *, confirmed: bool = False) -> bool:
        if self.running or self._external_busy:
            return False
        try:
            rows = service.illustrative_multicase_iitgn(self.source_names())
            if not confirmed:
                answer = QMessageBox.question(
                    self,
                    "Replace factor rows with an incomplete illustration?",
                    "This replaces all current rows with IITGN EQ06 Table 1.2's 13 illustrative "
                    "single-horizontal combinations. It omits 100:30, wind, torsion and vertical "
                    "effects and is NOT a complete code set. Verify each source and all required "
                    "project combinations. Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return False
            visible = [[row["name"], *(str(value) for value in row["factors"])] for row in rows]
            self._setting_fields = True
            try:
                self._set_table(visible)
            finally:
                self._setting_fields = False
            self._edited()
            self.status.setText(
                "Illustrative rows loaded only. Review omissions and edit as required."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False

    def _draft_matches_visible(self, plan: Any) -> bool:
        try:
            checked = service.validate_seismic_combination_template(plan)
            return (
                self.draft_mode.currentData() == checked.result.inputs.mode
                and self.source_names() == list(checked.result.inputs.source_names)
                and self.rows() == service.seismic_combination_template_rows(checked)
            )
        except Exception:
            return False

    def _discard_stale_template(self) -> None:
        if self._draft_template is not None and not self._draft_matches_visible(
            self._draft_template
        ):
            self._draft_template = None
            self.template_box.clear()

    def _draft_mode_changed(self, *_args: Any) -> None:
        self._discard_stale_template()
        self._controls()

    def load_draft_template(self, *, confirmed: bool = False) -> bool:
        if self.running or self._external_busy:
            return False
        try:
            mode = self.draft_mode.currentData()
            if not mode:
                raise ValueError("Choose a directional rule first")
            before = (self._revision, self.source_names(), self.rows(), mode)
            # Compute and validate in memory; publish only after the default-cancel review.
            plan = service.generate_seismic_combination_template(mode, before[1], True)
            if not confirmed:
                answer = QMessageBox.question(
                    self,
                    "Replace rows with an unverified draft subset?",
                    f"This replaces the factor rows with {len(plan.result.rows)} draft gravity "
                    "and directional earthquake combinations for ONE source scenario. "
                    "The source names do not prove their contents or applicability. This "
                    "does not include all accidental-torsion variants, wind, live-load "
                    "patterns, service/stability cases or full member design. Only signed "
                    "independent linear responses can be combined this way.\n\n"
                    f"{plan.result.code_usage.warning}. Check the applicable edition and "
                    "all omissions with a structural engineer. Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return False
            if (
                self.running
                or self._external_busy
                or before
                != (self._revision, self.source_names(), self.rows(), self.draft_mode.currentData())
            ):
                raise ValueError(
                    "The source table or inputs changed during review; no rows were replaced"
                )
            self._setting_fields = True
            try:
                self._set_table(service.seismic_combination_template_rows(plan))
            finally:
                self._setting_fields = False
            self._edited()
            self._draft_template = plan
            self.template_box.setPlainText(service.seismic_combination_template_report(plan))
            self._controls()
            self.status.setText(
                "Unverified draft subset loaded. Save its separate evidence, review sources and "
                "add all other required project cases."
            )
            self.last_error = None
            return True
        except Exception as error:
            self._exception(error)
            return False

    def _checked_template(self) -> Any:
        plan = service.validate_seismic_combination_template(self._draft_template)
        if not self._draft_matches_visible(plan):
            raise ValueError("Factor rows, source names or mode changed; regenerate the template")
        return plan

    def template_save_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save draft template to a NEW file",
            "",
            "Draft template (*.template.json)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.template_save_to(Path(path))

    def template_save_to(self, path: Path) -> bool:
        if self.running or self._external_busy or self._draft_template is None:
            return False
        try:
            service.save_seismic_combination_template(path, self._checked_template())
            self.status.setText("Separate draft template evidence saved; rows remain editable.")
            return True
        except Exception as error:
            self._discard_stale_template()
            self._controls()
            self._exception(error)
            return False

    def template_report_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export draft template basis to a NEW file",
            "",
            "Text (*.txt)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.template_report_to(Path(path))

    def template_report_to(self, path: Path) -> bool:
        if self.running or self._external_busy or self._draft_template is None:
            return False
        try:
            service.save_seismic_combination_template_report(path, self._checked_template())
            self.status.setText("Separate draft template basis exported.")
            return True
        except Exception as error:
            self._discard_stale_template()
            self._controls()
            self._exception(error)
            return False

    def _parse_current(self) -> Any:
        sources = [
            dict(entry, source=entry["source"].model_dump(mode="json")) for entry in self._sources
        ]
        return service.parse_multicase_frame_fields(
            self.basis.text(), sources, self.rows(), self.scope.isChecked()
        )

    def start(self) -> None:
        if self.running or self._external_busy or self._closing or not self._acknowledged:
            return
        try:
            inputs = self._parse_current()
            if self.worker is not None:
                self.worker.close()
                self.worker.deleteLater()
            self._clear_result()
            self.last_error = None
            self._started_revision = self._revision
            worker = MultiFrameWorker(inputs, self)
            self.worker = worker
            worker.progressed.connect(self.status.setText)
            worker.succeeded.connect(self._receive)
            worker.failed.connect(self._failed)
            worker.cancelled.connect(self._cancelled)
            worker.finished.connect(self._finished)
            worker.start()
            self.status.setText("Starting isolated source replays…")
            self.busy_changed.emit(True)
            self._controls()
        except Exception as error:
            self._exception(error, clear_result=True)
            self.busy_changed.emit(False)
            self._controls()

    def cancel(self) -> None:
        if self.worker is not None and self.worker.running:
            self.worker.cancel()
            self.status.setText("Cancelling and cleaning up the source replay…")

    def _receive(self, run: Any) -> None:
        try:
            if self._revision != self._started_revision:
                raise ValueError("Inputs changed during the run; the late result was discarded")
            checked = service.validate_multicase_frame_run(run)
            if self._parse_current() != checked.result.inputs:
                raise ValueError("Returned result does not match the current sources and factors")
            report = service.multicase_frame_report(checked)
            translations = service.multicase_translation_report(checked)
            self.current_run = checked
            self.section_combination.blockSignals(True)
            try:
                self.section_combination.clear()
                self.section_combination.addItem("Choose a combination…", "")
                for response in checked.result.combinations:
                    self.section_combination.addItem(response.name, response.name)
            finally:
                self.section_combination.blockSignals(False)
            self.report_box.setPlainText(report)
            self.translations_box.setPlainText(translations)
            compact = checked.model_dump_json()
            self.json_box.setPlainText(
                checked.model_dump_json(indent=2)
                if len(compact.encode("utf-8")) <= 500_000
                else (
                    "Full JSON preview omitted due to size. Save the complete result to a new file."
                )
            )
            self.status.setText(
                "Source replays and concurrent combinations completed. NOT a code or member design."
            )
        except Exception as error:
            self._exception(error, clear_result=True)

    def _failed(self, error: dict[str, Any], technical: str, *, clear_result: bool = True) -> None:
        if clear_result:
            self._clear_result()
        self.last_error = error, technical
        self.status.setText(
            "Multi-case operation failed; no result published."
            if clear_result
            else "Operation failed; existing result is unchanged."
        )
        if not self._closing:
            self.error_dialog = ErrorDialog(error, technical, self, title="Multi-case frame failed")
            self.error_dialog.open()

    def _exception(self, error: Exception, *, clear_result: bool = False) -> None:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "MULTICASE FRAME UI (software constraint)",
                "value": type(error).__name__,
                "limit": "valid explicit sources/factors and intact isolated result",
            }
        )
        self._failed(details, traceback.format_exc(), clear_result=clear_result)

    def _cancelled(self, message: str) -> None:
        self._clear_result()
        self.status.setText(message)

    def _finished(self) -> None:
        self._controls()
        self.busy_changed.emit(False)

    def _checked_current(self) -> Any:
        checked = service.validate_multicase_frame_run(self.current_run)
        if self._parse_current() != checked.result.inputs:
            raise ValueError("Current inputs no longer match the result; rerun required")
        return checked

    def inspect_member(self) -> None:
        if self.running or self._external_busy or self.current_run is None:
            return
        try:
            checked = self._checked_current()
        except Exception as error:
            self._exception(error, clear_result=True)
            return
        try:
            tag = int(self.member_tag.text().strip())
            position = float(self.position.text().strip())
            text = service.multicase_member_report(checked, tag, position)
            self.member_box.setPlainText(text)
            self._inspected = (tag, position)
            self.tabs.setCurrentWidget(self.member_box)
            self.status.setText(
                "Concurrent cuts shown for the entered combinations only; not member design."
            )
            self._controls()
        except Exception as error:
            self._clear_inspection()
            self._exception(error)

    def request_section_action(self) -> None:
        if (
            self.running
            or self._external_busy
            or self.current_run is None
            or self._inspected is None
        ):
            return
        name = self.section_combination.currentData()
        if not name:
            return
        try:
            checked = self._checked_current()
        except Exception as error:
            self._exception(error, clear_result=True)
            return
        try:
            tag, position = self._inspected
            if (
                int(self.member_tag.text().strip()) != tag
                or float(self.position.text().strip()) != position
            ):
                raise ValueError("Member selector changed; inspect again")
            draft = service.prepare_multicase_section_action_draft(checked, name, tag, position)
            self.section_action_requested.emit(draft)
        except Exception as error:
            self._exception(error)

    def confirm_discard(self) -> bool:
        if not self._dirty:
            return True
        return (
            QMessageBox.question(
                self,
                "Discard combination inputs?",
                "These separate inputs may not be saved. Discard them?",
                QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            == QMessageBox.StandardButton.Discard
        )

    def new_set(self) -> None:
        if self.running or self._external_busy or not self.confirm_discard():
            return
        self._setting_fields = True
        try:
            self._sources = []
            self._draft_template = None
            self.template_box.clear()
            self._show_sources()
            self._set_table([])
            self.basis.clear()
            self.scope.setChecked(False)
            self.member_tag.clear()
            self.position.clear()
        finally:
            self._setting_fields = False
        self._revision += 1
        self._dirty = False
        self.last_error = None
        self._clear_result()
        self.status.setText("New blank combination set. Nothing has run.")

    def open_dialog(self) -> None:
        if self.running or self._external_busy or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open multi-case inputs",
            "",
            "Combination result (*.combinations.json);;JSON (*.json)",
        )
        if path:
            self.open_from(Path(path), confirmed=True)

    def open_from(self, path: Path, *, confirmed: bool = False) -> bool:
        if self.running or self._external_busy or (not confirmed and not self.confirm_discard()):
            return False
        try:
            data = service.open_multicase_frame_inputs(path)
            self._draft_template = None
            self.template_box.clear()
            self._setting_fields = True
            try:
                self._sources = [
                    {"name": entry.name, "source": entry.source} for entry in data.sources
                ]
                self._show_sources()
                self._set_table(
                    [
                        [row.name, *(str(factor) for factor in row.factors)]
                        for row in data.combinations
                    ]
                )
                self.basis.setText(data.basis_reference)
                self.scope.setChecked(False)
                self.member_tag.clear()
                self.position.clear()
            finally:
                self._setting_fields = False
            self._revision += 1
            self._dirty = False
            self.last_error = None
            self._clear_result()
            self.status.setText(
                "Inputs opened only. Review sources and factors, confirm scope and rerun."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False

    def save_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save multi-case result to a NEW file",
            "",
            "Combination result (*.combinations.json)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.save_to(Path(path))

    def save_to(self, path: Path) -> bool:
        if self.running or self._external_busy or self.current_run is None:
            return False
        try:
            checked = self._checked_current()
        except Exception as error:
            self._exception(error, clear_result=True)
            return False
        try:
            service.save_multicase_frame_result(path, checked)
            self._dirty = False
            self.last_error = None
            self.status.setText("Multi-case result saved to a new file. Not a building design.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def report_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export multi-case summary to a NEW file",
            "",
            "Text (*.txt)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.report_to(Path(path))

    def report_to(self, path: Path) -> bool:
        if self.running or self._external_busy or self.current_run is None:
            return False
        try:
            checked = self._checked_current()
        except Exception as error:
            self._exception(error, clear_result=True)
            return False
        try:
            service.save_multicase_frame_report(path, checked)
            self.status.setText("Multi-case summary exported to a new file.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def translation_report_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export relative joint translations to a NEW file",
            "",
            "Text (*.txt)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.translation_report_to(Path(path))

    def translation_report_to(self, path: Path) -> bool:
        if self.running or self._external_busy or self.current_run is None:
            return False
        try:
            checked = self._checked_current()
        except Exception as error:
            self._exception(error, clear_result=True)
            return False
        try:
            service.save_multicase_translation_report(path, checked)
            self.status.setText("Relative translations exported. Not a code drift check.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def member_report_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export member cut report to a NEW file",
            "",
            "Text (*.txt)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.member_report_to(Path(path))

    def member_report_to(self, path: Path) -> bool:
        if (
            self.running
            or self._external_busy
            or self.current_run is None
            or self._inspected is None
        ):
            return False
        try:
            checked = self._checked_current()
        except Exception as error:
            self._exception(error, clear_result=True)
            return False
        try:
            tag, position = self._inspected
            if (
                int(self.member_tag.text().strip()) != tag
                or float(self.position.text().strip()) != position
            ):
                raise ValueError("Member selector changed; inspect again")
            service.save_multicase_member_report(path, checked, tag, position)
            self.status.setText("Inspected member cuts exported to a new file.")
            return True
        except Exception as error:
            self._exception(error)
            return False

    def shutdown(self) -> None:
        self._closing = True
        try:
            if self.worker is not None:
                self.worker.close()
        except Exception:
            self._closing = False
            self._controls()
            raise

    def resume_after_failed_shutdown(self, *, task_cancelled: bool = False) -> None:
        self._closing = False
        if task_cancelled:
            self._cancelled("Multi-case run cancelled during attempted close; no result published.")
        self._controls()
