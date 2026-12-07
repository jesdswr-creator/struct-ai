"""Native optional Ollama controls, explicit review and grounded guides. Units: service-defined."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QSettings, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableView,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from struct_ai.exceptions import EngineeringError
from struct_ai.gui.models.assistant_tables import ProbeTableModel, ProposalTableModel
from struct_ai.gui.widgets.error_dialog import ErrorDialog
from struct_ai.gui.widgets.primitives import StatusChip, label
from struct_ai.gui.workers.assistant_worker import AssistantWorker
from struct_ai.services import engine_service

# UI transport limit, not an engineering domain/default.
PROMPT_LIMIT = 4000


def action(text: str, callback: Callable[[], Any]) -> QPushButton:
    """Accessible explicit action; model text never becomes an action. Units: none."""
    widget = QPushButton(text)
    widget.setAccessibleName(text)
    widget.clicked.connect(lambda _checked=False: callback())
    return widget


def text_box(name: str) -> QPlainTextEdit:
    """Inert plain text only: no HTML, external links, scripts or resources. Units: text."""
    widget = QPlainTextEdit()
    widget.setAccessibleName(name)
    widget.setReadOnly(True)
    widget.setMinimumHeight(150)
    return widget


class AssistantPanel(QWidget):
    """
    Model replies cannot edit forms or publish calculations without a separate review. Units:
    source.
    """

    busy_changed = Signal(bool)
    fields_applied = Signal(object)
    state_changed = Signal(str)

    def __init__(
        self,
        settings: QSettings,
        context: Callable[[], tuple[str, dict, int, Any]],
        parent: QWidget | None = None,
    ) -> None:
        """
        Start offline, without model loading, network calls or remembered prompt data. Units:
        none.
        """
        super().__init__(parent)
        self.settings, self.context = settings, context
        self.worker: AssistantWorker | None = None
        self._engine_busy = False
        self._closing = False
        self._request: Any | None = None
        self._request_revision = -1
        self.review_request: Any | None = None
        self.packet: Any | None = None
        self.last_error: tuple[dict, str] | None = None
        self.error_dialog: ErrorDialog | None = None
        self._dialogs: list[QDialog] = []
        self.models: tuple[Any, ...] = ()
        self.last_test: Any | None = None
        self.last_test_request: Any | None = None
        self._defaults = engine_service.assistant_defaults()
        self.proposals_model = ProposalTableModel()
        self.probe_model = ProbeTableModel()
        self.setAccessibleName("Local Ollama assistant · optional and review only")
        self._build()
        # Long model/result hashes must wrap inside the dock, not enlarge a scroll canvas
        # whose horizontal scrollbar is intentionally absent. Do not clip safety text/actions.
        for caption in self.findChildren(QLabel):
            if caption.wordWrap():
                policy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
                policy.setHeightForWidth(True)
                caption.setSizePolicy(policy)
                caption.setMinimumWidth(0)
        self.context_changed()
        self._controls()

    @property
    def running(self) -> bool:
        """Stay busy until HTTP/process cleanup and queued signals have completed. Units: none."""
        return self.worker is not None and self.worker.running

    def _scroll_tab(self, title: str) -> QVBoxLayout:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setAccessibleName(title + " assistant controls")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        scroll.setWidget(content)
        self.tabs.addTab(scroll, title)
        return layout

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        self.chip = StatusChip("OFFLINE · FORMS READY", "info")
        layout.addWidget(self.chip)
        self.status = label(
            "Optional local helper. Connect explicitly; nothing is sent on startup.",
            "caption",
            wrap=True,
        )
        layout.addWidget(self.status)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName("Assistant and connection tabs")
        layout.addWidget(self.tabs, 1)
        main = self._scroll_tab("Assistant")
        self.context_label = label("", "caption", wrap=True)
        main.addWidget(self.context_label)
        self.mode = QComboBox()
        self.mode.setAccessibleName("Choose bounded assistant operation")
        self.mode.addItem("Suggest form inputs", "suggest")
        self.mode.addItem("Explain current result", "explain")
        self.mode.currentIndexChanged.connect(self._mode_changed)
        main.addWidget(self.mode)
        self.prompt_label = label("Your explicit inputs or result question", "caption", wrap=True)
        main.addWidget(self.prompt_label)
        self.prompt = QPlainTextEdit()
        self.prompt.setAccessibleName("Local assistant prompt · maximum 4000 characters")
        self.prompt.setPlaceholderText(
            "Example: web width 300 mm; overall depth 500 mm.\nDo not guess missing inputs."
        )
        self.prompt.setMinimumHeight(85)
        self.prompt.setMaximumHeight(130)
        self.prompt.textChanged.connect(self._prompt_changed)
        main.addWidget(self.prompt)
        self.counter = label("0 / 4000 characters", "caption")
        main.addWidget(self.counter)
        self.consent = QCheckBox("Send context to local Ollama")
        self.consent.setAccessibleName(
            "Allow explicit prompt and current form or result to local Ollama"
        )
        self.consent.toggled.connect(self._consent_changed)
        main.addWidget(self.consent, alignment=Qt.AlignmentFlag.AlignLeft)
        self.privacy = label(
            "Only on your click. No cloud route. Prompts are not saved or logged by struct_ai. "
            "Ollama has its own storage/log policy. No AI engineering or approval.",
            "caption",
            wrap=True,
        )
        main.addWidget(self.privacy)
        row = QHBoxLayout()
        self.generate_button = action("Propose inputs", self.generate)
        self.generate_button.setProperty("primary", True)
        self.cancel_button = action("Cancel", self.cancel)
        row.addWidget(self.generate_button, 1)
        row.addWidget(self.cancel_button)
        main.addLayout(row)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Local assistant request progress")
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 0)
        main.addWidget(self.progress)
        self.review_label = label(
            "UNTRUSTED AI · verify every field, value and quote. No automatic application.",
            "caption",
            wrap=True,
        )
        main.addWidget(self.review_label)
        self.table = QTableView()
        self.table.setAccessibleName("Untrusted field proposals · select rows to copy")
        self.table.setModel(self.proposals_model)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(150)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        for index, width in enumerate((40, 205, 110, 110, 260)):
            self.table.setColumnWidth(index, width)
        self.table.clicked.connect(self._show_row)
        main.addWidget(self.table)
        self.row_detail = text_box("Selected proposal exact before after and source quote")
        self.row_detail.setMinimumHeight(85)
        self.row_detail.setMaximumHeight(110)
        self.row_detail.hide()
        main.addWidget(self.row_detail)
        self.review_ack = QCheckBox("I reviewed fields, units and quotes")
        self.review_ack.setAccessibleName("Confirm independent review of selected suggested fields")
        self.review_ack.toggled.connect(self._controls)
        main.addWidget(self.review_ack, alignment=Qt.AlignmentFlag.AlignLeft)
        review_actions = QHBoxLayout()
        self.select_all_button = action("Select all", self.proposals_model.select_all)
        self.apply_button = action("Apply checked fields", self.apply_review)
        review_actions.addWidget(self.select_all_button)
        review_actions.addWidget(self.apply_button, 1)
        main.addLayout(review_actions)
        self.test_label = label(
            "FIXED PUBLIC TEST · no project data sent; not engineering or model approval.",
            "caption",
            wrap=True,
        )
        main.addWidget(self.test_label)
        self.test_table = QTableView()
        self.test_table.setAccessibleName("Fixed local model test results by case")
        self.test_table.setModel(self.probe_model)
        self.test_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.test_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.test_table.setAlternatingRowColors(True)
        self.test_table.setMinimumHeight(180)
        self.test_table.verticalHeader().hide()
        self.test_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.test_table.horizontalHeader().setStretchLastSection(True)
        self.test_table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        for index, width in enumerate((130, 70, 155, 75, 320)):
            self.test_table.setColumnWidth(index, width)
        self.test_table.clicked.connect(self._show_test_row)
        main.addWidget(self.test_table)
        self.test_detail = label("Select a case to see its observation.", "caption", wrap=True)
        self.test_detail.setAccessibleName("Selected local test case observation")
        main.addWidget(self.test_detail)
        self.save_test_button = action("Save test report to new file…", self.save_test_report)
        main.addWidget(self.save_test_button)
        self.close_test_button = action("Back to assistant", self.close_test_result)
        self.close_test_button.setToolTip("Closes this result; save the report first if needed.")
        main.addWidget(self.close_test_button)
        for widget in (
            self.test_label,
            self.test_table,
            self.test_detail,
            self.save_test_button,
            self.close_test_button,
        ):
            widget.hide()
        self.output = text_box("Assistant review notice or service-rendered result guide")
        self.output.setMinimumHeight(150)
        main.addWidget(self.output)
        self.copy_button = action("Copy displayed guide / notice", self.copy_output)
        main.addWidget(self.copy_button)
        self.meta = label("No current assistant review.", "caption", wrap=True)
        self.meta.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        main.addWidget(self.meta)
        utilities = QHBoxLayout()
        self.clear_button = action("Clear private text", self.clear_private_text)
        self.details_button = action("Error details", self.show_error_details)
        utilities.addWidget(self.clear_button)
        utilities.addWidget(self.details_button)
        main.addLayout(utilities)
        main.addWidget(action("Field names and units", self.show_field_guide))
        main.addStretch()
        connect = self._scroll_tab("Connection")
        connect.addWidget(label("Local Ollama", "subtitle"))
        connect.addWidget(label("Server address · this computer only", "caption", wrap=True))
        self.endpoint = QLineEdit(
            str(self.settings.value("assistant/endpoint", self._defaults["endpoint"]))
        )
        self.endpoint.setAccessibleName("Ollama loopback server address and port")
        self.endpoint.setMaxLength(200)
        self.endpoint.textChanged.connect(self._endpoint_changed)
        connect.addWidget(self.endpoint)
        self.connect_button = action("Connect / refresh models", self.connect_server)
        connect.addWidget(self.connect_button)
        self.model = QComboBox()
        self.model.setAccessibleName("Choose an installed local Q4 model")
        self.model.setMinimumContentsLength(10)
        self.model.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.model.addItem("Connect, then choose a model…", None)
        self.model.currentIndexChanged.connect(self._model_changed)
        connect.addWidget(self.model)
        self.model_info = label(
            "No model selected. Form-only mode is fully available.", "caption", wrap=True
        )
        self.model_info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        connect.addWidget(self.model_info)
        self.unload_button = action("Release selected model", self.unload)
        connect.addWidget(self.unload_button)
        self.test_button = action("Test Ollama · 30 fixed prompts…", self.run_test)
        self.test_button.setToolTip(
            "Sends only fixed public prompts, never the current form/result. Checks extraction "
            "and manual-only safety; failures are retained. Not live-model or design approval."
        )
        connect.addWidget(self.test_button)
        self.pull_button = action("Download recommended 1.5B Q4…", self.confirm_download)
        connect.addWidget(self.pull_button)
        self.vision_pull_button = action(
            "Download optional PDF vision candidate…", self.confirm_vision_download
        )
        connect.addWidget(self.vision_pull_button)
        connect.addWidget(
            label(
                "PDF vision candidate: Qwen3-VL 2B Q4, about 1.9 GB; Ollama 0.12.7 or newer. "
                "Its compatibility, drawing accuracy and hardware needs are not verified here. "
                "The recommended text-only model cannot inspect a page image.",
                "caption",
                wrap=True,
            )
        )
        connect.addWidget(
            label(
                (
                    "Recommended: Qwen2.5 1.5B Instruct Q4_K_M. A download is roughly 1 GB; "
                    "allow extra disk/RAM. 3B Q4 is optional within the displayed bounds. 4 GB "
                    "hardware performance is not yet accepted. Weights remain in Ollama, not "
                    "in struct_ai."
                ),
                "caption",
                wrap=True,
            )
        )
        connect.addWidget(action("Use forms only", self.form_only))
        connect.addWidget(label("Setup without a command prompt", "subtitle", wrap=True))
        connect.addWidget(
            label(
                (
                    "1. Install and start the official Ollama desktop app.\n2. Here, Connect / "
                    "refresh models.\n3. Download the recommended model with explicit consent, "
                    "or select an installed one.\n4. Open Assistant, enter explicit "
                    "values/units, allow the local request and review.\n\nThis app cannot "
                    "install/start the Ollama server for you. No Jan integration is included. "
                    "Offline? Continue with the normal section forms; no engineering feature "
                    "needs AI."
                ),
                "caption",
                wrap=True,
            )
        )
        connect.addWidget(action("Official Ollama releases…", self.open_download_page))
        connect.addStretch()
        self.proposals_model.selection_changed.connect(self._selection_changed)

    def _selection_changed(self) -> None:
        self.review_ack.setChecked(False)
        self._controls()

    def _mode_changed(self) -> None:
        if not hasattr(self, "table"):
            return
        self.invalidate_review()
        is_suggest = self.mode.currentData() == "suggest"
        for widget in (
            self.review_label,
            self.table,
            self.review_ack,
            self.select_all_button,
            self.apply_button,
        ):
            widget.setVisible(is_suggest)
        self.row_detail.hide()
        self.output.setMinimumHeight(150 if is_suggest else 320)
        self.generate_button.setText("Propose inputs" if is_suggest else "Explain returned checks")
        self._controls()

    def _prompt_changed(self) -> None:
        if not hasattr(self, "counter"):
            return
        size = len(self.prompt.toPlainText())
        self.counter.setText(
            f"{size:,} / {PROMPT_LIMIT:,} characters"
            + (" · too long, shorten explicitly" if size > PROMPT_LIMIT else "")
        )
        self.invalidate_review()
        self._controls()

    def _consent_changed(self, checked: bool) -> None:
        if not checked and self.running:
            self.cancel()
        self._controls()

    def _set_test_view(self, visible: bool) -> None:
        """Show the results without irrelevant prompt/application controls. Units: none."""
        for widget in (
            self.context_label,
            self.mode,
            self.prompt_label,
            self.prompt,
            self.counter,
            self.consent,
            self.privacy,
            self.generate_button,
        ):
            widget.setVisible(not visible)
        for widget in (
            self.test_label,
            self.test_table,
            self.test_detail,
            self.save_test_button,
            self.close_test_button,
        ):
            widget.setVisible(visible)

    def close_test_result(self) -> None:
        """Return to review mode without applying anything; the user may save first."""
        self.invalidate_review()
        self.status.setText("Test result closed. No fields were applied.")
        self.chip.set_status("REVIEW ONLY · NOT DESIGN", "info")
        self._controls()

    def invalidate_review(self) -> None:
        """Any context/prompt/selection change discards old approval and output. Units: none."""
        if not hasattr(self, "output"):
            return
        self._set_test_view(False)
        self.packet = self.review_request = None
        self.proposals_model.set_proposals(())
        self.review_ack.setChecked(False)
        self.last_test = self.last_test_request = None
        self.probe_model.set_outcomes(())
        is_suggest = self.mode.currentData() == "suggest"
        for widget in (
            self.review_label,
            self.table,
            self.review_ack,
            self.select_all_button,
            self.apply_button,
        ):
            widget.setVisible(is_suggest)
        self.output.clear()
        self.row_detail.clear()
        self.row_detail.hide()
        self.meta.setText("No current assistant review.")
        self.meta.setToolTip("")
        if self.running and self._request.action in ("suggest", "explain"):
            self.cancel()

    def context_changed(self) -> None:
        """
        Called on form edits/new results/reopen; historical results are not current. Units:
        source.
        """
        self.invalidate_review()
        tool, _fields, _revision, run = self.context()
        self.context_label.setText(
            "Section: "
            + tool.replace("_", " ")
            + "\n"
            + (
                "Current result: " + run.result_hash[:16] + "…"
                if run
                else "No current result to explain."
            )
        )
        self._controls()

    def _endpoint_changed(self) -> None:
        self.models = ()
        self.model.blockSignals(True)
        self.model.clear()
        self.model.addItem("Connect, then choose a model…", None)
        self.model.blockSignals(False)
        self.model.setToolTip("")
        self.model_info.setToolTip("")
        self.model_info.setText("Address changed. Connect explicitly; no request was sent.")
        self.invalidate_review()
        self._controls()

    def _model_changed(self) -> None:
        self.invalidate_review()
        model = self.model.currentData()
        if model is not None:
            self.model_info.setText(
                f"{model.name}\nServer-reported: {model.parameter_size} · {model.quantization} · "
                f"{model.size_bytes:,} bytes (not measured)\n"
                "Server-reported SHA-256 (not independently verified; two lines):\n"
                f"{model.digest[:32]}\n{model.digest[32:]}\n{model.reason}"
            )
            self.model.setToolTip(f"{model.name}\nServer-reported SHA-256: {model.digest}")
            self.model_info.setToolTip(f"Server-reported, not verified SHA-256: {model.digest}")
            self.settings.setValue("assistant/model", model.name)
            self.settings.setValue("assistant/model_digest", model.digest)
        else:
            self.model.setToolTip("")
            self.model_info.setToolTip("")
            self.model_info.setText("No model selected. Form-only mode is fully available.")
        self._controls()

    def _controls(self) -> None:
        if not hasattr(self, "model"):
            return
        idle = not self.running and not self._engine_busy
        model = self.model.currentData()
        _tool, _fields, _revision, run = self.context()
        ready = (
            idle
            and model is not None
            and self.consent.isChecked()
            and 0 < len(self.prompt.toPlainText().strip()) <= PROMPT_LIMIT
            and len(self.prompt.toPlainText()) <= PROMPT_LIMIT
            and (self.mode.currentData() == "suggest" or run is not None)
        )
        self.generate_button.setEnabled(ready)
        for control in (
            self.endpoint,
            self.model,
            self.mode,
            self.prompt,
            self.connect_button,
            self.pull_button,
            self.vision_pull_button,
            self.consent,
        ):
            control.setEnabled(idle)
        self.unload_button.setEnabled(idle and model is not None)
        self.test_button.setEnabled(idle and model is not None)
        self.cancel_button.setVisible(self.running)
        self.cancel_button.setEnabled(self.running)
        self.progress.setVisible(self.running)
        self.table.setEnabled(idle)
        self.select_all_button.setEnabled(idle and bool(self.proposals_model.proposals))
        self.review_ack.setEnabled(idle and bool(self.proposals_model.selected))
        self.apply_button.setEnabled(
            idle
            and self.packet is not None
            and bool(self.proposals_model.selected)
            and self.review_ack.isChecked()
        )
        self.details_button.setEnabled(self.last_error is not None)
        self.copy_button.setEnabled(bool(self.output.toPlainText()))
        self.save_test_button.setEnabled(idle and self.last_test is not None)

    def set_engine_busy(self, busy: bool) -> None:
        """
        Do not initiate ANY assistant I/O during section/solver work in this desktop. Units:
        none.
        """
        was_busy = self._engine_busy
        self._engine_busy = busy
        if was_busy and not busy:
            self.status.setText(
                "The other task finished. Local assistant requests are optional; "
                "current section results can be explained."
            )
        if busy:
            self.status.setText(
                "Assistant controls are paused while another local task is active. "
                "The active task may be PDF review or a calculation."
            )
        self._controls()

    def _start(self, request: Any) -> None:
        if self.running or self._engine_busy or self._closing:
            return
        if self.worker is not None:
            self.worker.close()
            self.worker.deleteLater()
        self.invalidate_review()
        self.last_error = None
        self._request = request
        self._request_revision = self.context()[2]
        self.worker = AssistantWorker(request, self)
        worker = self.worker
        worker.progressed.connect(self.status.setText)
        worker.succeeded.connect(self._receive)
        worker.failed.connect(self._failed)
        worker.cancelled.connect(self._cancelled)
        worker.finished.connect(self._finished)
        self.chip.set_status("LOCAL REQUEST RUNNING", "info")
        if request.action == "test":
            # The live Cancel button is on Assistant, not the Connection tab.
            self.tabs.setCurrentIndex(0)
        try:
            worker.start()
            self.busy_changed.emit(True)
            self.state_changed.emit("LOCAL AI REQUEST")
            self._controls()
        except Exception as error:
            self._exception(error)
            self._finished()

    def connect_server(self) -> None:
        try:
            request = engine_service.make_assistant_request("connect", self.endpoint.text())
            self._start(request)
        except Exception as error:
            self._exception(error)

    def generate(self) -> None:
        if not self.generate_button.isEnabled() or self._engine_busy or self.running:
            return
        tool, fields, _revision, run = self.context()
        model = self.model.currentData()
        try:
            request = engine_service.make_assistant_request(
                self.mode.currentData(),
                self.endpoint.text(),
                model=model.name,
                digest=model.digest,
                tool_id=tool,
                fields=fields,
                prompt=self.prompt.toPlainText(),
                run=run if self.mode.currentData() == "explain" else None,
            )
            self._start(request)
        except Exception as error:
            self._exception(error)

    def run_test(self) -> None:
        """Explicit confirmation then one cancellable fixed-prompt suite. Units: seconds."""
        if self.running or self._engine_busy:
            return
        model = self.model.currentData()
        if model is None:
            QMessageBox.information(
                self,
                "Choose a model",
                "Connect and select an installed local model before testing.",
            )
            return
        answer = QMessageBox.question(
            self,
            "Test local Ollama",
            (
                f"Run 30 fixed public test prompts with:\n\n{model.name}\n"
                f"Server-reported SHA-256 (not independently verified): {model.digest}\n\n"
                "No project, form, prompt or result data is sent. Each prompt may take several "
                "seconds; Cancel remains available. Results are a bounded local behaviour "
                "check, not engineering approval or an independent runtime attestation."
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            self.status.setText("Local model test cancelled before any request.")
            return
        try:
            request = engine_service.make_assistant_request(
                "test", self.endpoint.text(), model=model.name, digest=model.digest
            )
            self._start(request)
        except Exception as error:
            self._exception(error)

    def _receive(self, payload: Any) -> None:
        if self._closing:
            return
        try:
            request = self._request
            if (
                request.endpoint
                != engine_service.make_assistant_request("connect", self.endpoint.text()).endpoint
            ):
                self.status.setText("Address changed. Late reply discarded.")
                return
            if request.action in ("suggest", "explain"):
                tool, fields, revision, run = self.context()
                if (
                    revision != self._request_revision
                    or tool != request.tool_id
                    or fields != request.fields
                    or self.prompt.toPlainText() != request.prompt
                    or not self.consent.isChecked()
                    or self.mode.currentData() != request.action
                    or (
                        request.action == "explain"
                        and (run is None or run.model_dump(mode="json") != request.run)
                    )
                ):
                    self.status.setText(
                        "Context changed. Late assistant reply discarded; request a fresh review."
                    )
                    return
            packet = engine_service.validate_assistant_reply(payload, request)
            if request.action == "test":
                failures = sum(not case.passed for case in packet.reply.probes)
                self.last_test, self.last_test_request = packet, request
                self.probe_model.set_outcomes(packet.reply.probes)
                for widget in (
                    self.review_label,
                    self.table,
                    self.review_ack,
                    self.select_all_button,
                    self.apply_button,
                    self.row_detail,
                ):
                    widget.hide()
                self._set_test_view(True)
                self.test_detail.setText("Select a case to see its observation.")
                if failures:
                    first = next(i for i, case in enumerate(packet.reply.probes) if not case.passed)
                    QTimer.singleShot(0, lambda: self._focus_failed_test(packet, first))
                self.output.setPlainText(packet.reply.text)
                self.meta.setText(
                    "Report SHA-256 (integrity, not attestation; two lines):\n"
                    f"{packet.reply_hash[:32]}\n{packet.reply_hash[32:]}"
                )
                self.meta.setToolTip("Report content SHA-256: " + packet.reply_hash)
                self.status.setText(
                    f"Local model test complete: {len(packet.reply.probes)} cases, "
                    f"{failures} failed. Fixed public prompts only; not engineering approval."
                )
                self.chip.set_status(
                    "MODEL TEST PASS · FIXED PROMPTS"
                    if failures == 0
                    else f"MODEL TEST FAILED · {failures} CASE(S)",
                    "success" if failures == 0 else "danger",
                )
                self.tabs.setCurrentIndex(0)
                self._controls()
                return
            if request.action in ("connect", "pull"):
                self.models = packet.reply.models
                self.model.blockSignals(True)
                self.model.clear()
                self.model.addItem("Choose an installed local model…", None)
                for model in self.models:
                    if model.usable:
                        self.model.addItem(f"{model.name} · {model.quantization}", model)
                self.model.blockSignals(False)
                self.settings.setValue("assistant/endpoint", request.endpoint)
                self.model.setToolTip("")
                self.model_info.setToolTip("")
                self.model_info.setText(packet.reply.text)
                self.status.setText(
                    "Connected. Choose a model in Connection, then review requests in Assistant."
                )
                self.chip.set_status("CONNECTED · NO AUTO-RUN", "info")
            else:
                self.status.setText(
                    "Review ready. No fields changed and no calculation started."
                    if request.action == "suggest"
                    else "Service-rendered guide / model state returned."
                )
                self.chip.set_status("REVIEW ONLY · NOT DESIGN", "info")
            self.output.setPlainText(packet.reply.text)
            if request.action in ("suggest", "explain"):
                self.packet, self.review_request = packet, request
                self.proposals_model.set_proposals(packet.reply.proposals)
                self.meta.setText(
                    f"Model: {packet.reply.model_name}\nModel SHA-256 (two lines):\n"
                    f"{packet.reply.model_digest[:32]}\n{packet.reply.model_digest[32:]}\n"
                    f"Review SHA-256 (two lines):\n{packet.reply_hash[:32]}\n"
                    f"{packet.reply_hash[32:]}"
                )
                self.meta.setToolTip(
                    f"Model: {packet.reply.model_digest}\nReview: {packet.reply_hash}"
                )
                if packet.reply.proposals:
                    self.table.setCurrentIndex(self.proposals_model.index(0, 1))
                    self._show_row(self.proposals_model.index(0, 1))
            self._controls()
        except Exception as error:
            self._exception(error)

    def _focus_failed_test(self, packet: Any, row: int) -> None:
        """Reveal the first failure after layout, unless the test was already invalidated."""
        if self.last_test is not packet:
            return
        index = self.probe_model.index(row, 0)
        self.test_table.setCurrentIndex(index)
        self.test_table.scrollTo(index, QAbstractItemView.ScrollHint.PositionAtCenter)
        self._show_test_row(index)

    def _show_test_row(self, index: Any) -> None:
        if index.isValid() and 0 <= index.row() < len(self.probe_model.outcomes):
            case = self.probe_model.outcomes[index.row()]
            self.test_detail.setText(
                f"{case.case_id} · {case.tool_id} · {'PASS' if case.passed else 'FAIL'} "
                f"· {case.seconds:.3f} s\n{case.reason}"
            )

    def save_test_report(self) -> None:
        """An explicit, new-file-only export; nothing is saved automatically. Units: JSON."""
        if self.last_test is None or self.last_test_request is None or self.running:
            return
        path, _filter = QFileDialog.getSaveFileName(
            self,
            "Save fixed-prompt test report to a NEW file",
            "",
            "JSON test report (*.json)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.save_test_to(Path(path))

    def save_test_to(self, path: Path) -> bool:
        if self.last_test is None or self.last_test_request is None or self.running:
            return False
        try:
            engine_service.export_assistant_test_report(
                path, self.last_test, self.last_test_request
            )
            self.status.setText(
                f"Test report saved to {path.name}. Integrity hash is not independent attestation."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False

    def _show_row(self, index: Any) -> None:
        if index.isValid() and 0 <= index.row() < len(self.proposals_model.proposals):
            row = self.proposals_model.proposals[index.row()]
            self.row_detail.setPlainText(
                f"{row.path}\nBefore: {row.before!r}\nProposed: {row.value!r}\n"
                f"Your exact quote: {row.quote}"
            )
            self.row_detail.show()

    def apply_review(self) -> None:
        if not self.apply_button.isEnabled() or self.packet is None or self.review_request is None:
            return
        tool, fields, revision, _run = self.context()
        try:
            if revision != self._request_revision:
                raise RuntimeError("This review is stale. Request a new suggestion.")
            changed = engine_service.apply_assistant_proposal(
                self.packet,
                self.review_request,
                tool_id=tool,
                current_fields=fields,
                selected_paths=[
                    p.path
                    for p in self.proposals_model.proposals
                    if p.path in self.proposals_model.selected
                ],
            )
            self.fields_applied.emit(changed)
            self.invalidate_review()
            self.status.setText(
                "Selected fields copied. Acknowledgements reset to No. Complete/review the "
                "form, then Run yourself."
            )
            self.chip.set_status("DRAFT UPDATED · NOT RUN", "warning")
        except Exception as error:
            self._exception(error)
        self._controls()

    def cancel(self) -> None:
        if self.running:
            self.worker.cancel()
            self.cancel_button.setEnabled(False)
            self.chip.set_status("CANCELLING / RELEASING", "warning")
            self.status.setText(
                "Stopping the HTTP process; queued replies are discarded. Checking model release…"
            )

    def _cancelled(self, _message: str) -> None:
        self.packet = self.review_request = None
        self.proposals_model.set_proposals(())
        self.status.setText(
            "Cancelled. No changes applied. Other Ollama clients may still use models; "
            "partial downloads remain in Ollama."
        )
        self.chip.set_status("CANCELLED · FORMS READY", "info")

    def _finished(self) -> None:
        if self._closing:
            return
        self.busy_changed.emit(False)
        self.state_changed.emit("LOCAL AI OPTIONAL")
        self._controls()

    def _failed(self, error: dict, details: str) -> None:
        self.last_error = (error, details)
        self.packet = self.review_request = None
        self.proposals_model.set_proposals(())
        self.chip.set_status("AI UNAVAILABLE · FORMS READY", "warning")
        self.status.setText(error["message"])
        self.output.setPlainText(
            "Nothing was applied. Normal section forms remain available.\n\n" + error["message"]
        )
        self._controls()

    def _exception(self, error: Exception) -> None:
        payload = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": "Assistant action could not complete. No changes applied.",
                "clause": "LOCAL ASSISTANT UI CONTRACT",
                "value": type(error).__name__,
                "limit": "valid explicit request and current review",
            }
        )
        self._failed(
            payload,
            "Assistant action: " + type(error).__name__ + ". Private context is not logged.",
        )

    def show_error_details(self) -> None:
        if self.last_error is None:
            return
        dialog = ErrorDialog(
            *self.last_error,
            self,
            title="Local assistant action failed",
            headline="No assistant changes were applied",
        )
        self.error_dialog = dialog
        self._dialogs.append(dialog)
        dialog.show()

    def unload(self) -> None:
        model = self.model.currentData()
        if model is not None:
            try:
                self._start(
                    engine_service.make_assistant_request(
                        "unload", self.endpoint.text(), model=model.name
                    )
                )
            except Exception as error:
                self._exception(error)

    def confirm_download(self) -> None:
        if self.running or self._engine_busy:
            return
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Download optional Ollama model?")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(
            "Download "
            + self._defaults["recommended_model"]
            + " through your local Ollama server? Approximately 1 GB plus cache/disk overhead. "
            "This contacts Ollama's model registry, accepts no engineering defaults, and "
            "does not run a calculation. Review the model licence in Ollama. Cancelled "
            "downloads may leave resumable files there. Ollama must already be running."
        )
        dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            return
        try:
            self._start(
                engine_service.make_assistant_request(
                    "pull",
                    self.endpoint.text(),
                    model=self._defaults["recommended_model"],
                    download_confirmed=True,
                )
            )
        except Exception as error:
            self._exception(error)

    def confirm_vision_download(self) -> None:
        """Explicitly opt into the fixed candidate; never select or run it automatically."""
        if self.running or self._engine_busy:
            return
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Download optional PDF vision candidate?")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(
            "Download "
            + self._defaults["vision_candidate_model"]
            + " through local Ollama? About 1.9 GB plus overhead, requiring Ollama "
            "0.12.7 or newer. "
            "This contacts Ollama's model registry. Compatibility, drawing accuracy, memory use "
            "and performance have not been validated here. Check its licence. Partial files "
            "may remain in Ollama. No PDF is sent and no model is selected or run by this action."
        )
        dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            return
        try:
            self._start(
                engine_service.make_assistant_request(
                    "pull",
                    self.endpoint.text(),
                    model=self._defaults["vision_candidate_model"],
                    download_confirmed=True,
                )
            )
        except Exception as error:
            self._exception(error)

    def show_field_guide(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Exact section fields · explicit units only")
        dialog.resize(760, 560)
        layout = QVBoxLayout(dialog)
        box = text_box("Schema-owned assistant field names and units")
        box.setPlainText(engine_service.assistant_field_guide(self.context()[0]))
        layout.addWidget(box)
        layout.addWidget(
            action("Copy field guide", lambda: QApplication.clipboard().setText(box.toPlainText()))
        )
        layout.addWidget(action("Close", dialog.accept))
        self._dialogs.append(dialog)
        dialog.show()

    def open_download_page(self) -> None:
        if not QDesktopServices.openUrl(QUrl("https://github.com/ollama/ollama/releases/latest")):
            self.status.setText(
                "Could not open a browser. Visit the official github.com/ollama/ollama "
                "releases page."
            )

    def copy_output(self) -> None:
        """
        Copy only on explicit action; this is not a signed/exported engineering report. Units:
        source.
        """
        QApplication.clipboard().setText(self.output.toPlainText())

    def clear_private_text(self) -> None:
        self.cancel()
        self.prompt.clear()
        self.invalidate_review()
        self.last_error = None
        self._controls()

    def form_only(self) -> None:
        self.consent.setChecked(False)
        self.clear_private_text()
        self.model.setCurrentIndex(0)
        self.status.setText(
            "Form-only mode. No further model requests; server installation is optional."
        )
        self.chip.set_status("FORM-ONLY MODE", "info")

    def resume_after_failed_shutdown(self, *, task_cancelled: bool = False) -> None:
        """Restore controls if another window or worker prevented the main window closing."""
        self._closing = False
        if task_cancelled:
            self._cancelled("Cancelled while attempting to close.")
            self.state_changed.emit("LOCAL AI OPTIONAL")
        self._controls()

    def shutdown(self) -> None:
        """
        Close only our worker/dialogs, never terminate a shared Ollama server. Units: bounded
        wait.
        """
        self._closing = True
        try:
            if self.worker is not None:
                self.worker.close()
        except Exception:
            self._closing = False
            raise
        for dialog in self._dialogs:
            dialog.close()
