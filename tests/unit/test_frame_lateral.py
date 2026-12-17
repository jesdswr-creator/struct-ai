"""Prescribed lateral-force arithmetic and elastic response, not code seismic design."""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.frame_3d_reference import independent_grid
from tests.frame_fixture import frame_input


@pytest.fixture
def lateral_request():
    return {
        "grid": frame_input(storeys=3, joint_fz_kn=-10),
        "direction": "X",
        "signed_total_force_kn": 140.0,
        "eccentricity_m": 0.0,
        "height_exponent": 2.0,
        "storey_weights_kn": [100.0, 100.0, 100.0],
    }


def _fields(values):
    return {key: str(value) for key, value in values.items() if key != "scope_confirmed"}


def test_three_storey_hand_distribution_resultant_and_translation(lateral_request):
    run = service.run_prescribed_lateral(lateral_request)
    result = run.result
    assert not result.building_design_available
    assert not result.verified_code_compliance and not result.seismic_code_analysis_available
    assert [floor.lateral_force_kn for floor in result.storey_forces] == pytest.approx([10, 40, 90])
    for floor, each in zip(result.storey_forces, (2.5, 10, 22.5), strict=True):
        assert floor.moment_about_grid_center_kn_m == 0
        assert all(joint.force_kn == (each, 0.0, 0.0) for joint in floor.joints)
    assert result.case.result.applied_resultant == pytest.approx((140, 0, -120, -300, 1320, -350))
    assert all(abs(check.residual) <= check.tolerance for check in result.case.result.equilibrium)
    nodes = {node.tag: node for node in result.case.result.nodes}
    assert len(result.storey_translations) == 12
    for drift in result.storey_translations:
        lower, upper = nodes[drift.lower_node], nodes[drift.upper_node]
        assert drift.dx_m == upper.displacement[0] - lower.displacement[0]
        assert drift.dy_m == upper.displacement[1] - lower.displacement[1]
        assert drift.dx_over_height == drift.dx_m / 3
        assert drift.dy_over_height == drift.dy_m / 3
    report = service.grid_frame_report(run)
    assert "NOT SEISMIC CODE ANALYSIS" in report
    assert "NOT CODE DRIFT CHECKS" in report
    assert "No hazard, mass, spectrum" in report
    assert service.validate_grid_frame_run(run) == run


def test_weights_exponent_and_reverse_sign_are_explicit(lateral_request):
    lateral_request["height_exponent"] = 0
    lateral_request["storey_weights_kn"] = [100, 0, 100]
    positive = service.run_prescribed_lateral(lateral_request).result
    assert [floor.lateral_force_kn for floor in positive.storey_forces] == [70, 0, 70]
    lateral_request["grid"]["joint_fz_kn"] = 0
    positive = service.run_prescribed_lateral(lateral_request).result
    lateral_request["signed_total_force_kn"] = -140
    negative = service.run_prescribed_lateral(lateral_request).result
    assert [f.lateral_force_kn for f in negative.storey_forces] == [-70, 0, -70]
    for p, n in zip(positive.case.result.nodes, negative.case.result.nodes, strict=True):
        assert n.displacement == pytest.approx([-value for value in p.displacement], abs=1e-11)
    for p, n in zip(positive.storey_translations, negative.storey_translations, strict=True):
        assert n.dx_over_height == pytest.approx(-p.dx_over_height, abs=1e-12)
        assert n.dy_over_height == pytest.approx(-p.dy_over_height, abs=1e-12)
    lateral_request["signed_total_force_kn"] = 0
    zero = service.run_prescribed_lateral(lateral_request).result
    assert all(floor.lateral_force_kn == 0 for floor in zero.storey_forces)
    assert all(all(value == 0 for value in node.displacement) for node in zero.case.result.nodes)


@pytest.mark.parametrize("direction,sign", [("X", -1), ("Y", 1)])
def test_manual_offset_recovers_each_floor_resultant_and_moment(lateral_request, direction, sign):
    lateral_request["direction"] = direction
    lateral_request["eccentricity_m"] = 0.5
    result = service.run_prescribed_lateral(lateral_request).result
    for floor in result.storey_forces:
        component = 0 if direction == "X" else 1
        center = 2.5 if direction == "X" else 2.0
        coordinate = 1 if direction == "X" else 0
        assert sum(j.force_kn[component] for j in floor.joints) == pytest.approx(
            floor.lateral_force_kn
        )
        moment = sign * sum(
            (joint.position_xy_m[coordinate] - center) * joint.force_kn[component]
            for joint in floor.joints
        )
        assert moment == pytest.approx(sign * floor.lateral_force_kn * 0.5, abs=1e-10)
        assert floor.moment_about_grid_center_kn_m == pytest.approx(moment, abs=1e-10)
    assert max(abs(member.local_end_actions[3]) for member in result.case.result.members) > 1e-6
    lateral_request["eccentricity_m"] = 0
    centered = service.run_prescribed_lateral(lateral_request).result
    assert result.case.result.applied_resultant[5] - centered.case.result.applied_resultant[5] == (
        pytest.approx(sign * 70, abs=1e-8)
    )


@pytest.mark.parametrize("direction,sign", [("X", 1), ("X", -1), ("Y", 1), ("Y", -1)])
def test_response_matches_independent_3d_matrix_for_unequal_storey_loads(direction, sign):
    inputs = {
        "grid": frame_input(
            x_bays=1,
            y_bays=2,
            storeys=2,
            bay_x_m=3.8,
            bay_y_m=4.7,
            x_beam_down_kn_m=7,
            y_beam_down_kn_m=-3,
            joint_fx_kn=2,
            joint_fy_kn=-3,
            joint_fz_kn=-8,
        ),
        "direction": direction,
        "signed_total_force_kn": sign * 121,
        "eccentricity_m": 0.45,
        "height_exponent": 1.5,
        "storey_weights_kn": [130, 95],
    }
    result = service.run_prescribed_lateral(inputs).result
    actual = result.case.result
    assert max(abs(member.local_end_actions[3]) for member in actual.members) > 1e-6
    expected_fraction = 130 / (130 + 95 * 2**1.5)
    assert result.storey_forces[0].fraction == pytest.approx(expected_fraction)
    coordinates, displacement, reactions, actions = independent_grid(actual.inputs.model_dump())
    lookup = {position: index for index, position in enumerate(coordinates)}
    position_by_tag = {node.tag: node.position_m for node in actual.nodes}
    for node in actual.nodes:
        index = lookup[node.position_m]
        assert node.displacement == pytest.approx(
            displacement[6 * index : 6 * index + 6], rel=1e-8, abs=1e-11
        )
    for support in actual.supports:
        index = lookup[support.position_m]
        assert support.reaction == pytest.approx(
            reactions[6 * index : 6 * index + 6], rel=1e-8, abs=2e-7
        )
    for member in actual.members:
        key = member.kind, position_by_tag[member.node_i], position_by_tag[member.node_j]
        assert member.local_end_actions == pytest.approx(actions[key], rel=1e-8, abs=2e-7)


def test_manual_form_requires_every_field_and_clears_scope_on_reopen(lateral_request):
    grid = _fields(lateral_request["grid"])
    form = {
        "direction": "X",
        "signed_total_force_kn": "140",
        "eccentricity_m": "0",
        "height_exponent": "2",
        "storey_weights_kn": "100, 100, 100",
    }
    checked = service.validate_prescribed_lateral_input(lateral_request)
    assert service.parse_prescribed_lateral_fields(grid, form, True) == checked
    assert service.grid_frame_fields_for_open(checked) == (
        service.grid_frame_fields_from_input(checked.grid),
        None,
    )
    restored = service.grid_frame_lateral_fields_for_open(checked)
    assert restored == {
        "direction": "X",
        "signed_total_force_kn": "140.0",
        "eccentricity_m": "0.0",
        "height_exponent": "2.0",
        "storey_weights_kn": "100.0, 100.0, 100.0",
    }
    assert service.grid_frame_lateral_fields_for_open(checked.grid) is None
    for invalid in (
        form | {"direction": ""},
        form | {"storey_weights_kn": "100,,100"},
        form | {"storey_weights_kn": "100,100"},
        form | {"height_exponent": "NaN"},
        form | {"other": "0"},
    ):
        with pytest.raises(InputOutOfRange):
            service.parse_prescribed_lateral_fields(grid, invalid, True)
    with pytest.raises(InputOutOfRange):
        service.parse_prescribed_lateral_fields(grid, form, False)


@pytest.mark.parametrize(
    "change",
    [
        {"direction": "Z"},
        {"direction": "x"},
        {"signed_total_force_kn": True},
        {"signed_total_force_kn": "140"},
        {"signed_total_force_kn": math.inf},
        {"signed_total_force_kn": 100_001},
        {"eccentricity_m": "0"},
        {"eccentricity_m": math.inf},
        {"eccentricity_m": 3},
        {"height_exponent": -0.01},
        {"height_exponent": 4.01},
        {"height_exponent": math.nan},
        {"storey_weights_kn": [0, 0, 0]},
        {"storey_weights_kn": [1, -1, 1]},
        {"storey_weights_kn": [1, 1]},
        {"storey_weights_kn": [1, 1, 1, 1, 1]},
        {"storey_weights_kn": [1, True, 1]},
        {"storey_weights_kn": [1, math.inf, 1]},
        {"extra": "not permitted"},
    ],
)
def test_invalid_or_incomplete_lateral_inputs_refuse(lateral_request, change):
    with pytest.raises(InputOutOfRange):
        service.validate_prescribed_lateral_input(lateral_request | change)


def test_per_joint_bound_applies_after_adding_the_lateral_pattern(lateral_request):
    lateral_request["grid"]["joint_fx_kn"] = 10_000
    with pytest.raises(InputOutOfRange):
        service.validate_prescribed_lateral_input(lateral_request)


@pytest.mark.parametrize(
    "change",
    [
        "weight",
        "force",
        "drift",
        "case_input",
        "node",
        "reaction",
        "resultant",
        "end",
        "inflated_tolerance",
        "forged_balance",
        "balance_units",
    ],
)
def test_rehashed_corruption_is_refused(lateral_request, change):
    lateral_request["eccentricity_m"] = 0.5
    payload = service.run_prescribed_lateral(lateral_request).model_dump(mode="json")
    outer = payload["result"]
    case = outer["case"]["result"]
    if change == "weight":
        outer["inputs"]["storey_weights_kn"][0] += 1
    elif change == "force":
        outer["storey_forces"][0]["lateral_force_kn"] += 1
    elif change == "drift":
        outer["storey_translations"][0]["dx_m"] += 0.1
    elif change == "case_input":
        case["inputs"]["joint_extra_by_node_kn"][0][0] += 1
    elif change == "node":
        case["nodes"][0]["position_m"][0] += 1
    elif change == "reaction":
        case["supports"][0]["reaction"][0] += 10
    elif change == "resultant":
        case["applied_resultant"][0] += 10
    elif change == "end":
        case["members"][0]["local_end_actions"][0] += 10
    elif change == "inflated_tolerance":
        case["equilibrium"][0]["tolerance"] = 10.0
    elif change == "forged_balance":
        case["supports"][0]["reaction"][0] += 1
        case["equilibrium"][0]["residual"] += 1
        case["equilibrium"][0]["tolerance"] = 10.0
    else:
        case["equilibrium"][3]["units"] = "kN"
    outer["case"]["result_hash"] = content_hash(case)
    payload["result_hash"] = content_hash(outer)
    with pytest.raises(InputOutOfRange, match="altered"):
        service.validate_grid_frame_run(payload)


def test_unbalanced_solution_is_not_published(lateral_request, monkeypatch):
    from struct_ai.arms import grid_frame
    from struct_ai.arms.frame_models import GridFrameRun
    from struct_ai.exceptions import SolverFailure

    original = grid_frame.solve_grid_frame

    def unbalanced(inputs, progress):
        run = original(inputs, progress)
        payload = run.model_dump(mode="json")
        payload["result"]["supports"][0]["reaction"][0] += 1
        payload["result_hash"] = content_hash(payload["result"])
        return GridFrameRun.model_validate_json(json.dumps(payload))

    monkeypatch.setattr(grid_frame, "solve_grid_frame", unbalanced)
    with pytest.raises(SolverFailure, match="Global support equilibrium"):
        service.run_prescribed_lateral(lateral_request)


def test_save_and_reopen_parent_inputs_only(lateral_request, tmp_path):
    original = copy.deepcopy(lateral_request)
    run = service.run_prescribed_lateral(lateral_request)
    assert lateral_request == original
    path, text = tmp_path / "lateral.frame.json", tmp_path / "lateral.txt"
    service.save_grid_frame_result(path, run)
    service.save_grid_frame_report(text, run)
    assert service.open_grid_frame_inputs(path) == run.result.inputs
    assert service.validate_grid_frame_run(json.loads(path.read_text(encoding="utf-8"))) == run
    assert text.read_text(encoding="utf-8") == service.grid_frame_report(run)
    with pytest.raises((InputOutOfRange, FileExistsError, OSError)):
        service.save_grid_frame_result(path, run)
    inner = tmp_path / "not-a-lateral-parent.frame.json"
    service.save_grid_frame_result(inner, run.result.case)
    with pytest.raises(InputOutOfRange, match="complete lateral-pattern"):
        service.open_grid_frame_inputs(inner)
    old = Path(__file__).resolve().parents[1] / "fixtures/frame-v2/synthetic-one-storey.frame.json"
    assert service.open_grid_frame_inputs(old).scope_confirmed
