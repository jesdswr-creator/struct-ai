import json

import pytest
from pydantic import ValidationError

from struct_ai.design.load_combination_models import (
    LoadCombinationResult,
    LoadCombinationRun,
)
from struct_ai.exceptions import InputOutOfRange, MissingCodeValue, SolverFailure
from struct_ai.serialization import content_hash
from struct_ai.services.engine_service import combine_load_effects, validate_load_combination_input


def _effect(location_id: str, offset: float) -> dict:
    return {
        "location_id": location_id,
        "actions": {
            "fx_kn": 1.0 + offset,
            "fy_kn": 2.0 + offset,
            "fz_kn": -3.0 - offset,
            "mx_kn_m": 4.0 + offset,
            "my_kn_m": -5.0 - offset,
            "mz_kn_m": 6.0 + offset,
        },
    }


def _case(case_id: str, kind: str, direction: str, offset: float) -> dict:
    return {
        "case_id": case_id,
        "action_kind": kind,
        "direction": direction,
        "effects": [_effect("node-1", offset), _effect("node-2", offset + 1.0)],
    }


def _payload(**overrides) -> dict:
    payload = {
        "operation": "ULS_LOAD_EFFECT_COMBINATIONS",
        "calculation_label": "M5 synthetic hand check",
        "source_basis": "PUBLIC_TEACHING_DRAFT",
        "acknowledge_unverified": True,
        "action_basis": "CHARACTERISTIC_UNFACTORED_LOAD_EFFECTS",
        "linear_superposition_confirmed": True,
        "cases": [
            _case("dead", "DEAD", "GRAVITY", 0.0),
            _case("eq-y-negative", "EARTHQUAKE", "Y_NEGATIVE", 30.0),
            _case("imposed", "IMPOSED", "GRAVITY", 10.0),
            _case("wind-x-positive", "WIND", "X_POSITIVE", 20.0),
        ],
    }
    payload.update(overrides)
    return payload


def _find(run_or_result, combination_id: str):
    result = getattr(run_or_result, "result", run_or_result)
    return next(c for c in result.combinations if c.combination_id == combination_id)


def test_explicit_draft_factors_and_all_signed_vector_components_are_combined():
    run = combine_load_effects(_payload())
    result = run.result
    assert result.kind == "DRAFT_ULS_LOAD_EFFECT_COMBINATIONS"
    assert result.building_design_available is False
    assert result.verified_code_compliance is False
    assert result.status == "DRAFT_COMBINATIONS_ONLY"
    assert len(result.combinations) == 7  # one gravity + three for each supplied lateral case
    assert len(result.code_usage.constants) == 9
    assert result.code_usage.unverified_count == 9
    assert result.code_usage.warning == "UNVERIFIED CODE CONSTANTS USED: 9"
    assert "No WIND cases were supplied" not in result.warnings
    assert "No EARTHQUAKE cases were supplied" not in result.warnings

    gravity = _find(result, "ULS_GRAVITY_DEAD_IMPOSED")
    assert [term.factor for term in gravity.terms] == [1.5, 1.5]
    assert [term.case_id for term in gravity.terms] == ["dead", "imposed"]
    first = gravity.effects[0]
    assert first.location_id == "node-1"
    assert first.actions.model_dump() == {
        "fx_kn": 18.0,
        "fy_kn": 21.0,
        "fz_kn": -24.0,
        "mx_kn_m": 27.0,
        "my_kn_m": -30.0,
        "mz_kn_m": 33.0,
    }

    combined_wind = _find(result, "ULS_DEAD_IMPOSED_LATERAL_WIND_X_POSITIVE")
    assert [term.factor for term in combined_wind.terms] == [1.2, 1.2, 1.2]
    # Signed lateral effects are retained, not replaced by absolute values.
    assert combined_wind.effects[0].actions.fz_kn == pytest.approx(-46.8)
    reduced_eq = _find(result, "ULS_REDUCED_DEAD_LATERAL_EARTHQUAKE_Y_NEGATIVE")
    assert [term.factor for term in reduced_eq.terms] == [0.9, 1.5]
    assert reduced_eq.terms[-1].direction == "Y_NEGATIVE"
    assert reduced_eq.effects[0].actions.fz_kn == pytest.approx(-52.2)

    assert run.result_hash == content_hash(result)
    decoded = LoadCombinationRun.model_validate_json(run.model_dump_json())
    assert decoded == run


def test_gravity_only_input_does_not_infer_absent_wind_or_earthquake_as_zero():
    payload = _payload(
        cases=[_case("dead", "DEAD", "GRAVITY", 0.0), _case("imposed", "IMPOSED", "GRAVITY", 10.0)]
    )
    run = combine_load_effects(payload)
    assert len(run.result.combinations) == 1
    assert len(run.result.code_usage.constants) == 2
    assert any(
        "No WIND cases" in warning and "not assumed zero" in warning
        for warning in run.result.warnings
    )
    assert any(
        "No EARTHQUAKE cases" in warning and "not assumed zero" in warning
        for warning in run.result.warnings
    )


def test_current_amended_basis_fails_closed_on_explicit_missing_review_record():
    payload = _payload(source_basis="CURRENT_AMENDED_CODE")
    with pytest.raises(MissingCodeValue, match="incomplete") as caught:
        combine_load_effects(payload)
    assert "loads.uls.current_amendment_review" in str(caught.value)


def test_missing_source_factor_fails_without_fallback(catalogue_root):
    with pytest.raises(MissingCodeValue, match="not supplied"):
        combine_load_effects(_payload(), data_root=catalogue_root)


def test_input_requires_draft_unfactored_basis_and_linear_superposition_confirmation():
    with pytest.raises(InputOutOfRange, match="Invalid load-combination input"):
        validate_load_combination_input(_payload(acknowledge_unverified=False))
    with pytest.raises(InputOutOfRange, match="Invalid load-combination input"):
        validate_load_combination_input(_payload(linear_superposition_confirmed=False))
    with pytest.raises(InputOutOfRange, match="Invalid load-combination input"):
        validate_load_combination_input(_payload(action_basis="ALREADY_FACTORED"))


def test_input_requires_exactly_one_dead_and_one_imposed_case():
    cases = [
        _case("imposed", "IMPOSED", "GRAVITY", 10.0),
        _case("wind", "WIND", "X_POSITIVE", 20.0),
    ]
    with pytest.raises(InputOutOfRange) as caught:
        validate_load_combination_input(_payload(cases=cases))
    assert "Exactly one complete DEAD" in str(caught.value.limit)


def test_duplicate_case_identity_and_directions_are_rejected():
    cases = [
        _case("dead", "DEAD", "GRAVITY", 0.0),
        _case("imposed", "IMPOSED", "GRAVITY", 10.0),
        _case("wind-a", "WIND", "X_POSITIVE", 20.0),
        _case("wind-b", "WIND", "X_POSITIVE", 30.0),
    ]
    with pytest.raises(InputOutOfRange) as caught:
        validate_load_combination_input(_payload(cases=cases))
    assert "Only one explicit case" in str(caught.value.limit)


def test_every_case_must_cover_the_same_sorted_unique_locations():
    payload = _payload()
    payload["cases"][1]["effects"] = [_effect("node-1", 30.0)]
    with pytest.raises(InputOutOfRange) as caught:
        validate_load_combination_input(payload)
    assert "same ordered response locations" in str(caught.value.limit)

    payload = _payload()
    payload["cases"][0]["effects"].reverse()
    with pytest.raises(InputOutOfRange) as caught:
        validate_load_combination_input(payload)
    assert "sorted, unique" in str(caught.value.limit)


def test_wrong_category_direction_and_duplicate_case_ids_are_rejected():
    payload = _payload()
    payload["cases"][0]["direction"] = "X_POSITIVE"
    with pytest.raises(InputOutOfRange) as caught:
        validate_load_combination_input(payload)
    assert "DEAD and IMPOSED cases" in str(caught.value.limit)

    cases = _payload()["cases"]
    cases[1]["case_id"] = "dead"
    with pytest.raises(InputOutOfRange) as caught:
        validate_load_combination_input(_payload(cases=cases))
    assert "sorted, unique case_id" in str(caught.value.limit)


def test_nonfinite_and_out_of_transport_domain_effects_are_refused():
    payload = _payload()
    payload["cases"][0]["effects"][0]["actions"]["fx_kn"] = float("nan")
    with pytest.raises(InputOutOfRange, match="Invalid load-combination input"):
        validate_load_combination_input(payload)

    payload = _payload()
    payload["cases"][0]["effects"][0]["actions"]["fx_kn"] = 1.0e12
    with pytest.raises(InputOutOfRange, match="Invalid load-combination input"):
        validate_load_combination_input(payload)


def test_out_of_domain_combined_effects_fail_without_clamping_or_result():
    payload = _payload()
    payload["cases"][0]["effects"][0]["actions"]["fx_kn"] = 900_000_000.0
    payload["cases"][2]["effects"][0]["actions"]["fx_kn"] = 900_000_000.0
    with pytest.raises(SolverFailure, match="no result was published"):
        combine_load_effects(payload)


def test_result_contract_recomputes_combinations_and_rejects_edited_effects():
    run = combine_load_effects(_payload())
    result_payload = run.result.model_dump(mode="json")
    result_payload["combinations"][0]["effects"][0]["actions"]["fx_kn"] += 1.0
    with pytest.raises(ValidationError, match="must match the supplied cases"):
        LoadCombinationResult.model_validate_json(json.dumps(result_payload))


def test_run_hash_rejects_edited_result():
    run = combine_load_effects(_payload())
    run_payload = run.model_dump(mode="json")
    run_payload["result_hash"] = "0" * 64
    with pytest.raises(ValidationError, match="result hash"):
        LoadCombinationRun.model_validate_json(json.dumps(run_payload))


def test_result_contract_cannot_drop_mandatory_limitations():
    run = combine_load_effects(_payload())
    result_payload = run.result.model_dump(mode="json")
    result_payload["limitations"].pop()
    with pytest.raises(ValidationError, match="cannot be removed"):
        LoadCombinationResult.model_validate_json(json.dumps(result_payload))
