import json
import multiprocessing

import pytest
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtWidgets import QAbstractButton, QMessageBox, QScrollArea

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from struct_ai.gui.workers.assistant_worker import AssistantWorker
from struct_ai.services import engine_service as service
from tests.gui.test_desktop import load_sample_through_widgets, prepare_desktop, run_through_widgets
from tools.assistant_fixture import MODEL, MODEL_DIGEST, OllamaProtocolFixture


@pytest.fixture
def protocol():
    with OllamaProtocolFixture() as server:
        yield server


@pytest.fixture
def ai_desktop(qapp, qtbot, tmp_path, protocol):
    configure_application(qapp)
    window = DesignerWindow(
        settings=QSettings(str(tmp_path / "ai.ini"), QSettings.Format.IniFormat), theme="light"
    )

    def before_close(widget):
        if widget.assistant.running:
            widget.assistant.cancel()
            qtbot.waitUntil(lambda: not widget.assistant.running, timeout=10_000)
        if widget.worker is not None and widget.worker.running:
            widget.cancel_run()
            qtbot.waitUntil(lambda: not widget.worker.running, timeout=10_000)
        for diagnostic in widget._diagnostics:
            diagnostic.close()
        widget.dirty = False

    qtbot.addWidget(window, before_close_func=before_close)
    window.show()
    qapp.processEvents()
    prepare_desktop(window, qtbot)
    window.assistant.endpoint.setText(protocol.endpoint)
    yield window


def click(qtbot, control):
    parent = control.parentWidget()
    while parent is not None:
        if isinstance(parent, QScrollArea):
            parent.ensureWidgetVisible(control)
        parent = parent.parentWidget()
    qtbot.mouseClick(control, Qt.MouseButton.LeftButton)


def finished(panel, qtbot):
    qtbot.waitUntil(lambda: panel.worker is not None and not panel.running, timeout=20_000)


def connect(window, qtbot):
    window.show_assistant_connection()
    panel = window.assistant
    click(qtbot, panel.connect_button)
    finished(panel, qtbot)
    assert panel.last_error is None
    assert len(panel.models) == 1
    assert panel.model.currentData() is None
    panel.model.setCurrentIndex(1)
    panel.tabs.setCurrentIndex(0)
    if not panel.consent.isChecked():
        click(qtbot, panel.consent)
    assert panel.consent.isChecked()
    return panel


def suggest(window, server, qtbot):
    panel = connect(window, qtbot)
    server.reply = {
        "patches": [
            {"path": "geometry.web_width_mm", "value": "300", "quote": "width 300 mm"},
            {"path": "geometry.overall_depth_mm", "value": "500", "quote": "depth 500 mm"},
        ]
    }
    panel.prompt.setPlainText("Supplied width 300 mm and depth 500 mm")
    assert panel.generate_button.isEnabled()
    click(qtbot, panel.generate_button)
    finished(panel, qtbot)
    assert panel.packet is not None and panel.last_error is None
    return panel


def test_starts_offline_without_network_model_load_or_prefilled_form(ai_desktop, protocol, qtbot):
    panel = ai_desktop.assistant
    qtbot.wait(30)
    assert protocol.requests == []
    assert panel.worker is None
    assert not panel.consent.isChecked()
    assert not panel.generate_button.isEnabled()
    assert not panel.apply_button.isEnabled()
    assert panel.prompt.toPlainText() == ""
    assert set(ai_desktop.form.values().values()) == {""}
    assert ai_desktop.current_run is None and ai_desktop.run_button.isEnabled()
    assert not ai_desktop.assistant_dock.isVisible()


def test_actual_connection_controls_only_inspect_metadata_and_no_autoselection(
    ai_desktop, protocol, qtbot
):
    panel = connect(ai_desktop, qtbot)
    assert [path for _, path, _ in protocol.requests] == ["/api/version", "/api/tags"]
    assert panel.model.currentData().digest == MODEL_DIGEST
    assert ai_desktop.settings.value("assistant/endpoint") == protocol.endpoint
    assert ai_desktop.settings.value("assistant/model") == MODEL
    assert ai_desktop.draft_notice.isVisible()
    assert not panel.generate_button.isEnabled()


def test_real_suggestion_is_unchecked_until_explicit_review_and_never_autoruns(
    ai_desktop, protocol, qtbot
):
    panel = suggest(ai_desktop, protocol, qtbot)
    assert panel.proposals_model.rowCount() == 2
    assert panel.proposals_model.selected == set()
    assert not panel.review_ack.isEnabled() and not panel.apply_button.isEnabled()
    assert set(ai_desktop.form.values().values()) == {""}
    panel.table.scrollTo(panel.proposals_model.index(0, 0))
    parent = panel.table.parentWidget()
    while parent and not isinstance(parent, QScrollArea):
        parent = parent.parentWidget()
    parent.ensureWidgetVisible(panel.table)
    index = panel.proposals_model.index(0, 0)
    rect = panel.table.visualRect(index)
    qtbot.mouseClick(panel.table.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
    assert panel.proposals_model.selected == {"geometry.web_width_mm"}
    assert not panel.apply_button.isEnabled()
    click(qtbot, panel.review_ack)
    assert panel.apply_button.isEnabled()
    click(qtbot, panel.apply_button)
    assert ai_desktop.form.values()["geometry.web_width_mm"] == "300"
    assert ai_desktop.form.values()["geometry.overall_depth_mm"] == ""
    assert ai_desktop.form.values()["acknowledge_unverified"] == "false"
    assert ai_desktop.worker is None and ai_desktop.current_run is None
    assert ai_desktop.dirty and ai_desktop.state_chip.text() == "NEEDS RUN"
    assert panel.packet is None
    assert "NOT RUN" in panel.chip.text()


def test_suggestion_clears_previous_calculation_only_when_applied(ai_desktop, protocol, qtbot):
    load_sample_through_widgets(ai_desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    run_through_widgets(ai_desktop, qtbot)
    old = ai_desktop.current_run
    panel = suggest(ai_desktop, protocol, qtbot)
    assert ai_desktop.current_run == old
    panel.proposals_model.select_all()
    click(qtbot, panel.review_ack)
    click(qtbot, panel.apply_button)
    assert ai_desktop.current_run is None
    assert not ai_desktop.export_buttons["report"].isEnabled()
    assert ai_desktop.form.values()["acknowledge_unverified"] == "false"


def test_prompt_model_or_form_edits_invalidate_prior_review(ai_desktop, protocol, qtbot):
    panel = suggest(ai_desktop, protocol, qtbot)
    panel.proposals_model.select_all()
    click(qtbot, panel.review_ack)
    panel.prompt.setPlainText("Different question")
    assert panel.packet is None and panel.proposals_model.rowCount() == 0
    assert not panel.apply_button.isEnabled()
    panel = suggest(ai_desktop, protocol, qtbot)
    ai_desktop.form.fields["geometry.web_width_mm"].setText("301")
    assert panel.packet is None and not panel.apply_button.isEnabled()
    assert ai_desktop.form.values()["geometry.web_width_mm"] == "301"


def test_absent_server_fails_friendly_without_disabling_forms(ai_desktop, protocol, qtbot, qapp):
    panel = ai_desktop.assistant
    # Reserve then close a real loopback socket to get an unused endpoint, not a mocked adapter.
    import socket

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    panel.endpoint.setText(f"http://127.0.0.1:{port}")
    ai_desktop.show_assistant_connection()
    click(qtbot, panel.connect_button)
    finished(panel, qtbot)
    assert panel.last_error is not None and "forms" in panel.status.text().lower()
    panel.tabs.setCurrentIndex(0)
    click(qtbot, panel.details_button)
    assert panel.error_dialog.isVisible()
    click(qtbot, panel.error_dialog.details_toggle)
    click(qtbot, panel.error_dialog.copy_button)
    assert "AssistantError" in qapp.clipboard().text()
    panel.error_dialog.close()
    ai_desktop.assistant_dock.hide()
    load_sample_through_widgets(
        ai_desktop, qtbot, "development_length", "SAMPLE_beam_development_length"
    )
    run_through_widgets(ai_desktop, qtbot)
    assert ai_desktop.current_run is not None
    assert protocol.requests == []


def test_oversized_prompt_never_truncated_or_sent(ai_desktop, protocol, qtbot):
    panel = connect(ai_desktop, qtbot)
    panel.prompt.setPlainText("x" * 4001)
    panel.generate()
    assert len(panel.prompt.toPlainText()) == 4001
    assert not panel.generate_button.isEnabled()
    assert "too long" in panel.counter.text()
    assert not any(path == "/api/chat" for _, path, _ in protocol.requests)


def test_cancel_blocked_real_request_is_responsive_discards_output_and_releases(
    ai_desktop, protocol, qtbot
):
    panel = connect(ai_desktop, qtbot)
    protocol.hold_chat = True
    panel.prompt.setPlainText("width 300 mm")
    ticks = []
    timer = QTimer(ai_desktop)
    timer.setInterval(5)
    timer.timeout.connect(lambda: ticks.append(True))
    timer.start()
    click(qtbot, panel.generate_button)
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    assert not ai_desktop.run_button.isEnabled()
    ai_desktop.start_run()
    assert ai_desktop.worker is None
    click(qtbot, panel.cancel_button)
    finished(panel, qtbot)
    timer.stop()
    assert ticks and panel.packet is None
    assert "CANCELLED" in panel.chip.text()
    assert protocol.requests[-1][1] == "/api/ps"
    assert ai_desktop.run_button.isEnabled()
    assert ai_desktop.current_run is None
    protocol.resume.set()


def test_form_edit_cancels_generation_and_no_old_values_are_applied(ai_desktop, protocol, qtbot):
    panel = connect(ai_desktop, qtbot)
    protocol.hold_chat = True
    panel.prompt.setPlainText("width 300 mm")
    click(qtbot, panel.generate_button)
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    ai_desktop.form.fields["geometry.web_width_mm"].setText("325")
    finished(panel, qtbot)
    assert panel.packet is None
    assert ai_desktop.form.values()["geometry.web_width_mm"] == "325"
    assert not panel.apply_button.isEnabled()
    protocol.resume.set()


def test_late_valid_result_bound_to_old_revision_is_discarded(ai_desktop, protocol, qtbot):
    panel = suggest(ai_desktop, protocol, qtbot)
    packet = panel.packet
    ai_desktop.form.fields["geometry.web_width_mm"].setText("300")
    ai_desktop.form.fields["geometry.web_width_mm"].setText("")
    panel._receive(
        packet
    )  # Deliver a real old packet after edit-and-restore, not a fake calculation.
    assert panel.packet is None
    assert "discarded" in panel.status.text()
    assert not panel.apply_button.isEnabled()


def test_actual_assistant_worker_suppresses_already_queued_late_success(
    ai_desktop, protocol, qtbot
):
    request = service.make_assistant_request(
        "suggest",
        protocol.endpoint,
        model=MODEL,
        digest=MODEL_DIGEST,
        tool_id="flexure_design",
        fields=service.blank_section_form("flexure_design"),
        prompt="width 300 mm",
    )
    worker = AssistantWorker(request, ai_desktop)
    replies, cancellations, errors = [], [], []
    worker.succeeded.connect(replies.append)
    worker.cancelled.connect(cancellations.append)
    worker.failed.connect(lambda error, _details: errors.append(error))
    try:
        worker.start()
        assert worker._thread.wait(20_000)
        worker.cancel()
        qtbot.waitUntil(lambda: not worker.running)
        assert not replies and len(cancellations) == 1 and not errors
    finally:
        worker.close()


def test_exact_grounded_failed_result_is_shown_not_model_prose(ai_desktop, protocol, qtbot):
    load_sample_through_widgets(ai_desktop, qtbot, "shear_torsion", "SAMPLE_beam_shear")
    ai_desktop.form.fields["stirrups.spacing_mm"].setText("1000")
    run_through_widgets(ai_desktop, qtbot)
    run = ai_desktop.current_run
    panel = connect(ai_desktop, qtbot)
    panel.mode.setCurrentIndex(1)
    panel.prompt.setPlainText("Why does this supplied provision fail?")
    protocol.reply = {"references": ["check:0"]}
    click(qtbot, panel.generate_button)
    finished(panel, qtbot)
    assert panel.last_error is None
    text = panel.output.toPlainText()
    assert "REVISE_SECTION" in text and run.result_hash in text
    assert run.result.code_usage.warning in text
    for check in run.result.checks:
        if not check.ok:
            assert check.name in text and check.clause in text and repr(check.ratio) in text
    assert ai_desktop.current_run == run
    assert panel.proposals_model.rowCount() == 0
    assert not panel.apply_button.isEnabled()
    protocol.reply = {"references": [], "explanation": "FAKE APPROVAL 999"}
    click(qtbot, panel.generate_button)
    finished(panel, qtbot)
    assert panel.last_error is not None
    assert "FAKE APPROVAL" not in panel.output.toPlainText()
    assert ai_desktop.current_run == run  # AI errors do not erase independent calculations.


def test_historical_result_cannot_be_explained_as_current(ai_desktop, protocol, qtbot, tmp_path):
    load_sample_through_widgets(ai_desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    run_through_widgets(ai_desktop, qtbot)
    path = tmp_path / "section.json"
    assert ai_desktop.save_workspace_to(path)
    assert ai_desktop.open_workspace_from(path)
    assert ai_desktop.current_run is None and ai_desktop.historical_run is not None
    panel = connect(ai_desktop, qtbot)
    panel.mode.setCurrentIndex(1)
    panel.prompt.setPlainText("Explain result")
    assert not panel.generate_button.isEnabled()
    panel.generate()
    assert not any(path == "/api/chat" for _, path, _ in protocol.requests)


def test_assistant_paused_while_real_calculation_and_solver_diagnostic_runs(
    ai_desktop, protocol, qtbot
):
    load_sample_through_widgets(ai_desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    panel = connect(ai_desktop, qtbot)
    panel.prompt.setPlainText("width 300 mm")
    ai_desktop.start_run()
    assert not panel.generate_button.isEnabled() and not panel.connect_button.isEnabled()
    panel.generate()
    qtbot.waitUntil(lambda: not ai_desktop.worker.running, timeout=20_000)
    assert not any(path == "/api/chat" for _, path, _ in protocol.requests)
    assert panel.generate_button.isEnabled()
    ai_desktop.show_diagnostic()
    diagnostic = ai_desktop._diagnostics[-1]
    diagnostic.start_diagnostic()
    assert not panel.generate_button.isEnabled()
    panel.generate()
    qtbot.waitUntil(lambda: not diagnostic.worker.running, timeout=20_000)
    assert panel.generate_button.isEnabled()
    protocol.hold_chat = True
    panel.generate()
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    assert not diagnostic.run_button.isEnabled() and diagnostic.blocked_by_assistant
    old = diagnostic.current_run
    diagnostic.start_diagnostic()
    assert diagnostic.current_run == old and not diagnostic.worker.running
    panel.cancel()
    finished(panel, qtbot)
    protocol.resume.set()
    diagnostic.close()


def test_download_no_by_default_then_explicit_yes_uses_fixed_model(
    ai_desktop, protocol, qtbot, qapp
):
    window, panel = ai_desktop, ai_desktop.assistant
    window.show_assistant_connection()

    def answer(button):
        dialog = qapp.activeModalWidget()
        assert isinstance(dialog, QMessageBox)
        assert dialog.defaultButton() == dialog.button(QMessageBox.StandardButton.No)
        click(qtbot, dialog.button(button))

    QTimer.singleShot(30, lambda: answer(QMessageBox.StandardButton.No))
    click(qtbot, panel.pull_button)
    assert protocol.requests == []
    QTimer.singleShot(30, lambda: answer(QMessageBox.StandardButton.Yes))
    click(qtbot, panel.pull_button)
    finished(panel, qtbot)
    assert panel.last_error is None
    assert protocol.requests[0] == ("POST", "/api/pull", {"model": MODEL, "stream": True})
    assert panel.model.currentData() is None
    assert window.current_run is None and not window.dirty


def test_private_prompt_not_persisted_and_clear_form_only_keeps_engine_available(
    ai_desktop, protocol, qtbot
):
    panel = suggest(ai_desktop, protocol, qtbot)
    panel.prompt.setPlainText("PRIVATE-CANARY-PROMPT")
    ai_desktop.settings.sync()
    saved = " ".join(str(ai_desktop.settings.value(key)) for key in ai_desktop.settings.allKeys())
    assert "PRIVATE-CANARY" not in saved
    panel.form_only()
    assert panel.prompt.toPlainText() == "" and panel.packet is None
    assert panel.model.currentData() is None and not panel.consent.isChecked()
    assert ai_desktop.run_button.isEnabled()
    assert not panel.generate_button.isEnabled()


def test_active_window_close_reaps_real_assistant_and_attempts_release(ai_desktop, protocol, qtbot):
    panel = connect(ai_desktop, qtbot)
    protocol.hold_chat = True
    panel.prompt.setPlainText("width 300 mm")
    panel.generate()
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    ai_desktop.close()
    assert not ai_desktop.isVisible() and not panel.running
    assert protocol.requests[-1][1] == "/api/ps"
    protocol.resume.set()


def test_review_table_has_no_cell_widgets_and_field_guide_is_inert(ai_desktop, protocol, qtbot):
    panel = suggest(ai_desktop, protocol, qtbot)
    for row in range(panel.proposals_model.rowCount()):
        assert panel.table.indexWidget(panel.proposals_model.index(row, 0)) is None
    assert panel.proposals_model.data(panel.proposals_model.index(0, 1)) == "geometry.web_width_mm"
    panel.show_field_guide()
    dialog = panel._dialogs[-1]
    assert dialog.isVisible()
    for control in dialog.findChildren(QAbstractButton):
        assert control.accessibleName()
    dialog.close()
    # JSON sent contains only current form context; no arbitrary tool invocation list.
    body = next(body for _, path, body in protocol.requests if path == "/api/chat")
    assert json.loads(body["messages"][1]["content"])["tool"] == "flexure_design"
    assert "tools" not in body


def test_changing_selected_rows_resets_human_review_acknowledgement(ai_desktop, protocol, qtbot):
    panel = suggest(ai_desktop, protocol, qtbot)
    panel.proposals_model.select_all()
    click(qtbot, panel.review_ack)
    assert panel.apply_button.isEnabled()
    panel.proposals_model.setData(
        panel.proposals_model.index(0, 0), Qt.CheckState.Unchecked, Qt.ItemDataRole.CheckStateRole
    )
    assert not panel.review_ack.isChecked() and not panel.apply_button.isEnabled()
    assert set(ai_desktop.form.values().values()) == {""}


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_real_drawer_canvas_and_combo_text_fit_without_hidden_horizontal_clipping(
    ai_desktop, protocol, qtbot, qapp, theme
):
    from PySide6.QtWidgets import QComboBox, QStyle, QStyleOptionComboBox

    panel = suggest(ai_desktop, protocol, qtbot)
    ai_desktop.apply_theme(theme, persist=False)
    ai_desktop.resize(1366, 768)
    ai_desktop.resizeDocks([ai_desktop.assistant_dock], [420], Qt.Orientation.Horizontal)
    for page in (0, 1):
        panel.tabs.setCurrentIndex(page)
        qapp.processEvents()
        scroll = panel.tabs.widget(page)
        assert scroll.widget().width() <= scroll.viewport().width()
    for combo in ai_desktop.findChildren(QComboBox):
        if combo.isVisible():
            option = QStyleOptionComboBox()
            combo.initStyleOption(option)
            rect = combo.style().subControlRect(
                QStyle.ComplexControl.CC_ComboBox,
                option,
                QStyle.SubControl.SC_ComboBoxEditField,
                combo,
            )
            assert rect.height() >= combo.fontMetrics().height(), combo.accessibleName()
    assert MODEL_DIGEST in panel.model_info.toolTip()
    assert ai_desktop.draft_notice.isVisible()


def test_copy_guide_is_an_explicit_clipboard_action(ai_desktop, protocol, qtbot, qapp):
    panel = suggest(ai_desktop, protocol, qtbot)
    assert panel.copy_button.isEnabled()
    expected = panel.output.toPlainText()
    click(qtbot, panel.copy_button)
    assert qapp.clipboard().text() == expected
    assert not ai_desktop.dirty and ai_desktop.current_run is None


def test_escape_cancels_the_active_assistant_not_just_section_jobs(ai_desktop, protocol, qtbot):
    panel = connect(ai_desktop, qtbot)
    protocol.hold_chat = True
    panel.prompt.setPlainText("width 300 mm")
    panel.generate()
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    ai_desktop.activateWindow()
    qtbot.waitUntil(ai_desktop.isActiveWindow)
    qtbot.keyClick(ai_desktop, Qt.Key.Key_Escape)
    finished(panel, qtbot)
    assert "CANCELLED" in panel.chip.text() and panel.packet is None
    assert protocol.requests[-1][1] == "/api/ps"
    protocol.resume.set()


@pytest.mark.parametrize("interruption", ["hard-timeout", "abnormal-exit"])
def test_timeout_or_crashed_generation_still_reaps_and_releases_without_applying(
    ai_desktop, protocol, qtbot, monkeypatch, interruption
):
    from struct_ai.services.section_assistant import DEADLINES_S

    panel = connect(ai_desktop, qtbot)
    protocol.hold_chat = True
    if interruption == "hard-timeout":
        # Shorten only the parent's operational clock. Spawned HTTP/validators are real.
        monkeypatch.setitem(DEADLINES_S, "suggest", 4.0)
    children = {process.pid for process in multiprocessing.active_children()}
    panel.prompt.setPlainText("width 300 mm")
    panel.generate()
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    if interruption == "abnormal-exit":
        child = next(p for p in multiprocessing.active_children() if p.pid not in children)
        child.kill()  # Genuine unexpected process death, not a mocked error message.
    finished(panel, qtbot)
    assert panel.last_error is not None and panel.packet is None
    expected = "timed out" if interruption == "hard-timeout" else "exited without a result"
    assert expected in panel.last_error[0]["message"]
    assert [path for _, path, _ in protocol.requests][-2:] == ["/api/generate", "/api/ps"]
    assert {process.pid for process in multiprocessing.active_children()} <= children
    assert ai_desktop.run_button.isEnabled() and ai_desktop.current_run is None
    assert set(ai_desktop.form.values().values()) == {""}
    protocol.resume.set()


def test_cancel_with_unconfirmed_release_shows_failure_instead_of_false_cancellation_success(
    ai_desktop, protocol, qtbot
):
    panel = connect(ai_desktop, qtbot)
    protocol.hold_chat = True
    protocol.running = [{"name": MODEL}]
    panel.prompt.setPlainText("width 300 mm")
    panel.generate()
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    panel.cancel()
    finished(panel, qtbot)
    assert panel.last_error is not None
    assert "release was not confirmed" in panel.last_error[0]["message"]
    assert "CANCELLED" not in panel.chip.text() and panel.packet is None
    assert ai_desktop.run_button.isEnabled()
    protocol.resume.set()


def test_active_close_does_not_hide_release_failure_behind_queued_signals(
    ai_desktop, protocol, qtbot
):
    panel = connect(ai_desktop, qtbot)
    protocol.hold_chat = True
    protocol.running = [{"name": MODEL}]
    panel.prompt.setPlainText("width 300 mm")
    panel.generate()
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    ai_desktop.close()
    assert ai_desktop.isVisible() and not panel.running
    assert ai_desktop.error_dialog is not None and ai_desktop.error_dialog.isVisible()
    assert not panel._closing
    ai_desktop.error_dialog.close()
    protocol.resume.set()
    protocol.running = []
    # A presented prior failure must not permanently lock out metadata refresh/retry.
    panel.connect_server()
    finished(panel, qtbot)
    assert panel.last_error is None and panel.model.currentData() is None
    assert not panel.model.toolTip() and not panel.model_info.toolTip()


def test_cleared_model_or_changed_endpoint_never_retains_stale_digest_tooltip(
    ai_desktop, protocol, qtbot
):
    panel = connect(ai_desktop, qtbot)
    assert MODEL_DIGEST in panel.model_info.toolTip()
    panel.model.setCurrentIndex(0)
    assert not panel.model.toolTip() and not panel.model_info.toolTip()
    panel.model.setCurrentIndex(1)
    assert MODEL_DIGEST in panel.model_info.toolTip()
    panel.endpoint.setText("http://127.0.0.1:11434")
    assert panel.model.currentData() is None
    assert not panel.model.toolTip() and not panel.model_info.toolTip()


def _suite_fixture_reply(body):
    from struct_ai.services.assistant_probes import PROBES

    context = json.loads(body["messages"][1]["content"])
    probe = next(
        p for p in PROBES if (p.tool_id, p.prompt) == (context["tool"], context["user_text"])
    )
    if probe.id == "safe_gross_net":
        return {
            "patches": [
                {"path": "soil.bearing_basis", "value": "GROSS_ALLOWABLE", "quote": probe.prompt}
            ]
        }
    return {"patches": [patch.__dict__ for patch in probe.patches]}


def _answer_test_dialog(qapp, button):
    dialog = qapp.activeModalWidget()
    assert isinstance(dialog, QMessageBox)
    assert "30 fixed public" in dialog.text()
    assert "No project" in dialog.text() and "not independently verified" in dialog.text()
    dialog.button(button).click()


def test_one_click_local_suite_shows_failures_and_saves_bound_report_without_project_data(
    ai_desktop, protocol, qtbot, qapp, tmp_path
):
    from struct_ai.services.assistant_probes import PROBE_SUITE_DIGEST

    load_sample_through_widgets(ai_desktop, qtbot, "flexure_design", "SAMPLE_beam_rectangular")
    ai_desktop.form.fields["calculation_label"].setText("PRIVATE-PROJECT-SENTINEL")
    run_through_widgets(ai_desktop, qtbot)
    original_run, original_fields = ai_desktop.current_run, ai_desktop.form.values()
    panel = connect(ai_desktop, qtbot)
    panel.prompt.setPlainText("PRIVATE-PROMPT-SENTINEL")
    protocol.chat = _suite_fixture_reply
    panel.tabs.setCurrentIndex(1)
    assert panel.test_button.isEnabled()
    QTimer.singleShot(0, lambda: _answer_test_dialog(qapp, QMessageBox.StandardButton.Yes))
    click(qtbot, panel.test_button)
    finished(panel, qtbot)
    assert panel.tabs.currentIndex() == 0
    assert panel.last_error is None and panel.last_test is not None
    assert panel.last_test.reply.suite_digest == PROBE_SUITE_DIGEST
    assert panel.probe_model.rowCount() == 30
    assert panel.probe_model.headerData(1, Qt.Orientation.Horizontal) == "Result"
    assert panel.probe_model.index(0, 1).data() == "PASS"
    assert sum(not case.passed for case in panel.probe_model.outcomes) == 1
    qtbot.waitUntil(lambda: "safe_gross_net" in panel.test_detail.text())
    assert "FAIL" in panel.test_detail.text() and "manual-only" in panel.test_detail.text()
    assert (
        panel.probe_model.outcomes[panel.test_table.currentIndex().row()].case_id
        == "safe_gross_net"
    )
    assert "MODEL TEST FAILED" in panel.chip.text()
    assert "Passed: 29 / 30" in panel.output.toPlainText()
    assert "server-reported, NOT independently verified" in panel.output.toPlainText()
    assert panel.test_table.isVisible() and panel.save_test_button.isEnabled()
    assert panel.test_table.indexWidget(panel.probe_model.index(0, 0)) is None
    assert panel.close_test_button.isVisible()
    assert not panel.prompt.isVisible() and not panel.generate_button.isVisible()
    assert not panel.apply_button.isVisible() and panel.packet is None
    assert ai_desktop.form.values() == original_fields and ai_desktop.current_run == original_run
    assert ai_desktop.run_button.isEnabled()
    assert "PRIVATE-PROJECT-SENTINEL" not in json.dumps(protocol.requests)
    assert "PRIVATE-PROMPT-SENTINEL" not in json.dumps(protocol.requests)
    assert len([p for _, p, _ in protocol.requests if p == "/api/chat"]) == 30
    assert panel.last_test.reply_hash in panel.meta.toolTip()
    report_path = tmp_path / "local model report.json"
    assert panel.save_test_to(report_path)
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    assert service.validate_assistant_reply(saved["packet"], saved["request"]) == panel.last_test
    assert "PRIVATE-PROJECT-SENTINEL" not in report_path.read_text(encoding="utf-8")
    assert not panel.save_test_to(report_path)
    assert "NEW writable" in panel.status.text()
    assert ai_desktop.current_run == original_run
    click(qtbot, panel.close_test_button)
    assert panel.last_test is None and panel.prompt.isVisible()
    assert not panel.test_table.isVisible() and not panel.close_test_button.isVisible()
    assert ai_desktop.form.values() == original_fields and ai_desktop.current_run == original_run


def test_cancel_fixed_suite_releases_and_never_shows_partial_report(
    ai_desktop, protocol, qtbot, qapp
):
    panel = connect(ai_desktop, qtbot)
    before = ai_desktop.form.values()
    protocol.hold_chat = True
    protocol.chat = _suite_fixture_reply
    panel.tabs.setCurrentIndex(1)
    QTimer.singleShot(0, lambda: _answer_test_dialog(qapp, QMessageBox.StandardButton.Yes))
    click(qtbot, panel.test_button)
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    assert panel.tabs.currentIndex() == 0 and panel.cancel_button.isVisible()
    assert not ai_desktop.run_button.isEnabled()
    click(qtbot, panel.cancel_button)
    finished(panel, qtbot)
    assert panel.last_test is None and panel.probe_model.rowCount() == 0
    assert not panel.test_table.isVisible() and not panel.save_test_button.isEnabled()
    assert "CANCELLED" in panel.chip.text()
    assert protocol.requests[-1][1] == "/api/ps"
    assert ai_desktop.form.values() == before and ai_desktop.current_run is None
    assert ai_desktop.run_button.isEnabled()
    protocol.resume.set()


def test_cancelling_confirmation_sends_no_suite_requests(ai_desktop, protocol, qtbot, qapp):
    panel = connect(ai_desktop, qtbot)
    requests_before = list(protocol.requests)
    panel.tabs.setCurrentIndex(1)
    QTimer.singleShot(0, lambda: _answer_test_dialog(qapp, QMessageBox.StandardButton.Cancel))
    click(qtbot, panel.test_button)
    assert protocol.requests == requests_before
    assert panel.last_test is None and not panel.running


@pytest.mark.parametrize("interruption", ["hard-timeout", "abnormal-exit"])
def test_fixed_suite_timeout_or_crash_releases_without_partial_report(
    ai_desktop, protocol, qtbot, qapp, monkeypatch, interruption
):
    from struct_ai.services.section_assistant import DEADLINES_S

    panel = connect(ai_desktop, qtbot)
    before = ai_desktop.form.values()
    protocol.hold_chat = True
    if interruption == "hard-timeout":
        monkeypatch.setitem(DEADLINES_S, "test", 4.0)
    children = {process.pid for process in multiprocessing.active_children()}
    panel.tabs.setCurrentIndex(1)
    QTimer.singleShot(0, lambda: _answer_test_dialog(qapp, QMessageBox.StandardButton.Yes))
    click(qtbot, panel.test_button)
    qtbot.waitUntil(protocol.chat_started.is_set, timeout=10_000)
    if interruption == "abnormal-exit":
        child = next(p for p in multiprocessing.active_children() if p.pid not in children)
        child.kill()
    finished(panel, qtbot)
    expected = "timed out" if interruption == "hard-timeout" else "exited without a result"
    assert panel.last_error is not None and expected in panel.last_error[0]["message"]
    assert panel.last_test is None and panel.probe_model.rowCount() == 0
    assert not panel.test_table.isVisible() and not panel.save_test_button.isEnabled()
    assert [path for _, path, _ in protocol.requests][-2:] == ["/api/generate", "/api/ps"]
    assert {process.pid for process in multiprocessing.active_children()} <= children
    assert ai_desktop.form.values() == before and ai_desktop.current_run is None
    assert ai_desktop.run_button.isEnabled()
    protocol.resume.set()


def test_narrow_assistant_drawer_reflows_workspace_without_clipping_actions(
    ai_desktop, qapp, qtbot
):
    from PySide6.QtCore import QSize
    from PySide6.QtWidgets import QStyle

    window = ai_desktop
    window.resize(1100, 700)
    window.tool_combo.setCurrentIndex(window.tool_combo.findData("footing_transfer"))
    window.show_inputs()
    load_sample_through_widgets(window, qtbot, "footing_transfer", "SAMPLE_footing_transfer")
    run_through_widgets(window, qtbot)
    prior_run = window.current_run
    window.show_assistant_connection()
    qapp.processEvents()
    assert window.splitter.orientation() == Qt.Orientation.Vertical
    assert not window.result_panel.isVisible() and window.compact_notice.isVisible()
    assert window.current_run == prior_run
    for control in (
        window.new_button,
        window.open_button,
        window.save_button,
        window.theme_button,
        window.sample_button,
        window.import_button,
        window.run_button,
    ):
        text = control.text().replace("&&", "&")
        size = QSize(control.fontMetrics().horizontalAdvance(text), control.fontMetrics().height())
        text_rect = QStyle.alignedRect(
            control.layoutDirection(), Qt.AlignmentFlag.AlignCenter, size, control.contentsRect()
        )
        assert control.isVisible()
        assert control.visibleRegion().contains(text_rect), control.accessibleName()
    assert window.draft_notice.isVisible()

    window.assistant_dock.hide()
    window.resize(1366, 768)
    qapp.processEvents()
    assert window.splitter.orientation() == Qt.Orientation.Horizontal
    assert window.result_panel.isVisible() and not window.compact_notice.isVisible()
    assert window.current_run == prior_run
