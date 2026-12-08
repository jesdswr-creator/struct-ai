"""Focused tests for the EQ26 research experiment, not production acceptance."""

import copy
import hashlib
import json
import math
from pathlib import Path

import pytest

from docs.research.eq26_chart_diagnostic import (
    FIXTURE,
    REFERENCE,
    fingerprint,
    reference_bars,
    study,
    twenty_bar_request,
)

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def result():
    return study()


def test_exact_reference_inputs_and_mixed_cage_results_are_preserved(result):
    original = result["historical_observations"]
    assert original["actual_compression_kn"] == 2547
    assert (original["actual_moment_x_kn_m"], original["actual_moment_z_kn_m"]) == (64, 393)
    assert original["printed_moment_capacity_kn_m"] == 438
    assert original["printed_utilisation"] == 0.901
    assert original["mixed_steel_area_mm2"] == pytest.approx(8 * math.pi * (25**2 + 22**2) / 4)
    assert original["exact_p_over_fck"] == pytest.approx(0.11148884009059457)
    assert original["exact_pu_over_fck_bd"] == pytest.approx(0.40752)
    mixed = result["independent_mixed_cage_actual_load"]
    assert mixed["layout_a"]["moment_kn_m"] == pytest.approx(407.260596787, abs=1e-6)
    assert mixed["layout_b"]["moment_kn_m"] == pytest.approx(403.624962093, abs=1e-6)
    assert all(value is False for value in result["limitations"].values())


def test_twenty_bar_idealisation_is_separate_and_has_six_explicit_rows():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    case = next(case for case in data["cases"] if case["id"] == "EQ26_T27_C12_A")
    before = copy.deepcopy(case)
    hypothetical = twenty_bar_request(case["input"], 20, 6000)
    assert case == before
    assert hypothetical is not case["input"]
    assert hypothetical["cage"]["arrangement"] == "SYMMETRIC_RECTANGULAR_PERIMETER"
    bars = reference_bars(hypothetical)
    assert len(bars) == 20
    assert math.fsum(bar[2] for bar in bars) == pytest.approx(6000)
    assert sorted({bar[1] for bar in bars}) == pytest.approx([-200, -120, -40, 40, 120, 200])
    counts = {
        y: sum(math.isclose(bar[1], y, abs_tol=1e-9) for bar in bars) for y in {b[1] for b in bars}
    }
    assert [counts[y] for y in sorted(counts)] == [6, 2, 2, 2, 2, 6]
    assert case["input"]["cage"]["arrangement"] == "SYMMETRIC_ALTERNATING_PERIMETER"


def test_chart_like_calculation_and_counterfactual_do_not_replace_actual_steel(result):
    ideal = result["twenty_equal_bar_idealisation"]
    assert ideal["m25_actual_p_and_pu"]["moment_kn_m"] == pytest.approx(404.602391764, abs=1e-6)
    assert ideal["m20_actual_p_and_pu"]["coefficient_scaled_to_m25_kn_m"] == pytest.approx(
        406.726374219, abs=1e-6
    )
    assert ideal["m20_actual_p_printed_pu"]["coefficient_scaled_to_m25_kn_m"] == pytest.approx(
        404.955874778, abs=1e-6
    )
    lower = ideal["m20_lower_curve_printed_pu"]["moment_over_fck_bd2"]
    actual = ideal["m20_actual_p_printed_pu"]["moment_over_fck_bd2"]
    interpolated = ideal["interpolated_moment_coefficient"]
    upper = ideal["m20_upper_curve_printed_pu_counterfactual"]["moment_over_fck_bd2"]
    assert lower < actual < upper
    assert interpolated == pytest.approx(actual, abs=5e-5)
    counterfactual = result["counterfactual_upper_curve_and_rounding"]
    assert counterfactual["equivalent_m25_steel_area_mm2"] == pytest.approx(7500)
    assert (
        counterfactual["equivalent_m25_steel_area_mm2"]
        > result["historical_observations"]["mixed_steel_area_mm2"]
    )
    assert counterfactual["rounded_moment_coefficient"] == 0.14
    assert counterfactual["rounded_coefficient_capacity_kn_m"] == pytest.approx(437.5)
    assert counterfactual["interaction_from_unrounded_capacity_and_printed_alpha"] == pytest.approx(
        0.901456521917651
    )


def test_each_independent_section_root_and_quadrature_crosscheck_is_bounded(result):
    mixed = result["independent_mixed_cage_actual_load"].values()
    ideal = result["twenty_equal_bar_idealisation"]
    hypothetical = [value for value in ideal.values() if isinstance(value, dict)]
    for point in (*mixed, *hypothetical):
        assert abs(point["axial_residual_n"]) < 1e-5
        assert abs(point["midpoint_axial_error_n"]) < 0.01
        assert abs(point["midpoint_moment_error_n_mm"]) < 1.0


def test_saved_evidence_identifies_inputs_and_reproduces_representative_values(result):
    path = ROOT / "docs/evidence/eq26/chart-diagnostic.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["source"]["fixture_sha256"] == fingerprint(FIXTURE)
    assert saved["source"]["reference_sha256"] == fingerprint(REFERENCE)
    assert saved["source"]["script_sha256"] == fingerprint(
        ROOT / "docs/research/eq26_chart_diagnostic.py"
    )
    assert saved["historical_observations"] == result["historical_observations"]
    assert saved["limitations"] == result["limitations"]
    assert saved["twenty_equal_bar_idealisation"][
        "interpolated_moment_coefficient"
    ] == pytest.approx(
        result["twenty_equal_bar_idealisation"]["interpolated_moment_coefficient"], rel=1e-10
    )


def test_current_service_excerpt_preserves_inputs_failures_and_independent_capacities(result):
    """Crosscheck the saved service evidence, not a new execution of the service."""
    excerpt = json.loads(
        (ROOT / "docs/evidence/eq26/source-89aad54-excerpt.json").read_text(encoding="utf-8")
    )
    checkpoint = json.loads(
        (ROOT / "docs/evidence/prescribed-lateral/source-89aad54.json").read_text(encoding="utf-8")
    )
    cases = {case["id"]: case for case in json.loads(FIXTURE.read_text())["cases"]}
    assert excerpt["source_commit"] == checkpoint["source_commit"]
    assert excerpt["replay_exit_code"] == checkpoint["ci_steps"]["eq26"]["exit_code"] == 0
    assert excerpt["replay_log_sha256"] == checkpoint["ci_steps"]["eq26"]["log_sha256"]
    assert excerpt["counts"] == checkpoint["eq26_replay_counts"]
    assert excerpt["input_resource_sha256"] == fingerprint(FIXTURE)
    assert excerpt["same_ui_service_boundary"] is True
    assert excerpt["building_design_available"] is False
    assert excerpt["verified_code_compliance"] is False
    assert excerpt["column_layouts_and_restraints_conditional"] is True
    assert excerpt["code_audit_summary"]["verified_records"] == 0
    assert excerpt["code_audit_summary"]["records"] == 257

    rows = excerpt["table_27_row_12_service_records"]
    conservative = "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR"
    assert {(row["case_id"], row["explicit_method_override"]) for row in rows} == {
        (case_id, method)
        for case_id in ("EQ26_T27_C12_A", "EQ26_T27_C12_B")
        for method in (None, conservative)
    }
    assert len(rows) == 4
    for row in rows:
        case = cases[row["case_id"]]
        expected_input = copy.deepcopy(case["input"])
        if row["explicit_method_override"] is not None:
            expected_input["method"] = row["explicit_method_override"]
        assert row["returned_inputs"] == expected_input
        assert row["printed"] == case["printed"]
        canonical = json.dumps(
            expected_input,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        assert row["input_hash"] == hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        assert row["status"] == "REVISE_SECTION"
        assert row["actual_utilisation"] > 1 and row["maximum_utilisation"] > 1
        assert row["load_cases"][0]["name"] == "Actual biaxial actions"
        assert row["load_cases"][0]["utilisation"] == row["actual_utilisation"]
        independent_layout = "layout_a" if row["case_id"].endswith("_A") else "layout_b"
        assert row["raw_capacity_x_kn_m"] == pytest.approx(
            result["independent_mixed_cage_actual_load"][independent_layout]["moment_kn_m"],
            abs=1e-8,
        )
        if row["explicit_method_override"] is None:
            failed = {check["name"] for check in row["checks"] if not check["ok"]}
            assert "X curve convexity — numerical verification gate" in failed
            assert "Y curve convexity — numerical verification gate" in failed
