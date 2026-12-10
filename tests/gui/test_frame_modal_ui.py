"""Native modal experiment: explicit inputs, isolated execution and refusal lifecycle."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QLabel

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service as service
from tests.modal_fixture import modal_input


@pytest.fixture
def desktop(qapp, qtbot, tmp_path):
    configure_application(qapp)
    settings = QSettings(str(tmp_path / "modal-prefs.ini"), QSettings.Format.IniFormat)
    settings.setValue(
        "review/desktop_acknowledgement",
        "desktop-sections-v1:" + service.list_code_constants().data_digest,
    )
    window = DesignerWindow(settings=settings, theme="light")

    def cleanup(widget):
        if widget.grid_frame.running:
            widget.grid_frame.cancel()
            qtbot.waitUntil(lambda: not widget.grid_frame.running, timeout=20000)
        widget.grid_frame._dirty = False
        widget.seismic_arithmetic._dirty = False
        widget.surface_loads._dirty = False
        widget.dirty = False

    qtbot.addWidget(window, before_close_func=cleanup)
    window.show()
    window.show_page("Analysis")
    qapp.processEvents()
    return window


def _setup(window, storeys=2):
    data = modal_input(storeys)
    panel = window.grid_frame
    for key, value in data["grid"].items():
        if key != "scope_confirmed":
            panel.fields[key].setText(str(value))
    panel.modal_enabled.setChecked(True)
    for key, control in panel.modal_fields.items():
        control.setText(", ".join(str(floor[key]) for floor in data["modal_floors"]))
    panel.scope.setChecked(True)
    return panel, data


def _run(panel, qtbot):
    panel.run_button.click()
    assert panel.running
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.last_error is None
    assert panel.current_run is not None
    return panel.current_run


def test_native_modal_run_save_open_repeat_and_stale_invalidation(desktop, qtbot, tmp_path):
    panel, data = _setup(desktop)
    assert not panel.case_b_enabled.isEnabled()
    assert not panel.lateral_enabled.isEnabled()
    assert not panel.rigid_enabled.isEnabled()
    run = _run(panel, qtbot)
    assert run.result.inputs == service.validate_modal_frame_input(data)
    assert len(run.result.modes) == 6
    assert "NOT SEISMIC CODE ANALYSIS" in panel.report_box.toPlainText()
    assert "NOT a response spectrum" in panel.status.text()
    path = tmp_path / "modes.frame.json"
    assert panel.save_to(path)
    assert panel.report_to(tmp_path / "modes.txt")
    panel.modal_fields["centre_x_m"].setText("2.1, 2.3")
    assert panel.current_run is None and not panel.scope.isChecked()
    assert panel.open_from(path, confirmed=True)
    assert panel.modal_enabled.isChecked() and panel.current_run is None
    assert not panel.scope.isChecked()
    assert panel.modal_values() == service.grid_frame_modal_fields_for_open(run.result.inputs)
    panel.scope.setChecked(True)
    assert _run(panel, qtbot) == run
    panel.modal_enabled.setChecked(False)
    assert panel.current_run is None and not panel.scope.isChecked()
    assert panel.case_b_enabled.isEnabled()


def test_modal_cancellation_and_inflight_edit_publish_no_result(desktop, qtbot):
    panel, _ = _setup(desktop, storeys=4)
    panel.run_button.click()
    assert panel.running
    panel.cancel_button.click()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None and "cancel" in panel.status.text().lower()
    panel.run_button.click()
    assert panel.running
    panel.modal_fields["centre_x_m"].setText("2, 2, 2, 2")
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None
    assert panel.last_error is not None and "changed" in panel.last_error[0]["message"].lower()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_out_of_band_edit_refuses_stale_save(desktop, qtbot, tmp_path):
    panel, _ = _setup(desktop)
    _run(panel, qtbot)
    field = panel.modal_fields["polar_mass_kn_m_s2"]
    field.blockSignals(True)
    field.setText("600, 800")
    field.blockSignals(False)
    assert not panel.save_to(tmp_path / "stale.frame.json")
    assert panel.current_run is None
    assert not (tmp_path / "stale.frame.json").exists()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_modal_controls_fit_minimum_window(desktop, qapp, theme):
    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    panel = desktop.grid_frame
    panel.modal_enabled.setChecked(True)
    desktop.page_widgets["Analysis"].ensureWidgetVisible(panel.modal_group, 0, 40)
    qapp.processEvents()
    assert panel.modal_group.isVisible()
    guidance = next(
        child
        for child in panel.modal_group.findChildren(QLabel)
        if child.text().startswith("Enter one value per floor")
    )
    assert guidance.wordWrap() and guidance.height() >= guidance.heightForWidth(guidance.width())
    for control in panel.modal_fields.values():
        caption = panel.modal_group.layout().labelForField(control)
        assert caption is not None and caption.isVisible() and control.isVisible()
        assert caption.width() >= caption.fontMetrics().horizontalAdvance(caption.text())
        assert control.width() >= control.fontMetrics().horizontalAdvance("-9999.123456789") + 20
