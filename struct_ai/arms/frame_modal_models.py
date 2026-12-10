"""Contracts for a bounded rigid-floor eigenvalue mechanics experiment.

This is not a seismic response-spectrum analysis, a code check or a building design.
All masses and stiffness multipliers are explicit; units are indicated by the names.
"""

from __future__ import annotations

import math
from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator

from struct_ai.arms.frame_models import Float3, Float6, GridFrameInput
from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.serialization import content_hash


class ModalFloorInput(FrozenModel):
    """Mass and polar mass moment about the stated floor centre; no weight is inferred."""

    mass_kn_s2_per_m: Annotated[float, Field(ge=0.01, le=1_000_000)]
    polar_mass_kn_m_s2: Annotated[float, Field(ge=0.01, le=1_000_000_000)]
    centre_x_m: Annotated[float, Field(ge=0, le=36)]
    centre_y_m: Annotated[float, Field(ge=0, le=36)]
    beam_inertia_factor: Annotated[float, Field(ge=0.01, le=1)]
    column_inertia_factor: Annotated[float, Field(ge=0.01, le=1)]


class ModalFrameInput(FrozenModel):
    """Explicit level-by-level mass, centre and both bending-inertia multipliers."""

    grid: GridFrameInput
    modal_floors: Annotated[tuple[ModalFloorInput, ...], Field(min_length=1, max_length=4)]
    scope_confirmed: Literal[True]

    @field_validator("scope_confirmed", mode="before")
    @classmethod
    def explicit_confirmation(cls, value: Any) -> Any:
        if value is not True:
            raise ValueError("Confirm the separate modal mechanics limitations explicitly")
        return value

    @model_validator(mode="after")
    def explicit_unmixed_inputs(self) -> Self:
        grid = self.grid
        if any(
            getattr(grid, key) != 0
            for key in (
                "x_beam_down_kn_m",
                "y_beam_down_kn_m",
                "joint_fx_kn",
                "joint_fy_kn",
                "joint_fz_kn",
            )
        ):
            raise ValueError("The five original frame load fields must all be explicitly zero")
        if len(self.modal_floors) != grid.storeys:
            raise ValueError("Exactly one explicit mass and stiffness row is required per floor")
        for floor in self.modal_floors:
            if floor.centre_x_m > grid.x_bays * grid.bay_x_m:
                raise ValueError("A floor mass centre is outside the X grid extent")
            if floor.centre_y_m > grid.y_bays * grid.bay_y_m:
                raise ValueError("A floor mass centre is outside the Y grid extent")
        return self


class ModalFloorShape(FrozenModel):
    """In-plane mass-normalised shape at the supplied mass centre; not a displacement."""

    storey: int
    ux: float
    uy: float
    rz: float


class ModalNodeShape(FrozenModel):
    """Mass-normalised node shape, global Ux, Uy, Uz, Rx, Ry, Rz; not a displacement."""

    tag: int
    storey: int
    position_m: Float3
    shape: Float6


class FrameMode(FrozenModel):
    """One finite mode and its X/Y participation, not a seismic response or force case."""

    number: int
    eigenvalue_per_s2: Annotated[float, Field(gt=0, le=1e14)]
    frequency_hz: Annotated[float, Field(gt=0)]
    period_s: Annotated[float, Field(gt=0)]
    floor_shapes: tuple[ModalFloorShape, ...]
    node_shapes: tuple[ModalNodeShape, ...]
    participation_x: float
    participation_y: float
    effective_mass_x_kn_s2_per_m: Annotated[float, Field(ge=0)]
    effective_mass_y_kn_s2_per_m: Annotated[float, Field(ge=0)]
    effective_mass_ratio_x: Annotated[float, Field(ge=0)]
    effective_mass_ratio_y: Annotated[float, Field(ge=0)]


class ModalFrameResult(FrozenModel):
    """All finite in-plane modes of this idealised grid, with explicit non-design flags."""

    kind: Literal["EXPERIMENTAL_RIGID_FLOOR_MODES"]
    analysis_revision: Literal["regular-elastic-rigid-floor-modal-v1"]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    seismic_code_analysis_available: Literal[False]
    response_spectrum_available: Literal[False]
    engine_version: str
    solver_version: str
    solver_package_version: str
    inputs: ModalFrameInput
    modes: tuple[FrameMode, ...]
    total_mass_kn_s2_per_m: Annotated[float, Field(gt=0)]
    cumulative_effective_mass_ratio_x: Annotated[float, Field(ge=0)]
    cumulative_effective_mass_ratio_y: Annotated[float, Field(ge=0)]

    @field_validator(
        "building_design_available",
        "verified_code_compliance",
        "seismic_code_analysis_available",
        "response_spectrum_available",
        mode="before",
    )
    @classmethod
    def explicitly_false(cls, value: Any) -> Any:
        if value is not False:
            raise ValueError("This availability flag must be explicitly false")
        return value

    @model_validator(mode="after")
    def check_modal_mechanics(self) -> Self:
        from struct_ai.arms.frame_modal import verify_result

        verify_result(self)
        return self


class ModalFrameRun(FrozenModel):
    """Content hash detects changes; it does not prove engineering approval."""

    result: ModalFrameResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Modal frame result hash does not match its contents")
        return self


def finite_close(a: float, b: float, *, rel: float = 1e-9, absolute: float = 1e-11) -> bool:
    """Reject non-finite derived values before comparing numerical evidence."""
    return (
        math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=rel, abs_tol=absolute)
    )
