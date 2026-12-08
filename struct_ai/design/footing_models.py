"""Essential external facts for a bounded axial square pad, not complete foundation design."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from struct_ai.checks import CheckResult, FrozenModel, NonEmptyText
from struct_ai.codes.registry import CodeUsageSnapshot, Digest
from struct_ai.design.beam_check_models import ConcreteGrade, DraftCheckInput, TraceQuantity
from struct_ai.serialization import content_hash

# Finite software domains, not design defaults or code allowances.
Length = Annotated[float, Field(gt=0, le=20_000)]
Force = Annotated[float, Field(gt=0, le=100_000)]


class FootingColumn(FrozenModel):
    """Reactions at the top of the pad, including the supported column weight. Units: suffixes."""

    service_compression_kn: Force
    factored_compression_kn: Force
    width_x_mm: Annotated[float, Field(ge=100, le=3_000)]
    depth_y_mm: Annotated[float, Field(ge=100, le=3_000)]
    reaction_reference: NonEmptyText


class FootingSoil(FrozenModel):
    """Supplied capacity; one uniform dry weight for original soil AND backfill, level site."""

    allowable_bearing_pressure_kpa: Annotated[float, Field(gt=0, le=10_000)]
    bearing_basis: Literal["GROSS_ALLOWABLE", "NET_ALLOWABLE"]
    founding_depth_mm: Length
    dry_soil_unit_weight_kn_m3: Annotated[float, Field(gt=0, le=40)]
    geotechnical_report_reference: NonEmptyText


class FootingProvision(FrozenModel):
    """Physical section/material choices; width and steel count are calculated, not questions."""

    thickness_mm: Annotated[float, Field(ge=100, le=3_000)]
    available_square_width_mm: Length
    concrete_grade: ConcreteGrade
    steel_grade: Literal["Fe415", "Fe500"]
    cover_mm: Annotated[float, Field(gt=0, le=200)]
    bar_diameter_mm: Annotated[float, Field(ge=8, le=40)]
    nominal_maximum_aggregate_mm: Annotated[float, Field(gt=0, le=80)]

    @model_validator(mode="after")
    def positive_effective_depth(self) -> Self:
        if self.thickness_mm <= self.cover_mm + 1.5 * self.bar_diameter_mm:
            raise ValueError("Thickness must accommodate cover and two crossing bottom bar layers")
        return self


class SquareFootingInput(DraftCheckInput):
    """Concentric, uniform isolated pad; moment/uplift/groundwater routes are not approximated."""

    operation: Literal["SQUARE_FOOTING"]
    column: FootingColumn
    soil: FootingSoil
    provision: FootingProvision
    axial_only_dry_isolated_scope_confirmed: bool
    scope: Literal["SQUARE_UNIFORM_PAD_CENTERED_COLUMN_NO_MOMENT_SHEAR_UPLIFT_OR_GROUNDWATER"]

    @model_validator(mode="after")
    def pad_below_ground(self) -> Self:
        if self.soil.founding_depth_mm < self.provision.thickness_mm:
            raise ValueError(
                "Founding depth must include the entire pad; elevated pads unsupported"
            )
        return self


class FootingBarTrial(FrozenModel):
    """Every tried integer layout and its actual checks, not a tuning tolerance."""

    bars_each_direction: Annotated[int, Field(ge=2, le=2_000)]
    provided_area_each_direction_mm2: Annotated[float, Field(gt=0)]
    centre_spacing_mm: Annotated[float, Field(gt=0)]
    neutral_axis_mm: Annotated[float, Field(gt=0)]
    checks: tuple[CheckResult, ...]
    accepted_for_subchecks: bool

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if not self.checks or self.accepted_for_subchecks != all(c.ok for c in self.checks):
            raise ValueError("Trial acceptance must match every actual check")
        return self


class FootingLayout(FrozenModel):
    """Unverified bottom-steel candidate only, never a complete foundation or BBS."""

    square_width_mm: Annotated[float, Field(gt=0)]
    thickness_mm: Annotated[float, Field(gt=0)]
    bars_each_direction: Annotated[int, Field(ge=2, le=2_000)]
    diameter_mm: Annotated[float, Field(gt=0)]
    centre_spacing_mm: Annotated[float, Field(gt=0)]
    bottom_cover_mm: Annotated[float, Field(gt=0)]


class FootingResult(FrozenModel):
    """Checked sub-scope only, with any unsuccessful sizing history retained."""

    kind: Literal["DRAFT_SQUARE_FOOTING_CHECKS"]
    analysis_revision: Literal["square-pad-integrated-concrete-draft-v1"]
    engine_version: str
    building_design_available: Literal[False]
    complete_member_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    inputs: SquareFootingInput
    layout: FootingLayout | None
    bar_trials: tuple[FootingBarTrial, ...]
    quantities: tuple[TraceQuantity, ...]
    checks: tuple[CheckResult, ...]
    code_usage: CodeUsageSnapshot
    status: Literal["DRAFT_FOOTING_SUBCHECKS_PASS", "REVISE_SECTION"]
    summary: NonEmptyText
    warnings: tuple[str, ...]
    limitations: tuple[str, ...]
    unperformed_checks: tuple[str, ...]

    @model_validator(mode="after")
    def honest(self) -> Self:
        if not self.checks or not self.quantities or not self.limitations:
            raise ValueError("A footing result needs checks, trace and explicit scope limits")
        passed = all(c.ok for c in self.checks) and not self.unperformed_checks
        if (self.status == "DRAFT_FOOTING_SUBCHECKS_PASS") != passed:
            raise ValueError("Status must agree with all checks and unperformed calculations")
        if (self.layout is not None) != passed:
            raise ValueError("Only a passing subcheck set may publish a bottom-steel candidate")
        if self.code_usage.warning and self.code_usage.warning not in self.warnings:
            raise ValueError("Missing actual-use unverified warning")
        if len({c.name for c in self.checks}) != len(self.checks):
            raise ValueError("Duplicate footing check names")
        if len({q.name for q in self.quantities}) != len(self.quantities):
            raise ValueError("Duplicate footing quantity names")
        if self.bar_trials:
            if any(t.accepted_for_subchecks for t in self.bar_trials[:-1]):
                raise ValueError("Search must stop at its first successful candidate")
            if not set(c.model_dump_json() for c in self.bar_trials[-1].checks) <= set(
                c.model_dump_json() for c in self.checks
            ):
                raise ValueError("Last trial checks must appear in the main check table")
        if self.layout is not None:
            if not self.bar_trials:
                raise ValueError("A layout must identify an actually checked trial")
            trial, provision = self.bar_trials[-1], self.inputs.provision
            if (
                self.layout.bars_each_direction != trial.bars_each_direction
                or self.layout.centre_spacing_mm != trial.centre_spacing_mm
                or self.layout.diameter_mm != provision.bar_diameter_mm
                or self.layout.thickness_mm != provision.thickness_mm
                or self.layout.bottom_cover_mm != provision.cover_mm
            ):
                raise ValueError("Layout must match the last trial and unchanged physical inputs")
            widths = [q.value for q in self.quantities if q.name == "selected_square_width"]
            if widths != [self.layout.square_width_mm]:
                raise ValueError("Layout width must match the returned selected-width trace")
        if passed and (not self.bar_trials or not self.bar_trials[-1].accepted_for_subchecks):
            raise ValueError("A passing footing requires an actually checked reinforcement trial")
        return self


class FootingRun(FrozenModel):
    result: FootingResult
    result_hash: Digest

    @model_validator(mode="after")
    def intact(self) -> Self:
        if content_hash(self.result) != self.result_hash:
            raise ValueError("Footing result hash does not match its exact payload")
        return self
