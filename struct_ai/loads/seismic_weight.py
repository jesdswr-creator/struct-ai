"""Bounded floor seismic-weight arithmetic from explicitly apportioned loads.

No automatic take-down, completeness, method eligibility, frame loading or design is implied.
Units: kN, m, kN/m². Code values are unverified and their actual use is retained.
"""

from __future__ import annotations

import math
from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator

from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import CodeRegistry, CodeUsageSnapshot, Digest
from struct_ai.loads.draft_code import CodeLookup, snapshot_lookup, tracking_lookup
from struct_ai.serialization import content_hash

# These are resource/numerical bounds, not limits permitted by the standard.
Height = Annotated[float, Field(ge=0.01, le=30)]
Area = Annotated[float, Field(gt=0, le=100_000)]
Weight = Annotated[float, Field(ge=0, le=1_000_000)]
Pressure = Annotated[float, Field(ge=0, le=100)]


class WeightLevelInput(FrozenModel):
    """One floor's independent contributions; the final level is always the roof.

    Zero partition pressure explicitly declares there are no interior partitions at this level.
    The allocated dead weight excludes the separately entered equipment and partitions.
    """

    height_m: Height
    area_m2: Area
    allocated_dead_kn: Weight
    imposed_kn_m2: Pressure
    fixed_equipment_kn: Weight
    partition_kn_m2: Pressure


class SeismicWeightInput(FrozenModel):
    """Human-established allocated inputs and explicit acknowledgement of excluded loads."""

    source_reference: Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
    levels: Annotated[tuple[WeightLevelInput, ...], Field(min_length=1, max_length=8)]
    scope_confirmed: Literal[True]

    @field_validator("scope_confirmed", mode="before")
    @classmethod
    def explicit_confirmation(cls, value: Any) -> Any:
        if value is not True:
            raise ValueError(
                "Explicit confirmation of the weight-calculator exclusions is required"
            )
        return value

    @model_validator(mode="after")
    def ordered_levels(self) -> Self:
        if any(
            a.height_m >= b.height_m for a, b in zip(self.levels, self.levels[1:], strict=False)
        ):
            raise ValueError("Heights must be strictly increasing; the last level is the roof")
        return self


class WeightLevelResult(FrozenModel):
    level: Annotated[int, Field(ge=1, le=8)]
    kind: Literal["FLOOR", "ROOF"]
    imposed_fraction: Annotated[float, Field(ge=0, le=1)]
    included_imposed_kn: Annotated[float, Field(ge=0)]
    used_partition_pressure_kn_m2: Annotated[float, Field(ge=0)]
    included_partition_kn: Annotated[float, Field(ge=0)]
    seismic_weight_kn: Annotated[float, Field(ge=0)]


def _calculate(
    data: SeismicWeightInput, lookup: CodeLookup
) -> tuple[tuple[WeightLevelResult, ...], float]:
    levels: list[WeightLevelResult] = []
    for index, level in enumerate(data.levels):
        roof = index == len(data.levels) - 1
        if roof:
            fraction = lookup("is1893_2016.weight.roof.imposed_fraction", "1")
        else:
            boundary = lookup("is1893_2016.weight.floor.intensity_boundary", "kN/m²")
            if not math.isfinite(boundary) or boundary <= 0:
                raise ValueError("The floor-imposed boundary is invalid")
            key = "low_fraction" if level.imposed_kn_m2 <= boundary else "high_fraction"
            fraction = lookup(f"is1893_2016.weight.floor.{key}", "1")
        if not 0 <= fraction <= 1:
            raise ValueError("The recorded imposed-load fraction is outside its physical range")
        used_partition = 0.0
        if level.partition_kn_m2 > 0:
            minimum = lookup("is1893_2016.weight.partition.minimum_pressure", "kN/m²")
            if minimum < 0:
                raise ValueError("The recorded partition minimum is invalid")
            used_partition = max(level.partition_kn_m2, minimum)
        imposed = level.area_m2 * level.imposed_kn_m2 * fraction
        partitions = level.area_m2 * used_partition
        total = math.fsum((level.allocated_dead_kn, level.fixed_equipment_kn, imposed, partitions))
        levels.append(
            WeightLevelResult(
                level=index + 1,
                kind="ROOF" if roof else "FLOOR",
                imposed_fraction=fraction,
                included_imposed_kn=imposed,
                used_partition_pressure_kn_m2=used_partition,
                included_partition_kn=partitions,
                seismic_weight_kn=total,
            )
        )
    total_weight = math.fsum(level.seismic_weight_kn for level in levels)
    if not math.isfinite(total_weight) or total_weight <= 0:
        raise ValueError("Total seismic weight must be finite and positive")
    return tuple(levels), total_weight


class SeismicWeightResult(FrozenModel):
    kind: Literal["DRAFT_ALLOCATED_SEISMIC_WEIGHT"]
    analysis_revision: Literal["seismic-weight-2016-draft-v1"]
    building_design_available: Literal[False]
    seismic_analysis_available: Literal[False]
    verified_code_compliance: Literal[False]
    applied_to_frame: Literal[False]
    inputs: SeismicWeightInput
    levels: tuple[WeightLevelResult, ...]
    total_seismic_weight_kn: Annotated[float, Field(gt=0)]
    code_usage: CodeUsageSnapshot

    @field_validator(
        "building_design_available",
        "seismic_analysis_available",
        "verified_code_compliance",
        "applied_to_frame",
        mode="before",
    )
    @classmethod
    def explicit_false(cls, value: Any) -> Any:
        if value is not False:
            raise ValueError("This availability flag must be explicitly false")
        return value

    @model_validator(mode="after")
    def verify_arithmetic(self) -> Self:
        lookup, assert_exact = snapshot_lookup(self.code_usage)
        expected_levels, expected_total = _calculate(self.inputs, lookup)
        assert_exact()
        if self.levels != expected_levels or self.total_seismic_weight_kn != expected_total:
            raise ValueError("Weight breakdown does not match its inputs and recorded code values")
        return self


class SeismicWeightRun(FrozenModel):
    """Hash-bound draft result; not a signature or evidence of engineering approval."""

    result: SeismicWeightResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Seismic weight result hash does not match its contents")
        return self


def calculate_seismic_weight(data: SeismicWeightInput, registry: CodeRegistry) -> SeismicWeightRun:
    lookup, snapshot = tracking_lookup(registry)
    levels, total = _calculate(data, lookup)
    result = SeismicWeightResult(
        kind="DRAFT_ALLOCATED_SEISMIC_WEIGHT",
        analysis_revision="seismic-weight-2016-draft-v1",
        building_design_available=False,
        seismic_analysis_available=False,
        verified_code_compliance=False,
        applied_to_frame=False,
        inputs=data,
        levels=levels,
        total_seismic_weight_kn=total,
        code_usage=snapshot(),
    )
    return SeismicWeightRun(result=result, result_hash=content_hash(result))
