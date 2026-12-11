import pytest
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QMessageBox

from struct_ai.gui.app import configure_application
from struct_ai.gui.desktop_window import DesignerWindow
from tests.pdf_layout_fixtures import sample_pdf
from tools.assistant_fixture import MODEL, OllamaProtocolFixture


@pytest.fixture
def desktop(qapp, qtbot, tmp_path):
    configure_application(qapp)
    window = DesignerWindow(
        settings=QSettings(str(tmp_path / "pdf.ini"), QSettings.Format.IniFormat), theme="light"
    )

    def cleanup(widget):
        if widget.building_intake.running:
            widget.building_intake.cancel()
            qtbot.waitUntil(lambda: not widget.building_intake.running, timeout=12_000)
        if widget.assistant.running:
            widget.assistant.cancel()
            qtbot.waitUntil(lambda: not widget.assistant.running, timeout=12_000)
        widget.dirty = False
        widget.building_intake._dirty = False

    qtbot.addWidget(window, before_close_func=cleanup)
    window.show()
    qtbot.waitUntil(lambda: window.acknowledgement_dialog is not None)
    window.ack_checkbox.click()
    window.ack_continue.click()
    assert window.acknowledged
    window.toggle_project_intake()
    assert not window.intake_card.isHidden()
    return window


def load(panel, qtbot, path, number=1, **kwargs):
    panel.inspect_path(path, number, **kwargs)
    qtbot.waitUntil(lambda: panel.worker is not None and not panel.running, timeout=15_000)


def connect(window, qtbot, server):
    window.show_assistant_connection()
    assistant = window.assistant
    assistant.endpoint.setText(server.endpoint)
    assistant.connect_button.click()
    qtbot.waitUntil(lambda: assistant.worker is not None and not assistant.running, timeout=15_000)
    assert assistant.last_error is None
    assert assistant.model.count() == 2
    assistant.model.setCurrentIndex(1)
    assert assistant.model.currentData().name == MODEL
    window.assistant_dock.hide()


def test_local_preview_consent_review_manual_facts_save_and_exact_reattachment(
    desktop, qtbot, tmp_path
):
    panel = desktop.building_intake
    assert panel.tabs.currentIndex() == 0
    assert not any(panel.values().values()) and panel.page is None
    assert not panel.build_button.isEnabled()
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(sample_pdf())
    with OllamaProtocolFixture() as server:
        server.show["capabilities"] = ["completion", "vision"]
        server.reply = {
            "observations": [{"category": "column_label", "text": "C1", "location": "top"}],
            "uncertainties": ["Scale unknown"],
        }
        connect(desktop, qtbot, server)
        panel.tabs.setCurrentIndex(1)
        load(panel, qtbot, path)
        assert panel.page.page.page_count == 2
        assert "C1" in panel.text.toPlainText()
        assert not panel.consent.isChecked() and not panel.observe_button.isEnabled()
        assert not any(route == "/api/chat" for _, route, _ in server.requests)
        panel.consent.click()
        assert panel.observe_button.isEnabled()
        panel.observe_button.click()
        qtbot.waitUntil(lambda: not panel.running, timeout=15_000)
        assert panel.review is not None and "UNTRUSTED" in panel.observations.toPlainText()
        assert not any(panel.values().values()) and desktop.current_run is None
        panel.page_number.setValue(2)
        assert not panel.consent.isChecked() and panel.review is None
        assert not panel.observe_button.isEnabled()
        panel.load_page_button.click()
        qtbot.waitUntil(lambda: not panel.running, timeout=15_000)
        assert panel.page.page.page_number == 2 and "C2" in panel.text.toPlainText()
        panel.fields["project_name"].setText("Synthetic intake")
        panel.show_review()
        assert "not implemented" in panel.blockers.toPlainText()
        assert not panel.build_button.isEnabled()
        destination = tmp_path / "saved.intake.json"
        assert panel.save_to(destination) and not panel.dirty
        assert "C2 400" not in destination.read_text()
        panel.fields["project_name"].setText("unsaved")
        assert panel.open_from(destination, confirmed=True)
        assert panel.fields["project_name"].text() == "Synthetic intake"
        assert panel.page is None and panel.review is None and not panel.dirty
        other = tmp_path / "different.pdf"
        other.write_bytes(sample_pdf(1))
        load(panel, qtbot, other)
        assert panel.page is None and panel.last_error is not None and not panel.dirty
        load(panel, qtbot, path)
        assert panel.page is not None and not panel.dirty
        assert not panel.consent.isChecked() and not panel.build_button.isEnabled()


def test_replacement_defaults_no_and_failed_replace_preserves_reference(
    desktop, qtbot, tmp_path, monkeypatch
):
    panel = desktop.building_intake
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(sample_pdf())
    load(panel, qtbot, path)
    previous = panel.reference
    panel.fields["location"].setText("human-entered site")
    questions = []

    def no(title, text, buttons):
        questions.append((title, text, buttons))
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(panel, "_question", no)
    panel.replace_pdf()
    assert questions and "recheck" in questions[0][1]
    assert panel.reference == previous and panel.fields["location"].text() == "human-entered site"
    bad = tmp_path / "bad.pdf"
    bad.write_text("not a pdf")
    load(panel, qtbot, bad, replace=True)
    assert panel.reference == previous and panel.page is not None
    assert panel.fields["location"].text() == "human-entered site"
    assert panel.last_error is not None and panel.review is None
    replacement = tmp_path / "replacement.pdf"
    replacement.write_bytes(sample_pdf(1))
    load(panel, qtbot, replacement, replace=True)
    assert panel.reference != previous and panel.dirty
    assert panel.fields["location"].text() == "human-entered site"


def test_busy_cancel_releases_model_and_blocks_other_tasks(desktop, qtbot, tmp_path):
    panel = desktop.building_intake
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(sample_pdf())
    with OllamaProtocolFixture() as server:
        server.show["capabilities"] = ["completion", "vision"]
        server.hold_chat = True
        connect(desktop, qtbot, server)
        panel.tabs.setCurrentIndex(1)
        load(panel, qtbot, path)
        panel.consent.click()
        panel.observe_button.click()
        qtbot.waitUntil(server.chat_started.is_set, timeout=15_000)
        assert panel.running and not desktop.run_button.isEnabled()
        assert desktop.ai_state.text() == "LOCAL PDF TASK"
        assert not desktop.assistant.connect_button.isEnabled()
        assert "PDF review" in desktop.assistant.status.text()
        assert "No model is requested" not in desktop.assistant.status.text()
        desktop.start_run()
        assert desktop.worker is None
        panel.cancel()
        qtbot.waitUntil(lambda: not panel.running, timeout=15_000)
        assert panel.review is None and desktop.current_run is None
        assert not panel.consent.isChecked()
        assert any(route == "/api/generate" for _, route, _ in server.requests)
        assert any(route == "/api/ps" for _, route, _ in server.requests)
        assert desktop.run_button.isEnabled() and desktop.ai_state.text() == "LOCAL AI OPTIONAL"


def test_preview_fit_zoom_and_narrow_dock(desktop, qtbot, qapp, tmp_path):
    panel = desktop.building_intake
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(sample_pdf())
    panel.tabs.setCurrentIndex(1)
    load(panel, qtbot, path)
    desktop.resize(1100, 700)
    desktop.show_assistant_connection()
    qapp.processEvents()
    qtbot.wait(100)
    assert panel.preview.fit and panel.preview.original is not None
    assert panel.preview.horizontalScrollBar().maximum() == 0
    panel.zoom.setCurrentIndex(1)
    qapp.processEvents()
    assert not panel.preview.fit
    assert panel.preview.image.pixmap().size() == panel.preview.original.size()
    panel.zoom.setCurrentIndex(0)
    qapp.processEvents()
    assert panel.preview.horizontalScrollBar().maximum() == 0


def test_unsaved_intake_close_is_not_silent(desktop, monkeypatch):
    panel = desktop.building_intake
    panel.fields["project_name"].setText("unsaved")
    monkeypatch.setattr(panel, "_question", lambda *_: QMessageBox.StandardButton.Cancel)
    assert not desktop.close()
    assert panel.dirty and desktop.isVisible()
    monkeypatch.setattr(panel, "_question", lambda *_: QMessageBox.StandardButton.Discard)
    assert desktop.close()


def test_optional_vision_download_is_explicit_default_no_and_never_autoselects(
    desktop, qtbot, qapp
):
    from struct_ai.services.assistant_models import VISION_CANDIDATE_MODEL

    assistant = desktop.assistant
    desktop.show_assistant_connection()
    with OllamaProtocolFixture() as server:
        server.models[0]["name"] = VISION_CANDIDATE_MODEL
        server.models[0]["model"] = VISION_CANDIDATE_MODEL
        server.show["capabilities"] = ["completion", "vision"]
        assistant.endpoint.setText(server.endpoint)
        defaults = []

        def decline():
            modal = qapp.activeModalWidget()
            assert isinstance(modal, QMessageBox)
            defaults.append(modal.standardButton(modal.defaultButton()))
            modal.done(QMessageBox.StandardButton.No)

        QTimer.singleShot(0, decline)
        assistant.vision_pull_button.click()
        assert defaults == [QMessageBox.StandardButton.No]
        assert server.requests == []

        def approve():
            modal = qapp.activeModalWidget()
            assert isinstance(modal, QMessageBox)
            modal.done(QMessageBox.StandardButton.Yes)

        QTimer.singleShot(0, approve)
        assistant.vision_pull_button.click()
        qtbot.waitUntil(
            lambda: assistant.worker is not None and not assistant.running, timeout=15_000
        )
        assert assistant.last_error is None
        assert assistant.model.currentData() is None
        assert server.requests[0][1:] == (
            "/api/pull",
            {"model": VISION_CANDIDATE_MODEL, "stream": True},
        )
        assert not any(route == "/api/chat" for _, route, _ in server.requests)


def test_model_or_endpoint_change_clears_page_consent(desktop, qtbot, tmp_path):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(sample_pdf())
    panel = desktop.building_intake
    with OllamaProtocolFixture() as server:
        server.show["capabilities"] = ["completion", "vision"]
        connect(desktop, qtbot, server)
        panel.tabs.setCurrentIndex(1)
        load(panel, qtbot, path)
        panel.consent.click()
        assert panel.consent.isChecked()
        desktop.assistant.model.setCurrentIndex(0)
        assert not panel.consent.isChecked() and not panel.observe_button.isEnabled()
        desktop.assistant.model.setCurrentIndex(1)
        panel.consent.click()
        assert panel.consent.isChecked()
        desktop.assistant.endpoint.setText("http://localhost:11434")
        assert not panel.consent.isChecked() and not panel.observe_button.isEnabled()


def test_diagnostic_startup_blocks_other_windows_and_pdf_until_cleanup(desktop, qtbot, tmp_path):
    """Exercise the real diagnostic worker and multiple pre-opened windows, not a stub."""
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(sample_pdf())
    desktop.show_diagnostic()
    desktop.show_diagnostic()
    first, second = desktop._diagnostics[-2:]
    first.start_diagnostic()
    assert first.task_running
    assert not first.run_button.isEnabled() and not second.run_button.isEnabled()
    assert second.blocked_by_assistant
    assert not desktop.run_button.isEnabled() and not desktop.diagnostic_button.isEnabled()
    assert not desktop.assistant.connect_button.isEnabled()
    assert not desktop.building_intake.choose_button.isEnabled()
    second.start_diagnostic()
    desktop.start_run()
    desktop.building_intake.inspect_path(path, 1)
    desktop.show_diagnostic()
    assert second.worker is None and desktop.worker is None
    assert desktop.building_intake.worker is None and len(desktop._diagnostics) == 2
    first.cancel_diagnostic()
    qtbot.waitUntil(lambda: not first.task_running, timeout=15_000)
    assert second.run_button.isEnabled() and desktop.building_intake.choose_button.isEnabled()
    second.start_diagnostic()
    assert second.task_running and first.blocked_by_assistant
    second.cancel_diagnostic()
    qtbot.waitUntil(lambda: not second.task_running, timeout=15_000)
    first.close()
    second.close()


@pytest.mark.parametrize("failing_part", ["assistant", "diagnostic"])
def test_failed_main_shutdown_restores_intake_controls_and_preserves_draft(
    desktop, tmp_path, monkeypatch, failing_part
):
    panel = desktop.building_intake
    panel.fields["project_name"].setText("Retain this draft")
    monkeypatch.setattr(panel, "confirm_discard", lambda: True)
    if failing_part == "assistant":
        original = desktop.assistant.shutdown

        def fail():
            raise RuntimeError("simulated assistant cleanup failure")

        monkeypatch.setattr(desktop.assistant, "shutdown", fail)
    else:
        desktop.show_diagnostic()
        diagnostic = desktop._diagnostics[-1]
        original = diagnostic.close
        monkeypatch.setattr(diagnostic, "close", lambda: False)
    assert not desktop.close()
    assert desktop.isVisible() and desktop.error_dialog is not None
    assert not panel._closing and not desktop.assistant._closing
    assert panel.fields["project_name"].isEnabled()
    assert panel.fields["project_name"].text() == "Retain this draft" and panel.dirty
    assert panel.save_to(tmp_path / "recovered.intake.json")
    if failing_part == "assistant":
        monkeypatch.setattr(desktop.assistant, "shutdown", original)
    else:
        monkeypatch.setattr(diagnostic, "close", original)
    desktop.error_dialog.close()


def test_unconfirmed_model_release_is_error_and_never_publishes_observations(
    desktop, qtbot, tmp_path
):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(sample_pdf())
    panel = desktop.building_intake
    with OllamaProtocolFixture() as server:
        server.show["capabilities"] = ["completion", "vision"]
        server.reply = {
            "observations": [{"category": "column_label", "text": "C1", "location": "top"}],
            "uncertainties": [],
        }
        server.running = [{"name": MODEL}]
        connect(desktop, qtbot, server)
        panel.tabs.setCurrentIndex(1)
        load(panel, qtbot, path)
        panel.consent.click()
        panel.observe_button.click()
        qtbot.waitUntil(lambda: not panel.running, timeout=15_000)
        assert panel.last_error is not None
        assert "release" in panel.last_error[0]["message"].lower()
        assert panel.review is None and not panel.observations.toPlainText()
        assert not any(panel.values().values()) and desktop.current_run is None
        assert panel.choose_button.isEnabled() and not panel.build_button.isEnabled()
        assert any(route == "/api/chat" for _, route, _ in server.requests)
        assert any(route == "/api/ps" for _, route, _ in server.requests)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_pdf_page_number_paints_readable_theme_pixels(desktop, qtbot, qapp, tmp_path, theme):
    from PySide6.QtGui import QColor

    from struct_ai.gui.theme.tokens import PALETTES, contrast_ratio

    path = tmp_path / "synthetic.pdf"
    path.write_bytes(sample_pdf())
    panel = desktop.building_intake
    panel.tabs.setCurrentIndex(1)
    load(panel, qtbot, path)
    desktop.apply_theme(theme, persist=False)
    qapp.processEvents()
    image = panel.page_number.grab().toImage()
    colors = PALETTES[theme]
    assert image.pixelColor(image.width() // 2, image.height() // 2) == QColor(colors.background)
    assert contrast_ratio(colors.text, colors.background) >= 4.5
    assert any(
        contrast_ratio(image.pixelColor(x, y).name(), colors.background) >= 4.5
        for x in range(8, min(45, image.width() - 30))
        for y in range(3, image.height() - 3)
    ), "The selected page number did not paint with a contrasting foreground"
    panel.page_number.setValue(2)
    assert panel.page_number.value() == 2


def test_optional_vision_download_action_fits_narrow_connection_dock(desktop, qapp):
    desktop.resize(1100, 700)
    desktop.show_assistant_connection()
    panel = desktop.assistant
    scroll = panel.tabs.widget(1)
    scroll.ensureWidgetVisible(panel.vision_pull_button)
    qapp.processEvents()
    control = panel.vision_pull_button
    assert control.isVisible()
    assert control.contentsRect().width() >= control.fontMetrics().horizontalAdvance(control.text())
    assert scroll.widget().width() <= scroll.viewport().width()
