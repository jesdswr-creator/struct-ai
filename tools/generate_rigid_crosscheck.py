"""Generate synthetic rigid-floor cases for a separate-program mechanics check.

Values are illustrative inputs, not a building, code selection or seismic design. Units: kN, m.
The output directory must not already exist; it is scratch evidence, not an application project.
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
from tests.frame_fixture import frame_input  # noqa: E402
from tests.rigid_fixture import arithmetic_input, rigid_input  # noqa: E402


def fixtures() -> dict[str, dict[str, Any]]:
    """Cover sign, axis, offset, stiffness, irregularly weighted floors and different grids."""
    grid = frame_input(x_bays=1, y_bays=2, storeys=2, bay_x_m=3.8, bay_y_m=4.7)
    arithmetic = arithmetic_input(2, seismic_weights_kn=[1000.0, 850.0])
    cases = {
        "01-x-centred": ("X", 1, 0.0, 1.0, 1.0),
        "02-x-negative": ("X", -1, 0.4, 0.35, 0.7),
        "03-x-reversed-offset": ("X", 1, -0.7, 0.8, 0.2),
        "04-y-positive": ("Y", 1, 0.4, 0.35, 0.7),
        "05-y-negative": ("Y", -1, -0.5, 0.2, 0.4),
        "06-y-centred": ("Y", 1, 0.0, 1.0, 1.0),
        "07-low-bending": ("X", -1, -0.9, 0.01, 0.01),
        "08-y-opposite": ("Y", -1, 0.9, 0.9, 0.6),
    }
    values = {
        name: rigid_input(
            2,
            grid=grid,
            arithmetic=arithmetic,
            direction=axis,
            sign=sign,
            offset_m=offset,
            beam_inertia_factor=beam_factor,
            column_inertia_factor=column_factor,
        )
        for name, (axis, sign, offset, beam_factor, column_factor) in cases.items()
    }
    grid_three = frame_input(
        x_bays=2,
        y_bays=1,
        storeys=3,
        bay_x_m=3.75,
        bay_y_m=5.25,
        storey_height_m=3.4,
        beam_width_mm=340.0,
        beam_depth_mm=570.0,
        column_x_mm=460.0,
        column_y_mm=610.0,
        elastic_modulus_mpa=31000.0,
        poisson_ratio=0.24,
    )
    arithmetic_three = arithmetic_input(
        3,
        heights_m=[3.4, 6.8, 10.2],
        seismic_weights_kn=[1700.0, 0.0, 800.0],
        minimum_horizontal_coefficient=0.3,
    )
    values["09-three-storeys-zero-weight"] = rigid_input(
        3,
        grid=grid_three,
        arithmetic=arithmetic_three,
        direction="X",
        sign=1,
        offset_m=1.15,
        beam_inertia_factor=0.45,
        column_inertia_factor=0.75,
    )
    grid_max = frame_input(
        x_bays=3,
        y_bays=3,
        storeys=4,
        bay_x_m=4.1,
        bay_y_m=3.6,
        storey_height_m=3.2,
    )
    arithmetic_max = arithmetic_input(
        4,
        heights_m=[3.2, 6.4, 9.6, 12.8],
        seismic_weights_kn=[1000.0, 1250.0, 1200.0, 900.0],
    )
    values["10-maximum-grid"] = rigid_input(
        4,
        grid=grid_max,
        arithmetic=arithmetic_max,
        direction="Y",
        sign=-1,
        offset_m=-1.3,
        beam_inertia_factor=0.35,
        column_inertia_factor=0.7,
    )
    return values


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    for name, data in fixtures().items():
        run = service.run_rigid_frame(data)
        service.save_grid_frame_result(args.output / f"{name}.frame.json", run)
        print(f"{name}: {run.result_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
