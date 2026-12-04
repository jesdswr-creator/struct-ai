"""Independent axial-transfer references and refusal boundaries, not a complete connection."""

from __future__ import annotations

import copy
import json
import math
import shutil
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from struct_ai.exceptions import InputOutOfRange, MissingCodeValue, ScopeRefusal
from struct_ai.services import engine_service as service
from tests.footing_transfer_reference import continued_bars, hand_reference


def quantities(run):
    return {row.name: row.value for row in run.result.quantities}


def checks(run):
    return {row.name: row for row in run.result.checks}


def test_missing_transfer_service_first_then_independent_complete_trace():
    payload = continued_bars()
    expected = hand_reference(payload)
    run = service.assess_footing_transfer(payload)
    assert run.result.status == "DRAFT_TRANSFER_SUBCHECKS_PASS"
    assert not run.result.building_design_available
    assert not run.result.complete_member_design_available
    assert not run.result.complete_foundation_design_available
    assert not run.result.complete_connection_design_available
    assert not run.result.verified_code_compliance
    for name, value in expected.items():
        assert quantities(run)[name] == pytest.approx(value, rel=3e-15), name
    assert quantities(run)["column_bearing_capacity_kn"] == 1440
    assert quantities(run)["excess_force_kn"] == 810
    assert quantities(run)["minimum_steel_mm2"] == 800
    assert quantities(run)["compression_steel_stress_n_mm2"] == 0.67 * 415
    assert quantities(run)["force_required_steel_mm2"] == pytest.approx(2913.145117784571)
    assert quantities(run)["required_straight_development_length_mm"] == pytest.approx(
        751.8115942028986
    )
    assert run.result.code_usage.warning in run.result.warnings
    assert service.assess_footing_transfer(payload) == run
    assert run.result.inputs.model_dump(mode="json") == payload
    assert all(row.ok for row in run.result.checks)


def test_original_shallow_reference_is_not_forced_to_pass_reduced_stress_anchorage():
    payload = continued_bars()
    payload["pad"]["thickness_mm"] = 610.0
    payload["bars"]["straight_embedment_mm"] = 512.0
    run = service.assess_footing_transfer(payload)
    assert run.result.status == "REVISE_SECTION"
    assert not checks(run)["Full-stress straight compression development"].ok
    assert quantities(run)["excess_force_kn"] == 810
    # Neither fy * excess / Pu nor a source's printed 270.8 mm is our full-stress assumption.
    assert quantities(run)["required_straight_development_length_mm"] > 750
    assert "reduced" in " ".join(run.result.limitations).lower()
    assert run.result.inputs.pad.thickness_mm == 610
    assert run.result.inputs.bars.straight_embedment_mm == 512


@pytest.mark.parametrize("column_grade,pad_grade", [("M20", "M40"), ("M40", "M20")])
def test_weaker_supported_or_supporting_member_controls_without_enhancement(
    column_grade, pad_grade
):
    payload = continued_bars()
    payload["column"]["concrete_grade"] = column_grade
    payload["pad"]["concrete_grade"] = pad_grade
    run = service.assess_footing_transfer(payload)
    assert quantities(run)["controlling_bearing_capacity_kn"] == 1440
    assert quantities(run)["excess_force_kn"] == 810
    assert "enhancement" in " ".join(run.result.limitations).lower()
    assert quantities(run)["required_straight_development_length_mm"] == pytest.approx(
        hand_reference(payload)["required_straight_development_length_mm"]
    )


def test_bearing_only_does_not_remove_minimum_bars_or_full_stress_development():
    payload = continued_bars()
    payload["column"]["factored_compression_kn"] = 100.0
    payload["bars"].update(count=3, diameter_mm=12.0, straight_embedment_mm=100.0)
    run = service.assess_footing_transfer(payload)
    assert quantities(run)["excess_force_kn"] == 0
    assert quantities(run)["force_required_steel_mm2"] == 0
    assert quantities(run)["required_steel_mm2"] == 800
    for name in (
        "Minimum continued steel at interface",
        "Minimum continued bar count",
        "Full-stress straight compression development",
    ):
        assert not checks(run)[name].ok
    assert run.result.status == "REVISE_SECTION"


def test_overloaded_steel_and_insufficient_cover_are_failures_not_resizing():
    payload = continued_bars()
    payload["column"]["factored_compression_kn"] = 4000.0
    payload["pad"]["bottom_cover_mm"] = 49.0
    run = service.assess_footing_transfer(payload)
    assert not checks(run)["Excess axial force through continued steel"].ok
    assert not checks(run)["Pad base cover"].ok
    assert run.result.status == "REVISE_SECTION"
    assert run.result.inputs.model_dump(mode="json") == payload


def test_exact_anchorage_and_physical_depth_boundaries_have_no_tolerance():
    payload = continued_bars()
    ld = quantities(service.assess_footing_transfer(payload))[
        "required_straight_development_length_mm"
    ]
    for provided, expected in ((math.nextafter(ld, 0), False), (ld, True)):
        payload["bars"]["straight_embedment_mm"] = provided
        run = service.assess_footing_transfer(payload)
        assert checks(run)["Full-stress straight compression development"].ok is expected
    for provided, expected in ((800.0, True), (math.nextafter(800.0, math.inf), False)):
        payload["bars"]["straight_embedment_mm"] = provided
        run = service.assess_footing_transfer(payload)
        assert checks(run)["Straight embedment within pad cover"].ok is expected


@pytest.mark.parametrize(
    "change",
    ["unconfirmed", "unacknowledged", "current_code", "no_cover_depth", "bars_exceed_section"],
)
def test_unsupported_or_missing_facts_never_publish_a_result(change):
    payload = continued_bars()
    if change == "unconfirmed":
        payload["straight_continuous_axial_scope_confirmed"] = False
    elif change == "unacknowledged":
        payload["acknowledge_unverified"] = False
    elif change == "current_code":
        payload["source_basis"] = "CURRENT_AMENDED_CODE"
    elif change == "no_cover_depth":
        payload["pad"]["thickness_mm"] = payload["pad"]["bottom_cover_mm"]
    else:
        payload["bars"].update(count=1000, diameter_mm=40.0)
    with pytest.raises((InputOutOfRange, MissingCodeValue, ScopeRefusal)):
        service.assess_footing_transfer(payload)


@settings(max_examples=30, deadline=None)
@given(
    width=st.integers(300, 700),
    depth=st.integers(300, 700),
    force=st.integers(100, 5000),
    column=st.sampled_from(["M20", "M25", "M30", "M35", "M40"]),
    pad=st.sampled_from(["M20", "M25", "M30", "M35", "M40"]),
    steel=st.sampled_from(["Fe415", "Fe500"]),
    count=st.integers(4, 24),
    diameter=st.sampled_from([12, 16, 20, 25, 32]),
)
def test_independent_rational_properties_across_grades_and_geometry(
    width, depth, force, column, pad, steel, count, diameter
):
    payload = continued_bars()
    payload["column"].update(
        width_x_mm=float(width),
        depth_y_mm=float(depth),
        factored_compression_kn=float(force),
        concrete_grade=column,
    )
    payload["pad"]["concrete_grade"] = pad
    payload["bars"].update(steel_grade=steel, count=count, diameter_mm=float(diameter))
    run = service.assess_footing_transfer(payload)
    for name, value in hand_reference(payload).items():
        assert quantities(run)[name] == pytest.approx(value, rel=1e-12, abs=1e-10), name
    assert (run.result.status == "DRAFT_TRANSFER_SUBCHECKS_PASS") == all(
        row.ok for row in run.result.checks
    )


def test_missing_transfer_value_refuses_instead_of_borrowing_biaxial_or_tension_factor(tmp_path):
    import struct_ai.codes

    root = tmp_path / "codes"
    shutil.copytree(Path(struct_ai.codes.__file__).parent, root)
    path = root / "is456_2000/data/footing_transfer_draft.json"
    data = json.loads(path.read_text())
    rows = data["constants"]
    target = next(row for row in rows if row["key"] == "footing_transfer.compression_steel_factor")
    target["value"] = None
    target["verification_note"] = "TODO_VERIFY: intentionally missing test value"
    path.write_text(json.dumps(data))
    with pytest.raises(MissingCodeValue):
        service.assess_footing_transfer(continued_bars(), data_root=root)


def test_integrity_and_status_are_revalidated_without_changing_numerical_reference():
    run = service.assess_footing_transfer(continued_bars())
    data = run.model_dump(mode="json")
    changed = copy.deepcopy(data)
    changed["result"]["status"] = "REVISE_SECTION"
    with pytest.raises(InputOutOfRange):
        service.validate_section_run(changed)
    changed = copy.deepcopy(data)
    changed["result_hash"] = "0" * 64
    with pytest.raises(InputOutOfRange):
        service.validate_section_run(changed)
    assert service.validate_section_run(data) == run


def test_square_pad_must_cover_the_complete_centred_column_footprint():
    payload = continued_bars()
    payload["column"]["width_x_mm"] = 400.0
    payload["column"]["depth_y_mm"] = 500.0
    payload["pad"]["square_width_mm"] = 500.0  # exact full footprint is in scope
    assert service.assess_footing_transfer(
        payload
    ).result.inputs == service.validate_footing_transfer_input(payload)
    payload["pad"]["square_width_mm"] = math.nextafter(500.0, 0.0)
    with pytest.raises(ScopeRefusal, match="footprint") as error:
        service.assess_footing_transfer(payload)
    assert error.value.value["pad_square_width_mm"] < error.value.value["column_depth_y_mm"]
    assert "both column dimensions" in error.value.limit
    del payload["pad"]["square_width_mm"]
    with pytest.raises(InputOutOfRange):
        service.assess_footing_transfer(payload)
