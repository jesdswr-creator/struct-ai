"""Spawned diagnostic adapter; shared tested process lifecycle. Units: payload-specific."""

from __future__ import annotations

import json
import traceback
from multiprocessing.connection import Connection
from typing import Any

from struct_ai.arms.diagnostic_models import DiagnosticRun
from struct_ai.exceptions import EngineeringError
from struct_ai.serialization import canonical_json
from struct_ai.services.process_jobs import ProcessJob, ServiceEvent

# Retained public event spelling for callers of the original diagnostic service.
DiagnosticEvent = ServiceEvent


def _child_main(payload_json: str, sender: Connection) -> None:
    """Enter the public service inside a fresh process. Units: explicit in form field names."""
    from struct_ai.services import engine_service

    def send(payload: dict[str, Any]) -> None:
        """Use JSON bytes, not unvalidated result objects, across the pipe. Units: unchanged."""
        sender.send_bytes(canonical_json(payload).encode("utf-8"))

    try:
        run = engine_service.run_diagnostic_form(
            json.loads(payload_json),
            progress=lambda stage: send({"kind": "progress", "message": stage}),
        )
        send({"kind": "result", "run": run.model_dump(mode="json")})
    except Exception as error:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "DIAGNOSTIC WORKER (software failure, not an IS-code clause)",
                "value": type(error).__name__,
                "limit": "successful validated diagnostic execution",
            }
        )
        send({"kind": "error", "error": details, "technical_details": traceback.format_exc()})
    finally:
        sender.close()


def _decode_run(payload: Any) -> DiagnosticRun:
    """Validate the complete diagnostic payload and integrity hash. Units: payload-specific."""
    return DiagnosticRun.model_validate_json(canonical_json(payload))


class DiagnosticJob(ProcessJob):
    """
    Use the same real child and JSON integrity checks as the original diagnostic. Units: kN, m.
    """

    def __init__(self, form_fields: dict[str, str]) -> None:
        """Start the diagnostic with explicit copied fields; no Qt or LLM. Units: field suffixes."""
        super().__init__(
            form_fields, target=_child_main, decode_run=_decode_run, name="struct_ai diagnostic"
        )
