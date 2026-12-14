import json
from collections import deque
from contextlib import contextmanager
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, Qt, QThread, QTimer
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QScrollBar,
)

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import PAGES, DesignerWindow
from struct_ai.gui.workers.section_worker import SectionWorker
from struct_ai.services import engine_service as service
from struct_ai.services.section_samples import SAMPLES


@pytest.fixture
def fresh_desktop(qapp, qtbot, tmp_path):
    configure_application(qapp)
    widget = DesignerWindow(
        settings=QSettings(str(tmp_path / "desktop.ini"), QSettings.Format.IniFormat), theme="light"
    )

    def before_close(window):
        # pytest-qt closes widgets BEFORE fixture finalizers. Do cleanup at its documented
        # hook, not by weakening the application's tested unsaved-input confirmation.
        if window.worker is not None and window.worker.running:
            window.cancel_run()
            qtbot.waitUntil(lambda: not window.worker.running, timeout=10_000)
        window.dirty = False

    qtbot.addWidget(widget, before_close_func=before_close)
    widget.show()
    qapp.processEvents()
    yield widget


def prepare_desktop(window, _qtbot):
    """There is no global startup gate; retain the helper for cross-test setup clarity."""
    assert window.page_title.text() == "Calculate"
    assert window.run_button.isEnabled()
    assert window.current_run is None


@pytest.fixture
def desktop(fresh_desktop, qtbot):
    prepare_desktop(fresh_desktop, qtbot)
    return fresh_desktop


def load_sample_through_widgets(window, qtbot, tool_id, sample_id):
    window.show_inputs()
    window.tool_combo.setCurrentIndex(window.tool_combo.findData(tool_id))
    window.show_inputs()
    assert window.sample_button.isVisible()
    qtbot.mouseClick(window.sample_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.sample_dialog.isVisible())
    window.sample_combo.setCurrentIndex(window.sample_combo.findData(sample_id))
    qtbot.mouseClick(window.sample_load_button, Qt.MouseButton.LeftButton)
    assert not window.sample_dialog.isVisible()
    assert window.current_run is None
    if tool_id.startswith("ductile_"):
        assert "SAMPLE ONLY" in window.status_line.text()  # Before the acknowledgement edit.
    for path, field in window.form.fields.items():
        if path.endswith("acknowledge_unverified"):
            assert field.currentData() == "false"
            field.setCurrentIndex(field.findData("true"))


def run_through_widgets(window, qtbot):
    qtbot.mouseClick(window.run_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.worker is not None and not window.worker.running, timeout=20_000)
    assert window.run_button.isEnabled()


def test_fresh_workspace_starts_on_calculate_without_global_ack_or_prefilled_data(
    fresh_desktop,
):
    window = fresh_desktop
    assert window.page_title.text() == "Calculate"
    assert tuple(window.nav_buttons) == PAGES
    assert set(window.form.values().values()) == {""}
    assert window.form.all_inputs.isChecked()
    assert not window.form.step_selector.isVisible()
    assert not window.form.previous_step.isVisible() and not window.form.next_step.isVisible()
    assert all(
        group.isVisible() for _title, group, ancestors in window.form._groups if not ancestors
    )
    assert window.run_button.isEnabled()
    assert window.current_run is None
    assert window.checks_model.rowCount() == 0
    assert window.quantities_model.rowCount() == 0
    assert "not a complete" in window.draft_notice.text()
    assert not hasattr(window, "acknowledgement_dialog")


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda sample: sample.id)
def test_all_opt_in_sample_forms_run_real_services_with_exact_results(desktop, qtbot, sample):
    load_sample_through_widgets(desktop, qtbot, sample.tool_id, sample.id)
    fields = desktop.form.values()
    expected = service.run_section_form(sample.tool_id, fields)
    ticks = []
    timer = QTimer(desktop)
    timer.setInterval(5)
    timer.timeout.connect(lambda: ticks.append(True))
    timer.start()
    run_through_widgets(desktop, qtbot)
    timer.stop()
    assert desktop.error_dialog is None
    assert desktop.current_run == expected
    assert desktop.checks_model.checks == expected.result.checks
    assert desktop.result_tabs.currentIndex() == 0
    overview = desktop.result_summary.toPlainText()
    passed = sum(check.ok for check in expected.result.checks)
    assert (
        f"Returned checks: {passed} PASS · {len(expected.result.checks) - passed} FAIL" in overview
    )
    assert expected.result.checks[0].name in overview
    assert "not a complete building design" in overview.lower()
    if expected.result.kind == "DRAFT_BEAM_COMPONENT_CHECKS":
        assert desktop.quantities_model.rows == tuple(
            (q.name, q.value, q.units, q.basis) for q in expected.result.quantities
        )
        if not expected.result.quantities:
            assert desktop.result_tabs.currentIndex() == 0  # returned-result overview is first
    assert desktop.report_box.toPlainText() == service.section_report(expected)
    assert json.loads(desktop.result_json.toPlainText()) == expected.model_dump(mode="json")
    assert desktop.notice.text() == expected.result.code_usage.warning
    assert desktop.current_run.result_hash in desktop.provenance.text()
    assert desktop.state_chip.text() == "DRAFT CHECKS PASS"
    assert desktop.export_buttons["report"].isEnabled()
    assert ticks, "The actual UI event loop must remain responsive during execution"
    assert (
        desktop.beam_checks_table.indexWidget(desktop.beam_checks_table.model().index(0, 0)) is None
    )


def test_empty_input_error_is_visible_copyable_and_does_not_create_a_result(desktop, qtbot, qapp):
    desktop.show_page("Calculate")
    run_through_widgets(desktop, qtbot)
    error = desktop.error_dialog
    assert error is not None and error.isVisible()
    assert error.error["type"] == "InputOutOfRange"
    assert all(key in error.error for key in ("clause", "value", "limit"))
    assert desktop.current_run is None
    assert desktop.checks_model.rowCount() == 0
    assert desktop.form.fields["calculation_label"].property("invalid")
    qtbot.mouseClick(error.details_toggle, Qt.MouseButton.LeftButton)
    assert "Traceback" in error.technical_box.toPlainText()
    qtbot.mouseClick(error.copy_button, Qt.MouseButton.LeftButton)
    assert "InputOutOfRange" in qapp.clipboard().text()
    error.close()


def test_input_edit_invalidates_tables_trace_hash_and_exports_on_every_page(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    run_through_widgets(desktop, qtbot)
    desktop.form.fields["factored_moment_kn_m"].setText("121")
    assert desktop.current_run is None
    assert desktop.checks_model.rowCount() == 0
    assert desktop.quantities_model.rowCount() == 0
    assert desktop.report_box.toPlainText() == ""
    assert desktop.output_report.toPlainText() == ""
    assert desktop.result_json.toPlainText() == ""
    assert not desktop.export_buttons["result"].isEnabled()
    assert not desktop.export_buttons["report"].isEnabled()
    assert "No current result" in desktop.provenance.text()
    assert desktop.state_chip.text() == "NEEDS RUN"


def test_failed_checks_keep_revise_section_and_filter_exact_returned_failures(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "shear_torsion", "SAMPLE_beam_shear")
    desktop.form.fields["stirrups.spacing_mm"].setText("1000")
    run_through_widgets(desktop, qtbot)
    run = desktop.current_run
    assert run.result.status == "REVISE_SECTION"
    assert desktop.state_chip.text() == "REVISE SECTION"
    overview = desktop.result_summary.toPlainText()
    assert "REVISE SECTION" in overview and "Returned checks:" in overview
    for check in run.result.checks:
        if not check.ok:
            assert "FAIL · " + check.name in overview
    desktop.show_page("Checks")
    qtbot.mouseClick(desktop.failed_only, Qt.MouseButton.LeftButton)
    assert desktop.all_checks_table.model().rowCount() == sum(
        not check.ok for check in run.result.checks
    )
    assert desktop.checks_model.checks == run.result.checks
    assert "REVISE_SECTION" in desktop.output_report.toPlainText()


def test_unimplemented_fire_route_remains_a_real_typed_refusal(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "cover_spacing", "SAMPLE_beam_cover_spacing")
    field = desktop.form.fields["request_fire_check"]
    field.setCurrentIndex(field.findData("true"))
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run is None
    assert desktop.error_dialog.error["type"] == "MissingCodeValue"
    assert desktop.checks_model.rowCount() == 0
    assert not desktop.export_buttons["result"].isEnabled()


def test_real_cancel_has_no_partial_output_and_next_run_succeeds(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    qtbot.mouseClick(desktop.run_button, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(desktop.cancel_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: not desktop.worker.running, timeout=10_000)
    assert desktop.current_run is None
    assert desktop.state_chip.text() == "CANCELLED"
    assert desktop.checks_model.rowCount() == 0
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run is not None


def test_actual_section_worker_suppresses_already_queued_late_result(desktop, qtbot, qapp):
    fields = service.load_section_sample("flexure_design", "SAMPLE_beam_rectangular")
    worker = SectionWorker("flexure_design", desktop)
    results, cancellations, events, errors, execution_threads = [], [], [], [], []
    worker.succeeded.connect(results.append)
    worker.cancelled.connect(cancellations.append)
    worker.failed.connect(lambda error, _details: errors.append(error))
    worker._thread.started.connect(
        lambda: execution_threads.append(QThread.currentThread()),
        Qt.ConnectionType.DirectConnection,
    )
    worker._thread.event_ready.connect(events.append, Qt.ConnectionType.DirectConnection)
    try:
        worker.start(fields)
        assert worker._thread.wait(20_000)
        assert [event.kind for event in events].count("result") == 1
        worker.cancel()
        qtbot.waitUntil(lambda: not worker.running)
        assert results == []
        assert len(cancellations) == 1
        assert errors == []
        assert execution_threads == [worker._thread]
        assert worker._thread != qapp.thread()
    finally:
        worker.close()


def test_section_save_load_export_and_file_conflict_keep_results_honest(desktop, qtbot, tmp_path):
    load_sample_through_widgets(desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    run_through_widgets(desktop, qtbot)
    original = desktop.current_run
    path = tmp_path / "with spaces.section.json"
    assert desktop.save_workspace_to(path)
    assert not desktop.dirty
    assert desktop.export_to(tmp_path / "trace.md", "report")
    assert (tmp_path / "trace.md").read_text(encoding="utf-8") == service.section_report(original)
    assert not desktop.export_to(tmp_path / "trace.md", "report")
    assert desktop.error_dialog.error["type"] == "FileExistsError"
    assert desktop.current_run == original  # an I/O failure must not erase a valid calculation
    desktop.error_dialog.close()
    assert desktop.open_workspace_from(path)
    assert desktop.current_run is None
    assert desktop.historical_run == original
    assert desktop.checks_model.rowCount() == 0
    assert not desktop.export_buttons["report"].isEnabled()
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run == original
    path.write_text("external update", encoding="utf-8")
    assert not desktop.save_workspace_to(path, replace_opened=True)
    assert path.read_text() == "external update"


def test_navigation_scope_gates_theme_and_no_silent_building_results(desktop, qtbot):
    for name in PAGES:
        qtbot.mouseClick(desktop.nav_buttons[name], Qt.MouseButton.LeftButton)
        assert desktop.pages.currentWidget() is desktop.page_widgets[name]
        assert desktop.page_title.text() == name
        assert desktop.draft_notice.isVisible()
    model = desktop.page_widgets["Model"]
    assert "NOT IMPLEMENTED" in " ".join(
        label.text() for label in model.findChildren(type(desktop.draft_notice))
    )
    assert any(
        control.isEnabled() and control.text() == "Open section calculator"
        for control in model.findChildren(QAbstractButton)
    )
    loads = desktop.page_widgets["Loads & seismic"]
    assert desktop.surface_loads in loads.findChildren(type(desktop.surface_loads))
    assert desktop.load_combinations_widget in loads.findChildren(
        type(desktop.load_combinations_widget)
    )
    assert "externally established" in desktop.load_combinations_widget.scope_notice.text()
    assert any(
        "BUILDING LOADS / SEISMIC · NOT IMPLEMENTED" in label.text()
        for label in loads.findChildren(type(desktop.draft_notice))
    )
    qtbot.mouseClick(desktop.theme_button, Qt.MouseButton.LeftButton)
    assert desktop.theme == "dark"
    assert desktop.settings.value("appearance/theme") == "dark"
    assert desktop.current_run is None
    with pytest.raises(NotImplementedError):
        service.design_building({})


def test_optional_pdf_intake_starts_collapsed_and_toggles_without_touching_calculation(
    desktop,
):
    assert desktop.intake_card.isHidden()
    assert desktop.current_run is None
    desktop.toggle_project_intake()
    assert not desktop.intake_card.isHidden()
    assert desktop.project_intake_button.text() == "Hide optional PDF intake"
    assert desktop.project_intake_button.accessibleName() == desktop.project_intake_button.text()
    assert desktop.current_run is None
    desktop.toggle_project_intake()
    assert desktop.intake_card.isHidden()
    assert desktop.project_intake_button.text() == "Open optional PDF intake…"
    assert desktop.project_intake_button.accessibleName() == desktop.project_intake_button.text()
    assert desktop.page_title.text() == "Project"
    assert desktop.current_run is None


def test_all_explicit_and_qt_created_interactive_widgets_are_named(desktop):
    types = (
        QAbstractButton,
        QAbstractItemView,
        QLineEdit,
        QComboBox,
        QScrollArea,
        QScrollBar,
        QPlainTextEdit,
    )
    unnamed = [
        type(widget).__name__
        for widget in desktop.findChildren(object)
        if isinstance(widget, types) and not widget.accessibleName()
    ]
    assert unnamed == []


def test_unsaved_tool_change_can_be_cancelled_without_losing_input(desktop, qtbot, qapp):
    desktop.form.fields["calculation_label"].setText("Keep this draft")
    original = desktop.form.values()

    def reject_change():
        dialog = qapp.activeModalWidget()
        assert isinstance(dialog, QMessageBox)
        qtbot.mouseClick(
            dialog.button(QMessageBox.StandardButton.Cancel), Qt.MouseButton.LeftButton
        )

    QTimer.singleShot(30, reject_change)
    desktop.tool_combo.setCurrentIndex(1)
    assert desktop._active_tool == "flexure_design"
    assert desktop.form.values() == original
    assert desktop.dirty


def test_actual_diagnostic_is_reachable_without_command_line(desktop, qtbot):
    desktop.show_page("Analysis")
    qtbot.mouseClick(desktop.diagnostic_button, Qt.MouseButton.LeftButton)
    diagnostic = desktop._diagnostics[-1]
    assert diagnostic.isVisible()
    qtbot.mouseClick(diagnostic.run_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: diagnostic.current_run is not None and not diagnostic.worker.running, timeout=20_000
    )
    assert len(diagnostic.current_run.result.checks) == 5
    diagnostic.close()


@contextmanager
def answer_actual_modals(qapp, *steps):
    """Drive actual Qt dialogs, with a rejection deadline so failures cannot hang pytest."""
    pending = deque(steps)
    errors, seen = [], []
    timer, deadline = QTimer(), QTimer()
    deadline.setSingleShot(True)

    def answer():
        dialog = qapp.activeModalWidget()
        if dialog is None or dialog in seen or not pending:
            return
        expected_type, action = pending.popleft()
        seen.append(dialog)
        try:
            assert isinstance(dialog, expected_type), type(dialog).__name__
            action(dialog)
        except Exception as error:
            errors.append(error)
            dialog.reject()

    def abort():
        errors.append(AssertionError("Expected modal action did not finish within five seconds"))
        dialog = qapp.activeModalWidget()
        if dialog is not None:
            dialog.reject()

    timer.timeout.connect(answer)
    deadline.timeout.connect(abort)
    timer.start(5)
    deadline.start(5_000)
    try:
        yield
    finally:
        timer.stop()
        deadline.stop()
    if errors:
        raise errors[0]
    assert not pending, "The UI did not open every expected dialog"


@pytest.fixture
def qt_file_dialogs(qapp):
    # Use Qt's real offscreen-compatible file chooser, not a mocked filename return.
    attribute = Qt.ApplicationAttribute.AA_DontUseNativeDialogs
    original = qapp.testAttribute(attribute)
    qapp.setAttribute(attribute, True)
    yield
    qapp.setAttribute(attribute, original)


def select_actual_file(dialog, path):
    dialog.setDirectory(str(path.parent))
    dialog.selectFile(path.name)
    dialog.accept()


def test_import_button_uses_real_file_dialog_and_requires_fresh_acknowledgement(
    desktop, qtbot, qapp, qt_file_dialogs, tmp_path
):
    source = tmp_path / "explicit sample.json"
    fields = service.load_section_sample("flexure_design", "SAMPLE_beam_rectangular")
    request = service.validate_section_form("flexure_design", fields)
    source.write_text(request.model_dump_json(), encoding="utf-8")
    desktop.show_page("Calculate")
    with answer_actual_modals(
        qapp, (QFileDialog, lambda dialog: select_actual_file(dialog, source))
    ):
        qtbot.mouseClick(desktop.import_button, Qt.MouseButton.LeftButton)
    imported = desktop.form.values()
    assert imported["acknowledge_unverified"] == "false"
    assert imported == fields | {"acknowledge_unverified": "false"}
    assert desktop.current_run is None and desktop.dirty
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run is None
    assert desktop.error_dialog.error["type"] == "InputOutOfRange"
    desktop.error_dialog.close()


def test_save_and_open_buttons_use_actual_file_dialogs_and_restore_incomplete_draft(
    desktop, qtbot, qapp, qt_file_dialogs, tmp_path
):
    path = tmp_path / "uncompleted input.section.json"
    desktop.form.fields["calculation_label"].setText("Explicit incomplete draft")
    before = desktop.form.values()
    with answer_actual_modals(qapp, (QFileDialog, lambda dialog: select_actual_file(dialog, path))):
        qtbot.mouseClick(desktop.save_button, Qt.MouseButton.LeftButton)
    assert desktop.file_path == path and not desktop.dirty
    desktop.new_workspace()
    assert set(desktop.form.values().values()) == {""}
    with answer_actual_modals(qapp, (QFileDialog, lambda dialog: select_actual_file(dialog, path))):
        qtbot.mouseClick(desktop.open_button, Qt.MouseButton.LeftButton)
    assert desktop.form.values() == before
    assert desktop.current_run is None
    assert desktop.checks_model.rowCount() == 0


def test_dirty_tool_change_save_saves_old_tool_before_loading_new_one(
    desktop, qtbot, qapp, qt_file_dialogs, tmp_path
):
    path = tmp_path / "before switching.section.json"
    desktop.form.fields["calculation_label"].setText("Do not save under the next tool")
    old_fields = desktop.form.values()
    with answer_actual_modals(
        qapp,
        (QMessageBox, lambda dialog: dialog.button(QMessageBox.StandardButton.Save).click()),
        (QFileDialog, lambda dialog: select_actual_file(dialog, path)),
    ):
        desktop.tool_combo.setCurrentIndex(desktop.tool_combo.findData("development_length"))
    document, _digest = service.load_section_workspace(path)
    assert document.workspace.tool_id == "flexure_design"
    assert document.workspace.fields == old_fields
    assert desktop._active_tool == "development_length"
    assert set(desktop.form.values().values()) == {""}
    assert desktop.file_path is None and not desktop.dirty


def test_dirty_close_cancel_preserves_input(desktop, qapp):
    desktop.form.fields["calculation_label"].setText("Still being edited")
    before = desktop.form.values()
    with answer_actual_modals(
        qapp,
        (QMessageBox, lambda dialog: dialog.button(QMessageBox.StandardButton.Cancel).click()),
    ):
        assert not desktop.close()
    assert desktop.isVisible() and not desktop._closing
    assert desktop.form.values() == before and desktop.dirty


@pytest.mark.parametrize("close_confirmed", [False, True], ids=["keep-working", "stop-and-close"])
def test_busy_close_requires_explicit_choice_and_cleans_real_process(
    desktop, qtbot, qapp, close_confirmed
):
    load_sample_through_widgets(desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    qtbot.mouseClick(desktop.run_button, Qt.MouseButton.LeftButton)
    assert desktop.worker.running
    choice = QMessageBox.StandardButton.Yes if close_confirmed else QMessageBox.StandardButton.No
    with answer_actual_modals(qapp, (QMessageBox, lambda dialog: dialog.button(choice).click())):
        assert desktop.close() == close_confirmed
    if close_confirmed:
        assert not desktop.isVisible() and not desktop.worker.running
        assert not desktop.worker._thread.isRunning()
        assert desktop._closing
    else:
        assert desktop.isVisible() and not desktop._closing
        desktop.cancel_run()
        qtbot.waitUntil(lambda: not desktop.worker.running, timeout=10_000)
    assert desktop.current_run is None


def test_invalid_field_gets_keyboard_focus_when_error_dialog_is_closed(desktop, qtbot, qapp):
    desktop.show_page("Calculate")
    run_through_widgets(desktop, qtbot)
    field = desktop.form.fields["calculation_label"]
    assert field.property("invalid")
    desktop.error_dialog.close()
    desktop.activateWindow()
    qtbot.waitUntil(lambda: qapp.focusWidget() is field, timeout=1_000)
    assert field.isVisible() and field.isEnabled()


def test_unknown_saved_choice_is_shown_not_replaced_by_valid_default(desktop, qtbot, tmp_path):
    fields = service.load_section_sample("flexure_design", "SAMPLE_beam_rectangular")
    fields["materials.steel_grade"] = "not-a-real-grade"
    path = tmp_path / "invalid-choice.section.json"
    service.save_section_workspace(path, "flexure_design", fields, None)
    assert desktop.open_workspace_from(path)
    field = desktop.form.fields["materials.steel_grade"]
    assert field.currentData() == "not-a-real-grade"
    assert "Invalid saved choice" in field.currentText()
    assert desktop.form.values() == fields
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run is None
    assert desktop.error_dialog.error["type"] == "InputOutOfRange"
    desktop.error_dialog.close()


def test_stale_revision_is_not_displayed_or_exported_after_real_run(desktop, qtbot, tmp_path):
    load_sample_through_widgets(desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    run_through_widgets(desktop, qtbot)
    original = desktop.current_run
    desktop.form.fields["factored_moment_kn_m"].setText("121")
    desktop._receive_run(original)  # Same genuine result, deliberately delivered after an edit.
    assert desktop.current_run is None and desktop.checks_model.rowCount() == 0
    assert "Late result discarded" in desktop.status_line.text()
    target = tmp_path / "stale.json"
    assert not desktop.export_to(target, "result")
    assert not target.exists()
    assert desktop.error_dialog.error["type"] == "InputOutOfRange"
    desktop.error_dialog.close()


def test_section_pass_is_not_shown_as_approval_on_unimplemented_pages(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    run_through_widgets(desktop, qtbot)
    assert desktop.state_chip.isVisible()
    for name in ("Project", "Model", "Loads & seismic", "Analysis", "Settings"):
        desktop.show_page(name)
        assert not desktop.state_chip.isVisible()
        assert desktop.draft_notice.isVisible()
    for name in ("Calculate", "Checks", "Outputs"):
        desktop.show_page(name)
        assert desktop.state_chip.isVisible()
        assert desktop.state_chip.text() == "DRAFT CHECKS PASS"


def test_startup_has_no_global_review_dialog_or_implicit_result(fresh_desktop, qtbot):
    window = fresh_desktop
    qtbot.wait(20)
    assert window.isVisible()
    assert window.page_title.text() == "Calculate"
    assert window.run_button.isEnabled()
    assert window.worker is None and window.current_run is None
    assert not hasattr(window, "acknowledgement_dialog")


def test_unified_tool_selector_preserves_draft_on_cancel_and_opens_column_in_calculate(
    desktop, qtbot
):
    desktop.form.fields["calculation_label"].setText("Keep my beam draft")
    before = desktop.form.values()
    target = desktop.tool_combo.findData("column_interaction")

    def cancel():
        dialog = desktop.findChildren(QMessageBox)[-1]
        dialog.button(QMessageBox.StandardButton.Cancel).click()

    QTimer.singleShot(20, cancel)
    desktop.tool_combo.setCurrentIndex(target)
    assert desktop._active_tool == "flexure_design"
    assert desktop.tool_combo.currentData() == "flexure_design"
    assert desktop.form.values() == before
    desktop.dirty = False  # Deliberately discard only this synthetic draft.
    desktop.tool_combo.setCurrentIndex(target)
    assert desktop._active_tool == "column_interaction"
    assert desktop.page_title.text() == "Calculate"
    assert set(desktop.form.values().values()) == {""}
    assert desktop.run_button.isVisible() and desktop.run_button.isEnabled()
    assert desktop.result_tabs.isTabVisible(desktop.curve_tab)
    assert desktop.current_run is None


def test_column_real_worker_curves_table_axis_switch_save_reopen_and_edit_invalidation(
    desktop, qtbot, tmp_path
):
    load_sample_through_widgets(desktop, qtbot, "column_interaction", "SAMPLE_column_biaxial")
    assert desktop.page_title.text() == "Calculate"
    run_through_widgets(desktop, qtbot)
    original = desktop.current_run
    assert original.result.status == "DRAFT_COLUMN_CHECKS_PASS"
    assert desktop.quantities_model.rows == tuple(
        (q.name, q.value, q.units, q.basis) for q in original.result.quantities
    )
    desktop.result_tabs.setCurrentIndex(desktop.curve_tab)
    plot = desktop.interaction_plot
    assert plot.isVisible()
    assert plot.source.currentData() == "conservative"
    assert plot.model.points == original.result.curves[0].conservative_coordinates
    assert "RAW CURVE NONCONVEXITY" in desktop.status_line.text()
    plot.source.setCurrentIndex(plot.source.findData("raw"))
    assert plot.model.points == original.result.curves[0].coordinates
    plot.axis.setCurrentIndex(1)
    assert plot.model.points == original.result.curves[1].coordinates
    plot.source.setCurrentIndex(plot.source.findData("conservative"))
    assert plot.model.points == original.result.curves[1].conservative_coordinates
    assert plot.canvas.demand == (1200.0, 65.0)
    assert "not a biaxial pass" in plot.note.text()
    desktop.toggle_theme()
    assert not desktop.grab().isNull()  # actual QPainter path, not a mocked plot
    path = tmp_path / "column.section.json"
    assert desktop.save_workspace_to(path)
    assert desktop.open_workspace_from(path)
    assert desktop.current_run is None
    assert desktop.historical_run == original
    assert plot.model.rowCount() == 0
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run == original
    desktop.form.fields["factored_moment_x_kn_m"].setText("91")
    assert desktop.current_run is None
    assert plot.model.rowCount() == 0 and plot.canvas.demand is None
    assert not plot.note.toolTip() and not plot.note.accessibleDescription()
    assert not desktop.export_buttons["report"].isEnabled()


def test_column_scope_error_retains_inputs_and_publishes_no_curve(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "column_interaction", "SAMPLE_column_biaxial")
    desktop.form.fields["lengths.effective_length_for_y_bending_mm"].setText("4800")
    before = desktop.form.values()
    run_through_widgets(desktop, qtbot)
    assert desktop.error_dialog.error["type"] == "ScopeRefusal"
    assert "25.1.2" in desktop.error_dialog.error["clause"]
    assert desktop.current_run is None
    assert desktop.interaction_plot.model.rowCount() == 0
    assert desktop.form.values() == before
    assert desktop.page_title.text() == "Calculate"
    desktop.error_dialog.close()


def test_nonconvex_column_failure_visible_in_checks_plot_report_and_exports(
    desktop, qtbot, tmp_path
):
    from pathlib import Path

    desktop.replace_form("column_interaction", service.blank_section_form("column_interaction"))
    source = Path(__file__).resolve().parents[1] / "fixtures/column_nonconvex.json"
    assert desktop.import_input_from(source)
    field = desktop.form.fields["acknowledge_unverified"]
    field.setCurrentIndex(field.findData("true"))
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run.result.status == "REVISE_SECTION"
    assert desktop.state_chip.text() == "REVISE SECTION"
    assert any("convexity" in c.name and not c.ok for c in desktop.checks_model.checks)
    assert "NUMERICAL VERIFICATION FAILED" in desktop.report_box.toPlainText()
    desktop.result_tabs.setCurrentIndex(desktop.curve_tab)
    desktop.interaction_plot.axis.setCurrentIndex(1)
    assert "NONCONVEXITY" in desktop.interaction_plot.note.text()
    assert desktop.export_to(tmp_path / "nonconvex.json", "result")
    saved = json.loads((tmp_path / "nonconvex.json").read_text(encoding="utf-8"))
    assert saved["result"]["status"] == "REVISE_SECTION"


def test_current_result_chip_only_appears_on_calculation_checks_and_outputs(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "column_interaction", "SAMPLE_column_biaxial")
    run_through_widgets(desktop, qtbot)
    original = desktop.current_run
    for name in ("Calculate", "Checks", "Outputs"):
        qtbot.mouseClick(desktop.nav_buttons[name], Qt.MouseButton.LeftButton)
        assert desktop.state_chip.isVisible()
        assert desktop.current_run == original
    for name in ("Project", "Model", "Loads & seismic", "Analysis", "Settings"):
        qtbot.mouseClick(desktop.nav_buttons[name], Qt.MouseButton.LeftButton)
        assert not desktop.state_chip.isVisible()
        assert desktop.current_run == original
    assert desktop.draft_notice.isVisible()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_column_painter_uses_actual_contrasting_theme_pixels(desktop, qtbot, theme):
    from PySide6.QtGui import QColor

    from struct_ai.gui.theme.tokens import PALETTES, contrast_ratio

    load_sample_through_widgets(desktop, qtbot, "column_interaction", "SAMPLE_column_biaxial")
    run_through_widgets(desktop, qtbot)
    desktop.result_tabs.setCurrentIndex(desktop.curve_tab)
    desktop.apply_theme(theme, persist=False)
    canvas = desktop.interaction_plot.canvas
    image = canvas.grab().toImage()
    tokens = PALETTES[theme]
    assert image.pixelColor(0, 0) == QColor(tokens.surface)
    assert contrast_ratio(tokens.text, tokens.surface) >= 4.5
    assert contrast_ratio(tokens.accent, tokens.surface) >= 4.5
    assert any(
        image.pixelColor(x, y) == QColor(tokens.text)
        for y in range(22)
        for x in range(image.width())
    ), "No full-contrast axis-title glyph pixels were painted"


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_mixed_cage_controls_conditional_field_worker_and_stale_state(desktop, qtbot, theme):
    from tests.unit.test_column_mixed_cage import mixed_request

    payload = mixed_request()
    fields = service.section_form_from_json("column_interaction", json.dumps(payload))
    desktop.replace_form("column_interaction", fields)
    desktop.show_page("Calculate")
    desktop.apply_theme(theme, persist=False)
    desktop.form.show_field("cage.arrangement")
    arrangement = desktop.form.fields["cage.arrangement"]
    alternate = desktop.form.fields["cage.alternate_bar_diameter_mm"]
    assert arrangement.currentData() == "SYMMETRIC_ALTERNATING_PERIMETER"
    assert alternate.isVisible() and alternate.text() == "22.0"
    assert alternate.accessibleName() and alternate.toolTip()
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run == service.assess_column(payload)
    assert desktop.state_chip.text() == "REVISE SECTION"
    assert "Declared cage" in desktop.report_box.toPlainText()
    assert not desktop.grab().isNull()
    arrangement.setCurrentIndex(arrangement.findData("SYMMETRIC_RECTANGULAR_PERIMETER"))
    assert not alternate.isVisible()
    assert alternate.text() == "22.0"  # Preserved inactive draft, NOT a silently erased value.
    assert desktop.current_run is None
    assert desktop.interaction_plot.model.rowCount() == 0
    assert not desktop.export_buttons["report"].isEnabled()
    uniform = service.validate_section_form("column_interaction", desktop.form.values())
    assert "alternate_bar_diameter_mm" not in uniform.cage.model_dump()
    arrangement.setCurrentIndex(arrangement.findData("SYMMETRIC_ALTERNATING_PERIMETER"))
    assert alternate.isVisible()
    assert desktop.form.values() == fields
    alternate.setText("22.5")
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run.result.inputs.cage.alternate_bar_diameter_mm == 22.5


def test_old_uniform_cage_workspace_opens_in_ui_without_changing_historical_hash(
    desktop, qtbot, tmp_path
):
    from tests.unit.test_mixed_cage_forms import legacy_column_document

    payload, original = legacy_column_document()
    path = tmp_path / "old-column.section.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert desktop.open_workspace_from(path)
    assert desktop.current_run is None
    assert desktop.historical_run == original
    assert "Legacy uniform-cage" in desktop.status_line.text()
    assert desktop.form.fields["cage.arrangement"].currentData() == (
        "SYMMETRIC_RECTANGULAR_PERIMETER"
    )
    assert not desktop.form.fields["cage.alternate_bar_diameter_mm"].isVisible()
    run_through_widgets(desktop, qtbot)
    # Rerun uses the expanded GLOBAL catalogue. Preserve archived bytes/hashes;
    # compare every other returned field, not just a few selected capacities.
    current = desktop.current_run.result.model_dump()
    historical = original.result.model_dump()
    assert current["code_usage"].pop("data_digest") == service.list_code_constants().data_digest
    assert historical["code_usage"].pop("data_digest") == (
        "182f5cd70facd992e854d33db6ce1e52b40df932230299d9bb895c886175d3f2"
    )
    assert current == historical
    assert desktop.current_run.result_hash != original.result_hash
    assert json.loads(path.read_text(encoding="utf-8")) == payload


@pytest.mark.parametrize("layout", ["A", "B"])
def test_reference_column_chooser_requires_manual_method_and_retains_actual_failure(
    desktop, qtbot, layout
):
    desktop.replace_form("column_interaction", service.blank_section_form("column_interaction"))
    desktop.show_page("Calculate")
    before = desktop.form.values()
    qtbot.mouseClick(desktop.sample_button, Qt.MouseButton.LeftButton)
    case_id = "EQ26_T27_C12_" + layout
    assert desktop.sample_combo.count() == 101  # One synthetic plus 100 explicit interpretations.
    desktop.sample_combo.setCurrentIndex(desktop.sample_combo.findData(case_id))
    assert desktop.form.values() == before  # Previewing is not loading or running.
    assert "SWAY" in desktop.sample_description.toPlainText()
    assert "conditional" in desktop.sample_description.toPlainText()
    qtbot.mouseClick(desktop.sample_load_button, Qt.MouseButton.LeftButton)
    assert desktop.current_run is None
    assert desktop.form.fields["method"].currentData() == ""
    assert desktop.form.fields["acknowledge_unverified"].currentData() == "false"
    assert desktop.form.fields["factored_compression_kn"].text() == "2547.0"
    assert desktop.form.fields["factored_moment_y_kn_m"].text() == "393.0"
    for key, value in (
        ("method", "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR"),
        ("acknowledge_unverified", "true"),
    ):
        field = desktop.form.fields[key]
        field.setCurrentIndex(field.findData(value))
    expected = service.run_section_form("column_interaction", desktop.form.values())
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run == expected
    assert desktop.state_chip.text() == "REVISE SECTION"
    assert max(case.utilisation for case in expected.result.load_cases) > 1
    assert "NOT validation of the PDF sway frame" in desktop.report_box.toPlainText()


def test_reference_viewer_is_separate_from_current_result_and_contains_full_gap_report(
    desktop, qtbot
):
    load_sample_through_widgets(desktop, qtbot, "flexure_assessment", "EQ26_T18_HOGGING")
    run_through_widgets(desktop, qtbot)
    original = desktop.current_run
    assert original.result.status == "REVISE_SECTION"
    before = desktop.form.values()
    desktop.show_page("Outputs")
    qtbot.mouseClick(desktop.reference_report_button, Qt.MouseButton.LeftButton)
    assert desktop.reference_report_dialog.isVisible()
    assert desktop.reference_report_box.isReadOnly()
    assert desktop.reference_report_reading.isReadOnly()
    assert not desktop.reference_report_reading.openLinks()
    assert not desktop.reference_report_reading.openExternalLinks()
    assert "Critical column comparison" in desktop.reference_report_reading.toPlainText()
    assert desktop.reference_report_box.toPlainText() == service.eq26_reference_report()
    assert "does not reproduce the entire example" in desktop.reference_report_box.toPlainText()
    assert desktop.current_run == original
    assert desktop.form.values() == before
    desktop.reference_report_dialog.close()
    assert desktop.output_report.toPlainText() == service.section_report(original)
    assert desktop.export_buttons["report"].isEnabled()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_reference_reading_view_paints_a_contrasting_background(desktop, qtbot, theme):
    from PySide6.QtGui import QColor

    from struct_ai.gui.theme.tokens import PALETTES, contrast_ratio

    desktop.apply_theme(theme, persist=False)
    desktop.show_page("Outputs")
    qtbot.mouseClick(desktop.reference_report_button, Qt.MouseButton.LeftButton)
    browser = desktop.reference_report_reading
    image = browser.viewport().grab().toImage()
    tokens = PALETTES[theme]
    background = image.pixelColor(image.width() - 2, image.height() - 2)
    assert background == QColor(tokens.background)
    assert contrast_ratio(tokens.text, background.name()) >= 4.5
    assert any(
        image.pixelColor(x, y) == QColor(tokens.text)
        for y in range(min(80, image.height()))
        for x in range(image.width())
    ), "Reading view did not paint full-contrast title text"
    desktop.reference_report_dialog.close()


@pytest.mark.parametrize("tool", ["ductile_beam", "ductile_column", "ductile_joint"])
def test_ductile_tools_start_blank_on_their_real_page_without_fake_curves(desktop, tool):
    desktop.tool_combo.setCurrentIndex(desktop.tool_combo.findData(tool))
    assert set(desktop.form.values().values()) == {""}
    assert desktop.page_title.text() == "Calculate"
    assert desktop.form.isVisible() and desktop.run_button.isVisible()
    assert not desktop.result_tabs.isTabVisible(desktop.curve_tab)
    assert desktop.current_run is None and desktop.checks_model.rowCount() == 0
    assert desktop.draft_notice.isVisible()
    desktop.show_page("Model")
    assert not desktop.state_chip.isVisible()
    assert desktop.draft_notice.isVisible()


@pytest.mark.parametrize("tool", ["ductile_beam", "ductile_column", "ductile_joint"])
def test_ductile_real_cancel_rerun_export_reopen_and_both_theme_invalidation(
    desktop, qtbot, tmp_path, tool
):
    load_sample_through_widgets(desktop, qtbot, tool, "SAMPLE_" + tool)
    assert "synthetic external inputs" in desktop.sample_description.toPlainText()
    assert "SAMPLE" in desktop.form.fields["calculation_label"].text()
    assert desktop.state_chip.text() == "NEEDS RUN"  # Explicit acknowledgement edited the draft.
    qtbot.mouseClick(desktop.run_button, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(desktop.cancel_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: not desktop.worker.running, timeout=10_000)
    assert desktop.current_run is None and desktop.state_chip.text() == "CANCELLED"
    assert not desktop.export_buttons["report"].isEnabled()
    run_through_widgets(desktop, qtbot)
    run = desktop.current_run
    assert run == service.run_section_form(tool, desktop.form.values())
    assert desktop.quantities_model.rows == tuple(
        (q.name, q.value, q.units, q.basis) for q in run.result.quantities
    )
    assert "EXTERNAL" in desktop.status_line.text()
    assert not desktop.result_tabs.isTabVisible(desktop.curve_tab)
    assert desktop.interaction_plot.model.rowCount() == 0
    for kind in ("input", "result", "report"):
        path = tmp_path / (kind + (".md" if kind == "report" else ".json"))
        assert desktop.export_to(path, kind)
        if kind == "report":
            assert path.read_text(encoding="utf-8") == service.section_report(run)
        elif kind == "result":
            assert json.loads(path.read_text(encoding="utf-8")) == run.model_dump(mode="json")
        else:
            assert service.read_section_input_file(path, tool) == desktop.form.values()
    path = tmp_path / "ductile.section.json"
    assert desktop.save_workspace_to(path)
    saved = path.read_bytes()
    assert desktop.open_workspace_from(path)
    assert desktop.current_run is None and desktop.historical_run == run
    assert desktop.checks_model.rowCount() == 0 and not desktop.export_buttons["result"].isEnabled()
    assert "historical only" in desktop.status_line.text()
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run == run and path.read_bytes() == saved
    for theme in ("light", "dark"):
        desktop.apply_theme(theme)
        assert not desktop.grab().isNull()
        assert desktop.current_run == run and desktop.notice.text() == run.result.code_usage.warning
    desktop.form.fields["calculation_label"].setText("Changed external calculation reference")
    assert desktop.current_run is None and desktop.quantities_model.rowCount() == 0
    assert desktop.checks_model.rowCount() == 0 and not desktop.export_buttons["result"].isEnabled()
    assert not desktop.report_box.toPlainText()


def test_ductile_joint_equality_failure_is_visible_with_rule_next_to_check_name(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "ductile_joint", "SAMPLE_ductile_joint")
    desktop.form.fields["x_positive.horizontal_joint_shear_kn"].setText("1125")
    run_through_widgets(desktop, qtbot)
    run = desktop.current_run
    check = next(c for c in run.result.checks if c.name == "x_positive joint shear")
    assert not check.ok and check.ratio == 1.0 and check.demand == check.capacity == 1125.0
    assert desktop.state_chip.text() == "REVISE SECTION"
    assert "Strict < checks fail at equality" in desktop.status_line.text()
    desktop.show_page("Checks")
    qtbot.mouseClick(desktop.failed_only, Qt.MouseButton.LeftButton)
    model = desktop.all_checks_table.model()
    assert model.rowCount() == 1
    assert model.data(model.index(0, 0)) == "x_positive joint shear"
    assert model.data(model.index(0, 6)) == "< (strict)"
    assert model.data(model.index(0, 3)) == "1"
    assert model.data(model.index(0, 5)) == "FAIL"
    assert "equality fails" in model.data(model.index(0, 6), Qt.ItemDataRole.ToolTipRole)
    assert desktop.all_checks_table.horizontalHeader().visualIndex(6) == 1
    assert desktop.all_checks_table.indexWidget(model.index(0, 6)) is None
    assert desktop.draft_notice.isVisible()


@pytest.mark.parametrize(
    "tool,path,value,error_type",
    [
        ("ductile_beam", "source_basis", "CURRENT_AMENDED_CODE", "MissingCodeValue"),
        ("ductile_joint", "request_effective_width_derivation", "true", "MissingCodeValue"),
        (
            "ductile_column",
            "geometry.request_effective_link_h_derivation",
            "true",
            "MissingCodeValue",
        ),
        (
            "ductile_beam",
            "actions.capacities_match_supplied_bars_declared",
            "false",
            "ScopeRefusal",
        ),
    ],
)
def test_ductile_native_missing_data_or_unconfirmed_evidence_has_no_result(
    desktop, qtbot, tool, path, value, error_type
):
    load_sample_through_widgets(desktop, qtbot, tool, "SAMPLE_" + tool)
    field = desktop.form.fields[path]
    field.setCurrentIndex(field.findData(value))
    before = desktop.form.values()
    run_through_widgets(desktop, qtbot)
    assert desktop.form.values() == before
    assert desktop.current_run is None and desktop.checks_model.rowCount() == 0
    assert desktop.error_dialog.error["type"] == error_type
    assert desktop.error_dialog.error["clause"] and desktop.error_dialog.error["limit"]
    assert desktop.error_dialog.isVisible()
    assert not desktop.export_buttons["report"].isEnabled()


@pytest.mark.parametrize("tool", ["ductile_beam", "ductile_column", "ductile_joint"])
def test_ductile_json_import_is_strict_visible_and_resets_acknowledgement(
    desktop, qtbot, tmp_path, tool
):
    from pathlib import Path

    desktop.replace_form(tool, service.blank_section_form(tool))
    desktop.show_inputs()
    source = Path(__file__).resolve().parents[2] / "examples" / ("SAMPLE_" + tool + ".json")
    assert desktop.import_input_from(source)
    ack = desktop.form.fields["acknowledge_unverified"]
    assert ack.currentData() == "false"
    assert desktop.current_run is None
    ack.setCurrentIndex(ack.findData("true"))
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run == service.run_ductile_checks_json(
        source.read_text(encoding="utf-8")
    )
    previous = desktop.form.values()
    invalid = tmp_path / "duplicate.json"
    invalid.write_text('{"operation":"DUCTILE_JOINT","operation":"DUCTILE_BEAM"}', encoding="utf-8")
    assert not desktop.import_input_from(invalid)
    assert desktop.form.values() == previous
    assert desktop.error_dialog.error["type"] == "InputOutOfRange"


def test_ductile_remaining_region_is_nullable_but_never_inferred_from_a_blank(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "ductile_beam", "SAMPLE_ductile_beam")
    desktop.form.fields["links.provided_close_length_a_mm"].setText("3000")
    desktop.form.fields["links.provided_close_length_b_mm"].setText("3000")
    presence = desktop.form.fields["links.remaining_spacing_mm?presence"]
    assert presence.currentData() == "value"  # No automatic null after a geometry edit.
    presence.setCurrentIndex(presence.findData("null"))
    unused = desktop.form.fields["links.remaining_spacing_mm"]
    assert not unused.isVisible() and unused.text() == "100.0"
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run.result.inputs.links.remaining_spacing_mm is None
    assert not any("remaining" in c.name for c in desktop.current_run.result.checks)
    presence.setCurrentIndex(presence.findData(""))
    assert desktop.current_run is None
    run_through_widgets(desktop, qtbot)
    assert desktop.error_dialog.error["type"] == "InputOutOfRange"


def test_ductile_nullable_choice_text_fits_minimum_logical_window(desktop, qtbot, qapp):
    from PySide6.QtWidgets import QStyle, QStyleOptionComboBox

    load_sample_through_widgets(desktop, qtbot, "ductile_beam", "SAMPLE_ductile_beam")
    desktop.resize(1100, 700)
    qapp.processEvents()
    desktop.form.show_field("links.remaining_spacing_mm?presence")
    control = desktop.form.fields["links.remaining_spacing_mm?presence"]
    desktop.form_scroll.ensureWidgetVisible(control)
    qapp.processEvents()
    option = QStyleOptionComboBox()
    control.initStyleOption(option)
    available = control.style().subControlRect(
        QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, control
    )
    assert available.width() >= control.fontMetrics().horizontalAdvance(control.currentText())


def test_dark_horizontal_scrollbar_does_not_keep_a_light_native_track(desktop, qapp):
    from PySide6.QtGui import QColor

    from struct_ai.gui.theme.tokens import PALETTES

    desktop.apply_theme("dark")
    scrollbar = QScrollBar(Qt.Orientation.Horizontal, desktop)
    scrollbar.setRange(0, 100)
    scrollbar.setPageStep(10)
    scrollbar.setValue(50)
    scrollbar.resize(300, 12)
    scrollbar.show()
    qapp.processEvents()
    image = scrollbar.grab().toImage()
    # Far from the central handle: require the actual painted theme track, not just a QSS string.
    assert image.pixelColor(40, image.height() // 2) == QColor(PALETTES["dark"].background)


@pytest.mark.parametrize("tool", ["ductile_beam", "ductile_column", "ductile_joint"])
def test_all_ductile_selected_choices_fit_minimum_width(desktop, qtbot, qapp, tool):
    from PySide6.QtWidgets import QStyle, QStyleOptionComboBox

    load_sample_through_widgets(desktop, qtbot, tool, "SAMPLE_" + tool)
    desktop.resize(1100, 700)
    desktop.form.all_inputs.setChecked(True)
    qapp.processEvents()
    for control in (*desktop.form.fields.values(), desktop.tool_combo):
        if not isinstance(control, QComboBox) or not control.isVisible():
            continue
        option = QStyleOptionComboBox()
        control.initStyleOption(option)
        available = control.style().subControlRect(
            QStyle.ComplexControl.CC_ComboBox,
            option,
            QStyle.SubControl.SC_ComboBoxEditField,
            control,
        )
        assert available.width() >= control.fontMetrics().horizontalAdvance(
            control.currentText()
        ), (control.accessibleName(), control.currentText(), available.width())


def test_beam_confinement_actual_fields_failure_table_and_missing_h_are_visible(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "ductile_beam", "SAMPLE_ductile_beam")
    for path, field in desktop.form.fields.items():
        if path.startswith("confinement."):
            assert field.accessibleName()
    desktop.form.fields["confinement.effective_link_dimension_mm"].setText("300")
    run_through_widgets(desktop, qtbot)
    run = desktop.current_run
    failed = [c for c in run.result.checks if not c.ok]
    assert len(failed) == 4 and all("confinement area" in c.name for c in failed)
    assert all(c.ok for c in run.result.checks if "link-only shear" in c.name)
    assert desktop.state_chip.text() == "REVISE SECTION"
    assert desktop.notice.text() == "UNVERIFIED CODE CONSTANTS USED: 44"
    desktop.show_page("Checks")
    desktop.failed_only.setChecked(True)
    model = desktop.all_checks_table.model()
    assert model.rowCount() == 4
    assert all("confinement area" in model.data(model.index(i, 0)) for i in range(4))
    for theme in ("dark", "light"):
        desktop.apply_theme(theme)
        assert not desktop.grab().isNull()
        assert desktop.current_run == run and desktop.draft_notice.isVisible()
    desktop.show_inputs()
    field = desktop.form.fields["confinement.request_effective_link_h_derivation"]
    field.setCurrentIndex(field.findData("true"))
    assert desktop.current_run is None and not desktop.export_buttons["result"].isEnabled()
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run is None and desktop.error_dialog.isVisible()
    assert desktop.error_dialog.error["type"] == "MissingCodeValue"
    assert "TODO_VERIFY" in desktop.error_dialog.error["clause"]


def test_legacy_beam_reopens_with_blank_new_inputs_not_a_fabricated_confinement_pass(
    desktop, qtbot, tmp_path
):
    from pathlib import Path

    source = Path(__file__).resolve().parents[1] / "fixtures/ductile-v1/beam.section.json"
    before = source.read_bytes()
    assert desktop.open_workspace_from(source)
    assert "Legacy beam" in desktop.status_line.text()
    assert "fields are blank" in desktop.status_line.text()
    assert desktop.current_run is None and desktop.historical_run is not None
    assert desktop.checks_model.rowCount() == 0
    for path, value in desktop.form.values().items():
        if path.startswith("confinement."):
            assert value == ""
    # Saving the upgraded view retains the old result, not a result claiming new checks.
    old_hash = desktop.historical_run.result_hash
    target = tmp_path / "upgraded.section.json"
    assert desktop.save_workspace_to(target)
    saved, _ = service.load_section_workspace(target)
    assert saved.workspace.schema_revision == "section-workspace-v3"
    assert saved.workspace.last_run["result_hash"] == old_hash
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run is None and desktop.error_dialog.error["type"] == "InputOutOfRange"
    desktop.error_dialog.close()
    # Fill all new controls explicitly from the opt-in synthetic fixture; no geometry inferred.
    explicit = service.load_section_sample("ductile_beam", "SAMPLE_ductile_beam")
    for path, value in explicit.items():
        if not path.startswith("confinement."):
            continue
        field = desktop.form.fields[path]
        if isinstance(field, QComboBox):
            field.setCurrentIndex(field.findData(value))
        else:
            field.setText(value)
    run_through_widgets(desktop, qtbot)
    assert (
        desktop.current_run.result.analysis_revision
        == "ductile-beam-confinement-amendments-1-2-draft-v2"
    )
    assert desktop.current_run.result_hash != old_hash
    assert source.read_bytes() == before


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_square_footing_real_worker_summary_guided_navigation_history_and_stale_clear(
    desktop, qtbot, qapp, tmp_path, theme
):
    desktop.tool_combo.setCurrentIndex(desktop.tool_combo.findData("square_footing"))
    assert desktop._active_tool == "square_footing"
    assert set(desktop.form.values().values()) == {""}
    assert desktop.form.step_selector.count() == 4
    assert len(desktop.page_widgets) == len(PAGES) == 8
    load_sample_through_widgets(desktop, qtbot, "square_footing", "SAMPLE_square_footing")
    desktop.apply_theme(theme, persist=False)
    run_through_widgets(desktop, qtbot)
    run = desktop.current_run
    assert run == service.run_section_form("square_footing", desktop.form.values())
    assert run.result.status == "DRAFT_FOOTING_SUBCHECKS_PASS"
    assert desktop.result_summary.isVisible()
    assert desktop.result_tabs.currentIndex() == 0
    assert run.result.summary in desktop.result_summary.toPlainText()
    assert "17 bars" in desktop.result_summary.toPlainText()
    assert "settlement" in desktop.result_summary.toPlainText()
    assert desktop.quantities_model.rowCount() == len(run.result.quantities)
    assert desktop.checks_model.rowCount() == len(run.result.checks)
    assert run.result.code_usage.warning == desktop.notice.text()
    assert desktop.draft_notice.isVisible()
    saved = tmp_path / "pad.section.json"
    assert desktop.save_workspace_to(saved)
    assert not desktop.dirty
    before_revision, before = desktop._revision, desktop.form.values()
    desktop.form.all_inputs.setChecked(False)
    assert desktop.form.step_selector.isVisible()
    for i in range(4):
        desktop.form.step_selector.setCurrentIndex(i)
        qapp.processEvents()
        assert desktop.current_run == run
    qtbot.mouseClick(desktop.form.all_inputs, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(desktop.form.all_inputs, Qt.MouseButton.LeftButton)
    assert not desktop.dirty and desktop._revision == before_revision
    assert desktop.form.values() == before
    assert desktop.export_to(tmp_path / "pad.md", "report")
    assert (tmp_path / "pad.md").read_text(encoding="utf-8") == service.footing_report(run)
    assert desktop.open_workspace_from(saved)
    assert desktop.current_run is None and desktop.historical_run == run
    assert "No current result" in desktop.result_summary.toPlainText()
    assert not desktop.export_buttons["report"].isEnabled()
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run == run
    desktop.form.show_field("soil.allowable_bearing_pressure_kpa")
    desktop.form.fields["soil.allowable_bearing_pressure_kpa"].setText("240")
    assert desktop.current_run is None and desktop.historical_run is None
    assert "17 bars" not in desktop.result_summary.toPlainText()
    assert not desktop.export_buttons["report"].isEnabled()


@pytest.mark.parametrize(
    "path,value,name",
    [
        ("provision.available_square_width_mm", "2500", "Available square footprint"),
        ("column.factored_compression_kn", "5000", "Punching shear"),
    ],
)
def test_failed_footing_has_visible_failed_checks_and_no_successful_layout(
    desktop, qtbot, path, value, name
):
    load_sample_through_widgets(desktop, qtbot, "square_footing", "SAMPLE_square_footing")
    desktop.form.show_field(path)
    assert desktop.form.fields[path].isVisible()
    desktop.form.fields[path].setText(value)
    run_through_widgets(desktop, qtbot)
    r = desktop.current_run.result
    assert r.status == "REVISE_SECTION" and r.layout is None
    assert not next(c for c in r.checks if c.name == name).ok
    assert "REVISE" in desktop.result_summary.toPlainText()
    assert "17 bars" not in desktop.result_summary.toPlainText()
    assert desktop.result_tabs.currentIndex() == 0
    assert desktop.checks_model.checks == r.checks
    desktop.show_page("Checks")
    assert desktop.all_checks_table.model().rowCount() == len(r.checks)


def test_footing_missing_soil_capacity_opens_its_group_and_focuses_real_field(desktop, qtbot, qapp):
    load_sample_through_widgets(desktop, qtbot, "square_footing", "SAMPLE_square_footing")
    desktop.form.all_inputs.setChecked(False)
    field = desktop.form.fields["soil.allowable_bearing_pressure_kpa"]
    field.setText("")
    desktop.form.step_selector.setCurrentIndex(0)
    assert not field.isVisible()
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run is None and desktop.error_dialog.isVisible()
    assert "Soil" in desktop.form.step_selector.currentText()
    assert field.property("invalid")
    desktop.error_dialog.close()
    desktop.activateWindow()
    qtbot.waitUntil(lambda: qapp.focusWidget() is field, timeout=1_000)
    assert field.isVisible() and field.text() == ""


def test_explicit_pad_copy_starts_blank_and_never_applies_acknowledgements_or_runs(
    desktop, qtbot, qapp
):
    from PySide6.QtWidgets import QApplication

    load_sample_through_widgets(desktop, qtbot, "square_footing", "SAMPLE_square_footing")
    run_through_widgets(desktop, qtbot)
    pad_run = desktop.current_run
    assert pad_run.result.layout is not None
    desktop.dirty = False  # Equivalent to an explicitly saved source workspace before switching.
    desktop.tool_combo.setCurrentIndex(desktop.tool_combo.findData("footing_transfer"))
    assert desktop._active_tool == "footing_transfer"
    assert desktop.copy_pad_button.isVisible() and desktop.copy_pad_button.isEnabled()
    assert set(desktop.form.values().values()) == {""}
    desktop.form.fields["calculation_label"].setText("will be replaced")
    before = desktop.form.values()

    def choose(button):
        dialog = QApplication.activeModalWidget()
        assert isinstance(dialog, QMessageBox)
        assert "candidate" in dialog.text() and "NOT proof of as-built" in dialog.text()
        dialog.button(button).click()

    QTimer.singleShot(0, lambda: choose(QMessageBox.StandardButton.Cancel))
    qtbot.mouseClick(desktop.copy_pad_button, Qt.MouseButton.LeftButton)
    assert desktop.form.values() == before
    QTimer.singleShot(0, lambda: choose(QMessageBox.StandardButton.Yes))
    qtbot.mouseClick(desktop.copy_pad_button, Qt.MouseButton.LeftButton)
    assert desktop.form.values() == service.transfer_draft_from_footing(pad_run)
    assert desktop.current_run is None and desktop.worker is not None and not desktop.worker.running
    assert not desktop.form.values()["acknowledge_unverified"]
    assert not desktop.form.values()["straight_continuous_axial_scope_confirmed"]
    assert "nothing was run" in desktop.status_line.text()
    assert desktop.state_chip.text() == "NEEDS RUN"
    assert "No current result" in desktop.result_summary.toPlainText()


def test_transfer_summary_and_last_pad_candidate_clear_on_edits(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "square_footing", "SAMPLE_square_footing")
    run_through_widgets(desktop, qtbot)
    assert desktop._last_pad_run is not None
    desktop.form.fields["column.factored_compression_kn"].setText("2200")
    assert desktop._last_pad_run is None and desktop.current_run is None
    desktop.dirty = False
    desktop.tool_combo.setCurrentIndex(desktop.tool_combo.findData("footing_transfer"))
    assert not desktop.copy_pad_button.isEnabled()
    load_sample_through_widgets(desktop, qtbot, "footing_transfer", "SAMPLE_footing_transfer")
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run.result.summary in desktop.result_summary.toPlainText()
    assert desktop.quantities_model.rowCount() == len(desktop.current_run.result.quantities)
    desktop.form.fields["bars.straight_embedment_mm"].setText("400")
    assert desktop.current_run is None
    assert desktop.quantities_model.rowCount() == 0
    assert "No current result" in desktop.result_summary.toPlainText()
    assert "pass" not in desktop.result_summary.toPlainText().lower()


def test_old_shear_workspace_shows_blank_scope_and_needs_explicit_rerun(desktop, qtbot):
    legacy = Path(__file__).resolve().parents[1] / "fixtures/shear-v1/beam.section.json"
    assert desktop.open_workspace_from(legacy)
    assert "Legacy shear" in desktop.status_line.text()
    assert desktop.historical_run.result.analysis_revision == "beam-checks-draft-v1"
    assert desktop.current_run is None
    assert desktop.form.values()["member_role"] == desktop.form.values()["action_scope"] == ""
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run is None
    assert desktop.error_dialog.error["type"] == "InputOutOfRange"
    desktop.error_dialog.close()
    for name, value in (("member_role", "FRAME_BEAM"), ("action_scope", "NON_SEISMIC_ONLY")):
        combo = desktop.form.fields[name]
        combo.setCurrentIndex(combo.findData(value))
    assert desktop.historical_run is None  # Changed inputs cannot retain stale results.
    run_through_widgets(desktop, qtbot)
    assert desktop.error_dialog is None or not desktop.error_dialog.isVisible()
    assert desktop.current_run.result.analysis_revision == "beam-shear-scope-draft-v2"
    assert "caller declarations" in desktop.report_box.toPlainText()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("narrow_pane", [False, True])
def test_shear_scope_choices_are_readable_at_minimum_window_width(
    desktop, qtbot, qapp, theme, narrow_pane
):
    from PySide6.QtWidgets import QStyle, QStyleOptionComboBox

    load_sample_through_widgets(desktop, qtbot, "shear_torsion", "SAMPLE_beam_shear")
    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    qapp.processEvents()
    if narrow_pane:
        desktop.splitter.setSizes([320, max(320, desktop.splitter.width() - 320)])
        qapp.processEvents()
    for path in ("member_role", "action_scope"):
        desktop.form.show_field(path)
        control = desktop.form.fields[path]
        desktop.form_scroll.ensureWidgetVisible(control)
        qapp.processEvents()
        assert control.isVisible()
        for index in range(control.count()):
            control.setCurrentIndex(index)
            qapp.processEvents()
            if control.currentData() in ("FRAME_BEAM", "NON_SEISMIC_ONLY"):
                assert "caller-declared" in control.currentText()
            elif control.currentData():
                assert "BLOCKED" in control.currentText()
            option = QStyleOptionComboBox()
            control.initStyleOption(option)
            available = control.style().subControlRect(
                QStyle.ComplexControl.CC_ComboBox,
                option,
                QStyle.SubControl.SC_ComboBoxEditField,
                control,
            )
            assert available.width() >= control.fontMetrics().horizontalAdvance(
                control.currentText()
            ), (path, control.currentText(), available.width())


def test_unsupported_shear_wall_coupling_beam_is_a_visible_real_refusal(desktop, qtbot):
    load_sample_through_widgets(desktop, qtbot, "shear_torsion", "SAMPLE_beam_shear")
    combo = desktop.form.fields["member_role"]
    combo.setCurrentIndex(combo.findData("SHEAR_WALL_COUPLING_BEAM"))
    run_through_widgets(desktop, qtbot)
    assert desktop.current_run is None
    assert desktop.error_dialog.error["type"] == "ScopeRefusal"
    assert desktop.checks_model.rowCount() == 0
    assert not desktop.export_buttons["result"].isEnabled()


def test_legacy_shear_input_import_does_not_supply_scope_or_acknowledgements(desktop, tmp_path):
    legacy = Path(__file__).resolve().parents[1] / "fixtures/shear-v1/beam.section.json"
    payload = json.loads(legacy.read_text(encoding="utf-8"))
    input_path = tmp_path / "old-input.json"
    input_path.write_text(
        json.dumps(payload["workspace"]["last_run"]["result"]["inputs"]), encoding="utf-8"
    )
    desktop.tool_combo.setCurrentIndex(desktop.tool_combo.findData("shear_torsion"))
    assert desktop.import_input_from(input_path)
    assert "Legacy shear input" in desktop.status_line.text()
    fields = desktop.form.values()
    assert fields["member_role"] == fields["action_scope"] == ""
    assert all(
        value == "false" for key, value in fields.items() if key.endswith("acknowledge_unverified")
    )
    assert desktop.current_run is None
