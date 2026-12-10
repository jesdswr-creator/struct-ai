"""Actual native rigid-floor controls, snapshots and isolated-process lifecycle."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QLabel, QMessageBox

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input
from tests.rigid_fixture import arithmetic_input


@pytest.fixture
def desktop(qapp, qtbot, tmp_path):
    configure_application(qapp)
    settings = QSettings(str(tmp_path / "rigid-prefs.ini"), QSettings.Format.IniFormat)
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


def _setup(window, *, storeys=2):
    arithmetic = window.seismic_arithmetic
    values = arithmetic_input(storeys)
    for key, value in values.items():
        if key == "scope_confirmed":
            continue
        if isinstance(value, list):
            value = ", ".join(map(str, value))
        arithmetic.fields[key].setText(str(value))
    arithmetic.scope.setChecked(True)
    arithmetic.run_button.click()
    assert arithmetic.current_run is not None
    panel = window.grid_frame
    for key, value in frame_input(storeys=storeys).items():
        if key != "scope_confirmed":
            panel.fields[key].setText(str(value))
    panel.rigid_enabled.setChecked(True)
    assert panel.attach_arithmetic()
    panel.rigid_direction.setCurrentIndex(panel.rigid_direction.findData("X"))
    panel.rigid_sign.setCurrentIndex(panel.rigid_sign.findData("1"))
    for key, value in {
        "offset_m": "0.5",
        "beam_inertia_factor": "0.35",
        "column_inertia_factor": "0.7",
    }.items():
        panel.rigid_fields[key].setText(value)
    panel.scope.setChecked(True)
    return panel, arithmetic


def _run(panel, qtbot):
    panel.run_button.click()
    assert panel.running
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.last_error is None
    assert panel.current_run is not None
    return panel.current_run


def test_native_snapshot_run_save_open_and_repeat(desktop, qtbot, tmp_path):
    panel, arithmetic = _setup(desktop)
    source = arithmetic.current_run
    assert not panel.case_b_enabled.isEnabled() and not panel.lateral_enabled.isEnabled()
    run = _run(panel, qtbot)
    assert run.result.inputs.arithmetic == source
    assert [f.fx_kn for f in run.result.floor_forces] == pytest.approx([56, 224])
    assert [f.mz_kn_m for f in run.result.floor_forces] == pytest.approx([-28, -112])
    assert "NOT SEISMIC CODE ANALYSIS" in panel.report_box.toPlainText()
    path = tmp_path / "rigid.frame.json"
    assert panel.save_to(path)
    assert panel.report_to(tmp_path / "rigid.txt")
    arithmetic.fields["spectrum_x"].setText("1.5")
    assert arithmetic.current_run is None
    assert panel.current_run == run and panel.attached_arithmetic == source
    panel.rigid_fields["offset_m"].setText("0.2")
    assert panel.current_run is None and not panel.scope.isChecked()
    assert panel.open_from(path, confirmed=True)
    assert panel.rigid_enabled.isChecked() and panel.attached_arithmetic == source
    assert panel.rigid_values() == {
        "direction": "X",
        "sign": "1",
        "offset_m": "0.5",
        "beam_inertia_factor": "0.35",
        "column_inertia_factor": "0.7",
    }
    assert not panel.scope.isChecked() and panel.current_run is None
    panel.scope.setChecked(True)
    assert _run(panel, qtbot) == run
    panel.rigid_enabled.setChecked(False)
    assert panel.current_run is None and not panel.scope.isChecked()
    assert panel.case_b_enabled.isEnabled()


def test_cancel_and_inflight_edits_publish_no_partial_results(desktop, qtbot):
    panel, _ = _setup(desktop, storeys=4)
    panel.run_button.click()
    assert panel.running
    panel.cancel_button.click()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None and "cancel" in panel.status.text().lower()
    panel.run_button.click()
    assert panel.running
    panel.rigid_fields["offset_m"].setText("0.25")
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None
    assert panel.last_error is not None and "changed" in panel.last_error[0]["message"].lower()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_replacing_arithmetic_rechecks_source_after_modal_event_loop(desktop, monkeypatch):
    panel, arithmetic = _setup(desktop)
    attached = panel.attached_arithmetic
    previous_revision = panel._revision

    def question(*_args, **_kwargs):
        arithmetic.fields["spectrum_x"].setText("1.5")
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", question)
    assert not panel.attach_arithmetic()
    assert panel.attached_arithmetic == attached and panel._revision == previous_revision
    assert panel.last_error is not None
    if panel.error_dialog is not None:
        panel.error_dialog.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_rigid_controls_fit_minimum_window(desktop, qapp, theme):
    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    panel = desktop.grid_frame
    panel.rigid_enabled.setChecked(True)
    desktop.page_widgets["Analysis"].ensureWidgetVisible(panel.rigid_group, 0, 40)
    qapp.processEvents()
    assert panel.rigid_group.isVisible()
    guidance = next(
        child
        for child in panel.rigid_group.findChildren(QLabel)
        if child.text().startswith("Attach a completed horizontal arithmetic snapshot")
    )
    assert guidance.wordWrap() and guidance.height() >= guidance.heightForWidth(guidance.width())
    for control in (*panel.rigid_fields.values(), panel.rigid_direction, panel.rigid_sign):
        caption = panel.rigid_group.layout().labelForField(control)
        assert caption is not None and caption.isVisible() and control.isVisible()
        assert caption.width() >= caption.fontMetrics().horizontalAdvance(caption.text())
        assert control.width() >= control.fontMetrics().horizontalAdvance("-9999.123456789") + 20
