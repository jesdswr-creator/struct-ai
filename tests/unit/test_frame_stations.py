"""Independent hand-statics, failure and saved-v1 compatibility for frame stations."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from struct_ai.arms.frame_models import FrameMember
from struct_ai.arms.frame_stations import calculate_member_stations
from struct_ai.exceptions import InputOutOfRange, SolverFailure
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input


def _member(actions, *, length=6.0, kind="x_beam"):
    return FrameMember(
        tag=1,
        kind=kind,
        node_i=1,
        node_j=2,
        length_m=length,
        local_end_actions=tuple(actions),
    )


def _group(member, **overrides):
    lengths = {}
    if math.isfinite(member.length_m) and 1 <= member.length_m <= 12:
        field = {
            "x_beam": "bay_x_m",
            "y_beam": "bay_y_m",
            "column": "storey_height_m",
        }[member.kind]
        lengths[field] = member.length_m
    inputs = service.validate_grid_frame_input(frame_input(**(lengths | overrides)))
    return calculate_member_stations(inputs, (member,))[0]


@pytest.mark.parametrize("downward", [10.0, -10.0])
def test_simply_supported_uniform_load_has_hand_shear_and_midspan_moment(downward):
    # Local end reactions wL/2, no end moments. Positive downward may be reversed.
    reaction = downward * 6 / 2
    member = _member((0, 0, reaction, 0, 0, 0, 0, 0, reaction, 0, 0, 0))
    group = _group(member, x_beam_down_kn_m=downward)
    assert group.local_z_load_kn_m == -downward
    assert [s.x_m for s in group.stations] == [0, 1.5, 3, 4.5, 6]
    assert group.stations[0].local_cut_actions[2] == pytest.approx(-reaction)
    assert group.stations[2].local_cut_actions[2] == pytest.approx(0)
    assert group.stations[2].local_cut_actions[4] == pytest.approx(-downward * 6**2 / 8)
    assert group.stations[-1].local_cut_actions[2] == pytest.approx(reaction)
    assert group.stations[-1].local_cut_actions[4] == pytest.approx(0)
    extrema = {item.component: item for item in group.component_extrema}
    target = extrema["My"].minimum if downward > 0 else extrema["My"].maximum
    location = extrema["My"].minimum_x_m if downward > 0 else extrema["My"].maximum_x_m
    assert target == pytest.approx(-downward * 6**2 / 8)
    assert location == pytest.approx(3)
    assert extrema["My"].units == "kN·m" and extrema["Fz"].units == "kN"


def test_asymmetric_case_finds_interior_extremum_between_quarter_stations():
    # Independently balanced i/j local end actions: w=10, L=6, Fz_i=20 and My_i=10.
    member = _member((12, -7, 20, 5, 10, 11, -12, 7, 40, -5, 50, -53))
    group = _group(member, x_beam_down_kn_m=10)
    assert [s.x_m for s in group.stations] == [0, 1.5, 2, 3, 4.5, 6]
    cut = group.stations[2].local_cut_actions
    assert cut == pytest.approx((-12, 7, 0, -5, -30, -25))
    assert group.stations[-1].local_cut_actions == pytest.approx(member.local_end_actions[6:])
    extrema = {item.component: item for item in group.component_extrema}
    assert extrema["My"].minimum == pytest.approx(-30)
    assert extrema["My"].minimum_x_m == pytest.approx(2)
    assert extrema["My"].maximum == pytest.approx(50)
    assert extrema["Mz"].minimum == pytest.approx(-53)
    assert extrema["Mz"].maximum == pytest.approx(-11)
    assert extrema["Mx"].minimum == extrema["Mx"].maximum == -5
    assert extrema["Mx"].minimum_x_m == extrema["Mx"].maximum_x_m == 0


@pytest.mark.parametrize("reaction_i", [0.0, 60.0])
def test_shear_root_at_member_end_does_not_add_an_interior_station(reaction_i):
    # w=10, L=6. End j is chosen independently to balance the distributed load.
    moment_j = -reaction_i * 6 + 10 * 6**2 / 2
    member = _member((0, 0, reaction_i, 0, 0, 0, 0, 0, 60 - reaction_i, 0, moment_j, 0))
    group = _group(member, x_beam_down_kn_m=10)
    assert [station.x_m for station in group.stations] == [0, 1.5, 3, 4.5, 6]
    item = next(extremum for extremum in group.component_extrema if extremum.component == "My")
    assert (item.minimum, item.maximum) == pytest.approx((min(0, moment_j), max(0, moment_j)))


def test_y_beam_uses_y_uniform_load_and_pure_torsion_and_moments_stay_constant():
    # Positive downward y-beam load w=4 over L=6; applied x-beam load must not affect it.
    member = _member((0, 0, 12, 7, -3, 5, 0, 0, 12, -7, 3, -5), kind="y_beam")
    group = _group(member, x_beam_down_kn_m=999, y_beam_down_kn_m=4)
    assert group.local_z_load_kn_m == -4
    assert group.stations[2].local_cut_actions == pytest.approx((0, 0, 0, -7, -15, -5))
    assert group.stations[-1].local_cut_actions == pytest.approx(member.local_end_actions[6:])
    assert all(station.local_cut_actions[3] == -7 for station in group.stations)
    assert all(station.local_cut_actions[5] == -5 for station in group.stations)


def test_sign_reversal_negates_every_station_and_swaps_component_extrema():
    actions = (12, -7, 20, 5, 10, 11, -12, 7, 40, -5, 50, -53)
    positive = _group(_member(actions), x_beam_down_kn_m=10)
    negative = _group(_member([-value for value in actions]), x_beam_down_kn_m=-10)
    for a, b in zip(positive.stations, negative.stations, strict=True):
        assert a.x_m == b.x_m
        assert b.local_cut_actions == pytest.approx(tuple(-x for x in a.local_cut_actions))
    for a, b in zip(positive.component_extrema, negative.component_extrema, strict=True):
        assert b.minimum == pytest.approx(-a.maximum)
        assert b.maximum == pytest.approx(-a.minimum)
        assert b.minimum_x_m == a.maximum_x_m
        assert b.maximum_x_m == a.minimum_x_m


def test_unloaded_column_cuts_are_linear_and_do_not_inherit_beam_load():
    member = _member((12, 2, 3, 5, 4, 5, -12, -2, -3, -5, -22, 7), kind="column")
    group = _group(member, x_beam_down_kn_m=999, y_beam_down_kn_m=-999)
    assert group.local_z_load_kn_m == 0
    assert [s.x_m for s in group.stations] == [0, 1.5, 3, 4.5, 6]
    assert group.stations[2].local_cut_actions == pytest.approx((-12, -2, -3, -5, -13, 1))
    assert group.stations[-1].local_cut_actions == pytest.approx(member.local_end_actions[6:])


@pytest.mark.parametrize("index", range(6, 12))
def test_any_inconsistent_j_end_action_refuses(index):
    actions = [12, -7, 20, 5, 10, 11, -12, 7, 40, -5, 50, -53]
    actions[index] += 1
    with pytest.raises(SolverFailure, match="equilibrium mismatch"):
        _group(_member(actions), x_beam_down_kn_m=10)


def test_invalid_length_and_nonfinite_end_actions_refuse():
    with pytest.raises(SolverFailure, match="invalid member length"):
        _group(_member([0] * 12, length=0.0))
    with pytest.raises(SolverFailure, match="does not match the input grid"):
        _group(_member([0] * 12, length=6.0), bay_x_m=4.0)
    with pytest.raises(SolverFailure, match="does not match the input grid"):
        _group(_member([0] * 12, length=1e308))
    bad = FrameMember.model_construct(
        tag=1,
        kind="x_beam",
        node_i=1,
        node_j=2,
        length_m=6.0,
        local_end_actions=(math.nan, *([0.0] * 11)),
    )
    with pytest.raises(SolverFailure, match="nonfinite"):
        _group(bad)


def test_existing_v1_result_hash_report_and_inputs_remain_unchanged():
    root = Path(__file__).resolve().parents[1] / "fixtures/frame-v1"
    path = root / "synthetic-one-storey.frame.json"
    old = service.validate_grid_frame_run(json.loads(path.read_text(encoding="utf-8")))
    assert old.result.analysis_revision == "regular-elastic-grid-v1"
    assert old.result_hash == "325dc7044c0be6b6b5f454483616d9a5910a8e107b3cdcea49904af4febef687"
    assert service.open_grid_frame_inputs(path) == old.result.inputs
    assert service.grid_frame_report(old) == (root / "synthetic-one-storey.txt").read_text(
        encoding="utf-8"
    )


def test_saved_v2_linux_source_fixture_validates_and_report_replays():
    # This fixture is produced on Linux/Python 3.11 and is also read by the Windows CI suite.
    root = Path(__file__).resolve().parents[1] / "fixtures/frame-v2"
    path = root / "synthetic-one-storey.frame.json"
    run = service.validate_grid_frame_run(json.loads(path.read_text(encoding="utf-8")))
    assert run.result.analysis_revision == "regular-elastic-grid-v2"
    assert run.result_hash == "739e4fe740337949c3354b28ecf3508bc72fcdb537cc4460e8d96edfc1c8de1c"
    assert len(run.result.member_stations) == len(run.result.members) == 8
    assert service.open_grid_frame_inputs(path) == run.result.inputs
    assert service.grid_frame_report(run) == (root / "synthetic-one-storey.txt").read_text(
        encoding="utf-8"
    )


@pytest.mark.parametrize(
    "tamper", ["cut", "extremum", "end", "load", "location", "missing", "huge_length"]
)
def test_forged_v2_station_data_refuses_even_if_hash_is_recomputed(tamper):
    run = service.run_grid_frame(frame_input(x_beam_down_kn_m=10, joint_fz_kn=-10))
    assert run.result.analysis_revision == "regular-elastic-grid-v2"
    payload = run.model_dump(mode="json")
    group = payload["result"]["member_stations"][0]
    if tamper == "cut":
        group["stations"][0]["local_cut_actions"][0] += 1
    elif tamper == "extremum":
        group["component_extrema"][0]["minimum"] += 1
    elif tamper == "end":
        payload["result"]["members"][0]["local_end_actions"][6] += 1
    elif tamper == "load":
        group["local_z_load_kn_m"] += 1
    elif tamper == "location":
        group["stations"][1]["x_m"] += 1
    elif tamper == "huge_length":
        payload["result"]["members"][0]["length_m"] = 1e308
    else:
        payload["result"]["member_stations"].pop()
    payload["result_hash"] = content_hash(payload["result"])
    with pytest.raises(InputOutOfRange, match="altered"):
        service.validate_grid_frame_run(payload)
