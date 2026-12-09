"""Independent direct-load PyNite comparison for mixed multi-case frames.

This imports NO Struct AI implementation. It reconstructs panel reactions and the
prescribed joint-force patterns from the explicit inputs, applies all named load cases
and solves each signed combination directly in PyNiteFEA. Shared idealised elastic
assumptions are NOT code validation, seismic analysis or building/member approval.
Units: kN, m, radians. Run using the separate PyNite environment.
"""

from __future__ import annotations

import argparse
import copy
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
    COMPONENTS,
    DISPLACEMENT_ABS_TOL,
    REL_TOL,
    Measurements,
    _digest,
    _reference_model,
    _to_app_axes,
)
from tools.compare_surface_frame_pynite import (  # noqa: E402
    _geometry,
    _independent_panel_reactions,
)


def _resultant(
    point: tuple[float, float, float], force: tuple[float, float, float]
) -> tuple[float, ...]:
    x, y, z = point
    fx, fy, fz = force
    return fx, fy, fz, y * fz - z * fy, z * fx - x * fz, x * fy - y * fx


def _cut(member: Any, x: float, combo: str) -> tuple[float, ...]:
    """Translate PyNite's diagram signs to positive-face app actions."""
    return (
        -member.axial(x, combo),
        -member.shear("Fy", x, combo),
        -member.shear("Fz", x, combo),
        -member.torque(x, combo),
        member.moment("My", x, combo),
        -member.moment("Mz", x, combo),
    )


def _extrema(member: Any, combo: str) -> tuple[tuple[float, float], ...]:
    return (
        (-member.max_axial(combo), -member.min_axial(combo)),
        (-member.max_shear("Fy", combo), -member.min_shear("Fy", combo)),
        (-member.max_shear("Fz", combo), -member.min_shear("Fz", combo)),
        (-member.max_torque(combo), -member.min_torque(combo)),
        (member.min_moment("My", combo), member.max_moment("My", combo)),
        (-member.max_moment("Mz", combo), -member.min_moment("Mz", combo)),
    )


def _source_loads(
    entry: dict[str, Any],
    grid: dict[str, Any],
    model: Any,
    nodes: dict[Any, Any],
    members: dict[Any, Any],
) -> tuple[float, ...]:
    name, outer = entry["name"], entry["source"]
    result = outer["result"]
    if _digest(result) != outer["result_hash"]:
        raise AssertionError(f"Source {name} hash differs")
    request = result["inputs"]
    if request["grid"] != grid:
        raise AssertionError("Reference comparison expects identical blank-load grids")
    vectors = []
    if result["analysis_revision"] == "regular-elastic-grid-surface-load-v1":
        if request["component"] not in ("DEAD", "IMPOSED"):
            raise AssertionError("Unknown surface load component")
        surface = request["surface_run"]
        if _digest(surface["result"]) != surface["result_hash"]:
            raise AssertionError("Surface source hash differs")
        inputs = surface["result"]["inputs"]
        reactions = _independent_panel_reactions(inputs, request["component"])
        for (level, kind, row, col), line in reactions.items():
            geom = _geometry(grid, level, kind, row, col)
            member = members[geom]
            model.add_member_dist_load(member.name, "FY", -line, -line, case=name)
            start, end = geom[1:]
            length = math.dist(start, end)
            midpoint = tuple((a + b) / 2 for a, b in zip(start, end, strict=True))
            vectors.append(_resultant(midpoint, (0.0, 0.0, -line * length)))
    elif result["analysis_revision"] == "regular-elastic-grid-prescribed-lateral-v1":
        if result["seismic_code_analysis_available"]:
            raise AssertionError("Lateral source cannot claim seismic analysis")
        coords = [
            (col * grid["bay_x_m"], row * grid["bay_y_m"])
            for row in range(grid["y_bays"] + 1)
            for col in range(grid["x_bays"] + 1)
        ]
        weights = request["storey_weights_kn"]
        levels = [level * grid["storey_height_m"] for level in range(1, grid["storeys"] + 1)]
        terms = [
            weight * height ** request["height_exponent"]
            for weight, height in zip(weights, levels, strict=True)
        ]
        direction, e = request["direction"], request["eccentricity_m"]
        center = (
            grid["y_bays"] * grid["bay_y_m"] / 2
            if direction == "X"
            else grid["x_bays"] * grid["bay_x_m"] / 2
        )
        offsets = [(y if direction == "X" else x) - center for x, y in coords]
        divisor = sum(offset**2 for offset in offsets)
        for height, term in zip(levels, terms, strict=True):
            force = request["signed_total_force_kn"] * term / sum(terms)
            for (x, y), offset in zip(coords, offsets, strict=True):
                value = force / len(coords) + force * e * offset / divisor
                point = (x, y, height)
                model.add_node_load(
                    nodes[point].name,
                    "FX" if direction == "X" else "FZ",
                    value if direction == "X" else -value,
                    case=name,
                )
                vectors.append(
                    _resultant(point, (value, 0.0, 0.0) if direction == "X" else (0.0, value, 0.0))
                )
    else:
        raise AssertionError(f"Unexpected fixture source type: {result['analysis_revision']}")
    if not vectors:
        raise AssertionError("Expected explicit source loads")
    return tuple(math.fsum(v[i] for v in vectors) for i in range(6))


def compare_payload(payload: dict[str, Any], probes: dict[str, Any]) -> dict[str, Any]:
    result = payload["result"]
    if _digest(result) != payload["result_hash"] or probes["result_hash"] != payload["result_hash"]:
        raise AssertionError("Multi-case or probe hash differs")
    if result["analysis_revision"] != "regular-elastic-grid-multicase-v1" or any(
        result[name] is not False
        for name in (
            "building_design_available",
            "verified_code_compliance",
            "seismic_analysis_available",
            "complete_combinations_available",
            "member_design_available",
        )
    ):
        raise AssertionError("Wrong revision or unsupported capability claim")
    inputs = result["inputs"]
    sources = inputs["sources"]
    grid = sources[0]["source"]["result"]["inputs"]["grid"]
    if any(
        grid[key] != 0
        for key in (
            "x_beam_down_kn_m",
            "y_beam_down_kn_m",
            "joint_fx_kn",
            "joint_fy_kn",
            "joint_fz_kn",
        )
    ):
        raise AssertionError("Independent fixture requires zero base loads")
    model, nodes, members = _reference_model(grid)
    loads = [_source_loads(source, grid, model, nodes, members) for source in sources]
    for specification in inputs["combinations"]:
        factors = {
            source["name"]: factor
            for source, factor in zip(sources, specification["factors"], strict=True)
        }
        model.add_load_combo(specification["name"], factors)
    model.analyze_linear(sparse=False)
    first = sources[0]["source"]["result"]["case"]["result"]
    positions = {node["tag"]: tuple(node["position_m"]) for node in first["nodes"]}
    if len(positions) != len(nodes) or set(positions.values()) != set(nodes):
        raise AssertionError("Node geometry differs")
    reference_members = {}
    for member in first["members"]:
        geom = member["kind"], positions[member["node_i"]], positions[member["node_j"]]
        reference_members[member["tag"]] = members[geom]
    if len(reference_members) != len(members):
        raise AssertionError("Member geometry differs")
    expected_supports = {support["node"] for support in first["supports"]}
    if len(expected_supports) != len(first["supports"]):
        raise AssertionError("Duplicate source support tags")
    stats = Measurements()
    responses = {response["name"]: response for response in result["combinations"]}
    if set(responses) != {spec["name"] for spec in inputs["combinations"]}:
        raise AssertionError("Combination identities differ")
    for specification in inputs["combinations"]:
        name, factors = specification["name"], specification["factors"]
        response = responses[name]
        stats.vector(
            "applied_resultants",
            response["applied_resultant"],
            [
                math.fsum(factor * load[i] for factor, load in zip(factors, loads, strict=True))
                for i in range(6)
            ],
            name,
        )
        if (
            len(response["nodes"]) != len(nodes)
            or {item["node"] for item in response["nodes"]} != set(positions)
            or len(response["supports"]) != len(expected_supports)
            or {item["node"] for item in response["supports"]} != expected_supports
            or len(response["members"]) != len(members)
            or {item["member_tag"] for item in response["members"]} != set(reference_members)
        ):
            raise AssertionError("Response topology identities or counts differ")
        for node in response["nodes"]:
            ref = nodes[positions[node["node"]]]
            vector = [getattr(ref, key)[name] for key in ("DX", "DY", "DZ", "RX", "RY", "RZ")]
            stats.vector(
                "nodal_displacements",
                node["displacement"],
                _to_app_axes(vector),
                f"{name} node {node['node']}",
            )
        for support in response["supports"]:
            ref = nodes[positions[support["node"]]]
            vector = [
                getattr(ref, key)[name]
                for key in ("RxnFX", "RxnFY", "RxnFZ", "RxnMX", "RxnMY", "RxnMZ")
            ]
            stats.vector(
                "support_reactions",
                support["reaction"],
                _to_app_axes(vector),
                f"{name} support {support['node']}",
            )
        for item in response["members"]:
            ref = reference_members[item["member_tag"]]
            subs = list(ref.sub_members.values())
            if len(subs) != 1:
                raise AssertionError("Unexpected PyNite subdivision")
            stats.vector(
                "member_end_actions",
                item["local_end_actions"],
                subs[0].f(name).reshape(-1),
                f"{name} member {item['member_tag']}",
            )
    if len(probes["members"]) != len(reference_members) or {
        item["tag"] for item in probes["members"]
    } != set(reference_members):
        raise AssertionError("Missing or duplicate member probes")
    interior_extrema = 0
    for probe in probes["members"]:
        ref = reference_members[probe["tag"]]
        expected_cuts = {
            (name, ref.L() * fraction)
            for name in responses
            for fraction in (0.0, 0.137, 0.5, 0.83, 1.0)
        }
        if (
            len(probe["cuts"]) != len(expected_cuts)
            or {(item["combination"], item["x_m"]) for item in probe["cuts"]} != expected_cuts
        ):
            raise AssertionError("Missing or duplicate concurrent cut probes")
        for cut in probe["cuts"]:
            stats.vector(
                "concurrent_six_action_cuts",
                cut["actions"],
                _cut(ref, cut["x_m"], cut["combination"]),
                f"{cut['combination']} member {probe['tag']} x={cut['x_m']}",
            )
        if [item["component"] for item in probe["extrema"]] != list(COMPONENTS):
            raise AssertionError("Extrema order differs")
        ref_extrema = [_extrema(ref, name) for name in responses]
        for index, extreme in enumerate(probe["extrema"]):
            for key, operation, offset in (("minimum", min, 0), ("maximum", max, 1)):
                name, x, actions = extreme[key]
                if 0 < x < ref.L():
                    interior_extrema += 1
                stats.vector(
                    "extrema_concurrent_actions",
                    actions,
                    _cut(ref, x, name),
                    f"{key} {extreme['component']} member {probe['tag']}",
                )
                stats.compare(
                    "component_extrema",
                    actions[index],
                    operation(values[index][offset] for values in ref_extrema),
                    f"{key} {extreme['component']} member {probe['tag']}",
                )
    if not interior_extrema:
        raise AssertionError("Fixture did not exercise interior member extrema")
    return {
        "result_hash": payload["result_hash"],
        "nodes": len(nodes),
        "members": len(members),
        "sources": len(sources),
        "combinations": len(responses),
        "interior_extrema": interior_extrema,
        "scalar_comparisons": sum(group["count"] for group in stats.groups.values()),
        "comparison_groups": stats.groups,
    }


def _negative_controls(payload: dict[str, Any], probes: dict[str, Any]) -> list[str]:
    failures = []
    for label in ("support", "concurrent-cut", "surface-pressure"):
        altered, checked_probes = copy.deepcopy(payload), copy.deepcopy(probes)
        if label == "support":
            altered["result"]["combinations"][0]["supports"][0]["reaction"][2] += 1
        elif label == "concurrent-cut":
            checked_probes["members"][0]["cuts"][0]["actions"][1] += 1
        else:
            source = altered["result"]["inputs"]["sources"][0]["source"]
            surface = source["result"]["inputs"]["surface_run"]
            surface["result"]["inputs"]["dead_kn_m2"][0] += 1
            surface["result_hash"] = _digest(surface["result"])
            source["result_hash"] = _digest(source["result"])
        altered["result_hash"] = _digest(altered["result"])
        checked_probes["result_hash"] = altered["result_hash"]
        try:
            compare_payload(altered, checked_probes)
        except (AssertionError, KeyError, ValueError) as error:
            failures.append(f"{label}: rejected ({error})")
        else:
            raise AssertionError(f"Independent comparator did not reject {label} tampering")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("probes", type=Path)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    payload = json.loads(args.result.read_text(encoding="utf-8"))
    probes = json.loads(args.probes.read_text(encoding="utf-8"))
    comparison = compare_payload(payload, probes)
    comparison["negative_controls"] = _negative_controls(payload, probes)
    inputs = payload["result"]["inputs"]
    source_inputs = []
    for entry in inputs["sources"]:
        source = entry["source"]["result"]
        request = dict(source["inputs"])
        request.pop("grid")
        if "surface_run" in request:
            request["surface_inputs"] = request.pop("surface_run")["result"]["inputs"]
        source_inputs.append(
            {"name": entry["name"], "type": source["analysis_revision"], "inputs": request}
        )
    tool_paths = (
        "tools/generate_multicase_crosscheck.py",
        "tools/compare_multicase_pynite.py",
        "tools/compare_pynite_frame.py",
        "tools/compare_surface_frame_pynite.py",
        "struct_ai/arms/frame_multicase.py",
        "struct_ai/arms/frame_stations.py",
    )
    evidence = {
        "scope": "Synthetic direct-load comparison only; not code, seismic or design verification",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "pynite": version("PyNiteFEA"),
        "tolerances": {
            "relative": REL_TOL,
            "absolute_actions": ACTION_ABS_TOL,
            "absolute_displacements": DISPLACEMENT_ABS_TOL,
        },
        "grid": inputs["sources"][0]["source"]["result"]["inputs"]["grid"],
        "source_inputs": source_inputs,
        "factor_rows": inputs["combinations"],
        "result_file_sha256": hashlib.sha256(args.result.read_bytes()).hexdigest(),
        "probes_file_sha256": hashlib.sha256(args.probes.read_bytes()).hexdigest(),
        "tool_source_sha256": {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in tool_paths
        },
        "comparison": comparison,
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(
        json.dumps(evidence, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(evidence, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
