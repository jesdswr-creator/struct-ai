"""Human-entered intake draft; deliberately NOT a BuildingInput or a design result."""

from __future__ import annotations

import json
import os
import stat
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Any, Literal, Self

from pydantic import Field, ValidationError, model_validator

from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.serialization import content_hash
from struct_ai.services.assistant_models import AssistantError, refusal, strict_object
from struct_ai.services.pdf_layout import PDFReference

# These are prompts for people, not defaults or a claim that the list is complete for design.
FIELDS: tuple[tuple[str, str], ...] = (
    ("project_name", "Project name"),
    ("location", "Site location / jurisdiction"),
    ("occupancy", "Intended use / occupancy"),
    ("storeys", "Number of storeys and any basement"),
    ("storey_heights", "Storey heights and units"),
    ("geometry_notes", "Layout / dimensions and units, independently checked"),
    ("materials", "Known structural materials and grades"),
    ("soil_report", "Geotechnical report / soil facts and units"),
    ("loads", "Known imposed loads / sources and units"),
    ("seismic", "Known site seismic information / source"),
    ("notes", "Other project constraints and unknowns"),
)
MAX_FILE_BYTES = 100_000


def blank_facts() -> dict[str, str]:
    """Nothing is assumed, including storeys, loads, soil, units and approvals."""
    return dict.fromkeys((key for key, _ in FIELDS), "")


class Intake(FrozenModel):
    """Unvalidated human text, optionally bound to a PDF digest; no engineering content."""

    kind: Literal["HUMAN_BUILDING_INTAKE_DRAFT_V1"]
    pdf_reference: PDFReference | None
    fields: dict[str, Annotated[str, Field(max_length=2000)]]
    building_design_available: Literal[False]

    @model_validator(mode="after")
    def exact_fields(self) -> Self:
        if set(self.fields) != set(blank_facts()):
            raise ValueError("unknown or missing intake field")
        return self


class IntakeFile(FrozenModel):
    intake: Intake
    document_hash: Digest

    @model_validator(mode="after")
    def intact(self) -> Self:
        if content_hash(self.intake) != self.document_hash:
            raise ValueError("intake hash mismatch")
        return self


def make_intake(fields: Mapping[str, str], reference: PDFReference | None) -> IntakeFile:
    """Save incomplete drafts without deriving or validating engineering values."""
    try:
        data = {
            "kind": "HUMAN_BUILDING_INTAKE_DRAFT_V1",
            "pdf_reference": reference.model_dump(mode="json") if reference is not None else None,
            "fields": dict(fields),
            "building_design_available": False,
        }
        text = json.dumps(data, ensure_ascii=False, allow_nan=False)
        strict_object(text)
        intake = Intake.model_validate_json(text)
        return IntakeFile(intake=intake, document_hash=content_hash(intake))
    except (ValueError, TypeError, ValidationError, AssistantError) as error:
        raise refusal(
            "Invalid intake draft. No file was saved.",
            type(error).__name__,
            "only the displayed bounded human text fields and an optional PDF hash",
        ) from None


def validate_intake(payload: Any) -> IntakeFile:
    try:
        if isinstance(payload, IntakeFile):
            payload = payload.model_dump(mode="json", warnings="error")
        text = json.dumps(payload, ensure_ascii=False, allow_nan=False)
        strict_object(text)
        return IntakeFile.model_validate_json(text)
    except (ValueError, TypeError, ValidationError, AssistantError) as error:
        raise refusal(
            "The intake file is invalid or altered. Nothing was restored.",
            type(error).__name__,
            "intact supported bounded intake draft",
        ) from None


def blockers(fields: Mapping[str, str], reference: PDFReference | None) -> tuple[str, ...]:
    """Informational checklist; filling it is never represented as design readiness."""
    document = make_intake(fields, reference)
    missing = [
        label for key, label in FIELDS if not document.intake.fields[key].strip() and key != "notes"
    ]
    result = []
    if reference is None:
        result.append("No column-layout PDF has been attached.")
    if missing:
        result.append("Human facts still blank: " + "; ".join(missing) + ".")
    result.extend(
        (
            "Whole-building model, load generation, seismic analysis and member design "
            "are not implemented.",
            "Independent verification, complete foundation design, detailing and construction "
            "exports are not available.",
            "All code catalogue records remain unverified. A licensed structural engineer "
            "must review all inputs.",
        )
    )
    return tuple(result)


def save_intake(path: Path, document: Any) -> IntakeFile:
    """Create a new owner-readable file exclusively; refuse overwrites and symlink targets."""
    checked = validate_intake(document)
    data = (
        json.dumps(checked.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")
    if len(data) > MAX_FILE_BYTES:
        raise refusal("Intake draft is too large.", "file size", f"at most {MAX_FILE_BYTES} bytes")
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        # In the unlikely case of a write failure, leave the incomplete new file rather than
        # deleting a path another process may have replaced. It will fail validation on reopen.
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as error:
        raise refusal(
            "Could not save intake. Choose a new writable filename; existing files are "
            "never replaced. "
            "If writing failed, an incomplete new file may remain.",
            type(error).__name__,
            "new writable file in an existing directory",
        ) from None
    return checked


def open_intake(path: Path) -> IntakeFile:
    """Read bounded JSON with duplicate-key checks and verify its contents before use."""
    try:
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(path, flags), "rb") as source:
            before = os.fstat(source.fileno())
            if not stat.S_ISREG(before.st_mode) or not 1 <= before.st_size <= MAX_FILE_BYTES:
                raise ValueError("not a bounded regular file")
            data = source.read(MAX_FILE_BYTES + 1)
            after = os.fstat(source.fileno())
            if len(data) != before.st_size or (before.st_size, before.st_mtime_ns) != (
                after.st_size,
                after.st_mtime_ns,
            ):
                raise ValueError("file changed while reading")
        text = data.decode("utf-8")
        strict_object(text)  # Check duplicate keys before Pydantic decodes.
        return IntakeFile.model_validate_json(text)
    except (OSError, ValueError, UnicodeError, ValidationError, AssistantError) as error:
        raise refusal(
            "Cannot open this intake draft. Nothing was replaced.",
            type(error).__name__,
            "unchanged bounded UTF-8 intake JSON with an intact hash",
        ) from None
