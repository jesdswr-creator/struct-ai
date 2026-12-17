"""Explicit load-effect combination contracts; no loads or building are generated."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from struct_ai.checks import FrozenModel, NonEmptyText
from struct_ai.codes.registry import CodeUsageSnapshot, Digest
from struct_ai.serialization import content_hash

# Finite transport bounds only; these are not engineering or code limits.
SignedAction = Annotated[float, Field(ge=-1_000_000_000.0, le=1_000_000_000.0)]
ActionKind = Literal["DEAD", "IMPOSED", "WIND", "EARTHQUAKE"]
ActionDirection = Literal["GRAVITY", "X_POSITIVE", "X_NEGATIVE", "Y_POSITIVE", "Y_NEGATIVE"]
LateralKind = Literal["WIND", "EARTHQUAKE"]
LateralDirection = Literal["X_POSITIVE", "X_NEGATIVE", "Y_POSITIVE", "Y_NEGATIVE"]
CombinationFamily = Literal[
    "GRAVITY",
    "GRAVITY_PLUS_LATERAL",
    "LATERAL_DOMINANT",
    "REDUCED_DEAD_PLUS_LATERAL",
]


class GlobalActionVector(FrozenModel):
    """Signed right-handed global XYZ force/moment response. Units: kN and kN·m."""

    fx_kn: SignedAction
    fy_kn: SignedAction
    fz_kn: SignedAction
    mx_kn_m: SignedAction
    my_kn_m: SignedAction
    mz_kn_m: SignedAction


class LoadEffectAtLocation(FrozenModel):
    """Externally established response at a stable node/target identifier. Units: suffixes."""

    location_id: Annotated[NonEmptyText, Field(max_length=160)]
    actions: GlobalActionVector

    @model_validator(mode="after")
    def no_whitespace_identifier(self) -> Self:
        if not self.location_id.strip():
            raise ValueError("location_id must contain a non-whitespace character")
        return self


class ExplicitLoadEffectCase(FrozenModel):
    """One fully supplied linear-analysis response pattern; no automatic case is inferred."""

    case_id: Annotated[NonEmptyText, Field(max_length=120)]
    action_kind: ActionKind
    direction: ActionDirection
    effects: Annotated[tuple[LoadEffectAtLocation, ...], Field(min_length=1, max_length=20_000)]

    @model_validator(mode="after")
    def explicit_effect_domain(self) -> Self:
        """Require sorted unique locations and category-consistent direction. Units: none."""
        if not self.case_id.strip():
            raise ValueError("case_id must contain a non-whitespace character")
        locations = tuple(item.location_id for item in self.effects)
        if not locations or locations != tuple(sorted(set(locations))):
            raise ValueError("effects must contain sorted, unique, non-empty response locations")
        if self.action_kind in ("DEAD", "IMPOSED") and self.direction != "GRAVITY":
            raise ValueError("DEAD and IMPOSED cases must explicitly use direction GRAVITY")
        if self.action_kind in ("WIND", "EARTHQUAKE") and self.direction == "GRAVITY":
            raise ValueError("WIND and EARTHQUAKE cases require an explicit signed X/Y direction")
        return self


class LoadCombinationInput(FrozenModel):
    """Explicit Table 18 draft inputs; not BuildingInput or an action-generation request."""

    operation: Literal["ULS_LOAD_EFFECT_COMBINATIONS"]
    calculation_label: Annotated[NonEmptyText, Field(max_length=120)]
    source_basis: Literal["PUBLIC_TEACHING_DRAFT", "CURRENT_AMENDED_CODE"]
    acknowledge_unverified: bool
    action_basis: Literal["CHARACTERISTIC_UNFACTORED_LOAD_EFFECTS"]
    linear_superposition_confirmed: bool
    cases: Annotated[tuple[ExplicitLoadEffectCase, ...], Field(min_length=2, max_length=10)]

    @model_validator(mode="after")
    def complete_and_compatible_cases(self) -> Self:
        """No missing D/L, duplicate case identities or misaligned response points."""
        if not self.acknowledge_unverified:
            raise ValueError("Explicit acknowledge_unverified=true is required")
        if not self.linear_superposition_confirmed:
            raise ValueError(
                "Confirm linear elastic superposition before combining supplied response effects"
            )
        case_ids = tuple(case.case_id for case in self.cases)
        if case_ids != tuple(sorted(set(case_ids))):
            raise ValueError("cases must have sorted, unique case_id values")
        identity_pairs = tuple((case.action_kind, case.direction) for case in self.cases)
        if len(identity_pairs) != len(set(identity_pairs)):
            raise ValueError("Only one explicit case per action_kind/direction is supported")
        if sum(case.action_kind == "DEAD" for case in self.cases) != 1:
            raise ValueError("Exactly one complete DEAD response case is required")
        if sum(case.action_kind == "IMPOSED" for case in self.cases) != 1:
            raise ValueError("Exactly one complete IMPOSED response case is required")
        reference_locations = tuple(item.location_id for item in self.cases[0].effects)
        if any(
            tuple(item.location_id for item in case.effects) != reference_locations
            for case in self.cases[1:]
        ):
            raise ValueError("Every case must report the same ordered response locations")
        return self


class LoadCombinationInputDocument(FrozenModel):
    """Versioned, integrity-bound explicit form request; not a result or a project."""

    kind: Literal["DRAFT_LOAD_COMBINATION_INPUT"]
    schema_revision: Literal["load-combination-input-v1"]
    inputs: LoadCombinationInput
    document_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.document_hash != content_hash(self.inputs):
            raise ValueError("Load-combination input hash does not match its contents")
        return self


class CombinationTerm(FrozenModel):
    """One source case multiplied by an actually consumed catalogue coefficient."""

    case_id: NonEmptyText
    action_kind: ActionKind
    direction: ActionDirection
    factor: Annotated[float, Field(gt=0, le=10)]
    factor_record_id: NonEmptyText


class DraftLoadCombination(FrozenModel):
    """One signed resultant; independent component extrema are not computed here."""

    combination_id: NonEmptyText
    family: CombinationFamily
    lateral_case_id: NonEmptyText | None
    lateral_kind: LateralKind | None
    lateral_direction: LateralDirection | None
    terms: Annotated[tuple[CombinationTerm, ...], Field(min_length=2, max_length=3)]
    effects: Annotated[tuple[LoadEffectAtLocation, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def family_metadata(self) -> Self:
        lateral_metadata = (
            self.lateral_case_id,
            self.lateral_kind,
            self.lateral_direction,
        )
        if self.family == "GRAVITY":
            if any(item is not None for item in lateral_metadata):
                raise ValueError("Gravity-only combination cannot name a lateral case")
            if tuple(term.action_kind for term in self.terms) != ("DEAD", "IMPOSED"):
                raise ValueError("Gravity combination must contain DEAD then IMPOSED")
        elif any(item is None for item in lateral_metadata):
            raise ValueError("Lateral combination requires its source case, kind and direction")
        return self


DRAFT_LOAD_LIMITATIONS = (
    "Action effects are external; this operation generates no load cases.",
    "Only single-lateral Table 18 draft combinations are formed; no orthogonal 100/30 or "
    "response-spectrum combination is implemented.",
    "No analysis, load-pattern search, combination envelope, member/foundation check, detailing "
    "or construction document is produced.",
    "Absent action categories/directions are not inferred as zero and are not analyzed.",
    "This result is not BuildingInput, whole-building design or verified code compliance.",
)


class LoadCombinationResult(FrozenModel):
    """Draft factor arithmetic only; never a building-design or member-approval result."""

    kind: Literal["DRAFT_ULS_LOAD_EFFECT_COMBINATIONS"]
    analysis_revision: Literal["is456-table18-load-effect-combinations-draft-v1"]
    engine_version: NonEmptyText
    building_design_available: Literal[False]
    verified_code_compliance: Literal[False]
    inputs: LoadCombinationInput
    combinations: Annotated[tuple[DraftLoadCombination, ...], Field(min_length=1)]
    code_usage: CodeUsageSnapshot
    status: Literal["DRAFT_COMBINATIONS_ONLY"]
    warnings: tuple[NonEmptyText, ...]
    limitations: tuple[NonEmptyText, ...]

    @model_validator(mode="after")
    def reproduced_and_disclosed(self) -> Self:
        """Recompute every term/effect from input and actual-use records on JSON reload."""
        if self.inputs.source_basis != "PUBLIC_TEACHING_DRAFT":
            raise ValueError("Current-amended-code load combinations are not supported")
        from struct_ai.design.load_combinations import (
            build_combinations_from_snapshot,
            load_combination_limitations,
            load_combination_warnings,
        )

        expected = build_combinations_from_snapshot(self.inputs, self.code_usage)
        if self.combinations != expected:
            raise ValueError("Load combinations must match the supplied cases and source factors")
        if self.warnings != load_combination_warnings(self.inputs, self.code_usage):
            raise ValueError("Load-combination warnings must match the supplied scope and sources")
        if self.limitations != load_combination_limitations():
            raise ValueError("Required load-combination limitations cannot be removed")
        if any(record.data.verified for record in self.code_usage.constants):
            raise ValueError("This draft-basis result cannot claim verified coefficient records")
        return self


class LoadCombinationRun(FrozenModel):
    """Hash-bound arithmetic result; hash detects change but is not a signature."""

    result: LoadCombinationResult
    result_hash: Digest

    @model_validator(mode="after")
    def hash_matches(self) -> Self:
        if self.result_hash != content_hash(self.result):
            raise ValueError("Load-combination result hash does not match its contents")
        return self
