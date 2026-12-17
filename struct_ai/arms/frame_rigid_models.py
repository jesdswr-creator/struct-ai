"""Explicit rigid-floor mechanics experiment, not a seismic design or a project model."""

from __future__ import annotations

import math
from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator

from struct_ai.arms.frame_lateral_models import StoreyTranslation
from struct_ai.arms.frame_models import (
    BalanceComponent,
    Float6,
    FrameMember,
    FrameNode,
    FrameSupport,
    GridFrameInput,
    MemberStations,
    SectionProperties,
)
from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.loads.seismic_arithmetic import SeismicArithmeticRun
from struct_ai.serialization import content_hash


class RigidFrameInput(FrozenModel):
    """A single arithmetic-derived case with explicit, user-selected stiffness/offset.

    The two factors multiply both principal bending inertias; area, torsion and
    shear modulus remain gross. No code value, mass centre, or code eccentricity
    is inferred. The stored arithmetic is a snapshot, not a project load model.
    """

    grid: GridFrameInput
    arithmetic: SeismicArithmeticRun
    direction: Literal["X", "Y"]
    sign: Literal[-1, 1]
    offset_m: Annotated[float, Field(ge=-20, le=20)]
    beam_inertia_factor: Annotated[float, Field(ge=0.01, le=1)]
    column_inertia_factor: Annotated[float, Field(ge=0.01, le=1)]
    scope_confirmed: Literal[True]

    @field_validator("scope_confirmed", mode="before")
    @classmethod
    def explicit_scope(cls, value: Any) -> Any:
        if value is not True:
            raise ValueError("Confirm the separate rigid-frame limitations explicitly")
        return value

    @field_validator("sign", mode="before")
    @classmethod
    def explicit_sign(cls, value: Any) -> Any:
        if type(value) is not int or value not in (-1, 1):
            raise ValueError("Choose explicitly either +1 or -1")
        return value

    @model_validator(mode="after")
    def compatible_inputs(self) -> Self:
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
        heights = self.arithmetic.result.inputs.heights_m
        if len(heights) != grid.storeys or any(
            not math.isclose(height, level * grid.storey_height_m, rel_tol=1e-12, abs_tol=1e-12)
            for level, height in enumerate(heights, start=1)
        ):
            raise ValueError("Arithmetic level heights must match every elevated frame level")
        span = grid.y_bays * grid.bay_y_m if self.direction == "X" else grid.x_bays * grid.bay_x_m
        if abs(self.offset_m) > span / 2:
            raise ValueError("The specified offset must be within the perpendicular grid extent")
        axis = self.arithmetic.result.x if self.direction == "X" else self.arithmetic.result.y
        if axis.positive_base_shear_kn > 100_000:
            raise ValueError("The single-case total horizontal force exceeds the software bound")
        return self


class RigidFloorForce(FrozenModel):
    """One signed master force and vertical-axis moment about the geometric centre."""

    storey: int
    height_m: float
    fx_kn: float
    fy_kn: float
    mz_kn_m: float


class RigidFloorMotion(FrozenModel):
    """In-plane motion of the artificial master at the geometric centre."""

    storey: int
    ux_m: float
    uy_m: float
    rz_rad: float


class RigidFrameResult(FrozenModel):
    """One linear case; neither a code analysis nor a complete load combination."""

    kind: Literal["EXPERIMENTAL_RIGID_DIAPHRAGM_FRAME"]
    analysis_revision: Literal["regular-elastic-rigid-diaphragm-arithmetic-v1"]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    seismic_code_analysis_available: Literal[False]
    engine_version: str
    solver_version: str
    solver_package_version: str
    inputs: RigidFrameInput
    beam: SectionProperties
    column: SectionProperties
    floor_forces: tuple[RigidFloorForce, ...]
    floor_motions: tuple[RigidFloorMotion, ...]
    nodes: tuple[FrameNode, ...]
    supports: tuple[FrameSupport, ...]
    members: tuple[FrameMember, ...]
    member_stations: tuple[MemberStations, ...]
    storey_translations: tuple[StoreyTranslation, ...]
    applied_resultant: Float6
    equilibrium: tuple[BalanceComponent, ...]

    @field_validator(
        "building_design_available",
        "verified_code_compliance",
        "seismic_code_analysis_available",
        mode="before",
    )
    @classmethod
    def explicit_false(cls, value: Any) -> Any:
        if value is not False:
            raise ValueError("This availability flag must be explicitly false")
        return value

    @model_validator(mode="after")
    def consistent_mechanics(self) -> Self:
        from struct_ai.arms.frame_rigid import verify_result

        verify_result(self)
        return self


class RigidFrameRun(FrozenModel):
    """Hash detects changes, not authorship, code compliance or engineering acceptance."""

    result: RigidFrameResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Rigid-floor frame result hash does not match its contents")
        return self
