"""Call the direct frame service in its own spawned process for UI/service parity tests."""

from __future__ import annotations

import json
from multiprocessing.connection import Connection
from typing import Any

from struct_ai.serialization import canonical_json
from struct_ai.services.frame_jobs import FRAME_PAIR_MESSAGE_BYTES
from struct_ai.services.process_jobs import DEFAULT_MESSAGE_BYTES, ProcessJob


def _direct_service_child(request_json: str, sender: Connection) -> None:
    # Avoid importing native OpenSees into the GUI/pytest parent just for this comparison.
    from struct_ai.services import engine_service

    try:
        request = json.loads(request_json)
        if "modal_floors" in request and "grid" in request:
            run = engine_service.run_modal_frame(request)
        elif "arithmetic" in request and "grid" in request:
            run = engine_service.run_rigid_frame(request)
        elif "surface_run" in request:
            run = engine_service.run_surface_frame(request)
        elif "pair" in request:
            run = engine_service.run_grid_frame_combination(request)
        elif "grid" in request:
            run = engine_service.run_prescribed_lateral(request)
        elif "case_a" in request:
            run = engine_service.run_grid_frame_pair(request)
        else:
            run = engine_service.run_grid_frame(request)
        sender.send_bytes(
            canonical_json({"kind": "result", "run": run.model_dump(mode="json")}).encode("utf-8")
        )
    finally:
        sender.close()


def _decode(value: Any) -> Any:
    from struct_ai.services import engine_service

    return engine_service.validate_grid_frame_run(value)


def direct_frame_job(inputs: dict[str, Any]) -> ProcessJob:
    """Invoke the direct public service independently from the GUI's frame-job wrapper."""
    return ProcessJob(
        inputs,
        target=_direct_service_child,
        decode_run=_decode,
        name="direct frame service parity test",
        timeout_seconds=30.0,
        max_message_bytes=(
            FRAME_PAIR_MESSAGE_BYTES
            if "case_a" in inputs or "pair" in inputs
            else DEFAULT_MESSAGE_BYTES
        ),
    )
