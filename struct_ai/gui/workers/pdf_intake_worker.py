"""Qt supervision for PDF render/vision processes; no parsing or HTTP on the UI thread."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject

from struct_ai.gui.workers.assistant_worker import AssistantWorker, _AssistantThread
from struct_ai.gui.workers.diagnostic_worker import DiagnosticWorker
from struct_ai.services import engine_service


class _PDFThread(_AssistantThread):
    action = "inspect"
    path: Any = None
    page_number = 1
    request: Any = None
    cleanup_error: Exception | None = None

    def create_job(self) -> Any:
        return engine_service.start_pdf_intake_job(
            self.action, path=self.path, page_number=self.page_number, request=self.request
        )

    def close_job(self, job: Any) -> None:
        try:
            try:
                job.close()
            finally:
                if job.needs_release and self.request is not None:
                    engine_service.release_assistant_model(
                        self.request.endpoint, self.request.model_name
                    )
        except Exception as error:
            self.cleanup_error = error
            raise


class PDFIntakeWorker(AssistantWorker):
    """One-shot worker; cancel suppresses queued results and waits for model cleanup off-thread."""

    def __init__(
        self,
        action: str,
        *,
        path: Any = None,
        page_number: int = 1,
        request: Any = None,
        parent: QObject | None = None,
    ) -> None:
        DiagnosticWorker.__init__(self, parent, thread_class=_PDFThread)
        self._thread.action = action
        self._thread.path = path
        self._thread.page_number = page_number
        self._thread.request = request
        self._thread.cleanup_error = None
        self._thread.setObjectName("struct_ai PDF intake supervisor")
