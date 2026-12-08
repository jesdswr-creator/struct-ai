"""Independent statics/material checks, boundary failures and honest bounded footing results."""

from __future__ import annotations

import copy
import json
import math
import shutil
from fractions import Fraction as F
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from struct_ai.codes.registry import CodeRegistry
from struct_ai.exceptions import CodeDataError, InputOutOfRange, MissingCodeValue, ScopeRefusal
from struct_ai.services import engine_service as service
from tests.footing_reference import axial_pad, integrated_required_area


def quantities(result):
    return {q.name: q.value for q in result.quantities}


def checks(result):
    return {c.name: c for c in result.checks}


def test_public_service_has_real_deterministic_footing_not_placeholder():
    run = service.calculate_footing(axial_pad())
    assert run == service.calculate_footing(axial_pad())
    assert run == service.run_footing_json(json.dumps(axial_pad()))
    assert run == service.validate_section_run(run.model_dump(mode="json"))
    assert run.result.kind == "DRAFT_SQUARE_FOOTING_CHECKS"
    assert run.result.status == "DRAFT_FOOTING_SUBCHECKS_PASS"
    assert not run.result.building_design_available
    assert not run.result.complete_member_design_available
    assert not run.result.verified_code_compliance


def test_independent_equilibrium_with_real_weights_not_ten_percent_or_printed_typo():
    result = service.calculate_footing(axial_pad()).result
    q = quantities(result)
    area, thickness, above = F(26, 10) ** 2, F(61, 100), F(39, 100)
    weight = area * thickness * 25
    backfill = (area - F(4, 10) ** 2) * above * 20
    total = 1500 + weight + backfill
    required = (1500 - F(4, 10) ** 2 * above * 20) / (250 - 25 * thickness - 20 * above)
    assert q["required_bearing_area"] == pytest.approx(float(required), rel=1e-14)
    assert q["selected_square_width"] == 2600
    assert q["footing_self_weight"] == pytest.approx(float(weight), rel=1e-14)
    assert q["backfill_weight"] == pytest.approx(float(backfill), rel=1e-14)
    assert q["total_service_vertical_load"] == pytest.approx(float(total), rel=1e-14)
    assert q["gross_service_pressure"] == pytest.approx(float(total / area), rel=1e-14)
    assert q["net_service_pressure"] == pytest.approx(float(total / area - 20), rel=1e-14)
    assert q["gross_service_pressure"] != pytest.approx(241.893)  # source arithmetic error
    assert q["total_service_vertical_load"] != 1650  # no preliminary 10% shortcut
    assert 2.55**2 < float(required) <= 2.6**2


def test_independent_nptel_geometry_without_rounded_pressure_or_assumed_steel_percentage():
    r = service.calculate_footing(axial_pad()).result
    q, c = quantities(r), checks(r)
    p = F(2_250_000, 2600**2)
    moment = p * 2600 * 1100**2 / 2
    shear = p * 2600 * (1100 - 536)
    punch = p * (2600**2 - 936**2)
    assert q["lower_layer_effective_depth"] == 552
    assert q["governing_effective_depth"] == 536
    assert q["x_column_face_moment"] == pytest.approx(float(moment / 1_000_000), rel=1e-14)
    assert q["y_column_face_moment"] == q["x_column_face_moment"]
    assert q["x_one_way_shear"] == pytest.approx(float(shear / 1000), rel=1e-14)
    assert q["punching_critical_area"] == 936**2
    assert q["punching_perimeter"] == 4 * 936
    assert c["Punching shear"].demand == pytest.approx(float(punch / 1000), rel=1e-14)
    assert c["Punching shear"].capacity == pytest.approx(
        math.sqrt(20) / 4 * 4 * 936 * 536 / 1000, rel=1e-14
    )
    independent_area = integrated_required_area(float(moment), 2600, 536)
    assert q["flexure_required_steel"] == pytest.approx(independent_area, rel=2e-14)
    # A distinct approximate stress-block oracle, not tuned to match the integrated law.
    annex = (
        0.36 * 20 * 2600 * 536
        - math.sqrt((0.36 * 20 * 2600 * 536) ** 2 - 4 * 0.36 * 20 * 2600 * 0.42 * float(moment))
    ) / (2 * 0.36 * 20 * 2600 * 0.42)
    annex_area = 0.36 * 20 * 2600 * annex / (0.87 * 415)
    assert abs(independent_area / annex_area - 1) < 0.005
    assert independent_area != annex_area
    assert q["minimum_slab_steel"] == pytest.approx(0.0012 * 2600 * 610)
    # 17 bars satisfy actual Table-19 interpolation; source's 18-bar design is not an optimum.
    assert r.layout.bars_each_direction == 17
    assert r.layout.centre_spacing_mm == (2600 - 2 * 50 - 16) / 16
    assert [t.bars_each_direction for t in r.bar_trials] == [14, 15, 16, 17]
    assert [t.accepted_for_subchecks for t in r.bar_trials] == [False, False, False, True]
    for trial in r.bar_trials:
        area = trial.bars_each_direction * math.pi * 16**2 / 4
        percentage = 100 * area / (2600 * 536)
        tau = 0.28 + (0.36 - 0.28) * (percentage - 0.15) / (0.25 - 0.15)
        cs = {v.name: v for v in trial.checks}
        assert cs["X one-way concrete shear"].capacity == pytest.approx(
            tau * 2600 * 536 / 1000, rel=1e-14
        )
        assert trial.provided_area_each_direction_mm2 == area
    assert c["X straight bottom-bar development"].demand == pytest.approx(
        16 * (415 / 1.15) / (4 * 1.2 * 1.6), rel=1e-14
    )
    assert c["X straight bottom-bar development"].capacity == 1050
    assert c["X slab maximum shear"].capacity == pytest.approx(0.5 * 2.8 * 2600 * 536 / 1000)
    assert r.unperformed_checks == ()
    assert "settlement" in " ".join(r.limitations)
    assert "dowel" in " ".join(r.limitations)


def test_net_allowable_is_converted_by_actual_dry_overburden_only():
    gross, net = axial_pad(), axial_pad()
    net["soil"].update(bearing_basis="NET_ALLOWABLE", allowable_bearing_pressure_kpa=230.0)
    a, b = (service.calculate_footing(p).result for p in (gross, net))
    assert a.quantities == b.quantities
    assert a.checks == b.checks and a.layout == b.layout
    assert (
        service.calculate_footing(gross).result_hash != service.calculate_footing(net).result_hash
    )


def test_uls_reaction_never_generated_from_sls_or_sbc():
    base = service.calculate_footing(axial_pad()).result
    payload = axial_pad()
    payload["column"]["factored_compression_kn"] = 2000.0  # deliberately not 1.5 * service
    varied = service.calculate_footing(payload).result
    a, b = quantities(base), quantities(varied)
    for key in (
        "gross_service_pressure",
        "net_service_pressure",
        "selected_square_width",
        "footing_self_weight",
    ):
        assert a[key] == b[key]
    assert b["x_column_face_moment"] == pytest.approx(a["x_column_face_moment"] * 2000 / 2250)
    assert b["factored_net_upward_pressure_bound"] == pytest.approx(2000 / 6.76)


def test_rectangular_column_axes_and_punching_shape_not_square_column_assumption():
    a = axial_pad()
    a["column"].update(width_x_mm=200.0, depth_y_mm=1000.0)
    r = service.calculate_footing(a).result
    q = quantities(r)
    width, d = q["selected_square_width"], q["governing_effective_depth"]
    assert q["punching_shape_factor"] == 0.7  # .5 + .2, less than 1
    assert q["punching_perimeter"] == 2 * (200 + d + 1000 + d)
    assert q["punching_critical_area"] == (200 + d) * (1000 + d)
    assert q["x_column_face_moment"] / q["y_column_face_moment"] == pytest.approx(
        ((width - 200) / (width - 1000)) ** 2
    )
    b = copy.deepcopy(a)
    b["column"].update(width_x_mm=1000.0, depth_y_mm=200.0)
    swapped = service.calculate_footing(b).result
    s = quantities(swapped)
    assert s["x_column_face_moment"] == q["y_column_face_moment"]
    assert s["punching_design_stress"] == q["punching_design_stress"]
    assert s["flexure_required_steel"] == q["flexure_required_steel"]


@pytest.mark.parametrize(
    "path,value,check_name",
    [
        (("provision", "available_square_width_mm"), 2500.0, "Available square footprint"),
        (("provision", "cover_mm"), 49.0, "Footing minimum cover"),
        (("column", "factored_compression_kn"), 5000.0, "Punching shear"),
        (("column", "factored_compression_kn"), 20000.0, "Singly reinforced flexural domain"),
    ],
)
def test_failures_remain_failed_and_no_success_layout_is_published(path, value, check_name):
    p = axial_pad()
    p[path[0]][path[1]] = value
    r = service.calculate_footing(p).result
    assert r.status == "REVISE_SECTION" and r.layout is None
    assert not checks(r)[check_name].ok
    assert "REVISE" in r.summary
    if value == 20000:
        assert r.unperformed_checks and not r.bar_trials


@pytest.mark.parametrize("thickness", [299.0, 1001.0])
def test_thin_and_extra_thick_rules_not_silently_omitted(thickness):
    p = axial_pad()
    p["provision"]["thickness_mm"] = thickness
    p["soil"]["founding_depth_mm"] = 1500.0
    with pytest.raises(ScopeRefusal, match="not implemented"):
        service.calculate_footing(p)


def test_impossible_bearing_area_and_outside_punching_perimeter_are_refused():
    p = axial_pad()
    p["soil"]["allowable_bearing_pressure_kpa"] = 10.0
    with pytest.raises(ScopeRefusal, match="finite area"):
        service.calculate_footing(p)
    p = axial_pad()
    p["column"].update(service_compression_kn=20.0, factored_compression_kn=30.0)
    with pytest.raises(ScopeRefusal, match="perimeter"):
        service.calculate_footing(p)


def test_scope_false_missing_data_current_code_and_bool_numbers_fail_closed():
    p = axial_pad()
    p["axial_only_dry_isolated_scope_confirmed"] = False
    with pytest.raises(ScopeRefusal):
        service.calculate_footing(p)
    p = axial_pad()
    p["source_basis"] = "CURRENT_AMENDED_CODE"
    with pytest.raises(MissingCodeValue):
        service.calculate_footing(p)
    for field in ("acknowledge_unverified", "scope", "soil", "column", "provision"):
        p = axial_pad()
        del p[field]
        with pytest.raises(InputOutOfRange):
            service.calculate_footing(p)
    for value in (True, "2250", float("inf"), float("nan"), 0.0, -1.0):
        p = axial_pad()
        p["column"]["factored_compression_kn"] = value
        with pytest.raises(InputOutOfRange):
            service.calculate_footing(p)
    p = axial_pad()
    p["column"]["factored_moment_kn_m"] = 1.0
    with pytest.raises(InputOutOfRange):
        service.calculate_footing(p)


def test_blank_geotechnical_and_load_reference_not_accepted():
    for group, key in (("soil", "geotechnical_report_reference"), ("column", "reaction_reference")):
        p = axial_pad()
        p[group][key] = "  "
        with pytest.raises(InputOutOfRange):
            service.calculate_footing(p)


@pytest.mark.parametrize(
    "value,units,error",
    [(None, "mm", MissingCodeValue), (-1, "mm", CodeDataError), (50, "m", CodeDataError)],
)
def test_required_missing_negative_or_wrong_unit_constant_blocks(tmp_path, value, units, error):
    source = Path("struct_ai/codes")
    destination = tmp_path / "codes"
    shutil.copytree(source, destination)
    file = destination / "is456_2000/data/footing_draft.json"
    data = json.loads(file.read_text())
    item = next(r for r in data["constants"] if r["key"] == "footing.cover_min")
    item.update(value=value, units=units, verification_note="TODO_VERIFY test injection")
    file.write_text(json.dumps(data))
    with pytest.raises(error):
        service.calculate_footing(axial_pad(), data_root=destination)


def test_actual_use_provenance_and_report_do_not_claim_full_foundation():
    run = service.calculate_footing(axial_pad())
    used = run.result.code_usage
    assert used.unverified_count > 0
    assert used.warning in run.result.warnings
    assert all(
        not record.data.verified and record.data.verified_by is None for record in used.constants
    )
    keys = {r.identifier for r in used.constants}
    assert "is456_2000.footing.slab_minimum_steel_ratio" in keys
    assert not any("minimum_tensile_coefficient" in k for k in keys)
    assert used.data_digest == CodeRegistry.load().data_digest
    text = service.footing_report(run)
    assert used.warning in text and run.result_hash in text
    assert "NOT COMPLETE" in text
    assert "settlement" in text and "dowel" in text
    assert "14" in text and "17" in text
    altered = run.model_copy(update={"result_hash": "0" * 64})
    with pytest.raises(InputOutOfRange):
        service.footing_report(altered)


@given(st.floats(min_value=1000, max_value=2500, allow_nan=False, allow_infinity=False))
@settings(max_examples=25, deadline=None)
def test_pressure_selection_always_satisfies_exact_sls_equilibrium(service_load):
    p = axial_pad()
    p["column"]["service_compression_kn"] = service_load
    r = service.calculate_footing(p).result
    q = quantities(r)
    b = q["selected_square_width"] / 1000
    gross = (service_load + b * b * 0.610 * 25 + (b * b - 0.4 * 0.4) * 0.390 * 20) / (b * b)
    assert q["gross_service_pressure"] == pytest.approx(gross, rel=1e-14)
    assert gross <= 250.0
    smaller = b - 0.05
    prior = (service_load + smaller**2 * 0.610 * 25 + (smaller**2 - 0.16) * 0.390 * 20) / smaller**2
    assert prior > 250.0
    assert checks(r)["Service soil bearing"].ok


def test_provided_bars_outside_ductility_domain_are_not_given_yielded_capacity():
    payload = axial_pad()
    payload["provision"].update(thickness_mm=300.0, cover_mm=200.0)
    payload["column"]["factored_compression_kn"] = 10.0
    result = service.calculate_footing(payload).result
    assert result.status == "REVISE_SECTION" and result.layout is None
    assert not checks(result)["Provided steel ductility"].ok
    assert "Provided bottom-steel flexure" not in checks(result)
    assert any("ductility" in text for text in result.unperformed_checks)


def test_rehashed_layout_cannot_disagree_with_checked_trial_or_external_section():
    from struct_ai.serialization import content_hash

    run = service.calculate_footing(axial_pad())
    for field, value in (
        ("bars_each_direction", 18),
        ("centre_spacing_mm", 140.0),
        ("diameter_mm", 20.0),
        ("square_width_mm", 2500.0),
        ("thickness_mm", 600.0),
        ("bottom_cover_mm", 60.0),
    ):
        data = run.model_dump(mode="json")
        data["result"]["layout"][field] = value
        data["result_hash"] = content_hash(data["result"])
        with pytest.raises(InputOutOfRange):
            service.validate_section_run(data)


@pytest.mark.parametrize("grade", ["M20", "M25", "M30", "M35", "M40"])
@pytest.mark.parametrize("steel", ["Fe415", "Fe500"])
def test_supported_materials_are_explicitly_traced_with_no_grade_substitution(grade, steel):
    payload = axial_pad()
    payload["provision"].update(concrete_grade=grade, steel_grade=steel)
    run = service.calculate_footing(payload)
    keys = {record.identifier for record in run.result.code_usage.constants}
    assert f"is456_2000.beam_checks.concrete.{grade.lower()}.strength" in keys
    assert f"is456_2000.flexure.steel.{steel.lower()}.yield_strength" in keys
    assert all(
        not any(
            other.lower() in key for other in ("M20", "M25", "M30", "M35", "M40") if other != grade
        )
        for key in keys
    )
    assert run.result.inputs.provision.concrete_grade == grade
    assert run.result.inputs.provision.steel_grade == steel
