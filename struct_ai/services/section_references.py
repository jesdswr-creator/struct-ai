"""Opt-in historical section inputs and recorded evidence, NEVER a building-design route."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Any, Literal, Self

from pydantic import Field, ValidationError, model_validator

from struct_ai.checks import FrozenModel, NonEmptyText
from struct_ai.codes.registry import Digest
from struct_ai.exceptions import InputOutOfRange
from struct_ai.resources import resource_path


class ReferenceSource(FrozenModel):
    """Identify the user-supplied work; the original attachment is not bundled. Units: metadata."""

    document_id: Literal["IITK-GSDMA-EQ26-V3.0"]
    title: NonEmptyText
    authors: tuple[NonEmptyText, ...]
    attachment_filename: Literal["EQ26.pdf"]
    attachment_sha256: Digest
    page_count: Annotated[int, Field(ge=1, le=1000)]
    legacy_editions: tuple[NonEmptyText, ...]
    transcription_status: NonEmptyText
    reviewed_pages: tuple[Annotated[int, Field(ge=1, le=51)], ...]


class SectionReference(FrozenModel):
    """Printed outputs are reference observations, NOT exact material-model oracles. Units: keys."""

    id: Annotated[str, Field(pattern=r"^EQ26_[A-Z0-9_]+$", max_length=100)]
    tool_id: Literal["flexure_design", "flexure_assessment", "column_interaction"]
    title: Annotated[str, Field(min_length=1, max_length=160, pattern=r"^SAMPLE")]
    description: Annotated[str, Field(min_length=1, max_length=2000)]
    source_pages: tuple[Annotated[int, Field(ge=1, le=51)], ...]
    source_table: Annotated[int, Field(ge=1, le=100)]
    source_row: NonEmptyText
    interpretation: NonEmptyText
    ui_available: bool
    input: dict[str, Any]
    printed: dict[str, float | None]


class ReferenceCatalogue(FrozenModel):
    """Finite whitelisted inputs, including recorded unsupported zero-moment cases. Units: keys."""

    schema_revision: Literal["eq26-reference-inputs-v1"]
    source: ReferenceSource
    scope_notice: NonEmptyText
    cases: tuple[SectionReference, ...]
    arithmetic_only: dict[str, Any]

    @model_validator(mode="after")
    def unique_cases(self) -> Self:
        """Ambiguous identities must not select or overwrite a reference input. Units: none."""
        if not self.cases or len({case.id for case in self.cases}) != len(self.cases):
            raise ValueError("Reference cases require nonempty unique identifiers")
        return self


@lru_cache(maxsize=1)
def catalogue() -> ReferenceCatalogue:
    """Load reviewed factual input resources; selected inputs still need engine validation."""
    path = resource_path("gui/resources/references/eq26_inputs.json")
    try:
        return ReferenceCatalogue.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, ValidationError) as error:
        raise InputOutOfRange(
            "Historical reference data could not be loaded; no input or result was substituted.",
            clause="EQ26 REFERENCE RESOURCE CONTRACT (not a code allowance)",
            value=str(error),
            limit="intact supplied-source catalogue with unique case IDs",
        ) from error


def reference_input_json(tool_id: str, case_id: str) -> str:
    """Only explicitly listed supported cases may be loaded; no default case selection."""
    import json

    for case in catalogue().cases:
        if case.id == case_id and case.tool_id == tool_id and case.ui_available:
            return json.dumps(case.input, ensure_ascii=False, allow_nan=False)
    raise InputOutOfRange(
        "Choose a listed reference for this section tool. Unsupported cases remain unavailable.",
        clause="EQ26 REFERENCE SELECTION (not an IS-code allowance)",
        value={"tool_id": tool_id, "case_id": case_id},
        limit="explicit listed same-tool case; not an arbitrary file or a building run",
    )


def recorded_report() -> str:
    """Read the labelled historical comparison; it is NOT a current-workspace result."""
    return resource_path("gui/resources/references/EQ26_COMPARISON.md").read_text(encoding="utf-8")
