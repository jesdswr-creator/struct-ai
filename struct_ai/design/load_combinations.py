"""Draft IS 456:2000 Table 18 factor arithmetic on explicit linear effects only."""

from __future__ import annotations

import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError
from pydantic_core import PydanticSerializationError

from struct_ai import __version__
from struct_ai.codes.registry import CodeRegistry, CodeUsageSnapshot
from struct_ai.design.load_combination_models import (
    DRAFT_LOAD_LIMITATIONS,
    ActionKind,
    CombinationTerm,
    DraftLoadCombination,
    ExplicitLoadEffectCase,
    GlobalActionVector,
    LoadCombinationInput,
    LoadCombinationResult,
    LoadCombinationRun,
    LoadEffectAtLocation,
)
from struct_ai.exceptions import InputOutOfRange, SolverFailure
from struct_ai.resources import resource_path
from struct_ai.serialization import canonical_json, content_hash

_FACTOR_KEYS = {
    "gravity_dead": "loads.uls.gravity.dead_factor",
    "gravity_imposed": "loads.uls.gravity.imposed_factor",
    "combined_dead": "loads.uls.with_lateral.dead_factor",
    "combined_imposed": "loads.uls.with_lateral.imposed_factor",
    "combined_lateral": "loads.uls.with_lateral.lateral_factor",
    "lateral_dead": "loads.uls.lateral_dominant.dead_factor",
    "lateral": "loads.uls.lateral_dominant.lateral_factor",
    "reduced_dead": "loads.uls.stability.dead_factor",
    "reduced_lateral": "loads.uls.stability.lateral_factor",
}
_ACTION_COMPONENTS = ("fx_kn", "fy_kn", "fz_kn", "mx_kn_m", "my_kn_m", "mz_kn_m")


def required_factor_ids(inputs: LoadCombinationInput) -> tuple[str, ...]:
    """Return only coefficients that occur in this run's generated formulas."""
    names = ["gravity_dead", "gravity_imposed"]
    if any(case.action_kind in ("WIND", "EARTHQUAKE") for case in inputs.cases):
        names.extend(
            (
                "combined_dead",
                "combined_imposed",
                "combined_lateral",
                "lateral_dead",
                "lateral",
                "reduced_dead",
                "reduced_lateral",
            )
        )
    return tuple(f"is456_2000.{_FACTOR_KEYS[name]}" for name in names)


def _factor_values(inputs: LoadCombinationInput, usage: CodeUsageSnapshot) -> dict[str, float]:
    """Validate exact source provenance and expose the values carried by this run."""
    expected_ids = set(required_factor_ids(inputs))
    actual_ids = {record.identifier for record in usage.constants}
    if actual_ids != expected_ids:
        raise ValueError("Load-combination provenance must contain exactly the consumed factors")
    values: dict[str, float] = {}
    for record in usage.constants:
        if record.data.units != "1" or record.data.value is None:
            raise ValueError(f"Invalid or missing dimensionless factor: {record.identifier}")
        if record.data.verified:
            raise ValueError("Draft load-combination factors must remain explicitly unverified")
        values[record.identifier] = record.data.value
    return values


def _term(
    case: ExplicitLoadEffectCase,
    factor_key: str,
    values: Mapping[str, float],
) -> CombinationTerm:
    record_id = f"is456_2000.{_FACTOR_KEYS[factor_key]}"
    return CombinationTerm(
        case_id=case.case_id,
        action_kind=case.action_kind,
        direction=case.direction,
        factor=values[record_id],
        factor_record_id=record_id,
    )


def _combined_effects(
    inputs: LoadCombinationInput, terms: tuple[CombinationTerm, ...]
) -> tuple[LoadEffectAtLocation, ...]:
    """Use deterministic signed summation at every common global response location."""
    cases = {case.case_id: case for case in inputs.cases}
    by_case = {
        case_id: {effect.location_id: effect.actions for effect in cases[case_id].effects}
        for case_id in (term.case_id for term in terms)
    }
    location_ids = tuple(effect.location_id for effect in inputs.cases[0].effects)
    output: list[LoadEffectAtLocation] = []
    for location_id in location_ids:
        components = {
            name: math.fsum(
                getattr(by_case[term.case_id][location_id], name) * term.factor for term in terms
            )
            for name in _ACTION_COMPONENTS
        }
        output.append(
            LoadEffectAtLocation(
                location_id=location_id,
                actions=GlobalActionVector(**components),
            )
        )
    return tuple(output)


def build_combinations_from_snapshot(
    inputs: LoadCombinationInput, usage: CodeUsageSnapshot
) -> tuple[DraftLoadCombination, ...]:
    """Recreate formulas and signed response vectors from immutable input/snapshot data."""
    if inputs.source_basis != "PUBLIC_TEACHING_DRAFT":
        raise ValueError("Current-amended-code load combinations are not supported")
    values = _factor_values(inputs, usage)
    cases_by_kind = {case.action_kind: case for case in inputs.cases}
    dead, imposed = cases_by_kind["DEAD"], cases_by_kind["IMPOSED"]
    combinations: list[DraftLoadCombination] = []
    gravity_terms = (
        _term(dead, "gravity_dead", values),
        _term(imposed, "gravity_imposed", values),
    )
    combinations.append(
        DraftLoadCombination(
            combination_id="ULS_GRAVITY_DEAD_IMPOSED",
            family="GRAVITY",
            lateral_case_id=None,
            lateral_kind=None,
            lateral_direction=None,
            terms=gravity_terms,
            effects=_combined_effects(inputs, gravity_terms),
        )
    )
    lateral_cases = sorted(
        (case for case in inputs.cases if case.action_kind in ("WIND", "EARTHQUAKE")),
        key=lambda case: (case.action_kind, case.direction, case.case_id),
    )
    for lateral_case in lateral_cases:
        label = f"{lateral_case.action_kind}_{lateral_case.direction}"
        families = (
            (
                "GRAVITY_PLUS_LATERAL",
                "combined",
                "ULS_DEAD_IMPOSED_LATERAL",
                ("combined_dead", "combined_imposed", "combined_lateral"),
            ),
            (
                "LATERAL_DOMINANT",
                "lateral",
                "ULS_DEAD_LATERAL",
                ("lateral_dead", "lateral"),
            ),
            (
                "REDUCED_DEAD_PLUS_LATERAL",
                "reduced",
                "ULS_REDUCED_DEAD_LATERAL",
                ("reduced_dead", "reduced_lateral"),
            ),
        )
        for family, suffix, formula, factor_keys in families:
            if suffix == "combined":
                terms = (
                    _term(dead, factor_keys[0], values),
                    _term(imposed, factor_keys[1], values),
                    _term(lateral_case, factor_keys[2], values),
                )
            else:
                terms = (
                    _term(dead, factor_keys[0], values),
                    _term(lateral_case, factor_keys[1], values),
                )
            combinations.append(
                DraftLoadCombination(
                    combination_id=f"{formula}_{label}",
                    family=family,
                    lateral_case_id=lateral_case.case_id,
                    lateral_kind=lateral_case.action_kind,
                    lateral_direction=lateral_case.direction,
                    terms=terms,
                    effects=_combined_effects(inputs, terms),
                )
            )
    return tuple(combinations)


def load_combination_warnings(
    inputs: LoadCombinationInput, usage: CodeUsageSnapshot
) -> tuple[str, ...]:
    """Derive visible source/coverage warnings without describing omissions as zero."""
    warnings: list[str] = []
    if usage.warning is not None:
        warnings.append(usage.warning)
    present: set[ActionKind] = {case.action_kind for case in inputs.cases}
    if "WIND" not in present:
        warnings.append(
            "No WIND cases were supplied; effects were not generated and were not assumed zero."
        )
    if "EARTHQUAKE" not in present:
        warnings.append(
            "No EARTHQUAKE cases supplied; effects were not generated and are not assumed zero."
        )
    warnings.append(
        "Each supplied lateral case is combined separately; orthogonal directions are not combined."
    )
    return tuple(warnings)


def load_combination_limitations() -> tuple[str, ...]:
    """Return mandatory limitations in the stable result contract."""
    return DRAFT_LOAD_LIMITATIONS


def validate_load_combination_input(
    data: LoadCombinationInput | Mapping[str, Any],
) -> LoadCombinationInput:
    """Strictly revalidate a named object; no scalar, case or project defaults are supplied."""
    if not isinstance(data, BaseModel | Mapping):
        raise InputOutOfRange(
            "Load-combination input must be a complete named object.",
            clause="M5 LOAD-COMBINATION INPUT DOMAIN (software bounds, not code allowances)",
            value=data,
            limit="explicit DEAD/IMPOSED and requested lateral cases at common locations",
        )
    payload: Any = data
    try:
        payload = (
            data.model_dump(mode="json", warnings="error")
            if isinstance(data, BaseModel)
            else dict(data)
        )
        request = LoadCombinationInput.model_validate_json(canonical_json(payload))
    except (ValidationError, PydanticSerializationError, TypeError, ValueError) as error:
        details = (
            error.errors(include_url=False) if isinstance(error, ValidationError) else str(error)
        )
        raise InputOutOfRange(
            "Invalid load-combination input; no load or action was inferred.",
            clause="M5 LOAD-COMBINATION INPUT DOMAIN (software bounds, not code allowances)",
            value=payload,
            limit=details,
        ) from error
    return request


def combine_load_effects(
    data: LoadCombinationInput | Mapping[str, Any], *, data_root: Path | None = None
) -> LoadCombinationRun:
    """Apply draft Table 18 factors to explicit, confirmed linear effects; no building design."""
    inputs = validate_load_combination_input(data)
    registry = CodeRegistry.load(resource_path("codes") if data_root is None else data_root)
    tracker = registry.new_tracker()
    if inputs.source_basis == "CURRENT_AMENDED_CODE":
        registry.require("is456_2000.loads.uls.current_amendment_review", tracker)
    for identifier in required_factor_ids(inputs):
        registry.require(identifier, tracker, expected_units="1")
    usage = tracker.snapshot()
    try:
        result = LoadCombinationResult(
            kind="DRAFT_ULS_LOAD_EFFECT_COMBINATIONS",
            analysis_revision="is456-table18-load-effect-combinations-draft-v1",
            engine_version=__version__,
            building_design_available=False,
            verified_code_compliance=False,
            inputs=inputs,
            combinations=build_combinations_from_snapshot(inputs, usage),
            code_usage=usage,
            status="DRAFT_COMBINATIONS_ONLY",
            warnings=load_combination_warnings(inputs, usage),
            limitations=load_combination_limitations(),
        )
        return LoadCombinationRun(result=result, result_hash=content_hash(result))
    except (ArithmeticError, ValidationError, ValueError) as error:
        raise SolverFailure(
            "Load-combination arithmetic/result-contract failure; no result was published.",
            clause="M5 LOAD-COMBINATION RESULT DOMAIN (not a code allowance)",
            value=str(error),
            limit="finite, reproducible signed effects and an exact unverified-factor snapshot",
        ) from error
