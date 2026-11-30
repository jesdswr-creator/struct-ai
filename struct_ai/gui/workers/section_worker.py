"""Qt adapter for existing real section process jobs. Units: explicit form labels."""

from __future__ import annotations

from PySide6.QtCore import QObject

from struct_ai.gui.workers.diagnostic_worker import DiagnosticWorker


class SectionWorker(DiagnosticWorker):
    """
    Reuse cancellation, queued-delivery and cleanup guarantees; no UI-side maths. Units: source.
    """

    def __init__(self, tool_id: str, parent: QObject | None = None) -> None:
        """
        Select the public section service before starting the one-shot supervisor. Units: none.
        """
        super().__init__(parent)
        self._thread.tool_id = tool_id
        self._thread.setObjectName("struct_ai section service supervisor")
