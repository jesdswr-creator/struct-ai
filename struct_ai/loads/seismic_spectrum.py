"""Draft 2016 horizontal spectra, not a building or response-spectrum analysis.

Soil, seismic zone, period, I and R are selected by the user, not inferred. Formula
endpoints omitted in the source are deliberately refused. Units are seconds and ratios.
"""

from __future__ import annotations

import math
from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator

from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import CodeRegistry, CodeUsageSnapshot, Digest
from struct_ai.exceptions import ScopeRefusal
from struct_ai.loads.draft_code import CodeLookup, snapshot_lookup, tracking_lookup
from struct_ai.serialization import content_hash

Method = Literal["EQUIVALENT_STATIC", "RESPONSE_SPECTRUM"]
Soil = Literal["I", "II", "III"]
Zone = Literal["II", "III", "IV", "V"]
# Explicit software bounds, not code limits or an applicability screen.
Period = Annotated[float, Field(gt=0, le=100)]
Factor = Annotated[float, Field(gt=0, le=20)]


class HorizontalSpectrumInput(FrozenModel):
    """User-reviewed basis, two horizontal periods and no automatic location selection."""

    source_reference: Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
    method: Method
    soil: Soil
    zone: Zone
    importance_factor_i: Factor
    response_factor_r: Factor
    period_x_s: Period
    period_y_s: Period
    scope_confirmed: Literal[True]

    @field_validator("scope_confirmed", mode="before")
    @classmethod
    def explicit_confirmation(cls, value: Any) -> Any:
        if value is not True:
            raise ValueError("Explicit confirmation of the spectrum limitations is required")
        return value


class HorizontalSpectrumAxis(FrozenModel):
    """One ordinate and its raw coefficient, without the building's minimum shear."""

    direction: Literal["X", "Y"]
    period_s: Period
    branch: Literal["RAMP", "PLATEAU", "INVERSE_PERIOD", "LONG_PERIOD"]
    sa_over_g: Annotated[float, Field(gt=0)]
    raw_horizontal_coefficient: Annotated[float, Field(gt=0)]


def _axis(
    data: HorizontalSpectrumInput,
    direction: Literal["X", "Y"],
    zone_factor: float,
    zone_multiplier: float,
    lookup: CodeLookup,
) -> HorizontalSpectrumAxis:
    """Use the printed open intervals literally; no guessed equality at a breakpoint."""
    period = data.period_x_s if direction == "X" else data.period_y_s
    prefix = f"is1893_2016.spectrum.soil_{data.soil.lower()}"
    shoulder = lookup(prefix + ".plateau_end", "s")
    long_start = lookup("is1893_2016.spectrum.inverse_end", "s")
    ramp_end = (
        lookup("is1893_2016.spectrum.response_ramp_end", "s")
        if data.method == "RESPONSE_SPECTRUM"
        else None
    )
    if not 0 < shoulder < long_start or (ramp_end is not None and not 0 < ramp_end < shoulder):
        raise ValueError("Recorded spectrum breakpoints are not strictly ordered and positive")
    omitted_boundaries = (
        (shoulder, long_start) if ramp_end is None else (ramp_end, shoulder, long_start)
    )
    if period in omitted_boundaries:
        raise ScopeRefusal(
            "The printed spectrum does not define equality at this branch boundary; "
            "no ordinate was selected.",
            clause="IS 1893 (Part 1):2016 6.4.2(a,b); unresolved endpoint interpretation",
            value={"direction": direction, "period_s": period},
            limit="a period strictly inside a published interval and independent review",
        )
    if ramp_end is not None and period < ramp_end:
        branch = "RAMP"
        intercept = lookup("is1893_2016.spectrum.response_ramp_intercept", "1")
        slope = lookup("is1893_2016.spectrum.response_ramp_slope", "1/s")
        ordinate = intercept + slope * period
    elif period < shoulder:
        branch = "PLATEAU"
        ordinate = lookup("is1893_2016.spectrum.plateau", "1")
    elif period < long_start:
        branch = "INVERSE_PERIOD"
        ordinate = lookup(prefix + ".inverse_numerator", "s") / period
    else:
        branch = "LONG_PERIOD"
        ordinate = lookup(prefix + ".long_period", "1")
    coefficient = (
        zone_factor * zone_multiplier * data.importance_factor_i / data.response_factor_r * ordinate
    )
    if not all(math.isfinite(v) and v > 0 for v in (ordinate, coefficient)):
        raise ValueError("The recorded spectrum yields a nonpositive or nonfinite result")
    return HorizontalSpectrumAxis(
        direction=direction,
        period_s=period,
        branch=branch,
        sa_over_g=ordinate,
        raw_horizontal_coefficient=coefficient,
    )


def _calculate(
    data: HorizontalSpectrumInput, lookup: CodeLookup
) -> tuple[float, HorizontalSpectrumAxis, HorizontalSpectrumAxis]:
    zone_factor = lookup("is1893_2016.zone." + data.zone.lower(), "1")
    multiplier = lookup("is1893_2016.spectrum.design_half_factor", "1")
    if not 0 < zone_factor <= 1 or not 0 < multiplier <= 1:
        raise ValueError("Recorded zone factor or horizontal multiplier is outside its domain")
    return (
        zone_factor,
        _axis(data, "X", zone_factor, multiplier, lookup),
        _axis(data, "Y", zone_factor, multiplier, lookup),
    )


class HorizontalSpectrumResult(FrozenModel):
    """Immutable, hash-bound draft ordinates; this is not an earthquake load case."""

    kind: Literal["DRAFT_HORIZONTAL_SPECTRUM_ORDINATES"]
    analysis_revision: Literal["is1893-2016-horizontal-spectrum-draft-v1"]
    seismic_analysis_available: Literal[False]
    minimum_shear_applied: Literal[False]
    applied_to_frame: Literal[False]
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    inputs: HorizontalSpectrumInput
    zone_factor_z: Annotated[float, Field(gt=0, le=1)]
    x: HorizontalSpectrumAxis
    y: HorizontalSpectrumAxis
    code_usage: CodeUsageSnapshot

    @field_validator(
        "seismic_analysis_available",
        "minimum_shear_applied",
        "applied_to_frame",
        "building_design_available",
        "verified_code_compliance",
        mode="before",
    )
    @classmethod
    def explicitly_false(cls, value: Any) -> Any:
        if value is not False:
            raise ValueError("This availability flag must be explicitly false")
        return value

    @model_validator(mode="after")
    def verify_arithmetic(self) -> Self:
        lookup, assert_exact = snapshot_lookup(self.code_usage)
        expected = _calculate(self.inputs, lookup)
        assert_exact()
        if (self.zone_factor_z, self.x, self.y) != expected:
            raise ValueError("Stored spectrum does not match its inputs and recorded code values")
        return self


class HorizontalSpectrumRun(FrozenModel):
    """A content hash detects changes; it is not a signature or an engineering approval."""

    result: HorizontalSpectrumResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Spectrum result hash does not match its contents")
        return self


def calculate_horizontal_spectrum(
    data: HorizontalSpectrumInput, registry: CodeRegistry
) -> HorizontalSpectrumRun:
    lookup, snapshot = tracking_lookup(registry)
    zone, x, y = _calculate(data, lookup)
    result = HorizontalSpectrumResult(
        kind="DRAFT_HORIZONTAL_SPECTRUM_ORDINATES",
        analysis_revision="is1893-2016-horizontal-spectrum-draft-v1",
        seismic_analysis_available=False,
        minimum_shear_applied=False,
        applied_to_frame=False,
        building_design_available=False,
        verified_code_compliance=False,
        inputs=data,
        zone_factor_z=zone,
        x=x,
        y=y,
        code_usage=snapshot(),
    )
    return HorizontalSpectrumRun(result=result, result_hash=content_hash(result))
