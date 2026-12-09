"""Native arithmetic and multi-case workflow, stale results and new-only files."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QMessageBox

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input


@pytest.fixture
def desktop(qapp, qtbot, tmp_path):
    configure_application(qapp)
    settings = QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat)
    settings.setValue(
        "review/desktop_acknowledgement",
        "desktop-sections-v1:" + service.list_code_constants().data_digest,
    )
    window = DesignerWindow(settings=settings, theme="light")

    def cleanup(w):
        if w.multi_frame.running:
            w.multi_frame.cancel()
            qtbot.waitUntil(lambda: not w.multi_frame.running, timeout=20000)
        if w.grid_frame.running:
            w.grid_frame.cancel()
            qtbot.waitUntil(lambda: not w.grid_frame.running, timeout=20000)
        w.multi_frame._dirty = False
        w.seismic_weight._dirty = False
        w.seismic_arithmetic._dirty = False
        w.surface_loads._dirty = False
        w.grid_frame._dirty = False
        w.dirty = False

    qtbot.addWidget(window, before_close_func=cleanup)
    window.show()
    qapp.processEvents()
    return window


@pytest.fixture
def source_paths(tmp_path):
    names_and_loads = [
        ("DL", {"x_beam_down_kn_m": 10.0, "y_beam_down_kn_m": 20.0}),
        ("LL", {"x_beam_down_kn_m": 4.0}),
        ("EQX", {"joint_fx_kn": 2.0}),
        ("EQY", {"joint_fy_kn": 3.0}),
    ]
    output = []
    for name, changes in names_and_loads:
        source = service.run_grid_frame(frame_input(**changes))
        path = tmp_path / f"{name}.frame.json"
        service.save_grid_frame_result(path, source)
        output.append((name, path))
    return output


def test_seismic_arithmetic_native_input_stale_files_and_no_frame_transfer(desktop, tmp_path):
    desktop.show_page("Loads & seismic")
    panel = desktop.seismic_arithmetic
    assert not panel.scope.isChecked() and not any(panel.values().values())
    frame_before = desktop.grid_frame.values()
    data = {
        "source_reference": "Bentley arithmetic example, not project eligibility",
        "zone_factor_z": "0.36",
        "importance_factor_i": "1.2",
        "response_factor_r": "5",
        "spectrum_x": "2.5",
        "spectrum_y": "2.5",
        "minimum_horizontal_coefficient": "0.024",
        "heights_m": "3, 6, 9",
        "seismic_weights_kn": "100, 100, 100",
    }
    for key, text in data.items():
        panel.fields[key].setText(text)
    panel.scope.setChecked(True)
    panel.run_button.click()
    assert panel.current_run is not None and panel.last_error is None
    assert panel.current_run.result.x.positive_base_shear_kn == pytest.approx(32.4)
    assert "NOT SEISMIC ANALYSIS" in panel.report_box.toPlainText()
    assert desktop.grid_frame.values() == frame_before and desktop.grid_frame.current_run is None
    path, report = tmp_path / "result.seismic.json", tmp_path / "result.txt"
    assert panel.save_to(path) and panel.report_to(report)
    panel.fields["spectrum_x"].setText("2.4")
    assert panel.current_run is None and not panel.scope.isChecked()
    assert not panel.save_button.isEnabled()
    assert panel.open_from(path, confirmed=True)
    assert panel.fields["spectrum_x"].text() == "2.5"
    assert panel.current_run is None and not panel.scope.isChecked()
    panel.scope.setChecked(True)
    panel.start()
    assert panel.current_run is not None


def test_multicase_native_source_template_run_inspect_export_reopen_and_stale(
    desktop, qtbot, tmp_path, source_paths
):
    desktop.show_page("Analysis")
    panel = desktop.multi_frame
    assert not panel.scope.isChecked() and panel.source_names() == []
    assert not panel.translation_report_button.isEnabled()
    assert not panel.translations_box.toPlainText()
    for name, path in source_paths:
        assert panel.add_source(path, name)
    assert panel.source_names() == ["DL", "LL", "EQX", "EQY"]
    assert panel.load_template(confirmed=True)
    assert len(panel.rows()) == 13
    panel.basis.setText("Illustrative teaching only; project completeness not checked")
    panel.scope.setChecked(True)
    panel.run_button.click()
    assert panel.running
    assert not desktop.grid_frame.run_button.isEnabled()
    assert not desktop.seismic_arithmetic.run_button.isEnabled()
    assert not desktop.run_button.isEnabled()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.last_error is None and panel.current_run is not None
    assert len(panel.current_run.result.combinations) == 13
    assert "NO CODE-COMPLETE COMBINATIONS" in panel.report_box.toPlainText()
    translation_text = panel.translations_box.toPlainText()
    assert translation_text == service.multicase_translation_report(panel.current_run)
    assert "NOT CODE DRIFT CHECKS" in translation_text
    assert panel.translation_report_button.isEnabled()
    panel.member_tag.setText("5")
    panel.position.setText("2")
    panel.inspect_button.click()
    assert "IITGN_01" in panel.member_box.toPlainText()
    assert "All six entries in each line are concurrent" in panel.member_box.toPlainText()
    saved = tmp_path / "set.combinations.json"
    summary = tmp_path / "summary.txt"
    cuts = tmp_path / "member.txt"
    translations = tmp_path / "translations.txt"
    assert panel.save_to(saved) and panel.report_to(summary) and panel.member_report_to(cuts)
    assert panel.translation_report_to(translations)
    assert translations.read_text(encoding="utf-8") == translation_text
    assert not panel.translation_report_to(translations)  # New-only; result is retained.
    assert panel.current_run is not None
    if panel.error_dialog is not None:
        panel.error_dialog.close()
    panel.position.setText("1")
    assert not panel.member_report_button.isEnabled() and not panel.member_box.toPlainText()
    assert panel.current_run is not None  # Position is a view selector, not an input edit.
    assert panel.translations_box.toPlainText() == translation_text
    panel.factor_table.item(0, 1).setText("1.6")
    assert panel.current_run is None and not panel.scope.isChecked()
    assert (
        not panel.translations_box.toPlainText() and not panel.translation_report_button.isEnabled()
    )
    assert panel.open_from(saved, confirmed=True)
    assert panel.source_names() == ["DL", "LL", "EQX", "EQY"]
    assert panel.rows()[0][1] == "1.5"
    assert panel.current_run is None and not panel.scope.isChecked()
    panel.scope.setChecked(True)
    panel.start()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is not None and panel.last_error is None


def test_explicit_column_action_copy_requires_review_and_keeps_other_inputs_blank(
    desktop, qtbot, source_paths, monkeypatch
):
    panel = desktop.multi_frame
    for name, path in source_paths:
        assert panel.add_source(path, name)
    assert panel.load_template(confirmed=True)
    panel.basis.setText("Synthetic ULS illustration only")
    panel.scope.setChecked(True)
    panel.start()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is not None
    panel.member_tag.setText("1")
    panel.position.setText("1.5")
    panel.inspect_member()
    panel.section_combination.setCurrentIndex(panel.section_combination.findData("IITGN_01"))
    original_tool = desktop._active_tool
    monkeypatch.setattr(desktop, "_question", lambda *args: QMessageBox.StandardButton.Cancel)
    panel.section_button.click()
    assert desktop._active_tool == original_tool and desktop.current_run is None
    monkeypatch.setattr(desktop, "_question", lambda *args: QMessageBox.StandardButton.Yes)
    panel.section_button.click()
    assert desktop._active_tool == "column_interaction"
    values = desktop.form.values()
    assert float(values["factored_compression_kn"]) > 0
    assert values["factored_moment_x_kn_m"] and values["factored_moment_y_kn_m"]
    assert values["geometry.width_x_mm"] == ""
    assert values["materials.fck_n_mm2"] == ""
    assert values["source_basis"] == "" and values["acknowledge_unverified"] == ""
    assert desktop.current_run is None and desktop.dirty


def test_section_action_copy_rechecks_cut_after_confirmation_dialog(
    desktop, qtbot, source_paths, monkeypatch
):
    panel = desktop.multi_frame
    _one_source_set(panel, source_paths)
    panel.start()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    panel.member_tag.setText("1")
    panel.position.setText("1.5")
    panel.inspect_member()
    panel.section_combination.setCurrentIndex(panel.section_combination.findData("C1"))
    old_tool = desktop._active_tool
    old_fields = desktop.form.values()

    def edit_while_reviewing(*_args):
        # Simulates a queued signal while the confirmation dialog's event loop runs.
        panel.position.setText("1.6")
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(desktop, "_question", edit_while_reviewing)
    panel.section_button.click()
    assert desktop._active_tool == old_tool and desktop.form.values() == old_fields
    assert desktop.current_run is None
    assert desktop.error_dialog is not None
    desktop.error_dialog.close()


def _one_source_set(panel, source_paths):
    assert panel.add_source(source_paths[0][1], "DL")
    panel.add_row()
    panel.factor_table.item(0, 0).setText("C1")
    panel.factor_table.item(0, 1).setText("1")
    panel.basis.setText("Synthetic user-entered factor")
    panel.scope.setChecked(True)


def test_multicase_cancel_then_restart_and_coordinate_other_tasks(desktop, qtbot, source_paths):
    panel = desktop.multi_frame
    _one_source_set(panel, source_paths)
    panel.start()
    assert panel.running
    assert not desktop.grid_frame.run_button.isEnabled()
    assert not desktop.surface_loads.run_button.isEnabled()
    assert not desktop.seismic_arithmetic.run_button.isEnabled()
    assert not desktop.diagnostic_button.isEnabled()
    assert not desktop.run_button.isEnabled()
    panel.cancel()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None and "cancel" in panel.status.text().lower()
    assert desktop.grid_frame.run_button.isEnabled()
    assert desktop.seismic_arithmetic.run_button.isEnabled()
    panel.start()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is not None and panel.last_error is None


def test_out_of_band_edits_cannot_export_stale_multicase_or_arithmetic(
    desktop, qtbot, source_paths, tmp_path
):
    panel = desktop.multi_frame
    _one_source_set(panel, source_paths)
    panel.start()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is not None
    panel.factor_table.blockSignals(True)
    panel.factor_table.item(0, 1).setText("2")
    panel.factor_table.blockSignals(False)
    path = tmp_path / "stale.combinations.json"
    assert not panel.save_to(path) and not path.exists()
    assert panel.current_run is None
    if panel.error_dialog is not None:
        panel.error_dialog.close()

    seismic = desktop.seismic_arithmetic
    for key, text in {
        "source_reference": "Synthetic arithmetic",
        "zone_factor_z": "0.36",
        "importance_factor_i": "1.2",
        "response_factor_r": "5",
        "spectrum_x": "2.5",
        "spectrum_y": "2.5",
        "minimum_horizontal_coefficient": "0.024",
        "heights_m": "3, 6, 9",
        "seismic_weights_kn": "100, 100, 100",
    }.items():
        seismic.fields[key].setText(text)
    seismic.scope.setChecked(True)
    seismic.start()
    assert seismic.current_run is not None
    seismic.fields["spectrum_x"].blockSignals(True)
    seismic.fields["spectrum_x"].setText("1")
    seismic.fields["spectrum_x"].blockSignals(False)
    output = tmp_path / "stale.seismic.json"
    assert not seismic.save_to(output) and not output.exists()
    assert seismic.current_run is None
    if seismic.error_dialog is not None:
        seismic.error_dialog.close()


def test_out_of_band_edit_cannot_export_stale_translations(desktop, qtbot, source_paths, tmp_path):
    panel = desktop.multi_frame
    _one_source_set(panel, source_paths)
    panel.start()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is not None and panel.translations_box.toPlainText()
    panel.factor_table.blockSignals(True)
    panel.factor_table.item(0, 1).setText("2")
    panel.factor_table.blockSignals(False)
    path = tmp_path / "stale-translations.txt"
    assert not panel.translation_report_to(path) and not path.exists()
    assert panel.current_run is None and not panel.translations_box.toPlainText()
    assert not panel.translation_report_button.isEnabled()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_edit_during_multicase_run_cancels_and_publishes_nothing(desktop, qtbot, source_paths):
    panel = desktop.multi_frame
    _one_source_set(panel, source_paths)
    panel.start()
    assert panel.running
    panel.factor_table.item(0, 1).setText("1.1")
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is None and not panel.save_button.isEnabled()
    assert not panel.scope.isChecked()
    panel.scope.setChecked(True)
    panel.start()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is not None


def test_close_while_multicase_runs_requires_confirmation_and_cleans_worker(
    desktop, qtbot, source_paths, monkeypatch
):
    panel = desktop.multi_frame
    _one_source_set(panel, source_paths)
    panel.start()
    assert panel.running
    monkeypatch.setattr(desktop, "_question", lambda *args: QMessageBox.StandardButton.No)
    assert not desktop.close() and desktop.isVisible() and panel.running
    monkeypatch.setattr(desktop, "_question", lambda *args: QMessageBox.StandardButton.Yes)
    assert desktop.close()
    assert not panel.running and panel.current_run is None


def test_failed_close_after_multicase_shutdown_recovers_the_workspace(
    desktop, qtbot, source_paths, monkeypatch
):
    panel = desktop.multi_frame
    _one_source_set(panel, source_paths)
    panel.start()
    assert panel.running
    monkeypatch.setattr(desktop, "_question", lambda *args: QMessageBox.StandardButton.Yes)
    original = desktop.building_intake.shutdown

    def fail_shutdown():
        raise RuntimeError("Synthetic failure after multi-case shutdown")

    monkeypatch.setattr(desktop.building_intake, "shutdown", fail_shutdown)
    assert not desktop.close() and desktop.isVisible()
    assert not panel.running and not panel._closing and panel.current_run is None
    assert panel.run_button.isEnabled() and "cancel" in panel.status.text().lower()
    if desktop.error_dialog is not None:
        desktop.error_dialog.close()
    monkeypatch.setattr(desktop.building_intake, "shutdown", original)
    panel.start()
    qtbot.waitUntil(lambda: not panel.running, timeout=20000)
    assert panel.current_run is not None and panel.last_error is None


def test_adding_source_never_infers_a_zero_or_keeps_old_confirmation(desktop, source_paths):
    panel = desktop.multi_frame
    assert panel.add_source(source_paths[0][1], "DL")
    panel.add_row()
    panel.factor_table.item(0, 0).setText("C1")
    panel.factor_table.item(0, 1).setText("1")
    panel.scope.setChecked(True)
    assert panel.add_source(source_paths[1][1], "LL")
    assert panel.rows() == [["C1", "1", ""]]
    assert not panel.scope.isChecked()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_new_controls_fit_minimum_window_with_assistant(desktop, qapp, theme):
    desktop.resize(1100, 700)
    desktop.apply_theme(theme, persist=False)
    desktop.toggle_assistant()
    for name in ("Loads & seismic", "Analysis"):
        desktop.show_page(name)
        qapp.processEvents()
        page = desktop.page_widgets[name]
        assert page.horizontalScrollBar().maximum() == 0, (
            name,
            page.viewport().width(),
            page.widget().width(),
        )


def _weight_example(panel):
    panel.reference.setText("IITGN EQ03 arithmetic allocation, not a design")
    panel._set_rows(
        [
            ["4.2", "300", "3600", "4", "0", "0"],
            ["7.4", "300", "3600", "4", "0", "0"],
            ["10.6", "300", "3600", "4", "0", "0"],
            ["13.8", "300", "3000", "1.5", "0", "0"],
        ]
    )
    panel.scope.setChecked(True)
    panel.start()
    assert panel.current_run is not None


def test_weight_native_files_transfer_cancel_reopen_and_stale(desktop, tmp_path, monkeypatch):
    desktop.show_page("Loads & seismic")
    panel = desktop.seismic_weight
    arithmetic = desktop.seismic_arithmetic
    _weight_example(panel)
    assert panel.current_run.result.total_seismic_weight_kn == 15600
    assert "UNVERIFIED" in panel.report_box.toPlainText()
    before_frame = desktop.grid_frame.values()
    original = arithmetic.values()
    arithmetic.fields["source_reference"].setText("User independently reviewed coefficient basis")
    original = arithmetic.values()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Cancel)
    assert not panel.copy_to_arithmetic() and arithmetic.values() == original
    assert panel.copy_to_arithmetic(confirmed=True)
    assert arithmetic.fields["heights_m"].text() == "4.2, 7.4, 10.6, 13.8"
    assert arithmetic.fields["seismic_weights_kn"].text() == "4200.0, 4200.0, 4200.0, 3000.0"
    assert arithmetic.fields["source_reference"].text() == original["source_reference"]
    assert not arithmetic.scope.isChecked() and arithmetic.current_run is None
    assert desktop.grid_frame.values() == before_frame and desktop.grid_frame.current_run is None
    path, report = tmp_path / "allocation.weight.json", tmp_path / "allocation.txt"
    assert panel.save_to(path) and panel.report_to(report)
    panel.levels_table.item(0, 3).setText("3")
    assert panel.current_run is None and not panel.scope.isChecked()
    assert not panel.save_button.isEnabled()
    assert panel.open_from(path, confirmed=True)
    assert panel.levels_table.item(0, 3).text() == "4.0"
    assert panel.current_run is None and not panel.scope.isChecked()
    panel.scope.setChecked(True)
    panel.start()
    assert panel.current_run is not None
    assert not panel.save_to(path)  # New-only; previous file remains intact.
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_weight_out_of_band_edits_and_modal_race_refuse_copy(desktop, tmp_path, monkeypatch):
    panel, target = desktop.seismic_weight, desktop.seismic_arithmetic
    _weight_example(panel)
    before = target.values()

    def edit_source_during_review(*_args):
        panel.levels_table.item(0, 2).setText("3601")
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", edit_source_during_review)
    assert not panel.copy_to_arithmetic()
    assert target.values() == before and panel.current_run is None
    if panel.error_dialog is not None:
        panel.error_dialog.close()
    panel.scope.setChecked(True)
    panel.start()
    assert panel.current_run is not None
    panel.levels_table.blockSignals(True)
    panel.levels_table.item(0, 2).setText("3602")
    panel.levels_table.blockSignals(False)
    path = tmp_path / "stale.weight.json"
    assert not panel.save_to(path) and not path.exists()
    assert panel.current_run is None
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_weight_copy_refuses_destination_change_in_modal(desktop, monkeypatch):
    panel, target = desktop.seismic_weight, desktop.seismic_arithmetic
    _weight_example(panel)
    target.fields["heights_m"].setText("3")
    target.fields["seismic_weights_kn"].setText("100")

    def edit_target_during_review(*_args):
        target.fields["seismic_weights_kn"].setText("200")
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", edit_target_during_review)
    assert not panel.copy_to_arithmetic()
    assert target.fields["heights_m"].text() == "3"
    assert target.fields["seismic_weights_kn"].text() == "200"
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_directional_template_native_review_evidence_and_invalidation(
    desktop, source_paths, tmp_path, monkeypatch
):
    panel = desktop.multi_frame
    for name, path in source_paths:
        assert panel.add_source(path, name)
    panel.add_row()
    panel.factor_table.item(0, 0).setText("MANUAL")
    before = panel.rows()
    panel.draft_mode.setCurrentIndex(panel.draft_mode.findData("HORIZONTAL_100_30"))
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Cancel)
    assert not panel.load_draft_template() and panel.rows() == before
    assert panel.load_draft_template(confirmed=True)
    assert len(panel.rows()) == 25 and panel._draft_template is not None
    assert not panel.scope.isChecked() and panel.current_run is None
    assert "UNVERIFIED" in panel.template_box.toPlainText()
    data, report = tmp_path / "factors.template.json", tmp_path / "factors.txt"
    assert panel.template_save_to(data) and panel.template_report_to(report)
    assert not panel.template_save_to(data)
    if panel.error_dialog is not None:
        panel.error_dialog.close()
    panel.factor_table.item(0, 1).setText("2")
    assert panel._draft_template is None and not panel.template_box.toPlainText()
    assert not panel.template_save_button.isEnabled()
    assert panel.load_draft_template(confirmed=True)
    panel.draft_mode.setCurrentIndex(panel.draft_mode.findData("SINGLE"))
    assert panel._draft_template is None and not panel.template_box.toPlainText()


def test_directional_template_modal_and_signal_blocked_edits_refused(
    desktop, source_paths, tmp_path, monkeypatch
):
    panel = desktop.multi_frame
    for name, path in source_paths:
        assert panel.add_source(path, name)
    panel.draft_mode.setCurrentIndex(panel.draft_mode.findData("HORIZONTAL_100_30"))
    panel.add_row()
    panel.factor_table.item(0, 0).setText("ROW")

    def edit_during_review(*_args):
        panel.factor_table.item(0, 1).setText("1")
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", edit_during_review)
    assert not panel.load_draft_template() and panel.rows() == [["ROW", "1", "", "", ""]]
    if panel.error_dialog is not None:
        panel.error_dialog.close()
    assert panel.load_draft_template(confirmed=True)
    panel.factor_table.blockSignals(True)
    panel.factor_table.item(0, 1).setText("2")
    panel.factor_table.blockSignals(False)
    path = tmp_path / "stale.template.json"
    assert not panel.template_save_to(path) and not path.exists()
    assert panel._draft_template is None and not panel.template_box.toPlainText()
    if panel.error_dialog is not None:
        panel.error_dialog.close()


def test_three_direction_template_has_73_rows_and_frame_source_imports(
    desktop, source_paths, tmp_path
):
    panel = desktop.multi_frame
    for name, path in source_paths:
        assert panel.add_source(path, name)
    vertical = service.run_grid_frame(frame_input(joint_fz_kn=-5))
    path = tmp_path / "EQZ.frame.json"
    service.save_grid_frame_result(path, vertical)
    assert panel.add_source(path, "EQZ")
    panel.draft_mode.setCurrentIndex(panel.draft_mode.findData("THREE_100_30_30"))
    assert panel.load_draft_template(confirmed=True)
    assert len(panel.rows()) == 73 and panel._draft_template is not None
    # Names are labels, not a determination that a vertical seismic action applies.
    assert "NOT A SEISMIC ANALYSIS" in panel.template_box.toPlainText()


def test_weight_copy_eight_levels_preserves_full_precision_and_destination_bounds(desktop):
    panel, target = desktop.seismic_weight, desktop.seismic_arithmetic
    panel.reference.setText("Synthetic eight-storey full-precision weight allocation")
    heights = [i * 0.03 + 0.00123456789012345 for i in range(1, 9)]
    allocated = [i * 1.1234567890123456e-5 for i in range(1, 9)]
    panel._set_rows(
        [[str(h), "1", str(w), "0", "0", "0"] for h, w in zip(heights, allocated, strict=True)]
    )
    panel.scope.setChecked(True)
    panel.start()
    assert panel.current_run is not None
    assert panel.copy_to_arithmetic(confirmed=True)
    for key in ("heights_m", "seismic_weights_kn"):
        assert 160 < len(target.fields[key].text()) <= 320
    for key, value in {
        "source_reference": "Synthetic explicit coefficients",
        "zone_factor_z": "0.36",
        "importance_factor_i": "1.2",
        "response_factor_r": "5",
        "spectrum_x": "2.5",
        "spectrum_y": "2.5",
        "minimum_horizontal_coefficient": "0.024",
    }.items():
        target.fields[key].setText(value)
    target.scope.setChecked(True)
    target.start()
    assert target.current_run is not None and target.last_error is None
    assert target.current_run.result.inputs.heights_m == tuple(heights)
    assert target.current_run.result.inputs.seismic_weights_kn == tuple(allocated)

    # A weight valid for the standalone form may exceed the destination's per-level bound.
    panel._set_rows([["3", "100000", "1000000", "0", "1000000", "100"]])
    panel.scope.setChecked(True)
    panel.start()
    assert (
        panel.current_run is not None
        and panel.current_run.result.total_seismic_weight_kn == 12000000
    )
    before, previous = target.values(), target.current_run
    assert not panel.copy_to_arithmetic(confirmed=True)
    assert target.values() == before and target.current_run == previous
    if panel.error_dialog is not None:
        panel.error_dialog.close()
