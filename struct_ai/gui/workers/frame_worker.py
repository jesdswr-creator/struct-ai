"""Qt supervisor for a spawned experimental space-frame analysis."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject

from struct_ai.gui.workers.diagnostic_worker import DiagnosticWorker, _ServiceThread
from struct_ai.services import engine_service


class _FrameThread(_ServiceThread):
    inputs: Any = None

    def create_job(self) -> Any:
        return engine_service.start_grid_frame_job(self.inputs)


class FrameWorker(DiagnosticWorker):
    """One-shot worker with queued terminal delivery and late-result suppression."""

    def __init__(self, inputs: Any, parent: QObject | None = None) -> None:
        super().__init__(parent, thread_class=_FrameThread)
        self._thread.inputs = inputs
        self._thread.setObjectName("struct_ai experimental frame supervisor")

    def start(self, fields: dict[str, str] | None = None) -> None:
        if fields is not None:
            raise ValueError("Frame worker receives validated inputs at construction")
        super().start({})
