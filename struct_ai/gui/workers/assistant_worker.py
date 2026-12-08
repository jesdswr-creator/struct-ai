"""Qt supervision of local HTTP processes; no network/model work on the UI thread. Units: text."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Slot

from struct_ai.exceptions import EngineeringError
from struct_ai.gui.workers.diagnostic_worker import DiagnosticWorker, _ServiceThread
from struct_ai.services import engine_service


class _AssistantThread(_ServiceThread):
    """
    Release after cancellation, hard timeout or abnormal exit, never on the GUI thread. Units: s.
    """

    request: Any = None
    cleanup_error: Exception | None = None

    def create_job(self) -> Any:
        """Invoke only the sole public service boundary. Units: explicit request context."""
        return engine_service.start_assistant_job(self.request)

    def close_job(self, job: Any) -> None:
        """Cancel closes HTTP first; request release off-thread before declaring idle. Units: s."""
        try:
            try:
                job.close()
            finally:
                # A killed/timed-out child cannot execute its service finally. A decoded
                # successful result, not just terminal/error status, proves release ran.
                if job.needs_release:
                    engine_service.release_assistant_model(
                        self.request.endpoint, self.request.model_name
                    )
        except Exception as error:
            self.cleanup_error = error
            raise

    def _report_failure(self, error: Exception) -> None:
        """No prompt/reply traceback in logs; failures remain explicit and copyable. Units: text."""
        payload = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": "Assistant worker could not finish safely. Nothing was applied.",
                "clause": "LOCAL ASSISTANT WORKER (software constraint)",
                "value": type(error).__name__,
                "limit": "successful request and cleanup; stop Ollama manually if release failed",
            }
        )
        self.infrastructure_failed.emit(
            payload,
            "Assistant supervisor: "
            + type(error).__name__
            + ". Private prompts, raw replies and tracebacks are not logged.",
        )


class AssistantWorker(DiagnosticWorker):
    """One-shot queued delivery with late-result suppression and explicit release. Units: text."""

    def __init__(self, request: Any, parent: QObject | None = None) -> None:
        """
        Receive an already validated service request; no network operation here. Units: source.
        """
        super().__init__(parent, thread_class=_AssistantThread)
        self._thread.request = request
        self._thread.setObjectName("struct_ai local assistant supervisor")

    def start(self, fields: dict[str, str] | None = None) -> None:
        """
        Start the copied request; this worker does not accept a second form context. Units:
        none.
        """
        if fields:
            raise ValueError("Assistant context must be set by its explicit service request")
        super().start({})

    @Slot(object, str)
    def _forward_failure(self, error: dict[str, Any], technical_details: str) -> None:
        """Ignore late errors; close reports cleanup failure synchronously. Units: text."""
        if not self._closing:
            super()._forward_failure(error, technical_details)

    def close(self) -> None:
        """Do not hide a cleanup failure in signals queued behind a window-close wait. Units: s."""
        was_running = self.running
        super().close()
        if was_running and self._thread.cleanup_error is not None:
            # The window must remain open long enough to present this failure. A later
            # explicit retry may close it; an already-presented failure is not retried here.
            raise self._thread.cleanup_error
