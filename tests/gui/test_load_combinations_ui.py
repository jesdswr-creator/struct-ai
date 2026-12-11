"""Live desktop wiring and stale-result invalidation for M5's bounded UI."""

from __future__ import annotations

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QFileDialog

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow


def test_m5_native_page_uses_explicit_inputs_and_invalidates_stale_results(
    qapp, qtbot, tmp_path, monkeypatch
):
    configure_application(qapp)
    settings = QSettings(str(tmp_path / "preferences.ini"), QSettings.Format.IniFormat)
    from struct_ai.services import engine_service

    settings.setValue(
        "review/desktop_acknowledgement",
        "desktop-sections-v1:" + engine_service.list_code_constants().data_digest,
    )
    desktop = DesignerWindow(settings=settings, theme="light")
    qtbot.addWidget(desktop)
    desktop.show_page("Loads & seismic")
    qapp.processEvents()
    widget = desktop.load_combinations_widget
    assert widget in desktop.page_widgets["Loads & seismic"].findChildren(type(widget))
    assert all(field.text() == "" for field in widget.dead_fields.values())
    assert all(field.text() == "" for field in widget.imposed_fields.values())
    assert not widget.acknowledge.isChecked()
    assert not widget.linear_confirm.isChecked()
    assert widget.current_run is None
    assert "does not generate gravity, wind or seismic loads" in widget.scope_notice.text()

    widget.calculation_label.setText("Explicit UI test")
    widget.location_id.setText("node-7")
    for fields, base in ((widget.dead_fields, 1), (widget.imposed_fields, 10)):
        for index, key in enumerate(fields):
            fields[key].setText(str(base + index))
    widget.acknowledge.setChecked(True)
    widget.linear_confirm.setChecked(True)
    widget.run_button.click()
    assert widget.current_run is not None
    assert widget.save_json_button.isEnabled()
    assert "DRAFT COMBINATIONS ONLY" in widget.status.text()
    assert "node-7" in widget.report_box.toPlainText()
    assert "not a building design" in widget.status.text().lower()

    input_path = tmp_path / "m5-input.json"
    widget.save_inputs_to(input_path)
    assert input_path.exists()
    assert "no result is stored" in widget.status.text()
    widget.dead_fields["fx_kn"].setText("2")
    assert widget.current_run is None
    assert not widget.save_json_button.isEnabled()
    assert not widget.save_report_button.isEnabled()
    assert widget.report_box.toPlainText() == ""
    assert "Recalculate" in widget.status.text()
    assert widget.open_inputs_from(input_path, confirmed=True)
    assert widget.dead_fields["fx_kn"].text() == "1"
    assert not widget.acknowledge.isChecked()
    assert not widget.linear_confirm.isChecked()
    assert widget.current_run is None
    assert not widget.save_json_button.isEnabled()
    assert "Reconfirm" in widget.status.text()
    assert not widget.dirty

    widget.acknowledge.setChecked(True)
    widget.linear_confirm.setChecked(True)
    assert widget.dirty
    widget.save_inputs_to(tmp_path / "confirmed-input.json")
    assert not widget.dirty
    widget.run_calculation()
    assert widget.current_run is not None
    assert widget.dirty  # The current result needs its own export.
    result_path = tmp_path / "m5-result.json"
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        lambda *_args, **_kwargs: (str(result_path), "JSON files (*.json)"),
    )
    widget.save_artifact("json")
    assert result_path.exists()
    assert not widget.dirty
    confirm_discard = widget.confirm_discard
    monkeypatch.setattr(widget, "confirm_discard", lambda: False)
    assert not desktop.close()
    monkeypatch.setattr(widget, "confirm_discard", confirm_discard)
    assert desktop.close()
