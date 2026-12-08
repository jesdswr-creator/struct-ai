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
from struct_ai.services.section_assistant import DEADLINES_S, checked_request, make_request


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
        self._needs_release = checked.action in ("suggest", "explain", "test")
        super().__init__(
            checked.model_dump(mode="json"),
            target=_child_main,
            decode_run=decode_packet,
            name="struct_ai local assistant",
        )

    @property
    def needs_release(self) -> bool:
        """Only a complete successful child reply confirms its release finally ran. Units: none."""
        return self._needs_release

    def poll(self) -> list[ServiceEvent]:
        """
        Force termination after the hard deadline, never report a timeout as success. Units: s.
        """
        if not self.finished and time.monotonic() >= self._deadline:
            # Also bound a child that sent a terminal message but failed to exit. The
            # QThread supervisor owns polling, so bounded reaping never blocks the UI.
            self.close()
            return [
                ServiceEvent(
                    kind="error",
                    error=refusal(
                        "Ollama request timed out; no output was applied. Retry or use the forms.",
                        "wall-clock deadline",
                        "bounded assistant request",
                    ).as_dict(),
                )
            ]
        events = super().poll()
        if any(event.kind == "result" for event in events):
            self._needs_release = False
        return events


def release_model(endpoint: str, model: str) -> None:
    """Bound cleanup even during slow HTTP headers using a separate process. Units: 3 + 2 s."""
    from struct_ai.services.section_assistant import validate_reply

    request = make_request("unload", endpoint, model=model)
    deadline = time.monotonic() + 3.0
    job = AssistantJob(request)
    confirmed = False
    try:
        while not job.finished and time.monotonic() < deadline:
            for event in job.poll():
                if event.kind == "result":
                    validate_reply(event.run, request)
                    confirmed = True
                elif event.kind in ("error", "cancelled"):
                    raise refusal(
                        "Model release was not confirmed. Check or stop the model in Ollama; "
                        "forms remain available.",
                        "release worker failed",
                        "successful unload and absence from /api/ps",
                    )
            if not job.finished:
                time.sleep(0.01)
        if not job.finished or not confirmed:
            raise refusal(
                "Model release timed out. Check or stop the model in Ollama; "
                "forms remain available.",
                "release wall-clock deadline",
                "3-second cleanup request plus bounded process reaping",
            )
    finally:
        job.close()
