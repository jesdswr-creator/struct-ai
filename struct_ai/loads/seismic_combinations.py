"""Draft RC gravity/EQ factor rows for one set of independent linear source cases.

No code applicability, source classification, omitted load patterns or design is inferred.
"""

from __future__ import annotations

import itertools
from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator

from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import CodeRegistry, CodeUsageSnapshot, Digest
from struct_ai.loads.draft_code import CodeLookup, snapshot_lookup, tracking_lookup
from struct_ai.serialization import content_hash

Mode = Literal["SINGLE", "HORIZONTAL_100_30", "THREE_100_30_30"]


class CombinationTemplateInput(FrozenModel):
    """The source names merely identify columns, not their actual contents or applicability."""

    mode: Mode
    source_names: Annotated[tuple[str, ...], Field(min_length=4, max_length=5)]
    scope_confirmed: Literal[True]

    @field_validator("scope_confirmed", mode="before")
    @classmethod
    def explicit_confirmation(cls, value: Any) -> Any:
        if value is not True:
            raise ValueError("Explicit confirmation of the template exclusions is required")
        return value

    @model_validator(mode="after")
    def exact_source_names(self) -> Self:
        expected = {"DL", "LL", "EQX", "EQY"}
        if self.mode == "THREE_100_30_30":
            expected.add("EQZ")
        if len(self.source_names) != len(expected) or set(self.source_names) != expected:
            raise ValueError("Use exactly DL, LL, EQX, EQY and, for three components, EQZ")
        return self


class GeneratedFactorRow(FrozenModel):
    name: Annotated[str, Field(pattern=r"^DRAFT_[0-9]{2}$")]
    factors: Annotated[tuple[float, ...], Field(min_length=4, max_length=5)]


def _generate(data: CombinationTemplateInput, lookup: CodeLookup) -> tuple[GeneratedFactorRow, ...]:
    gravity = lookup("is456_2000.combination.gravity_dead_imposed", "1")
    with_live = lookup("is1893_2016.combination.eq_with_imposed", "1")
    without_live = lookup("is1893_2016.combination.eq_without_imposed", "1")
    stabilizing = lookup("is1893_2016.combination.stabilizing_dead", "1")
    if not all(0 < number <= 10 for number in (gravity, with_live, without_live, stabilizing)):
        raise ValueError("Recorded load factors are outside the software's physical range")
    axes = ("EQX", "EQY") if data.mode != "THREE_100_30_30" else ("EQX", "EQY", "EQZ")
    vectors: list[dict[str, float]] = []
    if data.mode == "SINGLE":
        for primary in axes:
            for sign in (1, -1):
                vectors.append({axis: float(sign if axis == primary else 0) for axis in axes})
    else:
        secondary = lookup("is1893_2016.combination.secondary_direction", "1")
        if not 0 < secondary < 1:
            raise ValueError("The recorded secondary-direction fraction is invalid")
        for primary in axes:
            for signs in itertools.product((1, -1), repeat=len(axes)):
                vectors.append(
                    {
                        axis: sign * (1.0 if axis == primary else secondary)
                        for axis, sign in zip(axes, signs, strict=True)
                    }
                )
    mappings = [{"DL": gravity, "LL": gravity, **dict.fromkeys(axes, 0.0)}]
    for dead, live, seismic in (
        (with_live, with_live, with_live),
        (without_live, 0.0, without_live),
        (stabilizing, 0.0, without_live),
    ):
        for vector in vectors:
            mappings.append(
                {
                    "DL": dead,
                    "LL": live,
                    **{axis: seismic * value for axis, value in vector.items()},
                }
            )
    return tuple(
        GeneratedFactorRow(
            name=f"DRAFT_{index:02d}", factors=tuple(mapping[name] for name in data.source_names)
        )
        for index, mapping in enumerate(mappings, start=1)
    )


class CombinationTemplateResult(FrozenModel):
    kind: Literal["DRAFT_DIRECTIONAL_RC_COMBINATION_TEMPLATE"]
    analysis_revision: Literal["rc-directional-combinations-2016-draft-v1"]
    complete_combinations_available: Literal[False]
    verified_code_compliance: Literal[False]
    building_design_available: Literal[False]
    inputs: CombinationTemplateInput
    rows: tuple[GeneratedFactorRow, ...]
    code_usage: CodeUsageSnapshot

    @field_validator(
        "complete_combinations_available",
        "verified_code_compliance",
        "building_design_available",
        mode="before",
    )
    @classmethod
    def explicit_false(cls, value: Any) -> Any:
        if value is not False:
            raise ValueError("This availability flag must be explicitly false")
        return value

    @model_validator(mode="after")
    def verify_rows(self) -> Self:
        lookup, assert_exact = snapshot_lookup(self.code_usage)
        expected = _generate(self.inputs, lookup)
        assert_exact()
        if self.rows != expected:
            raise ValueError("Generated factors do not match the recorded basis and source order")
        return self


class CombinationTemplateRun(FrozenModel):
    result: CombinationTemplateResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Combination template hash does not match its contents")
        return self


def generate_combination_template(
    data: CombinationTemplateInput, registry: CodeRegistry
) -> CombinationTemplateRun:
    lookup, snapshot = tracking_lookup(registry)
    rows = _generate(data, lookup)
    result = CombinationTemplateResult(
        kind="DRAFT_DIRECTIONAL_RC_COMBINATION_TEMPLATE",
        analysis_revision="rc-directional-combinations-2016-draft-v1",
        complete_combinations_available=False,
        verified_code_compliance=False,
        building_design_available=False,
        inputs=data,
        rows=rows,
        code_usage=snapshot(),
    )
    return CombinationTemplateRun(result=result, result_hash=content_hash(result))
