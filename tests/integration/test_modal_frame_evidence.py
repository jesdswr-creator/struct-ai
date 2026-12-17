"""Recorded comparison provenance; this test does not rerun PyNite or approve design."""

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_modal_crosscheck_record_is_bound_scoped_and_complete():
    evidence = json.loads(
        (ROOT / "docs/evidence/modal-frame/pynite-comparison.json").read_text(encoding="utf-8")
    )
    assert evidence["kind"] == "SYNTHETIC_RIGID_FLOOR_MODAL_PYNITE_COMPARISON"
    assert evidence["status"] == "PASS"
    assert evidence["reference"] == "PyNiteFEA 3.2.2; NumPy 2.4.6; SciPy 1.17.1"
    assert "not native PyNite diaphragm or modal solver" in evidence["reduction"]
    assert evidence["building_design_approved"] is False
    assert evidence["code_compliance_verified"] is False
    assert evidence["response_spectrum_verified"] is False
    assert evidence["relative_tolerance"] == 6e-8
    assert evidence["eigenvalue_absolute_tolerance_per_s2"] == 2e-5
    assert evidence["shape_absolute_tolerance"] == 3e-9
    assert evidence["projector_absolute_tolerance"] == 2e-7
    for key, filename in (
        ("comparison_tool_sha256", "tools/compare_modal_pynite.py"),
        ("reference_helper_sha256", "tools/compare_pynite_frame.py"),
        ("generator_sha256", "tools/generate_modal_crosscheck.py"),
    ):
        assert evidence[key] == hashlib.sha256((ROOT / filename).read_bytes()).hexdigest()
    assert {control["alteration"] for control in evidence["negative_controls"]} == {
        "eigenvalue",
        "frequency",
        "node_shape",
        "node_identity",
        "floor_shape",
        "effective_mass",
        "mass_ratio",
        "mass",
        "inertia_factor",
        "missing_mode",
    }
    assert all(control["status"] == "REFUSED" for control in evidence["negative_controls"])
    cases = evidence["cases"]
    assert len(cases) == 7
    assert any(case["grid_bays"] == [3, 3] and case["storeys"] == 4 for case in cases)
    assert any(any(last > first for first, last in case["eigenspace_groups"]) for case in cases)
    assert (
        sum(group["count"] for case in cases for group in case["comparison_groups"].values())
        == 12873
    )
    for case in cases:
        assert len(case["fixture_sha256"]) == len(case["result_hash"]) == 64
        nx, ny = case["grid_bays"]
        levels = case["storeys"]
        assert case["physical_nodes"] == (nx + 1) * (ny + 1) * (levels + 1)
        assert case["modes"] == 3 * levels
        groups = case["comparison_groups"]
        assert groups["total_mass"]["count"] == 1
        for name in ("eigenvalues", "periods", "frequencies"):
            assert groups[name]["count"] == case["modes"]
        assert groups["nodal_shapes"]["count"] == 6 * case["physical_nodes"] * case["modes"]
        for name in ("participation", "effective_mass", "mass_ratios"):
            assert groups[name]["count"] == 2 * case["modes"]
        assert groups["subspace_projectors"]["count"] == (
            len(case["eigenspace_groups"]) * case["modes"] ** 2
        )
        assert groups["cumulative_mass_ratio"]["count"] == 2
        for name, group in groups.items():
            maximum = group["max_absolute_difference"]
            assert group["count"] > 0 and math.isfinite(maximum) and maximum >= 0
            # Recorded maxima for this particular reference run, not universal tolerances.
            bound = 2e-5 if name == "eigenvalues" else 2e-9
            assert maximum < bound
