"""Recorded synthetic crosscheck provenance, not a fresh PyNite installation or approval."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_optional_comparison_record_is_bound_to_tools_and_explicitly_scoped():
    path = ROOT / "docs/evidence/prescribed-lateral/pynite-comparison.json"
    evidence = json.loads(path.read_text(encoding="utf-8"))
    assert evidence["kind"] == "SYNTHETIC_PRESCRIBED_LATERAL_AND_COMBINATION_CROSSCHECK"
    assert evidence["status"] == "PASS" and evidence["reference"].startswith("PyNiteFEA 3.2.2")
    assert not evidence["building_design_approved"]
    assert not evidence["code_compliance_verified"]
    assert not evidence["seismic_code_analysis_verified"]
    assert evidence["relative_tolerance"] == 1e-8
    assert evidence["action_absolute_tolerance_kn_or_kn_m"] == 2e-7
    assert evidence["displacement_absolute_tolerance_m_or_rad"] == 1e-11
    for key, filename in (
        ("comparison_tool_sha256", "tools/compare_lateral_pynite.py"),
        ("comparison_helper_sha256", "tools/compare_pynite_frame.py"),
        ("generator_sha256", "tools/generate_lateral_crosscheck.py"),
    ):
        assert evidence[key] == hashlib.sha256((ROOT / filename).read_bytes()).hexdigest()
    combinations, lateral = evidence["combinations"], evidence["lateral_patterns"]
    assert len(combinations) == len(lateral) == 2
    assert all(case["solved_cases_compared"] == 3 for case in combinations)
    assert all(case["maximum_member_end_torsion_kn_m"] > 1e-6 for case in lateral)
    assert [(case["nodes"], case["members"]) for case in lateral] == [(24, 39), (18, 26)]
    assert (
        sum(
            group["count"]
            for case in combinations + lateral
            for group in case["comparison_groups"].values()
        )
        == 12637
    )
    for case in combinations + lateral:
        assert len(case["result_hash"]) == len(case["fixture_sha256"]) == 64
        for group in case["comparison_groups"].values():
            assert group["count"] > 0 and 0 <= group["max_absolute_difference"] < 2e-7
