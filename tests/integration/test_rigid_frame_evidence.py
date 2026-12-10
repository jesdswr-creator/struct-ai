"""Recorded independent-matrix provenance, not a fresh PyNite run or design approval."""

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_rigid_frame_crosscheck_record_is_bound_scoped_and_complete():
    evidence = json.loads(
        (ROOT / "docs/evidence/rigid-frame/pynite-comparison.json").read_text(encoding="utf-8")
    )
    assert evidence["kind"] == "SYNTHETIC_RIGID_FLOOR_PYNITE_STIFFNESS_COMPARISON"
    assert evidence["status"] == "PASS"
    assert evidence["reference"].startswith("PyNiteFEA 3.2.2")
    assert "not a native PyNite diaphragm" in evidence["reduction"]
    assert evidence["building_design_approved"] is False
    assert evidence["code_compliance_verified"] is False
    assert evidence["seismic_code_analysis_verified"] is False
    assert evidence["relative_tolerance"] == 1e-8
    assert evidence["action_absolute_tolerance_kn_or_kn_m"] == 2e-7
    assert evidence["displacement_absolute_tolerance_m_or_rad"] == 1e-11
    assert evidence["property_absolute_tolerance"] == 1e-12
    for key, filename in (
        ("comparison_tool_sha256", "tools/compare_rigid_pynite.py"),
        ("comparison_helper_sha256", "tools/compare_pynite_frame.py"),
        ("generator_sha256", "tools/generate_rigid_crosscheck.py"),
    ):
        assert evidence[key] == hashlib.sha256((ROOT / filename).read_bytes()).hexdigest()
    assert {control["alteration"] for control in evidence["negative_controls"]} == {
        "floor_force",
        "node_displacement",
        "member_action",
        "station_cut",
        "missing_translation",
        "translation_level",
        "node_level",
        "stiffness_factor",
    }
    assert all(item["status"] == "REFUSED" for item in evidence["negative_controls"])
    cases = evidence["cases"]
    assert len(cases) == 10
    assert {(case["direction"], case["sign"]) for case in cases} == {
        ("X", -1),
        ("X", 1),
        ("Y", -1),
        ("Y", 1),
    }
    assert any(case["manual_offset_m"] == 0 for case in cases)
    assert any(case["manual_offset_m"] < 0 for case in cases)
    assert any(case["manual_offset_m"] > 0 for case in cases)
    assert any(
        case["beam_inertia_factor"] == case["column_inertia_factor"] == 0.01 for case in cases
    )
    assert any(case["grid_bays"] == [3, 3] and case["storeys"] == 4 for case in cases)
    assert (
        sum(group["count"] for case in cases for group in case["comparison_groups"].values())
        == 33600
    )
    for case in cases:
        assert len(case["fixture_sha256"]) == len(case["result_hash"]) == 64
        nx, ny = case["grid_bays"]
        storeys = case["storeys"]
        floor_nodes = (nx + 1) * (ny + 1)
        assert case["physical_nodes"] == floor_nodes * (storeys + 1)
        members = case["members"]
        groups = case["comparison_groups"]
        assert groups["nodal_displacements"]["count"] == 6 * case["physical_nodes"]
        assert groups["floor_master_motions"]["count"] == 3 * storeys
        assert groups["support_reactions"]["count"] == 6 * floor_nodes
        assert groups["member_end_actions"]["count"] == 12 * members
        assert groups["station_cut_actions"]["count"] == 30 * members
        assert groups["component_extrema"]["count"] == 12 * members
        assert groups["extrema_at_reported_locations"]["count"] == 12 * members
        assert groups["relative_translations"]["count"] == 4 * storeys * floor_nodes
        for group in groups.values():
            assert group["count"] > 0
            assert math.isfinite(group["max_absolute_difference"])
            assert 0 <= group["max_absolute_difference"] < 2e-7
        for name in ("nodal_displacements", "floor_master_motions", "relative_translations"):
            assert groups[name]["max_absolute_difference"] < 1e-11
        if case["manual_offset_m"]:
            assert case["maximum_floor_rotation_rad"] > 1e-7
