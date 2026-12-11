"""
Native workspace for implemented section services; never pretend whole-building design. Units:
source.
"""

from __future__ import annotations

import logging
import traceback
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QSettings, QSortFilterProxyModel, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QApplication,
    QBoxLayout,
    QCheckBox,
    QComboBox,
    QDialog,
    QDockWidget,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QScrollBar,
    QSplitter,
    QStackedWidget,
    QTableView,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from struct_ai.exceptions import EngineeringError
from struct_ai.gui.models.section_tables import ReturnedQuantitiesModel, SectionChecksModel
from struct_ai.gui.theme.stylesheet import stylesheet
from struct_ai.gui.theme.tokens import ThemeName
from struct_ai.gui.widgets.assistant_panel import AssistantPanel
from struct_ai.gui.widgets.building_intake import BuildingIntake
from struct_ai.gui.widgets.error_dialog import ErrorDialog
from struct_ai.gui.widgets.frame_multicase import MultiFrameWidget
from struct_ai.gui.widgets.grid_frame import GridFrameWidget
from struct_ai.gui.widgets.interaction_plot import InteractionPlot
from struct_ai.gui.widgets.load_combinations import LoadCombinationWidget
from struct_ai.gui.widgets.primitives import Card, StatusChip, label
from struct_ai.gui.widgets.section_form import SectionForm
from struct_ai.gui.widgets.seismic_arithmetic import SeismicArithmeticWidget
from struct_ai.gui.widgets.seismic_spectrum import SeismicSpectrumWidget
from struct_ai.gui.widgets.seismic_weight import SeismicWeightWidget
from struct_ai.gui.widgets.surface_loads import SurfaceLoadsWidget
from struct_ai.gui.workers.section_worker import SectionWorker
from struct_ai.services import engine_service

PAGES = (
    "Project",
    "Model",
    "Loads & seismic",
    "Analysis",
    "Beams",
    "Columns",
    "Checks",
    "Outputs",
    "Settings",
)


def button(text: str, callback: Any, *, primary: bool = False) -> QPushButton:
    """Create a labelled action, not a placeholder control. Units: none."""
    result = QPushButton(text.replace("&", "&&"))
    result.setAccessibleName(text)
    result.setProperty("primary", primary)
    result.clicked.connect(lambda _checked=False: callback())
    return result


def accessible_children(root: QWidget) -> None:
    """Name Qt-created table headers/scrollbars as well as explicit controls. Units: none."""
    types = (
        QAbstractButton,
        QAbstractItemView,
        QLineEdit,
        QComboBox,
        QScrollArea,
        QScrollBar,
        QPlainTextEdit,
    )
    for widget in root.findChildren(QWidget):
        if isinstance(widget, types) and not widget.accessibleName():
            parent = widget.parentWidget()
            context = (parent.accessibleName() if parent is not None else "") or "Workspace"
            widget.setAccessibleName(context + " · " + type(widget).__name__)


def read_only_text(name: str) -> QPlainTextEdit:
    """
    Keep reports/input text inert: no HTML, external resources or link navigation. Units:
    source.
    """
    box = QPlainTextEdit()
    box.setReadOnly(True)
    box.setAccessibleName(name)
    box.setMinimumHeight(160)
    return box


class DesignerWindow(QMainWindow):
    """UI for actual beam/column section services, not full-building design. Units: source."""

    def __init__(
        self, *, settings: QSettings | None = None, theme: ThemeName | None = None
    ) -> None:
        super().__init__()
        self.setMinimumSize(1100, 700)
        self.resize(1366, 768)
        self.setAccessibleName("struct_ai structural workspace · draft section tools")
        self.settings = settings if settings is not None else QSettings()
        self.tools = engine_service.list_section_tools()
        self.audit = engine_service.list_code_constants()
        self._ack_revision = "desktop-sections-v1:" + self.audit.data_digest
        self.acknowledged = (
            self.settings.value("review/desktop_acknowledgement") == self._ack_revision
        )
        self.acknowledgement_dialog: QDialog | None = None
        self.error_dialog: ErrorDialog | None = None
        self.worker: SectionWorker | None = None
        self.current_run: Any | None = None
        self._last_pad_run: Any | None = None
        self.historical_run: Any | None = None
        self.file_path: Path | None = None
        self.file_digest: str | None = None
        self.dirty = False
        self._closing = False
        self._section_busy = False
        self._revision = 0
        self._run_revision = -1
        self._active_tool = self.tools[0].id
        self._dialogs: list[QDialog] = []
        self._diagnostics: list[Any] = []
        self.checks_model = SectionChecksModel()
        self.quantities_model = ReturnedQuantitiesModel()
        self._build_ui()
        stored = self.settings.value("appearance/theme")
        system_dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        self.apply_theme(
            theme
            or (stored if stored in ("light", "dark") else "dark" if system_dark else "light"),
            persist=False,
        )
        self._shortcuts = []
        for key, action in (
            ("Ctrl+R", self.start_run),
            ("Ctrl+S", self.save_workspace),
            ("Ctrl+Shift+S", self.save_workspace_as),
            ("Ctrl+O", self.open_workspace),
            ("Ctrl+N", self.new_workspace),
            ("Escape", self.cancel_run),
        ):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(action)
            self._shortcuts.append(shortcut)
        self.show_page("Project")
        self._refresh_document_label()
        self._set_busy(False)
        accessible_children(self)
        QTimer.singleShot(0, self.ensure_acknowledgement)

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("workspace")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        body = QHBoxLayout()
        body.setSpacing(0)
        body.addWidget(self._sidebar())
        main = QVBoxLayout()
        main.setSpacing(0)
        main.addWidget(self._topbar())
        banner = QFrame()
        banner.setObjectName("scopeBanner")
        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(20, 10, 20, 10)
        self.notice = label(
            "UNVERIFIED DRAFT DATA · no current section calculation. Not a building design.",
            "caption",
            wrap=True,
        )
        banner_layout.addWidget(self.notice)
        main.addWidget(banner)
        self.pages = QStackedWidget()
        self.pages.setAccessibleName("Workspace pages")
        self.page_widgets: dict[str, QWidget] = {}
        definitions = {
            "Project": self._project_page,
            "Model": lambda: self._blocked_page(
                "Building model",
                "No complete whole-building BuildingInput model has been implemented.",
                "The current tools check independently supplied section/component inputs. "
                "They do not "
                "establish storeys, grids, diaphragms, regularity or a valid G+4 building model. "
                "The separate regular-grid frame experiment is not a building model.",
                "Building model creation is unavailable",
            ),
            "Loads & seismic": self._loads_page,
            "Analysis": self._analysis_page,
            "Beams": self._beams_page,
            "Columns": self._columns_page,
            "Checks": self._checks_page,
            "Outputs": self._outputs_page,
            "Settings": self._settings_page,
        }
        for name in PAGES:
            widget = definitions[name]()
            widget.setObjectName("pageCanvas")
            self.page_widgets[name] = widget
            self.pages.addWidget(widget)
        main.addWidget(self.pages, 1)
        body.addLayout(main, 1)
        outer.addLayout(body, 1)
        footer = QFrame()
        footer.setObjectName("footer")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(20, 10, 20, 10)
        self.draft_notice = label(
            "DRAFT: must be reviewed and sealed by a licensed structural engineer.",
            "caption",
            wrap=True,
        )
        footer_layout.addWidget(self.draft_notice, 1)
        self.ai_state = label("LOCAL FORMS / AI OPTIONAL", "caption")
        footer_layout.addWidget(self.ai_state)
        outer.addWidget(footer)
        self.setCentralWidget(root)
        self._build_assistant()

    def _sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 20, 14, 14)
        layout.setSpacing(5)
        layout.addWidget(label("struct_ai", "brand"))
        layout.addWidget(label("TRACEABLE ENGINEERING", "caption"))
        layout.addSpacing(14)
        self.nav_buttons: dict[str, QPushButton] = {}
        for index, name in enumerate(PAGES, 1):
            control = button(f"{index:02}   {name}", lambda name=name: self.show_page(name))
            control.setProperty("nav", True)
            control.setProperty("desktopNav", True)
            control.setAccessibleName(name + " page")
            layout.addWidget(control)
            self.nav_buttons[name] = control
        layout.addStretch()
        self.assistant_button = button("Local assistant", self.toggle_assistant)
        layout.addWidget(self.assistant_button)
        layout.addWidget(
            label("DRAFT SECTION TOOLS\nNot full-building design", "caption", wrap=True)
        )
        return sidebar

    def _topbar(self) -> QFrame:
        topbar = QFrame()
        topbar.setObjectName("topbar")
        layout = QBoxLayout(QBoxLayout.Direction.LeftToRight, topbar)
        self._topbar_layout = layout
        layout.setContentsMargins(20, 12, 20, 12)
        title_widget = QWidget()
        title = QVBoxLayout(title_widget)
        title.setContentsMargins(0, 0, 0, 0)
        title.setSpacing(3)
        self.page_eyebrow = label("WORKSPACE / PROJECT", "caption")
        self.page_title = label("Project", "title")
        title.addWidget(self.page_eyebrow)
        title.addWidget(self.page_title)
        layout.addWidget(title_widget, 1)
        actions_widget = QWidget()
        actions = QHBoxLayout(actions_widget)
        actions.setContentsMargins(0, 0, 0, 0)
        self.state_chip = StatusChip("NOT RUN", "info")
        actions.addWidget(self.state_chip)
        self.new_button = button("New section", self.new_workspace)
        self.new_button.setToolTip("Ctrl+N · new empty section calculation")
        self.open_button = button("Open section", self.open_workspace)
        self.open_button.setToolTip("Ctrl+O · open a section workspace, not BuildingInput")
        self.save_button = button("Save section", self.save_workspace)
        self.save_button.setToolTip("Ctrl+S · save the section draft and any returned result")
        self.theme_button = button("Dark theme", self.toggle_theme)
        self.theme_button.setAccessibleName("Toggle light and dark theme")
        for widget in (self.new_button, self.open_button, self.save_button, self.theme_button):
            actions.addWidget(widget)
        layout.addWidget(actions_widget)
        return topbar

    def _page(self) -> tuple[QScrollArea, QVBoxLayout]:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setAccessibleName("Page content")
        content = QWidget()
        content.setObjectName("pageCanvas")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        scroll.setWidget(content)
        return scroll, layout

    def _project_page(self) -> QWidget:
        page, layout = self._page()
        intake_card = Card()
        self.building_intake = BuildingIntake(
            self.show_assistant_connection, self._selected_pdf_model, self
        )
        intake_card.content.addWidget(self.building_intake)
        layout.addWidget(intake_card)
        hero = Card()
        hero.content.setContentsMargins(24, 24, 24, 24)
        hero.content.addWidget(label("YOUR ENGINEERING WORKSPACE", "eyebrow"))
        hero.content.addWidget(
            label("From explicit inputs\nto inspectable checks.", "hero", wrap=True)
        )
        hero.content.addWidget(
            label(
                "Use the beam, column and axial-pad tools here—guided inputs, calculations, "
                "checks and reports. No command prompt is required. Whole-building design "
                "is not yet implemented.",
                "muted",
                wrap=True,
            )
        )
        actions = QHBoxLayout()
        self.open_beams_button = button(
            "Open beam calculations  →", lambda: self.show_page("Beams"), primary=True
        )
        actions.addWidget(self.open_beams_button)
        actions.addWidget(button("Open saved section", self.open_workspace))
        actions.addStretch()
        hero.content.addLayout(actions)
        layout.addWidget(hero)
        summary = QHBoxLayout()
        for heading, value, detail in (
            ("Implemented tools", str(len(self.tools)), "Sections / pad subchecks · draft only"),
            (
                "Catalogue records",
                str(len(self.audit.unverified)),
                "All unverified · not the per-run use count",
            ),
            ("Building design", "NOT AVAILABLE", "Engineering and acceptance gates remain"),
        ):
            card = Card()
            card.content.addWidget(label(heading, "caption"))
            card.content.addWidget(label(value, "title", wrap=True))
            card.content.addWidget(label(detail, "caption", wrap=True))
            summary.addWidget(card)
        layout.addLayout(summary)
        current = Card()
        current.content.addWidget(label("Current section workspace", "subtitle"))
        self.document_label = label("Unsaved · empty inputs", wrap=True)
        current.content.addWidget(self.document_label)
        current.content.addWidget(
            label(
                "A section workspace stores one calculation's editable fields, engine version "
                "and integrity-bound result history. It is not a BuildingInput project. Reopening "
                "a saved result requires a fresh run before displaying current checks.",
                "caption",
                wrap=True,
            )
        )
        current.content.addWidget(button("Save section as…", self.save_workspace_as))
        layout.addWidget(current)
        layout.addStretch()
        return page

    def _blocked_page(self, title: str, reason: str, detail: str, action_text: str) -> QWidget:
        page, layout = self._page()
        card = Card()
        card.content.addWidget(StatusChip("NOT IMPLEMENTED · NO RESULTS PRODUCED", "warning"))
        card.content.addWidget(label(title, "hero", wrap=True))
        card.content.addWidget(label(reason, "subtitle", wrap=True))
        card.content.addWidget(label(detail, "muted", wrap=True))
        disabled = button(action_text, lambda: None)
        disabled.setEnabled(False)
        disabled.setToolTip(reason + " No placeholder calculation is performed.")
        card.content.addWidget(disabled)
        card.content.addWidget(
            button("Go to implemented beam tools", lambda: self.show_page("Beams"))
        )
        layout.addWidget(card)
        layout.addStretch()
        return page

    def _loads_page(self) -> QWidget:
        page, layout = self._page()
        load_card = Card()
        self.load_combinations_widget = LoadCombinationWidget(self)
        load_card.content.addWidget(self.load_combinations_widget)
        layout.addWidget(load_card)
        self.seismic_arithmetic = SeismicArithmeticWidget(self)
        weight_card = Card()
        self.seismic_weight = SeismicWeightWidget(lambda: self.seismic_arithmetic, self)
        weight_card.content.addWidget(self.seismic_weight)
        layout.addWidget(weight_card)
        spectrum_card = Card()
        self.seismic_spectrum = SeismicSpectrumWidget(self)
        spectrum_card.content.addWidget(self.seismic_spectrum)
        layout.addWidget(spectrum_card)
        seismic_card = Card()
        seismic_card.content.addWidget(self.seismic_arithmetic)
        layout.addWidget(seismic_card)
        surface_card = Card()
        # The frame page is constructed later; no data is copied until the user clicks.
        self.surface_loads = SurfaceLoadsWidget(lambda: self.grid_frame.values(), self)
        surface_card.content.addWidget(self.surface_loads)
        layout.addWidget(surface_card)
        blocked = Card()
        blocked.content.addWidget(
            StatusChip("BUILDING LOADS / SEISMIC · NOT IMPLEMENTED", "warning")
        )
        blocked.content.addWidget(
            label(
                "The separate arithmetic tools are not building load generation. No site, soil, "
                "occupancy, load allocation or wind are inferred. The spectrum tool evaluates "
                "only the explicitly selected draft curve and periods. The weight and factor "
                "tools do not supply complete building actions. Use independently established "
                "factored actions in the section forms.",
                "caption",
                wrap=True,
            )
        )
        unavailable = button("Generate building loads · unavailable", lambda: None)
        unavailable.setEnabled(False)
        unavailable.setToolTip("Complete building loads and seismic analysis are not implemented.")
        blocked.content.addWidget(unavailable)
        layout.addWidget(blocked)
        layout.addStretch()
        return page

    def _analysis_page(self) -> QWidget:
        page, layout = self._page()
        card = Card()
        card.content.addWidget(label("Solver diagnostics", "hero"))
        card.content.addWidget(
            StatusChip("REAL OPENSEES BENCHMARK · NOT BUILDING ANALYSIS", "info")
        )
        card.content.addWidget(
            label(
                "Open the actual two-node cantilever diagnostic, run or cancel its isolated "
                "solver, and inspect analytical/equilibrium checks. Its synthetic inputs are "
                "a software benchmark, not building defaults. Complete building and seismic "
                "analysis remains unavailable.",
                wrap=True,
            )
        )
        self.diagnostic_button = button(
            "Open solver diagnostic", self.show_diagnostic, primary=True
        )
        card.content.addWidget(self.diagnostic_button)
        layout.addWidget(card)
        frame_card = Card()
        self.grid_frame = GridFrameWidget(
            self,
            surface_snapshot=self.surface_loads.frame_snapshot,
            arithmetic_snapshot=self.seismic_arithmetic._checked_current,
        )
        frame_card.content.addWidget(self.grid_frame)
        layout.addWidget(frame_card)
        combination_card = Card()
        self.multi_frame = MultiFrameWidget(self)
        combination_card.content.addWidget(self.multi_frame)
        layout.addWidget(combination_card)
        layout.addStretch()
        return page

    def _beams_page(self) -> QWidget:
        page = QWidget()
        self.beam_page_layout = QVBoxLayout(page)
        self.beam_page_layout.setContentsMargins(0, 0, 0, 0)
        self.beam_start_card = self._section_start_card(False)
        self.beam_page_layout.addWidget(self.beam_start_card)
        self.beam_start_card.hide()
        self.section_panel = QWidget()
        self.beam_page_layout.addWidget(self.section_panel)
        layout = QVBoxLayout(self.section_panel)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)
        tools_row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self._tools_row = tools_row
        self.tool_combo = QComboBox()
        self.tool_combo.setAccessibleName(
            "Select implemented beam, column, joint or footing calculation"
        )
        self.tool_combo.setMinimumContentsLength(20)
        self.tool_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        for tool in self.tools:
            self.tool_combo.addItem(tool.title, tool.id)
            self.tool_combo.setItemData(
                self.tool_combo.count() - 1, tool.description, Qt.ItemDataRole.ToolTipRole
            )
        self.tool_combo.currentIndexChanged.connect(self._tool_changed)
        tools_row.addWidget(self.tool_combo, 1)
        tools_actions_widget = QWidget()
        tools_actions = QHBoxLayout(tools_actions_widget)
        tools_actions.setContentsMargins(0, 0, 0, 0)
        self.sample_button = button("Load SAMPLE…", self.choose_sample)
        self.import_button = button("Import input…", self.import_input)
        self.run_button = button("Run calculation", self.start_run, primary=True)
        self.run_button.setToolTip("Ctrl+R · run the existing deterministic section service")
        self.cancel_button = button("Cancel", self.cancel_run)
        self.cancel_button.setAccessibleName("Cancel active section calculation")
        for widget in (self.sample_button, self.import_button, self.run_button, self.cancel_button):
            tools_actions.addWidget(widget)
        tools_row.addWidget(tools_actions_widget)
        layout.addLayout(tools_row)
        self.copy_pad_button = button("Copy facts from last pad result…", self.copy_pad_to_transfer)
        self.copy_pad_button.setToolTip(
            "Use a completed pad candidate as a draft only; review actual dimensions. "
            "No acknowledgements, column bars or embedment are copied and nothing runs."
        )
        self.copy_pad_button.hide()
        layout.addWidget(self.copy_pad_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.tool_description = label(self.tools[0].description, "caption", wrap=True)
        layout.addWidget(self.tool_description)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setAccessibleName("Inputs and returned results divider")
        self.form_scroll = QScrollArea()
        self.form_scroll.setWidgetResizable(True)
        self.form_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.form_scroll.setAccessibleName("Section input form scroll area")
        self.form = SectionForm(self._active_tool)
        self.form.edited.connect(self._on_edit)
        self.form_scroll.setWidget(self.form)
        self.splitter.addWidget(self.form_scroll)
        self.result_tabs = QTabWidget()
        self.result_tabs.setAccessibleName("Returned section results and trace tabs")
        self.result_tabs.setMinimumWidth(320)
        self.quantities_table = self._table(self.quantities_model, "Returned section quantities")
        self.result_tabs.addTab(self.quantities_table, "Quantities")
        self.beam_checks_table = self._check_table("Beam result checks")
        self.result_tabs.addTab(self.beam_checks_table, "Checks")
        self.report_box = read_only_text("Exact section Markdown trace")
        self.result_tabs.addTab(self.report_box, "Trace")
        self.result_json = read_only_text("Complete service result JSON and integrity hash")
        self.result_tabs.addTab(self.result_json, "JSON")
        self.interaction_plot = InteractionPlot()
        self.curve_tab = self.result_tabs.addTab(self.interaction_plot, "P-M curves")
        self.result_tabs.setTabVisible(self.curve_tab, False)
        result_panel = QWidget()
        self.result_panel = result_panel
        result_layout = QVBoxLayout(result_panel)
        result_layout.setContentsMargins(0, 0, 0, 0)
        self.footing_summary = label(
            "No current result. Enter the external facts and run the calculation.",
            "body",
            wrap=True,
        )
        self.footing_summary.setAccessibleName(
            "Returned component summary and incomplete-design notice"
        )
        self.footing_summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.footing_summary.hide()
        result_layout.addWidget(self.footing_summary)
        result_layout.addWidget(self.result_tabs, 1)
        self.splitter.addWidget(result_panel)
        self.splitter.setSizes([540, 520])
        self.splitter.setChildrenCollapsible(False)
        layout.addWidget(self.splitter, 1)
        self.compact_notice = label(
            "Results are temporarily hidden at this width while the assistant is open. "
            "Close the assistant to see them; the current result is unchanged.",
            "caption",
            wrap=True,
        )
        self.compact_notice.hide()
        layout.addWidget(self.compact_notice)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Actual calculation stage progress")
        self.progress.setTextVisible(False)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.status_line = label(
            "Enter explicit inputs or opt into a labelled SAMPLE. No current results.",
            "caption",
            wrap=True,
        )
        self.provenance = label("No result hash · not run", "caption", wrap=True)
        self.provenance.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.status_line)
        layout.addWidget(self.provenance)
        return page

    def _section_start_card(self, column: bool) -> Card:
        card = Card()
        card.content.addWidget(
            label(
                "Columns, joints & footings" if column else "Beam calculations", "hero", wrap=True
            )
        )
        card.content.addWidget(
            label(
                "One active section workspace is shared by the beam and column pages. Navigation "
                "does not erase a draft. Starting another calculation asks before "
                "discarding edits.",
                "caption",
                wrap=True,
            )
        )
        if column:
            card.content.addWidget(
                label(
                    "Strain-compatible signed P-M curves and IS 456 biaxial load-contour "
                    "checks for "
                    "a supplied short rectangular column with a symmetric perimeter cage. Supply "
                    "both effective lengths explicitly. Separate tools check column transverse "
                    "reinforcement and supplied joint strengths/shear. No tool establishes "
                    "complete "
                    "ductile/member design or frame stability. The separate square-footing tool "
                    "calculates pad width and bottom bars for externally supplied axial reactions "
                    "and dry-soil capacity, not column connection or settlement.",
                    wrap=True,
                )
            )
        start = button(
            "Start column assessment" if column else "Start beam calculation",
            lambda: self._start_section_family(column),
            primary=True,
        )
        card.content.addWidget(start)
        if column:
            self.start_footing_button = button(
                "Start square footing", lambda: self._start_section("square_footing")
            )
            card.content.addWidget(self.start_footing_button)
            self.start_transfer_button = button(
                "Check column→pad axial transfer", lambda: self._start_section("footing_transfer")
            )
            self.start_transfer_button.setToolTip(
                "Concentric compression and straight continued bars only. Needs actual pad "
                "thickness/cover, column bars and drawing facts; separate from full design."
            )
            card.content.addWidget(self.start_transfer_button)
        return card

    def _columns_page(self) -> QWidget:
        page = QWidget()
        self.column_page_layout = QVBoxLayout(page)
        self.column_page_layout.setContentsMargins(0, 0, 0, 0)
        self.column_start_card = self._section_start_card(True)
        self.column_page_layout.addWidget(self.column_start_card)
        return page

    def _start_section_family(self, column: bool) -> None:
        self._start_section("column_interaction" if column else "flexure_design")

    def _start_section(self, tool_id: str) -> None:
        if (
            self._section_busy
            or self.assistant.running
            or self.building_intake.running
            or self.grid_frame.running
            or self.multi_frame.running
            or any(window.task_running for window in self._diagnostics)
        ):
            self.status_line.setText(
                "Finish or cancel the active task before starting another section."
            )
            return
        if tool_id != self._active_tool:
            self.tool_combo.setCurrentIndex(self.tool_combo.findData(tool_id))
        if self._active_tool == tool_id:
            self.show_inputs()

    def _section_page(self) -> str:
        """Use service-owned tool metadata, not a guessed engineering family."""
        return next(tool.page for tool in self.tools if tool.id == self._active_tool)

    def _sync_section_pages(self) -> None:
        column = self._section_page() == "Columns"
        self.beam_page_layout.removeWidget(self.section_panel)
        self.column_page_layout.removeWidget(self.section_panel)
        (self.column_page_layout if column else self.beam_page_layout).addWidget(self.section_panel)
        # Reparenting a QWidget hides it; explicitly restore it even on an already-visible page.
        self.section_panel.show()
        self.beam_start_card.setVisible(column)
        self.column_start_card.setVisible(not column)
        self.result_tabs.setTabVisible(self.curve_tab, self._active_tool == "column_interaction")
        self.footing_summary.setVisible(self._active_tool in ("square_footing", "footing_transfer"))
        self.copy_pad_button.setVisible(self._active_tool == "footing_transfer")
        self.copy_pad_button.setEnabled(
            self._last_pad_run is not None
            and not self._section_busy
            and not self.assistant.running
            and not self.building_intake.running
            and not self.grid_frame.running
            and not self.multi_frame.running
            and not any(window.task_running for window in self._diagnostics)
        )

    def copy_pad_to_transfer(self) -> None:
        """Explicitly replace transfer inputs with candidate facts; never run or acknowledge."""
        if (
            self._active_tool != "footing_transfer"
            or self._last_pad_run is None
            or self._section_busy
            or self.assistant.running
            or self.building_intake.running
            or self.grid_frame.running
            or self.multi_frame.running
            or any(window.task_running for window in self._diagnostics)
        ):
            return
        try:
            fields = engine_service.transfer_draft_from_footing(self._last_pad_run)
            answer = self._question(
                "Copy the last pad candidate?",
                "Replace this transfer form with the last passing pad's dimensions, concrete, "
                "cover and factored reaction?\n\n"
                "Pad result SHA-256: " + self._last_pad_run.result_hash + "\n\n"
                "The pad width is a draft candidate, NOT proof of as-built geometry. All other "
                "fields, including column grade, bars, embedment, drawing and acknowledgements, "
                "will be blank. Review actual facts; nothing runs automatically.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            self.form.set_fields(fields)
            self._on_edit("explicit pad facts copy")
            self.status_line.setText(
                "Pad candidate facts copied only. Confirm actual pad and complete the blank "
                "column/bar/drawing fields and acknowledgements; nothing was run."
            )
        except Exception as error:
            self._exception(error)

    def show_inputs(self) -> None:
        self.show_page(self._section_page())

    def _table(self, model: Any, name: str) -> QTableView:
        table = QTableView()
        table.setAccessibleName(name)
        table.setModel(model)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        table.verticalHeader().hide()
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        table.horizontalHeader().setStretchLastSection(True)
        table.setColumnWidth(0, 240)
        return table

    def _check_table(self, name: str) -> QTableView:
        proxy = QSortFilterProxyModel(self)
        proxy.setSourceModel(self.checks_model)
        proxy.setSortRole(Qt.ItemDataRole.UserRole)
        proxy.setFilterKeyColumn(5)
        table = self._table(proxy, name)
        for column, width in enumerate((240, 120, 166, 110, 100, 75, 125, 300)):
            table.setColumnWidth(column, width)
        # Keep the literal rule beside the check name, without changing model indices
        # used by the verdict filter. A ratio of 1 is not necessarily a passing check.
        table.horizontalHeader().moveSection(6, 1)
        table.horizontalHeader().moveSection(table.horizontalHeader().visualIndex(5), 2)
        table.setSortingEnabled(True)
        table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        return table

    def _checks_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        layout.addWidget(label("Every check, with its source clause.", "title", wrap=True))
        layout.addWidget(
            label(
                "These are the exact returned CheckResult objects, not independent UI "
                "calculations. "
                "For minimum checks, demand is the requirement and capacity is the provision. "
                "The Pass rule distinguishes < (strict; equality FAILS) from ≤ (inclusive). "
                "A PASS is a draft subcheck, not complete-member or building approval.",
                "caption",
                wrap=True,
            )
        )
        self.failed_only = QCheckBox("Show failed checks only")
        self.failed_only.setAccessibleName("Filter current section results to failed checks")
        self.all_checks_table = self._check_table("All current section checks with clauses")
        self.failed_only.toggled.connect(
            lambda enabled: self.all_checks_table.model().setFilterFixedString(
                "FAIL" if enabled else ""
            )
        )
        layout.addWidget(self.failed_only, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.all_checks_table, 1)
        layout.addWidget(button("Return to section inputs", self.show_inputs))
        return page

    def _outputs_page(self) -> QWidget:
        page, layout = self._page()
        card = Card()
        card.content.addWidget(label("Outputs from the actual calculation", "title", wrap=True))
        card.content.addWidget(
            label(
                "Export current validated input JSON, the unchanged service result, or the exact "
                "Markdown calculation trace. Files must be new; existing input/result files are "
                "never silently overwritten. Failed assessments retain REVISE_SECTION.",
                "caption",
                wrap=True,
            )
        )
        actions = QHBoxLayout()
        self.export_buttons = {}
        for kind, text in (
            ("input", "Export input JSON"),
            ("result", "Export result JSON"),
            ("report", "Export trace report"),
        ):
            control = button(
                text, lambda kind=kind: self.export_file(kind), primary=kind == "report"
            )
            actions.addWidget(control)
            self.export_buttons[kind] = control
        card.content.addLayout(actions)
        self.reference_report_button = button(
            "EQ26 reference comparison & limits…", self.show_eq26_reference_report
        )
        self.reference_report_button.setToolTip(
            "Recorded same-input section comparison, assumptions and unavailable workflow stages; "
            "not the current workspace result."
        )
        card.content.addWidget(self.reference_report_button)
        self.output_status = label("No current result. Run a section calculation first.", wrap=True)
        card.content.addWidget(self.output_status)
        layout.addWidget(card)
        self.output_report = read_only_text("Current exportable Markdown report")
        self.output_report.setMinimumHeight(300)
        layout.addWidget(self.output_report, 1)
        layout.addWidget(
            label(
                "Construction schedules, selected bars, BBS, DOCX, DXF, XLSX and sealed design "
                "documents are not implemented. A Markdown trace is not a construction document.",
                "caption",
                wrap=True,
            )
        )
        return page

    def _settings_page(self) -> QWidget:
        page, layout = self._page()
        card = Card()
        card.content.addWidget(label("Appearance & transparency", "title"))
        card.content.addWidget(button("Toggle light / dark theme", self.toggle_theme))
        card.content.addWidget(
            button("Inspect full unverified code catalogue", self.show_catalogue)
        )
        card.content.addWidget(button("Copy diagnostics", self.copy_diagnostics))
        card.content.addWidget(
            button("Review draft acknowledgement", lambda: self.ensure_acknowledgement(force=True))
        )
        card.content.addWidget(
            label(
                (
                    "All implemented forms run without Ollama, a network service or model "
                    "weights. The optional local assistant can extract explicit values for "
                    "review or point to returned checks. It cannot calculate engineering, "
                    "choose code data or approve designs. No requests are sent on startup; "
                    "assistant work is paused during calculations."
                ),
                "caption",
                wrap=True,
            )
        )
        card.content.addWidget(
            button("Configure local Ollama assistant", self.show_assistant_connection)
        )
        layout.addWidget(card)
        layout.addStretch()
        return page

    def _build_assistant(self) -> None:
        self.assistant_dock = QDockWidget("Local assistant · review only", self)
        self.assistant_dock.setAccessibleName("Optional local Ollama assistant drawer")
        self.assistant_dock.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea)
        self.assistant_dock.setMinimumWidth(380)
        self.assistant = AssistantPanel(self.settings, self._assistant_context, self)
        self.assistant.fields_applied.connect(self._apply_assistant_fields)
        self.assistant.busy_changed.connect(self._assistant_busy_changed)
        self.assistant.state_changed.connect(self.ai_state.setText)
        self.assistant.endpoint.textChanged.connect(self.building_intake.model_changed)
        self.assistant.model.currentIndexChanged.connect(self.building_intake.model_changed)
        self.building_intake.busy_changed.connect(self._pdf_busy_changed)
        self.grid_frame.busy_changed.connect(self._frame_busy_changed)
        self.multi_frame.busy_changed.connect(self._frame_busy_changed)
        self.multi_frame.section_action_requested.connect(self._apply_multicase_section_draft)
        self.assistant_dock.setWidget(self.assistant)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.assistant_dock)
        self.resizeDocks([self.assistant_dock], [420], Qt.Orientation.Horizontal)
        self.assistant_dock.installEventFilter(self)
        self.assistant_dock.visibilityChanged.connect(lambda _visible: self._schedule_reflow())
        self.assistant_dock.hide()

    def _schedule_reflow(self) -> None:
        """Wait for the dock's geometry before reflowing; never change calculation data."""
        QTimer.singleShot(0, self._reflow_workspace)

    def resizeEvent(self, event: Any) -> None:
        """Adapt the same workspace when the optional drawer narrows it. Units: logical px."""
        super().resizeEvent(event)
        if hasattr(self, "assistant_dock"):
            self._schedule_reflow()

    def eventFilter(self, watched: Any, event: Any) -> bool:
        """Also respond when a user resizes only the dock, not the window."""
        if watched is getattr(self, "assistant_dock", None) and event.type() == QEvent.Type.Resize:
            self._schedule_reflow()
        return super().eventFilter(watched, event)

    def _reflow_workspace(self) -> None:
        if not hasattr(self, "assistant_dock"):
            return
        dock = self.assistant_dock
        dock_width = dock.width() if dock.isVisible() and not dock.isFloating() else 0
        # The sidebar is fixed at 190 logical pixels. A horizontal input/result divider
        # needs 2 x 320 px plus margins. A stacked view keeps actions/fields reachable.
        narrow = self.width() - dock_width - 190 < 700
        direction = QBoxLayout.Direction.TopToBottom if narrow else QBoxLayout.Direction.LeftToRight
        for row in (self._topbar_layout, self._tools_row):
            if row.direction() != direction:
                row.setDirection(direction)
                row.setStretch(0, 0 if narrow else 1)
        orientation = Qt.Orientation.Vertical if narrow else Qt.Orientation.Horizontal
        # The narrow dock would otherwise squeeze the input and result panes below usable
        # height. Keep the result intact and explicitly say where to find it.
        self.result_panel.setVisible(not narrow)
        self.compact_notice.setVisible(narrow)
        if self.splitter.orientation() != orientation:
            self.splitter.setOrientation(orientation)
            self.splitter.setSizes([300, 250] if narrow else [540, 520])

    def _selected_pdf_model(self) -> tuple[str, Any | None]:
        assistant = getattr(self, "assistant", None)
        if assistant is None:
            return "", None
        return assistant.endpoint.text(), assistant.model.currentData()

    def _assistant_context(self) -> tuple[str, dict[str, str], int, Any]:
        return self._active_tool, self.form.values(), self._revision, self.current_run

    def _apply_assistant_fields(self, fields: dict[str, str]) -> None:
        if self._section_busy or self.grid_frame.running or self.multi_frame.running:
            raise RuntimeError("Cannot apply assistant fields during a calculation")
        self.form.set_fields(fields)
        self._on_edit("explicit assistant review")
        self.show_inputs()

    def _apply_multicase_section_draft(self, draft: Any) -> None:
        """Explicitly copy only a reviewed cut to a blank scoped section form, never run it."""
        if (
            self._section_busy
            or self.assistant.running
            or self.building_intake.running
            or self.grid_frame.running
            or self.multi_frame.running
            or any(window.task_running for window in self._diagnostics)
        ):
            return
        try:
            panel = self.multi_frame
            if panel._inspected is None or not panel.section_combination.currentData():
                raise ValueError("Choose and inspect a current member cut first")
            tag, position = panel._inspected
            if (
                int(panel.member_tag.text().strip()) != tag
                or float(panel.position.text().strip()) != position
            ):
                raise ValueError("The member selector changed; inspect the cut again")
            checked = panel._checked_current()
            expected = engine_service.prepare_multicase_section_action_draft(
                checked, panel.section_combination.currentData(), tag, position
            )
            if draft != expected:
                raise ValueError("Section action draft no longer matches the selected frame cut")
            vector = ", ".join(f"{value:.9g}" for value in expected["local_cut_actions"])
            answer = self._question(
                "Review experimental cut for a draft section?",
                "The selected factors and frame are NOT verified as code-complete or seismic "
                "design. Transfer ONLY if you independently establish that this is a suitable "
                "factored ULS combination at the physical design section and verify the axes.\n\n"
                f"Combination {expected['combination_name']}; member {tag}; "
                f"x={position:g} m from the i centreline.\n"
                f"Concurrent local Fx, Fy, Fz, Mx, My, Mz: {vector}\n"
                f"{expected['mapping']}\n\n"
                "Only the listed section actions and a source label will be copied to a BLANK "
                "form. Shear, torsion, out-of-plane effects, stability, ductile detailing, "
                "load completeness and member/building design are NOT checked by this transfer. "
                "Geometry, material, cage, lengths, code basis and acknowledgements remain blank. "
                "Nothing will run automatically. Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            )
            if answer != QMessageBox.StandardButton.Yes or not self._confirm_discard():
                return
            # Modal review and save prompts run a nested event loop. A queued edit or
            # task must not apply a previously reviewed vector to a changed workspace.
            if (
                self._section_busy
                or self.assistant.running
                or self.building_intake.running
                or self.grid_frame.running
                or panel.running
                or any(window.task_running for window in self._diagnostics)
                or panel._inspected != (tag, position)
                or panel.section_combination.currentData() != expected["combination_name"]
                or int(panel.member_tag.text().strip()) != tag
                or float(panel.position.text().strip()) != position
                or engine_service.prepare_multicase_section_action_draft(
                    panel._checked_current(), expected["combination_name"], tag, position
                )
                != expected
            ):
                raise ValueError("The reviewed cut or workspace changed; no actions were copied")
            fields = engine_service.blank_section_form(expected["tool_id"])
            if not set(expected["fields"]).issubset(fields):
                raise ValueError("Section form fields differ from the reviewed action draft")
            fields.update(expected["fields"])
            self.replace_form(expected["tool_id"], fields)
            self.file_path = None
            self.file_digest = None
            self._on_edit("explicit experimental member-action transfer")
            self.show_inputs()
            self.status_line.setText(
                "Experimental actions copied only. Review all blank section inputs and "
                "limitations; no calculation or member approval has run."
            )
        except Exception as error:
            self._exception(error)

    def _coordinate_tasks(self) -> None:
        """Only one isolated model/PDF/section/diagnostic action may begin at a time."""
        assistant_busy = self.assistant.running
        pdf_busy = self.building_intake.running
        diagnostics = tuple(window for window in self._diagnostics if window.task_running)
        diagnostic_busy = bool(diagnostics)
        frame_busy = self.grid_frame.running
        multi_busy = self.multi_frame.running
        solver_busy = frame_busy or multi_busy
        self.assistant.set_engine_busy(
            self._section_busy or pdf_busy or diagnostic_busy or solver_busy
        )
        self.building_intake.set_external_busy(
            self._section_busy or assistant_busy or diagnostic_busy or solver_busy
        )
        self.grid_frame.set_acknowledged(self.acknowledged)
        self.grid_frame.set_external_busy(
            self._section_busy or assistant_busy or pdf_busy or diagnostic_busy or multi_busy
        )
        self.multi_frame.set_acknowledged(self.acknowledged)
        self.multi_frame.set_external_busy(
            self._section_busy or assistant_busy or pdf_busy or diagnostic_busy or frame_busy
        )
        self.surface_loads.set_acknowledged(self.acknowledged)
        self.surface_loads.set_external_busy(
            self._section_busy or assistant_busy or pdf_busy or diagnostic_busy or solver_busy
        )
        self.seismic_weight.set_acknowledged(self.acknowledged)
        self.seismic_weight.set_external_busy(
            self._section_busy or assistant_busy or pdf_busy or diagnostic_busy or solver_busy
        )
        self.seismic_arithmetic.set_acknowledged(self.acknowledged)
        self.seismic_arithmetic.set_external_busy(
            self._section_busy or assistant_busy or pdf_busy or diagnostic_busy or solver_busy
        )
        self.seismic_spectrum.set_acknowledged(self.acknowledged)
        self.seismic_spectrum.set_external_busy(
            self._section_busy or assistant_busy or pdf_busy or diagnostic_busy or solver_busy
        )
        idle = not (
            self._section_busy or assistant_busy or pdf_busy or diagnostic_busy or solver_busy
        )
        self.run_button.setEnabled(idle and self.acknowledged)
        self.copy_pad_button.setEnabled(idle and self._last_pad_run is not None)
        self.diagnostic_button.setEnabled(idle)
        for window in self._diagnostics:
            window.blocked_by_assistant = (
                assistant_busy
                or pdf_busy
                or self._section_busy
                or solver_busy
                or any(other is not window for other in diagnostics)
            )
            window.run_button.setEnabled(
                not window.blocked_by_assistant and not window.task_running
            )

    def _assistant_busy_changed(self, busy: bool) -> None:
        if busy:
            self.building_intake.model_changed()
        self._coordinate_tasks()

    def _pdf_busy_changed(self, busy: bool) -> None:
        self.ai_state.setText("LOCAL PDF TASK" if busy else "LOCAL AI OPTIONAL")
        self._coordinate_tasks()

    def _frame_busy_changed(self, _busy: bool) -> None:
        self._coordinate_tasks()

    def _diagnostic_busy_changed(self, _busy: bool) -> None:
        self._coordinate_tasks()

    def show_assistant_connection(self) -> None:
        self.assistant.tabs.setCurrentIndex(1)
        self.assistant_dock.show()
        self.assistant_dock.raise_()

    def show_page(self, name: str) -> None:
        self.pages.setCurrentWidget(self.page_widgets[name])
        # A beam-section PASS must never appear as approval of an unavailable building stage.
        self.state_chip.setVisible(name in ("Checks", "Outputs") or name == self._section_page())
        self.page_title.setText(name)
        self.page_eyebrow.setText("STRUCTURAL WORKSPACE / " + name.upper())
        for key, control in self.nav_buttons.items():
            control.setProperty("active", key == name)
            control.style().unpolish(control)
            control.style().polish(control)

    def apply_theme(self, theme: ThemeName, *, persist: bool = True) -> None:
        self.theme = theme
        self.setStyleSheet(stylesheet(theme))
        self.interaction_plot.set_theme(theme)
        self.checks_model.theme = theme
        self.checks_model.layoutChanged.emit()
        self.theme_button.setText("Light theme" if theme == "dark" else "Dark theme")
        for window in self._diagnostics:
            window.apply_theme(theme, persist=False)
        if persist:
            self.settings.setValue("appearance/theme", theme)

    def toggle_theme(self) -> None:
        self.apply_theme("light" if self.theme == "dark" else "dark")

    def toggle_assistant(self) -> None:
        if not self.assistant_dock.isVisible() and not self.assistant.models:
            self.assistant.tabs.setCurrentIndex(1)
        self.assistant_dock.setVisible(not self.assistant_dock.isVisible())

    def ensure_acknowledgement(self, *, force: bool = False) -> None:
        if self._closing or (self.acknowledged and not force):
            return
        if self.acknowledgement_dialog is not None and self.acknowledgement_dialog.isVisible():
            self.acknowledgement_dialog.raise_()
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Review before using draft calculations")
        dialog.setMinimumWidth(620)
        dialog.setModal(True)
        dialog.setAccessibleName("First-run draft scope acknowledgement")
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        layout.addWidget(label("DRAFT · engineer review required", "title", wrap=True))
        layout.addWidget(
            label(
                f"All {len(self.audit.unverified)} catalogue records are unverified. The app "
                "provides section and axial-pad subchecks, not a complete structural designer. "
                "It does not generate building actions, full column detailing, seismic design or "
                "construction documents.",
                wrap=True,
            )
        )
        layout.addWidget(
            label(
                "DRAFT: must be reviewed and sealed by a licensed structural engineer. "
                "Software tests and passing sample checks do not establish current-code compliance "
                "or suitability for a real structure.",
                wrap=True,
            )
        )
        self.ack_checkbox = QCheckBox(
            "I understand the draft scope and will independently review all inputs/results."
        )
        self.ack_checkbox.setAccessibleName(
            "Acknowledge draft scope and independent engineer review"
        )
        layout.addWidget(self.ack_checkbox)
        self.ack_continue = button("Continue to workspace", dialog.accept, primary=True)
        self.ack_continue.setEnabled(False)
        self.ack_checkbox.toggled.connect(self.ack_continue.setEnabled)
        layout.addWidget(self.ack_continue)

        def accepted() -> None:
            if self.ack_checkbox.isChecked():
                self.acknowledged = True
                self.settings.setValue("review/desktop_acknowledgement", self._ack_revision)
                self._set_busy(self.worker is not None and self.worker.running)

        dialog.accepted.connect(accepted)
        dialog.rejected.connect(lambda: None if self.acknowledged else self.close())
        self.acknowledgement_dialog = dialog
        self._dialogs.append(dialog)
        accessible_children(dialog)
        dialog.open()

    def _tool_changed(self) -> None:
        tool_id = self.tool_combo.currentData()
        if tool_id == self._active_tool:
            return
        if not self._confirm_discard():
            self.tool_combo.blockSignals(True)
            self.tool_combo.setCurrentIndex(self.tool_combo.findData(self._active_tool))
            self.tool_combo.blockSignals(False)
            return
        self.replace_form(tool_id, engine_service.blank_section_form(tool_id))
        self.file_path = None
        self.file_digest = None
        self.dirty = False
        self._refresh_document_label()
        self.show_inputs()

    def replace_form(self, tool_id: str, fields: dict[str, str]) -> None:
        """
        Replace a displayed draft only; validation/calculation is service-owned. Units: source.
        """
        if self.worker is not None and self.worker.running:
            raise RuntimeError("Cancel the active calculation before replacing its input form")
        form = SectionForm(tool_id)
        form.set_fields(fields)
        form.edited.connect(self._on_edit)
        old = self.form_scroll.takeWidget()
        self.form_scroll.setWidget(form)
        old.deleteLater()
        self.form = form
        self._active_tool = tool_id
        if tool_id == "square_footing":
            self._last_pad_run = None  # Replacing pad inputs invalidates a previous candidate.
        self.tool_combo.blockSignals(True)
        self.tool_combo.setCurrentIndex(self.tool_combo.findData(tool_id))
        self.tool_combo.blockSignals(False)
        self.tool_description.setText(
            next(tool.description for tool in self.tools if tool.id == tool_id)
        )
        self._sync_section_pages()
        self._revision += 1
        self.historical_run = None
        self._clear_results()
        self.state_chip.set_status("NOT RUN", "info")
        self.status_line.setText("Review the explicit inputs, then Run calculation.")
        accessible_children(self)

    def _on_edit(self, _path: str) -> None:
        if self._active_tool == "square_footing":
            self._last_pad_run = None
        self._revision += 1
        self.dirty = True
        self.historical_run = None
        self._clear_results()
        if self.worker is not None and self.worker.running:
            self.cancel_run()
        else:
            self.state_chip.set_status("NEEDS RUN", "info")
            self.status_line.setText(
                "Inputs changed. All previous results were cleared; run again."
            )
        self._refresh_document_label()

    def _clear_results(self) -> None:
        self.current_run = None
        self.checks_model.set_checks(())
        self.quantities_model.set_run(None)
        self.interaction_plot.set_run(None)
        self.report_box.clear()
        self.output_report.clear()
        self.result_json.clear()
        self.footing_summary.setText(
            "No current result. Enter the external facts and run the calculation."
        )
        self.provenance.setText("No current result hash · run the current inputs")
        self.notice.setText(
            "UNVERIFIED DRAFT DATA · no current section calculation. Not a building design."
        )
        self.output_status.setText(
            "No current result. Run the current inputs before exporting results."
        )
        for kind in ("result", "report"):
            self.export_buttons[kind].setEnabled(False)
        if hasattr(self, "assistant"):
            self.assistant.context_changed()

    def _set_busy(self, busy: bool) -> None:
        self._section_busy = busy
        for widget in (
            self.form,
            self.tool_combo,
            self.sample_button,
            self.import_button,
            self.new_button,
            self.open_button,
            self.save_button,
        ):
            widget.setEnabled(not busy)
        self.run_button.setEnabled(not busy and self.acknowledged and not self.assistant.running)
        self.copy_pad_button.setEnabled(
            not busy and not self.assistant.running and self._last_pad_run is not None
        )
        self._diagnostic_busy_changed(False)
        self.cancel_button.setVisible(busy)
        self.cancel_button.setEnabled(busy)
        self.progress.setVisible(busy)
        self.progress.setRange(0, 0 if busy else 1)
        self.export_buttons["input"].setEnabled(not busy)
        for kind in ("result", "report"):
            self.export_buttons[kind].setEnabled(not busy and self.current_run is not None)

    def start_run(self) -> None:
        if (
            self.assistant.running
            or self.building_intake.running
            or self.grid_frame.running
            or self.multi_frame.running
            or any(window.task_running for window in self._diagnostics)
        ):
            self.status_line.setText(
                "Finish or cancel the local assistant, PDF task or solver diagnostic first."
            )
            return
        if self.worker is not None and self.worker.running:
            return
        self.show_inputs()
        if not self.acknowledged:
            self.ensure_acknowledgement()
            return
        if self.worker is not None:
            self.worker.close()
            self.worker.deleteLater()
        self._clear_results()
        if self._active_tool == "square_footing":
            self._last_pad_run = None
        self.historical_run = None
        self._run_revision = self._revision
        self.state_chip.set_status("RUNNING", "info")
        self.status_line.setText("Starting isolated section service…")
        self._set_busy(True)
        worker = SectionWorker(self._active_tool, self)
        self.worker = worker
        worker.progressed.connect(self.status_line.setText)
        worker.succeeded.connect(self._receive_run)
        worker.failed.connect(self._calculation_error)
        worker.cancelled.connect(self._cancelled)
        worker.finished.connect(lambda: self._set_busy(False) if self.worker is worker else None)
        try:
            worker.start(self.form.values())
        except Exception as error:
            self._set_busy(False)
            self._exception(error, calculation=True)

    def _receive_run(self, run: Any) -> None:
        if self._run_revision != self._revision:
            self._clear_results()
            self.state_chip.set_status("NEEDS RUN", "warning")
            self.status_line.setText(
                "Inputs changed before delivery. Late result discarded; run again."
            )
            return
        try:
            checked = engine_service.validate_section_run(run)
            inputs = engine_service.validate_section_form(self._active_tool, self.form.values())
            if inputs.model_dump() != checked.result.inputs.model_dump():
                raise RuntimeError("Returned result does not belong to the current form")
            trace = engine_service.section_report(checked)
        except Exception as error:
            self._exception(error, calculation=True)
            return
        self.current_run = checked
        self.dirty = True
        self.checks_model.set_checks(checked.result.checks)
        self.quantities_model.set_run(checked)
        self.interaction_plot.set_run(checked)
        self.report_box.setPlainText(trace)
        self.output_report.setPlainText(trace)
        self.result_json.setPlainText(checked.model_dump_json(indent=2))
        failed = checked.result.status == "REVISE_SECTION"
        self.state_chip.set_status(
            "REVISE SECTION" if failed else "DRAFT CHECKS PASS", "danger" if failed else "success"
        )
        self.notice.setText(
            checked.result.code_usage.warning or "No code constants used in this calculation."
        )
        self.status_line.setText(
            "Failed checks returned. Revise the explicit section/provision and rerun; no "
            "automatic resizing."
            if failed
            else "Requested draft checks returned. NOT complete-member or building approval."
        )
        if checked.result.kind == "DRAFT_SQUARE_FOOTING_CHECKS":
            self._last_pad_run = checked if checked.result.layout is not None else None
            self.footing_summary.setText(checked.result.summary)
            self.status_line.setText(
                "Pad subchecks only. Column connection, settlement and complete foundation "
                "design remain unchecked. Review all failed checks before any revision."
            )
        if checked.result.kind == "DRAFT_COLUMN_FOOTING_TRANSFER":
            self.footing_summary.setText(checked.result.summary)
            self.status_line.setText(
                "Straight continued-bar transfer subchecks only. Drawing layout/continuity, "
                "dowels, laps, settlement and complete connection/foundation design are NOT "
                "verified. Full-stress anchorage is intentionally conservative."
            )
        if checked.result.kind == "DRAFT_DUCTILE_COMPONENT_CHECKS":
            self.status_line.setText(
                ("FAILED SUBCHECKS. " if failed else "SUPPLIED COMPONENT SUBCHECKS ONLY. ")
                + "EXTERNAL capacities/layout/material evidence is not verified here. "
                "Strict < checks fail at equality. Not complete M4/member or building approval."
            )
        if checked.result.kind == "DRAFT_COLUMN_INTERACTION" and any(
            not curve.sampled_convex for curve in checked.result.curves
        ):
            conservative = checked.result.inputs.method.startswith("CONSERVATIVE_CONVEX_DOMAIN")
            self.status_line.setText(
                ("FAILED CHECKS. " if failed else "")
                + "RAW CURVE NONCONVEXITY: conservative inner domain explicitly selected. "
                "Reductions are in Quantities. Section subchecks only."
                if conservative
                else "NUMERICAL VERIFICATION FAILED: raw curve nonconvexity. "
                "Capacities are diagnostic only; no inflated hull."
            )
        self.provenance.setText(
            f"Engine {checked.result.engine_version}  ·  Result SHA-256 {checked.result_hash}"
        )
        self.output_status.setText(
            checked.result.status + " · current result hash " + checked.result_hash
        )
        self.output_status.setWordWrap(True)
        self.result_tabs.setCurrentIndex(1 if failed or not self.quantities_model.rowCount() else 0)
        self.assistant.context_changed()
        self._refresh_document_label()

    def cancel_run(self) -> None:
        if self.assistant.running:
            self.assistant.cancel()
        if self.worker is not None and self.worker.running:
            self.worker.cancel()
            self.cancel_button.setEnabled(False)
            self.state_chip.set_status("CANCELLING", "warning")
            self.status_line.setText(
                "Stopping the isolated process; late results will be discarded."
            )

    def _cancelled(self, message: str) -> None:
        self._clear_results()
        self.state_chip.set_status("CANCELLED", "warning")
        self.status_line.setText(message)
        self.cancel_button.setEnabled(True)

    def _calculation_error(self, error: dict[str, Any], details: str) -> None:
        self._clear_results()
        self.state_chip.set_status("ERROR · NO RESULT", "danger")
        self.status_line.setText(error["message"])
        self.form.highlight_error(error)
        self._show_error(error, details, calculation=True)

    def _show_error(self, error: dict[str, Any], details: str, *, calculation: bool) -> None:
        logging.getLogger("struct_ai").error("%s\n%s", error, details)
        dialog = ErrorDialog(
            error,
            details,
            self,
            title="Section calculation could not complete"
            if calculation
            else "File / workspace action failed",
            headline="No result was published"
            if calculation
            else "No successful file operation is claimed",
        )
        self.error_dialog = dialog
        self._dialogs.append(dialog)
        if calculation:
            form, revision = self.form, self._revision

            def restore_field_focus() -> None:
                # Error delivery precedes worker cleanup; focusing a disabled form there
                # is ineffective. Restore only this unchanged form after both events.
                if (
                    not self._closing
                    and not dialog.isVisible()
                    and self.form is form
                    and self._revision == revision
                    and form.isEnabled()
                ):
                    form.highlight_error(error)

            dialog.finished.connect(restore_field_focus)
            if self.worker is not None:
                self.worker.finished.connect(restore_field_focus)
        accessible_children(dialog)
        dialog.show()

    def _exception(self, error: Exception, *, calculation: bool = False) -> None:
        details = traceback.format_exc()
        payload = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "DESKTOP FILE / WORKER CONTRACT (not an IS-code clause)",
                "value": type(error).__name__,
                "limit": "a valid input and successful explicit operation",
            }
        )
        if calculation:
            self._calculation_error(payload, details)
        else:
            self._show_error(payload, details, calculation=False)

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
        accessible_children(dialog)
        return QMessageBox.StandardButton(dialog.exec())

    def _confirm_discard(self) -> bool:
        if self.worker is not None and self.worker.running:
            return False
        if not self.dirty:
            return True
        answer = self._question(
            "Unsaved section workspace",
            "Save this section draft before replacing it?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.save_workspace()
        return answer == QMessageBox.StandardButton.Discard

    def new_workspace(self) -> None:
        if not self._confirm_discard():
            return
        self._last_pad_run = None
        self.replace_form(self._active_tool, engine_service.blank_section_form(self._active_tool))
        self.file_path = None
        self.file_digest = None
        self.dirty = False
        self._refresh_document_label()
        self.show_inputs()

    def show_eq26_reference_report(self) -> None:
        """Open recorded evidence separately; never replace or manufacture a current run."""
        try:
            text = engine_service.eq26_reference_report()
            dialog = QDialog(self)
            dialog.setWindowTitle("EQ26 · recorded reference comparison, NOT a current design")
            dialog.resize(900, 620)
            dialog.setAccessibleName("EQ26 historical comparison and engineering limits")
            layout = QVBoxLayout(dialog)
            layout.addWidget(
                label(
                    "Recorded verification only. Load a labelled EQ26 case in Beams / Columns "
                    "and Run to obtain a current result. Not a complete building validation.",
                    "caption",
                    wrap=True,
                )
            )
            tabs = QTabWidget()
            tabs.setAccessibleName("Recorded reference reading view and exact Markdown")
            self.reference_report_reading = QTextBrowser()
            self.reference_report_reading.setAccessibleName("Readable recorded EQ26 comparison")
            self.reference_report_reading.setOpenExternalLinks(False)
            self.reference_report_reading.setOpenLinks(False)
            self.reference_report_reading.setMarkdown(text)
            tabs.addTab(self.reference_report_reading, "Read comparison")
            self.reference_report_box = read_only_text("Recorded EQ26 reference comparison")
            self.reference_report_box.setPlainText(text)
            tabs.addTab(self.reference_report_box, "Exact Markdown")
            layout.addWidget(tabs, 1)
            layout.addWidget(
                label(
                    "DRAFT: must be reviewed and sealed by a licensed structural engineer.",
                    "caption",
                    wrap=True,
                )
            )
            layout.addWidget(button("Close", dialog.accept))
            self.reference_report_dialog = dialog
            self._dialogs.append(dialog)
            accessible_children(dialog)
            dialog.open()
        except Exception as error:
            self._exception(error)

    def choose_sample(self) -> None:
        if self.worker is not None and self.worker.running:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Explicit SAMPLE input · not a project design")
        dialog.setMinimumWidth(540)
        dialog.setAccessibleName("Choose explicit SAMPLE or historical-reference inputs")
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.addWidget(label("Load SAMPLE / reference inputs?", "title"))
        layout.addWidget(
            label(
                "This replaces the current form after your confirmation. No sample is "
                "loaded or run automatically. Review all fields and acknowledge "
                "unverified data before running.",
                wrap=True,
            )
        )
        self.sample_combo = QComboBox()
        self.sample_combo.setAccessibleName("Select explicit SAMPLE or historical reference")
        samples = engine_service.list_section_samples(self._active_tool)
        for sample in samples:
            self.sample_combo.addItem(sample.title, sample.id)
        layout.addWidget(self.sample_combo)
        self.sample_description = read_only_text("Selected sample or reference assumptions")
        self.sample_description.setMinimumHeight(140)
        self.sample_description.setMaximumHeight(220)
        layout.addWidget(self.sample_description)

        def describe(_index: int = 0) -> None:
            selected = next(item for item in samples if item.id == self.sample_combo.currentData())
            self.sample_description.setPlainText(selected.description)

        self.sample_combo.currentIndexChanged.connect(describe)
        describe()

        def load() -> None:
            sample_id = self.sample_combo.currentData()
            if not self._confirm_discard():
                return
            if self.load_sample(sample_id):
                dialog.accept()

        self.sample_load_button = button("Load this SAMPLE", load, primary=True)
        layout.addWidget(self.sample_load_button)
        layout.addWidget(button("Cancel", dialog.reject))
        self.sample_dialog = dialog
        self._dialogs.append(dialog)
        accessible_children(dialog)
        dialog.open()

    def load_sample(self, sample_id: str) -> bool:
        """
        Called only after explicit sample selection; acknowledgement is never prefilled. Units:
        source.
        """
        try:
            fields = engine_service.load_section_sample(self._active_tool, sample_id)
            selected = next(
                sample
                for sample in engine_service.list_section_samples(self._active_tool)
                if sample.id == sample_id
            )
            for path in fields:
                if path.endswith("acknowledge_unverified"):
                    fields[path] = "false"
            if selected.historical_reference and "method" in fields:
                fields["method"] = ""  # A historical chart does not choose an app capacity method.
            self.replace_form(self._active_tool, fields)
            self.file_path = None
            self.file_digest = None
            self.dirty = True
            self.status_line.setText(
                "HISTORICAL REFERENCE ONLY · review the stated interpretations/restraints; "
                "select the app method where required and acknowledge unverified data. Not a "
                "building validation. Outputs contains the recorded EQ26 comparison."
                if selected.historical_reference
                else (
                    "SAMPLE ONLY · synthetic external evidence, not project approval. "
                    "Review every field/declaration and acknowledge unverified data, then Run."
                    if self._active_tool.startswith("ductile_")
                    else (
                        "SAMPLE ONLY · review fields and explicitly acknowledge unverified data, "
                        "then Run."
                    )
                )
            )
            self._refresh_document_label()
            return True
        except Exception as error:
            self._exception(error)
            return False

    def import_input(self) -> None:
        if not self._confirm_discard():
            return
        path, _filter = QFileDialog.getOpenFileName(
            self, "Import explicit section input JSON", "", "JSON (*.json)"
        )
        if path:
            self.import_input_from(Path(path))

    def import_input_from(self, path: Path) -> bool:
        try:
            fields = engine_service.read_section_input_file(path, self._active_tool)
            self._last_pad_run = None
            for key in fields:
                if key.endswith("acknowledge_unverified"):
                    fields[key] = "false"
            self.replace_form(self._active_tool, fields)
            self.file_path = None
            self.file_digest = None
            self.dirty = True
            self.status_line.setText(
                (
                    "Legacy shear input: classify member role and action content manually; "
                    "neither was inferred. "
                    if self._active_tool == "shear_torsion"
                    and not fields["member_role"]
                    and not fields["action_scope"]
                    else "Imported declared section input. "
                )
                + "Review and acknowledge unverified data; nothing has run."
            )
            self._refresh_document_label()
            return True
        except Exception as error:
            self._exception(error)
            return False

    def open_workspace(self) -> None:
        if not self._confirm_discard():
            return
        path, _filter = QFileDialog.getOpenFileName(
            self,
            "Open a section workspace (not BuildingInput)",
            "",
            "Section workspace (*.section.json);;JSON (*.json)",
        )
        if path:
            self.open_workspace_from(Path(path))

    def open_workspace_from(self, path: Path) -> bool:
        try:
            document, digest = engine_service.load_section_workspace(path)
            self._last_pad_run = None  # A different opened workspace is not the last pad's project.
            saved = document.workspace
            self.replace_form(saved.tool_id, engine_service.section_workspace_fields(document))
            self.historical_run = (
                engine_service.validate_section_run(saved.last_run)
                if saved.last_run is not None
                else None
            )
            self.file_path, self.file_digest = path, digest
            self.dirty = False
            legacy_column = (
                saved.schema_revision == "section-workspace-v1"
                and saved.tool_id == "column_interaction"
            )
            legacy_beam = saved.tool_id == "ductile_beam" and (
                saved.schema_revision != "section-workspace-v3"
                or (
                    self.historical_run is not None
                    and self.historical_run.result.analysis_revision
                    == "ductile-amendments-1-2-draft-v1"
                )
            )
            legacy_shear = saved.tool_id == "shear_torsion" and (
                saved.schema_revision != "section-workspace-v4"
                or (
                    self.historical_run is not None
                    and self.historical_run.result.analysis_revision == "beam-checks-draft-v1"
                )
            )
            self.status_line.setText(
                (
                    "Legacy shear: member/action classifications are blank. Choose them "
                    "before rerunning; no scope was inferred. "
                    if legacy_shear
                    else "Legacy beam: new 7.6 confinement fields are blank. Complete them before "
                    "rerunning; no geometry or confirmations were inferred. "
                    if legacy_beam
                    else "Legacy uniform-cage form restored; new controls reflect its original "
                    "fixed arrangement, with no changed numbers. "
                    if legacy_column
                    else "Saved input restored. "
                )
                + "Stored results are historical only; Run again to display current checks."
            )
            self._refresh_document_label()
            self.show_inputs()
            return True
        except Exception as error:
            self._exception(error)
            return False

    def save_workspace(self) -> bool:
        if self.worker is not None and self.worker.running:
            return False
        if self.file_path is None:
            return self.save_workspace_as()
        answer = self._question(
            "Replace this opened section workspace?",
            f"Save changes to {self.file_path.name}? External modifications will be refused; "
            "use Save As to keep both versions.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        return (
            self.save_workspace_to(self.file_path, replace_opened=True)
            if answer == QMessageBox.StandardButton.Yes
            else False
        )

    def save_workspace_as(self) -> bool:
        if self.worker is not None and self.worker.running:
            return False
        path, _filter = QFileDialog.getSaveFileName(
            self,
            "Save section workspace to a NEW file",
            "",
            "Section workspace (*.section.json)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        return self.save_workspace_to(Path(path)) if path else False

    def save_workspace_to(self, path: Path, *, replace_opened: bool = False) -> bool:
        try:
            if replace_opened and path != self.file_path:
                raise ValueError("Replacement is only allowed for the explicitly opened document")
            digest = engine_service.save_section_workspace(
                path,
                self._active_tool,
                self.form.values(),
                self.current_run or self.historical_run,
                expected_file_digest=self.file_digest if replace_opened else None,
            )
            self.file_path, self.file_digest = path, digest
            self.dirty = False
            self._refresh_document_label()
            self.status_line.setText(
                "Section workspace saved. Not a BuildingInput or a construction document."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False

    def export_file(self, kind: str) -> None:
        if self.worker is not None and self.worker.running:
            return
        filter_text = "Markdown trace (*.md)" if kind == "report" else "JSON (*.json)"
        path, _filter = QFileDialog.getSaveFileName(
            self,
            "Export to a NEW file · existing files refused",
            "",
            filter_text,
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self.export_to(Path(path), kind)

    def export_to(self, path: Path, kind: str) -> bool:
        try:
            engine_service.export_section_file(
                path, kind, self._active_tool, self.form.values(), self.current_run
            )
            self.status_line.setText(
                f"Exported {kind} to {path.name}. Draft only; no existing file overwritten."
            )
            return True
        except Exception as error:
            self._exception(error)
            return False

    def _refresh_document_label(self) -> None:
        name = self.file_path.name if self.file_path is not None else "Unsaved section workspace"
        title = next(tool.title for tool in self.tools if tool.id == self._active_tool)
        marker = " *" if self.dirty else ""
        self.setWindowTitle(f"struct_ai — {name}{marker} · DRAFT / NOT BUILDING DESIGN")
        self.document_label.setText(
            f"{name}{marker}\n{title}\nNo building model or project design is stored here."
        )

    def show_diagnostic(self) -> None:
        from struct_ai.gui.spike_window import SpikeWindow

        if (
            self.assistant.running
            or self.building_intake.running
            or self._section_busy
            or self.grid_frame.running
            or self.multi_frame.running
            or any(window.task_running for window in self._diagnostics)
        ):
            return
        window = SpikeWindow(settings=self.settings, theme=self.theme)
        window.running_changed.connect(self._diagnostic_busy_changed)
        window.show()
        self._diagnostics.append(window)

    def show_catalogue(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Code catalogue · all records remain unverified")
        dialog.resize(850, 600)
        layout = QVBoxLayout(dialog)
        audit = engine_service.list_code_constants()
        layout.addWidget(
            label(
                f"{len(audit.unverified)} UNVERIFIED catalogue records · not the actual-use count",
                "subtitle",
                wrap=True,
            )
        )
        box = read_only_text(
            "Full code-data catalogue with sources, units and verification metadata"
        )
        box.setPlainText(audit.model_dump_json(indent=2))
        layout.addWidget(box)
        layout.addWidget(
            button(
                "Copy catalogue JSON", lambda: QApplication.clipboard().setText(box.toPlainText())
            )
        )
        layout.addWidget(button("Close", dialog.accept))
        self._dialogs.append(dialog)
        accessible_children(dialog)
        dialog.show()

    def copy_diagnostics(self) -> None:
        QApplication.clipboard().setText(engine_service.get_diagnostics_text())

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._closing:
            event.accept()
            return
        if self.worker is not None and self.worker.running:
            answer = self._question(
                "Stop calculation and close?",
                "The active process will be cancelled and unsaved section inputs discarded. Close?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        elif not self._confirm_discard():
            event.ignore()
            return
        if self.building_intake.running:
            answer = self._question(
                "Stop PDF task and close?",
                "The PDF task will be cancelled and unsaved intake facts discarded. Close?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        elif not self.building_intake.confirm_discard():
            event.ignore()
            return
        if any(window.task_running for window in self._diagnostics):
            answer = self._question(
                "Stop diagnostic and close?",
                "The active solver diagnostic will be cancelled. Close?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        if self.grid_frame.running:
            answer = self._question(
                "Stop frame analysis and close?",
                "The frame process will be cancelled and unsaved inputs discarded. Close?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        elif not self.grid_frame.confirm_discard():
            event.ignore()
            return
        if self.multi_frame.running:
            answer = self._question(
                "Stop multi-case analysis and close?",
                "The source replay will be cancelled and unsaved inputs discarded. Close?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        elif not self.multi_frame.confirm_discard():
            event.ignore()
            return
        if not self.surface_loads.confirm_discard():
            event.ignore()
            return
        if not self.seismic_weight.confirm_discard():
            event.ignore()
            return
        if not self.seismic_spectrum.confirm_discard():
            event.ignore()
            return
        if not self.seismic_arithmetic.confirm_discard():
            event.ignore()
            return
        if not self.load_combinations_widget.confirm_discard():
            event.ignore()
            return
        frame_was_running = self.grid_frame.running
        multi_was_running = self.multi_frame.running
        pdf_was_running = self.building_intake.running
        assistant_was_running = self.assistant.running
        section_was_running = self._section_busy
        try:
            self.grid_frame.shutdown()
            self.multi_frame.shutdown()
            self.building_intake.shutdown()
            self.assistant.shutdown()
            if self.worker is not None:
                self.worker.close()
            for window in self._diagnostics:
                if not window.close():
                    raise RuntimeError(
                        "A solver diagnostic did not close; the workspace remains open."
                    )
        except Exception as error:
            self.grid_frame.resume_after_failed_shutdown(
                task_cancelled=frame_was_running and not self.grid_frame.running
            )
            self.multi_frame.resume_after_failed_shutdown(
                task_cancelled=multi_was_running and not self.multi_frame.running
            )
            pdf_cancelled = pdf_was_running and not self.building_intake.running
            self.building_intake.resume_after_failed_shutdown(task_cancelled=pdf_cancelled)
            if pdf_cancelled:
                self.ai_state.setText("LOCAL AI OPTIONAL")
            self.assistant.resume_after_failed_shutdown(
                task_cancelled=assistant_was_running and not self.assistant.running
            )
            if section_was_running and self.worker is not None and not self.worker.running:
                self._cancelled(
                    "Calculation cancelled during the attempted close. No result published."
                )
            self._set_busy(self.worker is not None and self.worker.running)
            self._exception(error)
            event.ignore()
            return
        self._closing = True
        for dialog in self._dialogs:
            dialog.close()
        event.accept()
