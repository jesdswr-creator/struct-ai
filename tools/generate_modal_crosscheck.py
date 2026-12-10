"""Generate bounded synthetic modal cases for a separate-program comparison.

These are mechanics fixtures, not project models or code choices. The output directory
must not already exist. The independent comparator deliberately imports no app modules.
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
from tests.modal_fixture import modal_input  # noqa: E402


def fixtures() -> dict[str, dict[str, Any]]:
    cases = {
        "01-one-floor": modal_input(1),
        "02-two-offset": modal_input(2),
    }
    square = frame_input(storeys=2, bay_y_m=4.0, column_y_mm=400.0)
    symmetric = modal_input(2, grid=square)
    for floor in symmetric["modal_floors"]:
        floor.update(
            mass_kn_s2_per_m=100.0,
            polar_mass_kn_m_s2=1000.0,
            centre_x_m=2.0,
            centre_y_m=2.0,
            beam_inertia_factor=1.0,
            column_inertia_factor=1.0,
        )
    cases["03-symmetric-repeated"] = symmetric
    grid = frame_input(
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
    cases["04-three-level-variable"] = modal_input(3, grid=grid)
    low = modal_input(2, grid=frame_input(x_bays=1, y_bays=2, storeys=2))
    for floor in low["modal_floors"]:
        floor["beam_inertia_factor"] = floor["column_inertia_factor"] = 0.01
    cases["05-low-inertia"] = low
    asymmetric = modal_input(2)
    for floor, x, y, mass, polar in zip(
        asymmetric["modal_floors"],
        [0.0, 4.0],
        [5.0, 0.0],
        [40.0, 400.0],
        [10.0, 5000.0],
        strict=True,
    ):
        floor.update(centre_x_m=x, centre_y_m=y, mass_kn_s2_per_m=mass, polar_mass_kn_m_s2=polar)
    cases["06-mass-centres-at-corners"] = asymmetric
    maximum = frame_input(
        x_bays=3,
        y_bays=3,
        storeys=4,
        bay_x_m=4.1,
        bay_y_m=3.6,
        storey_height_m=3.2,
    )
    cases["07-maximum-grid"] = modal_input(4, grid=maximum)
    return cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    for name, data in fixtures().items():
        run = service.run_modal_frame(data)
        service.save_grid_frame_result(args.output / f"{name}.frame.json", run)
        print(f"{name}: {run.result_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
