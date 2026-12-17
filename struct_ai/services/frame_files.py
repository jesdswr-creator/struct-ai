"""Integrity-bound, new-only experimental frame evidence, not a building project."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from struct_ai.arms.frame_combination_models import (
    GridFrameCombinationInput,
    GridFrameCombinationRun,
)
from struct_ai.arms.frame_lateral_models import PrescribedLateralInput, PrescribedLateralRun
from struct_ai.arms.frame_modal_models import ModalFrameInput, ModalFrameRun
from struct_ai.arms.frame_models import (
    GridFrameBeamPatternInput,
    GridFrameInput,
    GridFrameRun,
    GridFrameStoreyInput,
)
from struct_ai.arms.frame_pair_models import GridFramePairInput, GridFramePairRun
from struct_ai.arms.frame_rigid_models import RigidFrameInput, RigidFrameRun
from struct_ai.arms.frame_surface_models import SurfaceFrameInput, SurfaceFrameRun
from struct_ai.exceptions import InputOutOfRange
from struct_ai.services.section_workspace import _decode_object, _write_new, read_text

# The pair stores two complete cases and per-member extrema. Keep persistence bounded
# with headroom for the maximum grid; section workspaces retain their original limit.
FRAME_FILE_BYTES = 4_000_000


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="EXPERIMENTAL FRAME FILE (software contract)",
        value=value,
        limit="bounded intact experimental result JSON; reopen inputs and rerun",
    )


def validate_run(
    value: Any,
) -> (
    GridFrameRun
    | GridFramePairRun
    | GridFrameCombinationRun
    | PrescribedLateralRun
    | SurfaceFrameRun
    | RigidFrameRun
    | ModalFrameRun
):
    try:
        # Revalidate even already-instantiated models rather than trusting a constructed object.
        if isinstance(
            value,
            GridFrameRun
            | GridFramePairRun
            | GridFrameCombinationRun
            | PrescribedLateralRun
            | SurfaceFrameRun
            | RigidFrameRun
            | ModalFrameRun,
        ):
            value = value.model_dump(mode="json", warnings="error")
        result = value.get("result") if isinstance(value, dict) else None
        revision = result.get("analysis_revision") if isinstance(result, dict) else None
        if revision == "regular-elastic-rigid-floor-modal-v1":
            model = ModalFrameRun
        elif revision == "regular-elastic-rigid-diaphragm-arithmetic-v1":
            model = RigidFrameRun
        elif revision == "regular-elastic-grid-surface-load-v1":
            model = SurfaceFrameRun
        elif revision == "regular-elastic-grid-manual-combination-v1":
            model = GridFrameCombinationRun
        elif revision == "regular-elastic-grid-prescribed-lateral-v1":
            model = PrescribedLateralRun
        elif revision == "regular-elastic-grid-two-case-v1":
            model = GridFramePairRun
        else:
            model = GridFrameRun
        return model.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, ArithmeticError, RecursionError) as error:
        raise _error(
            "Invalid or altered experimental frame result; not accepted.", str(error)
        ) from error


def save_result(path: Path, value: Any) -> str:
    checked = validate_run(value)
    return _write_new(path, checked.model_dump_json(indent=2) + "\n", max_bytes=FRAME_FILE_BYTES)


def open_inputs(
    path: Path,
) -> (
    GridFrameInput
    | GridFramePairInput
    | GridFrameCombinationInput
    | PrescribedLateralInput
    | SurfaceFrameInput
    | RigidFrameInput
    | ModalFrameInput
):
    """Verify stored evidence then return only its inputs; never restore it as a current result."""
    try:
        value = _decode_object(
            read_text(path, max_bytes=FRAME_FILE_BYTES), max_bytes=FRAME_FILE_BYTES
        )
        inputs = validate_run(value).result.inputs
        if isinstance(inputs, GridFrameStoreyInput):
            raise _error(
                "Open the complete lateral-pattern file, not an inner solved case.", path.name
            )
        if isinstance(inputs, GridFrameBeamPatternInput):
            raise _error(
                "Open the complete surface-frame file, not an inner solved case.", path.name
            )
        return inputs
    except InputOutOfRange:
        raise
    except (ValidationError, ValueError, TypeError) as error:
        raise _error("Could not open experimental frame evidence.", str(error)) from error
