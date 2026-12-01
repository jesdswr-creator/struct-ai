"""Independent convex restriction and fixed missed-turn regressions; not code approval."""

import copy
import json
import math
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from struct_ai.design.column_domain import conservative_domain
from struct_ai.design.column_models import ColumnAssessmentResult, InteractionCoordinate
from struct_ai.exceptions import InputOutOfRange, SolverFailure
from struct_ai.services import engine_service as service
from tests.column_reference import (
    clip_inner_polygon,
    column_request,
    hand_state,
    independent_capacity,
    polygon_capacity,
    reference_bars,
)
from tests.unit.test_column_interaction import kernel

DIRECT = "STRAIN_COMPATIBILITY_WITH_IS456_LOAD_CONTOUR"
CONSERVATIVE = "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_nonconvex_synthetic_chords_intersect_inward_not_an_inflated_convex_hull():
    raw = ((-2.0, 0.0), (-1.0, 2.0), (0.0, 1.5), (1.0, 2.0), (2.0, 0.0))
    domain = conservative_domain(
        tuple(InteractionCoordinate(axial_force_kn=p, moment_kn_m=m) for p, m in raw)
    )
    reference = clip_inner_polygon(list(raw))
    assert domain.bound(0.0) == 1.5  # a convex HULL would inflate the notch to 2
    assert domain.bound(1.0) == domain.bound(-1.0) == 1.0
    for p in (-1.9, -1.5, -1.0, -0.25, 0.0, 0.75, 1.0, 1.7, 1.9):
        assert domain.bound(p) == pytest.approx(polygon_capacity(reference, p), abs=1e-13)
    displayed = domain.display_coordinates()
    assert displayed[0] == displayed[-1]
    assert domain.axial_lower_kn == -2.0 and domain.axial_upper_kn == 2.0


@pytest.mark.parametrize("axis", ["X", "Y"])
@pytest.mark.parametrize("grade", ["Fe415", "Fe500"])
def test_actual_column_domain_matches_independent_hand_points_and_polygon_clipping(axis, grade):
    payload = column_request()
    payload["materials"]["steel_grade"] = grade
    production = kernel(payload)
    curve, domain = production.curve_and_domain(axis)
    depth = payload["geometry"]["depth_y_mm" if axis == "X" else "width_x_mm"]
    # The numerical grid is an INPUT to both constructions, not an expected answer.
    # Constitutive integration and polygon construction are independently implemented.
    pure_tension = (
        math.fsum(a for _, _, a in reference_bars(payload)) * int(grade[2:]) / 1.15 / 1000
    )
    raw = [(-pure_tension, 0.0)]
    for q in reversed(production.verification_ratios(axis)):
        p, m, *_ = hand_state(payload, axis, depth / q if q else float("inf"))
        raw.append((p / 1000, m / 1e6))
    polygon = clip_inner_polygon(raw)
    for fraction in (0.0, 0.15, 0.4, 0.7, 0.95):
        p = curve.pure_compression_kn * fraction
        assert domain.bound(p) == pytest.approx(polygon_capacity(polygon, p), rel=2e-8, abs=1e-8)
    assert curve.verification_point_count == len(raw)
    assert curve.conservative_domain_convex
    assert curve.conservative_domain_minimum_turn >= -1e-12
    assert domain.axial_lower_kn == pytest.approx(min(p for p, _ in polygon), abs=1e-7)
    assert domain.axial_upper_kn == pytest.approx(max(p for p, _ in polygon), abs=1e-7)


@pytest.mark.parametrize(
    "axis,qs",
    [
        ("X", (843 / 757, 842 / 758, 841 / 759)),
        ("Y", (854 / 746, 853 / 747, 852 / 748)),
    ],
)
def test_coarse_false_positive_is_fixed_and_retained_with_independent_negative_turn(axis, qs):
    payload = json.loads((FIXTURES / "column_coarse_sampling_counterexample.json").read_text())
    assert payload["method"] == DIRECT
    depth = payload["geometry"]["depth_y_mm" if axis == "X" else "width_x_mm"]
    (pa, ma, *_), (pb, mb, *_), (pc, mc, *_) = [hand_state(payload, axis, depth / q) for q in qs]
    # These exact triplets expose the previous plot-grid false-positive. They must
    # not be moved to a different cage or covered by an enlarged roundoff threshold.
    assert (mb - ma) * (pc - pb) - (pb - pa) * (mc - mb) < 0
    result = service.assess_column(payload).result
    assert result.status == "REVISE_SECTION"
    curve = next(c for c in result.curves if c.axis == axis)
    assert not curve.sampled_convex
    assert curve.minimum_normalised_turn < -1e-4
    assert curve.convexity_roundoff_tolerance == 1e-12
    assert curve.verification_point_count > len(curve.coordinates)
    check = next(c for c in result.checks if c.name.startswith(f"{axis} curve convexity"))
    assert not check.ok
    assert result.inputs.model_dump() == payload


@pytest.mark.parametrize(
    "fixture", ["column_nonconvex.json", "column_coarse_sampling_counterexample.json"]
)
def test_explicit_restriction_retains_raw_failure_and_independently_smaller_capacities(
    fixture,
):
    original = json.loads((FIXTURES / fixture).read_text())
    raw = service.assess_column(original).result
    restricted_input = copy.deepcopy(original) | {"method": CONSERVATIVE}
    result = service.assess_column(restricted_input).result
    assert raw.status == "REVISE_SECTION"
    assert all(not c.sampled_convex for c in raw.curves)
    assert result.curves == raw.curves  # raw geometry and diagnostics must NEVER be changed
    assert result.status == "DRAFT_COLUMN_CHECKS_PASS"
    assert len(result.checks) == 15
    assert any("RAW CURVE NONCONVEXITY" in w for w in result.warnings)
    assert not result.verified_code_compliance
    for before, after in zip(
        (raw.x_capacity, raw.y_capacity), (result.x_capacity, result.y_capacity), strict=True
    ):
        assert after.state == before.state
        assert after.used_moment_capacity_kn_m <= before.state.moment_kn_m
        assert (
            after.conservative_reduction_kn_m
            == before.state.moment_kn_m - after.used_moment_capacity_kn_m
        )
        assert after.used_moment_capacity_kn_m == min(
            after.state.moment_kn_m, after.conservative_domain_bound_kn_m
        )
        ref_m = (
            independent_capacity(
                original, after.state.axis, original["factored_compression_kn"] * 1000
            )[1]
            / 1e6
        )
        assert after.used_moment_capacity_kn_m <= ref_m + 1e-9
    for case in result.load_cases:
        expected = (
            case.moment_x_kn_m / result.x_capacity.used_moment_capacity_kn_m
        ) ** result.parameters.biaxial_alpha
        expected += (
            case.moment_y_kn_m / result.y_capacity.used_moment_capacity_kn_m
        ) ** result.parameters.biaxial_alpha
        assert case.utilisation == expected
    report = service.column_report(service.assess_column(restricted_input))
    for capacity in (result.x_capacity, result.y_capacity):
        assert f"{capacity.used_moment_capacity_kn_m:.15g}" in report
        assert f"{capacity.conservative_reduction_kn_m:.15g}" in report
    assert CONSERVATIVE in report and "NOT an IS-code factor" in report


def test_conservative_mode_cannot_erase_a_real_capacity_failure_or_be_a_default():
    payload = column_request() | {"method": CONSERVATIVE, "factored_moment_x_kn_m": 10000.0}
    result = service.assess_column(payload).result
    assert result.status == "REVISE_SECTION"
    assert not result.checks[0].ok
    assert any("never exceeds raw axial root" in c.name and c.ok for c in result.checks)
    del payload["method"]
    with pytest.raises(InputOutOfRange):
        service.assess_column(payload)
    assert service.blank_section_form("column_interaction")["method"] == ""


@pytest.mark.parametrize(
    "defect", ["method", "inflation", "reduction", "target", "axis", "false_convexity"]
)
def test_result_contract_refuses_method_and_capacity_inconsistency(defect):
    result = service.assess_column(column_request() | {"method": CONSERVATIVE}).result
    data = result.model_dump()
    if defect == "method":
        data["inputs"]["method"] = DIRECT
    elif defect == "inflation":
        data["x_capacity"]["used_moment_capacity_kn_m"] += 1
    elif defect == "reduction":
        data["x_capacity"]["conservative_reduction_kn_m"] += 1
    elif defect == "target":
        data["x_capacity"]["target_axial_force_kn"] += 1
    elif defect == "axis":
        data["x_capacity"]["state"]["axis"] = "Y"
    else:
        data["curves"][0]["conservative_domain_convex"] = False
    with pytest.raises(ValidationError):
        ColumnAssessmentResult.model_validate(data)


@given(
    fraction=st.floats(min_value=0.01, max_value=0.95, allow_nan=False, allow_infinity=False),
    fck=st.floats(min_value=20, max_value=40, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=20, deadline=None, derandomize=True)
def test_no_capacity_inflation_at_random_target_loads(fraction, fck):
    payload = column_request() | {"method": CONSERVATIVE}
    payload["materials"]["fck_n_mm2"] = fck
    payload["factored_compression_kn"] = kernel(payload).compression_endpoint_n / 1000 * fraction
    result = service.assess_column(payload).result
    for capacity in (result.x_capacity, result.y_capacity):
        assert 0 < capacity.used_moment_capacity_kn_m <= capacity.state.moment_kn_m
        independent = (
            independent_capacity(
                payload, capacity.state.axis, payload["factored_compression_kn"] * 1000
            )[1]
            / 1e6
        )
        assert capacity.used_moment_capacity_kn_m <= independent + 1e-8
    assert all(c.conservative_domain_convex for c in result.curves)


def test_unordered_domain_input_fails_not_sorted_or_repaired_silently():
    with pytest.raises(SolverFailure, match="strictly ordered"):
        conservative_domain(
            tuple(
                InteractionCoordinate(axial_force_kn=p, moment_kn_m=m)
                for p, m in ((-1.0, 0.0), (-1.0, 2.0), (1.0, 0.0))
            )
        )


@pytest.mark.parametrize("shape", [(300, 300, 2, 2), (450, 650, 4, 5), (1000, 1600, 7, 9)])
@pytest.mark.parametrize("grade", ["Fe415", "Fe500"])
def test_different_aspects_cages_and_grades_keep_root_bound_and_symmetric_domains(shape, grade):
    b, d, nx, ny = shape
    payload = column_request() | {"method": CONSERVATIVE}
    payload["geometry"] = {"width_x_mm": float(b), "depth_y_mm": float(d)}
    payload["cage"].update(bars_per_width_face=nx, bars_per_depth_face=ny)
    payload["materials"]["steel_grade"] = grade
    independent_compression = hand_state(payload, "X", float("inf"))[0] / 1000
    payload["factored_compression_kn"] = independent_compression * 0.4
    result = service.assess_column(payload).result
    for curve, capacity in zip(result.curves, (result.x_capacity, result.y_capacity), strict=True):
        assert curve.conservative_domain_convex
        points = curve.conservative_coordinates
        for a, b in zip(points, reversed(points), strict=True):
            assert a.axial_force_kn == b.axial_force_kn
            assert a.moment_kn_m == -b.moment_kn_m
        expected = (
            independent_capacity(payload, curve.axis, payload["factored_compression_kn"] * 1000)[1]
            / 1e6
        )
        assert capacity.state.moment_kn_m == pytest.approx(expected, rel=1e-9)
        assert capacity.used_moment_capacity_kn_m <= expected + 1e-8
    # Longitudinal minimum steel may legitimately fail; no expected pass is forced.
    assert (result.status == "DRAFT_COLUMN_CHECKS_PASS") == all(c.ok for c in result.checks)


@pytest.mark.parametrize(
    "raw", [(), ((-1.0, 0.0), (1.0, 0.0)), ((-1.0, 0.0), (0.0, -1.0), (1.0, 0.0))]
)
def test_degenerate_inner_domain_input_returns_typed_failure(raw):
    with pytest.raises(SolverFailure, match="positive branch"):
        conservative_domain(
            tuple(InteractionCoordinate(axial_force_kn=p, moment_kn_m=m) for p, m in raw)
        )
