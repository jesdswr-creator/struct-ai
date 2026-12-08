"""Contracts for an explicit one-way surface-load take-down. Units: field suffixes."""

from __future__ import annotations

from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator

from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.serialization import content_hash

Pressure = Annotated[float, Field(ge=0, le=100)]
Point2 = tuple[float, float]


class SurfaceLoadInput(FrozenModel):
    """Explicit uniform panel pressures and grid; bounds are software limits, not code rules."""

    x_bays: Annotated[int, Field(ge=1, le=3)]
    y_bays: Annotated[int, Field(ge=1, le=3)]
    storeys: Annotated[int, Field(ge=1, le=4)]
    bay_x_m: Annotated[float, Field(ge=1, le=12)]
    bay_y_m: Annotated[float, Field(ge=1, le=12)]
    span_direction: Literal["X", "Y"]
    dead_kn_m2: Annotated[tuple[Pressure, ...], Field(min_length=1, max_length=4)]
    imposed_kn_m2: Annotated[tuple[Pressure, ...], Field(min_length=1, max_length=4)]
    scope_confirmed: Literal[True]

    @model_validator(mode="before")
    @classmethod
    def explicit_confirmation(cls, value: Any) -> Any:
        if not isinstance(value, dict) or value.get("scope_confirmed") is not True:
            raise ValueError("Explicitly confirm the one-way simply supported panel limitations")
        return value

    @field_validator("dead_kn_m2", "imposed_kn_m2", mode="before")
    @classmethod
    def bounded_arrays(cls, value: Any) -> Any:
        """Accept JSON arrays without accepting unbounded or other iterable inputs."""
        if isinstance(value, list):
            if len(value) > 4:
                raise ValueError("At most four explicit level pressures are supported")
            return tuple(value)
        return value

    @model_validator(mode="after")
    def complete_levels(self) -> Self:
        if len(self.dead_kn_m2) != self.storeys or len(self.imposed_kn_m2) != self.storeys:
            raise ValueError("Enter one dead and one imposed pressure for each level")
        return self


class SurfaceBeamLoad(FrozenModel):
    """One receiving beam centreline segment with separate downward line loads."""

    direction: Literal["X", "Y"]
    row: Annotated[int, Field(ge=0)]
    column: Annotated[int, Field(ge=0)]
    support_line: Literal["EDGE", "INTERIOR"]
    start_xy_m: Point2
    end_xy_m: Point2
    length_m: Annotated[float, Field(gt=0)]
    tributary_width_m: Annotated[float, Field(gt=0)]
    dead_kn_m: Annotated[float, Field(ge=0)]
    imposed_kn_m: Annotated[float, Field(ge=0)]

    @field_validator("start_xy_m", "end_xy_m", mode="before")
    @classmethod
    def two_coordinates(cls, value: Any) -> Any:
        if isinstance(value, list):
            if len(value) != 2:
                raise ValueError("Exactly two plan coordinates are required")
            return tuple(value)
        return value


class SurfaceLevelLoad(FrozenModel):
    """One floor's explicit pressures, beam loads and reconstructed first moments."""

    level: Annotated[int, Field(ge=1, le=4)]
    area_m2: Annotated[float, Field(gt=0)]
    dead_kn_m2: Pressure
    imposed_kn_m2: Pressure
    beams: Annotated[tuple[SurfaceBeamLoad, ...], Field(min_length=2, max_length=12)]
    dead_total_kn: Annotated[float, Field(ge=0)]
    imposed_total_kn: Annotated[float, Field(ge=0)]
    dead_first_moment_x_kn_m: Annotated[float, Field(ge=0)]
    dead_first_moment_y_kn_m: Annotated[float, Field(ge=0)]
    imposed_first_moment_x_kn_m: Annotated[float, Field(ge=0)]
    imposed_first_moment_y_kn_m: Annotated[float, Field(ge=0)]

    @field_validator("beams", mode="before")
    @classmethod
    def bounded_beams(cls, value: Any) -> Any:
        if isinstance(value, list):
            if len(value) > 12:
                raise ValueError("At most twelve receiving segments per level")
            return tuple(value)
        return value


class SurfaceLoadResult(FrozenModel):
    """Reconstructable arithmetic, not an analysis, design or applied frame load."""

    kind: Literal["EXPERIMENTAL_ONE_WAY_SURFACE_TAKEDOWN"]
    analysis_revision: Literal["one-way-surface-takedown-v1"]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    frame_loads_applied: Literal[False]
    seismic_weight_calculated: Literal[False]
    inputs: SurfaceLoadInput
    levels: Annotated[tuple[SurfaceLevelLoad, ...], Field(min_length=1, max_length=4)]

    @model_validator(mode="before")
    @classmethod
    def explicit_scope_flags(cls, value: Any) -> Any:
        # Pydantic's bool literals otherwise also accept numeric zero, even in strict mode.
        flags = (
            "building_design_available",
            "verified_code_compliance",
            "frame_loads_applied",
            "seismic_weight_calculated",
        )
        if not isinstance(value, dict) or any(value.get(name) is not False for name in flags):
            raise ValueError("All availability flags must explicitly be false")
        return value

    @field_validator("levels", mode="before")
    @classmethod
    def bounded_levels(cls, value: Any) -> Any:
        if isinstance(value, list):
            if len(value) > 4:
                raise ValueError("At most four explicit levels")
            return tuple(value)
        return value

    @model_validator(mode="after")
    def calculations_match_inputs(self) -> Self:
        from struct_ai.loads.surface import calculate_levels

        if self.levels != calculate_levels(self.inputs):
            raise ValueError("Surface take-down does not match its inputs and load equilibrium")
        return self


class SurfaceLoadRun(FrozenModel):
    """Hash-bound record; not an authenticated or professionally verified result."""

    result: SurfaceLoadResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Surface take-down hash does not match its result")
        return self
