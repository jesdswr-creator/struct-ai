"""Actual same-input PDF comparisons; source chart cells are observations, not forced oracles."""

import copy
import hashlib
import json
import math
from pathlib import Path

import pytest

from struct_ai.exceptions import InputOutOfRange, MissingCodeValue
from struct_ai.services import engine_service as service
from struct_ai.services.section_references import ReferenceCatalogue
from tools.verify_eq26 import (
    CONSERVATIVE,
    compare_case,
    independent_printed_arithmetic,
    render_report,
)

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = service.eq26_reference_catalogue()
CASES = {case["id"]: case for case in CATALOGUE["cases"]}
RUNS = tuple(
    (case, method)
    for case in CATALOGUE["cases"]
    for method in ((None, CONSERVATIVE) if case["tool_id"] == "column_interaction" else (None,))
)


@pytest.mark.parametrize(
    "case,method",
    RUNS,
    ids=[case["id"] + ("_conservative" if method else "") for case, method in RUNS],
)
def test_every_pdf_input_runs_through_ui_service_and_independent_reference(case, method):
    before = copy.deepcopy(case)
    record, run = compare_case(case, method)
    assert case == before  # Neither source inputs nor printed disagreements are tuned away.
    if not case["ui_available"]:
        assert run is None and record["status"] == "UNSUPPORTED_ZERO_MOMENT"
        assert record["error"]["type"] == "InputOutOfRange"
        assert case["input"]["factored_moment_kn_m"] == 0
        return
    expected = copy.deepcopy(case["input"])
    if method is not None:
        expected["method"] = method
    assert run.result.inputs.model_dump(mode="json") == expected
    assert record["result_hash"] == run.result_hash
    assert not run.result.building_design_available and not run.result.verified_code_compliance
    assert run.result.code_usage.warning == record["warning"]
    assert all(not item.data.verified for item in run.result.code_usage.constants)
    # compare_case uses separate hand integration and a DIFFERENT root solver for every run.
    if case["tool_id"] == "column_interaction":
        assert record["unverified_constants_used"] == 38
        assert not all(record["raw_sampled_convex"])
        for capacity in (run.result.x_capacity, run.result.y_capacity):
            assert capacity.used_moment_capacity_kn_m <= capacity.state.moment_kn_m
        if method is None:
            assert run.result.status == "REVISE_SECTION"
        elif case["id"] in ("EQ26_T27_C12_A", "EQ26_T27_C12_B"):
            assert run.result.status == "REVISE_SECTION"
            assert record["maximum_utilisation"] > 1
        else:
            assert run.result.status == "DRAFT_COLUMN_CHECKS_PASS"
    elif case["id"] == "EQ26_T18_HOGGING":
        assert run.result.status == "REVISE_SECTION"
    else:
        assert run.result.status == "DRAFT_SECTION_CHECKS_PASS"


def test_literal_pdf_disagreements_and_input_idealisation_are_preserved():
    t14 = CASES["EQ26_T14_B2002_0250_NEG"]
    assert t14["printed"]["compression_area_mm2"] == 744
    assert t14["printed"]["compression_percent"] == 0.84
    assert t14["input"]["geometry"]["bottom_centroid_from_bottom_mm"] == 53.2
    assert CASES["EQ26_T25_C01_A"]["printed"]["alpha"] == 2.03
    for interpretation, primary, alternate in (("A", 25, 22), ("B", 22, 25)):
        c = CASES["EQ26_T27_C12_" + interpretation]
        assert c["printed"]["utilisation"] == 0.901
        assert c["printed"]["moment_capacity_kn_m"] == 438
        p = c["input"]
        assert (
            p["factored_compression_kn"],
            p["factored_moment_x_kn_m"],
            p["factored_moment_y_kn_m"],
        ) == (2547, 64, 393)
        assert p["cage"]["bar_diameter_mm"] == primary
        assert p["cage"]["alternate_bar_diameter_mm"] == alternate
        assert p["lengths"]["unsupported_length_mm"] == 4400
        assert p["lengths"]["effective_length_for_x_bending_mm"] == 5632
        assert p["lengths"]["effective_length_for_y_bending_mm"] == 5324
        assert "SWAY" in c["description"] and "conditional" in c["description"]
    sag = CASES["EQ26_T18_SAGGING"]["input"]
    hog = CASES["EQ26_T18_HOGGING"]["input"]
    assert sag["geometry"] != hog["geometry"]
    assert sag["reinforcement"] == hog["reinforcement"] == {"top_mm2": 3437, "bottom_mm2": 1884}
    assert "NOT the same physical" in CASES["EQ26_T18_SAGGING"]["description"]


def test_exact_table27_12_remainder_is_not_hidden_by_method_selection_or_rounded_display():
    direct, _ = compare_case(CASES["EQ26_T27_C12_A"])
    reduced, _ = compare_case(CASES["EQ26_T27_C12_A"], CONSERVATIVE)
    assert direct["raw_capacity_x_kn_m"] == pytest.approx(407.260596787, abs=1e-6)
    assert 1.0067 < direct["maximum_utilisation"] < 1.0068
    assert reduced["maximum_utilisation"] >= direct["maximum_utilisation"] > 1
    assert reduced["parameters"]["minimum_eccentricity_x_mm"] == pytest.approx(
        4400 / 500 + 500 / 30
    )
    assert reduced["printed"]["utilisation"] == 0.901
    assert direct["returned_inputs"]["cage"] == reduced["returned_inputs"]["cage"]


def test_puz_and_alpha_do_not_import_the_printed_rounded_normaliser_or_extrapolation():
    record, _ = compare_case(CASES["EQ26_T25_C01_A"])
    area = 8 * math.pi * 25**2 / 4 + 8 * math.pi * 22**2 / 4
    assert record["parameters"]["longitudinal_area_mm2"] == pytest.approx(area)
    assert record["parameters"]["puz_kn"] == pytest.approx(2812.5 + 0.3 * area)
    assert record["parameters"]["biaxial_alpha"] == 2.0
    assert record["printed"]["alpha"] == 2.03


def test_all_128_supported_reference_inputs_are_opt_in_whitelisted_and_correctly_grouped():
    available = {
        sample.id: (tool.id, sample)
        for tool in service.list_section_tools()
        for sample in service.list_section_samples(tool.id)
        if sample.historical_reference
    }
    assert len(available) == 128
    assert set(available) == {c["id"] for c in CASES.values() if c["ui_available"]}
    for case_id, (tool, sample) in available.items():
        assert tool == CASES[case_id]["tool_id"]
        assert sample.title.startswith("SAMPLE") and sample.description
        fields = service.load_section_sample(tool, case_id)
        assert service.validate_section_form(tool, fields).model_dump() == CASES[case_id]["input"]
    assert set(service.blank_section_form("column_interaction").values()) == {""}


@pytest.mark.parametrize("case_id", ["EQ26_../secrets", "EQ26_NONE", "EQ26_T13_B2001_3750_NEG"])
def test_unknown_unsafe_and_zero_moment_cases_do_not_load_a_substitute(case_id):
    with pytest.raises(InputOutOfRange):
        service.load_section_sample("flexure_design", case_id)
    with pytest.raises(InputOutOfRange):
        service.load_section_sample("column_interaction", "EQ26_T18_HOGGING")


def test_returned_reference_catalogue_is_a_copy_and_never_current_code_authority():
    changed = service.eq26_reference_catalogue()
    changed["cases"][0]["input"]["geometry"]["web_width_mm"] = 1000
    assert (
        service.eq26_reference_catalogue()["cases"][0]["input"]["geometry"]["web_width_mm"] == 300
    )
    p = copy.deepcopy(CASES["EQ26_T27_C12_A"]["input"])
    p["source_basis"] = "CURRENT_AMENDED_CODE"
    with pytest.raises(MissingCodeValue):
        service.assess_column(p)
    with pytest.raises(NotImplementedError):
        service.design_building({"reference": "EQ26", "height_m": 30.5})


def test_reference_catalogue_rejects_duplicate_ids_and_nonfinite_printed_numbers():
    from pydantic import ValidationError

    data = copy.deepcopy(CATALOGUE)
    data["cases"].append(data["cases"][0])
    with pytest.raises(ValidationError):
        ReferenceCatalogue.model_validate_json(json.dumps(data))
    data = copy.deepcopy(CATALOGUE)
    data["cases"][0]["printed"]["tension_area_mm2"] = float("nan")
    with pytest.raises(ValidationError):
        ReferenceCatalogue.model_validate_json(json.dumps(data))


def test_recorded_report_evidence_and_packaged_ui_copy_are_consistent_not_live_results():
    evidence_path = ROOT / "docs/evidence/eq26/comparison.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    resource = ROOT / "struct_ai/gui/resources/references/eq26_inputs.json"
    assert evidence["input_resource_sha256"] == hashlib.sha256(resource.read_bytes()).hexdigest()
    assert evidence["counts"] == {
        "reference_input_cases": 130,
        "ui_available_cases": 128,
        "section_results": 228,
        "beam_sizing_results": 26,
        "beam_capacity_results": 2,
        "zero_moment_refusals": 2,
        "column_direct_results": 100,
        "column_direct_revise": 100,
        "column_conservative_results": 100,
        "column_conservative_revise": 2,
    }
    text = render_report(evidence)
    assert service.eq26_reference_report() == text
    assert (ROOT / "docs/EQ26_REFERENCE_COMPARISON.md").read_text(encoding="utf-8") == text
    assert "recorded verification, not the current workspace" in text
    assert "conditional section-model assumption" in text
    assert "does not reproduce the entire example" in text
    for name in (
        "EQ26_T13_B2001_0250_NEG",
        "EQ26_T18_HOGGING",
        "EQ26_T27_C12_A_CONSERVATIVE",
        "EQ26_T27_C12_B_CONSERVATIVE",
    ):
        raw = json.loads(
            (ROOT / "docs/evidence/eq26" / (name + ".json")).read_text(encoding="utf-8")
        )
        run = service.validate_section_run(raw)
        assert any(r.get("result_hash") == run.result_hash for r in evidence["section_comparisons"])
    assert not evidence["building_design_available"] and not evidence["verified_code_compliance"]


def test_independent_workflow_arithmetic_is_not_claimed_as_an_engine_feature():
    result = independent_printed_arithmetic(CATALOGUE)
    seismic = result["seismic"]
    assert seismic["total_weight_kn"] == 39286
    assert seismic["base_shear_from_printed_rounded_ah_kn"] == pytest.approx(1320.0096)
    assert 0.2 < seismic["floor_forces_from_printed_vb_kn"][0] < 0.3
    assert sum(seismic["floor_forces_from_printed_vb_kn"]) == pytest.approx(1320)
    assert seismic["eccentricity_m"] == 1.125
    assert result["table14_compression_area"]["area_from_printed_percentage_mm2"] == pytest.approx(
        1340.64
    )
    assert result["table14_compression_area"]["printed_area_mm2"] == 744
    assert result["footing_arithmetic_only"]["transferred_moment_z_kn_m"] == 16.8
    assert result["footing_arithmetic_only"]["total_compression_kn"] == 3334
    assert not service.get_engine_status().building_design_available


def test_fresh_eq26_report_uses_its_actual_recorded_catalogue_not_historical_181():
    from tools.verify_eq26 import catalogue_notice

    record, _run = compare_case(CASES["EQ26_T13_B2001_0250_NEG"])
    audit = service.list_code_constants()
    evidence = {
        "section_comparisons": [record],
        "code_audit": audit.model_dump(mode="json"),
    }
    text = catalogue_notice(evidence)
    assert f"{len(audit.records)} records" in text
    assert "230 numeric + 7 missing; 237 unverified" in text
    assert "181 records" not in text
    assert "UNVERIFIED CODE CONSTANTS USED: 38" in text
    # A report must bind its inventory to the actual result's data fingerprint.
    evidence["code_audit"]["data_digest"] = "0" * 64
    with pytest.raises(ValueError, match="catalogue"):
        catalogue_notice(evidence)


def test_no_historical_catalogue_fallback_for_fresh_results_without_an_audit():
    from tools.verify_eq26 import catalogue_notice

    record, _run = compare_case(CASES["EQ26_T13_B2001_0250_NEG"])
    with pytest.raises(ValueError, match="catalogue"):
        catalogue_notice({"section_comparisons": [record]})
