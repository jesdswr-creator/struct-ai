"""Contracts for user-defined concurrent combinations of experimental frame cases.

No case classification, factors, code-completeness, seismic applicability or design is inferred.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator

from struct_ai.arms.frame_lateral_models import PrescribedLateralRun
from struct_ai.arms.frame_models import BalanceComponent, Float6, Float12, GridFrameRun
from struct_ai.arms.frame_surface_models import SurfaceFrameRun
from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.serialization import content_hash

MAX_MULTICASE_ROWS = 80  # Transport/resource bound, NOT a code or engineering limit.

Name = Annotated[str, Field(min_length=1, max_length=24, pattern=r"^[A-Za-z][A-Za-z0-9_]*$")]
Factor = Annotated[float, Field(ge=-10, le=10)]  # transport/solver bound, NOT a code limit
FrameSource = GridFrameRun | PrescribedLateralRun | SurfaceFrameRun


class NamedFrameSource(FrozenModel):
    """One explicitly named single-case snapshot, including its full original evidence."""

    name: Name
    source: FrameSource


class ExplicitFrameCombination(FrozenModel):
    """All factors are explicitly supplied, one per source in the same order."""

    name: Name
    factors: Annotated[tuple[Factor, ...], Field(min_length=1, max_length=12)]

    @model_validator(mode="after")
    def not_all_zero(self) -> Self:
        if not any(factor != 0 for factor in self.factors):
            raise ValueError("A combination must contain at least one nonzero factor")
        return self


class MultiFrameInput(FrozenModel):
    """Bounded snapshots and user factors; their design adequacy is not checked."""

    basis_reference: Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
    sources: Annotated[tuple[NamedFrameSource, ...], Field(min_length=1, max_length=12)]
    combinations: Annotated[
        tuple[ExplicitFrameCombination, ...], Field(min_length=1, max_length=MAX_MULTICASE_ROWS)
    ]
    scope_confirmed: Literal[True]

    @field_validator("scope_confirmed", mode="before")
    @classmethod
    def explicit_confirmation(cls, value: Any) -> Any:
        if value is not True:
            raise ValueError("Explicit confirmation of the multi-case mechanics scope is required")
        return value

    @model_validator(mode="after")
    def consistent_sources_and_factors(self) -> Self:
        from struct_ai.arms.frame_multicase import validate_compatible_sources

        names = tuple(source.name for source in self.sources)
        if len(set(names)) != len(names):
            raise ValueError("Source names must be unique")
        if len({combination.name for combination in self.combinations}) != len(self.combinations):
            raise ValueError("Combination names must be unique")
        if any(len(combination.factors) != len(self.sources) for combination in self.combinations):
            raise ValueError("Every combination needs one explicit factor for every source")
        validate_compatible_sources(self.sources)
        return self


class CombinedNode(FrozenModel):
    """Global node displacement and rotation; units m and radians."""

    node: int
    displacement: Float6


class CombinedSupport(FrozenModel):
    """Global support reaction; units kN and kN m."""

    node: int
    reaction: Float6


class CombinedMember(FrozenModel):
    """Local end actions and uniform local-z line load; units kN, kN m, kN/m."""

    member_tag: int
    local_end_actions: Float12
    local_z_load_kn_m: float


class CombinedFrameResponse(FrozenModel):
    name: Name
    applied_resultant: Float6
    nodes: tuple[CombinedNode, ...]
    supports: tuple[CombinedSupport, ...]
    members: tuple[CombinedMember, ...]
    equilibrium: tuple[BalanceComponent, ...]


class MultiFrameResult(FrozenModel):
    kind: Literal["EXPERIMENTAL_MULTICASE_FRAME_COMBINATIONS"]
    analysis_revision: Literal["regular-elastic-grid-multicase-v1"]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    seismic_analysis_available: Literal[False]
    complete_combinations_available: Literal[False]
    member_design_available: Literal[False]
    inputs: MultiFrameInput
    combinations: tuple[CombinedFrameResponse, ...]

    @field_validator(
        "building_design_available",
        "verified_code_compliance",
        "seismic_analysis_available",
        "complete_combinations_available",
        "member_design_available",
        mode="before",
    )
    @classmethod
    def explicit_false(cls, value: Any) -> Any:
        if value is not False:
            raise ValueError("This availability flag must be explicitly false")
        return value

    @model_validator(mode="after")
    def consistent_responses(self) -> Self:
        from struct_ai.arms.frame_multicase import combine_responses

        if self.combinations != combine_responses(self.inputs):
            raise ValueError("Stored multi-case responses do not match the supplied factors")
        return self


class MultiFrameRun(FrozenModel):
    """Change-detection hash; not a signature, source authentication or project approval."""

    result: MultiFrameResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Multi-case result hash does not match its contents")
        return self
