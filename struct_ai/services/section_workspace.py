"""Bounded section-draft persistence; NOT BuildingInput or a complete project. Units: payload."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, Field, ValidationError, model_validator

from struct_ai import __version__
from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services.section_forms import SHEAR_SCOPE_FIELDS, blank_fields, validate_draft_fields

MAX_FILE_BYTES = 2_000_000  # Transport bound, not an engineering constant.


def _editable_fields(tool_id: str, fields: Mapping[str, str], revision: str) -> dict[str, str]:
    """Expose current controls without changing saved inputs/results or inventing new data.

    Old fixed uniform-cage semantics can be represented exactly. New beam confinement
    and shear-scope inputs CANNOT be inferred: their controls start blank. Original hashes
    stay unchanged.
    """
    if tool_id == "shear_torsion" and revision in (
        "section-workspace-v1",
        "section-workspace-v2",
        "section-workspace-v3",
    ):
        expected = set(blank_fields(tool_id)) - SHEAR_SCOPE_FIELDS
        if set(fields) != expected:
            raise _file_error(
                "Legacy shear form does not match its exact unclassified schema.",
                list(fields),
                "unchanged legacy fields only; no added, missing or unknown values",
            )
        fields = dict(fields) | {key: "" for key in SHEAR_SCOPE_FIELDS}
    if tool_id == "column_interaction" and revision == "section-workspace-v1":
        added = {"cage.arrangement", "cage.alternate_bar_diameter_mm"}
        expected = set(blank_fields(tool_id)) - added
        if set(fields) != expected:
            raise _file_error(
                "Legacy column form does not match its exact v1 field schema.",
                list(fields),
                "unchanged legacy uniform-cage fields; no missing or extra keys",
            )
        fields = dict(fields) | {
            "cage.arrangement": "SYMMETRIC_RECTANGULAR_PERIMETER",
            "cage.alternate_bar_diameter_mm": "",
        }
    if tool_id == "ductile_beam" and revision in ("section-workspace-v1", "section-workspace-v2"):
        current = blank_fields(tool_id)
        added = {key for key in current if key.startswith("confinement.")}
        if set(fields) != set(current) - added:
            raise _file_error(
                "Legacy beam form does not match its exact pre-confinement schema.",
                list(fields),
                "unchanged legacy fields only; no added, missing or unknown values",
            )
        fields = dict(fields) | {key: "" for key in added}
    if tool_id == "development_length" and revision in (
        "section-workspace-v1",
        "section-workspace-v2",
        "section-workspace-v3",
        "section-workspace-v4",
    ):
        current = blank_fields(tool_id)
        added = {"bar_surface_condition"}
        if set(fields) != set(current) - added:
            raise _file_error(
                "Historical development-length form does not match its exact pre-surface schema.",
                list(fields),
                "unchanged legacy fields only; no inferred coating/surface classification",
            )
        fields = dict(fields) | {"bar_surface_condition": ""}
    return validate_draft_fields(tool_id, fields)


class SectionWorkspace(FrozenModel):
    """One editable calculation with an optional historical run. Units: field suffixes."""

    kind: Literal["DRAFT_SECTION_WORKSPACE"]
    schema_revision: Literal[
        "section-workspace-v1",
        "section-workspace-v2",
        "section-workspace-v3",
        "section-workspace-v4",
        "section-workspace-v5",
    ]
    engine_version: Annotated[str, Field(min_length=1, max_length=100)]
    building_project: Literal[False]
    tool_id: str
    fields: dict[str, str]
    last_run: dict[str, Any] | None

    @model_validator(mode="after")
    def consistent_history(self) -> Self:
        """Historical outputs must match their saved inputs and integrity hash. Units: unchanged."""
        from struct_ai.services import engine_service

        fields = _editable_fields(self.tool_id, self.fields, self.schema_revision)
        if self.last_run is not None:
            run = engine_service.validate_section_run(self.last_run)
            legacy_beam = (
                self.tool_id == "ductile_beam"
                and getattr(run.result, "analysis_revision", None)
                == "ductile-amendments-1-2-draft-v1"
            )
            legacy_shear = (
                self.tool_id == "shear_torsion"
                and getattr(run.result, "analysis_revision", None) == "beam-checks-draft-v1"
                and run.result.inputs.operation == "SHEAR_TORSION"
            )
            legacy_development = (
                self.tool_id == "development_length"
                and getattr(run.result, "analysis_revision", None) == "beam-checks-draft-v1"
                and run.result.inputs.operation == "DEVELOPMENT_LENGTH"
            )
            if legacy_beam:
                request = engine_service._validate_legacy_beam_history_fields(fields)
            elif legacy_development:
                request = engine_service._validate_legacy_development_history_fields(fields)
            elif legacy_shear:
                request = engine_service._validate_legacy_shear_history_fields(fields)
            else:
                request = engine_service.validate_section_form(self.tool_id, fields)
            if run.result.inputs.model_dump() != request.model_dump():
                raise ValueError("Stored result inputs do not match the saved form")
            if run.result.engine_version != self.engine_version:
                raise ValueError("Stored result and workspace engine versions do not match")
        return self


class WorkspaceFile(FrozenModel):
    """Integrity-bound editable document; a hash does not establish code compliance. Units: none."""

    workspace: SectionWorkspace
    document_hash: Digest

    @model_validator(mode="after")
    def intact(self) -> Self:
        """Do not restore altered drafts/results as trusted saved history. Units: none."""
        if content_hash(self.workspace) != self.document_hash:
            raise ValueError("Workspace document hash does not match its contents")
        return self


def editable_workspace_fields(document: WorkspaceFile) -> dict[str, str]:
    """Revalidate document integrity, then expose current controls without altering history."""
    try:
        checked = WorkspaceFile.model_validate_json(document.model_dump_json(warnings="error"))
    except (ValidationError, ValueError, TypeError) as error:
        raise _file_error(
            "Cannot restore invalid workspace controls.", str(error), "intact saved document"
        ) from error
    w = checked.workspace
    return _editable_fields(w.tool_id, w.fields, w.schema_revision)


def _file_error(message: str, value: Any, limit: str) -> InputOutOfRange:
    """Keep failures copyable and contextual, never a successful save/load. Units: bytes/paths."""
    return InputOutOfRange(
        message, clause="SECTION WORKSPACE / FILE CONTRACT", value=value, limit=limit
    )


def read_text(path: Path, *, max_bytes: int = MAX_FILE_BYTES) -> str:
    """Read a bounded regular UTF-8 file, not a directory or device. Units: bytes."""
    if not path.is_file():
        raise _file_error("Choose an existing regular file.", str(path), "regular UTF-8 file")
    with path.open("rb") as stream:
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise _file_error("Input file is too large.", len(data), f"at most {max_bytes} bytes")
    try:
        return data.decode("utf-8")
    except UnicodeError as error:
        raise _file_error("Input file is not UTF-8 text.", str(error), "UTF-8 JSON") from error


def _decode_object(text: str, *, max_bytes: int = MAX_FILE_BYTES) -> dict[str, Any]:
    """
    Reject ambiguous duplicate keys, nonfinite tokens, excessive depth and other roots. Units:
    bytes.
    """

    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate field: {key}")
            result[key] = value
        return result

    def reject(token: str) -> None:
        raise ValueError(f"Nonfinite token: {token}")

    try:
        if len(text.encode("utf-8")) > max_bytes:
            raise ValueError("Workspace file exceeds the byte bound")
        data = json.loads(text, object_pairs_hook=unique, parse_constant=reject)
        if not isinstance(data, dict):
            raise ValueError("An explicit workspace object is required")
        return data
    except (ValueError, TypeError, UnicodeError, RecursionError) as error:
        raise _file_error(
            "Cannot parse section workspace.", str(error), "bounded unambiguous JSON object"
        ) from error


def make_workspace(tool_id: str, fields: Mapping[str, str], run: BaseModel | None) -> WorkspaceFile:
    """
    Save incomplete text as a draft; never invent a completed engineering input. Units: labels.
    """
    from struct_ai.services import engine_service

    checked_fields = validate_draft_fields(tool_id, fields)
    checked_run = engine_service.validate_section_run(run) if run is not None else None
    try:
        workspace = SectionWorkspace(
            kind="DRAFT_SECTION_WORKSPACE",
            schema_revision=(
                "section-workspace-v5"
                if tool_id == "development_length"
                else "section-workspace-v4"
                if tool_id == "shear_torsion"
                else "section-workspace-v3"
                if tool_id == "ductile_beam"
                else "section-workspace-v2"
            ),
            engine_version=__version__,
            building_project=False,
            tool_id=tool_id,
            fields=checked_fields,
            last_run=checked_run.model_dump(mode="json") if checked_run is not None else None,
        )
        return WorkspaceFile(workspace=workspace, document_hash=content_hash(workspace))
    except ValidationError as error:
        raise _file_error(
            "Saved run does not match this draft.",
            str(error),
            "unchanged service run and matching explicit form inputs",
        ) from error


def load_workspace(path: Path) -> tuple[WorkspaceFile, str]:
    """
    Validate saved history; the UI must rerun before presenting current results. Units: payload.
    """
    text = read_text(path)
    try:
        document = WorkspaceFile.model_validate(_decode_object(text))
    except ValidationError as error:
        raise _file_error(
            "Invalid or altered section workspace.",
            str(error),
            "supported version, bounded draft and matching result/document hashes",
        ) from error
    return document, hashlib.sha256(text.encode("utf-8")).hexdigest()


def _write_new(path: Path, text: str, *, max_bytes: int = MAX_FILE_BYTES) -> str:
    """
    Create a new file exclusively; never overwrite an input, result or existing symlink. Units:
    bytes.
    """
    data = text.encode("utf-8")
    if len(data) > max_bytes:
        raise _file_error("Output exceeds the file limit.", len(data), str(max_bytes))
    # O_EXCL refuses existing paths, including symlinks. The directory is user-selected.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        path.unlink(missing_ok=True)  # Only this invocation's newly created incomplete file.
        raise
    return hashlib.sha256(data).hexdigest()


def save_workspace(path: Path, document: WorkspaceFile, expected_file_digest: str | None) -> str:
    """
    New-only by default; replacing the opened document requires its unchanged file digest.
    Units: bytes.
    """
    # Revalidate even a constructed or subsequently mutated document.
    try:
        checked = WorkspaceFile.model_validate_json(document.model_dump_json(warnings="error"))
    except (ValidationError, ValueError, TypeError) as error:
        raise _file_error(
            "Cannot save an invalid workspace.", str(error), "unaltered validated document"
        ) from error
    text = checked.model_dump_json(indent=2) + "\n"
    if expected_file_digest is None:
        return _write_new(path, text)
    if path.is_symlink():
        raise _file_error("Refusing to replace a symbolic link.", str(path), "regular opened file")
    before = read_text(path)
    if hashlib.sha256(before.encode("utf-8")).hexdigest() != expected_file_digest:
        raise _file_error(
            "File changed since it was opened/saved. Use Save As; nothing was overwritten.",
            str(path),
            "unchanged file digest or a distinct new destination",
        )
    data = text.encode("utf-8")
    if len(data) > MAX_FILE_BYTES:
        raise _file_error("Output exceeds the file limit.", len(data), str(MAX_FILE_BYTES))
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # Optimistic conflict detection, not a cross-application filesystem lock.
        if (
            path.is_symlink()
            or hashlib.sha256(read_text(path).encode("utf-8")).hexdigest() != expected_file_digest
        ):
            raise _file_error(
                "File changed during save; no replacement made.",
                str(path),
                "unchanged opened document",
            )
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return hashlib.sha256(data).hexdigest()


def export_new(
    path: Path, kind: str, tool_id: str, fields: Mapping[str, str], run: BaseModel | None
) -> None:
    """Write exact service input/result/report text only to a new path. Units: payload-defined."""
    from struct_ai.services import engine_service

    request = engine_service.validate_section_form(tool_id, fields)
    if kind == "input":
        text = request.model_dump_json(indent=2) + "\n"
    elif kind in ("result", "report"):
        if run is None:
            raise _file_error(
                "Run this calculation before exporting current results.",
                kind,
                "completed current section run",
            )
        checked = engine_service.validate_section_run(run)
        if request.model_dump() != checked.result.inputs.model_dump():
            raise _file_error(
                "Inputs changed; the old result cannot be exported as current.",
                kind,
                "rerun the current inputs",
            )
        text = (
            checked.model_dump_json(indent=2) + "\n"
            if kind == "result"
            else engine_service.section_report(checked)
        )
    else:
        raise _file_error("Unsupported export format.", kind, "input / result / report")
    _write_new(path, text)
