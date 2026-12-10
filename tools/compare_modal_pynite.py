"""Compare synthetic app modes to independent PyNite stiffness and SciPy eigenvectors.

This tool imports no Struct AI modules. PyNite separately constructs the elastic frame;
a separately coded rigid-floor transformation and static condensation are applied to
its stiffness. SciPy solves the condensed symmetric generalised eigenproblem. This is
NOT a native PyNite diaphragm/eigen solver or a seismic/code/building validation.
Units: kN, m, s. Run in a separately installed PyNite/NumPy/SciPy environment.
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
from scipy.linalg import eigh

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.compare_pynite_frame import COMBO, _digest, _reference_model, _to_app_axes  # noqa: E402

REL_TOL = 6e-8
EIGEN_ABS_TOL = 2e-5
SHAPE_ABS_TOL = 3e-9
PROJECTION_ABS_TOL = 2e-7


class Measurements:
    def __init__(self) -> None:
        self.groups: dict[str, dict[str, float | int]] = {}

    def compare(self, group: str, a: float, b: float, absolute: float, where: str) -> None:
        a, b = float(a), float(b)
        if not math.isfinite(a) or not math.isfinite(b):
            raise AssertionError(f"{group} {where}: nonfinite comparison")
        delta = abs(a - b)
        if not math.isclose(a, b, rel_tol=REL_TOL, abs_tol=absolute):
            raise AssertionError(f"{group} {where}: {a} differs from reference {b}")
        entry = self.groups.setdefault(group, {"count": 0, "max_absolute_difference": 0.0})
        entry["count"] = int(entry["count"]) + 1
        entry["max_absolute_difference"] = max(float(entry["max_absolute_difference"]), delta)


def _reference_reduction(grid: dict[str, Any], floors: list[dict[str, Any]], nodes: dict[Any, Any]):
    """Independent mapping from mass-centre/freely moving DOFs to PyNite node DOFs."""
    nx, ny = grid["x_bays"], grid["y_bays"]
    per_floor = 3 + 3 * (nx + 1) * (ny + 1)
    transform = np.zeros((6 * len(nodes), len(floors) * per_floor))
    for (x, y, z), node in nodes.items():
        level = round(z / grid["storey_height_m"])
        if not level:
            continue
        row = round(y / grid["bay_y_m"])
        col = round(x / grid["bay_x_m"])
        centre = floors[level - 1]
        master = (level - 1) * per_floor
        free = master + 3 + 3 * (row * (nx + 1) + col)
        physical = 6 * node.ID
        # PyNite X,Y,Z = app X,Z,-Y. Rotation Y = app Rz.
        transform[physical, master] = 1
        transform[physical, master + 2] = -(y - centre["centre_y_m"])
        transform[physical + 2, master + 1] = -1
        transform[physical + 2, master + 2] = -(x - centre["centre_x_m"])
        transform[physical + 4, master + 2] = 1
        transform[physical + 1, free] = 1
        transform[physical + 3, free + 1] = 1
        transform[physical + 5, free + 2] = -1
    return transform, per_floor


def _modify_level_sections(
    model: Any, members: dict[Any, Any], floors: list[dict[str, Any]], height: float
):
    """Assign separately constructed PyNite section objects to each member level."""
    for level, floor in enumerate(floors, start=1):
        for name in ("beam", "column"):
            original = model.sections[name]
            factor = floor[f"{name}_inertia_factor"]
            model.add_section(
                f"modal-{name}-{level}",
                original.A,
                original.Iy * factor,
                original.Iz * factor,
                original.J,
            )
    for (kind, _i, j), member in members.items():
        level = round(j[2] / height)
        section = model.sections[f"modal-{'column' if kind == 'column' else 'beam'}-{level}"]
        member.section = section
        for submember in member.sub_members.values():
            submember.section = section


def compare_payload(payload: dict[str, Any]) -> dict[str, Any]:
    result = payload["result"]
    if _digest(result) != payload["result_hash"]:
        raise AssertionError("Modal result hash differs")
    if result["analysis_revision"] != "regular-elastic-rigid-floor-modal-v1":
        raise AssertionError("Unexpected modal result revision")
    for flag in (
        "building_design_available",
        "verified_code_compliance",
        "seismic_code_analysis_available",
        "response_spectrum_available",
    ):
        if result[flag] is not False:
            raise AssertionError(f"Unexpected scope flag {flag}")
    data = result["inputs"]
    grid, floors, modes = data["grid"], data["modal_floors"], result["modes"]
    if len(floors) != grid["storeys"] or len(modes) != 3 * grid["storeys"]:
        raise AssertionError("Missing floor inputs or modes")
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
        raise AssertionError("Nonzero static load in modal source")
    stats = Measurements()
    model, nodes, members = _reference_model(grid)
    _modify_level_sections(model, members, floors, grid["storey_height_m"])
    physical_k = model.Ke(COMBO, sparse=False, check_stability=False)
    transform, per_floor = _reference_reduction(grid, floors, nodes)
    reduced_k = transform.T @ physical_k @ transform
    dynamic = [level * per_floor + dof for level in range(len(floors)) for dof in range(3)]
    dynamic_set = set(dynamic)
    massless = [i for i in range(len(reduced_k)) if i not in dynamic_set]
    kdd = reduced_k[np.ix_(dynamic, dynamic)]
    kds = reduced_k[np.ix_(dynamic, massless)]
    kss = reduced_k[np.ix_(massless, massless)]
    ksd = reduced_k[np.ix_(massless, dynamic)]
    free_map = -np.linalg.solve(kss, ksd)
    condensed = kdd + kds @ free_map
    if not np.allclose(condensed, condensed.T, rtol=1e-8, atol=2e-6):
        raise AssertionError("Independent condensed stiffness is not symmetric")
    condensed = (condensed + condensed.T) / 2
    masses = np.asarray(
        [
            v
            for floor in floors
            for v in (
                floor["mass_kn_s2_per_m"],
                floor["mass_kn_s2_per_m"],
                floor["polar_mass_kn_m_s2"],
            )
        ],
        dtype=float,
    )
    if not np.isfinite(masses).all() or min(masses) <= 0:
        raise AssertionError("Reference masses must be positive and finite")
    eigen, reference_modes = eigh(condensed, np.diag(masses))
    if not np.isfinite(eigen).all() or min(eigen) <= 0:
        raise AssertionError("Reference model has nonpositive or nonfinite modes")
    app_modes = np.asarray(
        [
            [v for floor in mode["floor_shapes"] for v in (floor["ux"], floor["uy"], floor["rz"])]
            for mode in modes
        ],
        dtype=float,
    ).T
    if app_modes.shape != reference_modes.shape:
        raise AssertionError("App mass-centre mode array differs in shape")
    total_mass = float(sum(floor["mass_kn_s2_per_m"] for floor in floors))
    stats.compare("total_mass", result["total_mass_kn_s2_per_m"], total_mass, 1e-9, "total")
    for index, mode in enumerate(modes):
        if mode["number"] != index + 1:
            raise AssertionError("Mode number is not ordered")
        if [floor["storey"] for floor in mode["floor_shapes"]] != list(range(1, len(floors) + 1)):
            raise AssertionError("Floor shape levels differ")
        expected_lambda = float(eigen[index])
        stats.compare(
            "eigenvalues", mode["eigenvalue_per_s2"], expected_lambda, EIGEN_ABS_TOL, str(index + 1)
        )
        stats.compare(
            "periods",
            mode["period_s"],
            2 * math.pi / math.sqrt(expected_lambda),
            SHAPE_ABS_TOL,
            str(index + 1),
        )
        stats.compare(
            "frequencies",
            mode["frequency_hz"],
            math.sqrt(expected_lambda) / (2 * math.pi),
            SHAPE_ABS_TOL,
            str(index + 1),
        )
        vec = app_modes[:, index]
        residual = condensed @ vec - mode["eigenvalue_per_s2"] * masses * vec
        scale = max(
            float(np.linalg.norm(condensed @ vec)),
            float(np.linalg.norm(mode["eigenvalue_per_s2"] * masses * vec)),
            1.0,
        )
        if not np.isfinite(residual).all() or float(np.linalg.norm(residual)) > 2e-6 * scale:
            raise AssertionError("App shape fails independently assembled eigen-equilibrium")
        full = np.zeros(len(reduced_k))
        full[dynamic] = vec
        full[massless] = free_map @ vec
        physical = transform @ full
        positions = {tuple(node["position_m"]) for node in mode["node_shapes"]}
        if len(mode["node_shapes"]) != len(nodes) or positions != set(nodes):
            raise AssertionError("Modal node positions differ")
        for node in mode["node_shapes"]:
            position = tuple(node["position_m"])
            level = round(position[2] / grid["storey_height_m"])
            row = round(position[1] / grid["bay_y_m"])
            col = round(position[0] / grid["bay_x_m"])
            tag = 1 + (level * (grid["y_bays"] + 1) + row) * (grid["x_bays"] + 1) + col
            if node["storey"] != level or node["tag"] != tag:
                raise AssertionError("Modal node identity differs")
            ref = nodes[position]
            expected = _to_app_axes(physical[6 * ref.ID : 6 * ref.ID + 6])
            for dof, (actual, target) in enumerate(zip(node["shape"], expected, strict=True)):
                stats.compare(
                    "nodal_shapes", actual, target, SHAPE_ABS_TOL, f"{index + 1}/{position}/{dof}"
                )
        gx = sum(
            f["mass_kn_s2_per_m"] * s["ux"]
            for f, s in zip(floors, mode["floor_shapes"], strict=True)
        )
        gy = sum(
            f["mass_kn_s2_per_m"] * s["uy"]
            for f, s in zip(floors, mode["floor_shapes"], strict=True)
        )
        stats.compare("participation", mode["participation_x"], gx, SHAPE_ABS_TOL, f"{index + 1}/X")
        stats.compare("participation", mode["participation_y"], gy, SHAPE_ABS_TOL, f"{index + 1}/Y")
        stats.compare(
            "effective_mass", mode["effective_mass_x_kn_s2_per_m"], gx * gx, 1e-7, f"{index + 1}/X"
        )
        stats.compare(
            "effective_mass", mode["effective_mass_y_kn_s2_per_m"], gy * gy, 1e-7, f"{index + 1}/Y"
        )
        stats.compare(
            "mass_ratios",
            mode["effective_mass_ratio_x"],
            gx * gx / total_mass,
            SHAPE_ABS_TOL,
            f"{index + 1}/X",
        )
        stats.compare(
            "mass_ratios",
            mode["effective_mass_ratio_y"],
            gy * gy / total_mass,
            SHAPE_ABS_TOL,
            f"{index + 1}/Y",
        )
    # Compare invariant, mass-weighted subspace projectors: repeated eigenvectors
    # may be arbitrarily rotated. For singleton groups this also checks direction.
    start = 0
    groups = []
    while start < len(eigen):
        end = start + 1
        while end < len(eigen) and abs(eigen[end] - eigen[start]) <= 1e-7 * max(
            eigen[end], eigen[start]
        ):
            end += 1
        app = np.sqrt(masses)[:, None] * app_modes[:, start:end]
        ref = np.sqrt(masses)[:, None] * reference_modes[:, start:end]
        app_projector, ref_projector = app @ app.T, ref @ ref.T
        for row in range(len(masses)):
            for col in range(len(masses)):
                stats.compare(
                    "subspace_projectors",
                    app_projector[row, col],
                    ref_projector[row, col],
                    PROJECTION_ABS_TOL,
                    f"{start + 1}-{end}/{row}/{col}",
                )
        groups.append([start + 1, end])
        start = end
    stats.compare(
        "cumulative_mass_ratio", result["cumulative_effective_mass_ratio_x"], 1.0, 2e-6, "X"
    )
    stats.compare(
        "cumulative_mass_ratio", result["cumulative_effective_mass_ratio_y"], 1.0, 2e-6, "Y"
    )
    return {
        "result_hash": payload["result_hash"],
        "grid_bays": [grid["x_bays"], grid["y_bays"]],
        "storeys": grid["storeys"],
        "physical_nodes": len(nodes),
        "members": len(members),
        "modes": len(modes),
        "eigenspace_groups": groups,
        "comparison_groups": stats.groups,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Comparison output must be a new file")
    cases = []
    sample = None
    for path in args.fixtures:
        payload = json.loads(path.read_text(encoding="utf-8"))
        checked = compare_payload(payload)
        checked["fixture"] = path.name
        checked["fixture_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        cases.append(checked)
        if sample is None:
            sample = payload
        count = sum(int(g["count"]) for g in checked["comparison_groups"].values())
        print(f"PASS {path.name}: {count} comparisons")
    assert sample is not None
    controls = []
    for alteration in (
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
    ):
        forged = copy.deepcopy(sample)
        r = forged["result"]
        if alteration == "eigenvalue":
            r["modes"][0]["eigenvalue_per_s2"] *= 1.1
        elif alteration == "frequency":
            r["modes"][0]["frequency_hz"] *= 1.1
        elif alteration == "node_shape":
            r["modes"][0]["node_shapes"][-1]["shape"][2] += 0.01
        elif alteration == "node_identity":
            r["modes"][0]["node_shapes"][-1]["tag"] += 1
        elif alteration == "floor_shape":
            r["modes"][0]["floor_shapes"][0]["ux"] += 0.01
        elif alteration == "effective_mass":
            r["modes"][0]["effective_mass_x_kn_s2_per_m"] += 1
        elif alteration == "mass_ratio":
            r["modes"][0]["effective_mass_ratio_x"] += 0.1
        elif alteration == "mass":
            r["inputs"]["modal_floors"][0]["mass_kn_s2_per_m"] *= 2
        elif alteration == "inertia_factor":
            r["inputs"]["modal_floors"][0]["beam_inertia_factor"] = 0.9
        else:
            r["modes"].pop()
        forged["result_hash"] = _digest(r)
        try:
            compare_payload(forged)
        except (AssertionError, KeyError, ValueError, IndexError) as error:
            controls.append({"alteration": alteration, "status": "REFUSED", "reason": str(error)})
        else:
            raise AssertionError(f"Rehashed alteration was not refused: {alteration}")
    result = {
        "kind": "SYNTHETIC_RIGID_FLOOR_MODAL_PYNITE_COMPARISON",
        "status": "PASS",
        "reference": (
            f"PyNiteFEA {version('PyNiteFEA')}; NumPy {np.__version__}; SciPy {version('scipy')}"
        ),
        "platform": platform.platform(),
        "reduction": (
            "independent rigid-floor transform and static condensation; "
            "not native PyNite diaphragm or modal solver"
        ),
        "relative_tolerance": REL_TOL,
        "eigenvalue_absolute_tolerance_per_s2": EIGEN_ABS_TOL,
        "shape_absolute_tolerance": SHAPE_ABS_TOL,
        "projector_absolute_tolerance": PROJECTION_ABS_TOL,
        "building_design_approved": False,
        "code_compliance_verified": False,
        "response_spectrum_verified": False,
        "comparison_tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "reference_helper_sha256": hashlib.sha256(
            (ROOT / "tools/compare_pynite_frame.py").read_bytes()
        ).hexdigest(),
        "generator_sha256": hashlib.sha256(
            (ROOT / "tools/generate_modal_crosscheck.py").read_bytes()
        ).hexdigest(),
        "negative_controls": controls,
        "cases": cases,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"PASS: {len(cases)} cases; {len(controls)} rehashed negative controls refused")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
