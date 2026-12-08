"""One-way simply supported surface-load arithmetic; not a code or building analysis.

Each panel's supplied uniform pressure is shared equally between the two selected
parallel support lines. Both pressure components remain unfactored and separate.
Units: kN, m and their combinations.
"""

from __future__ import annotations

import math

from struct_ai.loads.surface_models import (
    SurfaceBeamLoad,
    SurfaceLevelLoad,
    SurfaceLoadInput,
    SurfaceLoadResult,
    SurfaceLoadRun,
)
from struct_ai.serialization import content_hash

BALANCE_REL_TOL = 1e-12
BALANCE_ABS_TOL = 1e-9


def _receiving_beams(
    data: SurfaceLoadInput, dead: float, imposed: float
) -> tuple[SurfaceBeamLoad, ...]:
    """Create each loaded centreline beam segment; explicit panel support idealisation."""
    beams = []
    if data.span_direction == "X":
        # Panels span X; parallel Y beam lines at each X grid coordinate receive their halves.
        for row in range(data.y_bays):
            for col in range(data.x_bays + 1):
                edge = col in (0, data.x_bays)
                width = data.bay_x_m / 2 if edge else data.bay_x_m
                start = (col * data.bay_x_m, row * data.bay_y_m)
                end = (col * data.bay_x_m, (row + 1) * data.bay_y_m)
                beams.append(
                    SurfaceBeamLoad(
                        direction="Y",
                        row=row,
                        column=col,
                        support_line="EDGE" if edge else "INTERIOR",
                        start_xy_m=start,
                        end_xy_m=end,
                        length_m=data.bay_y_m,
                        tributary_width_m=width,
                        dead_kn_m=dead * width,
                        imposed_kn_m=imposed * width,
                    )
                )
    else:
        # Panels span Y; parallel X beam lines at each Y grid coordinate receive their halves.
        for row in range(data.y_bays + 1):
            for col in range(data.x_bays):
                edge = row in (0, data.y_bays)
                width = data.bay_y_m / 2 if edge else data.bay_y_m
                start = (col * data.bay_x_m, row * data.bay_y_m)
                end = ((col + 1) * data.bay_x_m, row * data.bay_y_m)
                beams.append(
                    SurfaceBeamLoad(
                        direction="X",
                        row=row,
                        column=col,
                        support_line="EDGE" if edge else "INTERIOR",
                        start_xy_m=start,
                        end_xy_m=end,
                        length_m=data.bay_x_m,
                        tributary_width_m=width,
                        dead_kn_m=dead * width,
                        imposed_kn_m=imposed * width,
                    )
                )
    return tuple(beams)


def _beam_resultants(
    beams: tuple[SurfaceBeamLoad, ...], load_type: str
) -> tuple[float, float, float]:
    """Sum force and its positive x/y first moments from separate beam-centre actions."""
    forces = [getattr(beam, load_type) * beam.length_m for beam in beams]
    x_moments = [
        force * (beam.start_xy_m[0] + beam.end_xy_m[0]) / 2
        for beam, force in zip(beams, forces, strict=True)
    ]
    y_moments = [
        force * (beam.start_xy_m[1] + beam.end_xy_m[1]) / 2
        for beam, force in zip(beams, forces, strict=True)
    ]
    return math.fsum(forces), math.fsum(x_moments), math.fsum(y_moments)


def calculate_levels(data: SurfaceLoadInput) -> tuple[SurfaceLevelLoad, ...]:
    """Compute and independently balance each level's beam loads against its full area."""
    plan_x, plan_y = data.x_bays * data.bay_x_m, data.y_bays * data.bay_y_m
    area = plan_x * plan_y
    levels = []
    for number, (dead, imposed) in enumerate(
        zip(data.dead_kn_m2, data.imposed_kn_m2, strict=True), 1
    ):
        beams = _receiving_beams(data, dead, imposed)
        dead_sums = _beam_resultants(beams, "dead_kn_m")
        imposed_sums = _beam_resultants(beams, "imposed_kn_m")
        for pressure, actual in ((dead, dead_sums), (imposed, imposed_sums)):
            force = pressure * area
            expected = (force, force * plan_x / 2, force * plan_y / 2)
            if any(
                not math.isclose(a, e, rel_tol=BALANCE_REL_TOL, abs_tol=BALANCE_ABS_TOL)
                for a, e in zip(actual, expected, strict=True)
            ):
                raise ValueError("Panel forces or their first moments do not balance")
        levels.append(
            SurfaceLevelLoad(
                level=number,
                area_m2=area,
                dead_kn_m2=dead,
                imposed_kn_m2=imposed,
                beams=beams,
                dead_total_kn=dead_sums[0],
                imposed_total_kn=imposed_sums[0],
                dead_first_moment_x_kn_m=dead_sums[1],
                dead_first_moment_y_kn_m=dead_sums[2],
                imposed_first_moment_x_kn_m=imposed_sums[1],
                imposed_first_moment_y_kn_m=imposed_sums[2],
            )
        )
    return tuple(levels)


def calculate_surface_loads(data: SurfaceLoadInput) -> SurfaceLoadRun:
    """Return a complete, checkable take-down; never apply it to a solver."""
    result = SurfaceLoadResult(
        kind="EXPERIMENTAL_ONE_WAY_SURFACE_TAKEDOWN",
        analysis_revision="one-way-surface-takedown-v1",
        building_design_available=False,
        verified_code_compliance=False,
        frame_loads_applied=False,
        seismic_weight_calculated=False,
        inputs=data,
        levels=calculate_levels(data),
    )
    return SurfaceLoadRun(result=result, result_hash=content_hash(result))
