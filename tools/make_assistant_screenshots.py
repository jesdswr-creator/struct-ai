"""
Capture actual assistant widgets and SAMPLE/service state; protocol fixture is NOT a live model.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> int:
    """Exercise real UI/processes then grab light/dark normal/scaled controls. Units: logical px."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("docs/screenshots/assistant"))
    parser.add_argument("--scale", choices=("1", "1.25", "1.5"), default="1")
    parser.add_argument("--sizes", default="1366x768,1920x1080")
    args = parser.parse_args()
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QT_SCALE_FACTOR"] = args.scale

    from PySide6.QtCore import QSettings, Qt
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication, QComboBox, QPushButton, QStyle, QStyleOptionComboBox

    from struct_ai.gui.app import configure_application
    from struct_ai.gui.assistant_smoke import require, wait_for
    from struct_ai.gui.desktop_window import DesignerWindow
    from struct_ai.services import engine_service
    from tools.assistant_fixture import OllamaProtocolFixture
    from tools.smoke_assistant import configure_fixture
    from tools.smoke_frozen import file_sha256

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication([])
    configure_application(app)
    args.output.mkdir(parents=True, exist_ok=True)
    captures = []

    def capture(window: DesignerWindow, theme: str, dimensions: str, state: str) -> None:
        app.processEvents()
        clipped = []
        for control in window.findChildren(QPushButton):
            if (
                control.isVisible()
                and control.contentsRect().width()
                < control.fontMetrics().horizontalAdvance(control.text().replace("&&", "&"))
            ):
                clipped.append(control.accessibleName())
        for combo in window.findChildren(QComboBox):
            if combo.isVisible():
                option = QStyleOptionComboBox()
                combo.initStyleOption(option)
                text_rect = combo.style().subControlRect(
                    QStyle.ComplexControl.CC_ComboBox,
                    option,
                    QStyle.SubControl.SC_ComboBoxEditField,
                    combo,
                )
                if text_rect.height() < combo.fontMetrics().height():
                    clipped.append(combo.accessibleName() + " (vertical text)")
        for index in range(window.assistant.tabs.count()):
            scroll = window.assistant.tabs.widget(index)
            if scroll.isVisible() and scroll.widget().width() > scroll.viewport().width():
                clipped.append("Assistant scroll canvas is wider than its visible viewport")
        require(not clipped, f"Visible action/choice text does not fit: {clipped}")
        require(window.draft_notice.isVisible(), "Permanent draft notice missing")
        pixmap = window.grab()
        name = f"{theme}-{dimensions}-scale-{args.scale}-{state}.png"
        require(pixmap.save(str(args.output / name)), "Screenshot write failed")
        captures.append(
            {
                "file": name,
                "sha256": file_sha256(args.output / name),
                "theme": theme,
                "state": state,
                "logical_size": [window.width(), window.height()],
                "pixel_size": [pixmap.width(), pixmap.height()],
                "device_pixel_ratio": pixmap.devicePixelRatio(),
                "protocol_fixture_only": True,
                "live_model_evidence": False,
                "result_hash": window.current_run.result_hash if window.current_run else None,
                "proposal_count": window.assistant.proposals_model.rowCount(),
                "visible_action_width_and_combo_text_height_fit": True,
            }
        )

    def frame(window: DesignerWindow, dimensions: str) -> None:
        width, height = map(int, dimensions.split("x"))
        window.resize(width, height)
        window.resizeDocks(
            [window.assistant_dock], [420 if width < 1800 else 600], Qt.Orientation.Horizontal
        )
        app.processEvents()

    with (
        OllamaProtocolFixture() as fixture,
        tempfile.TemporaryDirectory(prefix="struct-ai-assistant-captures-") as temporary,
    ):
        configure_fixture(fixture)
        for theme in ("light", "dark"):
            settings = QSettings(
                str(Path(temporary) / (theme + ".ini")), QSettings.Format.IniFormat
            )
            window = DesignerWindow(settings=settings, theme=theme)
            panel = window.assistant
            try:
                window.show()
                app.processEvents()
                window.ack_checkbox.click()
                window.ack_continue.click()
                window.show_page("Beams")
                window.show_assistant_connection()
                for dimensions in args.sizes.split(","):
                    frame(window, dimensions)
                    capture(window, theme, dimensions, "offline-form-only")
                panel.endpoint.setText(fixture.endpoint)
                panel.connect_button.click()
                wait_for(lambda panel=panel: panel.worker is not None and not panel.running)
                require(panel.last_error is None, "Real metadata request failed")
                panel.model.setCurrentIndex(1)
                # Keep the provenance explicit in the picture itself, not only this manifest.
                panel.status.setText(
                    "PROTOCOL FIXTURE ONLY · prescribed test replies, not live-model accuracy."
                )
                for dimensions in args.sizes.split(","):
                    frame(window, dimensions)
                    capture(window, theme, dimensions, "fixture-model-controls")
                panel.tabs.setCurrentIndex(0)
                panel.consent.click()
                require(window.load_sample("SAMPLE_beam_rectangular"), "SAMPLE load failed")
                acknowledgement = window.form.fields["acknowledge_unverified"]
                acknowledgement.setCurrentIndex(acknowledgement.findData("true"))
                window.run_button.click()
                wait_for(
                    lambda window=window: window.worker is not None and not window.worker.running
                )
                require(
                    window.current_run
                    == engine_service.run_section_form("flexure_design", window.form.values()),
                    "Actual SAMPLE section output differs from service",
                )
                before = window.form.values()
                panel.prompt.setPlainText("SAMPLE protocol: width 325 mm and depth 550 mm")
                panel.generate_button.click()
                wait_for(lambda panel=panel: not panel.running)
                require(
                    panel.packet is not None and len(panel.packet.reply.proposals) == 2,
                    "Proposal test failed",
                )
                require(
                    before == window.form.values() and not panel.proposals_model.selected,
                    "Capture must show un-applied unchecked proposals",
                )
                panel.status.setText(
                    "PROTOCOL FIXTURE ONLY · untrusted proposals; no form changes applied."
                )
                for dimensions in args.sizes.split(","):
                    frame(window, dimensions)
                    scroll = panel.tabs.widget(0)
                    scroll.verticalScrollBar().setValue(panel.review_label.y() - 12)
                    window.form.show_field("geometry.web_width_mm")
                    app.processEvents()
                    window.form_scroll.ensureWidgetVisible(
                        window.form.fields["geometry.web_width_mm"]
                    )
                    app.processEvents()
                    capture(window, theme, dimensions, "fixture-unchecked-review")
                window.dirty = False
                window.replace_form(
                    "shear_torsion",
                    engine_service.load_section_sample("shear_torsion", "SAMPLE_beam_shear"),
                )
                for path, control in window.form.fields.items():
                    if path.endswith("acknowledge_unverified"):
                        control.setCurrentIndex(control.findData("true"))
                window.form.fields["stirrups.spacing_mm"].setText("1000")
                window.run_button.click()
                wait_for(
                    lambda window=window: window.worker is not None and not window.worker.running
                )
                require(
                    window.current_run.result.status == "REVISE_SECTION", "Failed SAMPLE was hidden"
                )
                panel.mode.setCurrentIndex(1)
                panel.prompt.setPlainText("SAMPLE result question: explain the failed checks")
                panel.generate_button.click()
                wait_for(lambda panel=panel: not panel.running)
                require(
                    panel.packet is not None and "REVISE_SECTION" in panel.output.toPlainText(),
                    "Grounded guide failed",
                )
                panel.status.setText(
                    "PROTOCOL FIXTURE selected references. All values/text below are "
                    "service-rendered."
                )
                for dimensions in args.sizes.split(","):
                    frame(window, dimensions)
                    panel.tabs.widget(0).verticalScrollBar().setValue(panel.output.y() - 12)
                    app.processEvents()
                    capture(window, theme, dimensions, "fixture-grounded-failure")
            finally:
                panel.shutdown()
                if window.worker is not None:
                    window.worker.close()
                window.dirty = False
                window.close()
    manifest = {
        "kind": "LOCAL_ASSISTANT_WIDGET_CAPTURES",
        "qt_platform": app.platformName(),
        "scale": args.scale,
        "captures": captures,
        "protocol_fixture_only": True,
        "live_model_evidence": False,
        "native_windows_dpi_accepted": False,
        "clean_windows_no_python_accepted": False,
        "note": (
            "Actual widget.grab + real HTTP/process/SAMPLE service flows; no live model. "
            "Logical size is not physical-screen fit."
        ),
    }
    (args.output / f"manifest-scale-{args.scale}.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Saved {len(captures)} actual assistant captures; fixture only, scale {args.scale}.")
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
