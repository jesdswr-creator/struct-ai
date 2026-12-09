"""Cancellable isolated source-replay and multi-case frame jobs."""

from __future__ import annotations

import json
import traceback
from multiprocessing.connection import Connection
from typing import Any

from pydantic import BaseModel

from struct_ai.exceptions import EngineeringError
from struct_ai.serialization import canonical_json
from struct_ai.services.process_jobs import MAX_MESSAGE_BYTES, ProcessJob

# Transport/deadline bounds only; they do not permit additional building scope.
MULTICASE_MESSAGE_BYTES = MAX_MESSAGE_BYTES
MULTICASE_DEADLINE_S = 240.0


def _child_main(payload_json: str, sender: Connection) -> None:
    from struct_ai.services import engine_service

    def send(payload: dict[str, Any]) -> None:
        encoded = canonical_json(payload).encode("utf-8")
        if len(encoded) > MULTICASE_MESSAGE_BYTES:
            raise ValueError("Multi-case worker message exceeds the bounded transport limit")
        sender.send_bytes(encoded)

    try:
        request = json.loads(payload_json)
        result = engine_service.run_multicase_frame(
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
                "clause": "MULTICASE FRAME WORKER (software constraint)",
                "value": type(error).__name__,
                "limit": "bounded complete inputs and clean isolated source replay",
            }
        )
        send({"kind": "error", "error": details, "technical_details": traceback.format_exc()})
    finally:
        sender.close()


def _decode_run(payload: Any) -> BaseModel:
    from struct_ai.services import engine_service

    return engine_service.validate_multicase_frame_run(payload)


class MultiFrameJob(ProcessJob):
    """Replay all sources in one disposable process; publish only after clean exit."""

    def __init__(self, inputs: Any) -> None:
        from struct_ai.services import engine_service

        checked = engine_service.validate_multicase_frame_input(inputs)
        super().__init__(
            checked.model_dump(mode="json"),
            target=_child_main,
            decode_run=_decode_run,
            name="struct_ai experimental multi-case frame",
            timeout_seconds=MULTICASE_DEADLINE_S,
            max_message_bytes=MULTICASE_MESSAGE_BYTES,
        )
