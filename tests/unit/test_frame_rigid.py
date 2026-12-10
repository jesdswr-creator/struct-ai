"""Independent rigid-floor mechanics, validation and refusal tests; not code approval."""

from __future__ import annotations

import copy
import json
import math

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.frame_3d_reference import independent_grid
from tests.frame_fixture import frame_input
from tests.rigid_fixture import arithmetic_input, rigid_input


def test_hand_floor_loads_reactions_and_effective_properties():
    run = service.run_rigid_frame(rigid_input())
    r = run.result
    assert r.floor_forces[0].fx_kn == pytest.approx(30)
    assert [f.fx_kn for f in r.floor_forces] == pytest.approx([30, 120, 270])
    assert [f.mz_kn_m for f in r.floor_forces] == pytest.approx([-15, -60, -135])
    assert r.applied_resultant == pytest.approx((420, 0, 0, 0, 3240, -1260))
    assert all(abs(c.residual) <= c.tolerance for c in r.equilibrium)
    # The factor is deliberately entered, not selected from a code.
    assert r.beam.iy_m4 == pytest.approx(0.35 * (0.3 * 0.5**3 / 12))
    assert r.beam.iz_m4 == pytest.approx(0.35 * (0.5 * 0.3**3 / 12))
    assert r.column.iy_m4 == pytest.approx(0.7 * (0.5 * 0.4**3 / 12))
    assert r.column.iz_m4 == pytest.approx(0.7 * (0.4 * 0.5**3 / 12))
    assert r.beam.area_m2 == pytest.approx(0.3 * 0.5)
    assert r.inputs.arithmetic.result.applied_to_frame is False  # unchanged source evidence
    assert not r.building_design_available and not r.seismic_code_analysis_available
    assert not r.verified_code_compliance
    report = service.grid_frame_report(run)
    for text in (
        "NOT SEISMIC CODE ANALYSIS",
        "NOT A BUILDING DESIGN",
        "manual offset",
        "NOT generated",
        "NOT CODE DRIFT CHECKS",
        "MEMBER END ACTIONS",
        "ONE-CASE SECTION CUTS",
        r.inputs.arithmetic.result_hash,
    ):
        assert text in report
    assert service.validate_grid_frame_run(run) == run


@pytest.mark.parametrize(
    "direction,sign,offset,beam_factor,column_factor",
    [
        ("X", 1, 0.0, 1.0, 1.0),
        ("X", -1, 0.4, 0.35, 0.7),
        ("X", 1, -0.7, 0.8, 0.2),
        ("Y", 1, 0.4, 0.35, 0.7),
        ("Y", -1, -0.5, 0.2, 0.4),
        ("Y", 1, 0.0, 1.0, 1.0),
    ],
)
def test_all_response_components_match_independent_matrix(
    direction, sign, offset, beam_factor, column_factor
):
    grid = frame_input(x_bays=1, y_bays=2, storeys=2, bay_x_m=3.8, bay_y_m=4.7)
    data = rigid_input(
        2,
        grid=grid,
        direction=direction,
        sign=sign,
        offset_m=offset,
        beam_inertia_factor=beam_factor,
        column_inertia_factor=column_factor,
    )
    result = service.run_rigid_frame(data).result
    loads = [(floor.fx_kn, floor.fy_kn, floor.mz_kn_m) for floor in result.floor_forces]
    positions, displacements, reactions, actions = independent_grid(
        grid, rigid_floors=loads, beam_factor=beam_factor, column_factor=column_factor
    )
    lookup = {position: index for index, position in enumerate(positions)}
    position_by_tag = {node.tag: node.position_m for node in result.nodes}
    for node in result.nodes:
        index = lookup[node.position_m]
        assert node.displacement == pytest.approx(
            displacements[6 * index : 6 * index + 6], rel=2e-8, abs=1e-10
        )
    for support in result.supports:
        index = lookup[support.position_m]
        assert support.reaction == pytest.approx(
            reactions[6 * index : 6 * index + 6], rel=2e-8, abs=2e-6
        )
    for member in result.members:
        key = (member.kind, position_by_tag[member.node_i], position_by_tag[member.node_j])
        assert member.local_end_actions == pytest.approx(actions[key], rel=2e-8, abs=2e-6)
    assert len(result.storey_translations) == 12
    # Nonzero torsion is actually produced, not simply a post-processing moment.
    if offset:
        assert max(abs(f.rz_rad) for f in result.floor_motions) > 1e-7


def test_rigid_displacements_follow_centred_master_kinematics_and_reverse_sign():
    data = rigid_input(2, direction="Y", offset_m=0.6)
    positive = service.run_rigid_frame(data).result
    negative = service.run_rigid_frame(data | {"sign": -1}).result
    motions = {m.storey: m for m in positive.floor_motions}
    for node, reverse in zip(positive.nodes, negative.nodes, strict=True):
        assert reverse.displacement == pytest.approx([-v for v in node.displacement], abs=1e-10)
        if node.storey:
            master = motions[node.storey]
            x, y, _ = node.position_m
            assert node.displacement[0] == pytest.approx(master.ux_m - (y - 2.5) * master.rz_rad)
            assert node.displacement[1] == pytest.approx(master.uy_m + (x - 2.0) * master.rz_rad)
            assert node.displacement[5] == pytest.approx(master.rz_rad)
    assert [f.mz_kn_m for f in positive.floor_forces] == pytest.approx([67.2, 268.8])


@pytest.mark.parametrize(
    "change",
    [
        {"direction": "Z"},
        {"sign": True},
        {"sign": 0},
        {"offset_m": math.inf},
        {"offset_m": 2.50001},
        {"beam_inertia_factor": 0},
        {"beam_inertia_factor": -0.01},
        {"beam_inertia_factor": 0.009999},
        {"beam_inertia_factor": 1.001},
        {"column_inertia_factor": math.nan},
        {"scope_confirmed": False},
        {"scope_confirmed": 1},
        {"extra": 1},
        {"grid": frame_input(storeys=3, joint_fx_kn=1e-18)},
        {"grid": frame_input(storeys=2)},
        {"grid": frame_input(storeys=3, storey_height_m=3.1)},
    ],
)
def test_incompatible_or_incomplete_inputs_are_refused(change):
    with pytest.raises(InputOutOfRange):
        service.validate_rigid_frame_input(rigid_input() | change)


def test_unconfirmed_arithmetic_or_large_source_is_refused():
    value = rigid_input()
    value["arithmetic"]["result"]["inputs"]["scope_confirmed"] = False
    value["arithmetic"]["result_hash"] = content_hash(value["arithmetic"]["result"])
    with pytest.raises(InputOutOfRange):
        service.validate_rigid_frame_input(value)
    value = rigid_input(arithmetic=arithmetic_input(seismic_weights_kn=[1_000_000] * 3))
    with pytest.raises(InputOutOfRange):
        service.validate_rigid_frame_input(value)


def _rehash(payload):
    payload["result_hash"] = content_hash(payload["result"])
    return payload


@pytest.mark.parametrize(
    "change",
    [
        "source",
        "force",
        "section",
        "motion",
        "node",
        "member",
        "consistent_member",
        "reaction",
        "resultant",
        "station",
        "translation",
        "tolerance",
        "flag",
        "topology",
        "factor",
    ],
)
def test_rehashed_tampering_is_refused(change):
    payload = copy.deepcopy(service.run_rigid_frame(rigid_input(2)).model_dump(mode="json"))
    r = payload["result"]
    if change == "source":
        source = r["inputs"]["arithmetic"]
        source["result"]["x"]["positive_base_shear_kn"] += 1
        source["result_hash"] = content_hash(source["result"])
    elif change == "force":
        r["floor_forces"][0]["mz_kn_m"] += 0.1
    elif change == "section":
        r["beam"]["iy_m4"] *= 2
    elif change == "motion":
        r["floor_motions"][0]["rz_rad"] += 0.001
    elif change == "node":
        r["nodes"][4]["displacement"][2] += 0.001  # free vertical DOF
    elif change == "member":
        r["members"][0]["local_end_actions"][0] += 1
    elif change == "consistent_member":
        # Forge equilibrated ends and regenerate their station evidence too. The
        # constitutive check must still reject actions inconsistent with displacements.
        from struct_ai.arms.frame_models import FrameMember
        from struct_ai.arms.frame_stations import calculate_member_stations

        r["members"][0]["local_end_actions"][0] += 1
        r["members"][0]["local_end_actions"][6] -= 1
        members = tuple(FrameMember.model_validate_json(json.dumps(m)) for m in r["members"])
        grid = service.validate_grid_frame_input(r["inputs"]["grid"])
        r["member_stations"] = [
            station.model_dump(mode="json") for station in calculate_member_stations(grid, members)
        ]
    elif change == "reaction":
        r["supports"][0]["reaction"][0] += 1
    elif change == "resultant":
        r["applied_resultant"][5] += 1
    elif change == "station":
        r["member_stations"][0]["stations"][0]["local_cut_actions"][0] += 1
    elif change == "translation":
        r["storey_translations"][0]["dx_m"] += 0.01
    elif change == "tolerance":
        r["equilibrium"][0]["tolerance"] *= 1000
    elif change == "flag":
        r["seismic_code_analysis_available"] = True
    elif change == "topology":
        r["members"][0]["node_i"] += 1
    elif change == "factor":
        r["inputs"]["beam_inertia_factor"] = 0.8
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_run(_rehash(payload))


def test_service_form_and_persistence_are_explicit_and_input_only(tmp_path):
    data = rigid_input(2)
    source = data["arithmetic"]
    fields = {key: str(value) for key, value in data["grid"].items() if key != "scope_confirmed"}
    scenario = {
        "direction": "X",
        "sign": "1",
        "offset_m": "0.5",
        "beam_inertia_factor": "0.35",
        "column_inertia_factor": "0.7",
    }
    checked = service.parse_rigid_frame_fields(fields, source, scenario, True)
    assert checked == service.validate_rigid_frame_input(data)
    for bad in (scenario | {"sign": ""}, scenario | {"offset_m": "NaN"}, scenario | {"other": "1"}):
        with pytest.raises(InputOutOfRange):
            service.parse_rigid_frame_fields(fields, source, bad, True)
    with pytest.raises(InputOutOfRange):
        service.parse_rigid_frame_fields(fields, source, scenario, False)
    run = service.run_rigid_frame(checked)
    path = tmp_path / "rigid.frame.json"
    service.save_grid_frame_result(path, run)
    with pytest.raises(FileExistsError):
        service.save_grid_frame_result(path, run)
    inputs = service.open_grid_frame_inputs(path)
    assert inputs == checked
    restored_source, restored = service.grid_frame_rigid_fields_for_open(inputs)
    assert restored_source == checked.arithmetic
    assert restored == scenario
    assert service.grid_frame_lateral_fields_for_open(inputs) is None
    assert service.grid_frame_fields_for_open(inputs) == (
        service.grid_frame_fields_from_input(checked.grid),
        None,
    )


def test_rigid_source_cannot_be_mixed_with_legacy_multicase_solver():
    rigid = service.run_rigid_frame(rigid_input(1))
    multi = {
        "basis_reference": "synthetic",
        "sources": [{"name": "Rigid X", "source": rigid.model_dump(mode="json")}],
        "combinations": [{"name": "one", "factors": [1.0]}],
        "scope_confirmed": True,
    }
    with pytest.raises(InputOutOfRange):
        service.validate_multicase_frame_input(multi)


def test_near_equal_source_height_records_actual_frame_load_elevation():
    source = arithmetic_input(2, heights_m=[3.0 + 5e-13, 6.0])
    run = service.run_rigid_frame(rigid_input(2, arithmetic=source))
    assert run.result.inputs.arithmetic.result.inputs.heights_m[0] != 3.0
    assert run.result.floor_forces[0].height_m == 3.0


def test_extreme_rehashed_finite_values_fail_as_an_input_error():
    payload = service.run_rigid_frame(rigid_input(1)).model_dump(mode="json")
    payload["result"]["nodes"][-1]["displacement"][2] = 1e308
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_run(_rehash(payload))
