"""Independent column verification, boundary/refusal tests; no mocked engineering kernel."""

import json
import math
from itertools import pairwise
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from struct_ai.codes.registry import CodeRegistry
from struct_ai.design.beam_materials import FlexureData, SteelLaw
from struct_ai.design.column_interaction import SectionKernel, biaxial_alpha, cage_bars
from struct_ai.design.column_materials import ColumnConcrete, ColumnData
from struct_ai.design.column_models import ColumnAssessmentInput, ColumnAssessmentRun
from struct_ai.exceptions import InputOutOfRange, MissingCodeValue, ScopeRefusal
from struct_ai.serialization import canonical_json
from struct_ai.services import engine_service as service
from tests.column_reference import (
    column_request,
    hand_state,
    independent_capacity,
    midpoint_state,
    reference_bars,
)


def kernel(payload):
    request = ColumnAssessmentInput.model_validate(payload)
    registry = CodeRegistry.load()
    tracker = registry.new_tracker()
    return SectionKernel(
        request,
        cage_bars(request),
        ColumnConcrete.load(ColumnData(registry, tracker), request.materials.fck_n_mm2),
        SteelLaw.load(FlexureData(registry, tracker), request.materials.steel_grade),
    )


@pytest.mark.parametrize("grade", ["Fe415", "Fe500"])
@pytest.mark.parametrize("axis", ["X", "Y"])
@pytest.mark.parametrize("x_over_depth", [0.35, 0.75, 1.0, 1.6, 4.0, math.inf])
def test_six_independent_hand_points_both_regimes_and_axial_end(grade, axis, x_over_depth):
    payload = column_request()
    payload["materials"]["steel_grade"] = grade
    depth = payload["geometry"]["depth_y_mm" if axis == "X" else "width_x_mm"]
    expected = hand_state(payload, axis, depth * x_over_depth)
    actual = kernel(payload).state(axis, 0 if math.isinf(x_over_depth) else 1 / x_over_depth)
    assert actual.axial_force_kn * 1000 == pytest.approx(expected[0], rel=2e-12, abs=1e-7)
    assert actual.moment_kn_m * 1e6 == pytest.approx(expected[1], rel=2e-12, abs=1e-7)
    assert actual.concrete_force_n == pytest.approx(expected[2], rel=2e-12)
    assert actual.concrete_first_moment_n_mm == pytest.approx(expected[3], rel=2e-12)
    assert actual.compression_edge_strain == pytest.approx(expected[4], rel=2e-12)
    assert actual.opposite_edge_strain == pytest.approx(expected[5], abs=1e-15)


@pytest.mark.parametrize("axis", ["X", "Y"])
@pytest.mark.parametrize("q", [0, 0.1, 0.65, 1, 1.4, 2.8, 5])
def test_unrelated_dense_quadrature_matches_force_and_moment(axis, q):
    payload = column_request()
    actual = kernel(payload).state(axis, q)
    p, m = midpoint_state(
        payload, axis, actual.compression_edge_strain, actual.opposite_edge_strain
    )
    assert actual.axial_force_kn * 1000 == pytest.approx(p, abs=0.04)
    assert actual.moment_kn_m * 1e6 == pytest.approx(m, abs=12)


@pytest.mark.parametrize("axis", ["X", "Y"])
@pytest.mark.parametrize("load", [0, 100, 500, 1500, 2100])
def test_independent_regula_falsi_axial_inversion_and_pure_bending(axis, load):
    payload = column_request()
    k = kernel(payload)
    x, m = independent_capacity(payload, axis, load * 1000)
    actual = k.capacity(axis, load)
    assert actual.state.neutral_axis_mm == pytest.approx(x, rel=1e-9)
    assert actual.state.moment_kn_m * 1e6 == pytest.approx(m, rel=1e-9)
    assert abs(actual.axial_residual_n) <= actual.axial_numerical_tolerance_n
    assert actual.moment_bracket_width_kn_m < 1e-6
    assert actual.state.moment_kn_m * 1e6 <= m + 1e-5  # arithmetic roundoff, not a pass allowance


def test_steel_concrete_displacement_is_not_double_counted():
    k = kernel(column_request())
    actual = k.state("X", 0)
    gross = 300 * 500
    asc = 6 * math.pi * 20**2 / 4
    fs = actual.bars[0].steel_stress_n_mm2
    expected = (gross - asc) * 25 * (0.67 / 1.5) + asc * fs
    assert actual.axial_force_kn * 1000 == pytest.approx(expected, rel=1e-14)
    wrong = gross * 25 * (0.67 / 1.5) + asc * fs
    assert wrong - expected == pytest.approx(asc * 25 * (0.67 / 1.5), rel=1e-12)
    assert all(
        b.displaced_concrete_stress_n_mm2 == pytest.approx(25 * 0.67 / 1.5) for b in actual.bars
    )
    assert actual.moment_kn_m == 0
    assert actual.neutral_axis_mm is None


@pytest.mark.parametrize("nx,ny", [(2, 2), (3, 4), (4, 3), (6, 8)])
def test_cage_corner_count_symmetry_and_independent_walk(nx, ny):
    payload = column_request()
    payload["cage"].update(bars_per_width_face=nx, bars_per_depth_face=ny)
    bars = kernel(payload).bars
    reference = sorted(reference_bars(payload))
    assert len(bars) == 2 * nx + 2 * ny - 4
    assert len({(b.x_mm, b.y_mm) for b in bars}) == len(bars)
    for actual, expected in zip(bars, reference, strict=True):
        assert (actual.x_mm, actual.y_mm, actual.area_mm2) == pytest.approx(expected, abs=1e-12)
    assert math.fsum(b.x_mm for b in bars) == 0
    assert math.fsum(b.y_mm for b in bars) == 0


def test_json_geometry_order_cannot_change_independent_or_production_calculations():
    payload = column_request()
    reordered = json.loads(json.dumps(payload, sort_keys=True))
    assert list(payload["geometry"]) != list(reordered["geometry"])
    assert reference_bars(reordered) == reference_bars(payload)
    for axis, depth in (("X", 500.0), ("Y", 300.0)):
        for ratio in (0.75, 1.6, math.inf):
            assert hand_state(reordered, axis, depth * ratio) == hand_state(
                payload, axis, depth * ratio
            )
    assert service.assess_column(reordered) == service.assess_column(payload)


@pytest.mark.parametrize(
    "ratio,expected",
    [(0, 1), (0.2, 1), (0.35, 1.25), (0.5, 1.5), (0.65, 1.75), (0.8, 2), (0.95, 2)],
)
def test_biaxial_exact_endpoint_interpolation_not_secondary_rounded_line(ratio, expected):
    registry = CodeRegistry.load()
    assert biaxial_alpha(ColumnData(registry, registry.new_tracker()), ratio) == pytest.approx(
        expected, abs=1e-14
    )


def test_biaxial_load_cases_min_eccentricity_and_independent_axis_capacities():
    payload = column_request()
    payload.update(
        factored_compression_kn=1500.0, factored_moment_x_kn_m=-5.0, factored_moment_y_kn_m=10.0
    )
    run = service.assess_column(payload)
    result = run.result
    mxc = independent_capacity(payload, "X", 1500000)[1] / 1e6
    myc = independent_capacity(payload, "Y", 1500000)[1] / 1e6
    ast = 6 * math.pi * 100
    puz = (0.45 * 25 * (150000 - ast) + 0.75 * 415 * ast) / 1000
    alpha = 1 + (1500 / puz - 0.2) / 0.6
    assert result.parameters.biaxial_alpha == pytest.approx(alpha, rel=1e-14)
    assert result.parameters.minimum_eccentricity_x_mm == pytest.approx(3000 / 500 + 500 / 30)
    assert result.parameters.minimum_eccentricity_y_mm == 20
    expected = [(5, 10), (1500 * (3000 / 500 + 500 / 30) / 1000, 10), (5, 30)]
    for case, (mx, my) in zip(result.load_cases, expected, strict=True):
        assert case.moment_x_kn_m == pytest.approx(mx)
        assert case.moment_y_kn_m == pytest.approx(my)
        assert case.utilisation == pytest.approx(
            (mx / mxc) ** alpha + (my / myc) ** alpha, rel=1e-9
        )
    assert result.inputs.factored_moment_x_kn_m == -5.0
    assert result.parameters.puz_kn != pytest.approx(
        result.curves[0].pure_compression_kn, rel=0.001
    )


@pytest.mark.parametrize("sign_x,sign_y", [(-1, 1), (1, -1), (-1, -1)])
def test_symmetric_cage_reversal_keeps_capacities_but_retains_signed_actions(sign_x, sign_y):
    payload = column_request()
    before = service.assess_column(payload).result
    payload["factored_moment_x_kn_m"] *= sign_x
    payload["factored_moment_y_kn_m"] *= sign_y
    after = service.assess_column(payload).result
    assert after.x_capacity == before.x_capacity
    assert after.y_capacity == before.y_capacity
    assert after.load_cases == before.load_cases
    assert after.inputs.factored_moment_x_kn_m == 25 * sign_x
    assert after.inputs.factored_moment_y_kn_m == 15 * sign_y


def test_rotating_section_cage_lengths_and_actions_swaps_axis_capacity():
    payload = column_request()
    a = service.assess_column(payload).result
    payload["geometry"] = {"width_x_mm": 500.0, "depth_y_mm": 300.0}
    payload["cage"].update(bars_per_width_face=3, bars_per_depth_face=2)
    payload["factored_moment_x_kn_m"], payload["factored_moment_y_kn_m"] = 15.0, 25.0
    b = service.assess_column(payload).result
    assert b.x_capacity.state.moment_kn_m == pytest.approx(
        a.y_capacity.state.moment_kn_m, rel=1e-14
    )
    assert b.y_capacity.state.moment_kn_m == pytest.approx(
        a.x_capacity.state.moment_kn_m, rel=1e-14
    )
    assert b.load_cases[0].utilisation == pytest.approx(a.load_cases[0].utilisation, rel=1e-14)


@pytest.mark.parametrize("ratio", [12, 12.00001, 20])
@pytest.mark.parametrize("axis", ["X", "Y"])
def test_short_limit_is_strict_and_slender_cases_never_use_short_formula(ratio, axis):
    payload = column_request()
    payload["lengths"][f"effective_length_for_{axis.lower()}_bending_mm"] = ratio * (
        500 if axis == "X" else 300
    )
    with pytest.raises(ScopeRefusal, match="Slender") as caught:
        service.assess_column(payload)
    assert "25.1.2" in caught.value.clause
    assert caught.value.limit["both_strictly_less_than"] == 12


@pytest.mark.parametrize("factor", [1.0, 1.01, 2.0])
def test_concentric_endpoint_cannot_approve_a_minimum_eccentricity_member(factor):
    payload = column_request()
    payload.update(
        factored_compression_kn=kernel(payload).compression_endpoint_n / 1000 * factor,
        factored_moment_x_kn_m=0.0,
        factored_moment_y_kn_m=0.0,
    )
    with pytest.raises(ScopeRefusal, match="REVISE SECTION"):
        service.assess_column(payload)


def test_near_endpoint_with_zero_supplied_moments_fails_eccentricity_not_axial_magic():
    payload = column_request()
    payload.update(
        factored_compression_kn=kernel(payload).compression_endpoint_n / 1000 * 0.999,
        factored_moment_x_kn_m=0.0,
        factored_moment_y_kn_m=0.0,
    )
    result = service.assess_column(payload).result
    assert result.status == "REVISE_SECTION"
    assert result.checks[0].ok
    assert not result.checks[1].ok
    assert not result.checks[2].ok


def test_failed_longitudinal_and_moment_checks_preserved_without_resizing():
    payload = column_request()
    payload["cage"].update(bar_diameter_mm=10.0, bars_per_depth_face=2)
    payload.update(factored_compression_kn=100.0, factored_moment_x_kn_m=2000.0)
    result = service.assess_column(payload).result
    assert result.status == "REVISE_SECTION"
    assert result.inputs.model_dump() == payload
    failed = {c.name for c in result.checks if not c.ok}
    assert {
        "Minimum longitudinal steel",
        "Minimum longitudinal bar diameter",
        "Actual biaxial actions",
        "Maximum perimeter centre spacing",
    } <= failed


@pytest.mark.parametrize(
    "path,value",
    [
        (("acknowledge_unverified",), False),
        (("factored_compression_kn",), -1.0),
        (("factored_moment_x_kn_m",), float("nan")),
        (("factored_compression_kn",), "500"),
        (("geometry", "width_x_mm"), True),
        (("cage", "bars_per_width_face"), 3.0),
        (("cage", "centroid_from_x_face_mm"), 10.0),
        (("cage", "centroid_from_y_face_mm"), 250.0),
        (("cage", "bars_per_width_face"), 10),
        (("materials", "steel_curve"), "TMT"),
        (("lengths", "effective_length_reference"), " "),
        (("cage", "section_location"), "LAP_ZONE"),
    ],
)
def test_strict_inputs_reject_implicit_unsupported_or_impossible_geometry(path, value):
    payload = column_request()
    if path == ("cage", "bars_per_width_face") and value == 10:
        payload["cage"]["bar_diameter_mm"] = 40.0
    target = payload
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(InputOutOfRange) as caught:
        service.assess_column(payload)
    assert caught.value.clause and caught.value.limit


def test_unknown_fields_missing_lengths_and_constructed_models_are_revalidated():
    payload = column_request()
    with pytest.raises(InputOutOfRange):
        service.assess_column(payload | {"default_k": 1})
    del payload["lengths"]["effective_length_for_x_bending_mm"]
    with pytest.raises(InputOutOfRange):
        service.assess_column(payload)
    bad = ColumnAssessmentInput.model_construct(
        **column_request() | {"factored_compression_kn": "500"}
    )
    with pytest.raises(InputOutOfRange):
        service.assess_column(bad)


def test_current_amendment_unknown_blocks_column_calculation():
    payload = column_request() | {"source_basis": "CURRENT_AMENDED_CODE"}
    with pytest.raises(MissingCodeValue):
        service.assess_column(payload)


@pytest.mark.parametrize(
    "remove",
    [
        "columns.concrete.axial_ultimate_strain",
        "columns.biaxial.alpha_upper",
        "columns.eccentricity.minimum_mm",
    ],
)
def test_missing_datum_never_falls_back_to_recalled_value(tmp_path, remove):
    import shutil

    root = Path(__file__).resolve().parents[2] / "struct_ai/codes"
    shutil.copytree(root, tmp_path / "codes")
    path = tmp_path / "codes/is456_2000/data/columns_draft.json"
    data = json.loads(path.read_text())
    for record in data["constants"]:
        if record["key"] == remove:
            record.update(
                value=None, verification_note="TODO_VERIFY — deliberately absent test datum"
            )
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(MissingCodeValue):
        service.assess_column(column_request(), data_root=tmp_path / "codes")


def test_deterministic_hash_used_data_report_and_result_tamper_refusal():
    a = service.assess_column(column_request())
    b = service.run_column_json(json.dumps(column_request()))
    assert canonical_json(a) == canonical_json(b)
    assert not a.result.verified_code_compliance and not a.result.complete_member_design_available
    assert a.result.code_usage.unverified_count == 38
    assert all(not r.data.verified for r in a.result.code_usage.constants)
    assert a.result.code_usage.warning in service.column_report(a)
    assert a.result_hash in service.section_report(a)
    payload = a.model_dump(mode="json")
    payload["result"]["x_capacity"]["state"]["moment_kn_m"] *= 2
    with pytest.raises(InputOutOfRange):
        service.section_report(payload)
    with pytest.raises(ValidationError):
        ColumnAssessmentRun.model_validate_json(json.dumps(payload))


def test_curves_are_closed_signed_and_axially_ordered_with_exact_endpoints():
    result = service.assess_column(column_request()).result
    for curve in result.curves:
        points = curve.coordinates
        assert points[0] == points[-1]
        assert points[0].axial_force_kn == -curve.pure_tension_kn
        centre = (len(points) - 1) // 2
        assert points[centre].moment_kn_m == 0
        assert points[centre].axial_force_kn == pytest.approx(curve.pure_compression_kn, rel=1e-14)
        assert all(a.axial_force_kn <= b.axial_force_kn for a, b in pairwise(points[: centre + 1]))
        for a, b in zip(points, reversed(points), strict=True):
            assert a.axial_force_kn == b.axial_force_kn
            assert a.moment_kn_m == -b.moment_kn_m
        assert curve.convexity_checked


def test_convexity_diagnostic_reveals_real_counterexample_without_unsafe_hull():
    path = Path(__file__).resolve().parents[1] / "fixtures/column_nonconvex.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    result = service.assess_column(payload).result
    assert result.status == "REVISE_SECTION"
    assert not next(c for c in result.checks if c.name.startswith("Y curve convexity")).ok
    # Dense transition-aware verification also exposes a narrower X-axis turn.
    assert not result.curves[0].sampled_convex
    assert not result.curves[1].sampled_convex
    assert any("nonconvex" in w for w in result.warnings)
    # Independently integrated states in the full-compression region demonstrate the
    # actual turn. Do NOT change these points or convex-hull them to force an expected pass.
    triples = [hand_state(payload, "Y", 400 / q) for q in (79 / 81, 78 / 82, 77 / 83)]
    (pa, ma, *_), (pb, mb, *_), (pc, mc, *_) = triples
    turn = (mb - ma) * (pc - pb) - (pb - pa) * (mc - mb)
    assert turn < 0


@given(
    q=st.floats(min_value=0.05, max_value=6, allow_nan=False, allow_infinity=False),
    fck=st.floats(min_value=20, max_value=40, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=40, deadline=None, derandomize=True)
def test_random_states_match_independent_analytical_reference(q, fck):
    payload = column_request()
    payload["materials"]["fck_n_mm2"] = fck
    k = kernel(payload)
    actual = k.state("X", q)
    expected = hand_state(payload, "X", 500 / q)
    assert actual.axial_force_kn * 1000 == pytest.approx(expected[0], abs=1e-6)
    assert actual.moment_kn_m * 1e6 == pytest.approx(expected[1], abs=1e-4)


def test_material_data_domain_and_general_linear_strain_integration():
    k = kernel(column_request())
    concrete = k.concrete
    assert concrete.edge_strains(0) == (0.002, 0.002)
    for q in (0.01, 0.4, 0.9, 1):
        high, low = concrete.edge_strains(q)
        assert high + 0.75 * low == pytest.approx(0.0035, abs=1e-15)
    assert concrete.integrals(500, -0.001, -0.002) == (0, 0)
    for q in (-1, math.nan, math.inf):
        with pytest.raises(ValueError):
            concrete.edge_strains(q)
    for high, low in ((0.004, 0), (0.002, 0.003), (math.nan, 0)):
        with pytest.raises(ValueError):
            concrete.integrals(500, high, low)


def test_every_new_code_scalar_matches_independent_source_transcription():
    expected = {
        "concrete.in_situ_factor": 0.67,
        "concrete.partial_factor": 1.5,
        "concrete.plateau_strain": 0.002,
        "concrete.bending_ultimate_strain": 0.0035,
        "concrete.axial_ultimate_strain": 0.002,
        "concrete.least_strain_multiplier": 0.75,
        "member.short_slenderness_limit": 12,
        "member.unsupported_length_factor": 60,
        "eccentricity.unsupported_length_divisor": 500,
        "eccentricity.lateral_dimension_divisor": 30,
        "eccentricity.minimum_mm": 20,
        "biaxial.puz_concrete_factor": 0.45,
        "biaxial.puz_steel_factor": 0.75,
        "biaxial.load_ratio_lower": 0.2,
        "biaxial.load_ratio_upper": 0.8,
        "biaxial.alpha_lower": 1,
        "biaxial.alpha_upper": 2,
        "longitudinal.minimum_fraction": 0.008,
        "longitudinal.maximum_fraction": 0.06,
        "longitudinal.minimum_bar_diameter_mm": 12,
        "longitudinal.minimum_bar_count": 4,
        "longitudinal.maximum_periphery_spacing_mm": 300,
    }
    records = [r for r in CodeRegistry.load().records if ".columns." in r.identifier]
    assert {r.identifier.split(".columns.")[1]: r.data.value for r in records} == expected
    assert all(not r.data.verified and r.data.verified_by is None for r in records)
    assert all(r.data.clause and r.data.source and r.data.code_edition for r in records)
    # Explicit units are part of every record, including thresholds.
    assert all(r.data.units == ("mm" if r.identifier.endswith("_mm") else "1") for r in records)


def test_explicit_conservative_sample_checks_all_provisions_not_only_moments():
    source = Path(__file__).resolve().parents[2] / "examples/SAMPLE_column_biaxial.json"
    run = service.run_column_json(source.read_text(encoding="utf-8"))
    assert run.result.status == "DRAFT_COLUMN_CHECKS_PASS"
    assert len(run.result.checks) == 15
    assert all(c.ok for c in run.result.checks)
    assert all(c.conservative_domain_convex for c in run.result.curves)
    assert all(not c.sampled_convex for c in run.result.curves)
    assert run.result.inputs.method == "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR"
    assert run.result.inputs.cage.bars_per_width_face == 3
    assert len(run.result.bars) == 10
    assert not run.result.building_design_available
