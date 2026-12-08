"""Reproduce a bounded EQ26 chart-sensitivity study; not a chart or design implementation.

This research script imports the independently integrated test reference, not the application
column solver or an SP16 chart. It evaluates a hypothetical twenty-equal-bar section and the
existing literal mixed-cage fixtures. Output is diagnostic only and must not be used for design.
Units: N, mm, N/mm² internally; output keys carry their units.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.column_reference import (  # noqa: E402
    hand_state,
    independent_capacity,
    midpoint_state,
    reference_bars,
)

FIXTURE = ROOT / "struct_ai/gui/resources/references/eq26_inputs.json"
REFERENCE = ROOT / "tests/column_reference.py"


def fingerprint(path: Path) -> str:
    """Identify the local source used for reproduction, not authenticate it. Units: none."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def twenty_bar_request(base: dict[str, Any], fck: float, steel_area_mm2: float) -> dict[str, Any]:
    """Make a separate equal-bar idealisation; never modify the mixed-bar source. Units: mm, MPa."""
    request = copy.deepcopy(base)
    request["materials"]["fck_n_mm2"] = fck
    request["cage"] = {
        "arrangement": "SYMMETRIC_RECTANGULAR_PERIMETER",
        "bar_diameter_mm": math.sqrt(steel_area_mm2 / (20 * math.pi / 4)),
        "bars_per_width_face": 6,
        "bars_per_depth_face": 6,
        "centroid_from_x_face_mm": 50.0,
        "centroid_from_y_face_mm": 50.0,
        "section_location": "OUTSIDE_LAP_ZONE",
    }
    return request


def section_point(request: dict[str, Any], target_kn: float) -> dict[str, float]:
    """Invert hand equilibrium and crosscheck one state with midpoint quadrature. Units: keys."""
    x, moment_n_mm = independent_capacity(request, "X", target_kn * 1000)
    axial_n, hand_moment, _, _, high, low = hand_state(request, "X", x)
    midpoint_n, midpoint_moment = midpoint_state(request, "X", high, low, slices=20_000)
    if not math.isclose(axial_n, target_kn * 1000, rel_tol=0, abs_tol=1e-5):
        raise AssertionError("Independent root did not equilibrate the declared axial load")
    if not math.isclose(hand_moment, moment_n_mm, rel_tol=1e-12, abs_tol=1e-5):
        raise AssertionError("Hand moment does not match the inversion result")
    if not math.isclose(midpoint_n, axial_n, rel_tol=2e-8, abs_tol=1e-4):
        raise AssertionError("Midpoint and hand axial integration disagree")
    if not math.isclose(midpoint_moment, moment_n_mm, rel_tol=2e-8, abs_tol=1e-3):
        raise AssertionError("Midpoint and hand moment integration disagree")
    return {
        "neutral_axis_mm": x,
        "target_compression_kn": target_kn,
        "moment_kn_m": moment_n_mm / 1e6,
        "axial_residual_n": axial_n - target_kn * 1000,
        "midpoint_axial_error_n": midpoint_n - axial_n,
        "midpoint_moment_error_n_mm": midpoint_moment - moment_n_mm,
    }


def idealised_point(
    base: dict[str, Any], fck: float, p_over_fck: float, pu_over_fck_bd: float
) -> dict[str, float]:
    """Twenty equal bars at a specified independent M20/M25 point. Units: keys."""
    b = base["geometry"]["width_x_mm"]
    d = base["geometry"]["depth_y_mm"]
    area = p_over_fck * fck * b * d / 100
    request = twenty_bar_request(base, fck, area)
    bars = reference_bars(request)
    if len(bars) != 20 or not math.isclose(sum(bar[2] for bar in bars), area, rel_tol=1e-12):
        raise AssertionError("The declared twenty-bar area was not reconstructed")
    target_kn = pu_over_fck_bd * fck * b * d / 1000
    point = section_point(request, target_kn)
    coefficient = point["moment_kn_m"] * 1e6 / (fck * b * d**2)
    return point | {
        "fck_n_mm2": fck,
        "p_over_fck": p_over_fck,
        "pu_over_fck_bd": pu_over_fck_bd,
        "steel_area_mm2": area,
        "equal_bar_diameter_mm": request["cage"]["bar_diameter_mm"],
        "moment_over_fck_bd2": coefficient,
        "coefficient_scaled_to_m25_kn_m": coefficient * 25 * b * d**2 / 1e6,
    }


def study() -> dict[str, Any]:
    """Construct the fixed historical example and explicit counterfactuals. Units: keys."""
    catalogue = json.loads(FIXTURE.read_text(encoding="utf-8"))
    cases = {case["id"]: case for case in catalogue["cases"]}
    case_a = cases["EQ26_T27_C12_A"]
    case_b = cases["EQ26_T27_C12_B"]
    a, b = case_a["input"], case_b["input"]
    printed = case_a["printed"]
    if (a["geometry"], a["materials"], a["factored_compression_kn"]) != (
        b["geometry"],
        b["materials"],
        b["factored_compression_kn"],
    ):
        raise AssertionError("The two historical mixed-cage fixtures have different base inputs")
    width, depth = a["geometry"]["width_x_mm"], a["geometry"]["depth_y_mm"]
    fck = a["materials"]["fck_n_mm2"]
    area_a = math.fsum(bar[2] for bar in reference_bars(a))
    area_b = math.fsum(bar[2] for bar in reference_bars(b))
    if not math.isclose(area_a, area_b, rel_tol=1e-12):
        raise AssertionError("The two mixed-cage fixtures have different total steel areas")
    p_ratio = 100 * area_a / (width * depth * fck)
    actual_q = a["factored_compression_kn"] * 1000 / (fck * width * depth)
    printed_q = printed["pu_over_fck_b_d"]
    base_moment_scale = fck * width * depth**2 / 1e6
    lower = idealised_point(a, 20.0, 0.10, printed_q)
    actual_at_printed_q = idealised_point(a, 20.0, p_ratio, printed_q)
    upper = idealised_point(a, 20.0, 0.12, printed_q)
    fraction = (p_ratio - 0.10) / (0.12 - 0.10)
    interpolated_coefficient = lower["moment_over_fck_bd2"] + fraction * (
        upper["moment_over_fck_bd2"] - lower["moment_over_fck_bd2"]
    )
    rounded_upper = round(upper["moment_over_fck_bd2"], 2)
    rounded_upper_moment = rounded_upper * base_moment_scale
    x_moment = a["factored_moment_x_kn_m"]
    z_moment = a["factored_moment_y_kn_m"]
    printed_alpha = printed["alpha"]
    return {
        "kind": "EQ26_CHART_SENSITIVITY_NOT_A_DESIGN",
        "source": {
            "fixture_sha256": fingerprint(FIXTURE),
            "reference_sha256": fingerprint(REFERENCE),
            "script_sha256": fingerprint(Path(__file__).resolve()),
            "document_id": catalogue["source"]["document_id"],
            "attachment_sha256": catalogue["source"]["attachment_sha256"],
            "case_ids": [case_a["id"], case_b["id"]],
            "source_table": 27,
            "source_row": "12",
        },
        "limitations": {
            "is_sp16_chart_reproduction": False,
            "is_proof_of_author_method": False,
            "is_physical_cage_validation": False,
            "is_engineering_approval": False,
            "production_or_fixture_inputs_modified": False,
        },
        "historical_observations": {
            "printed_pu_over_fck_bd": printed_q,
            "printed_moment_coefficient": printed["moment_coefficient"],
            "printed_moment_capacity_kn_m": printed["moment_capacity_kn_m"],
            "printed_alpha": printed_alpha,
            "printed_utilisation": printed["utilisation"],
            "actual_compression_kn": a["factored_compression_kn"],
            "actual_moment_x_kn_m": x_moment,
            "actual_moment_z_kn_m": z_moment,
            "mixed_steel_area_mm2": area_a,
            "exact_p_over_fck": p_ratio,
            "exact_pu_over_fck_bd": actual_q,
            "m25_moment_scale_kn_m": base_moment_scale,
        },
        "independent_mixed_cage_actual_load": {
            "layout_a": section_point(a, a["factored_compression_kn"]),
            "layout_b": section_point(b, b["factored_compression_kn"]),
        },
        "twenty_equal_bar_idealisation": {
            "bar_count": 20,
            "centroid_offset_mm": 50.0,
            "row_coordinates_mm": [-200.0, -120.0, -40.0, 40.0, 120.0, 200.0],
            "row_area_fractions": [0.30, 0.10, 0.10, 0.10, 0.10, 0.30],
            "m25_actual_p_and_pu": idealised_point(a, fck, p_ratio, actual_q),
            "m20_actual_p_and_pu": idealised_point(a, 20.0, p_ratio, actual_q),
            "m20_actual_p_printed_pu": actual_at_printed_q,
            "m20_lower_curve_printed_pu": lower,
            "m20_upper_curve_printed_pu_counterfactual": upper,
            "interpolated_moment_coefficient": interpolated_coefficient,
            "interpolated_scaled_to_m25_kn_m": interpolated_coefficient * base_moment_scale,
        },
        "counterfactual_upper_curve_and_rounding": {
            "upper_p_over_fck": 0.12,
            "equivalent_m25_steel_area_mm2": 0.12 * fck * width * depth / 100,
            "rounded_moment_coefficient": rounded_upper,
            "rounded_coefficient_capacity_kn_m": rounded_upper_moment,
            "interaction_from_unrounded_capacity_and_printed_alpha": (
                (x_moment / rounded_upper_moment) ** printed_alpha
                + (z_moment / rounded_upper_moment) ** printed_alpha
            ),
        },
    }


def main() -> None:
    """Print a reproducible, deliberately non-normative record. Units: output keys."""
    print(json.dumps(study(), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
