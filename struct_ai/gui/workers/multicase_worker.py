"""Qt supervisor for isolated experimental multi-case source replay."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject

from struct_ai.gui.workers.diagnostic_worker import DiagnosticWorker, _ServiceThread
from struct_ai.services import engine_service


class _MultiFrameThread(_ServiceThread):
    inputs: Any = None

    def create_job(self) -> Any:
        return engine_service.start_multicase_frame_job(self.inputs)


class MultiFrameWorker(DiagnosticWorker):
    """One-shot supervisor with queued terminal delivery and cancellation."""

    def __init__(self, inputs: Any, parent: QObject | None = None) -> None:
        super().__init__(parent, thread_class=_MultiFrameThread)
        self._thread.inputs = inputs
        self._thread.setObjectName("struct_ai multi-case frame supervisor")

    def start(self, fields: dict[str, str] | None = None) -> None:
        if fields is not None:
            raise ValueError("Multi-case worker receives validated inputs at construction")
        super().start({})
