"""Capture actual guided forms, pad workers and failures; never manufactured design imagery."""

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

STATES = ("scope", "loads", "soil", "materials", "failed-pad", "missing-soil-input")


def main() -> int:
    """Source offscreen captures only, not native physical-DPI or clean-machine acceptance."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--scale", choices=("1", "1.25", "1.5"), default="1")
    parser.add_argument("--sizes", default="1366x768,1920x1080")
    parser.add_argument("--states", default=",".join(STATES))
    args = parser.parse_args()
    states = args.states.split(",")
    if set(states) - set(STATES):
        parser.error("Unknown footing capture state")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QT_SCALE_FACTOR"] = args.scale

    from PySide6.QtCore import QEventLoop, QSettings, Qt, QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication, QComboBox, QPushButton, QStyle, QStyleOptionComboBox

    from struct_ai.gui.app import configure_application
    from struct_ai.gui.desktop_window import DesignerWindow
    from struct_ai.services import engine_service as service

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

    def run(window, error_type=None):
        if not window.run_button.isVisible():
            raise RuntimeError("Cannot exercise a hidden Run control")
        window.run_button.click()
        if window.worker is None or not window.worker.running:
            raise RuntimeError("Actual pad worker did not start")
        loop, deadline = QEventLoop(), QTimer()
        deadline.setSingleShot(True)
        deadline.timeout.connect(loop.quit)
        window.worker.finished.connect(loop.quit)
        deadline.start(30_000)
        loop.exec()
        deadline.stop()
        if window.worker.running:
            window.worker.close()
            raise RuntimeError("Actual pad worker timed out")
        if error_type:
            if window.current_run is not None or window.error_dialog.error["type"] != error_type:
                raise RuntimeError("Wrong error/no-result outcome")
        else:
            expected = service.run_section_form("square_footing", window.form.values())
            if (
                window.current_run != expected
                or window.footing_summary.text() != expected.result.summary
            ):
                raise RuntimeError(
                    "GUI pad result/summary differs from the actual deterministic service"
                )

    def capture(window, theme, state):
        if state not in states:
            return
        for size in args.sizes.split(","):
            width, height = map(int, size.split("x"))
            window.resize(width, height)
            window.form_scroll.verticalScrollBar().setValue(0)
            app.processEvents()
            if (window.width(), window.height()) != (width, height):
                raise RuntimeError("Window does not fit requested logical size")
            if not window.draft_notice.isVisible() or not window.footing_summary.isVisible():
                raise RuntimeError("Missing permanent scope or footing summary")
            clipped = []
            for control in window.findChildren(QPushButton):
                if (
                    control.isVisible()
                    and control.contentsRect().width()
                    < control.fontMetrics().horizontalAdvance(control.text().replace("&&", "&"))
                ):
                    clipped.append(control.accessibleName())
            for control in (
                *window.form.fields.values(),
                window.form.step_selector,
                window.tool_combo,
            ):
                if isinstance(control, QComboBox) and control.isVisible():
                    option = QStyleOptionComboBox()
                    control.initStyleOption(option)
                    available = control.style().subControlRect(
                        QStyle.ComplexControl.CC_ComboBox,
                        option,
                        QStyle.SubControl.SC_ComboBoxEditField,
                        control,
                    )
                    if available.width() < control.fontMetrics().horizontalAdvance(
                        control.currentText()
                    ):
                        clipped.append(control.currentText())
            if clipped:
                raise RuntimeError("Clipped visible choice/action labels: " + repr(clipped))
            path = args.output / f"{theme}-{size}-scale-{args.scale}-{state}.png"
            if path.exists():
                raise FileExistsError(path)
            pixmap = window.grab()
            if not pixmap.save(str(path)):
                raise OSError(path)
            captures.append(
                {
                    "file": path.name,
                    "theme": theme,
                    "state": state,
                    "window_logical_size": [window.width(), window.height()],
                    "pixel_size": [pixmap.width(), pixmap.height()],
                    "device_pixel_ratio": pixmap.devicePixelRatio(),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "selected_step": window.form.step_selector.currentText(),
                    "result_hash": window.current_run.result_hash if window.current_run else None,
                    "result_status": window.current_run.result.status
                    if window.current_run
                    else None,
                    "summary": window.footing_summary.text(),
                    "visible_action_and_choice_text_fits": True,
                }
            )

    with tempfile.TemporaryDirectory(prefix="struct-ai-pad-captures-") as temporary:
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
                window.start_footing_button.click()
                if set(window.form.values().values()) != {""}:
                    raise RuntimeError("Footing project inputs did not start empty")
                window.sample_button.click()
                window.sample_combo.setCurrentIndex(
                    window.sample_combo.findData("SAMPLE_square_footing")
                )
                window.sample_load_button.click()
                ack = window.form.fields["acknowledge_unverified"]
                if ack.currentData() != "false" or window.current_run is not None:
                    raise RuntimeError("SAMPLE loaded with an acknowledgement or result")
                ack.setCurrentIndex(ack.findData("true"))
                run(window)
                if window.current_run.result.status != "DRAFT_FOOTING_SUBCHECKS_PASS":
                    raise RuntimeError("SAMPLE failed; never alter its calculation for a capture")
                before, result = window.form.values(), window.current_run
                for state, path in (
                    ("scope", "calculation_label"),
                    ("loads", "column.service_compression_kn"),
                    ("soil", "soil.allowable_bearing_pressure_kpa"),
                    ("materials", "provision.thickness_mm"),
                ):
                    window.form.show_field(path)
                    app.processEvents()
                    if window.form.values() != before or window.current_run != result:
                        raise RuntimeError("Step navigation changed inputs or results")
                    capture(window, theme, state)
                window.form.show_field("provision.available_square_width_mm")
                window.form.fields["provision.available_square_width_mm"].setText("2500")
                run(window)
                if (
                    window.current_run.result.status != "REVISE_SECTION"
                    or window.current_run.result.layout is not None
                ):
                    raise RuntimeError("Failed site constraint published a successful pad layout")
                capture(window, theme, "failed-pad")
                window.form.fields["soil.allowable_bearing_pressure_kpa"].setText("")
                window.form.step_selector.setCurrentIndex(0)
                run(window, "InputOutOfRange")
                window.error_dialog.close()
                app.processEvents()
                field = window.form.fields["soil.allowable_bearing_pressure_kpa"]
                if not field.isVisible() or not field.property("invalid"):
                    raise RuntimeError("Invalid hidden field was not revealed")
                capture(window, theme, "missing-soil-input")
            finally:
                if window.worker is not None:
                    window.worker.close()
                window.dirty = False
                window.close()
    evidence = {
        "kind": "GUIDED_FOOTING_ACTUAL_QT_CAPTURES",
        "qt_platform": app.platformName(),
        "scale": args.scale,
        "captures": captures,
        "native_windows_dpi_accepted": False,
        "clean_machine_accepted": False,
        "building_design_available": False,
        "complete_foundation_design_available": False,
        "note": (
            "Real PySide6 widget.grab / workers, source offscreen. "
            "Pixel scaling is not a physical-screen fit claim."
        ),
    }
    manifest.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(captures)} actual footing captures to {args.output}")
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
