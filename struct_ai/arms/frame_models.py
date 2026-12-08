"""Strict contracts for an experimental regular elastic space-frame. Units: suffixes."""

from __future__ import annotations

from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator

from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import CodeUsageSnapshot, Digest
from struct_ai.serialization import content_hash

Float3 = tuple[float, float, float]
Float6 = tuple[float, float, float, float, float, float]
Float12 = tuple[float, float, float, float, float, float, float, float, float, float, float, float]


class GridFrameInput(FrozenModel):
    """All data explicit; numerical bounds are software limits, not building-code limits."""

    x_bays: Annotated[int, Field(ge=1, le=3)]
    y_bays: Annotated[int, Field(ge=1, le=3)]
    storeys: Annotated[int, Field(ge=1, le=4)]
    bay_x_m: Annotated[float, Field(ge=1, le=12)]
    bay_y_m: Annotated[float, Field(ge=1, le=12)]
    storey_height_m: Annotated[float, Field(ge=2, le=6)]
    beam_width_mm: Annotated[float, Field(ge=100, le=1200)]
    beam_depth_mm: Annotated[float, Field(ge=100, le=1800)]
    column_x_mm: Annotated[float, Field(ge=100, le=1800)]
    column_y_mm: Annotated[float, Field(ge=100, le=1800)]
    elastic_modulus_mpa: Annotated[float, Field(ge=1000, le=100000)]
    poisson_ratio: Annotated[float, Field(ge=0, le=0.49)]
    x_beam_down_kn_m: Annotated[float, Field(ge=-1000, le=1000)]
    y_beam_down_kn_m: Annotated[float, Field(ge=-1000, le=1000)]
    joint_fx_kn: Annotated[float, Field(ge=-10000, le=10000)]
    joint_fy_kn: Annotated[float, Field(ge=-10000, le=10000)]
    joint_fz_kn: Annotated[float, Field(ge=-10000, le=10000)]
    scope_confirmed: Literal[True]

    @model_validator(mode="before")
    @classmethod
    def actual_confirmation(cls, value: Any) -> Any:
        """Do not accept 1 or other boolean aliases as an explicit scope confirmation."""
        if not isinstance(value, dict) or value.get("scope_confirmed") is not True:
            raise ValueError("Confirm the restricted experimental scope explicitly")
        return value

    @model_validator(mode="after")
    def geometry_not_overlapping(self) -> Self:
        """Prevent gross section dimensions from exceeding adjacent centreline spacings."""
        if self.column_x_mm >= self.bay_x_m * 1000:
            raise ValueError("Column X size must be smaller than the X centreline bay")
        if self.column_y_mm >= self.bay_y_m * 1000:
            raise ValueError("Column Y size must be smaller than the Y centreline bay")
        if self.beam_depth_mm >= self.storey_height_m * 1000:
            raise ValueError("Beam depth must be smaller than the storey height")
        if self.beam_width_mm >= min(self.bay_x_m, self.bay_y_m) * 1000:
            raise ValueError("Beam width must be smaller than each centreline bay")
        return self


class FrameBeamLineLoad(FrozenModel):
    """One explicit full-length downward beam load. Units: kN/m; tag is an integer."""

    member_tag: Annotated[int, Field(ge=1, le=160)]
    down_kn_m: Annotated[float, Field(ge=0, le=1000)]


class GridFrameBeamPatternInput(GridFrameInput):
    """Internal complete per-beam pattern, with no superposed uniform/joint case."""

    beam_line_loads: Annotated[tuple[FrameBeamLineLoad, ...], Field(min_length=4, max_length=96)]

    @field_validator("beam_line_loads", mode="before")
    @classmethod
    def bounded_beam_array(cls, value: Any) -> Any:
        if isinstance(value, list):
            if len(value) > 96:
                raise ValueError("At most 96 explicit beam segment loads are supported")
            return tuple(value)
        return value

    @model_validator(mode="after")
    def complete_unmixed_pattern(self) -> Self:
        from struct_ai.arms.frame_surface import beam_locations

        if any(
            getattr(self, name) != 0
            for name in (
                "x_beam_down_kn_m",
                "y_beam_down_kn_m",
                "joint_fx_kn",
                "joint_fy_kn",
                "joint_fz_kn",
            )
        ):
            raise ValueError("The separate uniform beam and joint inputs must all be explicit zero")
        if tuple(load.member_tag for load in self.beam_line_loads) != tuple(
            location[0] for location in beam_locations(self)
        ):
            raise ValueError("Exactly one ordered load is required for every grid beam")
        return self


class GridFrameStoreyInput(GridFrameInput):
    """Internal explicit additions for each elevated joint, ordered by level, row, column."""

    joint_extra_by_node_kn: Annotated[tuple[Float3, ...], Field(min_length=1, max_length=64)]

    @field_validator("joint_extra_by_node_kn", mode="before")
    @classmethod
    def json_arrays_to_tuples(cls, value: Any) -> Any:
        """The inherited confirmation precheck materialises JSON arrays as Python lists."""
        if isinstance(value, list):
            if len(value) > 64:
                raise ValueError("At most 64 elevated joint force vectors are supported")
            return tuple(tuple(item) if isinstance(item, list) else item for item in value)
        return value

    @model_validator(mode="after")
    def storey_loads_are_complete_and_bounded(self) -> Self:
        """Keep the total per-joint load inside the existing solver's software bounds."""
        expected = self.storeys * (self.x_bays + 1) * (self.y_bays + 1)
        if len(self.joint_extra_by_node_kn) != expected:
            raise ValueError("An explicit additional vector is required for every elevated joint")
        base = (self.joint_fx_kn, self.joint_fy_kn, self.joint_fz_kn)
        if any(
            abs(original + extra) > 10_000
            for joint in self.joint_extra_by_node_kn
            for original, extra in zip(base, joint, strict=True)
        ):
            raise ValueError("Total storey joint force exceeds the existing solver limit")
        return self


class SectionProperties(FrozenModel):
    """Gross cross-sectional properties and assumed material. Units: as suffixed."""

    area_m2: float
    iy_m4: float
    iz_m4: float
    torsion_j_m4: float
    elastic_modulus_kn_m2: float
    shear_modulus_kn_m2: float


class FrameNode(FrozenModel):
    """Global position and displacements/rotations. Units: m, m, m; m, m, m, rad, rad, rad."""

    tag: int
    storey: int
    position_m: Float3
    displacement: Float6


class FrameSupport(FrozenModel):
    """Fixed support action: global Fx/Fy/Fz (kN), Mx/My/Mz (kN·m)."""

    node: int
    position_m: Float3
    reaction: Float6


class FrameMember(FrozenModel):
    """Local end actions at i and j: Fx/Fy/Fz (kN), Mx/My/Mz (kN·m) per end."""

    tag: int
    kind: Literal["column", "x_beam", "y_beam"]
    node_i: int
    node_j: int
    length_m: float
    local_end_actions: Float12


class FrameStation(FrozenModel):
    """Positive-face local section cut at x from member end i. Units: m, kN, kN·m."""

    x_m: Annotated[float, Field(ge=0)]
    local_cut_actions: Float6


class FrameComponentExtrema(FrozenModel):
    """One component's extrema for ONE static case, not a load-combination envelope."""

    component: Literal["Fx", "Fy", "Fz", "Mx", "My", "Mz"]
    units: Literal["kN", "kN·m"]
    minimum: float
    minimum_x_m: Annotated[float, Field(ge=0)]
    maximum: float
    maximum_x_m: Annotated[float, Field(ge=0)]


class MemberStations(FrozenModel):
    """A member's section cuts and single-case component extrema. Units: suffixes."""

    member_tag: int
    length_m: Annotated[float, Field(gt=0)]
    local_z_load_kn_m: float
    stations: tuple[FrameStation, ...]
    component_extrema: tuple[FrameComponentExtrema, ...]


class BalanceComponent(FrozenModel):
    """Unrounded equilibrium residual and its numerical tolerance. Units: kN or kN·m."""

    component: Literal["Fx", "Fy", "Fz", "Mx", "My", "Mz"]
    residual: float
    tolerance: float
    units: Literal["kN", "kN·m"]

    @model_validator(mode="after")
    def passed(self) -> Self:
        """Only balanced finite outputs are publishable; not a building safety check."""
        if self.tolerance <= 0 or abs(self.residual) > self.tolerance:
            raise ValueError("Frame equilibrium residual exceeds numerical tolerance")
        return self


class GridFrameResult(FrozenModel):
    """One experimental static case, with no design or building acceptance claim."""

    kind: Literal["EXPERIMENTAL_GRID_FRAME"]
    analysis_revision: Literal["regular-elastic-grid-v1"]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    engine_version: str
    solver_version: str
    solver_package_version: str
    inputs: GridFrameInput
    beam: SectionProperties
    column: SectionProperties
    nodes: tuple[FrameNode, ...]
    supports: tuple[FrameSupport, ...]
    members: tuple[FrameMember, ...]
    applied_resultant: Float6
    equilibrium: tuple[BalanceComponent, ...]
    code_usage: CodeUsageSnapshot
    limitations: tuple[str, ...]

    @model_validator(mode="after")
    def structural_completeness(self) -> Self:
        """Reject empty/inconsistent result structures, including forged result payloads."""
        i = self.inputs
        if len(self.nodes) != (i.storeys + 1) * (i.x_bays + 1) * (i.y_bays + 1):
            raise ValueError("Unexpected node count")
        if len(self.supports) != (i.x_bays + 1) * (i.y_bays + 1):
            raise ValueError("Unexpected support count")
        expected_members = i.storeys * (
            (i.x_bays + 1) * (i.y_bays + 1) + i.x_bays * (i.y_bays + 1) + i.y_bays * (i.x_bays + 1)
        )
        if len(self.members) != expected_members:
            raise ValueError("Unexpected member count")
        if tuple(item.component for item in self.equilibrium) != (
            "Fx",
            "Fy",
            "Fz",
            "Mx",
            "My",
            "Mz",
        ):
            raise ValueError("All six equilibrium components are required")
        if self.code_usage.constants:
            raise ValueError("This mechanics experiment consumes no code constants")
        if len({node.tag for node in self.nodes}) != len(self.nodes):
            raise ValueError("Duplicate node tags")
        if len({member.tag for member in self.members}) != len(self.members):
            raise ValueError("Duplicate member tags")
        return self


class GridFrameResultV2(GridFrameResult):
    """Adds statics-derived station cuts and extrema for the existing single load case."""

    analysis_revision: Literal["regular-elastic-grid-v2"]
    member_stations: tuple[MemberStations, ...]

    @model_validator(mode="after")
    def station_consistency(self) -> Self:
        """Do not accept inconsistent station evidence, even with a recomputed hash."""
        from struct_ai.arms.frame_stations import calculate_member_stations
        from struct_ai.exceptions import SolverFailure

        try:
            expected = calculate_member_stations(self.inputs, self.members)
        except (SolverFailure, ArithmeticError) as error:
            raise ValueError("Frame station equilibrium failed") from error
        if self.member_stations != expected:
            raise ValueError("Frame station cuts or extrema do not match the member actions")
        return self


class GridFrameStoreyResult(GridFrameResultV2):
    """Versioned inner case with explicit per-storey joint additions."""

    analysis_revision: Literal["regular-elastic-grid-storey-load-v1"]
    inputs: GridFrameStoreyInput


class GridFrameBeamPatternResult(GridFrameResultV2):
    """Versioned inner case with a complete explicit beam-segment load pattern."""

    analysis_revision: Literal["regular-elastic-grid-beam-pattern-v1"]
    inputs: GridFrameBeamPatternInput


class GridFrameRun(FrozenModel):
    """Hash-bound immutable result; integrity is not independent engineering validation."""

    result: Annotated[
        GridFrameResult | GridFrameResultV2 | GridFrameStoreyResult | GridFrameBeamPatternResult,
        Field(discriminator="analysis_revision"),
    ]
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Experimental frame result hash does not match its contents")
        return self
