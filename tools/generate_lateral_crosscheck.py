"""Generate synthetic combination/lateral fixtures for a separate frame-program check.

The inputs are test values, not a building, project or design. Units: kN, m.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from struct_ai.services import engine_service as service  # noqa: E402
from tests.frame_fixture import frame_input, frame_pair_input  # noqa: E402


def lateral_fixtures() -> dict[str, dict[str, Any]]:
    return {
        "lateral-x": {
            "grid": frame_input(
                x_bays=2,
                y_bays=1,
                storeys=3,
                bay_x_m=3.75,
                bay_y_m=5.25,
                storey_height_m=3.4,
                beam_width_mm=340,
                beam_depth_mm=570,
                column_x_mm=460,
                column_y_mm=610,
                elastic_modulus_mpa=31000,
                poisson_ratio=0.24,
                x_beam_down_kn_m=-4.5,
                y_beam_down_kn_m=15.25,
                joint_fx_kn=13,
                joint_fy_kn=-9,
                joint_fz_kn=21,
            ),
            "direction": "X",
            "signed_total_force_kn": 140,
            "eccentricity_m": 0.55,
            "height_exponent": 2,
            "storey_weights_kn": [130, 105, 80],
        },
        "lateral-y": {
            "grid": frame_input(
                x_bays=1,
                y_bays=2,
                storeys=2,
                bay_x_m=4.1,
                bay_y_m=4.7,
                storey_height_m=3.2,
                x_beam_down_kn_m=7,
                y_beam_down_kn_m=-3,
                joint_fx_kn=2,
                joint_fy_kn=-3,
                joint_fz_kn=-8,
            ),
            "direction": "Y",
            "signed_total_force_kn": -180,
            "eccentricity_m": -0.6,
            "height_exponent": 1.5,
            "storey_weights_kn": [120, 90],
        },
    }


def combination_fixtures() -> dict[str, dict[str, Any]]:
    first = frame_pair_input(
        x_beam_down_kn_m=-5,
        y_beam_down_kn_m=12,
        joint_fx_kn=-9,
        joint_fy_kn=4,
        joint_fz_kn=7,
    )
    first["case_a"]["joint_fy_kn"] = -3
    second = frame_pair_input(
        x_beam_down_kn_m=7.25,
        y_beam_down_kn_m=-3.5,
        joint_fx_kn=-11,
        joint_fy_kn=6,
        joint_fz_kn=-14,
    )
    second["case_a"] = frame_input(
        x_bays=2,
        y_bays=1,
        storeys=2,
        bay_x_m=3.75,
        bay_y_m=5.25,
        storey_height_m=3.4,
        beam_width_mm=340,
        beam_depth_mm=570,
        column_x_mm=460,
        column_y_mm=610,
        elastic_modulus_mpa=31000,
        poisson_ratio=0.24,
        x_beam_down_kn_m=-4.5,
        y_beam_down_kn_m=15.25,
        joint_fx_kn=13,
        joint_fy_kn=-9,
        joint_fz_kn=21,
    )
    return {
        "combination-one": {"pair": first, "factor_a": 1.2, "factor_b": -0.5},
        "combination-two": {"pair": second, "factor_a": -0.8, "factor_b": 1.3},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, inputs in combination_fixtures().items():
        run = service.run_grid_frame_combination(inputs)
        service.save_grid_frame_result(args.output / f"{name}.frame.json", run)
        print(f"{name}: {run.result_hash}")
    for name, inputs in lateral_fixtures().items():
        run = service.run_prescribed_lateral(inputs)
        service.save_grid_frame_result(args.output / f"{name}.frame.json", run)
        print(f"{name}: {run.result_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
