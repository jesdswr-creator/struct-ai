"""Capture real column forms, workers, curves and failed verification. Units: logical pixels."""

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
    """Run actual services before capturing; no painted mockup or injected success. Units: px."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scale", choices=("1", "1.25", "1.5"), default="1")
    parser.add_argument("--sizes", default="1366x768,1920x1080")
    parser.add_argument(
        "--states", default="empty,pass-x,pass-y,pass-raw,nonconvex-checks,nonconvex-curve"
    )
    args = parser.parse_args()
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QT_SCALE_FACTOR"] = args.scale

    from PySide6.QtCore import QEventLoop, QSettings, Qt, QTimer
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
    states = set(args.states.split(","))
    if states - {"empty", "pass-x", "pass-y", "pass-raw", "nonconvex-checks", "nonconvex-curve"}:
        parser.error("Unknown capture state")

    def capture(window: DesignerWindow, theme: str, state: str) -> None:
        if state not in states:
            return
        for dimensions in args.sizes.split(","):
            w, h = map(int, dimensions.split("x"))
            window.resize(w, h)
            if state == "nonconvex-checks":
                window.show_page("Checks")
                window.failed_only.setChecked(True)
            else:
                window.show_inputs()
            app.processEvents()
            if (window.width(), window.height()) != (w, h):
                raise RuntimeError("Column window did not fit the requested logical size")
            if not window.draft_notice.isVisible() or (
                state != "nonconvex-checks" and not window.run_button.isVisible()
            ):
                raise RuntimeError("Column controls/permanent review notice are not visible")
            if state in {"pass-x", "pass-y", "pass-raw", "nonconvex-curve"}:
                plot = window.interaction_plot
                if (
                    plot.table.viewport().height()
                    < plot.table.verticalHeader().defaultSectionSize()
                ):
                    raise RuntimeError("Curve coordinate table cannot display even one data row")
            clipped = [
                b.accessibleName()
                for b in window.findChildren(QPushButton)
                if b.isVisible()
                and b.contentsRect().width()
                < b.fontMetrics().horizontalAdvance(b.text().replace("&&", "&"))
            ]
            if clipped:
                raise RuntimeError(f"Clipped column action labels: {clipped}")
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
                    "logical_size": [window.width(), window.height()],
                    "pixel_size": [pixmap.width(), pixmap.height()],
                    "device_pixel_ratio": pixmap.devicePixelRatio(),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "result_hash": window.current_run.result_hash if window.current_run else None,
                    "result_status": window.current_run.result.status
                    if window.current_run
                    else None,
                    "source_service_exact_equality": window.current_run is not None,
                    "visible_action_labels_fit": True,
                }
            )

    def run(window: DesignerWindow) -> None:
        for key, field in window.form.fields.items():
            if key.endswith("acknowledge_unverified"):
                field.setCurrentIndex(field.findData("true"))
        window.run_button.click()
        if window.worker is None:
            raise RuntimeError("No actual column worker")
        loop, deadline = QEventLoop(), QTimer()
        deadline.setSingleShot(True)
        deadline.timeout.connect(loop.quit)
        window.worker.finished.connect(loop.quit)
        deadline.start(30_000)
        loop.exec()
        deadline.stop()
        if window.worker.running:
            window.worker.close()
            raise RuntimeError("Column capture worker timed out")
        if window.current_run is None:
            raise RuntimeError(window.status_line.text())
        if window.current_run != service.run_section_form(
            "column_interaction", window.form.values()
        ):
            raise RuntimeError("Column UI and direct service payload differ")

    with tempfile.TemporaryDirectory(prefix="struct-ai-column-captures-") as temp:
        for theme in ("light", "dark"):
            window = DesignerWindow(
                settings=QSettings(str(Path(temp) / (theme + ".ini")), QSettings.Format.IniFormat),
                theme=theme,
            )
            try:
                window.show()
                app.processEvents()
                window.ack_checkbox.click()
                window.ack_continue.click()
                window.tool_combo.setCurrentIndex(window.tool_combo.findData("column_interaction"))
                capture(window, theme, "empty")
                if not window.load_sample("SAMPLE_column_biaxial"):
                    raise RuntimeError("Column SAMPLE failed to load")
                run(window)
                if window.current_run.result.status != "DRAFT_COLUMN_CHECKS_PASS":
                    raise RuntimeError("Passing column fixture did not pass all gates")
                window.result_tabs.setCurrentIndex(window.curve_tab)
                capture(window, theme, "pass-x")
                window.interaction_plot.axis.setCurrentIndex(1)
                capture(window, theme, "pass-y")
                window.interaction_plot.source.setCurrentIndex(0)
                capture(window, theme, "pass-raw")
                source = ROOT / "tests/fixtures/column_nonconvex.json"
                if not window.import_input_from(source):
                    raise RuntimeError("Nonconvex regression fixture failed to load")
                run(window)
                if window.current_run.result.status != "REVISE_SECTION":
                    raise RuntimeError("Known curve verification failure was falsely approved")
                window.result_tabs.setCurrentIndex(1)
                capture(window, theme, "nonconvex-checks")
                window.result_tabs.setCurrentIndex(window.curve_tab)
                window.interaction_plot.axis.setCurrentIndex(1)
                capture(window, theme, "nonconvex-curve")
            finally:
                if window.worker is not None:
                    window.worker.close()
                window.dirty = False
                window.close()
    evidence = {
        "kind": "COLUMN_OFFSCREEN_CAPTURES",
        "qt_platform": app.platformName(),
        "scale": args.scale,
        "source_file_sha256": {
            path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(
                {
                    *ROOT.glob("struct_ai/**/*.py"),
                    *ROOT.glob("struct_ai/codes/*/data/*.json"),
                    *ROOT.glob("struct_ai/gui/resources/section_samples/*.json"),
                    ROOT / "tools/make_column_screenshots.py",
                }
            )
        },
        "code_data_digest": service.list_code_constants().data_digest,
        "captures": captures,
        "native_windows_dpi_accepted": False,
        "clean_machine_accepted": False,
        "building_design_available": False,
        "note": "Actual Qt grab and isolated service. Logical sizes, not physical-screen fit.",
    }
    manifest = args.output / f"manifest-scale-{args.scale}.json"
    with manifest.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n")
    print(f"Saved {len(captures)} actual column captures: {args.output}")
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
