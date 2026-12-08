"""Manual-combination mechanics, refusal and integrity checks; not building validation."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from struct_ai.arms.frame_combination import _vector_check
from struct_ai.exceptions import InputOutOfRange, SolverFailure
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.frame_3d_reference import independent_grid
from tests.frame_fixture import frame_input, frame_pair_input


@pytest.fixture
def combo_request():
    return {
        "pair": frame_pair_input(
            x_beam_down_kn_m=-5, y_beam_down_kn_m=12, joint_fx_kn=-9, joint_fy_kn=4, joint_fz_kn=7
        ),
        "factor_a": 1.2,
        "factor_b": -0.5,
    }


def _fields(values):
    return {key: str(value) for key, value in values.items() if key != "scope_confirmed"}


def test_load_factor_arithmetic_and_explicit_form(combo_request):
    original = copy.deepcopy(combo_request)
    checked = service.validate_grid_frame_combination_input(combo_request)
    loads = checked.combined_input()
    assert (
        loads.x_beam_down_kn_m,
        loads.y_beam_down_kn_m,
        loads.joint_fx_kn,
        loads.joint_fy_kn,
        loads.joint_fz_kn,
    ) == pytest.approx((14.5, 18, 10.5, -2, -15.5))
    assert combo_request == original
    fields = _fields(combo_request["pair"]["case_a"])
    second = _fields(combo_request["pair"]["case_b"])
    factor_fields = {"factor_a": "1.2", "factor_b": "-0.5"}
    assert (
        service.parse_grid_frame_combination_fields(fields, second, factor_fields, True) == checked
    )
    editable, case_b = service.grid_frame_fields_for_open(checked)
    assert editable == service.grid_frame_fields_from_input(checked.pair.case_a)
    assert case_b == {key: str(value) for key, value in checked.pair.case_b.model_dump().items()}
    assert service.grid_frame_factors_for_open(checked) == factor_fields
    assert service.grid_frame_factors_for_open(checked.pair) is None
    for invalid in (
        {"factor_a": "1"},
        factor_fields | {"factor_b": ""},
        factor_fields | {"x": "1"},
    ):
        with pytest.raises(InputOutOfRange):
            service.parse_grid_frame_combination_fields(fields, second, invalid, True)
    with pytest.raises(InputOutOfRange):
        service.parse_grid_frame_combination_fields(fields, second, factor_fields, False)


@pytest.mark.parametrize("field", ["factor_a", "factor_b"])
@pytest.mark.parametrize("value", [None, True, "1", float("nan"), float("inf"), 10.01, -10.01])
def test_invalid_factors_refuse(combo_request, field, value):
    combo_request[field] = value
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_combination_input(combo_request)


def test_missing_and_extra_factors_and_combined_solver_bound_refuse(combo_request):
    for key in ("factor_a", "factor_b"):
        invalid = dict(combo_request)
        invalid.pop(key)
        with pytest.raises(InputOutOfRange):
            service.validate_grid_frame_combination_input(invalid)
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_combination_input(combo_request | {"factor_c": 0})
    combo_request["pair"]["case_a"]["joint_fx_kn"] = 10_000
    combo_request["factor_a"] = 2
    with pytest.raises(InputOutOfRange, match="combined loads"):
        service.validate_grid_frame_combination_input(combo_request)


@pytest.mark.parametrize("fa,fb", [(1, 1), (1.2, -0.5), (0, -1), (-1, 0), (0, 0)])
def test_complete_solved_combination_matches_independent_3d_reference(combo_request, fa, fb):
    combo_request["pair"]["case_a"] = frame_input(
        x_bays=1,
        y_bays=2,
        storeys=1,
        x_beam_down_kn_m=12,
        y_beam_down_kn_m=-4,
        joint_fx_kn=7,
        joint_fy_kn=-11,
        joint_fz_kn=-17,
    )
    combo_request["factor_a"], combo_request["factor_b"] = fa, fb
    output = service.run_grid_frame_combination(combo_request)
    r = output.result
    assert not r.building_design_available and not r.verified_code_compliance
    assert r.combined.result.inputs == r.inputs.combined_input()
    assert service.validate_grid_frame_run(output) == output
    assert r.combined == service.run_grid_frame(r.inputs.combined_input())
    actual = r.combined.result
    coordinates, displacement, reactions, actions = independent_grid(
        r.inputs.combined_input().model_dump()
    )
    lookup = {position: index for index, position in enumerate(coordinates)}
    node_positions = {node.tag: node.position_m for node in actual.nodes}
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
        key = member.kind, node_positions[member.node_i], node_positions[member.node_j]
        assert member.local_end_actions == pytest.approx(actions[key], rel=1e-8, abs=2e-7)
    assert all(abs(item.residual) <= item.tolerance for item in actual.equilibrium)
    assert "concurrent at that location" in service.grid_frame_report(output)
    assert "NOT a concurrent vector" in service.grid_frame_report(output)


def _cut(member, x, q):
    fx, fy, fz, mx, my, mz = member.local_end_actions[:6]
    return (-fx, -fy, -fz - q * x, -mx, -my - fz * x - q * x**2 / 2, -mz + fy * x)


def test_combination_vectors_at_common_locations_not_sums_of_extrema(combo_request):
    combo_request["factor_a"], combo_request["factor_b"] = 1, 1
    r = service.run_grid_frame_combination(combo_request).result
    a, b, c = r.pair.result.case_a.result, r.pair.result.case_b.result, r.combined.result
    nonadditive_extrema = []
    for ma, mb, _mc, sa, sb, sc in zip(
        a.members,
        b.members,
        c.members,
        a.member_stations,
        b.member_stations,
        c.member_stations,
        strict=True,
    ):
        for station in sc.stations:
            xa = _cut(ma, station.x_m, sa.local_z_load_kn_m)
            xb = _cut(mb, station.x_m, sb.local_z_load_kn_m)
            assert station.local_cut_actions == pytest.approx(
                [i + j for i, j in zip(xa, xb, strict=True)], abs=2e-7, rel=1e-7
            )
        for ea, eb, ec in zip(
            sa.component_extrema, sb.component_extrema, sc.component_extrema, strict=True
        ):
            nonadditive_extrema.append(abs(ec.maximum - ea.maximum - eb.maximum))
    # If source extrema occur at different locations, adding them overstates or invents a vector.
    assert max(nonadditive_extrema) > 1


def test_exact_case_cancellation_and_numerical_check_scale(combo_request):
    a = combo_request["pair"]["case_a"]
    combo_request["pair"]["case_b"] = {key: a[key] for key in combo_request["pair"]["case_b"]}
    combo_request["factor_a"], combo_request["factor_b"] = 1, -1
    result = service.run_grid_frame_combination(combo_request).result.combined.result
    assert result.applied_resultant == pytest.approx((0, 0, 0, 0, 0, 0), abs=1e-12)
    assert all(all(abs(value) < 1e-10 for value in node.displacement) for node in result.nodes)
    # Tolerance accounts for cancellation in the weighted source values, not only their sum.
    _vector_check("test", [1e8], [1e8], [0.01], 1, -1, 1e-11)
    with pytest.raises(ValueError, match="does not match"):
        _vector_check("test", [1e8], [1e8], [100], 1, -1, 1e-11)
    with pytest.raises(ValueError, match="lengths"):
        _vector_check("test", [1], [], [1], 1, 1, 1e-11)


def test_failure_of_independent_combined_solve_publishes_nothing(combo_request, monkeypatch):
    from struct_ai.arms import grid_frame

    original = grid_frame.solve_grid_frame
    calls = []

    def fail_third(inputs, progress):
        calls.append(inputs)
        if len(calls) == 3:
            raise SolverFailure("combination solve failed", clause="test", value=1, limit=0)
        return original(inputs, progress)

    monkeypatch.setattr(grid_frame, "solve_grid_frame", fail_third)
    with pytest.raises(SolverFailure, match="combination solve failed"):
        service.run_grid_frame_combination(combo_request)
    assert len(calls) == 3


def test_superposition_disagreement_publishes_no_combination(combo_request, monkeypatch):
    from struct_ai.arms import grid_frame
    from struct_ai.arms.frame_models import GridFrameRun

    original = grid_frame.solve_grid_frame
    calls = []

    def corrupt_third(inputs, progress):
        calls.append(inputs)
        run = original(inputs, progress)
        if len(calls) != 3:
            return run
        payload = run.model_dump(mode="json")
        payload["result"]["nodes"][-1]["displacement"][0] += 0.01
        payload["result_hash"] = content_hash(payload["result"])
        return GridFrameRun.model_validate_json(json.dumps(payload))

    monkeypatch.setattr(grid_frame, "solve_grid_frame", corrupt_third)
    with pytest.raises(SolverFailure, match="combination verification"):
        service.run_grid_frame_combination(combo_request)
    assert len(calls) == 3


@pytest.mark.parametrize("change", ["factor", "node", "reaction", "end", "station", "topology"])
def test_rehashed_combination_corruption_refused(combo_request, change):
    payload = service.run_grid_frame_combination(combo_request).model_dump(mode="json")
    result = payload["result"]
    combined = result["combined"]["result"]
    if change == "factor":
        result["inputs"]["factor_a"] += 0.1
    elif change == "node":
        combined["nodes"][-1]["displacement"][0] += 0.1
    elif change == "reaction":
        combined["supports"][0]["reaction"][0] += 1
    elif change == "end":
        combined["members"][0]["local_end_actions"][0] += 1
    elif change == "station":
        combined["member_stations"][0]["stations"][0]["local_cut_actions"][0] += 1
    else:
        combined["nodes"][0]["position_m"][0] += 1
    result["combined"]["result_hash"] = content_hash(combined)
    payload["result_hash"] = content_hash(result)
    with pytest.raises(InputOutOfRange, match="altered"):
        service.validate_grid_frame_run(payload)


def test_save_new_reopen_inputs_only_and_historical_files(combo_request, tmp_path):
    run = service.run_grid_frame_combination(combo_request)
    path, text = tmp_path / "combination.frame.json", tmp_path / "combination.txt"
    service.save_grid_frame_result(path, run)
    service.save_grid_frame_report(text, run)
    assert service.open_grid_frame_inputs(path) == run.result.inputs
    assert service.validate_grid_frame_run(json.loads(path.read_text(encoding="utf-8"))) == run
    assert text.read_text(encoding="utf-8") == service.grid_frame_report(run)
    before = path.read_bytes()
    with pytest.raises((InputOutOfRange, FileExistsError, OSError)):
        service.save_grid_frame_result(path, run)
    assert path.read_bytes() == before
    for revision in ("frame-v1", "frame-v2"):
        old = (
            Path(__file__).resolve().parents[1]
            / "fixtures"
            / revision
            / "synthetic-one-storey.frame.json"
        )
        assert service.open_grid_frame_inputs(old).scope_confirmed
