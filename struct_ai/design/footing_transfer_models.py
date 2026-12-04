"""Limited axial transfer through concrete and straight continued column bars. Units: suffixes."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from struct_ai.checks import CheckResult, FrozenModel, NonEmptyText
from struct_ai.codes.registry import CodeUsageSnapshot, Digest
from struct_ai.design.beam_check_models import ConcreteGrade, DraftCheckInput, TraceQuantity
from struct_ai.serialization import content_hash


class TransferColumn(FrozenModel):
    """Supported column face and external compression envelope, not a column design."""

    width_x_mm: Annotated[float, Field(ge=100, le=3_000)]
    depth_y_mm: Annotated[float, Field(ge=100, le=3_000)]
    concrete_grade: ConcreteGrade
    factored_compression_kn: Annotated[float, Field(gt=0, le=100_000)]
    reaction_reference: NonEmptyText


class TransferPad(FrozenModel):
    """Actual square pad dimensions/material; no soil or pad-strength approval."""

    concrete_grade: ConcreteGrade
    square_width_mm: Annotated[float, Field(gt=0, le=20_000)]
    thickness_mm: Annotated[float, Field(gt=0, le=3_000)]
    bottom_cover_mm: Annotated[float, Field(gt=0, le=200)]

    @model_validator(mode="after")
    def positive_clear_depth(self) -> Self:
        if self.thickness_mm <= self.bottom_cover_mm:
            raise ValueError("Pad thickness must exceed bottom cover")
        return self


class ContinuedColumnBars(FrozenModel):
    """Actual uniform unbundled bars, not inferred steel stress, area or a new cage."""

    steel_grade: Literal["Fe415", "Fe500"]
    diameter_mm: Annotated[float, Field(ge=8, le=40)]
    count: Annotated[int, Field(ge=1, le=1_000)]
    straight_embedment_mm: Annotated[float, Field(gt=0, le=3_000)]


class FootingTransferInput(DraftCheckInput):
    """All bars continuous and straight; separate dowels/laps/bends are NOT this scope."""

    operation: Literal["FOOTING_TRANSFER"]
    column: TransferColumn
    pad: TransferPad
    bars: ContinuedColumnBars
    straight_continuous_axial_scope_confirmed: bool
    external_drawing_reference: NonEmptyText
    scope: Literal["AXIAL_COMPRESSION_STRAIGHT_UNIFORM_CONTINUED_BARS_NO_LAPS_BENDS_OR_SEISMIC"]


class FootingTransferResult(FrozenModel):
    """Supplied subcheck set, never a designed/approved connection or complete foundation."""

    kind: Literal["DRAFT_COLUMN_FOOTING_TRANSFER"]
    analysis_revision: Literal["axial-continued-bars-full-stress-draft-v1"]
    engine_version: str
    building_design_available: Literal[False]
    complete_member_design_available: Literal[False]
    complete_connection_design_available: Literal[False]
    complete_foundation_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    inputs: FootingTransferInput
    quantities: tuple[TraceQuantity, ...]
    checks: tuple[CheckResult, ...]
    code_usage: CodeUsageSnapshot
    status: Literal["DRAFT_TRANSFER_SUBCHECKS_PASS", "REVISE_SECTION"]
    summary: NonEmptyText
    warnings: tuple[str, ...]
    limitations: tuple[str, ...]

    @model_validator(mode="after")
    def honest_scope(self) -> Self:
        if not self.checks or not self.quantities or not self.limitations:
            raise ValueError("Transfer result needs complete checks, trace and scope limitations")
        if (self.status == "DRAFT_TRANSFER_SUBCHECKS_PASS") != all(c.ok for c in self.checks):
            raise ValueError("Transfer status must agree with every actual subcheck")
        for rows in (self.checks, self.quantities):
            if len({row.name for row in rows}) != len(rows):
                raise ValueError("Duplicate transfer check/quantity name")
        if self.code_usage.warning and self.code_usage.warning not in self.warnings:
            raise ValueError("Missing actual-use unverified warning")
        return self


class FootingTransferRun(FrozenModel):
    result: FootingTransferResult
    result_hash: Digest

    @model_validator(mode="after")
    def intact(self) -> Self:
        if content_hash(self.result) != self.result_hash:
            raise ValueError("Transfer result hash does not match its exact payload")
        return self
