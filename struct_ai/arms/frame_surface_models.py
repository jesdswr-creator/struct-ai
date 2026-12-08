"""Contracts for an explicit surface-load snapshot in one experimental frame case."""

from __future__ import annotations

from typing import Any, Literal, Self

from pydantic import field_validator, model_validator

from struct_ai.arms.frame_models import GridFrameBeamPatternInput, GridFrameInput, GridFrameRun
from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.loads.surface_models import SurfaceLoadRun
from struct_ai.serialization import content_hash


class SurfaceFrameInput(FrozenModel):
    """One selected unfactored component; no independent base-case loads are permitted."""

    grid: GridFrameInput
    surface_run: SurfaceLoadRun
    component: Literal["DEAD", "IMPOSED"]

    def pattern_input(self) -> GridFrameBeamPatternInput:
        """Generate all per-beam loads, including zeros, from the checked snapshot."""
        from struct_ai.arms.frame_surface import surface_beam_pattern

        return GridFrameBeamPatternInput.model_validate(
            self.grid.model_dump() | {"beam_line_loads": surface_beam_pattern(self)}
        )

    @model_validator(mode="after")
    def compatible_grids_and_bounds(self) -> Self:
        grid, surface = self.grid, self.surface_run.result.inputs
        for name in ("x_bays", "y_bays", "storeys", "bay_x_m", "bay_y_m"):
            if getattr(grid, name) != getattr(surface, name):
                raise ValueError(f"Frame and take-down grids differ: {name}")
        # Also checks explicit zeros, every beam tag and each 1,000 kN/m software limit.
        self.pattern_input()
        return self


class SurfaceFrameResult(FrozenModel):
    """A single static response to a selected surface-load snapshot, not a design."""

    kind: Literal["EXPERIMENTAL_SURFACE_LOAD_FRAME"]
    analysis_revision: Literal["regular-elastic-grid-surface-load-v1"]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    seismic_weight_calculated: Literal[False]
    surface_applied_to_frame: Literal[True]
    inputs: SurfaceFrameInput
    case: GridFrameRun

    @field_validator(
        "building_design_available",
        "verified_code_compliance",
        "seismic_weight_calculated",
        mode="before",
    )
    @classmethod
    def explicit_false(cls, value: Any) -> Any:
        if value is not False:
            raise ValueError("This availability flag must explicitly be false")
        return value

    @field_validator("surface_applied_to_frame", mode="before")
    @classmethod
    def explicit_true(cls, value: Any) -> Any:
        if value is not True:
            raise ValueError("The selected surface component must explicitly be applied")
        return value

    @model_validator(mode="after")
    def checked_case(self) -> Self:
        from struct_ai.arms.frame_surface import verify_surface_case

        verify_surface_case(self.inputs, self.case)
        return self


class SurfaceFrameRun(FrozenModel):
    """Hash-bound experimental result, not authentication or engineering acceptance."""

    result: SurfaceFrameResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Surface-frame result hash does not match its contents")
        return self
