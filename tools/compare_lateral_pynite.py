"""Independently compare synthetic manual combinations and lateral patterns with PyNite.

Run in a separate PyNite environment. No Struct AI modules are imported. The two programs
share Euler-Bernoulli and idealised-grid assumptions; this is not code or project approval.
Units: kN, m and radians.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
from importlib.metadata import version
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.compare_pynite_frame import (  # noqa: E402
    ACTION_ABS_TOL,
    COMBO,
    COMPONENTS,
    DISPLACEMENT_ABS_TOL,
    REL_TOL,
    Measurements,
    _compare_case,
    _cut,
    _digest,
    _extrema,
    _reference_model,
    _to_app_axes,
)

LOAD_FIELDS = (
    "x_beam_down_kn_m",
    "y_beam_down_kn_m",
    "joint_fx_kn",
    "joint_fy_kn",
    "joint_fz_kn",
)


def _checked_result(payload: dict[str, Any], expected_revision: str) -> dict[str, Any]:
    result = payload["result"]
    if (
        _digest(result) != payload["result_hash"]
        or result["analysis_revision"] != expected_revision
    ):
        raise AssertionError("Result hash or revision differs")
    if result["building_design_available"] or result["verified_code_compliance"]:
        raise AssertionError("Unexpected building or code-compliance claim")
    return result


def _frame_vectors(case: dict[str, Any], nodes: dict[Any, Any], members: dict[Any, Any], stats):
    """Compare all nodal responses, end actions, cuts, extrema and their locations."""
    r = case["result"]
    if _digest(r) != case["result_hash"]:
        raise AssertionError("Inner case hash differs")
    positions = {node["tag"]: tuple(node["position_m"]) for node in r["nodes"]}
    if set(positions.values()) != set(nodes) or len(positions) != len(nodes):
        raise AssertionError("Node positions differ from independently constructed model")
    for node in r["nodes"]:
        ref = nodes[tuple(node["position_m"])]
        values = [getattr(ref, key)[COMBO] for key in ("DX", "DY", "DZ", "RX", "RY", "RZ")]
        stats.vector(
            "nodal_displacements", node["displacement"], _to_app_axes(values), str(node["tag"])
        )
    expected_supports = {position for position in nodes if position[2] == 0}
    if {tuple(s["position_m"]) for s in r["supports"]} != expected_supports:
        raise AssertionError("Support positions differ")
    for support in r["supports"]:
        ref = nodes[tuple(support["position_m"])]
        values = [
            getattr(ref, key)[COMBO]
            for key in ("RxnFX", "RxnFY", "RxnFZ", "RxnMX", "RxnMY", "RxnMZ")
        ]
        stats.vector(
            "support_reactions", support["reaction"], _to_app_axes(values), str(support["node"])
        )
    groups = {group["member_tag"]: group for group in r["member_stations"]}
    if len(r["members"]) != len(members) or len(groups) != len(members):
        raise AssertionError("Member count differs")
    axes = {
        "column": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
        "x_beam": ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
        "y_beam": ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
    }
    for member in r["members"]:
        tag, kind = member["tag"], member["kind"]
        key = (kind, positions[member["node_i"]], positions[member["node_j"]])
        ref = members[key]
        for row, expected in zip(ref.T()[:3, :3], axes[kind], strict=True):
            if any(abs(float(a) - b) > 1e-12 for a, b in zip(row, expected, strict=True)):
                raise AssertionError(f"Local axes differ for member {tag}")
        sub_members = list(ref.sub_members.values())
        if len(sub_members) != 1:
            raise AssertionError("Unexpected member subdivision")
        stats.vector(
            "member_end_actions",
            member["local_end_actions"],
            sub_members[0].f(COMBO).reshape(-1),
            str(tag),
        )
        group = groups[tag]
        for station in group["stations"]:
            stats.vector(
                "station_cut_actions",
                station["local_cut_actions"],
                _cut(ref, station["x_m"]),
                f"member {tag} at {station['x_m']}",
            )
        for index, (component, limits) in enumerate(
            zip(group["component_extrema"], _extrema(ref), strict=True)
        ):
            if component["component"] != COMPONENTS[index]:
                raise AssertionError("Component ordering differs")
            for extreme, expected in zip(("minimum", "maximum"), limits, strict=True):
                stats.compare(
                    "single_case_extrema", component[extreme], expected, f"{tag} {extreme}"
                )
                stats.compare(
                    "single_case_extrema_at_location",
                    component[extreme],
                    _cut(ref, component[f"{extreme}_x_m"])[index],
                    f"{tag} {extreme}",
                )


def compare_lateral(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    outer = _checked_result(payload, "regular-elastic-grid-prescribed-lateral-v1")
    if outer["seismic_code_analysis_available"]:
        raise AssertionError("Unexpected seismic-code capability claim")
    request, case = outer["inputs"], outer["case"]
    grid = request["grid"]
    case_input = dict(case["result"]["inputs"])
    reported_extras = case_input.pop("joint_extra_by_node_kn")
    if case_input != grid or len(request["storey_weights_kn"]) != grid["storeys"]:
        raise AssertionError("The solved geometry or number of weights differs from manual input")
    weights = request["storey_weights_kn"]
    levels = [i * grid["storey_height_m"] for i in range(1, grid["storeys"] + 1)]
    terms = [w * h ** request["height_exponent"] for w, h in zip(weights, levels, strict=True)]
    total = sum(terms)
    direction, eccentricity = request["direction"], request["eccentricity_m"]
    coordinates = [
        (row, col, col * grid["bay_x_m"], row * grid["bay_y_m"])
        for row in range(grid["y_bays"] + 1)
        for col in range(grid["x_bays"] + 1)
    ]
    center = (
        grid["y_bays"] * grid["bay_y_m"] / 2
        if direction == "X"
        else grid["x_bays"] * grid["bay_x_m"] / 2
    )
    offsets = [((y if direction == "X" else x) - center) for _, _, x, y in coordinates]
    divisor = sum(offset**2 for offset in offsets)
    model, nodes, members = _reference_model(grid)
    stats, extras = Measurements(), []
    for level, (height, term, floor) in enumerate(
        zip(levels, terms, outer["storey_forces"], strict=True), start=1
    ):
        force = request["signed_total_force_kn"] * term / total
        expected_moment = force * eccentricity * (-1 if direction == "X" else 1)
        if floor["storey"] != level or len(floor["joints"]) != len(coordinates):
            raise AssertionError("Storey or joint force counts differ")
        stats.compare("prescribed_distribution", floor["height_m"], height, str(level))
        stats.compare("prescribed_distribution", floor["weight_kn"], weights[level - 1], str(level))
        stats.compare("prescribed_distribution", floor["fraction"], term / total, str(level))
        stats.compare("prescribed_distribution", floor["lateral_force_kn"], force, str(level))
        stats.compare(
            "prescribed_distribution",
            floor["moment_about_grid_center_kn_m"],
            expected_moment,
            str(level),
        )
        for (row, col, x, y), offset, actual in zip(
            coordinates, offsets, floor["joints"], strict=True
        ):
            value = force / len(coordinates) + force * eccentricity * offset / divisor
            expected = [value, 0, 0] if direction == "X" else [0, value, 0]
            tag = 1 + (level * (grid["y_bays"] + 1) + row) * (grid["x_bays"] + 1) + col
            if actual["node"] != tag or actual["position_xy_m"] != [x, y]:
                raise AssertionError("Reported joint identity differs")
            stats.vector("prescribed_distribution", actual["force_kn"], expected, str(tag))
            extras.append(expected)
            ref_node = nodes[(x, y, height)]
            model.add_node_load(
                ref_node.name,
                "FX" if direction == "X" else "FZ",
                value if direction == "X" else -value,
                case="fixture",
            )
    if len(extras) != len(reported_extras):
        raise AssertionError("Solved node additions differ in number")
    for i, (actual, expected) in enumerate(zip(reported_extras, extras, strict=True)):
        stats.vector("prescribed_distribution", actual, expected, f"solver extra {i}")
    model.analyze_linear(sparse=False)
    _frame_vectors(case, nodes, members, stats)
    by_tag = {node["tag"]: tuple(node["position_m"]) for node in case["result"]["nodes"]}
    expected_pairs = []
    for level in range(1, grid["storeys"] + 1):
        for row, col, x, y in coordinates:
            upper = 1 + (level * (grid["y_bays"] + 1) + row) * (grid["x_bays"] + 1) + col
            lower = upper - (grid["x_bays"] + 1) * (grid["y_bays"] + 1)
            expected_pairs.append((level, lower, upper, [x, y]))
    if len(outer["storey_translations"]) != len(expected_pairs):
        raise AssertionError("Storey translation count differs")
    for drift, (level, lower_tag, upper_tag, xy) in zip(
        outer["storey_translations"], expected_pairs, strict=True
    ):
        if (drift["storey"], drift["lower_node"], drift["upper_node"], drift["position_xy_m"]) != (
            level,
            lower_tag,
            upper_tag,
            xy,
        ):
            raise AssertionError("Storey translation identity differs")

        def displacements(tag):
            reference = nodes[by_tag[tag]]
            return _to_app_axes(
                [getattr(reference, key)[COMBO] for key in ("DX", "DY", "DZ", "RX", "RY", "RZ")]
            )

        lower, upper = displacements(drift["lower_node"]), displacements(drift["upper_node"])
        for axis, key in ((0, "dx_m"), (1, "dy_m")):
            expected = upper[axis] - lower[axis]
            stats.compare("nodal_displacements", drift[key], expected, key)
            stats.compare(
                "nodal_displacements",
                drift[key.replace("_m", "_over_height")],
                expected / grid["storey_height_m"],
                key,
            )
    max_torsion = max(abs(m["local_end_actions"][3]) for m in case["result"]["members"])
    if max_torsion <= 1e-6:
        raise AssertionError("Synthetic offset case did not exercise nonzero member torsion")
    return {
        "fixture": path.name,
        "fixture_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "result_hash": payload["result_hash"],
        "nodes": len(case["result"]["nodes"]),
        "members": len(case["result"]["members"]),
        "maximum_member_end_torsion_kn_m": max_torsion,
        "comparison_groups": stats.groups,
    }


def compare_combination(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    outer = _checked_result(payload, "regular-elastic-grid-manual-combination-v1")
    pair, inputs = outer["pair"], outer["inputs"]
    pair_result = _checked_result(pair, "regular-elastic-grid-two-case-v1")
    if pair_result["inputs"] != inputs["pair"]:
        raise AssertionError("Source pair differs from the explicit inputs")
    a, b, combined = pair_result["case_a"], pair_result["case_b"], outer["combined"]
    source_a = inputs["pair"]["case_a"]
    source_b = source_a | inputs["pair"]["case_b"]
    if a["result"]["inputs"] != source_a or b["result"]["inputs"] != source_b:
        raise AssertionError("Source-case loads differ from explicit inputs")
    expected = dict(source_a)
    for key in LOAD_FIELDS:
        expected[key] = math.fsum(
            (inputs["factor_a"] * source_a[key], inputs["factor_b"] * source_b[key])
        )
    if combined["result"]["inputs"] != expected:
        raise AssertionError("Factored loads differ from explicit source loads and factors")
    stats = Measurements()
    for case in (a, b, combined):
        _compare_case(case, stats)
    return {
        "fixture": path.name,
        "fixture_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "result_hash": payload["result_hash"],
        "solved_cases_compared": 3,
        "comparison_groups": stats.groups,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lateral", nargs="+", type=Path, required=True)
    parser.add_argument("--combination", nargs="+", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if version("PyNiteFEA") != "3.2.2":
        raise SystemExit("This tool requires separately installed PyNiteFEA 3.2.2")
    evidence = {
        "kind": "SYNTHETIC_PRESCRIBED_LATERAL_AND_COMBINATION_CROSSCHECK",
        "status": "PASS",
        "reference": "PyNiteFEA 3.2.2 (separate test environment, MIT license)",
        "numpy": version("numpy"),
        "scipy": version("scipy"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "comparison_tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "comparison_helper_sha256": hashlib.sha256(
            Path(__file__).with_name("compare_pynite_frame.py").read_bytes()
        ).hexdigest(),
        "generator_sha256": hashlib.sha256(
            Path(__file__).with_name("generate_lateral_crosscheck.py").read_bytes()
        ).hexdigest(),
        "relative_tolerance": REL_TOL,
        "action_absolute_tolerance_kn_or_kn_m": ACTION_ABS_TOL,
        "displacement_absolute_tolerance_m_or_rad": DISPLACEMENT_ABS_TOL,
        "building_design_approved": False,
        "code_compliance_verified": False,
        "seismic_code_analysis_verified": False,
        "limitations": [
            "Shared idealised Euler-Bernoulli assumptions; not independent physical validation.",
            "Manual force distributions and offsets are not code seismic action rules.",
            "No real building, member design, code combinations or engineering approval evaluated.",
        ],
        "combinations": [compare_combination(path) for path in args.combination],
        "lateral_patterns": [compare_lateral(path) for path in args.lateral],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(evidence, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
