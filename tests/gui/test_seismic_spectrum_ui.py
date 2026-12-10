"""Real spectrum controls: confirmation, separation, stale data and safe file flows."""

from __future__ import annotations

import json

import pytest
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QLabel, QMessageBox

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service as service


@pytest.fixture
def desktop(qapp, qtbot, tmp_path):
    configure_application(qapp)
    settings = QSettings(str(tmp_path / "spectrum-prefs.ini"), QSettings.Format.IniFormat)
    settings.setValue(
        "review/desktop_acknowledgement",
        "desktop-sections-v1:" + service.list_code_constants().data_digest,
    )
    window = DesignerWindow(settings=settings, theme="light")

    def cleanup(widget):
        widget.seismic_spectrum._dirty = False
        widget.seismic_arithmetic._dirty = False
        widget.seismic_weight._dirty = False
        widget.surface_loads._dirty = False
        widget.grid_frame._dirty = False
        widget.multi_frame._dirty = False
        widget.dirty = False

    qtbot.addWidget(window, before_close_func=cleanup)
    window.show()
    window.show_page("Loads & seismic")
    qapp.processEvents()
    return window


def populate(panel):
    for key, value in {
        "source_reference": "Synthetic spectrum fixture; not a project",
        "importance_factor_i": "1.2",
        "response_factor_r": "5",
        "period_x_s": "0.05",
        "period_y_s": "1",
    }.items():
        panel.fields[key].setText(value)
    for key, value in {"method": "RESPONSE_SPECTRUM", "soil": "II", "zone": "V"}.items():
        panel.selectors[key].setCurrentIndex(panel.selectors[key].findData(value))


def close_error(panel):
    assert panel.last_error is not None and panel.error_dialog is not None
    panel.error_dialog.close()


def test_confirmation_hand_result_and_no_automatic_transfer(desktop):
    panel = desktop.seismic_spectrum
    assert not any(panel.values().values()) and not panel.scope.isChecked()
    assert panel.current_run is None and not panel.save_button.isEnabled()
    before = desktop.grid_frame.values(), desktop.seismic_arithmetic.values()
    populate(panel)
    panel.set_acknowledged(False)
    panel.start()
    assert not panel.run_button.isEnabled() and panel.current_run is None
    panel.set_acknowledged(True)
    panel.start()  # Even with the global review, the spectrum scope is required.
    assert panel.current_run is None and not panel.report_box.toPlainText()
    close_error(panel)
    panel.scope.setChecked(True)
    panel.run_button.click()
    run = panel.current_run
    assert run is not None and panel.last_error is None
    assert run.result.x.sa_over_g == pytest.approx(1.75)
    assert run.result.y.sa_over_g == pytest.approx(1.36)
    assert run.result.x.raw_horizontal_coefficient == pytest.approx(0.0756)
    assert run.result.y.raw_horizontal_coefficient == pytest.approx(0.058752)
    assert "UNVERIFIED CODE CONSTANTS" in panel.report_box.toPlainText()
    assert "NO minimum base shear" in panel.report_box.toPlainText()
    assert json.loads(panel.json_box.toPlainText())["result_hash"] == run.result_hash
    assert (desktop.grid_frame.values(), desktop.seismic_arithmetic.values()) == before
    assert desktop.grid_frame.current_run is None and desktop.seismic_arithmetic.current_run is None


def test_save_reopen_invalidation_and_failed_open_preserves_state(desktop, tmp_path):
    panel = desktop.seismic_spectrum
    populate(panel)
    panel.scope.setChecked(True)
    panel.start()
    original = panel.current_run
    path, report = tmp_path / "spectrum.spectrum.json", tmp_path / "spectrum.txt"
    assert panel.save_to(path) and panel.report_to(report)
    saved = path.read_bytes()
    assert not panel.dirty and report.read_text(encoding="utf-8") == panel.report_box.toPlainText()
    assert not panel.save_to(path) and path.read_bytes() == saved
    assert panel.current_run == original
    close_error(panel)
    bad = tmp_path / "bad.spectrum.json"
    bad.write_text('{"result": 1}', encoding="utf-8")
    before = panel.values(), panel.current_run, panel.dirty, panel.scope.isChecked()
    assert not panel.open_from(bad, confirmed=True)
    assert (panel.values(), panel.current_run, panel.dirty, panel.scope.isChecked()) == before
    close_error(panel)
    panel.fields["period_x_s"].setText("0.2")
    assert panel.current_run is None and not panel.scope.isChecked()
    assert not panel.save_button.isEnabled() and not panel.report_box.toPlainText()
    assert panel.open_from(path, confirmed=True)
    assert panel.fields["period_x_s"].text() == "0.05"
    assert panel.current_run is None and not panel.scope.isChecked() and not panel.dirty
    panel.scope.setChecked(True)
    panel.start()
    assert panel.current_run == original
    panel.selectors["zone"].setCurrentIndex(panel.selectors["zone"].findData("IV"))
    assert panel.current_run is None and not panel.scope.isChecked()


@pytest.mark.parametrize("operation", ["save_to", "report_to"])
def test_signal_suppressed_edit_cannot_export_stale_result(desktop, tmp_path, operation):
    panel = desktop.seismic_spectrum
    populate(panel)
    panel.scope.setChecked(True)
    panel.start()
    control = panel.fields["period_x_s"]
    control.blockSignals(True)
    try:
        control.setText("0.2")
    finally:
        control.blockSignals(False)
    assert panel.current_run is not None
    target = tmp_path / "stale"
    assert not getattr(panel, operation)(target) and not target.exists()
    assert panel.current_run is None and not panel.report_box.toPlainText()
    close_error(panel)


def test_breakpoint_refusal_and_busy_coordination(desktop, tmp_path):
    panel = desktop.seismic_spectrum
    populate(panel)
    panel.fields["period_x_s"].setText("0.1")
    panel.scope.setChecked(True)
    panel.start()
    assert panel.current_run is None and "boundary" in panel.last_error[0]["message"]
    close_error(panel)
    panel.fields["period_x_s"].setText("0.05")
    assert not panel.scope.isChecked()
    panel.scope.setChecked(True)
    panel.start()
    run, before = panel.current_run, panel.values()
    desktop._set_busy(True)
    assert not panel.run_button.isEnabled() and not panel.save_button.isEnabled()
    assert not panel.open_button.isEnabled() and not panel.new_button.isEnabled()
    panel.start()
    assert not panel.save_to(tmp_path / "blocked")
    assert not panel.open_from(tmp_path / "missing", confirmed=True)
    assert panel.current_run == run and panel.values() == before
    desktop._set_busy(False)
    assert panel.run_button.isEnabled() and panel.save_button.isEnabled()


def test_new_and_window_close_require_discard_confirmation(desktop, qapp):
    panel = desktop.seismic_spectrum
    populate(panel)
    before = panel.values()

    def answer(button):
        dialog = qapp.activeModalWidget()
        assert isinstance(dialog, QMessageBox)
        dialog.button(button).click()

    QTimer.singleShot(20, lambda: answer(QMessageBox.StandardButton.Cancel))
    panel.new_button.click()
    assert panel.values() == before and panel.dirty
    QTimer.singleShot(20, lambda: answer(QMessageBox.StandardButton.Cancel))
    assert not desktop.close() and desktop.isVisible() and panel.values() == before
    QTimer.singleShot(20, lambda: answer(QMessageBox.StandardButton.Discard))
    panel.new_button.click()
    assert not any(panel.values().values()) and not panel.scope.isChecked() and not panel.dirty


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("dock_visible", [False, True])
def test_spectrum_controls_fit_minimum_window(desktop, qapp, theme, dock_visible):
    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    desktop.assistant_dock.setVisible(dock_visible)
    panel = desktop.seismic_spectrum
    page = desktop.page_widgets["Loads & seismic"]
    page.ensureWidgetVisible(panel, 0, 30)
    qapp.processEvents()
    assert panel.isVisible() and page.horizontalScrollBar().maximum() == 0
    for control in (
        panel.run_button,
        panel.new_button,
        panel.open_button,
        panel.save_button,
        panel.report_button,
    ):
        assert control.width() >= control.minimumSizeHint().width()
    for control in (*panel.fields.values(), *panel.selectors.values()):
        caption = panel.form.labelForField(control)
        assert caption is not None and control.isVisible()
        assert caption.width() >= caption.fontMetrics().horizontalAdvance(caption.text())
    guidance = next(
        item
        for item in panel.findChildren(QLabel)
        if item.text().startswith("Select the independently")
    )
    assert guidance.wordWrap() and guidance.height() >= guidance.heightForWidth(guidance.width())
