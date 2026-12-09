"""Exercise the largest advertised multi-case frame through the worker and native UI.

Synthetic elastic mechanics only: this is neither a code load set nor building design.
The program writes files only to an explicitly supplied new scratch directory.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from struct_ai.serialization import canonical_json  # noqa: E402
from struct_ai.services import engine_service as service  # noqa: E402
from struct_ai.services.frame_multicase_jobs import MULTICASE_MESSAGE_BYTES  # noqa: E402
from tests.frame_fixture import frame_input  # noqa: E402


def exercise_maximum_ui(path: Path, output: Path, expected_hash: str, expected_text: str) -> float:
    """Open unconfirmed inputs, rerun, render and export all maximum-bound translations."""
    from PySide6.QtWidgets import QApplication

    from struct_ai.gui.app import configure_application
    from struct_ai.gui.widgets.frame_multicase import MultiFrameWidget

    app = QApplication.instance() or QApplication([])
    configure_application(app)
    panel = MultiFrameWidget()
    panel.resize(1100, 700)
    panel.show()
    app.processEvents()
    panel.set_acknowledged(True)
    started = time.monotonic()
    try:
        if not panel.open_from(path, confirmed=True) or panel.scope.isChecked():
            raise AssertionError("Maximum-size UI did not reopen unconfirmed inputs")
        panel.scope.setChecked(True)
        panel.start()
        if not panel.running:
            raise AssertionError("Maximum-size UI worker did not start")
        while panel.running and time.monotonic() - started < 300:
            app.processEvents()
            time.sleep(0.005)
        app.processEvents()
        if panel.running or panel.last_error is not None or panel.current_run is None:
            raise AssertionError(f"Maximum-size UI did not complete: {panel.last_error!r}")
        if (
            panel.current_run.result_hash != expected_hash
            or panel.translations_box.toPlainText() != expected_text
            or "preview omitted" not in panel.json_box.toPlainText().lower()
        ):
            raise AssertionError("Maximum-size UI result/translation preview differs")
        if (
            not panel.translation_report_to(output)
            or output.read_text(encoding="utf-8") != expected_text
        ):
            raise AssertionError("Maximum-size UI translation export differs")
        return time.monotonic() - started
    finally:
        panel.shutdown()
        panel.hide()
        panel.deleteLater()
        app.processEvents()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    sources = []
    for i in range(12):
        grid = frame_input(
            x_bays=3,
            y_bays=3,
            storeys=4,
            x_beam_down_kn_m=(i + 1) * 0.7,
            y_beam_down_kn_m=(i + 1) * 0.9,
            joint_fx_kn=(i - 4) * 0.35,
            joint_fy_kn=(i - 3) * 0.2,
            joint_fz_kn=-(i + 1) * 0.3,
        )
        source = service.run_grid_frame(grid)
        sources.append({"name": f"S{i + 1:02d}", "source": source.model_dump(mode="json")})
    source_s = time.monotonic() - started
    rows = [
        {
            "name": f"C{i + 1:02d}",
            "factors": [
                (-1.0 if (i + j) % 3 == 0 else 0.3 if (i + 2 * j) % 3 == 0 else 1.2)
                for j in range(12)
            ],
        }
        for i in range(64)
    ]
    data = {
        "basis_reference": "Synthetic transport bound smoke; not a code load set",
        "sources": sources,
        "combinations": rows,
        "scope_confirmed": True,
    }
    request_bytes = len(canonical_json(data).encode("utf-8"))
    job_started = time.monotonic()
    job = service.start_multicase_frame_job(data)
    events = []
    try:
        while not job.finished and time.monotonic() - job_started < 300:
            events.extend(job.poll())
            time.sleep(0.005)
        if not job.finished:
            raise RuntimeError("Multi-case worker did not finish within test limit")
    finally:
        job.close()
    errors = [event.error for event in events if event.kind == "error"]
    results = [event.run for event in events if event.kind == "result"]
    if errors or len(results) != 1 or job._exitcode != 0:
        raise RuntimeError(f"Worker failed or returned wrong terminal events: {errors!r}")
    worker_s = time.monotonic() - job_started
    run = results[0]
    envelope_bytes = len(
        canonical_json({"kind": "result", "run": run.model_dump(mode="json")}).encode("utf-8")
    )
    if envelope_bytes > MULTICASE_MESSAGE_BYTES:
        raise AssertionError("Result exceeds configured worker transport")
    path = args.output / "bound.combinations.json"
    service.save_multicase_frame_result(path, run)
    assert service.open_multicase_frame_inputs(path) == run.result.inputs
    report = service.multicase_member_report(run, 160, 1.9)
    if "C64" not in report or "All six entries in each line are concurrent" not in report:
        raise AssertionError("Maximum-row member inspection omitted results")
    translations = service.multicase_relative_translations(run)
    if len(translations.records) != 64 * 4 * 16 or len(translations.extrema) != 8:
        raise AssertionError("Maximum-size joint translation data are incomplete")
    translation_text = service.multicase_translation_report(run)
    if (
        translation_text.count("  Storey ") != 64 * 4 * 16
        or "C64" not in translation_text
        or "NOT CODE DRIFT CHECKS" not in translation_text
    ):
        raise AssertionError("Maximum-size relative-translation report is incomplete")
    translation_path = args.output / "bound-translations.txt"
    service.save_multicase_translation_report(translation_path, run)
    if translation_path.read_text(encoding="utf-8") != translation_text:
        raise AssertionError("Maximum-size relative-translation export differs")
    ui_s = exercise_maximum_ui(
        path, args.output / "bound-translations-ui.txt", run.result_hash, translation_text
    )
    print(
        json.dumps(
            {
                "scope": "Synthetic transport smoke only, not design validation",
                "grid_bays": [3, 3],
                "storeys": 4,
                "sources": 12,
                "rows": 64,
                "members": len(run.result.combinations[0].members),
                "result_hash": run.result_hash,
                "request_bytes": request_bytes,
                "worker_result_bytes": envelope_bytes,
                "worker_limit_bytes": MULTICASE_MESSAGE_BYTES,
                "pretty_file_bytes": path.stat().st_size,
                "translation_record_count": len(translations.records),
                "translation_report_bytes": translation_path.stat().st_size,
                "source_generation_seconds": round(source_s, 3),
                "worker_round_trip_seconds": round(worker_s, 3),
                "ui_open_rerun_render_export_seconds": round(ui_s, 3),
                "total_seconds": round(time.monotonic() - started, 3),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
