"""Spawned OpenSees regular-grid jobs with bounded messages and cancellable isolation."""

from __future__ import annotations

import json
import traceback
from multiprocessing.connection import Connection
from typing import Any

from pydantic import BaseModel

from struct_ai.exceptions import EngineeringError
from struct_ai.serialization import canonical_json
from struct_ai.services.process_jobs import ProcessJob

# Software wall-clock limit for this small bounded model; not an engineering criterion.
FRAME_DEADLINE_S = 60.0


def _child_main(payload_json: str, sender: Connection) -> None:
    """One child process owns the OpenSees global domain and sends validated JSON."""
    from struct_ai.services import engine_service

    def send(payload: dict[str, Any]) -> None:
        sender.send_bytes(canonical_json(payload).encode("utf-8"))

    try:
        request = json.loads(payload_json)
        result = engine_service.run_grid_frame(
            request, progress=lambda message: send({"kind": "progress", "message": message})
        )
        send({"kind": "result", "run": result.model_dump(mode="json")})
    except Exception as error:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "EXPERIMENTAL FRAME WORKER (software constraint)",
                "value": type(error).__name__,
                "limit": "successful validated isolated frame run",
            }
        )
        send({"kind": "error", "error": details, "technical_details": traceback.format_exc()})
    finally:
        sender.close()


def _decode_run(payload: Any) -> BaseModel:
    from struct_ai.services import engine_service

    return engine_service.validate_grid_frame_run(payload)


class GridFrameJob(ProcessJob):
    """One bounded process per run; cancellation terminates and reaps the child."""

    def __init__(self, inputs: Any) -> None:
        from struct_ai.services import engine_service

        checked = engine_service.validate_grid_frame_input(inputs)
        super().__init__(
            checked.model_dump(mode="json"),
            target=_child_main,
            decode_run=_decode_run,
            name="struct_ai experimental frame analysis",
            timeout_seconds=FRAME_DEADLINE_S,
        )
