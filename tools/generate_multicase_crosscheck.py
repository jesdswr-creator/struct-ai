"""Generate synthetic mixed-source multi-case frames for a separate-program comparison.

These generic prescribed forces are NOT code seismic loads or an approved building. Units kN, m.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from struct_ai.arms.frame_multicase import member_cut, member_extrema, source_frame  # noqa: E402
from struct_ai.services import engine_service as service  # noqa: E402
from tests.frame_fixture import frame_input  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    grid = frame_input(
        x_bays=2,
        y_bays=2,
        storeys=2,
        bay_x_m=4.0,
        bay_y_m=5.0,
        storey_height_m=3.4,
        beam_width_mm=340,
        beam_depth_mm=570,
        column_x_mm=460,
        column_y_mm=610,
        elastic_modulus_mpa=31000,
        poisson_ratio=0.24,
    )
    surface = service.run_surface_load_takedown(
        {
            "x_bays": 2,
            "y_bays": 2,
            "storeys": 2,
            "bay_x_m": 4.0,
            "bay_y_m": 5.0,
            "span_direction": "X",
            "dead_kn_m2": [6.0, 4.0],
            "imposed_kn_m2": [2.0, 1.5],
            "scope_confirmed": True,
        }
    )
    surface_data = surface.model_dump(mode="json")
    dead = service.run_surface_frame(
        {"grid": grid, "surface_run": surface_data, "component": "DEAD"}
    )
    imposed = service.run_surface_frame(
        {"grid": grid, "surface_run": surface_data, "component": "IMPOSED"}
    )
    lateral_x = service.run_prescribed_lateral(
        {
            "grid": grid,
            "direction": "X",
            "signed_total_force_kn": 40.0,
            "eccentricity_m": 1.2,
            "height_exponent": 2.0,
            "storey_weights_kn": [100.0, 150.0],
        }
    )
    lateral_y = service.run_prescribed_lateral(
        {
            "grid": grid,
            "direction": "Y",
            "signed_total_force_kn": 35.0,
            "eccentricity_m": -0.8,
            "height_exponent": 2.0,
            "storey_weights_kn": [100.0, 150.0],
        }
    )
    data = {
        "basis_reference": "Synthetic independent mechanics comparison only; not code loading",
        "sources": [
            {"name": name, "source": source.model_dump(mode="json")}
            for name, source in zip(
                ("DL", "LL", "PX", "PY"), (dead, imposed, lateral_x, lateral_y), strict=True
            )
        ],
        "combinations": [
            {"name": "GRAVITY", "factors": [1.5, 1.5, 0.0, 0.0]},
            {"name": "MIXED_X", "factors": [1.2, 1.2, 1.2, -0.36]},
            {"name": "MIXED_Y", "factors": [0.9, 0.0, -0.45, 1.5]},
            {"name": "REVERSED", "factors": [-0.5, 1.1, -1.0, -0.3]},
        ],
        "scope_confirmed": True,
    }
    run = service.run_multicase_frame(data, progress=print)
    path = args.output / "mixed.combinations.json"
    service.save_multicase_frame_result(path, run)
    # Retain actual application cut/extrema evaluations separately from the raw response.
    # The independent comparator checks the entire vectors against its own solved model,
    # including each reported component extreme and its concurrent actions.
    frame = source_frame(run.result.inputs.sources[0].source).result
    probes = {
        "result_hash": run.result_hash,
        "members": [
            {
                "tag": member.tag,
                "cuts": [
                    {
                        "combination": response.name,
                        "x_m": member.length_m * fraction,
                        "actions": member_cut(
                            run, response.name, member.tag, member.length_m * fraction
                        ),
                    }
                    for response in run.result.combinations
                    for fraction in (0.0, 0.137, 0.5, 0.83, 1.0)
                ],
                "extrema": member_extrema(run, member.tag),
            }
            for member in frame.members
        ],
    }
    (args.output / "probes.json").write_text(
        json.dumps(probes, allow_nan=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    print("Result", path, run.result_hash)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
