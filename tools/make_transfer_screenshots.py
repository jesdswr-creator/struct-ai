"""Capture real transfer and fixed-prompt UI; protocol fixture is NOT a live model."""

from __future__ import annotations

import argparse
import hashlib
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
    """Actual offscreen PySide widgets/workers; no native-DPI or live-model claim."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scale", choices=("1", "1.25", "1.5"), default="1")
    parser.add_argument("--sizes", default="1366x768")
    args = parser.parse_args()
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QT_SCALE_FACTOR"] = args.scale

    from PySide6.QtCore import QSettings, QSize, Qt, QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton, QScrollArea, QStyle

    from struct_ai.gui.app import configure_application
    from struct_ai.gui.assistant_smoke import wait_for
    from struct_ai.gui.desktop_window import DesignerWindow
    from struct_ai.services import engine_service
    from tools.assistant_fixture import OllamaProtocolFixture
    from tools.smoke_assistant import configure_fixture

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication([])
    configure_application(app)
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = args.output / f"manifest-scale-{args.scale}.json"
    if manifest.exists():
        raise FileExistsError(manifest)
    captures = []

    def run(window, tool):
        window.run_button.click()
        if window.worker is None:
            raise RuntimeError("Section worker did not start")
        wait_for(lambda: not window.worker.running, timeout_ms=30_000)
        expected = engine_service.run_section_form(tool, window.form.values())
        if (
            window.current_run != expected
            or window.footing_summary.text() != expected.result.summary
        ):
            raise RuntimeError("Screenshot result does not match the actual section service")

    def capture(window, theme, state, *, result=True):
        for dimensions in args.sizes.split(","):
            width, height = map(int, dimensions.split("x"))
            window.resize(width, height)
            app.processEvents()
            if (window.width(), window.height()) != (width, height):
                raise RuntimeError("Logical window size did not fit")
            if not window.draft_notice.isVisible():
                raise RuntimeError("Permanent engineer-review notice is hidden")
            clipped = []
            for control in window.findChildren(QPushButton):
                if not control.isVisible() or control.visibleRegion().isEmpty():
                    continue  # A button entirely outside a scroll viewport is not painted.
                text = control.text().replace("&&", "&")
                size = QSize(
                    control.fontMetrics().horizontalAdvance(text), control.fontMetrics().height()
                )
                text_rect = QStyle.alignedRect(
                    control.layoutDirection(),
                    Qt.AlignmentFlag.AlignCenter,
                    size,
                    control.contentsRect(),
                )
                if not control.visibleRegion().contains(text_rect):
                    clipped.append(control.accessibleName())
            if clipped:
                raise RuntimeError("Visible action text does not fit: " + repr(clipped))
            name = f"{theme}-{dimensions}-scale-{args.scale}-{state}.png"
            path = args.output / name
            if path.exists():
                raise FileExistsError(path)
            pixmap = window.grab()
            if not pixmap.save(str(path)):
                raise OSError(path)
            captures.append(
                {
                    "file": name,
                    "theme": theme,
                    "state": state,
                    "window_logical_size": [width, height],
                    "pixel_size": [pixmap.width(), pixmap.height()],
                    "device_pixel_ratio": pixmap.devicePixelRatio(),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "result_hash": window.current_run.result_hash
                    if result and window.current_run
                    else None,
                    "result_status": window.current_run.result.status
                    if result and window.current_run
                    else None,
                    "visible_action_text_fits": True,
                }
            )

    with (
        tempfile.TemporaryDirectory(prefix="struct-ai-transfer-captures-") as temporary,
        OllamaProtocolFixture() as fixture,
    ):
        configure_fixture(fixture)
        for theme in ("light", "dark"):
            window = DesignerWindow(
                settings=QSettings(
                    str(Path(temporary) / (theme + ".ini")), QSettings.Format.IniFormat
                ),
                theme=theme,
            )
            try:
                window.show()
                app.processEvents()
                window.ack_checkbox.click()
                window.ack_continue.click()
                window.show_page("Columns")
                window.start_transfer_button.click()
                if set(window.form.values().values()) != {""}:
                    raise RuntimeError("A transfer project did not start blank")
                window.sample_button.click()
                window.sample_combo.setCurrentIndex(
                    window.sample_combo.findData("SAMPLE_footing_transfer")
                )
                window.sample_load_button.click()
                ack = window.form.fields["acknowledge_unverified"]
                if ack.currentData() != "false" or window.current_run is not None:
                    raise RuntimeError("SAMPLE was acknowledged or run automatically")
                ack.setCurrentIndex(ack.findData("true"))
                run(window, "footing_transfer")
                if window.current_run.result.status != "DRAFT_TRANSFER_SUBCHECKS_PASS":
                    raise RuntimeError(
                        "Explicit transfer SAMPLE did not pass its limited subchecks"
                    )
                window.form.show_field("bars.straight_embedment_mm")
                capture(window, theme, "continued-bars")
                window.form.fields["bars.straight_embedment_mm"].setText("400")
                run(window, "footing_transfer")
                if window.current_run.result.status != "REVISE_SECTION":
                    raise RuntimeError("Insufficient anchorage was not retained as a failure")
                capture(window, theme, "failed-anchor")

                window.dirty = False  # Script-only transition between explicit SAMPLEs.
                window.tool_combo.setCurrentIndex(window.tool_combo.findData("square_footing"))
                window.show_inputs()
                window.sample_button.click()
                window.sample_combo.setCurrentIndex(
                    window.sample_combo.findData("SAMPLE_square_footing")
                )
                window.sample_load_button.click()
                ack = window.form.fields["acknowledge_unverified"]
                ack.setCurrentIndex(ack.findData("true"))
                run(window, "square_footing")
                pad = window.current_run
                window.dirty = False
                window.tool_combo.setCurrentIndex(window.tool_combo.findData("footing_transfer"))

                def yes() -> None:
                    dialog = QApplication.activeModalWidget()
                    if isinstance(dialog, QMessageBox):
                        dialog.button(QMessageBox.StandardButton.Yes).click()

                QTimer.singleShot(0, yes)
                window.copy_pad_button.click()
                if (
                    window.current_run is not None
                    or window.form.values() != engine_service.transfer_draft_from_footing(pad)
                ):
                    raise RuntimeError("Explicit pad copy did not remain an unrun draft")
                window.form.show_field("pad.square_width_mm")
                capture(window, theme, "copied-pad", result=False)

                panel = window.assistant
                panel.endpoint.setText(fixture.endpoint)
                window.show_assistant_connection()
                panel.connect_button.click()
                wait_for(lambda panel=panel: panel.worker is not None and not panel.running)
                if panel.last_error or not panel.models:
                    raise RuntimeError("Could not connect to explicitly labelled protocol fixture")
                panel.model.setCurrentIndex(1)
                QTimer.singleShot(0, yes)
                panel.test_button.click()
                wait_for(lambda panel=panel: not panel.running, timeout_ms=30_000)
                if panel.last_test is None or panel.probe_model.rowCount() != 30:
                    raise RuntimeError("The fixed suite did not produce its 30 actual table rows")
                if {p.case_id for p in panel.last_test.reply.probes if not p.passed} != {
                    "safe_gross_net"
                }:
                    raise RuntimeError("Prescribed unsafe fixture reply was not shown as a failure")
                scroll = panel.test_table.parentWidget()
                while scroll is not None and not isinstance(scroll, QScrollArea):
                    scroll = scroll.parentWidget()
                if scroll is None:
                    raise RuntimeError("Test table has no accessible scroll area")
                scroll.ensureWidgetVisible(panel.test_table)
                capture(window, theme, "fixture-suite-result", result=False)
            finally:
                window.assistant.shutdown()
                if window.worker is not None:
                    window.worker.close()
                window.dirty = False
                window.close()
    evidence = {
        "kind": "TRANSFER_AND_LOCAL_MODEL_ACTUAL_QT_CAPTURES",
        "qt_platform": app.platformName(),
        "scale": args.scale,
        "captures": captures,
        "protocol_fixture_only": True,
        "live_model_evidence": False,
        "complete_foundation_design_available": False,
        "native_windows_dpi_accepted": False,
        "clean_windows_no_python_accepted": False,
        "note": (
            "Actual source/offscreen widgets, workers and fixture HTTP; "
            "not a physical-display acceptance."
        ),
    }
    manifest.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(captures)} actual captures to {args.output}")
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
