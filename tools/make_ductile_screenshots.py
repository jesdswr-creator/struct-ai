"""Actual component forms/workers and strict failures, never generated UI artwork. Units: px."""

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
    "beam-form",
    "beam-links",
    "beam-confinement",
    "beam-confinement-fail",
    "beam-confinement-length-fail",
    "beam-missing-h",
    "column-confinement",
    "joint-inputs",
    "joint-equality-fail",
    "joint-trace",
    "missing-width",
)


def main() -> int:
    """Capture source widgets in both themes; no frozen/clean-machine/DPI inference."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--scale", choices=("1", "1.25", "1.5"), default="1")
    parser.add_argument("--sizes", default="1366x768,1920x1080")
    parser.add_argument("--states", default=",".join(STATES))
    args = parser.parse_args()
    states = set(args.states.split(","))
    if states - set(STATES):
        parser.error("Unknown ductile capture state")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QT_SCALE_FACTOR"] = args.scale

    from PySide6.QtCore import QEventLoop, QPoint, QSettings, Qt, QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import (
        QApplication,
        QComboBox,
        QPushButton,
        QStyle,
        QStyleOptionComboBox,
    )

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

    def run(window, *, error_type=None):
        if not window.run_button.isVisible():
            raise RuntimeError("Cannot claim to exercise a hidden Run control")
        window.run_button.click()
        if window.worker is None or not window.worker.running:
            raise RuntimeError("Actual component worker did not start")
        loop, deadline = QEventLoop(), QTimer()
        deadline.setSingleShot(True)
        deadline.timeout.connect(loop.quit)
        window.worker.finished.connect(loop.quit)
        deadline.start(30_000)
        loop.exec()
        deadline.stop()
        if window.worker.running:
            window.worker.close()
            raise RuntimeError("Actual component worker timed out")
        if error_type is not None:
            if window.current_run is not None or window.error_dialog.error["type"] != error_type:
                raise RuntimeError("Missing-data request produced the wrong result")
        else:
            expected = service.run_section_form(window._active_tool, window.form.values())
            if window.current_run != expected:
                raise RuntimeError("Actual GUI result differs from the same service input")
            if window.report_box.toPlainText() != service.section_report(expected):
                raise RuntimeError("GUI report differs from the returned service report")

    def sample(window, tool):
        window.dirty = False  # Discard only this automation's synthetic input between cases.
        window.show_inputs()
        window.tool_combo.setCurrentIndex(window.tool_combo.findData(tool))
        window.show_inputs()
        window.sample_button.click()
        window.sample_combo.setCurrentIndex(window.sample_combo.findData("SAMPLE_" + tool))
        window.sample_load_button.click()
        if window.current_run is not None or window.sample_dialog.isVisible():
            raise RuntimeError("Sample did not load explicitly without running")
        ack = window.form.fields["acknowledge_unverified"]
        if ack.currentData() != "false":
            raise RuntimeError("Sample pre-acknowledged unverified data")
        ack.setCurrentIndex(ack.findData("true"))
        run(window)
        if window.current_run.result.status != "DRAFT_DUCTILE_SUBCHECKS_PASS":
            raise RuntimeError("Synthetic component sample failed; never alter it for a picture")

    def capture(window, theme, state, *, field=None, dialog=None):
        if state not in states:
            return
        for dimensions in args.sizes.split(","):
            width, height = map(int, dimensions.split("x"))
            window.resize(width, height)
            if dialog is not None:
                dialog.resize(min(width - 80, 900), min(height - 80, 600))
            app.processEvents()
            if field is not None:
                window.form.show_field(field)
                app.processEvents()
                control = window.form.fields[field]
                top = control.mapTo(window.form, QPoint(0, 0)).y() - 72
                window.form_scroll.verticalScrollBar().setValue(max(0, top))
                app.processEvents()
            if (window.width(), window.height()) != (width, height):
                raise RuntimeError("Window did not fit the requested logical size")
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
            if dialog is None and window.form.isVisible():
                for combo in (*window.form.fields.values(), window.tool_combo):
                    if isinstance(combo, QComboBox) and combo.isVisible():
                        option = QStyleOptionComboBox()
                        combo.initStyleOption(option)
                        available = combo.style().subControlRect(
                            QStyle.ComplexControl.CC_ComboBox,
                            option,
                            QStyle.SubControl.SC_ComboBoxEditField,
                            combo,
                        )
                        if available.width() < combo.fontMetrics().horizontalAdvance(
                            combo.currentText()
                        ):
                            clipped.append(combo.accessibleName() + ": " + combo.currentText())
            if clipped:
                raise RuntimeError(f"Clipped component action/choice labels: {clipped}")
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
                    "result_hash": window.current_run.result_hash if window.current_run else None,
                    "result_status": window.current_run.result.status
                    if window.current_run
                    else None,
                    "error_type": window.error_dialog.error["type"] if dialog else None,
                    "visible_action_labels_fit": True,
                    "active_form_choice_text_fits": dialog is None and window.form.isVisible(),
                }
            )

    with tempfile.TemporaryDirectory(prefix="struct-ai-ductile-captures-") as temporary:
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
                sample(window, "ductile_beam")
                capture(window, theme, "beam-form", field="calculation_label")
                capture(window, theme, "beam-links", field="links.diameter_mm")
                capture(window, theme, "beam-confinement", field="confinement.core_outer_width_mm")
                window.form.fields["confinement.effective_link_dimension_mm"].setText("300")
                run(window)
                failed = [c for c in window.current_run.result.checks if not c.ok]
                if len(failed) != 4 or any("confinement area" not in c.name for c in failed):
                    raise RuntimeError("Expected four genuine beam confinement-area failures")
                if any(
                    not c.ok
                    for c in window.current_run.result.checks
                    if "link-only shear" in c.name
                ):
                    raise RuntimeError(
                        "Confinement-failure example must retain passing shear checks"
                    )
                window.show_page("Checks")
                window.failed_only.setChecked(True)
                capture(window, theme, "beam-confinement-fail")
                window.show_inputs()
                window.form.fields["confinement.effective_link_dimension_mm"].setText("260")
                window.form.fields["geometry.clear_span_mm"].setText("9000")
                run(window)
                failed = [c for c in window.current_run.result.checks if not c.ok]
                if len(failed) != 2 or any(
                    "special confinement length" not in c.name for c in failed
                ):
                    raise RuntimeError(
                        "Expected both genuine long-span confinement-length failures"
                    )
                window.show_page("Checks")
                capture(window, theme, "beam-confinement-length-fail")
                window.show_inputs()
                request = window.form.fields["confinement.request_effective_link_h_derivation"]
                request.setCurrentIndex(request.findData("true"))
                run(window, error_type="MissingCodeValue")
                capture(window, theme, "beam-missing-h", dialog=window.error_dialog)
                window.error_dialog.close()
                sample(window, "ductile_column")
                capture(
                    window,
                    theme,
                    "column-confinement",
                    field="geometry.effective_link_dimension_mm",
                )
                sample(window, "ductile_joint")
                capture(
                    window, theme, "joint-inputs", field="x_positive.column_above_min_capacity_kn_m"
                )
                window.form.fields["x_positive.horizontal_joint_shear_kn"].setText("1125")
                run(window)
                c = next(
                    c
                    for c in window.current_run.result.checks
                    if c.name == "x_positive joint shear"
                )
                if c.ok or c.ratio != 1 or c.comparison != "LT":
                    raise RuntimeError("Strict equality did not retain failure")
                window.show_page("Checks")
                window.failed_only.setChecked(True)
                if window.all_checks_table.model().rowCount() != 1:
                    raise RuntimeError("Failed-only display did not match equality case")
                capture(window, theme, "joint-equality-fail")
                window.show_page("Outputs")
                capture(window, theme, "joint-trace")
                window.show_inputs()
                request = window.form.fields["request_effective_width_derivation"]
                request.setCurrentIndex(request.findData("true"))
                run(window, error_type="MissingCodeValue")
                capture(window, theme, "missing-width", dialog=window.error_dialog)
                window.error_dialog.close()
            finally:
                if window.worker is not None:
                    window.worker.close()
                window.dirty = False
                window.close()
    evidence = {
        "kind": "DUCTILE_COMPONENT_ACTUAL_QT_CAPTURES",
        "qt_platform": app.platformName(),
        "scale": args.scale,
        "captures": captures,
        "native_windows_dpi_accepted": False,
        "clean_machine_accepted": False,
        "building_design_available": False,
        "complete_ductile_design_available": False,
        "source_file_sha256": {
            path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(
                {
                    *ROOT.glob("struct_ai/**/*.py"),
                    *ROOT.glob("struct_ai/codes/*/data/*.json"),
                    *ROOT.glob("struct_ai/gui/resources/section_samples/*.json"),
                    Path(__file__).resolve(),
                }
            )
            if path.is_file()
        },
        "note": (
            "Actual widget.grab / real worker / same-service equality, "
            "not physical-screen certification."
        ),
    }
    with (args.output / f"manifest-scale-{args.scale}.json").open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    print(f"Saved {len(captures)} actual component captures: {args.output}")
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
