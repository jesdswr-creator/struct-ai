"""Capture the actual nine-page section workspace, never fabricated building results. Units: px."""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import sys
import tempfile
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> int:
    """Run a real SAMPLE worker, then grab each requested page/theme/size. Units: logical px."""
    parser = argparse.ArgumentParser(
        description="Actual native section desktop, offscreen evidence"
    )
    parser.add_argument("--output", type=Path, default=Path("docs/screenshots/desktop"))
    parser.add_argument("--scale", choices=("1", "1.25", "1.5"), default="1")
    parser.add_argument("--sizes", default="1366x768,1920x1080")
    parser.add_argument("--pages", default="all")
    args = parser.parse_args()
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QT_SCALE_FACTOR"] = args.scale
    started = perf_counter()

    # No Qt imports in spawned section children.
    from PySide6.QtCore import QEventLoop, QSettings, Qt, QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication, QLabel, QPushButton

    from struct_ai.gui.app import configure_application
    from struct_ai.gui.desktop_window import PAGES, DesignerWindow
    from struct_ai.services import engine_service

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication([])
    configure_application(app)
    args.output.mkdir(parents=True, exist_ok=True)
    selected_pages = PAGES if args.pages == "all" else tuple(args.pages.split(","))
    if set(selected_pages) - set(PAGES):
        parser.error("--pages must be 'all' or exact comma-separated page names")
    manifest, measurements = [], []

    def run(window: DesignerWindow) -> None:
        window.run_button.click()
        loop, deadline = QEventLoop(), QTimer()
        deadline.setSingleShot(True)
        deadline.timeout.connect(loop.quit)
        window.worker.finished.connect(loop.quit)
        deadline.start(30_000)
        loop.exec()
        deadline.stop()
        if window.worker.running:
            window.worker.close()
            raise RuntimeError("Actual screenshot calculation timed out")
        if window.current_run is None:
            raise RuntimeError("No actual screenshot result: " + window.status_line.text())

    def capture(window: DesignerWindow, theme: str, dimensions: str, page: str, state: str) -> None:
        begin = perf_counter()
        window.show_page(page)
        app.processEvents()
        elapsed = perf_counter() - begin
        # Full-width project metrics wrap; check their allocated text bounds. Buttons must
        # fit (excluding the deliberately horizontally scrollable result table cells).
        clipped = []
        for control in window.findChildren(QPushButton):
            if control.isVisible():
                text = control.text().replace("&&", "&")
                if control.contentsRect().width() < control.fontMetrics().horizontalAdvance(text):
                    clipped.append(control.accessibleName())
        for control in window.page_widgets["Project"].findChildren(QLabel):
            if (
                control.isVisible()
                and control.property("role") == "title"
                and control.height() < control.fontMetrics().height()
            ):
                clipped.append(control.text())
        if clipped:
            raise RuntimeError(f"Visible controls/metrics do not fit: {clipped}")
        if not window.draft_notice.isVisible():
            raise RuntimeError("Permanent engineer-review notice is not visible")
        pixmap = window.grab()
        slug = page.lower().replace(" & ", "-").replace(" ", "-")
        name = f"{theme}-{dimensions}-scale-{args.scale}-{slug}-{state}.png"
        if not pixmap.save(str(args.output / name)):
            raise OSError(f"Could not save {name}")
        manifest.append(
            {
                "file": name,
                "theme": theme,
                "page": page,
                "state": state,
                "logical_size": [window.width(), window.height()],
                "pixel_size": [pixmap.width(), pixmap.height()],
                "device_pixel_ratio": pixmap.devicePixelRatio(),
                "result_hash": window.current_run.result_hash if window.current_run else None,
                "page_switch_and_process_events_ms": elapsed * 1000,
                "visible_action_text_and_project_metric_height_fit": True,
                "evidence": "Actual PySide6 widget.grab; real isolated SAMPLE section service",
                "building_design_available": False,
            }
        )

    with tempfile.TemporaryDirectory(prefix="struct-ai-desktop-captures-") as temporary:
        for theme in ("light", "dark"):
            settings = QSettings(str(Path(temporary) / f"{theme}.ini"), QSettings.Format.IniFormat)
            window = DesignerWindow(settings=settings, theme=theme)
            window.show()
            app.processEvents()
            first_paint = perf_counter() - started
            if window.acknowledgement_dialog is None:
                raise RuntimeError("First-run review did not open")
            window.ack_checkbox.click()
            window.ack_continue.click()
            if not window.acknowledged:
                raise RuntimeError("Explicit draft review failed")
            if not window.load_sample("SAMPLE_beam_rectangular"):
                raise RuntimeError("Could not opt into the packaged SAMPLE")
            for path, acknowledgement in window.form.fields.items():
                if path.endswith("acknowledge_unverified"):
                    acknowledgement.setCurrentIndex(acknowledgement.findData("true"))
            window.show_page("Beams")
            run(window)
            expected = engine_service.run_section_form("flexure_design", window.form.values())
            if window.current_run != expected:
                raise RuntimeError("Displayed SAMPLE does not match the deterministic service")
            for dimensions in args.sizes.split(","):
                width, height = map(int, dimensions.split("x"))
                window.resize(width, height)
                app.processEvents()
                for page in selected_pages:
                    capture(window, theme, dimensions, page, "sample-checked")
            measurements.append(
                {
                    "theme": theme,
                    "first_window_seconds_from_gui_import_start": first_paint,
                    "note": "First theme only measures startup; not frozen or clean-machine",
                }
            )
            if args.scale == "1" and args.pages == "all":
                window.resize(1366, 768)
                window.show_page("Beams")
                window.toggle_assistant()
                app.processEvents()
                capture(window, theme, "1366x768", "Beams", "assistant-unavailable")
                window.toggle_assistant()
                window.replace_form(
                    "shear_torsion", engine_service.blank_section_form("shear_torsion")
                )
                if not window.load_sample("SAMPLE_beam_shear"):
                    raise RuntimeError("Could not opt into failed-check SAMPLE")
                for path, acknowledgement in window.form.fields.items():
                    if path.endswith("acknowledge_unverified"):
                        acknowledgement.setCurrentIndex(acknowledgement.findData("true"))
                window.form.fields["stirrups.spacing_mm"].setText("1000")
                run(window)
                if window.current_run.result.status != "REVISE_SECTION":
                    raise RuntimeError("Known failing provision did not retain REVISE_SECTION")
                window.show_page("Checks")
                window.failed_only.click()
                capture(window, theme, "1366x768", "Checks", "sample-revise-failed-only")
            # Script teardown only, not weakening the normal application's dirty confirmation.
            window.dirty = False
            window.close()
    evidence = {
        "kind": "SECTION_DESKTOP_OFFSCREEN_CAPTURES",
        "qt_platform": app.platformName(),
        "scale": args.scale,
        "captures": manifest,
        "measurements": measurements,
        "native_windows_dpi_accepted": False,
        "clean_machine_accepted": False,
        "note": "Logical dimensions scale to physical pixels; not a physical-screen fit claim.",
    }
    (args.output / f"manifest-scale-{args.scale}.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Saved {len(manifest)} actual desktop captures to {args.output}")
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
