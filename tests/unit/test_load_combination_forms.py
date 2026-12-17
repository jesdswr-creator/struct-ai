import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.services import engine_service
from struct_ai.services.engine_service import combine_load_effects, make_load_combination_input


def _vector(offset=0):
    return {
        "fx_kn": str(1.0 + offset),
        "fy_kn": str(2.0 + offset),
        "fz_kn": str(-3.0 - offset),
        "mx_kn_m": str(4.0 + offset),
        "my_kn_m": str(-5.0 - offset),
        "mz_kn_m": str(6.0 + offset),
    }


def _request(**overrides):
    args = {
        "calculation_label": "native M5 form test",
        "location_id": "beam-12-midspan",
        "dead": _vector(),
        "imposed": _vector(10.0),
        "lateral_cases": (),
        "acknowledge_unverified": True,
        "linear_superposition_confirmed": True,
    }
    args.update(overrides)
    return make_load_combination_input(**args)


def test_native_form_builds_one_explicit_target_and_runs_same_engine_service():
    request = _request()
    assert request.action_basis == "CHARACTERISTIC_UNFACTORED_LOAD_EFFECTS"
    assert [case.case_id for case in request.cases] == ["DEAD", "IMPOSED"]
    assert all(len(case.effects) == 1 for case in request.cases)
    run = combine_load_effects(request)
    assert len(run.result.combinations) == 1
    assert run.result.combinations[0].effects[0].location_id == "beam-12-midspan"


def test_native_form_parses_explicit_wind_and_earthquake_patterns():
    lateral = (
        {
            "case_id": "wind-y-negative",
            "action_kind": "WIND",
            "direction": "Y_NEGATIVE",
            **_vector(20.0),
        },
        {
            "case_id": "eq-x-positive",
            "action_kind": "EARTHQUAKE",
            "direction": "X_POSITIVE",
            **_vector(30.0),
        },
    )
    run = combine_load_effects(_request(lateral_cases=lateral))
    assert len(run.result.combinations) == 7
    assert {case.case_id for case in run.result.inputs.cases} == {
        "DEAD",
        "IMPOSED",
        "wind-y-negative",
        "eq-x-positive",
    }


def test_native_form_rejects_blank_values_and_unchecked_confirmations():
    dead = _vector()
    dead["fx_kn"] = ""
    with pytest.raises(InputOutOfRange, match="Enter an explicit finite value"):
        _request(dead=dead)
    with pytest.raises(InputOutOfRange, match="Invalid load-combination input"):
        _request(acknowledge_unverified=False)
    with pytest.raises(InputOutOfRange, match="Invalid load-combination input"):
        _request(linear_superposition_confirmed=False)


def test_native_form_restore_rejects_multilocation_service_inputs():
    request = _request()
    payload = request.model_dump(mode="python")
    payload["cases"] = [{**case, "effects": list(case["effects"])} for case in payload["cases"]]
    for case in payload["cases"]:
        second = dict(case["effects"][0])
        second["location_id"] = "node-2"
        case["effects"].append(second)
        case["effects"].sort(key=lambda effect: effect["location_id"])
    multi = engine_service.validate_load_combination_input(payload)
    with pytest.raises(InputOutOfRange, match="exactly one common response location"):
        engine_service.load_combination_form_values(multi)


def test_native_form_rejects_nonfinite_and_duplicate_lateral_cases():
    dead = _vector()
    dead["fx_kn"] = "nan"
    with pytest.raises(InputOutOfRange):
        _request(dead=dead)
    lateral = (
        {
            "case_id": "wind-a",
            "action_kind": "WIND",
            "direction": "X_POSITIVE",
            **_vector(10.0),
        },
        {
            "case_id": "wind-b",
            "action_kind": "WIND",
            "direction": "X_POSITIVE",
            **_vector(20.0),
        },
    )
    with pytest.raises(InputOutOfRange, match="Invalid load-combination input"):
        _request(lateral_cases=lateral)
