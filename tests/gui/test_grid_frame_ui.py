"""Actual native form, spawned worker, stale-result and file lifecycle checks."""

import json
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, QTimer

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input, frame_pair_input
from tests.frame_process_reference import direct_frame_job
from tests.integration.test_diagnostic_jobs import collect


@pytest.fixture
def desktop(qapp, qtbot, tmp_path):
    configure_application(qapp)
    settings = QSettings(str(tmp_path / "frame-prefs.ini"), QSettings.Format.IniFormat)
    settings.setValue(
        "review/desktop_acknowledgement",
        "desktop-sections-v2:" + service.list_code_constants().data_digest,
    )
    widget = DesignerWindow(settings=settings, theme="light")

    def cleanup(window):
        if window.grid_frame.running:
            window.grid_frame.cancel()
            qtbot.waitUntil(lambda: not window.grid_frame.running, timeout=10000)
        window.grid_frame._dirty = False
        window.surface_loads._dirty = False
        window.dirty = False

    qtbot.addWidget(widget, before_close_func=cleanup)
    widget.show()
    widget.show_page("Analysis")
    qapp.processEvents()
    yield widget


def populate(panel, **changes):
    for key, value in frame_input(**changes).items():
        if key == "scope_confirmed":
            panel.scope.setChecked(value)
        else:
            panel.fields[key].setText(str(value))


def run_frame(panel, qtbot):
    assert panel.run_button.isEnabled()
    panel.run_button.click()
    qtbot.waitUntil(lambda: panel.worker is not None and not panel.running, timeout=20000)
    assert panel.last_error is None
    assert panel.current_run is not None


def test_native_frame_form_explicit_inputs_actual_spawn_and_file_lifecycle(
    desktop, qtbot, tmp_path
):
    panel = desktop.grid_frame
    assert all(value == "" for value in panel.values().values())
    assert not panel.scope.isChecked()
    assert panel.current_run is None
    populate(panel, x_beam_down_kn_m=10, y_beam_down_kn_m=20, joint_fx_kn=5, joint_fz_kn=-10)
    ticks = []
    timer = QTimer(desktop)
    timer.setInterval(5)
    timer.timeout.connect(lambda: ticks.append(True))
    timer.start()
    panel.run_button.click()
    assert panel.running
    assert not desktop.run_button.isEnabled()
    assert not desktop.diagnostic_button.isEnabled()
    assert not desktop.surface_loads.run_button.isEnabled()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    timer.stop()
    assert ticks  # GUI continued to process timers while the isolated solver ran.
    assert panel.last_error is None
    assert panel.current_run is not None
    direct_events = collect(
        direct_frame_job(
            frame_input(x_beam_down_kn_m=10, y_beam_down_kn_m=20, joint_fx_kn=5, joint_fz_kn=-10)
        )
    )
    assert [event.kind for event in direct_events] == ["result"]
    assert direct_events[0].run == panel.current_run
    assert "NOT A BUILDING DESIGN" in panel.report_box.toPlainText()
    assert "MEMBER END ACTIONS" in panel.report_box.toPlainText()
    assert "SINGLE-CASE LOCAL SECTION CUTS" in panel.report_box.toPlainText()
    result = json.loads(panel.json_box.toPlainText())["result"]
    assert result["verified_code_compliance"] is False
    assert result["analysis_revision"] == "regular-elastic-grid-v2"
    assert len(result["member_stations"]) == len(result["members"])
    assert desktop.run_button.isEnabled()
    assert desktop.surface_loads.run_button.isEnabled()
    frame_run, frame_values = panel.current_run, panel.values()
    desktop.show_page("Loads & seismic")
    surface = desktop.surface_loads
    for key, value in {
        "x_bays": "1",
        "y_bays": "1",
        "storeys": "1",
        "bay_x_m": "4",
        "bay_y_m": "5",
        "dead_kn_m2": "6",
        "imposed_kn_m2": "2",
    }.items():
        surface.fields[key].setText(value)
    surface.direction.setCurrentIndex(surface.direction.findData("X"))
    surface.scope.setChecked(True)
    surface.run_button.click()
    assert surface.current_run is not None and not surface.current_run.result.frame_loads_applied
    assert panel.current_run == frame_run and panel.values() == frame_values
    desktop.show_page("Analysis")
    result_path = tmp_path / "model.frame.json"
    report_path = tmp_path / "model.txt"
    assert panel.save_to(result_path)
    assert panel.report_to(report_path)
    assert not panel.dirty
    panel.fields["joint_fx_kn"].setText("6")
    assert panel.current_run is None
    assert not panel.save_button.isEnabled()
    assert panel.open_from(result_path, confirmed=True)
    assert panel.fields["joint_fx_kn"].text() == "5.0"
    assert not panel.scope.isChecked()
    assert panel.current_run is None
    panel.scope.setChecked(True)
    run_frame(panel, qtbot)
    assert panel.current_run.result.applied_resultant[0] == 20


def test_cancellation_suppresses_late_success_and_next_run_works(desktop, qtbot):
    panel = desktop.grid_frame
    populate(panel, x_bays=3, y_bays=3, storeys=4, joint_fx_kn=5)
    panel.run_button.click()
    assert panel.running
    panel.cancel_button.click()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None
    assert "cancel" in panel.status.text().lower()
    run_frame(panel, qtbot)


def test_deadline_failure_is_shown_and_child_is_reaped(desktop, qtbot, monkeypatch):
    from struct_ai.services import frame_jobs

    started = []
    monkeypatch.setattr(frame_jobs, "FRAME_DEADLINE_S", 0.001)
    original = service.start_grid_frame_job

    def start_and_capture(inputs):
        job = original(inputs)
        started.append(job)
        return job

    monkeypatch.setattr(service, "start_grid_frame_job", start_and_capture)
    panel = desktop.grid_frame
    populate(panel, joint_fz_kn=-10)
    panel.run_button.click()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None and not panel.save_button.isEnabled()
    assert panel.last_error is not None
    assert panel.last_error[0]["type"] == "WorkerTimeout"
    assert "failed" in panel.status.text().lower()
    assert len(started) == 1 and started[0].finished and started[0]._exitcode is not None
    assert started[0].poll() == [] and desktop.run_button.isEnabled()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_programmatic_edit_during_run_discards_queued_result(desktop, qtbot):
    panel = desktop.grid_frame
    populate(panel, joint_fz_kn=-10)
    panel.run_button.click()
    panel.fields["joint_fz_kn"].setText("-20")
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None
    assert not panel.save_button.isEnabled()
    assert panel.last_error is not None
    assert "changed" in panel.last_error[0]["message"].lower()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_failed_new_only_save_does_not_destroy_current_result(desktop, qtbot, tmp_path):
    panel = desktop.grid_frame
    populate(panel, joint_fz_kn=-10)
    run_frame(panel, qtbot)
    saved = panel.current_run
    path = tmp_path / "existing.frame.json"
    path.write_text("do not overwrite", encoding="utf-8")
    assert not panel.save_to(path)
    assert path.read_text(encoding="utf-8") == "do not overwrite"
    assert panel.current_run == saved
    assert panel.save_button.isEnabled()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_two_case_form_requires_explicit_loads_and_reopens_only_inputs(desktop, qtbot, tmp_path):
    panel = desktop.grid_frame
    assert not panel.case_b_enabled.isChecked()
    assert all(value == "" for value in panel.case_b_values().values())
    assert not panel.case_b_group.isVisible()
    populate(panel, x_beam_down_kn_m=10, y_beam_down_kn_m=20, joint_fx_kn=5, joint_fz_kn=-10)
    panel.case_b_enabled.setChecked(True)
    assert panel.case_b_group.isVisible()
    panel.run_button.click()
    assert not panel.running and panel.current_run is None
    assert panel.last_error is not None and panel.last_error[0]["type"] == "InputOutOfRange"
    assert "case B" in panel.last_error[0]["message"]
    panel.error_dialog.close()
    request = frame_pair_input(x_beam_down_kn_m=-5, joint_fx_kn=-9, joint_fz_kn=14)
    for key, value in request["case_b"].items():
        panel.case_b_fields[key].setText(str(value))
    run_frame(panel, qtbot)
    pair = panel.current_run
    assert pair.result.analysis_revision == "regular-elastic-grid-two-case-v1"
    assert "NOT a simultaneous force vector" in panel.report_box.toPlainText()
    assert "CASE A: COMPLETE SINGLE-CASE" in panel.report_box.toPlainText()
    assert "CASE B: COMPLETE SINGLE-CASE" in panel.report_box.toPlainText()
    direct = collect(direct_frame_job(request))
    assert [event.kind for event in direct] == ["result"] and direct[0].run == pair
    path, report_path = tmp_path / "two.frame.json", tmp_path / "two.txt"
    assert panel.save_to(path) and panel.report_to(report_path)
    panel.case_b_fields["joint_fx_kn"].setText("100")
    assert panel.current_run is None and not panel.save_button.isEnabled()
    assert panel.open_from(path, confirmed=True)
    assert panel.case_b_enabled.isChecked() and panel.case_b_group.isVisible()
    assert panel.case_b_fields["joint_fx_kn"].text() == "-9.0"
    assert not panel.scope.isChecked() and panel.current_run is None
    panel.scope.setChecked(True)
    run_frame(panel, qtbot)
    assert panel.current_run == pair
    old = Path(__file__).resolve().parents[1] / "fixtures/frame-v2/synthetic-one-storey.frame.json"
    assert panel.open_from(old, confirmed=True)
    assert not panel.case_b_enabled.isChecked() and not panel.case_b_group.isVisible()
    assert all(value == "" for value in panel.case_b_values().values())
    assert not panel.scope.isChecked() and panel.current_run is None


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_two_case_guidance_and_labels_fit_minimum_window(desktop, qapp, theme):
    from PySide6.QtWidgets import QLabel

    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    panel = desktop.grid_frame
    panel.case_b_enabled.setChecked(True)
    desktop.page_widgets["Analysis"].ensureWidgetVisible(panel.case_b_group, 0, 40)
    qapp.processEvents()
    assert panel.case_b_group.isVisible()
    assert panel.case_b_enabled.width() >= (
        panel.case_b_enabled.fontMetrics().horizontalAdvance(panel.case_b_enabled.text()) + 24
    )
    guidance = next(
        item
        for item in panel.case_b_group.findChildren(QLabel)
        if item.text().startswith("Enter all five values")
    )
    assert guidance.wordWrap() and guidance.height() >= guidance.heightForWidth(guidance.width())
    assert "not simultaneous" in guidance.text()
    for field in service.grid_frame_case_b_fields():
        control = panel.case_b_fields[field.key]
        caption = panel.case_b_group.layout().labelForField(control)
        assert caption is not None and caption.isVisible() and control.isVisible()
        assert caption.width() >= caption.fontMetrics().horizontalAdvance(caption.text())
        assert control.width() >= control.fontMetrics().horizontalAdvance("-9999.123456789") + 20


def test_two_case_toggle_or_edit_discards_result_and_cancel_publishes_nothing(desktop, qtbot):
    panel = desktop.grid_frame
    populate(panel, x_bays=3, y_bays=3, storeys=4, joint_fz_kn=-10)
    panel.case_b_enabled.setChecked(True)
    for key, field in panel.case_b_fields.items():
        field.setText("7" if key == "joint_fx_kn" else "0")
    panel.run_button.click()
    assert panel.running
    panel.cancel_button.click()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None and "cancel" in panel.status.text().lower()
    run_frame(panel, qtbot)
    panel.case_b_enabled.setChecked(False)
    assert panel.current_run is None and not panel.save_button.isEnabled()
    panel.case_b_enabled.setChecked(True)
    panel.run_button.click()
    panel.case_b_fields["joint_fx_kn"].setText("8")  # Programmatic edit while disabled.
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None
    assert panel.last_error is not None and "changed" in panel.last_error[0]["message"].lower()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_manual_combination_form_lifecycle_and_concurrent_report(desktop, qtbot, tmp_path):
    panel = desktop.grid_frame
    assert not panel.combination_enabled.isVisible()
    assert not panel.combination_enabled.isChecked()
    assert all(value == "" for value in panel.factor_values().values())
    populate(panel, x_beam_down_kn_m=10, y_beam_down_kn_m=20, joint_fx_kn=5, joint_fz_kn=-10)
    panel.case_b_enabled.setChecked(True)
    for key, value in frame_pair_input(x_beam_down_kn_m=-5, joint_fx_kn=-9)["case_b"].items():
        panel.case_b_fields[key].setText(str(value))
    panel.combination_enabled.setChecked(True)
    assert panel.combination_group.isVisible()
    panel.run_button.click()
    assert not panel.running and panel.current_run is None
    assert panel.last_error is not None and panel.last_error[0]["type"] == "InputOutOfRange"
    panel.error_dialog.close()
    panel.factor_fields["factor_a"].setText("1.2")
    panel.factor_fields["factor_b"].setText("-0.5")
    run_frame(panel, qtbot)
    run = panel.current_run
    assert run.result.analysis_revision == "regular-elastic-grid-manual-combination-v1"
    assert "concurrent at that location" in panel.report_box.toPlainText()
    assert "NOT a concurrent vector" in panel.report_box.toPlainText()
    path, report = tmp_path / "combo.frame.json", tmp_path / "combo.txt"
    assert panel.save_to(path) and panel.report_to(report)
    panel.factor_fields["factor_a"].setText("1")
    assert panel.current_run is None and not panel.save_button.isEnabled()
    assert panel.open_from(path, confirmed=True)
    assert panel.combination_enabled.isChecked() and panel.combination_group.isVisible()
    assert panel.factor_values() == {"factor_a": "1.2", "factor_b": "-0.5"}
    assert not panel.scope.isChecked() and panel.current_run is None
    panel.scope.setChecked(True)
    run_frame(panel, qtbot)
    assert panel.current_run == run
    panel.case_b_enabled.setChecked(False)
    assert panel.current_run is None and not panel.combination_enabled.isChecked()
    assert not panel.combination_group.isVisible()
    old = Path(__file__).resolve().parents[1] / "fixtures/frame-v2/synthetic-one-storey.frame.json"
    assert panel.open_from(old, confirmed=True)
    assert all(value == "" for value in panel.factor_values().values())
    assert not panel.combination_enabled.isChecked()


def test_manual_combination_cancel_and_inflight_edit_discard_result(desktop, qtbot):
    panel = desktop.grid_frame
    populate(panel, x_bays=3, y_bays=3, storeys=4, joint_fz_kn=-10)
    panel.case_b_enabled.setChecked(True)
    for key, field in panel.case_b_fields.items():
        field.setText("7" if key == "joint_fx_kn" else "0")
    panel.combination_enabled.setChecked(True)
    panel.factor_fields["factor_a"].setText("1.5")
    panel.factor_fields["factor_b"].setText("-1.5")
    panel.run_button.click()
    assert panel.running
    panel.cancel_button.click()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None and "cancel" in panel.status.text().lower()
    panel.run_button.click()
    assert panel.running
    panel.factor_fields["factor_a"].setText("1.2")
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None
    assert panel.last_error is not None and "changed" in panel.last_error[0]["message"].lower()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_manual_combination_factors_visible_at_minimum_width(desktop, qapp, theme):
    from PySide6.QtWidgets import QLabel

    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    panel = desktop.grid_frame
    panel.case_b_enabled.setChecked(True)
    panel.combination_enabled.setChecked(True)
    desktop.page_widgets["Analysis"].ensureWidgetVisible(panel.combination_group, 0, 40)
    qapp.processEvents()
    assert panel.combination_group.isVisible()
    guidance = next(
        item
        for item in panel.combination_group.findChildren(QLabel)
        if item.text().startswith("Enter both signed factors")
    )
    assert guidance.wordWrap() and guidance.height() >= guidance.heightForWidth(guidance.width())
    for control in panel.factor_fields.values():
        caption = panel.combination_group.layout().labelForField(control)
        assert caption.isVisible() and control.isVisible()
        assert caption.width() >= caption.fontMetrics().horizontalAdvance(caption.text())
        assert control.width() >= control.fontMetrics().horizontalAdvance("-9.123456789") + 20


def test_prescribed_lateral_ui_hand_result_and_round_trip(desktop, qtbot, tmp_path):
    panel = desktop.grid_frame
    assert not panel.lateral_enabled.isChecked() and not panel.lateral_group.isVisible()
    assert panel.lateral_values() == {
        "direction": "",
        "signed_total_force_kn": "",
        "eccentricity_m": "",
        "height_exponent": "",
        "storey_weights_kn": "",
    }
    populate(panel, storeys=3, joint_fz_kn=-10)
    panel.case_b_enabled.setChecked(True)
    panel.combination_enabled.setChecked(True)
    panel.lateral_enabled.setChecked(True)
    assert not panel.case_b_enabled.isChecked() and not panel.combination_enabled.isChecked()
    assert panel.lateral_group.isVisible()
    panel.run_button.click()
    assert not panel.running and panel.current_run is None
    assert panel.last_error is not None and panel.last_error[0]["type"] == "InputOutOfRange"
    panel.error_dialog.close()
    panel.lateral_direction.setCurrentIndex(panel.lateral_direction.findData("X"))
    panel.lateral_fields["signed_total_force_kn"].setText("140")
    panel.lateral_fields["eccentricity_m"].setText("0.5")
    panel.lateral_fields["height_exponent"].setText("2")
    panel.lateral_fields["storey_weights_kn"].setText("100, 100, 100")
    run_frame(panel, qtbot)
    run = panel.current_run
    assert [floor.lateral_force_kn for floor in run.result.storey_forces] == [10, 40, 90]
    assert "NOT SEISMIC CODE ANALYSIS" in panel.report_box.toPlainText()
    assert "NOT CODE DRIFT CHECKS" in panel.report_box.toPlainText()
    path, report = tmp_path / "lateral.frame.json", tmp_path / "lateral.txt"
    assert panel.save_to(path) and panel.report_to(report)
    panel.lateral_fields["signed_total_force_kn"].setText("150")
    assert panel.current_run is None and not panel.save_button.isEnabled()
    assert panel.open_from(path, confirmed=True)
    assert panel.lateral_enabled.isChecked() and panel.lateral_group.isVisible()
    assert not panel.scope.isChecked() and panel.current_run is None
    assert panel.lateral_values() == {
        "direction": "X",
        "signed_total_force_kn": "140.0",
        "eccentricity_m": "0.5",
        "height_exponent": "2.0",
        "storey_weights_kn": "100.0, 100.0, 100.0",
    }
    panel.scope.setChecked(True)
    run_frame(panel, qtbot)
    assert panel.current_run == run
    panel.case_b_enabled.setChecked(True)
    assert not panel.lateral_enabled.isChecked() and panel.current_run is None
    old = Path(__file__).resolve().parents[1] / "fixtures/frame-v2/synthetic-one-storey.frame.json"
    assert panel.open_from(old, confirmed=True)
    assert not panel.lateral_enabled.isChecked()
    assert all(not value for value in panel.lateral_values().values())


def test_prescribed_lateral_cancel_and_inflight_edit_publish_nothing(desktop, qtbot):
    panel = desktop.grid_frame
    populate(panel, x_bays=3, y_bays=3, storeys=4)
    panel.lateral_enabled.setChecked(True)
    panel.lateral_direction.setCurrentIndex(panel.lateral_direction.findData("Y"))
    panel.lateral_fields["signed_total_force_kn"].setText("140")
    panel.lateral_fields["eccentricity_m"].setText("0")
    panel.lateral_fields["height_exponent"].setText("2")
    panel.lateral_fields["storey_weights_kn"].setText("100, 100, 100, 100")
    panel.run_button.click()
    assert panel.running
    panel.cancel_button.click()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None and "cancel" in panel.status.text().lower()
    panel.run_button.click()
    assert panel.running
    panel.lateral_fields["signed_total_force_kn"].setText("141")
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None
    assert panel.last_error is not None and "changed" in panel.last_error[0]["message"].lower()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_prescribed_lateral_guidance_visible_at_minimum_width(desktop, qapp, theme):
    from PySide6.QtWidgets import QLabel

    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    panel = desktop.grid_frame
    panel.lateral_enabled.setChecked(True)
    desktop.page_widgets["Analysis"].ensureWidgetVisible(panel.lateral_group, 0, 40)
    qapp.processEvents()
    assert panel.lateral_group.isVisible()
    guidance = next(
        item
        for item in panel.lateral_group.findChildren(QLabel)
        if item.text().startswith("Enter the signed total force")
    )
    assert guidance.wordWrap() and guidance.height() >= guidance.heightForWidth(guidance.width())
    assert panel.lateral_direction.isVisible()
    for control in panel.lateral_fields.values():
        caption = panel.lateral_group.layout().labelForField(control)
        assert caption.isVisible() and control.isVisible()
        assert caption.width() >= caption.fontMetrics().horizontalAdvance(caption.text())
        assert control.width() >= control.fontMetrics().horizontalAdvance("-9999.123456789") + 20
