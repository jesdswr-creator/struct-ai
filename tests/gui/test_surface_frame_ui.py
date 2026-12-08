"""Native opt-in attachment, snapshot isolation, worker and reopen regression tests."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QSettings

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service as service
from tests.gui.test_grid_frame_ui import populate, run_frame


@pytest.fixture
def desktop(qapp, qtbot, tmp_path):
    configure_application(qapp)
    settings = QSettings(str(tmp_path / "surface-frame.ini"), QSettings.Format.IniFormat)
    settings.setValue(
        "review/desktop_acknowledgement",
        "desktop-sections-v1:" + service.list_code_constants().data_digest,
    )
    window = DesignerWindow(settings=settings, theme="light")

    def cleanup(widget):
        if widget.grid_frame.running:
            widget.grid_frame.cancel()
            qtbot.waitUntil(lambda: not widget.grid_frame.running, timeout=10000)
        widget.grid_frame._dirty = False
        widget.surface_loads._dirty = False
        widget.dirty = False

    qtbot.addWidget(window, before_close_func=cleanup)
    window.show()
    window.show_page("Analysis")
    qapp.processEvents()
    yield window


def surface_fixture(desktop):
    panel = desktop.surface_loads
    desktop.show_page("Loads & seismic")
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
    panel.run_button.click()
    assert panel.current_run is not None and panel.last_error is None
    return panel


def close_error(panel):
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_explicit_attachment_snapshot_run_save_reopen_and_replace(desktop, qtbot, tmp_path):
    frame = desktop.grid_frame
    assert frame.attached_surface is None and not frame.surface_component.isEnabled()
    assert not frame.attach_surface()
    assert "take-down" in frame.last_error[0]["message"]
    close_error(frame)
    surface = surface_fixture(desktop)
    desktop.show_page("Analysis")
    populate(frame, x_bays=2, y_bays=2, storeys=2)
    previous_fields = frame.values()
    assert frame.scope.isChecked()
    assert frame.attach_surface()
    old_source = surface.current_run
    assert frame.attached_surface == old_source and frame.values() == previous_fields
    assert not frame.scope.isChecked() and frame.surface_component.currentData() == ""
    assert old_source.result_hash[:32] in frame.surface_summary.text()
    assert "Grid X/Y: 2/2 bays at 4.0/5.0 m; 2 levels" in frame.surface_summary.text()
    assert "Pressures, bottom to roof" in frame.surface_summary.text()
    assert "do not update" in frame.surface_summary.text()
    assert not frame.case_b_enabled.isEnabled() and not frame.lateral_enabled.isEnabled()
    frame.scope.setChecked(True)
    frame.run_button.click()
    assert not frame.running and frame.current_run is None and frame.last_error is not None
    close_error(frame)
    frame.surface_component.setCurrentIndex(frame.surface_component.findData("DEAD"))
    assert not frame.scope.isChecked()  # changing the choice requires fresh review
    frame.scope.setChecked(True)
    run_frame(frame, qtbot)
    first = frame.current_run
    assert first.result.case.result.applied_resultant[2] == -800
    assert first.result.inputs.surface_run == old_source
    assert "DEAD ONLY" in frame.report_box.toPlainText()
    result_path, report_path = tmp_path / "surface.frame.json", tmp_path / "surface-frame.txt"
    assert frame.save_to(result_path) and frame.report_to(report_path)

    # The separate source can change, but the old snapshot is explicitly static, not live.
    desktop.show_page("Loads & seismic")
    surface.fields["dead_kn_m2"].setText("7, 4")
    assert surface.current_run is None and not surface.scope.isChecked()
    assert frame.attached_surface == old_source and frame.current_run == first
    desktop.show_page("Analysis")
    assert not frame.attach_surface(confirmed=True)  # no current source to attach
    assert frame.attached_surface == old_source and frame.current_run == first
    close_error(frame)

    assert frame.open_from(result_path, confirmed=True)
    assert frame.current_run is None and not frame.scope.isChecked()
    assert frame.attached_surface == old_source
    assert frame.surface_component.currentData() == "DEAD"
    frame.scope.setChecked(True)
    run_frame(frame, qtbot)
    assert frame.current_run == first

    desktop.show_page("Loads & seismic")
    surface.scope.setChecked(True)
    surface.run_button.click()
    assert surface.current_run is not None and surface.current_run != old_source
    desktop.show_page("Analysis")
    assert frame.attach_surface(confirmed=True)
    assert frame.current_run is None and not frame.scope.isChecked()
    assert frame.surface_component.currentData() == ""
    frame.surface_component.setCurrentIndex(frame.surface_component.findData("IMPOSED"))
    frame.scope.setChecked(True)
    run_frame(frame, qtbot)
    assert frame.current_run.result.case.result.applied_resultant[2] == -240
    assert "IMPOSED ONLY" in frame.report_box.toPlainText()
    assert frame.clear_surface(confirmed=True)
    assert frame.current_run is None and frame.attached_surface is None
    assert not frame.scope.isChecked()
    assert frame.case_b_enabled.isEnabled() and frame.lateral_enabled.isEnabled()


def test_grid_mismatch_and_nonzero_base_load_refuse_without_worker(desktop):
    surface_fixture(desktop)
    desktop.show_page("Analysis")
    frame = desktop.grid_frame
    populate(frame, x_bays=1, y_bays=2, storeys=2)
    assert frame.attach_surface()
    frame.surface_component.setCurrentIndex(frame.surface_component.findData("DEAD"))
    frame.scope.setChecked(True)
    frame.run_button.click()
    assert not frame.running and frame.current_run is None
    assert frame.last_error[0]["type"] == "InputOutOfRange"
    close_error(frame)
    frame.fields["x_bays"].setText("2")
    assert not frame.scope.isChecked()
    frame.fields["y_beam_down_kn_m"].setText("1")
    frame.scope.setChecked(True)
    frame.run_button.click()
    assert not frame.running and frame.current_run is None
    assert frame.last_error[0]["type"] == "InputOutOfRange"
    close_error(frame)


def test_incompatible_modes_do_not_silently_discard_user_inputs(desktop):
    surface_fixture(desktop)
    desktop.show_page("Analysis")
    frame = desktop.grid_frame
    populate(frame, x_bays=2, y_bays=2, storeys=2)
    frame.case_b_enabled.setChecked(True)
    assert not frame.attach_surface()
    assert frame.attached_surface is None and frame.case_b_enabled.isChecked()
    frame.case_b_enabled.setChecked(False)
    frame.lateral_enabled.setChecked(True)
    assert not frame.attach_surface()
    assert frame.attached_surface is None and frame.lateral_enabled.isChecked()
    frame.lateral_enabled.setChecked(False)
    assert frame.attach_surface()
    # Even a programmatic toggle of a disabled control must not bypass the service boundary.
    frame.case_b_enabled.setChecked(True)
    frame.scope.setChecked(True)
    frame.run_button.click()
    assert not frame.running and frame.current_run is None
    assert "cannot be combined" in frame.last_error[0]["message"]
    close_error(frame)


def test_signal_suppressed_edits_cannot_export_or_attach_stale_result(desktop, qtbot, tmp_path):
    surface = surface_fixture(desktop)
    desktop.show_page("Analysis")
    frame = desktop.grid_frame
    populate(frame, x_bays=2, y_bays=2, storeys=2)
    assert frame.attach_surface()
    frame.surface_component.setCurrentIndex(frame.surface_component.findData("DEAD"))
    frame.scope.setChecked(True)
    run_frame(frame, qtbot)
    field = frame.fields["bay_x_m"]
    field.blockSignals(True)
    field.setText("5")
    field.blockSignals(False)
    assert frame.current_run is not None  # simulate an out-of-band edit without a Qt signal
    path = tmp_path / "stale.frame.json"
    assert not frame.save_to(path)
    assert not path.exists() and frame.current_run is None
    close_error(frame)

    old = frame.attached_surface
    field = surface.fields["dead_kn_m2"]
    field.blockSignals(True)
    field.setText("8, 4")
    field.blockSignals(False)
    assert surface.current_run is not None
    assert not frame.attach_surface(confirmed=True)
    assert frame.attached_surface == old
    close_error(frame)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_surface_attachment_labels_fit_minimum_window_with_assistant(desktop, qapp, theme):
    surface = surface_fixture(desktop)
    # Exercise four levels and long but valid floating-point values in the snapshot summary.
    surface.fields["storeys"].setText("4")
    surface.fields["dead_kn_m2"].setText(
        "99.12345678901234, 0.000000000001, 50.00000000000001, 99.99999999999999"
    )
    surface.fields["imposed_kn_m2"].setText(
        "0.00000000000001, 75.98765432109876, 0.000000000001, 4.12345678901234"
    )
    surface.scope.setChecked(True)
    surface.run_button.click()
    assert surface.current_run is not None
    desktop.show_page("Analysis")
    frame = desktop.grid_frame
    assert frame.attach_surface()
    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    desktop.toggle_assistant()
    qapp.processEvents()
    page = desktop.page_widgets["Analysis"]
    assert page.horizontalScrollBar().maximum() == 0, (
        f"viewport={page.viewport().width()}, content={page.widget().width()}, "
        f"frame minimum={frame.minimumSizeHint().width()}, "
        f"scope minimum={frame.scope.minimumSizeHint().width()}"
    )
    for control in (
        frame.surface_attach_button,
        frame.surface_clear_button,
        frame.save_button,
        frame.report_button,
        frame.scope,
    ):
        assert control.width() >= control.sizeHint().width(), control.accessibleName()
    assert frame.surface_summary.isVisible()
    assert "4 levels" in frame.surface_summary.text()
    assert "bottom to roof" in frame.surface_summary.text()
    assert "snapshot" in frame.surface_summary.text().lower()
