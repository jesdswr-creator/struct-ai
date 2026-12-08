"""Check provenance/scope of the recorded optional external comparison, not its rerun."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_external_comparison_record_is_bound_to_tools_and_does_not_claim_design():
    evidence = json.loads(
        (ROOT / "docs/evidence/frame-two-case/pynite-comparison.json").read_text(encoding="utf-8")
    )
    assert evidence["kind"] == "INDEPENDENT_SYNTHETIC_FRAME_COMPARISON"
    assert evidence["status"] == "PASS"
    assert evidence["reference"].startswith("PyNiteFEA 3.2.2")
    assert evidence["building_design_approved"] is False
    assert evidence["code_compliance_verified"] is False
    assert evidence["relative_tolerance"] == 1e-8
    assert evidence["action_absolute_tolerance_kn_or_kn_m"] == 2e-7
    assert evidence["displacement_absolute_tolerance_m_or_rad"] == 1e-11
    for key, filename in (
        ("comparison_tool_sha256", "tools/compare_pynite_frame.py"),
        ("fixture_tool_sha256", "tools/generate_frame_crosscheck.py"),
    ):
        assert evidence[key] == hashlib.sha256((ROOT / filename).read_bytes()).hexdigest()
    cases = evidence["cases"]
    assert [(x["nodes_per_case"], x["members_per_case"]) for x in cases] == [
        (8, 8),
        (12, 13),
        (18, 26),
    ]
    totals = {}
    for case in cases:
        assert len(case["fixture_sha256"]) == len(case["pair_result_hash"]) == 64
        assert len(case["case_result_hashes"]) == 2
        for group, metrics in case["comparison_groups"].items():
            assert metrics["count"] > 0 and 0 <= metrics["max_absolute_difference"] < 2e-7
            totals[group] = totals.get(group, 0) + metrics["count"]
    assert totals == {
        "nodal_displacements": 456,
        "support_reactions": 192,
        "member_end_actions": 1128,
        "station_cut_actions": 3048,
        "single_case_extrema": 1128,
        "single_case_extrema_at_location": 1128,
        "pair_extrema": 564,
        "pair_extrema_at_location": 564,
    }
