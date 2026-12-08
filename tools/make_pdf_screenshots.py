"""Capture actual PDF intake widgets with a fixed synthetic document, not project data."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QSettings  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from struct_ai.gui.app import configure_application  # noqa: E402
from struct_ai.gui.assistant_smoke import require, wait_for  # noqa: E402
from struct_ai.gui.desktop_window import DesignerWindow  # noqa: E402
from struct_ai.gui.pdf_intake_smoke import SYNTHETIC_PDF_SHA256  # noqa: E402
from tests.pdf_layout_fixtures import sample_pdf  # noqa: E402


def main() -> int:
    """Capture a real source UI/worker in offscreen Qt at one logical size and scale."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    data = sample_pdf()
    require(hashlib.sha256(data).hexdigest() == SYNTHETIC_PDF_SHA256, "Fixture changed")
    app = QApplication([])
    configure_application(app)
    require(app.platformName() == "offscreen", "These captures are source/offscreen only")
    images = []
    with tempfile.TemporaryDirectory(prefix="synthetic-pdf-capture-") as temporary:
        pdf = Path(temporary) / "synthetic.pdf"
        pdf.write_bytes(data)
        settings = QSettings(str(Path(temporary) / "settings.ini"), QSettings.Format.IniFormat)
        window = DesignerWindow(settings=settings, theme="light")
        try:
            window.resize(1366, 768)
            window.show()
            wait_for(lambda: window.acknowledgement_dialog is not None)
            window.ack_checkbox.click()
            window.ack_continue.click()
            require(window.acknowledged, "Initial acknowledgement did not complete")
            panel = window.building_intake
            panel.tabs.setCurrentIndex(1)
            panel.inspect_path(pdf, 1)
            wait_for(lambda: panel.worker is not None and not panel.running)
            require(
                panel.last_error is None
                and panel.page is not None
                and panel.page.page.document_sha256 == SYNTHETIC_PDF_SHA256
                and "C1 400 x 400 mm" in panel.text.toPlainText()
                and not panel.consent.isChecked()
                and window.current_run is None,
                "Synthetic source page/consent was not intact",
            )
            for theme in ("light", "dark"):
                window.apply_theme(theme, persist=False)
                app.processEvents()
                image = window.grab()
                require(image.width() == 1366 and image.height() == 768, "Unexpected image size")
                require(image.devicePixelRatio() == 1.0, "Use logical scale 1 for these captures")
                path = output / f"{theme}-1366x768-synthetic-pdf.png"
                require(image.save(str(path)), "Could not save actual Qt capture")
                images.append(
                    {"name": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                )
            manifest = {
                "kind": "SYNTHETIC_SOURCE_PDF_INTAKE_CAPTURES",
                "qt_platform": app.platformName(),
                "size": [1366, 768],
                "device_pixel_ratio": 1,
                "synthetic_pdf_sha256": SYNTHETIC_PDF_SHA256,
                "page_sha256": panel.page.page_hash,
                "real_project_pdf_evidence": False,
                "live_model_evidence": False,
                "native_windows_dpi_accepted": False,
                "engineering_accepted": False,
                "images": images,
            }
            (output / "manifest.json").write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
            )
            print(json.dumps(manifest, sort_keys=True))
        finally:
            window.dirty = False
            window.building_intake._dirty = False
            window.close()
            app.processEvents()
            app.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
