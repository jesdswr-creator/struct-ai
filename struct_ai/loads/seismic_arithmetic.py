"""Explicit horizontal-force arithmetic, not a seismic analysis or code applicability check.

No code value, mass, period, spectrum, diaphragm or frame loading is inferred. Units: kN, m.
"""

from __future__ import annotations

import math
from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator

from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.serialization import content_hash

# Bounded software domain, not limits permitted by any standard.
Coefficient = Annotated[float, Field(gt=0, le=20)]
LevelHeight = Annotated[float, Field(ge=0.01, le=30)]
LevelWeight = Annotated[float, Field(ge=0, le=10_000_000)]


class SeismicArithmeticInput(FrozenModel):
    """User-established values for one illustrative, horizontal scalar calculation."""

    source_reference: Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
    zone_factor_z: Coefficient
    importance_factor_i: Coefficient
    response_factor_r: Coefficient
    spectrum_x: Coefficient
    spectrum_y: Coefficient
    minimum_horizontal_coefficient: Annotated[float, Field(ge=0, le=20)]
    heights_m: Annotated[tuple[LevelHeight, ...], Field(min_length=1, max_length=8)]
    seismic_weights_kn: Annotated[tuple[LevelWeight, ...], Field(min_length=1, max_length=8)]
    scope_confirmed: Literal[True]

    @field_validator("scope_confirmed", mode="before")
    @classmethod
    def explicit_confirmation(cls, value: Any) -> Any:
        if value is not True:
            raise ValueError("Explicit confirmation of the arithmetic-only scope is required")
        return value

    @model_validator(mode="after")
    def complete_levels(self) -> Self:
        if len(self.heights_m) != len(self.seismic_weights_kn):
            raise ValueError("Enter one seismic weight for each height, bottom to top")
        if any(a >= b for a, b in zip(self.heights_m, self.heights_m[1:], strict=False)):
            raise ValueError("Level heights must be strictly increasing above the base")
        if math.fsum(self.seismic_weights_kn) <= 0:
            raise ValueError("At least one explicitly established level weight must be positive")
        return self


class SeismicLevelArithmetic(FrozenModel):
    """One positive-direction force and cumulative shear from that level to the roof."""

    level: Annotated[int, Field(ge=1)]
    height_m: LevelHeight
    weight_kn: LevelWeight
    distribution_fraction: Annotated[float, Field(ge=0, le=1)]
    positive_force_kn: Annotated[float, Field(ge=0)]
    positive_storey_shear_kn: Annotated[float, Field(ge=0)]


class SeismicAxisArithmetic(FrozenModel):
    """One axis; negative-direction forces are the negatives of these scalars."""

    direction: Literal["X", "Y"]
    spectral_ordinate: Coefficient
    calculated_coefficient: Annotated[float, Field(gt=0)]
    user_minimum_coefficient: Annotated[float, Field(ge=0)]
    used_coefficient: Annotated[float, Field(gt=0)]
    total_seismic_weight_kn: Annotated[float, Field(gt=0)]
    positive_base_shear_kn: Annotated[float, Field(gt=0)]
    positive_base_overturning_kn_m: Annotated[float, Field(gt=0)]
    levels: tuple[SeismicLevelArithmetic, ...]


def _axis(data: SeismicArithmeticInput, direction: Literal["X", "Y"]) -> SeismicAxisArithmetic:
    """Evaluate the supplied coefficients and W*h² fractions; no code branch is chosen."""
    spectrum = data.spectrum_x if direction == "X" else data.spectrum_y
    coefficient = (data.zone_factor_z / 2) * (data.importance_factor_i / data.response_factor_r)
    coefficient *= spectrum
    used = max(coefficient, data.minimum_horizontal_coefficient)
    total_weight = math.fsum(data.seismic_weights_kn)
    base = used * total_weight
    terms = tuple(
        weight * height**2
        for weight, height in zip(data.seismic_weights_kn, data.heights_m, strict=True)
    )
    denominator = math.fsum(terms)
    fractions = tuple(term / denominator for term in terms)
    forces = tuple(base * fraction for fraction in fractions)
    overturning = math.fsum(
        force * height for force, height in zip(forces, data.heights_m, strict=True)
    )
    levels = tuple(
        SeismicLevelArithmetic(
            level=index + 1,
            height_m=data.heights_m[index],
            weight_kn=data.seismic_weights_kn[index],
            distribution_fraction=fractions[index],
            positive_force_kn=forces[index],
            positive_storey_shear_kn=math.fsum(forces[index:]),
        )
        for index in range(len(forces))
    )
    if not math.isclose(math.fsum(forces), base, rel_tol=1e-12, abs_tol=1e-10):
        raise ValueError("Floor force sum did not recover the total horizontal force")
    return SeismicAxisArithmetic(
        direction=direction,
        spectral_ordinate=spectrum,
        calculated_coefficient=coefficient,
        user_minimum_coefficient=data.minimum_horizontal_coefficient,
        used_coefficient=used,
        total_seismic_weight_kn=total_weight,
        positive_base_shear_kn=base,
        positive_base_overturning_kn_m=overturning,
        levels=levels,
    )


class SeismicArithmeticResult(FrozenModel):
    kind: Literal["EXPERIMENTAL_SEISMIC_FORCE_ARITHMETIC"]
    analysis_revision: Literal["seismic-force-arithmetic-v1"]
    building_design_available: Literal[False]
    seismic_analysis_available: Literal[False]
    verified_code_compliance: Literal[False]
    applied_to_frame: Literal[False]
    inputs: SeismicArithmeticInput
    x: SeismicAxisArithmetic
    y: SeismicAxisArithmetic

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
    def outputs_match_inputs(self) -> Self:
        if self.x != _axis(self.inputs, "X") or self.y != _axis(self.inputs, "Y"):
            raise ValueError("Stored seismic arithmetic does not match the supplied values")
        return self


class SeismicArithmeticRun(FrozenModel):
    """Content hash is a change detector, not a signature, code review or approval."""

    result: SeismicArithmeticResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Seismic arithmetic result hash does not match its contents")
        return self


def calculate_seismic_arithmetic(data: SeismicArithmeticInput) -> SeismicArithmeticRun:
    """Calculate independent X and Y scalars only; no frame or code analysis."""
    result = SeismicArithmeticResult(
        kind="EXPERIMENTAL_SEISMIC_FORCE_ARITHMETIC",
        analysis_revision="seismic-force-arithmetic-v1",
        building_design_available=False,
        seismic_analysis_available=False,
        verified_code_compliance=False,
        applied_to_frame=False,
        inputs=data,
        x=_axis(data, "X"),
        y=_axis(data, "Y"),
    )
    return SeismicArithmeticRun(result=result, result_hash=content_hash(result))
