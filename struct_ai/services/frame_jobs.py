"""Spawned OpenSees regular-grid jobs with bounded messages and cancellable isolation."""

from __future__ import annotations

import json
import traceback
from multiprocessing.connection import Connection
from typing import Any

from pydantic import BaseModel

from struct_ai.exceptions import EngineeringError
from struct_ai.serialization import canonical_json
from struct_ai.services.process_jobs import DEFAULT_MESSAGE_BYTES, ProcessJob

# Software transport/time limits for this small bounded model, not engineering criteria.
FRAME_DEADLINE_S = 60.0
FRAME_PAIR_MESSAGE_BYTES = 2_000_000


def _child_main(payload_json: str, sender: Connection) -> None:
    """One child process owns the OpenSees global domain and sends validated JSON."""
    from struct_ai.services import engine_service

    def send(payload: dict[str, Any]) -> None:
        sender.send_bytes(canonical_json(payload).encode("utf-8"))

    try:
        request = json.loads(payload_json)
        if isinstance(request, dict) and "modal_floors" in request and "grid" in request:
            run = engine_service.run_modal_frame
        elif isinstance(request, dict) and "arithmetic" in request and "grid" in request:
            run = engine_service.run_rigid_frame
        elif isinstance(request, dict) and "surface_run" in request:
            run = engine_service.run_surface_frame
        elif isinstance(request, dict) and "pair" in request:
            run = engine_service.run_grid_frame_combination
        elif isinstance(request, dict) and "grid" in request:
            run = engine_service.run_prescribed_lateral
        elif isinstance(request, dict) and "case_a" in request:
            run = engine_service.run_grid_frame_pair
        else:
            run = engine_service.run_grid_frame
        result = run(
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
        from struct_ai.arms.frame_combination_models import GridFrameCombinationInput
        from struct_ai.arms.frame_lateral_models import PrescribedLateralInput
        from struct_ai.arms.frame_modal_models import ModalFrameInput
        from struct_ai.arms.frame_pair_models import GridFramePairInput
        from struct_ai.arms.frame_rigid_models import RigidFrameInput
        from struct_ai.arms.frame_surface_models import SurfaceFrameInput
        from struct_ai.services import engine_service

        modal = isinstance(inputs, ModalFrameInput) or (
            isinstance(inputs, dict) and "modal_floors" in inputs and "grid" in inputs
        )
        rigid = isinstance(inputs, RigidFrameInput) or (
            isinstance(inputs, dict) and "arithmetic" in inputs and "grid" in inputs
        )
        surface = isinstance(inputs, SurfaceFrameInput) or (
            isinstance(inputs, dict) and "surface_run" in inputs
        )
        lateral = isinstance(inputs, PrescribedLateralInput) or (
            isinstance(inputs, dict) and "grid" in inputs and not surface
        )
        combination = isinstance(inputs, GridFrameCombinationInput) or (
            isinstance(inputs, dict) and "pair" in inputs
        )
        pair = isinstance(inputs, GridFramePairInput) or (
            isinstance(inputs, dict) and "case_a" in inputs
        )
        if modal:
            checked = engine_service.validate_modal_frame_input(inputs)
        elif rigid:
            checked = engine_service.validate_rigid_frame_input(inputs)
        elif surface:
            checked = engine_service.validate_surface_frame_input(inputs)
        elif combination:
            checked = engine_service.validate_grid_frame_combination_input(inputs)
        elif lateral:
            checked = engine_service.validate_prescribed_lateral_input(inputs)
        elif pair:
            checked = engine_service.validate_grid_frame_pair_input(inputs)
        else:
            checked = engine_service.validate_grid_frame_input(inputs)
        super().__init__(
            checked.model_dump(mode="json"),
            target=_child_main,
            decode_run=_decode_run,
            name="struct_ai experimental frame analysis",
            timeout_seconds=FRAME_DEADLINE_S,
            max_message_bytes=FRAME_PAIR_MESSAGE_BYTES
            if pair or combination
            else DEFAULT_MESSAGE_BYTES,
        )
