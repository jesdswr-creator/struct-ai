"""Spawned, deadline-bound PDF rendering and local vision transport; no Qt in child."""

from __future__ import annotations

import json
import time
from multiprocessing.connection import Connection
from pathlib import Path
from typing import Any

from struct_ai.exceptions import EngineeringError
from struct_ai.serialization import canonical_json
from struct_ai.services.assistant_models import refusal
from struct_ai.services.pdf_layout import checked_vision_request, validate_page, validate_vision
from struct_ai.services.process_jobs import ProcessJob, ServiceEvent

PDF_DEADLINE_S = 30.0
VISION_DEADLINE_S = 180.0


def _child_main(payload_json: str, sender: Connection) -> None:
    """Don't forward document paths, private text, image bytes or tracebacks in error logs."""
    from struct_ai.services import engine_service

    def send(data: dict[str, Any]) -> None:
        sender.send_bytes(canonical_json(data).encode("utf-8"))

    try:
        payload = json.loads(payload_json)

        def notify(text: str) -> None:
            send({"kind": "progress", "message": text})

        if payload["action"] == "inspect":
            notify("Rendering the selected PDF page locally…")
            result = engine_service.inspect_layout_pdf(
                Path(payload["path"]), payload["page_number"]
            )
        else:
            result = engine_service.review_layout_pdf(payload["request"], progress=notify)
        send({"kind": "result", "run": result.model_dump(mode="json")})
    except Exception as error:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else refusal(
                "PDF intake task failed. No result was applied.",
                type(error).__name__,
                "readable bounded PDF or completed local model review",
            ).as_dict()
        )
        send(
            {
                "kind": "error",
                "error": details,
                "technical_details": "PDF intake worker: "
                + type(error).__name__
                + ". Document paths, images, PDF text and model replies are not logged.",
            }
        )
    finally:
        sender.close()


class PDFIntakeJob(ProcessJob):
    """One render or one observation request; late results discarded by the GUI worker."""

    def __init__(
        self, action: str, *, path: Path | None = None, page_number: int = 1, request: Any = None
    ) -> None:
        if action == "inspect":
            if (
                path is None
                or not 1 <= len(str(path)) <= 4096
                or "\x00" in str(path)
                or type(page_number) is not int
                or not 1 <= page_number <= 50
                or request is not None
            ):
                raise refusal(
                    "Invalid PDF selection.", "selection", "one PDF path and page 1 to 50"
                )
            payload = {"action": "inspect", "path": str(path), "page_number": page_number}
            decoder = validate_page
            self._needs_release = False
            deadline = PDF_DEADLINE_S
        elif action == "vision":
            checked = checked_vision_request(request)
            if path is not None:
                raise refusal(
                    "Unexpected PDF path in vision request.", "path", "selected page only"
                )
            payload = {"action": "vision", "request": checked.model_dump(mode="json")}

            def decoder(value: Any) -> Any:
                return validate_vision(value, checked)

            self._needs_release = True
            deadline = VISION_DEADLINE_S
        else:
            raise refusal("Unsupported PDF action.", "action", "inspect or vision")
        self._deadline = time.monotonic() + deadline
        super().__init__(
            payload, target=_child_main, decode_run=decoder, name="struct_ai PDF intake"
        )

    @property
    def needs_release(self) -> bool:
        return self._needs_release

    def poll(self) -> list[ServiceEvent]:
        if not self.finished and time.monotonic() >= self._deadline:
            self.close()
            return [
                ServiceEvent(
                    kind="error",
                    error=refusal(
                        "PDF task timed out. Nothing was applied.",
                        "wall-clock deadline",
                        "bounded local PDF or vision task",
                    ).as_dict(),
                )
            ]
        events = super().poll()
        if any(event.kind == "result" for event in events):
            self._needs_release = False
        return events
