"""Independent panel-to-beam mapping and strict surface-frame input boundaries."""

from __future__ import annotations

import copy
import math

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input


def request(
    *, x=2, y=2, levels=2, bx=4.0, by=5.0, span="X", dead=None, imposed=None, component="DEAD"
):
    surface = service.run_surface_load_takedown(
        {
            "x_bays": x,
            "y_bays": y,
            "storeys": levels,
            "bay_x_m": bx,
            "bay_y_m": by,
            "span_direction": span,
            "dead_kn_m2": list(dead if dead is not None else range(6, 6 + levels)),
            "imposed_kn_m2": list(imposed if imposed is not None else range(1, 1 + levels)),
            "scope_confirmed": True,
        }
    )
    return {
        "grid": frame_input(x_bays=x, y_bays=y, storeys=levels, bay_x_m=bx, bay_y_m=by),
        "surface_run": surface.model_dump(mode="json"),
        "component": component,
    }


def independent_beam_tags_and_panel_reactions(data):
    """Assemble each panel's two reactions independently and then identify all beam tags."""
    grid = data["grid"]
    surface = data["surface_run"]["result"]["inputs"]
    nx, ny = grid["x_bays"], grid["y_bays"]
    cols, xs, ys = (nx + 1) * (ny + 1), nx * (ny + 1), ny * (nx + 1)
    per_level = cols + xs + ys
    q = surface["dead_kn_m2" if data["component"] == "DEAD" else "imposed_kn_m2"]
    expected = {}
    for level in range(1, grid["storeys"] + 1):
        base = (level - 1) * per_level
        for row in range(ny + 1):
            for col in range(nx):
                expected[base + cols + row * nx + col + 1] = 0.0
        for row in range(ny):
            for col in range(nx + 1):
                expected[base + cols + xs + row * (nx + 1) + col + 1] = 0.0
        for row in range(ny):
            for col in range(nx):
                if surface["span_direction"] == "X":
                    tags = (
                        base + cols + xs + row * (nx + 1) + col + 1,
                        base + cols + xs + row * (nx + 1) + col + 2,
                    )
                    line = q[level - 1] * grid["bay_x_m"] / 2
                else:
                    tags = (
                        base + cols + row * nx + col + 1,
                        base + cols + (row + 1) * nx + col + 1,
                    )
                    line = q[level - 1] * grid["bay_y_m"] / 2
                for tag in tags:
                    expected[tag] = math.fsum((expected[tag], line))
    return expected


@pytest.mark.parametrize("span", ["X", "Y"])
@pytest.mark.parametrize("component", ["DEAD", "IMPOSED"])
@pytest.mark.parametrize("x,y", [(x, y) for x in range(1, 4) for y in range(1, 4)])
def test_every_mapped_beam_matches_independent_panel_assembly(span, component, x, y):
    data = request(x=x, y=y, levels=4, span=span, component=component)
    pattern = service.validate_surface_frame_input(data).pattern_input()
    actual = {item.member_tag: item.down_kn_m for item in pattern.beam_line_loads}
    expected = independent_beam_tags_and_panel_reactions(data)
    assert actual.keys() == expected.keys()
    assert len(actual) == 4 * (x * (y + 1) + y * (x + 1))
    for tag in actual:
        assert actual[tag] == pytest.approx(expected[tag], rel=1e-12, abs=1e-12)
    assert tuple(actual) == tuple(sorted(actual))


def test_explicit_zero_component_and_per_level_pressure_separation():
    data = request(levels=3, dead=[2, 4, 8], imposed=[0, 3, 0], component="IMPOSED")
    pattern = service.validate_surface_frame_input(data).pattern_input()
    expected = independent_beam_tags_and_panel_reactions(data)
    assert {load.member_tag: load.down_kn_m for load in pattern.beam_line_loads} == expected
    assert any(value > 0 for value in expected.values())
    assert sum(value == 0 for value in expected.values()) > 0


@pytest.mark.parametrize("key", ["x_bays", "y_bays", "storeys", "bay_x_m", "bay_y_m"])
def test_mismatched_grid_refuses_without_snapping_or_averaging(key):
    data = request()
    data["grid"][key] += 1
    with pytest.raises(InputOutOfRange, match="Surface-frame inputs"):
        service.validate_surface_frame_input(data)


@pytest.mark.parametrize(
    "key", ["x_beam_down_kn_m", "y_beam_down_kn_m", "joint_fx_kn", "joint_fy_kn", "joint_fz_kn"]
)
@pytest.mark.parametrize("value", [-1.0, 1.0])
def test_no_uniform_or_joint_load_can_sneak_into_surface_case(key, value):
    data = request()
    data["grid"][key] = value
    with pytest.raises(InputOutOfRange, match="Surface-frame inputs"):
        service.validate_surface_frame_input(data)


def test_line_load_limit_is_selected_component_specific_and_never_clipped():
    at_limit = request(x=2, y=1, levels=1, bx=10, dead=[100], imposed=[1])
    pattern = service.validate_surface_frame_input(at_limit).pattern_input()
    assert max(item.down_kn_m for item in pattern.beam_line_loads) == 1000
    over = request(x=2, y=1, levels=1, bx=12, dead=[100], imposed=[1])
    with pytest.raises(InputOutOfRange, match="Surface-frame inputs"):
        service.validate_surface_frame_input(over)
    over["component"] = "IMPOSED"
    assert (
        max(
            item.down_kn_m
            for item in service.validate_surface_frame_input(over).pattern_input().beam_line_loads
        )
        == 12
    )


@pytest.mark.parametrize("component", ["", "both", "dead", None, 0])
def test_component_must_be_one_explicit_unfactored_category(component):
    data = request()
    data["component"] = component
    with pytest.raises(InputOutOfRange, match="Surface-frame inputs"):
        service.validate_surface_frame_input(data)


def test_scope_unknown_fields_and_forged_surface_snapshot_refuse():
    original = request()
    for mutate in (
        lambda d: d["grid"].__setitem__("scope_confirmed", False),
        lambda d: d["grid"].__setitem__("scope_confirmed", 1),
        lambda d: d.__setitem__("extra", "ignored?"),
        lambda d: d["grid"].__setitem__("bay_x_m", float("nan")),
        lambda d: d["surface_run"]["result"]["levels"][0]["beams"][0].__setitem__("dead_kn_m", 999),
    ):
        data = copy.deepcopy(original)
        mutate(data)
        data["surface_run"]["result_hash"] = content_hash(data["surface_run"]["result"])
        with pytest.raises(InputOutOfRange):
            service.validate_surface_frame_input(data)


def test_pattern_input_refuses_missing_duplicate_unsorted_and_nonzero_base_load():
    data = service.validate_surface_frame_input(request()).pattern_input().model_dump(mode="json")
    import json

    from struct_ai.arms.frame_models import GridFrameBeamPatternInput

    for mutate in (
        lambda d: d["beam_line_loads"].pop(),
        lambda d: d["beam_line_loads"].append(d["beam_line_loads"][0]),
        lambda d: d["beam_line_loads"].reverse(),
        lambda d: d.__setitem__("joint_fz_kn", 1),
    ):
        altered = copy.deepcopy(data)
        mutate(altered)
        with pytest.raises(ValueError):
            GridFrameBeamPatternInput.model_validate_json(json.dumps(altered))
