"""Capture actual EQ26 inputs, retained failures and reference viewer. Units: logical px."""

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

STATES = (
    "reference-chooser",
    "beam-sizing",
    "beam-capacity-fail",
    "column-cage",
    "column-checks",
    "column-curve",
    "reference-report",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scale", choices=("1", "1.25", "1.5"), default="1")
    parser.add_argument("--sizes", default="1366x768,1920x1080")
    parser.add_argument("--states", default=",".join(STATES))
    args = parser.parse_args()
    states = set(args.states.split(","))
    if states - set(STATES):
        parser.error("Unknown EQ26 capture state")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QT_SCALE_FACTOR"] = args.scale

    from PySide6.QtCore import QEventLoop, QPoint, QSettings, Qt, QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication, QPushButton

    from struct_ai.gui.app import configure_application
    from struct_ai.gui.desktop_window import DesignerWindow
    from struct_ai.services import engine_service as service

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication([])
    configure_application(app)
    args.output.mkdir(parents=True, exist_ok=True)
    captures = []

    def capture(window, theme, state, dialog=None):
        if state not in states:
            return
        for dimensions in args.sizes.split(","):
            width, height = map(int, dimensions.split("x"))
            window.resize(width, height)
            if dialog is not None:
                dialog.resize(min(width - 100, 900), min(height - 100, 620))
            app.processEvents()
            if state == "column-cage":
                control = window.form.fields["cage.arrangement"]
                top = control.mapTo(window.form, QPoint(0, 0)).y() - 32
                window.form_scroll.verticalScrollBar().setValue(top)
                app.processEvents()
            if (window.width(), window.height()) != (width, height):
                raise RuntimeError("EQ26 window does not fit the requested logical dimensions")
            target = dialog if dialog is not None else window
            if not target.isVisible() or not window.draft_notice.isVisible():
                raise RuntimeError("Capture target or permanent draft notice is hidden")
            clipped = [
                b.text()
                for b in target.findChildren(QPushButton)
                if b.isVisible()
                and b.contentsRect().width()
                < b.fontMetrics().horizontalAdvance(b.text().replace("&&", "&"))
            ]
            if clipped:
                raise RuntimeError(f"Clipped EQ26 action labels: {clipped}")
            path = args.output / f"{theme}-{dimensions}-scale-{args.scale}-{state}.png"
            if path.exists():
                raise FileExistsError(path)
            pixmap = target.grab()
            if not pixmap.save(str(path)):
                raise OSError(path)
            captures.append(
                {
                    "file": path.name,
                    "theme": theme,
                    "state": state,
                    "window_logical_size": [window.width(), window.height()],
                    "captured_widget_logical_size": [target.width(), target.height()],
                    "pixel_size": [pixmap.width(), pixmap.height()],
                    "device_pixel_ratio": pixmap.devicePixelRatio(),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "current_result_hash": window.current_run.result_hash
                    if window.current_run
                    else None,
                    "current_result_status": window.current_run.result.status
                    if window.current_run
                    else None,
                    "recorded_reference_view_not_a_current_result": state == "reference-report",
                    "visible_action_labels_fit": True,
                }
            )

    def run_case(window, tool, case, expected_status, method=None):
        window.dirty = False  # Capture automation only; never bypass the real user's prompt.
        window.show_inputs()
        window.tool_combo.setCurrentIndex(window.tool_combo.findData(tool))
        window.show_inputs()
        if not window.load_sample(case):
            raise RuntimeError("Reference case failed to load")
        if method is not None:
            control = window.form.fields["method"]
            if control.currentData() != "":
                raise RuntimeError("Reference preselected a capacity method")
            control.setCurrentIndex(control.findData(method))
        ack = window.form.fields["acknowledge_unverified"]
        ack.setCurrentIndex(ack.findData("true"))
        window.run_button.click()
        if window.worker is None or not window.worker.running:
            raise RuntimeError("Actual reference worker did not start")
        loop, deadline = QEventLoop(), QTimer()
        deadline.setSingleShot(True)
        deadline.timeout.connect(loop.quit)
        window.worker.finished.connect(loop.quit)
        deadline.start(30_000)
        loop.exec()
        deadline.stop()
        if window.worker.running:
            window.worker.close()
            raise RuntimeError("Reference worker timed out")
        if window.current_run is None:
            raise RuntimeError(window.status_line.text())
        if window.current_run != service.run_section_form(tool, window.form.values()):
            raise RuntimeError("Reference GUI differs from the same direct service input")
        if window.current_run.result.status != expected_status:
            raise RuntimeError("Reference status was hidden or changed")

    with tempfile.TemporaryDirectory(prefix="struct-ai-eq26-captures-") as temporary:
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
                window.tool_combo.setCurrentIndex(window.tool_combo.findData("column_interaction"))
                window.show_inputs()
                window.choose_sample()
                window.sample_combo.setCurrentIndex(window.sample_combo.findData("EQ26_T27_C12_A"))
                capture(window, theme, "reference-chooser", window.sample_dialog)
                window.sample_dialog.reject()
                run_case(
                    window, "flexure_design", "EQ26_T13_B2001_0250_NEG", "DRAFT_SECTION_CHECKS_PASS"
                )
                window.result_tabs.setCurrentIndex(0)
                capture(window, theme, "beam-sizing")
                run_case(window, "flexure_assessment", "EQ26_T18_HOGGING", "REVISE_SECTION")
                window.result_tabs.setCurrentIndex(1)
                capture(window, theme, "beam-capacity-fail")
                run_case(
                    window,
                    "column_interaction",
                    "EQ26_T27_C12_A",
                    "REVISE_SECTION",
                    "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR",
                )
                window.result_tabs.setCurrentIndex(0)
                window.form.show_field("cage.arrangement")
                app.processEvents()
                window.form_scroll.ensureWidgetVisible(window.form.fields["cage.arrangement"])
                capture(window, theme, "column-cage")
                window.show_page("Checks")
                window.failed_only.setChecked(True)
                capture(window, theme, "column-checks")
                window.show_inputs()
                window.result_tabs.setCurrentIndex(window.curve_tab)
                capture(window, theme, "column-curve")
                window.show_page("Outputs")
                window.reference_report_button.click()
                if window.reference_report_box.toPlainText() != service.eq26_reference_report():
                    raise RuntimeError("Recorded reference viewer changed the evidence")
                capture(window, theme, "reference-report", window.reference_report_dialog)
                window.reference_report_dialog.close()
            finally:
                if window.worker is not None:
                    window.worker.close()
                window.dirty = False
                window.close()
    evidence = {
        "kind": "EQ26_ACTUAL_QT_CAPTURES",
        "qt_platform": app.platformName(),
        "scale": args.scale,
        "captures": captures,
        "native_windows_dpi_accepted": False,
        "clean_machine_accepted": False,
        "building_design_available": False,
        "source_file_sha256": {
            path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(
                {
                    *ROOT.glob("struct_ai/**/*.py"),
                    *ROOT.glob("struct_ai/codes/*/data/*.json"),
                    *ROOT.glob("struct_ai/gui/resources/references/*"),
                    ROOT / "tools/make_eq26_screenshots.py",
                }
            )
            if path.is_file()
        },
        "note": (
            "Actual widget.grab / real worker and source-service equality, "
            "not physical-screen certification."
        ),
    }
    with (args.output / f"manifest-scale-{args.scale}.json").open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    print(f"Saved {len(captures)} actual EQ26 captures: {args.output}")
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
