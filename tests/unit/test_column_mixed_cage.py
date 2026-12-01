"""Explicit mixed diameters: geometry, symmetry and unrelated section references. Units: SI."""

import copy
import math
from itertools import combinations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from struct_ai.exceptions import InputOutOfRange
from struct_ai.services import engine_service as service
from tests.column_reference import (
    column_request,
    hand_state,
    independent_capacity,
    midpoint_state,
    reference_bars,
)
from tests.unit.test_column_interaction import kernel


def mixed_request(primary=25.0, alternate=22.0):
    """A declared alternating interpretation, NOT an asserted EQ26 as-detailed cage."""
    payload = column_request()
    payload["geometry"] = {"width_x_mm": 500.0, "depth_y_mm": 500.0}
    payload["cage"].update(
        arrangement="SYMMETRIC_ALTERNATING_PERIMETER",
        bar_diameter_mm=primary,
        alternate_bar_diameter_mm=alternate,
        bars_per_width_face=5,
        bars_per_depth_face=5,
    )
    payload["lengths"].update(
        unsupported_length_mm=3500.0,
        effective_length_for_x_bending_mm=4270.0,
        effective_length_for_y_bending_mm=4200.0,
        effective_length_reference="Supplied section test; no frame/restraint validation",
    )
    payload.update(
        factored_compression_kn=2547.0,
        factored_moment_x_kn_m=64.0,
        factored_moment_y_kn_m=393.0,
    )
    return payload


@pytest.mark.parametrize("primary,alternate", [(25.0, 22.0), (22.0, 25.0)])
def test_exact_discrete_areas_two_patterns_and_four_reflections(primary, alternate):
    payload = mixed_request(primary, alternate)
    bars = kernel(payload).bars
    assert len(bars) == 16
    primary_area = math.pi * primary**2 / 4
    alternate_area = math.pi * alternate**2 / 4
    assert sum(b.area_mm2 == primary_area for b in bars) == 8
    assert sum(b.area_mm2 == alternate_area for b in bars) == 8
    assert math.fsum(b.area_mm2 for b in bars) == pytest.approx(2218 * math.pi, rel=1e-15)
    assert math.fsum(b.x_mm * b.area_mm2 for b in bars) == 0
    assert math.fsum(b.y_mm * b.area_mm2 for b in bars) == 0
    triples = {(b.x_mm, b.y_mm, b.area_mm2) for b in bars}
    for x, y, area in triples:
        assert (-x, y, area) in triples
        assert (x, -y, area) in triples
    assert (200.0, 200.0, primary_area) in triples
    assert (0.0, 200.0, primary_area) in triples
    assert (100.0, 200.0, alternate_area) in triples
    for actual, expected in zip(bars, sorted(reference_bars(payload)), strict=True):
        assert (actual.x_mm, actual.y_mm, actual.area_mm2) == pytest.approx(expected, abs=1e-12)


@pytest.mark.parametrize("primary,alternate", [(25.0, 22.0), (22.0, 25.0)])
@pytest.mark.parametrize("grade", ["Fe415", "Fe500"])
@pytest.mark.parametrize("axis", ["X", "Y"])
@pytest.mark.parametrize("x_over_depth", [0.35, 0.75, 1.0, 1.6, 4.0, math.inf])
def test_mixed_areas_match_independent_integral_in_both_strain_regimes(
    primary, alternate, grade, axis, x_over_depth
):
    payload = mixed_request(primary, alternate)
    payload["materials"]["steel_grade"] = grade
    expected = hand_state(payload, axis, 500 * x_over_depth)
    actual = kernel(payload).state(axis, 0.0 if math.isinf(x_over_depth) else 1 / x_over_depth)
    assert actual.axial_force_kn * 1000 == pytest.approx(expected[0], rel=2e-12, abs=1e-7)
    assert actual.moment_kn_m * 1e6 == pytest.approx(expected[1], rel=2e-12, abs=2e-7)


@pytest.mark.parametrize("primary,alternate", [(25.0, 22.0), (22.0, 25.0)])
@pytest.mark.parametrize("q", [0.0, 0.65, 1.0, 2.8])
def test_mixed_cage_dense_quadrature(primary, alternate, q):
    payload = mixed_request(primary, alternate)
    actual = kernel(payload).state("X", q)
    p, m = midpoint_state(payload, "X", actual.compression_edge_strain, actual.opposite_edge_strain)
    assert actual.axial_force_kn * 1000 == pytest.approx(p, abs=0.04)
    assert actual.moment_kn_m * 1e6 == pytest.approx(m, abs=12)


@pytest.mark.parametrize("primary,alternate", [(25.0, 22.0), (22.0, 25.0)])
@pytest.mark.parametrize("pu", [0.0, 1162.0, 2547.0, 4002.0])
def test_mixed_service_same_pu_roots_and_puz_independently(primary, alternate, pu):
    payload = mixed_request(primary, alternate)
    payload["factored_compression_kn"] = pu
    result = service.assess_column(payload).result
    area = 2218 * math.pi
    puz = (0.45 * 25 * (250000 - area) + 0.75 * 415 * area) / 1000
    assert result.parameters.longitudinal_area_mm2 == pytest.approx(area, rel=1e-15)
    assert result.parameters.puz_kn == pytest.approx(puz, rel=1e-15)
    for axis, capacity in (("X", result.x_capacity), ("Y", result.y_capacity)):
        x, m = independent_capacity(payload, axis, pu * 1000)
        assert capacity.state.neutral_axis_mm == pytest.approx(x, rel=1e-9)
        assert capacity.state.moment_kn_m * 1e6 == pytest.approx(m, rel=1e-9)
    assert result.inputs.model_dump() == payload
    assert result.analysis_revision == "column-interaction-mixed-cage-draft-v1"
    assert not result.verified_code_compliance


def test_cage_interpretations_are_not_an_equivalent_uniform_diameter():
    a = service.assess_column(mixed_request()).result
    b = service.assess_column(mixed_request(22.0, 25.0)).result
    assert a.parameters.longitudinal_area_mm2 == b.parameters.longitudinal_area_mm2
    assert a.parameters.puz_kn == b.parameters.puz_kn
    assert abs(a.x_capacity.state.moment_kn_m - b.x_capacity.state.moment_kn_m) > 0.1
    assert a.bars != b.bars


@pytest.mark.parametrize("nx,ny", [(2, 5), (4, 5), (5, 4), (10, 5), (5, 10)])
def test_even_face_counts_do_not_silently_make_an_asymmetric_cage(nx, ny):
    payload = mixed_request()
    payload["cage"].update(bars_per_width_face=nx, bars_per_depth_face=ny)
    with pytest.raises(InputOutOfRange, match="Invalid section input"):
        service.assess_column(payload)


@pytest.mark.parametrize("mutation", ["missing", "same", "negative", "string", "boolean"])
def test_alternate_diameter_is_required_distinct_strict_and_bounded(mutation):
    payload = mixed_request()
    if mutation == "missing":
        del payload["cage"]["alternate_bar_diameter_mm"]
    else:
        payload["cage"]["alternate_bar_diameter_mm"] = {
            "same": 25.0,
            "negative": -22.0,
            "string": "22",
            "boolean": True,
        }[mutation]
    with pytest.raises(InputOutOfRange):
        service.assess_column(payload)


def test_uniform_pattern_rejects_extraneous_alternate_and_unknown_pattern():
    payload = mixed_request()
    for arrangement in ("SYMMETRIC_RECTANGULAR_PERIMETER", "INFER_EQUIVALENT_DIAMETER"):
        payload["cage"]["arrangement"] = arrangement
        with pytest.raises(InputOutOfRange):
            service.assess_column(payload)


def test_diagonal_overlap_across_corner_is_rejected_even_when_each_face_has_clear_gaps():
    payload = mixed_request(1.0, 40.0)
    payload["geometry"] = {"width_x_mm": 150.0, "depth_y_mm": 150.0}
    payload["cage"].update(centroid_from_x_face_mm=25.0, centroid_from_y_face_mm=25.0)
    # Each face's pitch is 25 > (1+40)/2, but two adjacent-face Ø40s are only sqrt(1250) apart.
    assert 25 > (1 + 40) / 2
    assert math.hypot(25, 25) < 40
    with pytest.raises(InputOutOfRange) as caught:
        service.validate_column_assessment(payload)
    assert "clear gap" in str(caught.value.limit)


@pytest.mark.parametrize("primary,alternate", [(25.0, 8.0), (8.0, 25.0)])
def test_minimum_bar_diameter_checks_the_smallest_not_only_corner_bars(primary, alternate):
    payload = mixed_request(primary, alternate)
    payload["factored_compression_kn"] = 500.0
    result = service.assess_column(payload).result
    check = next(c for c in result.checks if c.name == "Minimum longitudinal bar diameter")
    assert check.capacity == 8.0
    assert not check.ok and result.status == "REVISE_SECTION"


def test_direct_nonconvexity_is_not_suppressed_for_mixed_cages_or_auto_switched():
    payload = mixed_request()
    run = service.assess_column(payload)
    assert run.result.status == "REVISE_SECTION"
    assert any(not curve.sampled_convex for curve in run.result.curves)
    assert run.result.inputs.method == payload["method"]
    assert any("NONCONVEX" in w.upper() for w in run.result.warnings)
    for capacity in (run.result.x_capacity, run.result.y_capacity):
        assert capacity.conservative_domain_bound_kn_m is None


def test_manual_conservative_route_preserves_raw_diagnostics_and_never_increases_capacity():
    payload = mixed_request()
    raw = service.assess_column(payload).result
    payload["method"] = "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR"
    result = service.assess_column(payload).result
    for capacity, original in zip(
        (result.x_capacity, result.y_capacity), (raw.x_capacity, raw.y_capacity), strict=True
    ):
        assert capacity.state == original.state
        assert capacity.used_moment_capacity_kn_m <= original.state.moment_kn_m
    assert result.curves == raw.curves
    assert result.inputs.cage == raw.inputs.cage


def test_reversal_rotation_and_json_reordering_do_not_change_geometry_or_same_pu_capacity():
    payload = mixed_request()
    payload["geometry"]["depth_y_mm"] = 600.0
    payload["cage"]["bars_per_depth_face"] = 7
    a = service.assess_column(payload).result
    changed = copy.deepcopy(payload)
    changed["factored_moment_x_kn_m"] *= -1
    changed["factored_moment_y_kn_m"] *= -1
    b = service.assess_column(changed).result
    assert a.load_cases == b.load_cases
    assert a.x_capacity == b.x_capacity and a.y_capacity == b.y_capacity
    changed["geometry"] = {"depth_y_mm": 500.0, "width_x_mm": 600.0}
    changed["cage"].update(bars_per_width_face=7, bars_per_depth_face=5)
    changed["lengths"].update(
        effective_length_for_x_bending_mm=4200.0, effective_length_for_y_bending_mm=4270.0
    )
    changed.update(factored_moment_x_kn_m=393.0, factored_moment_y_kn_m=64.0)
    rotated = service.assess_column(changed).result
    assert rotated.x_capacity.state.moment_kn_m == pytest.approx(
        a.y_capacity.state.moment_kn_m, rel=1e-12
    )
    assert rotated.y_capacity.state.moment_kn_m == pytest.approx(
        a.x_capacity.state.moment_kn_m, rel=1e-12
    )


@settings(max_examples=30, deadline=None, derandomize=True)
@given(nx=st.sampled_from([3, 5, 7, 9]), ny=st.sampled_from([3, 5, 7, 9]))
def test_mixed_perimeter_independent_walk_and_all_clear_gaps(nx, ny):
    payload = mixed_request()
    payload["geometry"] = {"width_x_mm": 800.0, "depth_y_mm": 900.0}
    payload["cage"].update(bars_per_width_face=nx, bars_per_depth_face=ny)
    bars = kernel(payload).bars
    assert len(bars) == 2 * (nx + ny) - 4
    for actual, expected in zip(bars, sorted(reference_bars(payload)), strict=True):
        assert (actual.x_mm, actual.y_mm, actual.area_mm2) == pytest.approx(expected, abs=1e-12)
    for a, b in combinations(bars, 2):
        radius_sum = math.sqrt(a.area_mm2 / math.pi) + math.sqrt(b.area_mm2 / math.pi)
        assert math.hypot(a.x_mm - b.x_mm, a.y_mm - b.y_mm) > radius_sum
