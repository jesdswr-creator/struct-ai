"""Generate synthetic surface-pattern frames for a separate program comparison.

These are software fixtures, not real building loads or engineering approval. Units: kN, m.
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


def fixtures() -> dict[str, dict[str, Any]]:
    designs = {
        "x-dead": (2, 1, 3, 3.75, 5.25, "X", [6.0, 4.0, 2.0], [1.0, 3.0, 2.0], "DEAD"),
        "x-imposed": (3, 2, 2, 4.1, 4.7, "X", [7.0, 5.0], [3.5, 0.75], "IMPOSED"),
        "y-dead": (1, 3, 2, 4.1, 4.7, "Y", [5.0, 2.5], [1.5, 3.0], "DEAD"),
        "y-imposed": (2, 2, 3, 3.75, 5.25, "Y", [8.0, 6.0, 4.0], [2.0, 4.0, 1.0], "IMPOSED"),
    }
    result = {}
    for name, (x, y, levels, bx, by, span, dead, imposed, component) in designs.items():
        grid = frame_input(
            x_bays=x,
            y_bays=y,
            storeys=levels,
            bay_x_m=bx,
            bay_y_m=by,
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
                "x_bays": x,
                "y_bays": y,
                "storeys": levels,
                "bay_x_m": bx,
                "bay_y_m": by,
                "span_direction": span,
                "dead_kn_m2": dead,
                "imposed_kn_m2": imposed,
                "scope_confirmed": True,
            }
        )
        result[name] = {
            "grid": grid,
            "surface_run": surface.model_dump(mode="json"),
            "component": component,
        }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    for name, inputs in fixtures().items():
        run = service.run_surface_frame(inputs)
        service.save_grid_frame_result(args.output / f"{name}.frame.json", run)
        print(f"{name}: {run.result_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
