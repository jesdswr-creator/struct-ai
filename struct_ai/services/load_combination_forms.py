"""Parse the native one-location load-effect form; no engineering defaults. Units: labels."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from struct_ai.design.load_combination_models import LoadCombinationInput
from struct_ai.exceptions import InputOutOfRange
from struct_ai.services import engine_service

ACTION_FIELDS = (
    ("fx_kn", "Global Fx (kN)"),
    ("fy_kn", "Global Fy (kN)"),
    ("fz_kn", "Global Fz (kN)"),
    ("mx_kn_m", "Global Mx (kN·m)"),
    ("my_kn_m", "Global My (kN·m)"),
    ("mz_kn_m", "Global Mz (kN·m)"),
)
_ACTION_KEYS = {key for key, _label in ACTION_FIELDS}


def _vector(values: Mapping[str, str], label: str) -> dict[str, float]:
    """Parse all six visible signed components; blank is never interpreted as zero."""
    if set(values) != _ACTION_KEYS:
        raise InputOutOfRange(
            f"{label} must contain exactly the six named force/moment fields.",
            clause="M5 LOAD-EFFECT FORM (software contract)",
            value=sorted(values),
            limit=sorted(_ACTION_KEYS),
        )
    parsed: dict[str, float] = {}
    for key, description in ACTION_FIELDS:
        text = values[key]
        try:
            if not isinstance(text, str) or not text.strip() or len(text) > 80:
                raise ValueError("blank or longer than 80 characters")
            parsed[key] = float(text.strip())
        except (ValueError, OverflowError) as error:
            raise InputOutOfRange(
                f"Enter an explicit finite value for {label}: {description}.",
                clause="M5 LOAD-EFFECT FORM (software contract)",
                value=text,
                limit="a finite signed number within the model's software bounds",
            ) from error
    return parsed


def make_load_combination_input(
    *,
    calculation_label: str,
    location_id: str,
    dead: Mapping[str, str],
    imposed: Mapping[str, str],
    lateral_cases: tuple[Mapping[str, str], ...],
    acknowledge_unverified: bool,
    linear_superposition_confirmed: bool,
) -> Any:
    """Build and service-validate the native form's one-location explicit request."""
    cases: list[dict[str, Any]] = []
    for case_id, action_kind, values in (
        ("DEAD", "DEAD", dead),
        ("IMPOSED", "IMPOSED", imposed),
    ):
        cases.append(
            {
                "case_id": case_id,
                "action_kind": action_kind,
                "direction": "GRAVITY",
                "effects": [{"location_id": location_id, "actions": _vector(values, action_kind)}],
            }
        )
    for row in lateral_cases:
        expected = _ACTION_KEYS | {"case_id", "action_kind", "direction"}
        if set(row) != expected:
            raise InputOutOfRange(
                "Lateral form row is incomplete or has unsupported fields.",
                clause="M5 LOAD-EFFECT FORM (software contract)",
                value=sorted(row),
                limit=sorted(expected),
            )
        case_id, action_kind, direction = row["case_id"], row["action_kind"], row["direction"]
        cases.append(
            {
                "case_id": case_id,
                "action_kind": action_kind,
                "direction": direction,
                "effects": [
                    {
                        "location_id": location_id,
                        "actions": _vector({key: row[key] for key in _ACTION_KEYS}, str(case_id)),
                    }
                ],
            }
        )
    cases.sort(key=lambda case: case["case_id"] if isinstance(case["case_id"], str) else "")
    return engine_service.validate_load_combination_input(
        {
            "operation": "ULS_LOAD_EFFECT_COMBINATIONS",
            "calculation_label": calculation_label,
            "source_basis": "PUBLIC_TEACHING_DRAFT",
            "acknowledge_unverified": acknowledge_unverified,
            "action_basis": "CHARACTERISTIC_UNFACTORED_LOAD_EFFECTS",
            "linear_superposition_confirmed": linear_superposition_confirmed,
            "cases": cases,
        }
    )


def load_combination_form_values(value: LoadCombinationInput | Mapping[str, Any]) -> dict[str, Any]:
    """Expose editable text for one public-draft point; acknowledgements are reset by the UI."""
    request = engine_service.validate_load_combination_input(value)
    if request.source_basis != "PUBLIC_TEACHING_DRAFT":
        raise InputOutOfRange(
            "The desktop form accepts only the public-source draft basis.",
            clause="M5 DESKTOP FORM SCOPE (software contract)",
            value=request.source_basis,
            limit="PUBLIC_TEACHING_DRAFT; current-amended-code routes refuse",
        )
    location_ids = tuple(effect.location_id for effect in request.cases[0].effects)
    if len(location_ids) != 1 or any(
        tuple(effect.location_id for effect in case.effects) != location_ids
        for case in request.cases[1:]
    ):
        raise InputOutOfRange(
            "The native form can restore exactly one common response location.",
            clause="M5 DESKTOP FORM TARGET SCOPE (software contract)",
            value=location_ids,
            limit="one named global response location across all cases",
        )

    def vector_text(case_id: str) -> dict[str, str]:
        case = next(case for case in request.cases if case.case_id == case_id)
        vector = case.effects[0].actions
        return {key: format(getattr(vector, key), ".17g") for key, _caption in ACTION_FIELDS}

    dead = next(case for case in request.cases if case.action_kind == "DEAD")
    imposed = next(case for case in request.cases if case.action_kind == "IMPOSED")
    lateral_cases = tuple(
        {
            "case_id": case.case_id,
            "action_kind": case.action_kind,
            "direction": case.direction,
            **vector_text(case.case_id),
        }
        for case in request.cases
        if case.action_kind in ("WIND", "EARTHQUAKE")
    )
    return {
        "calculation_label": request.calculation_label,
        "location_id": location_ids[0],
        "dead": vector_text(dead.case_id),
        "imposed": vector_text(imposed.case_id),
        "lateral_cases": lateral_cases,
    }
