"""Compare every frame DOF and end action against an independently assembled 3D model."""

from __future__ import annotations

import pytest

from struct_ai.services import engine_service
from tests.frame_3d_reference import independent_grid
from tests.frame_fixture import frame_input


@pytest.mark.parametrize(
    "overrides",
    [
        {
            "x_bays": 2,
            "y_bays": 1,
            "storeys": 2,
            "x_beam_down_kn_m": 12,
            "y_beam_down_kn_m": -4,
            "joint_fx_kn": 7,
            "joint_fy_kn": -11,
            "joint_fz_kn": -17,
        },
        {
            "x_bays": 1,
            "y_bays": 2,
            "storeys": 1,
            "x_beam_down_kn_m": -6,
            "y_beam_down_kn_m": 9,
            "joint_fx_kn": -8,
            "joint_fy_kn": 5,
            "joint_fz_kn": 10,
        },
        {
            "x_beam_down_kn_m": 10,
            "y_beam_down_kn_m": 20,
            "joint_fx_kn": 5,
            "joint_fy_kn": -3,
            "joint_fz_kn": -10,
        },
    ],
)
def test_all_nodes_reactions_and_member_actions_match_independent_3d_stiffness(overrides):
    inputs = frame_input(**overrides)
    coordinates, displacement, reactions, actions = independent_grid(inputs)
    result = engine_service.run_grid_frame(inputs).result
    assert len(result.nodes) == len(coordinates)
    assert len(result.members) == len(actions)
    lookup = {position: index for index, position in enumerate(coordinates)}
    actual_coords = {node.tag: node.position_m for node in result.nodes}
    for node in result.nodes:
        index = lookup[node.position_m]
        assert node.displacement == pytest.approx(
            displacement[6 * index : 6 * index + 6], rel=1e-8, abs=1e-11
        )
    for support in result.supports:
        index = lookup[support.position_m]
        assert support.reaction == pytest.approx(
            reactions[6 * index : 6 * index + 6], rel=1e-8, abs=2e-7
        )
    for member in result.members:
        key = member.kind, actual_coords[member.node_i], actual_coords[member.node_j]
        assert member.local_end_actions == pytest.approx(actions[key], rel=1e-8, abs=2e-7)
