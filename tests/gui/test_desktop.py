import json

import pytest
from PySide6.QtCore import QSettings, Qt, QThread, QTimer
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QComboBox,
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
def unacknowledged_desktop(qapp, qtbot, tmp_path):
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


def acknowledge(window, qtbot):
    qtbot.waitUntil(lambda: window.acknowledgement_dialog is not None)
    assert not window.ack_continue.isEnabled()
    qtbot.mouseClick(window.ack_checkbox, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(window.ack_continue, Qt.MouseButton.LeftButton)
    assert window.acknowledged


@pytest.fixture
def desktop(unacknowledged_desktop, qtbot):
    acknowledge(unacknowledged_desktop, qtbot)
    return unacknowledged_desktop


def load_sample_through_widgets(window, qtbot, tool_id, sample_id):
    window.show_page("Beams")
    window.tool_combo.setCurrentIndex(window.tool_combo.findData(tool_id))
    qtbot.mouseClick(window.sample_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.sample_dialog.isVisible())
    window.sample_combo.setCurrentIndex(window.sample_combo.findData(sample_id))
    qtbot.mouseClick(window.sample_load_button, Qt.MouseButton.LeftButton)
    assert not window.sample_dialog.isVisible()
    assert window.current_run is None
    for path, field in window.form.fields.items():
        if path.endswith("acknowledge_unverified"):
            assert field.currentData() == "false"
            field.setCurrentIndex(field.findData("true"))


def run_through_widgets(window, qtbot):
    qtbot.mouseClick(window.run_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.worker is not None and not window.worker.running, timeout=20_000)
    assert window.run_button.isEnabled()


def test_first_run_is_explicit_and_no_sample_or_result_is_prefilled(unacknowledged_desktop, qtbot):
    window = unacknowledged_desktop
    assert not window.acknowledged
    assert not window.run_button.isEnabled()
    assert set(window.form.values().values()) == {""}
    assert window.current_run is None
    assert window.checks_model.rowCount() == 0
    assert window.quantities_model.rowCount() == 0
    assert "DRAFT: must be reviewed and sealed" in window.draft_notice.text()
    window.start_run()
    assert window.worker is None
    acknowledge(window, qtbot)
    assert window.run_button.isEnabled()
    window.settings.sync()
    assert window.settings.value("review/desktop_acknowledgement") == window._ack_revision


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
    desktop.show_page("Beams")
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
    for name in ("Model", "Loads & seismic", "Columns"):
        page = desktop.page_widgets[name]
        disabled = [
            control for control in page.findChildren(QAbstractButton) if not control.isEnabled()
        ]
        assert disabled and all(
            "unavailable" in control.text().lower()
            or "unavailable" in control.accessibleName().lower()
            for control in disabled
        )
    qtbot.mouseClick(desktop.theme_button, Qt.MouseButton.LeftButton)
    assert desktop.theme == "dark"
    assert desktop.settings.value("appearance/theme") == "dark"
    assert desktop.current_run is None
    with pytest.raises(NotImplementedError):
        service.design_building({})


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
