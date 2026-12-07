"""Integrity-bound, new-only experimental frame evidence, not a building project."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from struct_ai.arms.frame_models import GridFrameInput, GridFrameRun
from struct_ai.exceptions import InputOutOfRange
from struct_ai.services.section_workspace import _decode_object, _write_new, read_text


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="EXPERIMENTAL FRAME FILE (software contract)",
        value=value,
        limit="bounded intact experimental result JSON; reopen inputs and rerun",
    )


def validate_run(value: Any) -> GridFrameRun:
    try:
        # Revalidate even already-instantiated models rather than trusting a constructed object.
        if isinstance(value, GridFrameRun):
            value = value.model_dump(mode="json", warnings="error")
        return GridFrameRun.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError) as error:
        raise _error(
            "Invalid or altered experimental frame result; not accepted.", str(error)
        ) from error


def save_result(path: Path, value: Any) -> str:
    checked = validate_run(value)
    return _write_new(path, checked.model_dump_json(indent=2) + "\n")


def open_inputs(path: Path) -> GridFrameInput:
    """Verify stored evidence then return only its inputs; never restore it as a current result."""
    try:
        value = _decode_object(read_text(path))
        return validate_run(value).result.inputs
    except InputOutOfRange:
        raise
    except (ValidationError, ValueError, TypeError) as error:
        raise _error("Could not open experimental frame evidence.", str(error)) from error
