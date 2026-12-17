"""Independent rational/hand and boundary checks for the LIMITED amended-source components."""

import copy
import json
import math
import random
import shutil
from pathlib import Path

import pytest
from pydantic import ValidationError

from struct_ai.checks import CheckResult
from struct_ai.codes.registry import CodeRegistry
from struct_ai.design.ductile_models import DuctileCheck
from struct_ai.exceptions import CodeDataError, InputOutOfRange, MissingCodeValue, ScopeRefusal
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.ductile_reference import (
    FACTORIES,
    beam_input,
    beam_reference,
    column_input,
    column_reference,
    joint_input,
    joint_reference,
    steel,
)

ROOT = Path(__file__).resolve().parents[2]
REFERENCES = {
    "DUCTILE_BEAM": beam_reference,
    "DUCTILE_COLUMN": column_reference,
    "DUCTILE_JOINT": joint_reference,
}


def quantities(run):
    return {q.name: q.value for q in run.result.quantities}


def checks(run):
    return {c.name: c for c in run.result.checks}


def set_path(payload, path, value):
    parts = path.split(".")
    parent = payload
    for part in parts[:-1]:
        parent = parent[part]
    parent[parts[-1]] = value


@pytest.mark.parametrize("operation", FACTORIES)
def test_independent_reference_and_deterministic_complete_trace(operation):
    payload = FACTORIES[operation]()
    before = copy.deepcopy(payload)
    first = service.assess_ductile_checks(payload)
    assert first == service.assess_ductile_checks(payload)
    assert first == service.run_ductile_checks_json(json.dumps(payload))
    assert first == service.validate_section_run(json.loads(first.model_dump_json()))
    assert payload == before
    assert quantities(first)
    for key, value in REFERENCES[operation](payload).items():
        assert quantities(first)[key] == pytest.approx(value, rel=2e-14, abs=1e-12), key
    assert all(isinstance(c, CheckResult) for c in first.result.checks)
    assert first.result.status == "DRAFT_DUCTILE_SUBCHECKS_PASS"
    assert not first.result.complete_member_design_available
    assert not first.result.verified_code_compliance
    assert not first.result.building_design_available
    assert first.result_hash == content_hash(first.result)
    report = service.section_report(first)
    for text in (
        "NOT complete M4",
        "LT check FAILS at equality",
        "UNVERIFIED CODE CONSTANTS USED",
        "EXTERNAL",
        first.result_hash,
        first.result.code_usage.data_digest,
    ):
        assert text in report
    assert len(first.result.code_usage.constants) == first.result.code_usage.unverified_count
    for c in first.result.checks:
        assert c.name in report and c.clause in report
        assert c.ok == (c.demand < c.capacity if c.comparison == "LT" else c.demand <= c.capacity)


@pytest.mark.parametrize("comparison,ok", [("LE", True), ("LT", False)])
def test_strict_equality_is_explicit_without_modifying_ratio_or_old_shape(comparison, ok):
    base = dict(
        name="strictness",
        clause="source test",
        units="kN",
        demand=8.0,
        capacity=8.0,
        ratio=1.0,
        ok=True,
    )
    assert CheckResult(**base).ok
    assert "comparison" not in CheckResult(**base).model_dump()
    c = DuctileCheck(**(base | {"ok": ok}), comparison=comparison)
    assert c.ratio == 1 and c.ok == ok
    assert DuctileCheck.model_validate_json(c.model_dump_json()) == c
    with pytest.raises(ValidationError, match="without a passing tolerance"):
        DuctileCheck(**(base | {"ok": not ok}), comparison=comparison)


def test_literal_asymmetric_sway_hand_values_are_not_the_old_same_sign_equations():
    run = service.assess_ductile_checks(beam_input())
    q = quantities(run)
    expected = {
        "factored_gravity_a": 60.0,
        "factored_gravity_b": 78.0,
        "right_hinge_shear": 126.0,
        "left_hinge_shear": 133.0,
        "right_a": -66.0,
        "right_b": 204.0,
        "left_a": 193.0,
        "left_b": -55.0,
        "end_a_shear_envelope": 193.0,
        "end_b_shear_envelope": 204.0,
        "whole_span_shear_bound": 204.0,
        "gross_section_area": 150000.0,
        "minimum_face_area_gross_basis": 360.0,
        "maximum_face_area_gross_basis": 3750.0,
        "required_close_length_each_end": 920.0,
        "maximum_end_link_spacing": 100.0,
        "maximum_remaining_link_spacing": 225.0,
    }
    for key, value in expected.items():
        assert q[key] == pytest.approx(value, abs=1e-12)
    assert q["minimum_face_area_gross_basis"] != 324  # bd would understate the sourced bD basis.
    assert q["required_close_length_each_end"] != 900  # 2*d_min would under-confine this input.
    for region in ("end_a", "end_b", "remaining"):
        assert checks(run)[region + " link-only shear"].demand == 204
        assert checks(run)[region + " link-only shear"].comparison == "LT"


@pytest.mark.parametrize("seed", range(20))
def test_independent_equilibrium_for_asymmetric_end_strengths_and_actions(seed):
    rng = random.Random(seed)
    p = beam_input()
    for key in (
        "a_sagging_capacity_kn_m",
        "a_hogging_capacity_kn_m",
        "b_sagging_capacity_kn_m",
        "b_hogging_capacity_kn_m",
    ):
        p["actions"][key] = rng.uniform(20, 1500)
    for key in (
        "dead_reaction_a_kn",
        "live_reaction_a_kn",
        "dead_reaction_b_kn",
        "live_reaction_b_kn",
    ):
        p["actions"][key] = rng.uniform(0, 150)
    p["geometry"]["clear_span_mm"] = rng.uniform(4000, 9000)
    p["concrete_grade"] = rng.choice(["M25", "M30", "M35", "M40"])
    p["longitudinal_steel"] = steel(rng.choice(["Fe415", "Fe500", "Fe550"]))
    q = quantities(service.assess_ductile_checks(p))
    for key, expected in beam_reference(p).items():
        assert q[key] == pytest.approx(expected, rel=2e-14, abs=1e-12), key


def test_external_interior_linear_peak_is_not_ignored_inside_either_end_zone():
    p = beam_input()
    p["actions"]["linear_shear_envelope_anywhere_kn"] = 300.0
    r = service.assess_ductile_checks(p)
    for region in ("end_a", "end_b", "remaining"):
        c = checks(r)[region + " link-only shear"]
        assert c.demand == 300 and not c.ok
    assert quantities(r)["end_a_shear_envelope"] == 193
    assert quantities(r)["end_b_shear_envelope"] == 204


@pytest.mark.parametrize("direction,expected", [(-math.inf, True), (0.0, False), (math.inf, False)])
def test_beam_shear_strict_equality_and_neighbours(direction, expected):
    p = beam_input()
    capacity = quantities(service.assess_ductile_checks(p))["end_a_link_only_shear_capacity"]
    p["actions"]["linear_shear_envelope_anywhere_kn"] = (
        capacity if direction == 0 else math.nextafter(capacity, direction)
    )
    r = service.assess_ductile_checks(p)
    for region in ("end_a", "end_b", "remaining"):
        c = checks(r)[region + " link-only shear"]
        assert c.ok == expected
        if direction == 0:
            assert c.ratio == 1 and c.demand == c.capacity
    assert (r.result.status == "DRAFT_DUCTILE_SUBCHECKS_PASS") == expected


@pytest.mark.parametrize(
    "field,limit,check",
    [
        ("links.end_a_spacing_mm", 100.0, "End A close-link spacing"),
        ("links.first_link_a_mm", 50.0, "End A first-link distance"),
        ("links.remaining_spacing_mm", 225.0, "Remaining link spacing"),
    ],
)
def test_beam_inclusive_spacing_exact_limit_and_next_float_failure(field, limit, check):
    p = beam_input()
    set_path(p, field, limit)
    assert checks(service.assess_ductile_checks(p))[check].ok
    set_path(p, field, math.nextafter(limit, math.inf))
    c = checks(service.assess_ductile_checks(p))[check]
    assert not c.ok and c.demand > c.capacity


def test_amended_6db_smallest_bar_spacing_and_minimum_vs_maximum_effective_depth():
    p = beam_input()
    for key in ("end_a_bars", "end_b_bars", "minimum_bars_along_span", "maximum_bars_along_span"):
        p[key]["bottom_diameter_mm"] = 12.0
    r = service.assess_ductile_checks(p)
    assert quantities(r)["maximum_end_link_spacing"] == 72
    assert not checks(r)["End A close-link spacing"].ok  # old 8db=96 is NOT used.
    p["links"]["provided_close_length_a_mm"] = 900.0
    r = service.assess_ductile_checks(p)
    assert checks(r)["End A close-link length"].demand == 920
    assert not checks(r)["End A close-link length"].ok


@pytest.mark.parametrize("grade", ["Fe415", "Fe500", "Fe550"])
def test_beam_shear_grade_ceiling_is_explicit_and_measured_overstrength_is_not_credited(grade):
    p = beam_input()
    p["transverse_steel"] = steel(grade)
    r = service.assess_ductile_checks(p)
    q = quantities(r)
    assert q["transverse_steel_nominal_yield"] == {"Fe415": 415, "Fe500": 500, "Fe550": 550}[grade]
    assert q["link_credited_yield"] == 415
    assert q["link_design_stress"] == pytest.approx(361.05)
    assert q["end_a_link_only_shear_capacity"] == pytest.approx(
        361.05 * 50 * math.pi * 450 / 100000
    )


@pytest.mark.parametrize("angle", [90.0, 134.999, 135.0, 135.001, 180.0])
def test_closed_hoop_angle_is_exact_not_unjustified_greater_than_permission(angle):
    p = beam_input()
    p["links"]["hook_angle_degrees"] = angle
    cs = checks(service.assess_ductile_checks(p))
    assert cs["Closed-link hook angle / lower bound"].ok == (angle >= 135)
    assert cs["Closed-link hook angle / upper bound"].ok == (angle <= 135)


@pytest.mark.parametrize(
    "bar,tail,ok",
    [(8.0, 75.0, True), (8.0, 74.999, False), (10.0, 80.0, True), (10.0, 79.999, False)],
)
def test_amended_closed_hook_tail_maximum_of_8db_and_75(bar, tail, ok):
    p = beam_input()
    p["links"].update(diameter_mm=bar, hook_tail_mm=tail)
    c = checks(service.assess_ductile_checks(p))["Closed-link hook tail"]
    assert c.demand == max(8 * bar, 75) and c.ok == ok


def test_global_bar_envelopes_control_minimum_maximum_and_continuity_not_just_end_sections():
    p = beam_input()
    p["minimum_bars_along_span"]["top_count"] = 1
    p["maximum_bars_along_span"]["bottom_count"] = 13
    c = checks(service.assess_ductile_checks(p))
    for name in (
        "top full-length minimum count",
        "top minimum longitudinal area",
        "top minimum continuity area",
        "bottom maximum longitudinal area",
    ):
        assert not c[name].ok
    assert c["top minimum continuity area"].demand == pytest.approx(150 * math.pi)


def test_column_literal_one_bar_confinement_hand_reference():
    r = service.assess_ductile_checks(column_input())
    q = quantities(r)
    # Reduced exact fractions: 0.18*50*300*25/415*(16/9-1) = 10500/83.
    assert q["confinement_area_core_ratio_branch"] == pytest.approx(10500 / 83, rel=1e-14)
    assert q["confinement_area_minimum_branch"] == pytest.approx(3750 / 83, rel=1e-14)
    assert q["provided_single_link_bar_area"] == 64 * math.pi
    assert q["minimum_special_end_length"] == 500
    assert q["special_spacing_limit"] == 120
    assert q["seismic_axial_capacity_limit"] == 1600
    p = column_input()
    p["links"]["diameter_mm"] = 10.0
    c = checks(service.assess_ductile_checks(p))
    assert not c["Confinement area / core-ratio branch"].ok
    assert c["Confinement area / core-ratio branch"].capacity == 25 * math.pi
    assert (
        2 * c["Confinement area / core-ratio branch"].capacity
        > c["Confinement area / core-ratio branch"].demand
    )
    # Incorrectly multiplying the provided single-bar area by two would falsely pass.


@pytest.mark.parametrize("core,h", [(300.0, 300.0), (360.0, 240.0), (380.0, 200.0)])
@pytest.mark.parametrize("grade", ["Fe415", "Fe500", "Fe550"])
def test_both_confinement_branches_and_nominal_not_measured_grade(core, h, grade):
    p = column_input()
    p["geometry"].update(
        core_outer_width_mm=core,
        core_outer_depth_mm=core,
        effective_link_dimension_mm=h,
        crossties_or_overlapping_links_present=core != 300,
    )
    p["transverse_steel"] = steel(grade)
    q = quantities(service.assess_ductile_checks(p))
    for name, expected in column_reference(p).items():
        assert q[name] == pytest.approx(expected, rel=2e-14)
    if core == 380:
        assert q["confinement_area_minimum_branch"] > q["confinement_area_core_ratio_branch"]


def test_amendment_replacement_not_unamended_quarter_dimension_or_100mm():
    p = column_input()
    p["links"].update(special_spacing_mm=120.0, diameter_mm=20.0, hook_tail_mm=160.0)
    r = service.assess_ductile_checks(p)
    c = checks(r)["Special confinement spacing"]
    assert c.capacity == 120.0 and c.ok
    assert p["links"]["special_spacing_mm"] > p["geometry"]["width_x_mm"] / 4
    p["links"]["special_spacing_mm"] = math.nextafter(120.0, math.inf)
    assert not checks(service.assess_ductile_checks(p))["Special confinement spacing"].ok


@pytest.mark.parametrize("longitudinal,minimum", [(32.0, 8.0), (32.00000000000001, 10.0)])
def test_link_diameter_exact_branch_boundary(longitudinal, minimum):
    p = column_input()
    p["largest_column_longitudinal_bar_mm"] = longitudinal
    assert checks(service.assess_ductile_checks(p))["Column link diameter"].demand == minimum


@pytest.mark.parametrize("trigger", ["inflection", "stiffness"])
def test_full_height_requirement_does_not_approve_a_gap(trigger):
    p = column_input()
    if trigger == "inflection":
        p["inflection_within_middle_half_all_cases_declared"] = False
    else:
        p["significant_stiffness_variation_present"] = True
    r = service.assess_ductile_checks(p)
    assert not checks(r)["Full-height special confinement coverage"].ok
    assert quantities(r)["full_height_required"] == 1
    p["links"].update(special_length_top_mm=2400.0, ordinary_spacing_mm=None)
    r = service.assess_ductile_checks(p)
    assert checks(r)["Full-height special confinement coverage"].ok
    assert "Ordinary link spacing" not in checks(r)
    assert "ordinary_spacing_limit" not in quantities(r)
    assert not any(
        x.identifier.endswith("ordinary_spacing_dimension_fraction")
        for x in r.result.code_usage.constants
    )


def test_footing_extension_is_conditional_and_not_automatically_assumed():
    p = column_input()
    p["provided_footing_extension_mm"] = math.nextafter(300.0, 0.0)
    assert not checks(service.assess_ductile_checks(p))["Confinement extension into footing"].ok
    p.update(terminates_in_footing=False, provided_footing_extension_mm=None)
    r = service.assess_ductile_checks(p)
    assert "Confinement extension into footing" not in checks(r)
    assert not any(
        x.identifier.endswith("footing_extension_min") for x in r.result.code_usage.constants
    )


@pytest.mark.parametrize(
    "classification,k", [("FOUR_FACES", 1.5), ("THREE_FACES", 1.2), ("OTHER", 1.0)]
)
@pytest.mark.parametrize("grade", ["M25", "M30", "M35", "M40"])
def test_amended_joint_strength_is_stress_then_area_not_area_twice(classification, k, grade):
    p = joint_input()
    p.update(confinement_classification=classification, concrete_grade=grade)
    r = service.assess_ductile_checks(p)
    for name, expected in joint_reference(p).items():
        assert quantities(r)[name] == pytest.approx(expected, rel=2e-14)
    assert quantities(r)["joint_concrete_shear_strength"] == k * math.sqrt(int(grade[1:]))
    assert quantities(r)["x_positive_signed_joint_shear"] == 700  # not multiplied again by 1.25
    assert quantities(r)["y_negative_signed_joint_shear"] == -850


@pytest.mark.parametrize("direction", ["x_positive", "x_negative", "y_positive", "y_negative"])
def test_scwb_each_sense_uses_supplied_axial_envelope_minima_and_retains_failure(direction):
    p = joint_input()
    p[direction]["column_above_min_capacity_kn_m"] = 50.0
    r = service.assess_ductile_checks(p)
    failed = [c for c in r.result.checks if not c.ok]
    assert len(failed) == 1 and failed[0].name == direction + " strong-column weak-beam"
    assert r.result.status == "REVISE_SECTION"
    assert "No automatic gravity-column reassignment" in service.section_report(r)


def test_scwb_exact_1_point_4_is_inclusive_and_does_not_use_1_point_25_factor():
    p = joint_input()
    p["x_positive"].update(
        column_above_min_capacity_kn_m=406.0, column_below_min_capacity_kn_m=406.0
    )
    r = service.assess_ductile_checks(p)
    c = checks(r)["x_positive strong-column weak-beam"]
    assert c.demand == c.capacity == 812 and c.ok and c.comparison == "LE"
    p["x_positive"]["column_above_min_capacity_kn_m"] = 405.99
    assert not checks(service.assess_ductile_checks(p))["x_positive strong-column weak-beam"].ok


@pytest.mark.parametrize("sign", [-1, 1])
@pytest.mark.parametrize("step,passes", [(-math.inf, True), (0, False), (math.inf, False)])
def test_joint_shear_strict_capacity_equality_and_one_ulp_neighbours_in_both_senses(
    sign, step, passes
):
    p = joint_input()
    value = 1125.0 if step == 0 else math.nextafter(1125.0, step)
    p["x_positive"]["horizontal_joint_shear_kn"] = sign * value
    c = checks(service.assess_ductile_checks(p))["x_positive joint shear"]
    assert c.capacity == 1125.0 and c.demand == value and c.ok == passes
    assert c.comparison == "LT"
    if step == 0:
        assert c.ratio == 1.0


@pytest.mark.parametrize(
    "field,bound,minimum,name",
    [
        ("actual_proof_stress_n_mm2", 500.0, True, "minimum proof stress"),
        ("actual_proof_stress_n_mm2", 600.0, False, "maximum actual proof stress"),
        ("actual_ultimate_stress_n_mm2", 575.0, True, "minimum ultimate stress"),
        ("actual_ultimate_stress_n_mm2", 625.0, False, "maximum ultimate stress"),
        ("elongation_percent", 14.5, True, "minimum elongation"),
    ],
)
def test_amended_material_bounds_are_inclusive_and_not_only_lower_ratio_check(
    field, bound, minimum, name
):
    p = beam_input()
    p["longitudinal_steel"].update(
        actual_proof_stress_n_mm2=500.0, actual_ultimate_stress_n_mm2=600.0
    )
    p["longitudinal_steel"][field] = bound
    c = checks(service.assess_ductile_checks(p))["longitudinal_steel / " + name]
    assert c.ok
    p["longitudinal_steel"][field] = math.nextafter(bound, -math.inf if minimum else math.inf)
    assert not checks(service.assess_ductile_checks(p))["longitudinal_steel / " + name].ok


@pytest.mark.parametrize("operation", FACTORIES)
def test_current_amended_coverage_is_still_missing_and_does_not_invent_verification(operation):
    p = FACTORIES[operation]()
    p["source_basis"] = "CURRENT_AMENDED_CODE"
    with pytest.raises(MissingCodeValue) as caught:
        service.assess_ductile_checks(p)
    assert "TODO_VERIFY" in caught.value.clause and caught.value.value is None


def test_automatic_joint_area_is_explicitly_blocked():
    p = joint_input()
    p["request_effective_width_derivation"] = True
    with pytest.raises(MissingCodeValue, match="derived_effective_width"):
        service.assess_ductile_checks(p)


@pytest.mark.parametrize(
    "factory,field",
    [
        (beam_input, "no_splices_or_construction_joints_declared"),
        (beam_input, "potential_hinges_only_at_ends_declared"),
        (beam_input, "bar_count_envelopes_and_uniform_face_diameters_declared"),
        (beam_input, "actions.all_gravity_loads_downward_declared"),
        (beam_input, "actions.capacities_match_supplied_bars_declared"),
        (beam_input, "links.closed_vertical_links_and_core_anchorage_declared"),
        (beam_input, "longitudinal_steel.is1786_conformity_declared"),
        (column_input, "geometry.all_longitudinal_bars_restrained_and_hooks_anchored_declared"),
        (column_input, "links.shear_checked_at_all_selected_spacings_declared"),
        (column_input, "links.no_construction_joints_in_special_zones_declared"),
        (column_input, "all_splices_absent_declared"),
        (joint_input, "all_factored_axial_combinations_enveloped_declared"),
        (joint_input, "beam_nominal_capacities_not_reduced_declared"),
        (joint_input, "joint_shear_overstrength_basis_declared"),
        (joint_input, "effective_area_and_confinement_classification_declared"),
        (joint_input, "beam_column_opposing_moment_senses_declared"),
    ],
)
def test_external_confirmations_are_never_assumed(factory, field):
    p = factory()
    set_path(p, field, False)
    with pytest.raises(ScopeRefusal) as caught:
        service.assess_ductile_checks(p)
    assert caught.value.clause and caught.value.value and caught.value.limit


@pytest.mark.parametrize(
    "factory,field,value",
    [
        (beam_input, "geometry.support_width_a_mm", 250.0),
        (column_input, "supported_or_supporting_discontinued_stiff_member", True),
        (joint_input, "joint_shear_tensile_stress_factor", 1.0),
    ],
)
def test_unimplemented_or_incompatible_scope_refuses_instead_of_substituting(factory, field, value):
    p = factory()
    set_path(p, field, value)
    with pytest.raises(ScopeRefusal):
        service.assess_ductile_checks(p)


@pytest.mark.parametrize(
    "factory,field,value",
    [
        (beam_input, "geometry.maximum_effective_depth_mm", 440.0),
        (beam_input, "geometry.maximum_effective_depth_mm", 500.0),
        (beam_input, "actions.linear_shear_envelope_anywhere_kn", 159.0),
        (beam_input, "end_a_bars.top_diameter_mm", 22.0),
        (beam_input, "minimum_bars_along_span.top_count", 6),
        (beam_input, "maximum_bars_along_span.top_count", 5),
        (beam_input, "links.remaining_spacing_mm", None),
        (column_input, "geometry.core_outer_depth_mm", 400.0),
        (column_input, "geometry.effective_link_dimension_mm", 200.0),
        (column_input, "links.special_length_top_mm", 3001.0),
        (column_input, "smallest_column_longitudinal_bar_mm", 26.0),
        (column_input, "terminates_in_footing", False),
        (column_input, "links.ordinary_spacing_mm", None),
        (joint_input, "effective_joint_area_x_mm2", 200001.0),
        (joint_input, "x_positive.beam_left_nominal_capacity_kn_m", 0.0),
    ],
)
def test_contradictory_geometry_envelopes_and_applicability_are_rejected(factory, field, value):
    p = factory()
    set_path(p, field, value)
    with pytest.raises(InputOutOfRange):
        service.assess_ductile_checks(p)


def test_beam_covered_whole_span_has_explicit_null_remaining_region_not_unused_values():
    p = beam_input()
    p["links"].update(provided_close_length_a_mm=3000.0, provided_close_length_b_mm=3000.0)
    with pytest.raises(InputOutOfRange):
        service.assess_ductile_checks(p)
    p["links"]["remaining_spacing_mm"] = None
    r = service.assess_ductile_checks(p)
    assert "remaining link-only shear" not in checks(r)
    assert "maximum_remaining_link_spacing" not in quantities(r)


@pytest.mark.parametrize("bad", [None, [], {}, {"operation": "BUILDING"}, {"operation": []}])
def test_unknown_incomplete_operations_never_fall_back(bad):
    with pytest.raises(InputOutOfRange):
        service.assess_ductile_checks(bad)


@pytest.mark.parametrize("bad", [True, "10", math.nan, math.inf, -1.0, 0.0])
def test_numeric_domain_strict_no_coercion_clamp_or_nonfinite_acceptance(bad):
    p = beam_input()
    p["links"]["diameter_mm"] = bad
    with pytest.raises(InputOutOfRange):
        service.assess_ductile_checks(p)


@pytest.mark.parametrize("operation", FACTORIES)
def test_missing_manual_acknowledgement_and_constructed_model_revalidate(operation):
    p = FACTORIES[operation]()
    r = service.validate_ductile_checks(p)
    with pytest.raises(InputOutOfRange):
        service.assess_ductile_checks(r.model_copy(update={"acknowledge_unverified": False}))
    with pytest.raises(InputOutOfRange):
        service.assess_ductile_checks(r.model_copy(update={"concrete_grade": "M20"}))
    p["unexpected"] = 1
    with pytest.raises(InputOutOfRange):
        service.assess_ductile_checks(p)


def test_strict_json_ingress_duplicate_and_nonfinite_fields_are_rejected():
    for text in (
        '{"operation":"DUCTILE_BEAM","operation":"DUCTILE_COLUMN"}',
        '{"operation":"DUCTILE_BEAM","load":NaN}',
        "[]",
    ):
        with pytest.raises(InputOutOfRange):
            service.run_ductile_checks_json(text)


@pytest.mark.parametrize("operation", FACTORIES)
def test_tampered_results_and_forged_verdicts_are_not_rendered(operation):
    r = service.assess_ductile_checks(FACTORIES[operation]())
    payload = r.model_dump(mode="json")
    payload["result"]["quantities"][0]["value"] += 1
    with pytest.raises(InputOutOfRange):
        service.section_report(payload)
    payload = r.model_dump(mode="json")
    payload["result"]["checks"][0]["ok"] = False
    payload["result_hash"] = content_hash(payload["result"])
    with pytest.raises(InputOutOfRange):
        service.section_report(payload)


def mutate_data(tmp_path, key, changes):
    root = tmp_path / "codes"
    shutil.copytree(ROOT / "struct_ai/codes", root, ignore=shutil.ignore_patterns("__pycache__"))
    path = root / "is13920_2016/data/ductile_draft.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    record = next(r for r in doc["constants"] if r["key"] == "ductile." + key)
    record.update(changes)
    if record["value"] is None:
        record["verification_note"] += " TODO_VERIFY missing test data"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return root


@pytest.mark.parametrize(
    "factory,key",
    [
        (beam_input, "beam.end_spacing_bar_factor"),
        (beam_input, "steel.ultimate_to_proof_max"),
        (column_input, "column.confinement_area_floor_coefficient"),
        (joint_input, "joint.scwb_factor"),
    ],
)
@pytest.mark.parametrize(
    "changes,error",
    [
        ({"value": None}, MissingCodeValue),
        ({"value": -1.0}, CodeDataError),
        ({"units": "wrong"}, CodeDataError),
    ],
)
def test_missing_invalid_or_wrong_unit_data_never_uses_a_recalled_constant(
    tmp_path, factory, key, changes, error
):
    root = mutate_data(tmp_path, key, changes)
    with pytest.raises(error):
        service.assess_ductile_checks(factory(), data_root=root)


def test_material_ratio_reversed_catalogue_fails_not_clamps(tmp_path):
    root = mutate_data(tmp_path, "steel.ultimate_to_proof_min", {"value": 1.3})
    with pytest.raises(CodeDataError, match="reversed"):
        service.assess_ductile_checks(beam_input(), data_root=root)


def test_normative_spacing_comes_from_record_and_hash_tracks_data_revision(tmp_path):
    p = beam_input()
    old = service.assess_ductile_checks(p)
    root = mutate_data(tmp_path, "beam.end_spacing_max", {"value": 90.0})
    new = service.assess_ductile_checks(p, data_root=root)
    assert quantities(new)["maximum_end_link_spacing"] == 90
    assert new.result_hash != old.result_hash
    assert new.result.code_usage.data_digest != old.result.code_usage.data_digest
    assert not checks(new)["End A close-link spacing"].ok


def test_used_records_have_complete_source_provenance_and_no_null_or_current_claim():
    registry = CodeRegistry.load()
    numeric = [
        r
        for r in registry.records
        if r.identifier.startswith("is13920_2016.ductile.") and r.data.value is not None
    ]
    assert len(numeric) >= 49
    for r in numeric:
        d = r.data
        assert not d.verified and d.verified_by is None
        assert d.clause.startswith("IS 13920:2016") and d.units
        assert "Amendment 1:2017 and Amendment 2:2020" in d.code_edition
        assert "archive.org" in d.source and "No controlled-current-edition" in d.verification_note
    for factory in FACTORIES.values():
        r = service.assess_ductile_checks(factory())
        assert all(c.data.value is not None for c in r.result.code_usage.constants)
        assert r.result.code_usage.warning in r.result.warnings
        assert "CURRENT_AMENDED_CODE" not in r.result.inputs.source_basis


def test_automatic_cross_tie_h_is_a_missing_route_not_an_averaged_pitch():
    p = column_input()
    p["geometry"]["request_effective_link_h_derivation"] = True
    with pytest.raises(MissingCodeValue, match="derived_effective_link_h"):
        service.assess_ductile_checks(p)


def test_no_cross_tie_cannot_silently_shorten_a_large_hoop():
    p = column_input()
    p["geometry"].update(
        core_outer_width_mm=310.0,
        core_outer_depth_mm=310.0,
        effective_link_dimension_mm=310.0,
    )
    with pytest.raises(ScopeRefusal, match="cross-ties") as refusal:
        service.assess_ductile_checks(p)
    assert "software's scope" in str(refusal.value)
    assert "Figure 10" in str(refusal.value)
    assert refusal.value.limit == {"software_maximum_outer_side_without_cross_ties_mm": 300}


@pytest.mark.parametrize(
    "sample",
    [
        "EQ26_T13_B2001_0250_NEG",
        "EQ26_T18_HOGGING",
        "EQ26_T27_C12_A_CONSERVATIVE",
        "EQ26_T27_C12_B_CONSERVATIVE",
    ],
)
def test_eq26_archived_failures_and_every_nonmetadata_value_remain_identical(sample):
    path = ROOT / "docs/evidence/eq26" / (sample + ".json")
    raw = path.read_bytes()
    archived = service.validate_section_run(json.loads(raw))
    operation = archived.result.inputs.operation
    route = {
        "DESIGN": service.design_beam_flexure,
        "ASSESS": service.assess_beam_flexure,
        "COLUMN_INTERACTION": service.assess_column,
    }[operation]
    current = route(archived.result.inputs)
    a, b = archived.result.model_dump(), current.result.model_dump()
    assert a["code_usage"].pop("data_digest") != b["code_usage"].pop("data_digest")
    assert a == b
    assert current.result_hash != archived.result_hash
    assert path.read_bytes() == raw
    if sample != "EQ26_T13_B2001_0250_NEG":
        assert current.result.status == "REVISE_SECTION"


def test_base_is456_ordinary_tie_300mm_limit_is_not_lost_in_large_columns():
    p = column_input()
    p["geometry"].update(
        width_x_mm=1000.0,
        depth_y_mm=1000.0,
        clear_height_mm=4500.0,
        core_outer_width_mm=900.0,
        core_outer_depth_mm=900.0,
        crossties_or_overlapping_links_present=True,
    )
    p["links"].update(
        ordinary_spacing_mm=400.0, special_length_top_mm=1000.0, special_length_bottom_mm=1000.0
    )
    c = checks(service.assess_ductile_checks(p))["Ordinary link spacing"]
    assert c.capacity == 300.0 and not c.ok


def test_base_is456_tie_diameter_quarter_largest_bar_applies_above_40mm():
    p = column_input()
    p["largest_column_longitudinal_bar_mm"] = 50.0
    p["links"]["diameter_mm"] = 10.0
    c = checks(service.assess_ductile_checks(p))["Column base lateral-tie diameter"]
    assert c.demand == 12.5 and not c.ok


def test_beam_compression_bar_restraint_cannot_ignore_base_tie_pitch():
    p = beam_input()
    p["geometry"].update(
        overall_depth_mm=900.0, minimum_effective_depth_mm=800.0, maximum_effective_depth_mm=850.0
    )
    p["links"].update(
        remaining_spacing_mm=200.0,
        provided_close_length_a_mm=1800.0,
        provided_close_length_b_mm=1800.0,
    )
    for key in ("end_a_bars", "end_b_bars", "minimum_bars_along_span", "maximum_bars_along_span"):
        p[key]["bottom_diameter_mm"] = 12.0
    c = checks(service.assess_ductile_checks(p))["remaining compression-bar tie spacing"]
    assert c.capacity == 192.0 and not c.ok
