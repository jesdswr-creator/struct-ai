"""Compare synthetic rigid-floor results with PyNiteFEA matrices and diagrams.

This program imports no Struct AI implementation. PyNite separately builds the gross
3D frame and provides member stiffness, transformations and diagrams; we apply the
explicit in-plane constraint reduction and solve the reduced matrix with NumPy. PyNite
is NOT being claimed to have solved a native diaphragm model. All tools share idealised
Euler-Bernoulli assumptions; this is not seismic-code or project validation. Units: kN, m.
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

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.compare_pynite_frame import (  # noqa: E402
    ACTION_ABS_TOL,
    COMBO,
    COMPONENTS,
    DISPLACEMENT_ABS_TOL,
    REL_TOL,
    _cut,
    _digest,
    _extrema,
    _reference_model,
    _to_app_axes,
)

PROPERTY_ABS_TOL = 1e-12
ZERO_LOAD_FIELDS = (
    "x_beam_down_kn_m",
    "y_beam_down_kn_m",
    "joint_fx_kn",
    "joint_fy_kn",
    "joint_fz_kn",
)
PY_LOCAL_AXES = {
    "column": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
    "x_beam": ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "y_beam": ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
}


class Measurements:
    """Fail on a mismatch and retain per-group comparison counts and maximum errors."""

    def __init__(self) -> None:
        self.groups: dict[str, dict[str, Any]] = {}

    def compare(
        self,
        group: str,
        actual: Any,
        expected: Any,
        where: str,
        *,
        absolute_tolerance: float = ACTION_ABS_TOL,
    ) -> None:
        a, b = float(actual), float(expected)
        if not math.isfinite(a) or not math.isfinite(b):
            raise AssertionError(f"{group} {where}: nonfinite comparison")
        difference = abs(a - b)
        if not math.isclose(a, b, rel_tol=REL_TOL, abs_tol=absolute_tolerance):
            raise AssertionError(f"{group} {where}: Struct AI {a} differs from reference {b}")
        info = self.groups.setdefault(group, {"count": 0, "max_absolute_difference": 0.0})
        info["count"] += 1
        info["max_absolute_difference"] = max(info["max_absolute_difference"], difference)

    def vector(
        self,
        group: str,
        actual: Any,
        expected: Any,
        where: str,
        *,
        absolute_tolerance: float = ACTION_ABS_TOL,
    ) -> None:
        for index, (a, b) in enumerate(zip(actual, expected, strict=True)):
            self.compare(
                group, a, b, f"{where} component {index}", absolute_tolerance=absolute_tolerance
            )


def _loads(
    data: dict[str, Any], result: dict[str, Any], stats: Measurements
) -> list[tuple[float, float, float]]:
    """Recalculate the selected W*h² arithmetic and manual moments from user inputs."""
    grid, source = data["grid"], data["arithmetic"]
    if _digest(source["result"]) != source["result_hash"]:
        raise AssertionError("Arithmetic source hash differs")
    source_result = source["result"]
    if (
        source_result["analysis_revision"] != "seismic-force-arithmetic-v1"
        or source_result["applied_to_frame"] is not False
        or source_result["seismic_analysis_available"] is not False
        or source_result["building_design_available"] is not False
        or source_result["verified_code_compliance"] is not False
    ):
        raise AssertionError("Unexpected arithmetic source revision or scope")
    inputs = source_result["inputs"]
    heights, weights = inputs["heights_m"], inputs["seismic_weights_kn"]
    if len(heights) != grid["storeys"] or len(weights) != len(heights):
        raise AssertionError("Arithmetic level count differs")
    if any(
        not math.isclose(height, index * grid["storey_height_m"], rel_tol=1e-12, abs_tol=1e-12)
        for index, height in enumerate(heights, 1)
    ):
        raise AssertionError("Arithmetic elevations differ from grid")
    direction = data["direction"]
    if direction not in ("X", "Y") or type(data["sign"]) is not int or data["sign"] not in (-1, 1):
        raise AssertionError("Unknown direction or sign")
    spectrum = inputs["spectrum_x" if direction == "X" else "spectrum_y"]
    calculated = (
        inputs["zone_factor_z"]
        * inputs["importance_factor_i"]
        * spectrum
        / (2 * inputs["response_factor_r"])
    )
    coefficient = max(calculated, inputs["minimum_horizontal_coefficient"])
    total_weight = math.fsum(weights)
    base = coefficient * total_weight
    terms = [weight * height * height for weight, height in zip(weights, heights, strict=True)]
    denominator = math.fsum(terms)
    forces = [base * term / denominator for term in terms]
    axis = source_result[direction.lower()]
    if axis["direction"] != direction:
        raise AssertionError("Arithmetic axis label differs")
    stats.vector(
        "arithmetic_scalars",
        [
            axis["calculated_coefficient"],
            axis["used_coefficient"],
            axis["total_seismic_weight_kn"],
            axis["positive_base_shear_kn"],
            axis["positive_base_overturning_kn_m"],
        ],
        [
            calculated,
            coefficient,
            total_weight,
            base,
            math.fsum(f * h for f, h in zip(forces, heights, strict=True)),
        ],
        direction,
    )
    if len(axis["levels"]) != len(heights) or len(result["floor_forces"]) != len(heights):
        raise AssertionError("Missing arithmetic or frame floor records")
    loads = []
    for index, (height, weight, force, level, floor) in enumerate(
        zip(heights, weights, forces, axis["levels"], result["floor_forces"], strict=True), 1
    ):
        if level["level"] != index or floor["storey"] != index:
            raise AssertionError("Floor records are not ordered")
        stats.vector(
            "arithmetic_levels",
            [
                level["height_m"],
                level["weight_kn"],
                level["distribution_fraction"],
                level["positive_force_kn"],
                level["positive_storey_shear_kn"],
            ],
            [height, weight, terms[index - 1] / denominator, force, math.fsum(forces[index - 1 :])],
            str(index),
        )
        signed = data["sign"] * force
        fx, fy = (signed, 0.0) if direction == "X" else (0.0, signed)
        mz = (fy - fx) * data["offset_m"]
        stats.vector(
            "floor_loads",
            [floor["height_m"], floor["fx_kn"], floor["fy_kn"], floor["mz_kn_m"]],
            [index * grid["storey_height_m"], fx, fy, mz],
            str(index),
        )
        loads.append((fx, fy, mz))
    cx = grid["x_bays"] * grid["bay_x_m"] / 2
    cy = grid["y_bays"] * grid["bay_y_m"] / 2
    resultant = [0.0] * 6
    for level, (fx, fy, mz) in enumerate(loads, 1):
        height = level * grid["storey_height_m"]
        for index, component in enumerate(
            (fx, fy, 0.0, -height * fy, height * fx, cx * fy - cy * fx + mz)
        ):
            resultant[index] += component
    stats.vector("applied_resultant", result["applied_resultant"], resultant, "global origin")
    return loads


def _reduction(grid: dict[str, Any], nodes: dict[Any, Any]) -> tuple[np.ndarray, int]:
    """Map explicit floor-centre DOFs to PyNite physical-node DOFs.

    PyNite axes (X,Y,Z) correspond to app axes (X,Z,-Y). For each floor, q contains
    app Ux, Uy, Rz followed by independent app Uz, Rx, Ry for each physical node.
    """
    nx, ny, storeys = grid["x_bays"], grid["y_bays"], grid["storeys"]
    per_floor = 3 + 3 * (nx + 1) * (ny + 1)
    transform = np.zeros((6 * len(nodes), storeys * per_floor))
    cx, cy = nx * grid["bay_x_m"] / 2, ny * grid["bay_y_m"] / 2
    for (x, y, z), node in nodes.items():
        level = round(z / grid["storey_height_m"])
        if not level:
            continue
        row, col = round(y / grid["bay_y_m"]), round(x / grid["bay_x_m"])
        physical = 6 * node.ID
        master = (level - 1) * per_floor
        free = master + 3 + 3 * (row * (nx + 1) + col)
        transform[physical, master] = 1
        transform[physical, master + 2] = -(y - cy)
        transform[physical + 2, master + 1] = -1
        transform[physical + 2, master + 2] = -(x - cx)
        transform[physical + 4, master + 2] = 1
        transform[physical + 1, free] = 1
        transform[physical + 3, free + 1] = 1
        transform[physical + 5, free + 2] = -1
    return transform, per_floor


def compare_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Reconstruct and compare one response, refusing missing or altered evidence."""
    result = payload["result"]
    if _digest(result) != payload["result_hash"]:
        raise AssertionError("Rigid result hash differs")
    if result["analysis_revision"] != "regular-elastic-rigid-diaphragm-arithmetic-v1":
        raise AssertionError("Unexpected rigid result revision")
    for flag in (
        "building_design_available",
        "verified_code_compliance",
        "seismic_code_analysis_available",
    ):
        if result[flag] is not False:
            raise AssertionError(f"Unexpected result scope: {flag}")
    data, stats = result["inputs"], Measurements()
    grid = data["grid"]
    if any(grid[key] != 0 for key in ZERO_LOAD_FIELDS):
        raise AssertionError("This comparison covers only zero original grid loads")
    loads = _loads(data, result, stats)

    # This helper constructs the model solely from the explicit grid and initially
    # analyses zero loads to assign IDs/activate PyNite members. Its gross solution is
    # discarded. The modified stiffness below is separately assembled by PyNite.
    model, nodes, members = _reference_model(grid)
    for name, factor, stored in (
        ("beam", data["beam_inertia_factor"], result["beam"]),
        ("column", data["column_inertia_factor"], result["column"]),
    ):
        section = model.sections[name]
        section.Iy *= factor
        section.Iz *= factor
        material = model.materials["material"]
        stats.vector(
            "effective_section_properties",
            [
                stored["area_m2"],
                stored["iy_m4"],
                stored["iz_m4"],
                stored["torsion_j_m4"],
                stored["elastic_modulus_kn_m2"],
                stored["shear_modulus_kn_m2"],
            ],
            [section.A, section.Iy, section.Iz, section.J, material.E, material.G],
            name,
            absolute_tolerance=PROPERTY_ABS_TOL,
        )
    stiffness = model.Ke(COMBO, sparse=False, check_stability=False)
    transform, per_floor = _reduction(grid, nodes)
    applied = np.zeros(grid["storeys"] * per_floor)
    for index, load in enumerate(loads):
        applied[index * per_floor : index * per_floor + 3] = load
    reduced_stiffness = transform.T @ stiffness @ transform
    reduced_displacement = np.linalg.solve(reduced_stiffness, applied)
    physical_displacement = transform @ reduced_displacement
    reactions = stiffness @ physical_displacement
    # PyNite's diagram methods use these independently solved physical DOFs.
    for node in nodes.values():
        for dof, key in enumerate(("DX", "DY", "DZ", "RX", "RY", "RZ")):
            getattr(node, key)[COMBO] = float(physical_displacement[6 * node.ID + dof])

    positions = {node["tag"]: tuple(node["position_m"]) for node in result["nodes"]}
    if (
        len(positions) != len(result["nodes"])
        or len(positions) != len(nodes)
        or set(positions.values()) != set(nodes)
    ):
        raise AssertionError("Physical node identities/positions differ")
    for node in result["nodes"]:
        position = tuple(node["position_m"])
        if node["storey"] != round(position[2] / grid["storey_height_m"]):
            raise AssertionError("Node storey metadata differs from its position")
        ref = nodes[position]
        values = physical_displacement[6 * ref.ID : 6 * ref.ID + 6]
        stats.vector(
            "nodal_displacements",
            node["displacement"],
            _to_app_axes(values),
            str(node["tag"]),
            absolute_tolerance=DISPLACEMENT_ABS_TOL,
        )
    if [motion["storey"] for motion in result["floor_motions"]] != list(
        range(1, grid["storeys"] + 1)
    ):
        raise AssertionError("Floor master motions are missing or unordered")
    for motion in result["floor_motions"]:
        start = (motion["storey"] - 1) * per_floor
        stats.vector(
            "floor_master_motions",
            [motion["ux_m"], motion["uy_m"], motion["rz_rad"]],
            reduced_displacement[start : start + 3],
            str(motion["storey"]),
            absolute_tolerance=DISPLACEMENT_ABS_TOL,
        )
    expected_supports = {point for point in nodes if point[2] == 0}
    if (
        len(result["supports"]) != len(expected_supports)
        or {tuple(s["position_m"]) for s in result["supports"]} != expected_supports
    ):
        raise AssertionError("Support positions differ")
    for support in result["supports"]:
        point = tuple(support["position_m"])
        if positions[support["node"]] != point:
            raise AssertionError("Support node identity differs")
        ref = nodes[point]
        stats.vector(
            "support_reactions",
            support["reaction"],
            _to_app_axes(reactions[6 * ref.ID : 6 * ref.ID + 6]),
            str(support["node"]),
        )

    groups = {group["member_tag"]: group for group in result["member_stations"]}
    member_tags = {member["tag"] for member in result["members"]}
    if (
        len(member_tags) != len(members)
        or len(result["members"]) != len(members)
        or len(result["member_stations"]) != len(members)
        or set(groups) != member_tags
    ):
        raise AssertionError("Member or station group identities differ")
    seen = set()
    for member in result["members"]:
        tag, kind = member["tag"], member["kind"]
        key = (kind, positions[member["node_i"]], positions[member["node_j"]])
        if key in seen or key not in members:
            raise AssertionError("Member topology differs")
        seen.add(key)
        ref = members[key]
        for row, expected in zip(ref.T()[:3, :3], PY_LOCAL_AXES[kind], strict=True):
            if any(abs(float(a) - b) > 1e-12 for a, b in zip(row, expected, strict=True)):
                raise AssertionError(f"Local axes differ for member {tag}")
        subs = list(ref.sub_members.values())
        if len(subs) != 1:
            raise AssertionError("Unexpected physical-member subdivision")
        stats.vector(
            "member_end_actions",
            member["local_end_actions"],
            subs[0].f(COMBO).reshape(-1),
            str(tag),
        )
        group = groups[tag]
        stats.compare(
            "member_lengths",
            member["length_m"],
            ref.L(),
            str(tag),
            absolute_tolerance=PROPERTY_ABS_TOL,
        )
        stats.compare(
            "member_lengths",
            group["length_m"],
            ref.L(),
            str(tag),
            absolute_tolerance=PROPERTY_ABS_TOL,
        )
        stats.compare("member_loads", group["local_z_load_kn_m"], 0, str(tag))
        stations = group["stations"]
        if len(stations) != 5:
            raise AssertionError("Expected five zero-member-load stations")
        for station, fraction in zip(stations, (0, 0.25, 0.5, 0.75, 1), strict=True):
            stats.compare(
                "station_locations",
                station["x_m"],
                fraction * ref.L(),
                str(tag),
                absolute_tolerance=PROPERTY_ABS_TOL,
            )
            # Coordinate subtraction in the independent model can make its length
            # a few ulps shorter than the explicit input span; clamp only that roundoff.
            x = station["x_m"]
            if x < 0 or x > ref.L() + PROPERTY_ABS_TOL:
                raise AssertionError(f"Station location outside member {tag}")
            stats.vector(
                "station_cut_actions",
                station["local_cut_actions"],
                _cut(ref, min(x, ref.L())),
                f"{tag} at {x}",
            )
        for index, (component, limits) in enumerate(
            zip(group["component_extrema"], _extrema(ref), strict=True)
        ):
            if component["component"] != COMPONENTS[index]:
                raise AssertionError("Member component order differs")
            for extreme, expected in zip(("minimum", "maximum"), limits, strict=True):
                where = f"{tag} {component['component']} {extreme}"
                x = component[f"{extreme}_x_m"]
                if x < 0 or x > ref.L() + PROPERTY_ABS_TOL:
                    raise AssertionError(f"Extremum location outside member {where}")
                stats.compare("component_extrema", component[extreme], expected, where)
                stats.compare(
                    "extrema_at_reported_locations",
                    component[extreme],
                    _cut(ref, min(x, ref.L()))[index],
                    where,
                )
    if seen != set(members):
        raise AssertionError("Reference members omitted")

    node_by_position = {point: tag for tag, point in positions.items()}
    expected_pairs = {
        (
            node_by_position[(x, y, (level - 1) * grid["storey_height_m"])],
            node_by_position[(x, y, level * grid["storey_height_m"])],
        )
        for level in range(1, grid["storeys"] + 1)
        for row in range(grid["y_bays"] + 1)
        for col in range(grid["x_bays"] + 1)
        for x, y in [(col * grid["bay_x_m"], row * grid["bay_y_m"])]
    }
    translations = result["storey_translations"]
    pairs = [(item["lower_node"], item["upper_node"]) for item in translations]
    if len(pairs) != len(expected_pairs) or set(pairs) != expected_pairs:
        raise AssertionError("Storey translation pairs are missing or duplicated")
    for item in translations:
        upper_position = positions[item["upper_node"]]
        if item["storey"] != round(upper_position[2] / grid["storey_height_m"]):
            raise AssertionError("Storey translation level metadata differs")
        stats.vector(
            "translation_positions",
            item["position_xy_m"],
            upper_position[:2],
            str(item["upper_node"]),
            absolute_tolerance=PROPERTY_ABS_TOL,
        )
        lower, upper = nodes[positions[item["lower_node"]]], nodes[upper_position]
        low = _to_app_axes(physical_displacement[6 * lower.ID : 6 * lower.ID + 6])
        high = _to_app_axes(physical_displacement[6 * upper.ID : 6 * upper.ID + 6])
        dx, dy = high[0] - low[0], high[1] - low[1]
        stats.vector(
            "relative_translations",
            [item["dx_m"], item["dy_m"], item["dx_over_height"], item["dy_over_height"]],
            [dx, dy, dx / grid["storey_height_m"], dy / grid["storey_height_m"]],
            str(item["upper_node"]),
            absolute_tolerance=DISPLACEMENT_ABS_TOL,
        )
    return {
        "result_hash": payload["result_hash"],
        "direction": data["direction"],
        "sign": data["sign"],
        "manual_offset_m": data["offset_m"],
        "beam_inertia_factor": data["beam_inertia_factor"],
        "column_inertia_factor": data["column_inertia_factor"],
        "grid_bays": [grid["x_bays"], grid["y_bays"]],
        "storeys": grid["storeys"],
        "physical_nodes": len(nodes),
        "members": len(members),
        "maximum_floor_rotation_rad": max(abs(m["rz_rad"]) for m in result["floor_motions"]),
        "comparison_groups": stats.groups,
    }


def _negative_controls(payload: dict[str, Any]) -> list[dict[str, str]]:
    """Rehash intentional corruptions and verify the comparison—not just the hash—refuses."""
    controls = []
    for name, expected in (
        ("floor_force", "floor_loads"),
        ("node_displacement", "nodal_displacements"),
        ("member_action", "member_end_actions"),
        ("station_cut", "station_cut_actions"),
        ("missing_translation", "Storey translation pairs"),
        ("translation_level", "Storey translation level metadata"),
        ("node_level", "Node storey metadata"),
        ("stiffness_factor", "effective_section_properties"),
    ):
        forged = copy.deepcopy(payload)
        result = forged["result"]
        if name == "floor_force":
            result["floor_forces"][0]["mz_kn_m"] += 1
        elif name == "node_displacement":
            result["nodes"][-1]["displacement"][0] += 0.001
        elif name == "member_action":
            result["members"][0]["local_end_actions"][0] += 1
        elif name == "station_cut":
            result["member_stations"][0]["stations"][0]["local_cut_actions"][0] += 1
        elif name == "missing_translation":
            result["storey_translations"].pop()
        elif name == "translation_level":
            result["storey_translations"][0]["storey"] += 1
        elif name == "node_level":
            result["nodes"][-1]["storey"] = 0
        else:
            result["inputs"]["beam_inertia_factor"] *= 0.5
        forged["result_hash"] = _digest(result)
        try:
            compare_payload(forged)
        except AssertionError as error:
            if expected not in str(error):
                raise AssertionError(f"Wrong refusal for {name}: {error}") from error
            controls.append({"alteration": name, "status": "REFUSED", "expected_group": expected})
        else:
            raise AssertionError(f"Rehashed negative control {name} was incorrectly accepted")
    return controls


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", nargs="+", type=Path, help="Synthetic rigid .frame.json files")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if version("PyNiteFEA") != "3.2.2":
        raise SystemExit("This evidence tool requires the separately installed PyNiteFEA 3.2.2")
    payloads = [json.loads(path.read_text(encoding="utf-8")) for path in args.fixtures]
    cases = []
    for path, payload in zip(args.fixtures, payloads, strict=True):
        compared = compare_payload(payload)
        cases.append(
            {
                "fixture": path.name,
                "fixture_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                **compared,
            }
        )
    evidence = {
        "kind": "SYNTHETIC_RIGID_FLOOR_PYNITE_STIFFNESS_COMPARISON",
        "status": "PASS",
        "reference": (
            "PyNiteFEA 3.2.2 element stiffness, transformations and diagrams; "
            "separate environment, MIT license"
        ),
        "reduction": (
            "Separate explicit generalized-coordinate transformation and NumPy solve; "
            "not a native PyNite diaphragm constraint"
        ),
        "numpy": version("numpy"),
        "scipy": version("scipy"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "comparison_tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "comparison_helper_sha256": hashlib.sha256(
            Path(__file__).with_name("compare_pynite_frame.py").read_bytes()
        ).hexdigest(),
        "generator_sha256": hashlib.sha256(
            Path(__file__).with_name("generate_rigid_crosscheck.py").read_bytes()
        ).hexdigest(),
        "relative_tolerance": REL_TOL,
        "action_absolute_tolerance_kn_or_kn_m": ACTION_ABS_TOL,
        "displacement_absolute_tolerance_m_or_rad": DISPLACEMENT_ABS_TOL,
        "property_absolute_tolerance": PROPERTY_ABS_TOL,
        "building_design_approved": False,
        "code_compliance_verified": False,
        "seismic_code_analysis_verified": False,
        "limitations": [
            "Shared idealised Euler-Bernoulli assumptions; not independent physical validation.",
            "Prescribed arithmetic, manually chosen offsets and stiffness factors are not "
            "code seismic rules.",
            "No real project, gravity combinations, member design or professional approval "
            "evaluated.",
        ],
        "negative_controls": _negative_controls(payloads[0]),
        "cases": cases,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(evidence, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
