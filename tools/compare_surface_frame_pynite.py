"""Independently compare selected surface-load frames against PyNiteFEA.

Run in a separate PyNite environment. This script imports no Struct AI modules; panel reactions
and the PyNite model are reconstructed from explicit inputs. Shared Euler-Bernoulli assumptions
mean agreement is not physical, code, real-project or professional acceptance. Units: kN, m.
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

from tools.compare_lateral_pynite import _frame_vectors  # noqa: E402
from tools.compare_pynite_frame import (  # noqa: E402
    ACTION_ABS_TOL,
    DISPLACEMENT_ABS_TOL,
    REL_TOL,
    Measurements,
    _digest,
    _reference_model,
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _independent_panel_reactions(
    source: dict[str, Any], component: str
) -> dict[tuple[int, str, int, int], float]:
    """Accumulate each panel's two support-line reactions by geometry, not app beam tags."""
    nx, ny = source["x_bays"], source["y_bays"]
    pressures = source["dead_kn_m2" if component == "DEAD" else "imposed_kn_m2"]
    result: dict[tuple[int, str, int, int], float] = {}
    for level, pressure in enumerate(pressures, 1):
        for row in range(ny):
            for col in range(nx):
                if source["span_direction"] == "X":
                    pairs = ((level, "y_beam", row, col), (level, "y_beam", row, col + 1))
                    line = pressure * source["bay_x_m"] / 2
                else:
                    pairs = ((level, "x_beam", row, col), (level, "x_beam", row + 1, col))
                    line = pressure * source["bay_y_m"] / 2
                for key in pairs:
                    result[key] = math.fsum((result.get(key, 0.0), line))
    return result


def _geometry(grid: dict[str, Any], level: int, kind: str, row: int, col: int) -> tuple[Any, ...]:
    """Produce the independent reference-model lookup from level and beam indices."""
    x, y, z = col * grid["bay_x_m"], row * grid["bay_y_m"], level * grid["storey_height_m"]
    end = (
        ((col + 1) * grid["bay_x_m"], y, z)
        if kind == "x_beam"
        else (x, (row + 1) * grid["bay_y_m"], z)
    )
    return kind, (x, y, z), end


def compare_payload(payload: dict[str, Any]) -> dict[str, Any]:
    outer = payload["result"]
    if _digest(outer) != payload["result_hash"]:
        raise AssertionError("Surface-frame hash differs")
    if outer["analysis_revision"] != "regular-elastic-grid-surface-load-v1":
        raise AssertionError("Wrong surface-frame result revision")
    if (
        outer["building_design_available"] is not False
        or outer["verified_code_compliance"] is not False
        or outer["seismic_weight_calculated"] is not False
        or outer["surface_applied_to_frame"] is not True
    ):
        raise AssertionError("Unsupported scope flag")
    request, case = outer["inputs"], outer["case"]
    grid, source_run, component = request["grid"], request["surface_run"], request["component"]
    source_result = source_run["result"]
    if _digest(source_result) != source_run["result_hash"]:
        raise AssertionError("Source take-down hash differs")
    source = source_result["inputs"]
    if component not in ("DEAD", "IMPOSED"):
        raise AssertionError("Expected exactly one load component")
    if any(grid[k] != source[k] for k in ("x_bays", "y_bays", "storeys", "bay_x_m", "bay_y_m")):
        raise AssertionError("Grid and surface inputs differ")
    if any(
        grid[k] != 0
        for k in (
            "x_beam_down_kn_m",
            "y_beam_down_kn_m",
            "joint_fx_kn",
            "joint_fy_kn",
            "joint_fz_kn",
        )
    ):
        raise AssertionError("The surface case must not contain other uniform loads")
    inner = case["result"]
    if (
        _digest(inner) != case["result_hash"]
        or inner["analysis_revision"] != "regular-elastic-grid-beam-pattern-v1"
    ):
        raise AssertionError("Inner result hash or revision differs")
    inner_grid = dict(inner["inputs"])
    stored_pattern = inner_grid.pop("beam_line_loads")
    if inner_grid != grid:
        raise AssertionError("Inner frame geometry differs")
    reactions = _independent_panel_reactions(source, component)
    model, nodes, members = _reference_model(grid)
    by_node = {node["tag"]: tuple(node["position_m"]) for node in inner["nodes"]}
    by_member = {
        (item["kind"], by_node[item["node_i"]], by_node[item["node_j"]]): item["tag"]
        for item in inner["members"]
    }
    if len(by_member) != len(inner["members"]) or len(by_member) != len(members):
        raise AssertionError("Duplicate or missing member geometry")
    actual_pattern = {item["member_tag"]: item["down_kn_m"] for item in stored_pattern}
    if len(actual_pattern) != len(stored_pattern):
        raise AssertionError("Duplicate pattern member tag")
    groups = {item["member_tag"]: item for item in inner["member_stations"]}
    stats = Measurements()
    expected_tags = set()
    for level in range(1, grid["storeys"] + 1):
        for kind, rows, cols in (
            ("x_beam", grid["y_bays"] + 1, grid["x_bays"]),
            ("y_beam", grid["y_bays"], grid["x_bays"] + 1),
        ):
            for row in range(rows):
                for col in range(cols):
                    geometry = _geometry(grid, level, kind, row, col)
                    ref = members[geometry]
                    tag = by_member[geometry]
                    expected_tags.add(tag)
                    line = reactions.get((level, kind, row, col), 0.0)
                    stats.compare("mapped_beam_loads", actual_pattern[tag], line, str(tag))
                    stats.compare(
                        "mapped_station_loads", groups[tag]["local_z_load_kn_m"], -line, str(tag)
                    )
                    if line:
                        # PyNite global +Y is the application's +Z; downward is negative.
                        model.add_member_dist_load(ref.name, "FY", -line, -line, case="fixture")
    if expected_tags != set(actual_pattern):
        raise AssertionError("Pattern must cover each beam exactly once")
    model.analyze_linear(sparse=False)
    _frame_vectors(case, nodes, members, stats)
    pressures = source["dead_kn_m2" if component == "DEAD" else "imposed_kn_m2"]
    area = grid["x_bays"] * grid["bay_x_m"] * grid["y_bays"] * grid["bay_y_m"]
    total = sum(pressures) * area
    expected_resultant = (
        0.0,
        0.0,
        -total,
        -total * grid["y_bays"] * grid["bay_y_m"] / 2,
        total * grid["x_bays"] * grid["bay_x_m"] / 2,
        0.0,
    )
    stats.vector("applied_resultant", inner["applied_resultant"], expected_resultant, "whole frame")
    return {
        "result_hash": payload["result_hash"],
        "source_take_down_hash": source_run["result_hash"],
        "grid": grid,
        "surface_inputs": source,
        "component": component,
        "nodes": len(inner["nodes"]),
        "members": len(inner["members"]),
        "beam_segments": len(actual_pattern),
        "comparison_groups": stats.groups,
    }


def _rehash(payload: dict[str, Any]) -> None:
    payload["result"]["case"]["result_hash"] = _digest(payload["result"]["case"]["result"])
    payload["result_hash"] = _digest(payload["result"])


def _negative_controls(original: dict[str, Any]) -> list[str]:
    failures = []
    for label in ("pattern", "support", "source-pressure"):
        altered = copy.deepcopy(original)
        case = altered["result"]["case"]["result"]
        if label == "pattern":
            case["inputs"]["beam_line_loads"][0]["down_kn_m"] += 1
        elif label == "support":
            case["supports"][0]["reaction"][2] += 1
        else:
            source = altered["result"]["inputs"]["surface_run"]
            source["result"]["inputs"]["dead_kn_m2"][0] += 1
            source["result_hash"] = _digest(source["result"])
        _rehash(altered)
        try:
            compare_payload(altered)
        except AssertionError:
            failures.append(label)
        else:
            raise AssertionError(f"Rehashed negative control was not rejected: {label}")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Comparison evidence is new-only")
    cases = []
    for path in sorted(args.input.glob("*.frame.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        case = compare_payload(payload)
        case.update({"fixture": path.name, "fixture_sha256": _sha(path)})
        cases.append(case)
    if len(cases) != 4:
        raise AssertionError("Expected all four explicitly named synthetic fixtures")
    first = json.loads((args.input / "x-dead.frame.json").read_text(encoding="utf-8"))
    controls = _negative_controls(first)
    record = {
        "kind": "SYNTHETIC_ONE_WAY_SURFACE_FRAME_CROSSCHECK",
        "status": "PASS",
        "reference": f"PyNiteFEA {version('PyNiteFEA')}",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numpy_version": version("numpy"),
        "scipy_version": version("scipy"),
        "relative_tolerance": REL_TOL,
        "action_absolute_tolerance_kn_or_kn_m": ACTION_ABS_TOL,
        "displacement_absolute_tolerance_m_or_rad": DISPLACEMENT_ABS_TOL,
        "comparison_tool_sha256": _sha(Path(__file__)),
        "frame_helper_sha256": _sha(ROOT / "tools/compare_pynite_frame.py"),
        "lateral_helper_sha256": _sha(ROOT / "tools/compare_lateral_pynite.py"),
        "generator_sha256": _sha(ROOT / "tools/generate_surface_frame_crosscheck.py"),
        "negative_controls_rejected": controls,
        "building_design_approved": False,
        "code_compliance_verified": False,
        "real_project_validated": False,
        "limitations": [
            "Four synthetic geometries and one component per frame only",
            "Shared idealised linear elastic centreline frame assumptions",
            "No slab, material cracking, code loading, seismic or engineering approval",
        ],
        "cases": cases,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "PASS",
        len(cases),
        "cases; comparisons",
        sum(group["count"] for case in cases for group in case["comparison_groups"].values()),
    )
    print("Rejected rehashed controls:", ", ".join(controls))
    print("Evidence", args.output, "SHA-256", _sha(args.output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
