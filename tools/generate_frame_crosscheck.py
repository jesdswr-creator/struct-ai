"""Generate small synthetic two-case results for an independent frame-program comparison.

This is a developer verification fixture, not a real building or design. Units: kN and m.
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


def synthetic_pairs() -> dict[str, dict[str, Any]]:
    """Explicitly different load patterns, rectangular sections and small regular grids."""
    first = frame_pair_input(
        x_beam_down_kn_m=-5,
        y_beam_down_kn_m=12,
        joint_fx_kn=-9,
        joint_fy_kn=4,
        joint_fz_kn=7,
    )
    first["case_a"]["joint_fy_kn"] = -3
    second = frame_pair_input(
        x_beam_down_kn_m=-6,
        y_beam_down_kn_m=9,
        joint_fx_kn=-8,
        joint_fy_kn=5,
        joint_fz_kn=10,
    )
    second["case_a"] = frame_input(
        x_bays=1,
        y_bays=2,
        storeys=1,
        x_beam_down_kn_m=12,
        y_beam_down_kn_m=-4,
        joint_fx_kn=7,
        joint_fy_kn=-11,
        joint_fz_kn=-17,
    )
    third = frame_pair_input(
        x_beam_down_kn_m=7.25,
        y_beam_down_kn_m=-3.5,
        joint_fx_kn=-11,
        joint_fy_kn=6,
        joint_fz_kn=-14,
    )
    third["case_a"] = frame_input(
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
    return {"one-by-one": first, "one-by-two": second, "two-storey": third}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New or empty evidence folder")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, inputs in synthetic_pairs().items():
        run = service.run_grid_frame_pair(inputs)
        path = args.output / f"{name}.frame.json"
        service.save_grid_frame_result(path, run)  # New-only: never overwrites prior evidence.
        print(f"{name}: {run.result_hash} -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
