"""Cancellable one-shot Ollama jobs; real HTTP runs in a bounded spawned process. Units: s/text."""

from __future__ import annotations

import json
import time
from multiprocessing.connection import Connection
from typing import Any

from struct_ai.exceptions import EngineeringError
from struct_ai.serialization import canonical_json
from struct_ai.services.assistant_models import decode_packet, refusal
from struct_ai.services.process_jobs import ProcessJob, ServiceEvent
from struct_ai.services.section_assistant import DEADLINES_S, checked_request


def _child_main(payload_json: str, sender: Connection) -> None:
    """
    Use only the public service; never expose private prompts in error tracebacks. Units:
    source.
    """
    from struct_ai.services import engine_service

    def send(data: dict[str, Any]) -> None:
        sender.send_bytes(canonical_json(data).encode("utf-8"))

    try:
        reply = engine_service.run_assistant_request(
            json.loads(payload_json),
            progress=lambda message: send({"kind": "progress", "message": message}),
        )
        send({"kind": "result", "run": reply.model_dump(mode="json")})
    except Exception as error:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else refusal(
                "Local assistant failed. Nothing was applied; forms remain available.",
                type(error).__name__,
                "valid local server response and schema-safe review",
            ).as_dict()
        )
        send(
            {
                "kind": "error",
                "error": details,
                "technical_details": "Assistant process failed: "
                + type(error).__name__
                + (
                    ". Raw prompts, replies and tracebacks are deliberately excluded from "
                    "operational logs."
                ),
            }
        )
    finally:
        sender.close()


class AssistantJob(ProcessJob):
    """Process transport plus a hard wall-clock bound, including slow HTTP headers. Units: s."""

    def __init__(self, request: Any) -> None:
        """
        Validate/copy context before starting; no network request on the caller thread. Units:
        source.
        """
        checked = checked_request(request)
        self._deadline = time.monotonic() + DEADLINES_S[checked.action]
        self._timed_out = False
        super().__init__(
            checked.model_dump(mode="json"),
            target=_child_main,
            decode_run=decode_packet,
            name="struct_ai local assistant",
        )

    def poll(self) -> list[ServiceEvent]:
        """
        Force termination after the hard deadline, never report a timeout as success. Units: s.
        """
        if not self.finished and not self._terminal and time.monotonic() >= self._deadline:
            self._timed_out = True
            self.cancel()
        events = super().poll()
        if self._timed_out:
            return [
                ServiceEvent(
                    kind="error",
                    error=refusal(
                        "Ollama request timed out; no output was applied. Retry or use the forms.",
                        "wall-clock deadline",
                        "bounded assistant request",
                    ).as_dict(),
                )
                if event.kind == "cancelled"
                else event
                for event in events
            ]
        return events
