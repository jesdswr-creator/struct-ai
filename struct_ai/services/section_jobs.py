"""Real spawned section jobs using the shared transport; no Qt or LLM. Units: field suffixes."""

from __future__ import annotations

import json
import traceback
from multiprocessing.connection import Connection
from typing import Any

from pydantic import BaseModel

from struct_ai.exceptions import EngineeringError
from struct_ai.serialization import canonical_json
from struct_ai.services.process_jobs import ProcessJob


def _child_main(payload_json: str, sender: Connection) -> None:
    """
    Invoke only the public deterministic service inside the actual child. Units: input-defined.
    """
    from struct_ai.services import engine_service

    def send(payload: dict[str, Any]) -> None:
        sender.send_bytes(canonical_json(payload).encode("utf-8"))

    try:
        request = json.loads(payload_json)
        run = engine_service.run_section_form(
            request["tool_id"],
            request["fields"],
            progress=lambda message: send({"kind": "progress", "message": message}),
        )
        send({"kind": "result", "run": run.model_dump(mode="json")})
    except Exception as error:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "SECTION WORKER (software failure, not an IS-code clause)",
                "value": type(error).__name__,
                "limit": "successful validated section execution",
            }
        )
        send({"kind": "error", "error": details, "technical_details": traceback.format_exc()})
    finally:
        sender.close()


def _decode_run(payload: Any) -> BaseModel:
    """
    Revalidate result fields, checks and hash across the JSON boundary. Units: payload-defined.
    """
    from struct_ai.services import engine_service

    return engine_service.validate_section_run(payload)


class SectionJob(ProcessJob):
    """A real cancellable calculation, never a mocked worker result. Units: field suffixes."""

    def __init__(self, tool_id: str, fields: dict[str, str]) -> None:
        """Copy bounded form text before starting a child. Units: field suffixes."""
        from struct_ai.services.section_forms import validate_draft_fields

        checked = validate_draft_fields(tool_id, fields)
        super().__init__(
            {"tool_id": tool_id, "fields": checked},
            target=_child_main,
            decode_run=_decode_run,
            name="struct_ai section calculation",
        )
