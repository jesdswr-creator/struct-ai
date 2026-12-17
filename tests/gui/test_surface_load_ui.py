"""Real native form, explicit scope, independent frame state and file lifecycle."""

from __future__ import annotations

import json

import pytest
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QLabel, QMessageBox, QWidget

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service as service


@pytest.fixture
def desktop(qapp, qtbot, tmp_path):
    configure_application(qapp)
    settings = QSettings(str(tmp_path / "surface-prefs.ini"), QSettings.Format.IniFormat)
    widget = DesignerWindow(settings=settings, theme="light")

    def cleanup(window):
        window.surface_loads._dirty = False
        window.grid_frame._dirty = False
        window.dirty = False

    qtbot.addWidget(widget, before_close_func=cleanup)
    widget.show()
    widget.show_page("Loads & seismic")
    qapp.processEvents()
    yield widget


def populate(panel):
    for key, value in {
        "x_bays": "2",
        "y_bays": "2",
        "storeys": "2",
        "bay_x_m": "4",
        "bay_y_m": "5",
        "dead_kn_m2": "6, 4",
        "imposed_kn_m2": "2, 1",
    }.items():
        panel.fields[key].setText(value)
    panel.direction.setCurrentIndex(panel.direction.findData("X"))
    panel.scope.setChecked(True)


def close_error(panel):
    assert panel.last_error is not None
    assert panel.error_dialog is not None
    panel.error_dialog.close()


def test_native_surface_form_hand_result_save_reopen_and_frame_separation(desktop, tmp_path):
    panel = desktop.surface_loads
    frame_before = desktop.grid_frame.values()
    assert all(value == "" for value in panel.values().values())
    assert not panel.scope.isChecked() and panel.current_run is None
    assert not panel.save_button.isEnabled() and not panel.report_button.isEnabled()
    populate(panel)
    panel.run_button.click()
    assert panel.last_error is None and panel.current_run is not None
    first = panel.current_run
    lower, roof = first.result.levels
    assert [beam.dead_kn_m for beam in lower.beams] == [12, 24, 12, 12, 24, 12]
    assert [beam.imposed_kn_m for beam in lower.beams] == [4, 8, 4, 4, 8, 4]
    assert lower.dead_total_kn == 480 and roof.dead_total_kn == 320
    assert lower.dead_first_moment_x_kn_m == 1920 and lower.dead_first_moment_y_kn_m == 2400
    assert not first.result.frame_loads_applied and not first.result.seismic_weight_calculated
    text = panel.report_box.toPlainText()
    assert "NOT A BUILDING DESIGN" in text and "NOT APPLIED TO FRAME" in text
    assert "beam sum / uniform surface resultant" in text
    assert "Force: 480 / 480 kN" in text and "residual" in text
    assert json.loads(panel.json_box.toPlainText())["result_hash"] == first.result_hash
    assert desktop.grid_frame.values() == frame_before and desktop.grid_frame.current_run is None
    result, report = tmp_path / "loads.surface.json", tmp_path / "loads.txt"
    assert panel.save_to(result) and panel.report_to(report) and not panel.dirty
    assert report.read_text(encoding="utf-8") == service.surface_load_report(first)
    before = result.read_bytes()
    assert not panel.save_to(result) and result.read_bytes() == before
    assert panel.current_run == first and panel.save_button.isEnabled()
    close_error(panel)
    panel.fields["dead_kn_m2"].setText("7, 4")
    assert panel.current_run is None and not panel.scope.isChecked()
    assert not panel.save_button.isEnabled() and not panel.report_button.isEnabled()
    assert not panel.save_to(tmp_path / "stale.json")
    assert not (tmp_path / "stale.json").exists()
    assert panel.open_from(result, confirmed=True)
    assert panel.fields["dead_kn_m2"].text() == "6.0, 4.0"
    assert panel.direction.currentData() == "X"
    assert not panel.scope.isChecked() and panel.current_run is None and not panel.dirty
    panel.run_button.click()  # Explicitly unconfirmed after open.
    assert panel.current_run is None
    close_error(panel)
    panel.scope.setChecked(True)
    panel.run_button.click()
    assert panel.current_run == first
    assert desktop.grid_frame.values() == frame_before and desktop.grid_frame.current_run is None
    with pytest.raises(NotImplementedError):
        service.design_building(first)


def test_grid_copy_requires_complete_source_and_never_moves_loads(desktop, qapp):
    panel, frame = desktop.surface_loads, desktop.grid_frame
    assert not panel.copy_grid() and not any(panel.values().values())
    for key, value in {
        "x_bays": "2",
        "y_bays": "2",
        "storeys": "2",
        "bay_x_m": "4",
        "bay_y_m": "5",
    }.items():
        frame.fields[key].setText(value)
    frame.fields["x_beam_down_kn_m"].setText("888")
    frame_before = frame.values()
    panel.fields["dead_kn_m2"].setText("6, 4")
    panel.fields["imposed_kn_m2"].setText("2, 1")
    panel.direction.setCurrentIndex(panel.direction.findData("X"))
    panel.copy_button.click()
    assert all(
        panel.fields[key].text() == frame_before[key]
        for key in ("x_bays", "y_bays", "storeys", "bay_x_m", "bay_y_m")
    )
    assert panel.fields["dead_kn_m2"].text() == "6, 4"
    assert panel.fields["imposed_kn_m2"].text() == "2, 1"
    assert panel.direction.currentData() == "X" and frame.values() == frame_before
    panel.scope.setChecked(True)
    panel.run_button.click()
    assert panel.current_run is not None
    frame.fields["bay_x_m"].setText("6")

    def cancel_copy():
        dialog = qapp.activeModalWidget()
        assert isinstance(dialog, QMessageBox)
        dialog.button(QMessageBox.StandardButton.Cancel).click()

    QTimer.singleShot(20, cancel_copy)
    panel.copy_button.click()
    assert panel.fields["bay_x_m"].text() == "4" and panel.current_run is not None
    assert panel.copy_grid(confirmed=True)
    assert panel.fields["bay_x_m"].text() == "6"
    assert panel.current_run is None and not panel.scope.isChecked()
    assert (
        panel.fields["dead_kn_m2"].text() == "6, 4"
        and frame.fields["x_beam_down_kn_m"].text() == "888"
    )


@pytest.mark.parametrize(
    "key,text",
    [
        ("dead_kn_m2", ""),
        ("dead_kn_m2", "6,"),
        ("imposed_kn_m2", "nan, 2"),
        ("storeys", "2.5"),
        ("bay_y_m", "999"),
    ],
)
def test_invalid_and_incomplete_inputs_never_publish_a_result(desktop, key, text, tmp_path):
    panel = desktop.surface_loads
    populate(panel)
    panel.fields[key].setText(text)
    panel.scope.setChecked(True)
    panel.run_button.click()
    assert panel.current_run is None and not panel.save_button.isEnabled()
    assert panel.last_error[0]["type"] == "InputOutOfRange"
    assert not panel.report_to(tmp_path / "no.txt") and not (tmp_path / "no.txt").exists()
    close_error(panel)


def test_selection_scope_and_acknowledgement_are_explicit(desktop):
    panel = desktop.surface_loads
    populate(panel)
    panel.direction.setCurrentIndex(0)
    assert not panel.scope.isChecked()
    panel.scope.setChecked(True)
    panel.run_button.click()
    assert panel.current_run is None and panel.last_error[0]["type"] == "InputOutOfRange"
    close_error(panel)
    panel.direction.setCurrentIndex(panel.direction.findData("Y"))
    assert not panel.scope.isChecked()
    panel.run_button.click()
    assert panel.current_run is None and panel.last_error[0]["type"] == "InputOutOfRange"
    close_error(panel)
    panel.scope.setChecked(True)
    panel.set_external_busy(True)
    assert not panel.run_button.isEnabled() and not panel.copy_button.isEnabled()
    panel.start()
    assert panel.current_run is None
    panel.set_external_busy(False)
    panel.run_button.click()
    assert panel.current_run is not None
    assert all(b.direction == "X" for b in panel.current_run.result.levels[0].beams)


@pytest.mark.parametrize("operation", ["save_to", "report_to"])
def test_stale_out_of_band_edit_is_detected_before_export(desktop, tmp_path, operation):
    panel = desktop.surface_loads
    populate(panel)
    panel.run_button.click()
    assert panel.current_run is not None
    control = panel.fields["dead_kn_m2"]
    control.blockSignals(True)
    try:
        control.setText("7, 4")
    finally:
        control.blockSignals(False)
    assert panel.current_run is not None  # Simulate a malicious or buggy signal-suppressed edit.
    assert not getattr(panel, operation)(tmp_path / "stale")
    assert panel.current_run is None and not (tmp_path / "stale").exists()
    close_error(panel)


def test_bad_open_preserves_current_inputs_and_result(desktop, tmp_path):
    panel = desktop.surface_loads
    populate(panel)
    panel.run_button.click()
    before = panel.values(), panel.current_run, panel.dirty
    bad = tmp_path / "bad.json"
    bad.write_text('{"result": 1}', encoding="utf-8")
    assert not panel.open_from(bad, confirmed=True)
    assert (panel.values(), panel.current_run, panel.dirty) == before
    close_error(panel)


def test_new_and_close_confirm_discard_without_losing_input(desktop, qapp):
    panel = desktop.surface_loads
    populate(panel)
    before = panel.values()

    def cancel():
        dialog = qapp.activeModalWidget()
        assert isinstance(dialog, QMessageBox)
        dialog.button(QMessageBox.StandardButton.Cancel).click()

    QTimer.singleShot(20, cancel)
    panel.new_button.click()
    assert panel.values() == before and panel.dirty
    QTimer.singleShot(20, cancel)
    assert not desktop.close()
    assert desktop.isVisible() and panel.values() == before

    def discard():
        dialog = qapp.activeModalWidget()
        assert isinstance(dialog, QMessageBox)
        dialog.button(QMessageBox.StandardButton.Discard).click()

    QTimer.singleShot(20, discard)
    panel.new_button.click()
    assert all(value == "" for value in panel.values().values())
    assert not panel.scope.isChecked() and not panel.dirty and panel.current_run is None


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("dock_visible", [False, True])
def test_surface_controls_and_explanations_fit_minimum_window(desktop, qapp, theme, dock_visible):
    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    if dock_visible:
        desktop.assistant_dock.show()
    else:
        desktop.assistant_dock.hide()
    panel = desktop.surface_loads
    desktop.page_widgets["Loads & seismic"].ensureWidgetVisible(panel.form, 0, 30)
    qapp.processEvents()
    assert panel.isVisible()
    loads_page = desktop.page_widgets["Loads & seismic"]
    scroll_content = loads_page.widget()
    load_parts = [
        (type(child).__name__, child.accessibleName(), child.minimumSizeHint().width())
        for child in desktop.load_combinations_widget.findChildren(QWidget)
        if child.parentWidget() is desktop.load_combinations_widget
    ]
    assert loads_page.horizontalScrollBar().maximum() == 0, (
        f"window={desktop.size()}, central={desktop.centralWidget().size()}, "
        f"stack={desktop.pages.size()}, "
        f"stack_min={desktop.pages.minimumSizeHint()}, loads={loads_page.size()}, "
        f"viewport={loads_page.viewport().size()}, content={scroll_content.size()}, "
        f"content_min={scroll_content.minimumSizeHint()}, "
        f"calculate_min={desktop.page_widgets['Calculate'].minimumSizeHint()}, "
        f"load_combination_min={desktop.load_combinations_widget.minimumSizeHint()}, "
        f"load_parts={load_parts}, "
        f"surface_load_min={panel.minimumSizeHint()}"
    )
    assert (
        panel.scope.width() >= panel.scope.fontMetrics().horizontalAdvance(panel.scope.text()) + 24
    )
    for control in (
        panel.run_button,
        panel.new_button,
        panel.open_button,
        panel.save_button,
        panel.report_button,
    ):
        assert control.width() >= control.minimumSizeHint().width()
    for control in panel.fields.values():
        caption = control.parentWidget().layout().labelForField(control)
        assert caption is not None and control.isVisible()
        assert caption.width() >= caption.fontMetrics().horizontalAdvance(caption.text())
        assert control.width() >= control.fontMetrics().horizontalAdvance("-9999.12345") + 20
    guidance = next(
        item for item in panel.findChildren(QLabel) if item.text().startswith("Uniform rectangular")
    )
    assert guidance.wordWrap() and guidance.height() >= guidance.heightForWidth(guidance.width())
    assert "simply supported" in guidance.text()
    pressure_help = next(
        item
        for item in panel.findChildren(QLabel)
        if item.text().startswith("One uniform pressure")
    )
    assert pressure_help.wordWrap()
    assert pressure_help.height() >= pressure_help.heightForWidth(pressure_help.width())
    assert "0 to 100" in pressure_help.text() and "software bound" in pressure_help.text()
