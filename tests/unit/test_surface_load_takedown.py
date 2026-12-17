"""Independent one-way panel reactions and strict boundaries; no code/design acceptance."""

from __future__ import annotations

import copy
import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service


def request(**changes):
    return {
        "x_bays": 2,
        "y_bays": 2,
        "storeys": 2,
        "bay_x_m": 4.0,
        "bay_y_m": 5.0,
        "span_direction": "X",
        "dead_kn_m2": [6.0, 4.0],
        "imposed_kn_m2": [2.0, 1.0],
        "scope_confirmed": True,
    } | changes


def panel_by_panel(data, pressure):
    """Accumulate two separate panel-edge reactions, independently of tributary widths."""
    lines = {}
    for row in range(data["y_bays"]):
        for col in range(data["x_bays"]):
            if data["span_direction"] == "X":
                keys = (("Y", row, col), ("Y", row, col + 1))
                reaction = pressure * data["bay_x_m"] / 2
            else:
                keys = (("X", row, col), ("X", row + 1, col))
                reaction = pressure * data["bay_y_m"] / 2
            for key in keys:
                lines[key] = math.fsum((lines.get(key, 0), reaction))
    return lines


def test_two_by_two_x_span_hand_example_and_roof_separation():
    run = service.run_surface_load_takedown(request())
    result = run.result
    assert not result.building_design_available
    assert not result.verified_code_compliance
    assert not result.frame_loads_applied
    assert not result.seismic_weight_calculated
    first, roof = result.levels
    assert first.area_m2 == 80
    assert (first.dead_total_kn, first.imposed_total_kn) == (480, 160)
    assert (first.dead_first_moment_x_kn_m, first.dead_first_moment_y_kn_m) == (1920, 2400)
    assert (roof.dead_total_kn, roof.imposed_total_kn) == (320, 80)
    assert [beam.direction for beam in first.beams] == ["Y"] * 6
    assert [beam.tributary_width_m for beam in first.beams] == [2, 4, 2, 2, 4, 2]
    assert [beam.dead_kn_m for beam in first.beams] == [12, 24, 12, 12, 24, 12]
    assert [beam.imposed_kn_m for beam in first.beams] == [4, 8, 4, 4, 8, 4]
    assert [beam.support_line for beam in first.beams] == [
        "EDGE",
        "INTERIOR",
        "EDGE",
        "EDGE",
        "INTERIOR",
        "EDGE",
    ]
    assert service.validate_surface_load_run(run.model_dump(mode="json")) == run
    assert "NOT APPLIED TO FRAME" in service.surface_load_report(run)
    assert "NOT A SEISMIC WEIGHT" in service.surface_load_report(run)


@pytest.mark.parametrize(
    ("direction", "bays", "expected_widths"),
    [
        ("X", 1, [2, 2]),
        ("X", 2, [2, 4, 2]),
        ("X", 3, [2, 4, 4, 2]),
        ("Y", 1, [2.5, 2.5]),
        ("Y", 2, [2.5, 5, 2.5]),
        ("Y", 3, [2.5, 5, 5, 2.5]),
    ],
)
def test_hand_tributaries_for_one_two_and_three_panels(direction, bays, expected_widths):
    data = request(
        x_bays=bays if direction == "X" else 1,
        y_bays=bays if direction == "Y" else 1,
        storeys=1,
        span_direction=direction,
        dead_kn_m2=[6],
        imposed_kn_m2=[2],
    )
    level = service.run_surface_load_takedown(data).result.levels[0]
    assert [beam.tributary_width_m for beam in level.beams] == expected_widths
    assert [beam.dead_kn_m for beam in level.beams] == [width * 6 for width in expected_widths]
    assert [beam.imposed_kn_m for beam in level.beams] == [width * 2 for width in expected_widths]
    assert level.dead_total_kn == 6 * 20 * bays
    assert level.imposed_total_kn == 2 * 20 * bays


def test_y_span_hand_example_and_zero_loads():
    data = request(
        x_bays=1, y_bays=3, storeys=1, span_direction="Y", dead_kn_m2=[3.0], imposed_kn_m2=[0.0]
    )
    level = service.run_surface_load_takedown(data).result.levels[0]
    assert level.area_m2 == 60
    assert [beam.direction for beam in level.beams] == ["X"] * 4
    assert [beam.tributary_width_m for beam in level.beams] == [2.5, 5, 5, 2.5]
    assert [beam.dead_kn_m for beam in level.beams] == [7.5, 15, 15, 7.5]
    assert level.dead_total_kn == 180
    assert level.imposed_total_kn == level.imposed_first_moment_x_kn_m == 0
    assert level.imposed_first_moment_y_kn_m == 0


@given(
    x=st.integers(1, 3),
    y=st.integers(1, 3),
    levels=st.integers(1, 4),
    bx=st.floats(min_value=1, max_value=12, allow_nan=False, allow_infinity=False),
    by=st.floats(min_value=1, max_value=12, allow_nan=False, allow_infinity=False),
    dead=st.floats(min_value=0, max_value=100, allow_nan=False, allow_infinity=False),
    imposed=st.floats(min_value=0, max_value=100, allow_nan=False, allow_infinity=False),
    direction=st.sampled_from(["X", "Y"]),
)
@settings(max_examples=80, deadline=None)
def test_independent_panel_reactions_and_total_force_and_first_moments(
    x, y, levels, bx, by, dead, imposed, direction
):
    data = request(
        x_bays=x,
        y_bays=y,
        storeys=levels,
        bay_x_m=bx,
        bay_y_m=by,
        span_direction=direction,
        dead_kn_m2=[dead] * levels,
        imposed_kn_m2=[imposed] * levels,
    )
    result = service.run_surface_load_takedown(data).result
    dead_ref, imposed_ref = panel_by_panel(data, dead), panel_by_panel(data, imposed)
    area = x * bx * y * by
    for level in result.levels:
        assert len(level.beams) == len(dead_ref)
        seen = set()
        for beam in level.beams:
            key = (beam.direction, beam.row, beam.column)
            assert key not in seen
            seen.add(key)
            assert beam.dead_kn_m == pytest.approx(dead_ref[key], rel=1e-12, abs=1e-12)
            assert beam.imposed_kn_m == pytest.approx(imposed_ref[key], rel=1e-12, abs=1e-12)
            if direction == "X":
                assert beam.direction == "Y"
                assert beam.start_xy_m == (beam.column * bx, beam.row * by)
                assert beam.end_xy_m == (beam.column * bx, (beam.row + 1) * by)
                assert beam.length_m == by
                assert beam.support_line == ("EDGE" if beam.column in (0, x) else "INTERIOR")
            else:
                assert beam.direction == "X"
                assert beam.start_xy_m == (beam.column * bx, beam.row * by)
                assert beam.end_xy_m == ((beam.column + 1) * bx, beam.row * by)
                assert beam.length_m == bx
                assert beam.support_line == ("EDGE" if beam.row in (0, y) else "INTERIOR")
        assert seen == set(dead_ref)
        for pressure, force, mx, my in (
            (
                dead,
                level.dead_total_kn,
                level.dead_first_moment_x_kn_m,
                level.dead_first_moment_y_kn_m,
            ),
            (
                imposed,
                level.imposed_total_kn,
                level.imposed_first_moment_x_kn_m,
                level.imposed_first_moment_y_kn_m,
            ),
        ):
            assert force == pytest.approx(pressure * area, rel=1e-12, abs=1e-9)
            assert mx == pytest.approx(pressure * area * x * bx / 2, rel=1e-12, abs=1e-9)
            assert my == pytest.approx(pressure * area * y * by / 2, rel=1e-12, abs=1e-9)


@pytest.mark.parametrize(
    "change",
    [
        {"x_bays": 0},
        {"x_bays": 4},
        {"y_bays": True},
        {"storeys": 5},
        {"bay_x_m": 0.99},
        {"bay_y_m": 12.01},
        {"span_direction": "AUTO"},
        {"dead_kn_m2": [1.0]},
        {"imposed_kn_m2": [1.0, -0.1]},
        {"dead_kn_m2": [float("nan"), 0.0]},
        {"dead_kn_m2": [float("inf"), 0.0]},
        {"dead_kn_m2": [101.0, 0.0]},
        {"dead_kn_m2": [0.0, 0.0, 0.0, 0.0, 0.0]},
        {"dead_kn_m2": "6, 4"},
        {"scope_confirmed": False},
        {"scope_confirmed": 1},
        {"unexpected": 1},
    ],
)
def test_invalid_scope_inputs_refuse_without_result(change):
    with pytest.raises(InputOutOfRange):
        service.run_surface_load_takedown(request(**change))


def test_minimum_maximum_and_explicit_zero_are_allowed():
    for data in (
        request(
            x_bays=1, y_bays=1, storeys=1, bay_x_m=1, bay_y_m=1, dead_kn_m2=[0], imposed_kn_m2=[0]
        ),
        request(
            x_bays=3,
            y_bays=3,
            storeys=4,
            bay_x_m=12,
            bay_y_m=12,
            dead_kn_m2=[100] * 4,
            imposed_kn_m2=[100] * 4,
        ),
    ):
        run = service.run_surface_load_takedown(data)
        assert len(run.result.levels) == data["storeys"]
        assert (
            run.result.levels[0].dead_total_kn
            == data["dead_kn_m2"][0]
            * data["x_bays"]
            * data["bay_x_m"]
            * data["y_bays"]
            * data["bay_y_m"]
        )


def test_form_requires_full_explicit_text_and_direction():
    fields = {
        "x_bays": "2",
        "y_bays": "2",
        "storeys": "2",
        "bay_x_m": "4",
        "bay_y_m": "5",
        "span_direction": "X",
        "dead_kn_m2": "6, 4",
        "imposed_kn_m2": "2, 1",
    }
    parsed = service.parse_surface_load_fields(fields, True)
    assert parsed == service.validate_surface_load_input(request())
    restored = service.surface_load_fields_from_input(parsed)
    assert service.parse_surface_load_fields(restored, True) == parsed
    for key, text in (("span_direction", ""), ("dead_kn_m2", "6,"), ("imposed_kn_m2", "nan, 1")):
        altered = fields | {key: text}
        with pytest.raises(InputOutOfRange):
            service.parse_surface_load_fields(altered, True)
    with pytest.raises(InputOutOfRange):
        service.parse_surface_load_fields(fields, False)
    with pytest.raises(InputOutOfRange):
        service.parse_surface_load_fields(fields | {"unknown": "0"}, True)
    for bad in (None, [], "not a form"):
        with pytest.raises(InputOutOfRange):
            service.parse_surface_load_fields(bad, True)


def test_constructed_models_are_revalidated_at_service_boundary():
    inputs = service.validate_surface_load_input(request())
    forged = inputs.model_copy(update={"scope_confirmed": False})
    with pytest.raises(InputOutOfRange):
        service.run_surface_load_takedown(forged)
    run = service.run_surface_load_takedown(inputs)
    forged_run = run.model_copy(
        update={"result": run.result.model_copy(update={"frame_loads_applied": True})}
    )
    with pytest.raises(InputOutOfRange):
        service.validate_surface_load_run(forged_run)


@pytest.mark.parametrize("field", ["dead_kn_m", "tributary_width_m", "end_xy_m"])
def test_rehashed_forged_beam_load_is_not_accepted(field):
    result = service.run_surface_load_takedown(request()).model_dump(mode="json")
    changed = copy.deepcopy(result)
    beam = changed["result"]["levels"][0]["beams"][0]
    if field == "end_xy_m":
        beam[field][1] += 1
    else:
        beam[field] += 1
    changed["result_hash"] = content_hash(changed["result"])
    with pytest.raises(InputOutOfRange):
        service.validate_surface_load_run(changed)


@pytest.mark.parametrize("defect", ["force", "first_moment"])
def test_balance_guard_rejects_force_or_first_moment_defect(monkeypatch, defect):
    from struct_ai.loads import surface

    original = surface._receiving_beams

    def incorrect(data, dead, imposed):
        beams = list(original(data, dead, imposed))
        beams[0] = beams[0].model_copy(update={"dead_kn_m": beams[0].dead_kn_m + 1})
        if defect == "first_moment":
            # Equal and opposite changes on two edge lines preserve force but move its centroid.
            beams[2] = beams[2].model_copy(update={"dead_kn_m": beams[2].dead_kn_m - 1})
        return tuple(beams)

    monkeypatch.setattr(surface, "_receiving_beams", incorrect)
    with pytest.raises(InputOutOfRange, match="arithmetic failed"):
        service.run_surface_load_takedown(request())


def test_rehashed_false_scope_or_totals_refused():
    original = service.run_surface_load_takedown(request()).model_dump(mode="json")
    for mutate in (
        lambda data: data["result"].update(frame_loads_applied=True),
        lambda data: data["result"]["levels"][0].update(dead_total_kn=479.0),
        lambda data: data["result"]["levels"][0]["beams"].pop(),
    ):
        changed = copy.deepcopy(original)
        mutate(changed)
        changed["result_hash"] = content_hash(changed["result"])
        with pytest.raises(InputOutOfRange):
            service.validate_surface_load_run(changed)
