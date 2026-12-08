"""Independent mechanics and refusal checks for the experimental two-case comparison."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from struct_ai.arms.frame_models import FrameMember
from struct_ai.arms.frame_pair import calculate_pair_envelopes
from struct_ai.arms.frame_stations import calculate_member_stations
from struct_ai.exceptions import InputOutOfRange, SolverFailure
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.frame_3d_reference import independent_grid
from tests.frame_fixture import frame_input, frame_pair_input

LOAD_KEYS = (
    "x_beam_down_kn_m",
    "y_beam_down_kn_m",
    "joint_fx_kn",
    "joint_fy_kn",
    "joint_fz_kn",
)


def as_fields(values):
    return {key: str(value) for key, value in values.items() if key != "scope_confirmed"}


@pytest.mark.parametrize("field", LOAD_KEYS)
def test_both_cases_require_all_explicit_loads(field):
    inputs = frame_pair_input()
    del inputs["case_b"][field]
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_pair_input(inputs)
    with pytest.raises(InputOutOfRange):
        service.parse_grid_frame_pair_fields(
            as_fields(inputs["case_a"]), as_fields(inputs["case_b"]), True
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("joint_fx_kn", True),
        ("joint_fx_kn", "1"),
        ("joint_fx_kn", float("inf")),
        ("joint_fy_kn", float("nan")),
        ("joint_fz_kn", -10001),
        ("x_beam_down_kn_m", 1001),
        ("y_beam_down_kn_m", -1001),
    ],
)
def test_invalid_case_b_values_refuse(field, value):
    inputs = frame_pair_input(**{field: value})
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_pair_input(inputs)


def test_form_scope_zero_and_extra_fields_are_not_inferred():
    inputs = frame_pair_input(joint_fx_kn=-7)
    first, second = as_fields(inputs["case_a"]), as_fields(inputs["case_b"])
    checked = service.parse_grid_frame_pair_fields(first, second, True)
    assert checked == service.validate_grid_frame_pair_input(inputs)
    for invalid_second in (
        second | {"joint_fx_kn": ""},
        second | {"joint_fx_kn": "NaN"},
        second | {"extra": "0"},
    ):
        with pytest.raises(InputOutOfRange):
            service.parse_grid_frame_pair_fields(first, invalid_second, True)
    with pytest.raises(InputOutOfRange):
        service.parse_grid_frame_pair_fields(first, second, False)
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_pair_input(inputs | {"case_c": second})


def test_case_b_replaces_only_loads_and_never_mutates_case_a():
    request = frame_pair_input(joint_fx_kn=-25, joint_fz_kn=40)
    original = copy.deepcopy(request)
    checked = service.validate_grid_frame_pair_input(request)
    expected = original["case_a"] | original["case_b"]
    assert checked.case_b_input() == service.validate_grid_frame_input(expected)
    assert request == original
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_pair_input(
            request | {"case_b": request["case_b"] | {"bay_x_m": 7}}
        )


def test_service_exposes_only_editable_form_text_for_reopened_inputs():
    request = frame_pair_input(joint_fx_kn=-9, joint_fz_kn=14)
    pair = service.validate_grid_frame_pair_input(request)
    fields, case_b = service.grid_frame_fields_for_open(pair)
    assert fields == service.grid_frame_fields_from_input(pair.case_a)
    assert case_b == {key: str(value) for key, value in pair.case_b.model_dump().items()}
    assert service.grid_frame_fields_for_open(request) == (fields, case_b)
    single, absent = service.grid_frame_fields_for_open(pair.case_a)
    assert single == fields and absent is None
    with pytest.raises(InputOutOfRange):
        service.grid_frame_fields_for_open({"case_a": request["case_a"], "case_b": {}})


def _hand_group(actions, downward):
    member = FrameMember(
        tag=9, kind="x_beam", node_i=1, node_j=2, length_m=6.0, local_end_actions=tuple(actions)
    )
    inputs = service.validate_grid_frame_input(frame_input(bay_x_m=6, x_beam_down_kn_m=downward))
    return calculate_member_stations(inputs, (member,))[0]


def test_hand_statics_finds_different_controlling_cases_and_interior_positions():
    # A: My=-10-20x+5x²; B: My=-20+40x-5x². Both end actions independently balanced.
    a = _hand_group((0, 0, 20, 0, 10, 0, 0, 0, 40, 0, 50, 0), 10)
    b = _hand_group((0, 0, -40, 0, 20, 0, 0, 0, -20, 0, 40, 0), -10)
    result = calculate_pair_envelopes((a,), (b,))[0]
    moment = next(item for item in result.components if item.component == "My")
    assert (moment.minimum.case, moment.minimum.x_m, moment.minimum.value) == ("A", 2, -30)
    assert (moment.maximum.case, moment.maximum.x_m, moment.maximum.value) == ("B", 4, 60)
    assert moment.units == "kN·m"
    shear = next(item for item in result.components if item.component == "Fz")
    assert (shear.minimum.case, shear.minimum.value) == ("A", -20)
    assert (shear.maximum.case, shear.maximum.value) == ("A", 40)  # Exact tie chooses A.
    # Six separate extrema are not all actions that coexist at the maximum My position.
    assert moment.maximum.x_m != moment.minimum.x_m


def test_exact_ties_choose_a_and_reversed_order_swaps_controls():
    a = _hand_group((0, 0, 20, 0, 10, 0, 0, 0, 40, 0, 50, 0), 10)
    b = _hand_group((0, 0, -40, 0, 20, 0, 0, 0, -20, 0, 40, 0), -10)
    same = calculate_pair_envelopes((a,), (a,))[0]
    assert all(x.minimum.case == x.maximum.case == "A" for x in same.components)
    forward = calculate_pair_envelopes((a,), (b,))[0].components[4]
    reverse = calculate_pair_envelopes((b,), (a,))[0].components[4]
    assert (forward.minimum.value, forward.minimum.x_m, forward.minimum.case) == (-30, 2, "A")
    assert (reverse.minimum.value, reverse.minimum.x_m, reverse.minimum.case) == (-30, 2, "B")
    assert (forward.maximum.value, forward.maximum.x_m, forward.maximum.case) == (60, 4, "B")
    assert (reverse.maximum.value, reverse.maximum.x_m, reverse.maximum.case) == (60, 4, "A")


def test_missing_mismatched_or_reordered_members_refuse():
    a = _hand_group((0, 0, 20, 0, 10, 0, 0, 0, 40, 0, 50, 0), 10)
    with pytest.raises(ValueError):
        calculate_pair_envelopes((), ())
    with pytest.raises(ValueError):
        calculate_pair_envelopes((a,), ())
    with pytest.raises(ValueError):
        calculate_pair_envelopes((a,), (a.model_copy(update={"member_tag": 10}),))
    with pytest.raises(ValueError):
        calculate_pair_envelopes(
            (a,), (a.model_copy(update={"component_extrema": a.component_extrema[:-1]}),)
        )


@pytest.mark.parametrize("case_name", ["case_a", "case_b"])
def test_both_solutions_match_independent_3d_stiffness_reference(case_name):
    request = frame_pair_input(
        x_beam_down_kn_m=-6, y_beam_down_kn_m=9, joint_fx_kn=-8, joint_fy_kn=5, joint_fz_kn=10
    )
    request["case_a"] = frame_input(
        x_bays=1,
        y_bays=2,
        storeys=1,
        x_beam_down_kn_m=12,
        y_beam_down_kn_m=-4,
        joint_fx_kn=7,
        joint_fy_kn=-11,
        joint_fz_kn=-17,
    )
    pair = service.run_grid_frame_pair(request).result
    actual = getattr(pair, case_name).result
    inputs = request["case_a"] if case_name == "case_a" else request["case_a"] | request["case_b"]
    coordinates, displacements, reactions, actions = independent_grid(inputs)
    lookup = {position: index for index, position in enumerate(coordinates)}
    node_positions = {node.tag: node.position_m for node in actual.nodes}
    for node in actual.nodes:
        index = lookup[node.position_m]
        assert node.displacement == pytest.approx(
            displacements[6 * index : 6 * index + 6], rel=1e-8, abs=1e-11
        )
    for support in actual.supports:
        index = lookup[support.position_m]
        assert support.reaction == pytest.approx(
            reactions[6 * index : 6 * index + 6], rel=1e-8, abs=2e-7
        )
    for member in actual.members:
        key = member.kind, node_positions[member.node_i], node_positions[member.node_j]
        assert member.local_end_actions == pytest.approx(actions[key], rel=1e-8, abs=2e-7)
    assert all(abs(balance.residual) <= balance.tolerance for balance in actual.equilibrium)


def test_solved_pair_extrema_derive_from_all_single_case_components():
    request = frame_pair_input(
        x_beam_down_kn_m=-8, y_beam_down_kn_m=14, joint_fx_kn=-15, joint_fz_kn=30
    )
    pair = service.run_grid_frame_pair(request)
    r = pair.result
    assert r.case_a == service.run_grid_frame(request["case_a"])
    assert r.case_b == service.run_grid_frame(request["case_a"] | request["case_b"])
    assert not r.building_design_available and not r.verified_code_compliance
    for out, a, b in zip(
        r.member_envelopes,
        r.case_a.result.member_stations,
        r.case_b.result.member_stations,
        strict=True,
    ):
        for component, x, y in zip(
            out.components, a.component_extrema, b.component_extrema, strict=True
        ):
            assert component.minimum.value == min(x.minimum, y.minimum)
            assert component.maximum.value == max(x.maximum, y.maximum)
            minimum = x if component.minimum.case == "A" else y
            maximum = x if component.maximum.case == "A" else y
            assert (component.minimum.value, component.minimum.x_m) == (
                minimum.minimum,
                minimum.minimum_x_m,
            )
            assert (component.maximum.value, component.maximum.x_m) == (
                maximum.maximum,
                maximum.maximum_x_m,
            )
    assert service.validate_grid_frame_run(pair) == pair
    report = service.grid_frame_report(pair)
    assert "NOT a simultaneous force vector" in report
    assert "NOT DESIGN ENVELOPES" in report
    assert "CASE A: COMPLETE SINGLE-CASE" in report and "CASE B: COMPLETE SINGLE-CASE" in report
    assert "NOT A BUILDING DESIGN" in report


def test_failure_of_second_case_publishes_no_pair(monkeypatch):
    from struct_ai.arms import grid_frame

    original = grid_frame.solve_grid_frame
    calls = []

    def fail_second(inputs, progress):
        calls.append(inputs)
        if len(calls) == 2:
            raise SolverFailure("second case failed", clause="test", value=1, limit=0)
        return original(inputs, progress)

    monkeypatch.setattr(grid_frame, "solve_grid_frame", fail_second)
    with pytest.raises(SolverFailure, match="second case failed"):
        service.run_grid_frame_pair(frame_pair_input(joint_fx_kn=4))
    assert len(calls) == 2


@pytest.mark.parametrize(
    "change",
    [
        "value",
        "location",
        "case",
        "member",
        "missing",
        "input",
        "case_input",
        "topology",
        "case_hash",
    ],
)
def test_forged_pair_refuses_even_if_outer_hash_is_recomputed(change):
    payload = service.run_grid_frame_pair(
        frame_pair_input(joint_fx_kn=9, x_beam_down_kn_m=-5)
    ).model_dump(mode="json")
    result = payload["result"]
    if change == "value":
        result["member_envelopes"][0]["components"][0]["minimum"]["value"] += 1
    elif change == "location":
        result["member_envelopes"][0]["components"][0]["minimum"]["x_m"] += 1
    elif change == "case":
        point = result["member_envelopes"][0]["components"][0]["minimum"]
        point["case"] = "B" if point["case"] == "A" else "A"
    elif change == "member":
        result["member_envelopes"][0]["member_tag"] += 1
    elif change == "missing":
        result["member_envelopes"].pop()
    elif change == "input":
        result["inputs"]["case_b"]["joint_fx_kn"] += 1
    elif change == "case_input":
        result["case_b"]["result"]["inputs"]["joint_fx_kn"] += 1
        result["case_b"]["result_hash"] = content_hash(result["case_b"]["result"])
    elif change == "topology":
        result["case_b"]["result"]["nodes"][0]["position_m"][0] += 1
        result["case_b"]["result_hash"] = content_hash(result["case_b"]["result"])
    else:
        result["case_b"]["result_hash"] = "0" * 64
    payload["result_hash"] = content_hash(result)
    with pytest.raises(InputOutOfRange, match="altered"):
        service.validate_grid_frame_run(payload)


def test_save_reopen_pair_preserves_inputs_only_and_new_only(tmp_path):
    pair = service.run_grid_frame_pair(frame_pair_input(joint_fx_kn=9))
    path = tmp_path / "pair.frame.json"
    report = tmp_path / "pair.txt"
    service.save_grid_frame_result(path, pair)
    service.save_grid_frame_report(report, pair)
    assert service.open_grid_frame_inputs(path) == pair.result.inputs
    assert service.validate_grid_frame_run(json.loads(path.read_text(encoding="utf-8"))) == pair
    before = path.read_bytes()
    with pytest.raises((InputOutOfRange, FileExistsError, OSError)):
        service.save_grid_frame_result(path, pair)
    assert path.read_bytes() == before
    assert report.read_text(encoding="utf-8") == service.grid_frame_report(pair)
    for name in ("frame-v1", "frame-v2"):
        old = (
            Path(__file__).resolve().parents[1]
            / "fixtures"
            / name
            / "synthetic-one-storey.frame.json"
        )
        assert service.open_grid_frame_inputs(old).scope_confirmed
