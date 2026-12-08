"""Compare synthetic Struct AI frame results with separately installed PyNiteFEA 3.2.2.

Run in a separate PyNite virtual environment, after generating fixtures with the Struct AI
interpreter. This tool imports no Struct AI modules. Both programs use the same restricted
Euler-Bernoulli model; agreement is not a code check or engineering approval. Units: kN, m.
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

from Pynite import FEModel3D

COMPONENTS = ("Fx", "Fy", "Fz", "Mx", "My", "Mz")
COMBO = "Independent fixture"
REL_TOL = 1e-8
ACTION_ABS_TOL = 2e-7
DISPLACEMENT_ABS_TOL = 1e-11


class Measurements:
    """Fail on the first mismatch and retain numerical comparison counts/maxima."""

    def __init__(self) -> None:
        self.groups: dict[str, dict[str, Any]] = {}

    def compare(self, group: str, actual: Any, expected: Any, where: str) -> None:
        a, b = float(actual), float(expected)
        abs_tolerance = DISPLACEMENT_ABS_TOL if group == "nodal_displacements" else ACTION_ABS_TOL
        if not math.isfinite(a) or not math.isfinite(b):
            raise AssertionError(f"{group} {where}: nonfinite result {a}, {b}")
        diff = abs(a - b)
        if not math.isclose(a, b, rel_tol=REL_TOL, abs_tol=abs_tolerance):
            raise AssertionError(f"{group} {where}: Struct AI {a} differs from PyNite {b}")
        info = self.groups.setdefault(group, {"count": 0, "max_absolute_difference": 0.0})
        info["count"] += 1
        info["max_absolute_difference"] = max(info["max_absolute_difference"], diff)

    def vector(self, group: str, actual: Any, expected: Any, where: str) -> None:
        for index, (a, b) in enumerate(zip(actual, expected, strict=True)):
            self.compare(group, a, b, f"{where} component {index}")


def _digest(value: Any) -> str:
    text = json.dumps(
        value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _torsion_constant(a: float, b: float) -> float:
    """Independently evaluate the standard elastic rectangle series with 1,000 odd terms."""
    long, short = max(a, b), min(a, b)
    total = sum(math.tanh(n * math.pi * long / (2 * short)) / n**5 for n in range(1, 2001, 2))
    return long * short**3 / 3 * (1 - 192 * short * total / (math.pi**5 * long))


def _to_app_axes(v: Any) -> list[float]:
    """PyNite (X,Y,Z) = Struct AI (X,Z,-Y); use the inverse proper rotation."""
    return [float(v[0]), -float(v[2]), float(v[1]), float(v[3]), -float(v[5]), float(v[4])]


def _reference_model(inputs: dict[str, Any]) -> tuple[Any, dict[Any, Any], dict[Any, Any]]:
    """Recreate nodes, supports, sections, members and loads solely from explicit inputs."""
    model = FEModel3D()
    nx, ny, levels = inputs["x_bays"], inputs["y_bays"], inputs["storeys"]
    span_x, span_y, height = inputs["bay_x_m"], inputs["bay_y_m"], inputs["storey_height_m"]
    e, nu = inputs["elastic_modulus_mpa"] * 1000, inputs["poisson_ratio"]
    model.add_material("material", e, e / (2 * (1 + nu)), nu, 0)
    width, depth = inputs["beam_width_mm"] / 1000, inputs["beam_depth_mm"] / 1000
    cx, cy = inputs["column_x_mm"] / 1000, inputs["column_y_mm"] / 1000
    model.add_section(
        "beam",
        width * depth,
        width * depth**3 / 12,
        depth * width**3 / 12,
        _torsion_constant(width, depth),
    )
    model.add_section(
        "column", cx * cy, cy * cx**3 / 12, cx * cy**3 / 12, _torsion_constant(cx, cy)
    )
    node_names: dict[Any, str] = {}
    positions: dict[Any, tuple[float, float, float]] = {}
    for level in range(levels + 1):
        for row in range(ny + 1):
            for col in range(nx + 1):
                key = (level, row, col)
                name = f"N{level}_{row}_{col}"
                point = (col * span_x, row * span_y, level * height)
                node_names[key], positions[key] = name, point
                model.add_node(name, point[0], point[2], -point[1])
                if level == 0:
                    model.def_support(name, True, True, True, True, True, True)
                else:
                    for axis, value in (
                        ("FX", inputs["joint_fx_kn"]),
                        ("FY", inputs["joint_fz_kn"]),
                        ("FZ", -inputs["joint_fy_kn"]),
                    ):
                        model.add_node_load(name, axis, value, case="fixture")
    member_names: dict[Any, str] = {}

    def add(kind: str, i: Any, j: Any) -> None:
        name = f"M{len(member_names)}"
        section = "column" if kind == "column" else "beam"
        rotation = 90 if kind == "column" else -90
        model.add_member(name, node_names[i], node_names[j], "material", section, rotation=rotation)
        if kind != "column":
            load = -inputs["x_beam_down_kn_m" if kind == "x_beam" else "y_beam_down_kn_m"]
            model.add_member_dist_load(name, "FY", load, load, case="fixture")
        member_names[kind, positions[i], positions[j]] = name

    for level in range(1, levels + 1):
        for row in range(ny + 1):
            for col in range(nx + 1):
                add("column", (level - 1, row, col), (level, row, col))
        for row in range(ny + 1):
            for col in range(nx):
                add("x_beam", (level, row, col), (level, row, col + 1))
        for row in range(ny):
            for col in range(nx + 1):
                add("y_beam", (level, row, col), (level, row + 1, col))
    model.add_load_combo(COMBO, {"fixture": 1})
    model.analyze_linear(sparse=False)
    reference_nodes = {positions[key]: model.nodes[name] for key, name in node_names.items()}
    reference_members = {key: model.members[name] for key, name in member_names.items()}
    return model, reference_nodes, reference_members


def _cut(member: Any, x: float) -> tuple[float, ...]:
    """Convert PyNite diagram conventions to the app's positive-face cut convention."""
    return (
        -member.axial(x, COMBO),
        -member.shear("Fy", x, COMBO),
        -member.shear("Fz", x, COMBO),
        -member.torque(x, COMBO),
        member.moment("My", x, COMBO),
        -member.moment("Mz", x, COMBO),
    )


def _extrema(member: Any) -> tuple[tuple[float, float], ...]:
    """PyNite's own full-length minima and maxima, mapped to app sign conventions."""
    return (
        (-member.max_axial(COMBO), -member.min_axial(COMBO)),
        (-member.max_shear("Fy", COMBO), -member.min_shear("Fy", COMBO)),
        (-member.max_shear("Fz", COMBO), -member.min_shear("Fz", COMBO)),
        (-member.max_torque(COMBO), -member.min_torque(COMBO)),
        (member.min_moment("My", COMBO), member.max_moment("My", COMBO)),
        (-member.max_moment("Mz", COMBO), -member.min_moment("Mz", COMBO)),
    )


def _compare_case(case: dict[str, Any], stats: Measurements) -> dict[int, Any]:
    if _digest(case["result"]) != case["result_hash"]:
        raise AssertionError("Single-case content hash differs")
    result = case["result"]
    _model, nodes, members = _reference_model(result["inputs"])
    actual_positions = {node["tag"]: tuple(node["position_m"]) for node in result["nodes"]}
    if len(actual_positions) != len(nodes) or set(actual_positions.values()) != set(nodes):
        raise AssertionError("Node identities/positions differ from independently generated grid")
    for node in result["nodes"]:
        ref = nodes[tuple(node["position_m"])]
        vector = [getattr(ref, key)[COMBO] for key in ("DX", "DY", "DZ", "RX", "RY", "RZ")]
        stats.vector(
            "nodal_displacements", node["displacement"], _to_app_axes(vector), str(node["tag"])
        )
    expected_supports = {position for position in nodes if position[2] == 0}
    if {tuple(s["position_m"]) for s in result["supports"]} != expected_supports:
        raise AssertionError("Support positions differ from independently generated grid")
    for support in result["supports"]:
        ref = nodes[tuple(support["position_m"])]
        vector = [
            getattr(ref, key)[COMBO]
            for key in ("RxnFX", "RxnFY", "RxnFZ", "RxnMX", "RxnMY", "RxnMZ")
        ]
        stats.vector(
            "support_reactions", support["reaction"], _to_app_axes(vector), str(support["node"])
        )
    station_groups = {group["member_tag"]: group for group in result["member_stations"]}
    if len(result["members"]) != len(members) or len(station_groups) != len(members):
        raise AssertionError("Member or station count differs from independent grid")
    axes = {
        "column": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
        "x_beam": ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
        "y_beam": ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
    }
    by_tag = {}
    for actual in result["members"]:
        tag, kind = actual["tag"], actual["kind"]
        key = (kind, actual_positions[actual["node_i"]], actual_positions[actual["node_j"]])
        ref = members[key]
        by_tag[tag] = ref
        for row, expected in zip(ref.T()[:3, :3], axes[kind], strict=True):
            if any(abs(float(a) - b) > 1e-12 for a, b in zip(row, expected, strict=True)):
                raise AssertionError(f"Local axes differ for member {tag}")
        sub_members = list(ref.sub_members.values())
        if len(sub_members) != 1:
            raise AssertionError(f"Unexpected physical-member subdivision for member {tag}")
        actions = sub_members[0].f(COMBO).reshape(-1)
        stats.vector("member_end_actions", actual["local_end_actions"], actions, str(tag))
        group = station_groups[tag]
        for station in group["stations"]:
            stats.vector(
                "station_cut_actions",
                station["local_cut_actions"],
                _cut(ref, station["x_m"]),
                f"member {tag} x={station['x_m']}",
            )
        for index, (component, limits) in enumerate(
            zip(group["component_extrema"], _extrema(ref), strict=True)
        ):
            if component["component"] != COMPONENTS[index]:
                raise AssertionError(f"Component order differs for member {tag}")
            for extreme, expected in zip(("minimum", "maximum"), limits, strict=True):
                stats.compare(
                    "single_case_extrema", component[extreme], expected, f"{tag} {index} {extreme}"
                )
                stats.compare(
                    "single_case_extrema_at_location",
                    component[extreme],
                    _cut(ref, component[f"{extreme}_x_m"])[index],
                    f"{tag} {index} {extreme}",
                )
    return by_tag


def compare_file(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    pair = payload["result"]
    if _digest(pair) != payload["result_hash"]:
        raise AssertionError("Two-case content hash differs")
    if pair["analysis_revision"] != "regular-elastic-grid-two-case-v1":
        raise AssertionError("Expected the experimental two-case result")
    if pair["building_design_available"] or pair["verified_code_compliance"]:
        raise AssertionError("Unsupported building or compliance claim")
    inputs = pair["inputs"]
    if pair["case_a"]["result"]["inputs"] != inputs["case_a"] or pair["case_b"]["result"][
        "inputs"
    ] != (inputs["case_a"] | inputs["case_b"]):
        raise AssertionError("The compared cases do not match the pair's explicitly entered inputs")
    stats = Measurements()
    cases = {
        "A": _compare_case(pair["case_a"], stats),
        "B": _compare_case(pair["case_b"], stats),
    }
    member_tags = [member["member_tag"] for member in pair["member_envelopes"]]
    if (
        set(cases["A"]) != set(cases["B"])
        or len(member_tags) != len(cases["A"])
        or set(member_tags) != set(cases["A"])
    ):
        raise AssertionError("Pair member identities or comparison counts differ")
    for member in pair["member_envelopes"]:
        tag = member["member_tag"]
        if len(member["components"]) != len(COMPONENTS):
            raise AssertionError(f"Six component comparisons are required for member {tag}")
        extrema = {name: _extrema(case[tag]) for name, case in cases.items()}
        for index, component in enumerate(member["components"]):
            if component["component"] != COMPONENTS[index]:
                raise AssertionError(f"Pair component order differs for member {tag}")
            for extreme, op, n in (("minimum", min, 0), ("maximum", max, 1)):
                point = component[extreme]
                value = op(extrema["A"][index][n], extrema["B"][index][n])
                stats.compare("pair_extrema", point["value"], value, f"{tag} {index} {extreme}")
                chosen = cases[point["case"]][tag]
                if not 0 <= point["x_m"] <= member["length_m"]:
                    raise AssertionError("Pair extreme location outside member")
                stats.compare(
                    "pair_extrema_at_location",
                    point["value"],
                    _cut(chosen, point["x_m"])[index],
                    f"{tag} {index} {extreme}",
                )
    return {
        "fixture": path.name,
        "fixture_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "pair_result_hash": payload["result_hash"],
        "case_result_hashes": [pair["case_a"]["result_hash"], pair["case_b"]["result_hash"]],
        "nodes_per_case": len(pair["case_a"]["result"]["nodes"]),
        "members_per_case": len(pair["member_envelopes"]),
        "comparison_groups": stats.groups,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", nargs="+", type=Path, help="Synthetic pair .frame.json files")
    parser.add_argument("--output", type=Path, required=True, help="Comparison evidence JSON")
    args = parser.parse_args()
    if version("PyNiteFEA") != "3.2.2":
        raise SystemExit("This evidence tool requires the separately installed PyNiteFEA 3.2.2")
    evidence = {
        "kind": "INDEPENDENT_SYNTHETIC_FRAME_COMPARISON",
        "status": "PASS",
        "reference": "PyNiteFEA 3.2.2 (separate virtual environment; MIT-licensed)",
        "reference_numpy": version("numpy"),
        "reference_scipy": version("scipy"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "comparison_tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "fixture_tool_sha256": hashlib.sha256(
            Path(__file__).with_name("generate_frame_crosscheck.py").read_bytes()
        ).hexdigest(),
        "relative_tolerance": REL_TOL,
        "action_absolute_tolerance_kn_or_kn_m": ACTION_ABS_TOL,
        "displacement_absolute_tolerance_m_or_rad": DISPLACEMENT_ABS_TOL,
        "comparison": "Same Euler-Bernoulli centreline theory and idealised input assumptions",
        "building_design_approved": False,
        "code_compliance_verified": False,
        "cases": [compare_file(path) for path in args.fixtures],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Never overwrite an earlier PASS record; failures must not create a new one.
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(evidence, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
