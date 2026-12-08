"""Stored independent-comparison provenance, not a fresh reference-program run."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_surface_frame_crosscheck_record_is_bound_to_tools_and_scoped():
    path = ROOT / "docs/evidence/surface-frame/pynite-comparison.json"
    evidence = json.loads(path.read_text(encoding="utf-8"))
    assert evidence["kind"] == "SYNTHETIC_ONE_WAY_SURFACE_FRAME_CROSSCHECK"
    assert evidence["status"] == "PASS" and evidence["reference"] == "PyNiteFEA 3.2.2"
    assert not evidence["building_design_approved"]
    assert not evidence["code_compliance_verified"]
    assert not evidence["real_project_validated"]
    assert evidence["relative_tolerance"] == 1e-8
    assert evidence["action_absolute_tolerance_kn_or_kn_m"] == 2e-7
    assert evidence["displacement_absolute_tolerance_m_or_rad"] == 1e-11
    assert evidence["negative_controls_rejected"] == ["pattern", "support", "source-pressure"]
    for key, filename in (
        ("comparison_tool_sha256", "tools/compare_surface_frame_pynite.py"),
        ("frame_helper_sha256", "tools/compare_pynite_frame.py"),
        ("lateral_helper_sha256", "tools/compare_lateral_pynite.py"),
        ("generator_sha256", "tools/generate_surface_frame_crosscheck.py"),
    ):
        assert evidence[key] == hashlib.sha256((ROOT / filename).read_bytes()).hexdigest()
    cases = evidence["cases"]
    assert len(cases) == 4
    assert {(c["surface_inputs"]["span_direction"], c["component"]) for c in cases} == {
        ("X", "DEAD"),
        ("X", "IMPOSED"),
        ("Y", "DEAD"),
        ("Y", "IMPOSED"),
    }
    assert all(len(case["fixture_sha256"]) == len(case["result_hash"]) == 64 for case in cases)
    assert (
        sum(group["count"] for case in cases for group in case["comparison_groups"].values())
        == 14328
    )
    for case in cases:
        assert case["beam_segments"] > 0 and case["nodes"] > 0 and case["members"] > 0
        assert case["comparison_groups"]["mapped_beam_loads"]["count"] == case["beam_segments"]
        assert case["comparison_groups"]["mapped_station_loads"]["count"] == case["beam_segments"]
        for group in case["comparison_groups"].values():
            assert group["count"] > 0 and 0 <= group["max_absolute_difference"] < 2e-7


def test_initial_windows_layout_failure_is_not_reported_as_a_pass():
    path = ROOT / "docs/evidence/surface-frame/windows-2210932-failed.json"
    evidence = json.loads(path.read_text(encoding="utf-8"))
    assert evidence["source_commit"] == "2210932f1c9aee7086cec7f7868fc9cf88ee86e6"
    assert evidence["run_id"] == 48065995766 and evidence["run_conclusion"] == "failure"
    assert evidence["focused_pytest"]["passed"] == 73
    assert evidence["focused_pytest"]["failed"] == 2
    assert evidence["uploaded_artifact_count"] == 0
    assert "skipped" in evidence["quality_eq26_source_frozen_packaging_and_upload"]
    assert not evidence["building_design_available"] and not evidence["verified_code_compliance"]
