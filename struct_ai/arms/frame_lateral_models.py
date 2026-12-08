"""Prescribed lateral-force mechanics, not an earthquake design procedure."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from struct_ai.arms.frame_models import GridFrameInput, GridFrameRun, GridFrameStoreyInput
from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.serialization import content_hash


class PrescribedLateralInput(FrozenModel):
    """A manual total force and user-chosen distribution; units kN and m."""

    grid: GridFrameInput
    direction: Literal["X", "Y"]
    signed_total_force_kn: Annotated[float, Field(ge=-100_000, le=100_000)]
    eccentricity_m: Annotated[float, Field(ge=-20, le=20)]
    height_exponent: Annotated[float, Field(ge=0, le=4)]
    storey_weights_kn: Annotated[
        tuple[Annotated[float, Field(ge=0, le=1_000_000)], ...], Field(min_length=1, max_length=4)
    ]

    def storey_input(self) -> GridFrameStoreyInput:
        """Record the exact explicit additions applied at every joint of each storey."""
        from struct_ai.arms.frame_lateral import distribute_lateral_force

        extras = tuple(
            joint.force_kn for floor in distribute_lateral_force(self) for joint in floor.joints
        )
        return GridFrameStoreyInput.model_validate(
            self.grid.model_dump() | {"joint_extra_by_node_kn": extras}
        )

    @model_validator(mode="after")
    def complete_storeys_and_solver_bounds(self) -> Self:
        if len(self.storey_weights_kn) != self.grid.storeys:
            raise ValueError("Enter one weight for each elevated storey, from bottom to top")
        if not any(weight > 0 for weight in self.storey_weights_kn):
            raise ValueError("At least one storey weight must be positive")
        perpendicular_span = (
            self.grid.y_bays * self.grid.bay_y_m
            if self.direction == "X"
            else self.grid.x_bays * self.grid.bay_x_m
        )
        if abs(self.eccentricity_m) > perpendicular_span / 2:
            raise ValueError("The manual offset must lie within the grid's perpendicular extent")
        self.storey_input()
        return self


class PrescribedJointForce(FrozenModel):
    """One specified pattern force at an elevated grid joint. Units: kN, m."""

    node: int
    position_xy_m: tuple[float, float]
    force_kn: tuple[float, float, float]


class PrescribedStoreyForce(FrozenModel):
    """An assumed resultant and its chosen nodal distribution, not code torsion."""

    storey: Annotated[int, Field(ge=1)]
    height_m: Annotated[float, Field(gt=0)]
    weight_kn: Annotated[float, Field(ge=0)]
    fraction: Annotated[float, Field(ge=0, le=1)]
    lateral_force_kn: float
    moment_about_grid_center_kn_m: float
    joints: tuple[PrescribedJointForce, ...]


class StoreyTranslation(FrozenModel):
    """Relative horizontal translations of one column line; not a code drift check."""

    storey: Annotated[int, Field(ge=1)]
    lower_node: int
    upper_node: int
    position_xy_m: tuple[float, float]
    dx_m: float
    dy_m: float
    dx_over_height: float
    dy_over_height: float


class PrescribedLateralResult(FrozenModel):
    """Full static response and unamplified relative translations, not building design."""

    kind: Literal["EXPERIMENTAL_PRESCRIBED_LATERAL_FRAME"]
    analysis_revision: Literal["regular-elastic-grid-prescribed-lateral-v1"]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    seismic_code_analysis_available: Literal[False]
    inputs: PrescribedLateralInput
    storey_forces: tuple[PrescribedStoreyForce, ...]
    case: GridFrameRun
    storey_translations: tuple[StoreyTranslation, ...]

    @model_validator(mode="after")
    def consistency(self) -> Self:
        from struct_ai.arms.frame_lateral import (
            calculate_storey_translations,
            distribute_lateral_force,
            verify_lateral_case,
        )

        if self.storey_forces != distribute_lateral_force(self.inputs):
            raise ValueError("Stored storey force distribution does not match the manual inputs")
        verify_lateral_case(self.inputs, self.case)
        if self.storey_translations != calculate_storey_translations(self.inputs, self.case):
            raise ValueError("Stored relative translations do not match the solved nodes")
        return self


class PrescribedLateralRun(FrozenModel):
    """Hash-bound mechanics result; no signature, code approval or project acceptance."""

    result: PrescribedLateralResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Prescribed lateral result hash does not match its contents")
        return self
