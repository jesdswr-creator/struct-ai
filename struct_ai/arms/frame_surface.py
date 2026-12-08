"""Apply one explicitly selected one-way surface pattern to a regular frame.

This is isolated linear-elastic mechanics, not slab, seismic or building design.
Units: kN, m. The only applied loads are the selected unfactored surface pressures.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from struct_ai.arms.frame_models import (
    FrameBeamLineLoad,
    GridFrameBeamPatternResult,
    GridFrameInput,
    GridFrameRun,
)
from struct_ai.arms.frame_surface_models import (
    SurfaceFrameInput,
    SurfaceFrameResult,
    SurfaceFrameRun,
)
from struct_ai.exceptions import SolverFailure
from struct_ai.serialization import content_hash

# Same frozen software tolerances as the underlying v2 equilibrium calculation.
_BALANCE_ABS = 1e-7
_BALANCE_REL = 1e-7


def beam_locations(data: GridFrameInput) -> tuple[tuple[int, str, int, int, int], ...]:
    """Tags, kind, level, row and column for every beam in solver construction order."""
    locations = []
    tag = 0
    for level in range(1, data.storeys + 1):
        tag += (data.x_bays + 1) * (data.y_bays + 1)  # columns precede each level's beams
        for row in range(data.y_bays + 1):
            for col in range(data.x_bays):
                tag += 1
                locations.append((tag, "x_beam", level, row, col))
        for row in range(data.y_bays):
            for col in range(data.x_bays + 1):
                tag += 1
                locations.append((tag, "y_beam", level, row, col))
    return tuple(locations)


def surface_beam_pattern(inputs: SurfaceFrameInput) -> tuple[FrameBeamLineLoad, ...]:
    """Map full-length segment loads without averaging; nonreceiving beams are explicit zero."""
    selected = "dead_kn_m" if inputs.component == "DEAD" else "imposed_kn_m"
    source: dict[tuple[int, str, int, int], float] = {}
    for floor in inputs.surface_run.result.levels:
        for beam in floor.beams:
            key = (floor.level, beam.direction, beam.row, beam.column)
            if key in source:
                raise ValueError("Duplicate surface receiving-beam segment")
            source[key] = getattr(beam, selected)
    result = []
    used: set[tuple[int, str, int, int]] = set()
    for tag, kind, level, row, col in beam_locations(inputs.grid):
        key = (level, "X" if kind == "x_beam" else "Y", row, col)
        if key in source:
            used.add(key)
        result.append(FrameBeamLineLoad(member_tag=tag, down_kn_m=source.get(key, 0.0)))
    if used != set(source):
        raise ValueError("A surface receiving segment could not be mapped to a frame beam")
    return tuple(result)


def _node_tag(grid: GridFrameInput, level: int, row: int, col: int) -> int:
    return 1 + (level * (grid.y_bays + 1) + row) * (grid.x_bays + 1) + col


def _verify_topology(grid: GridFrameInput, case: GridFrameRun) -> None:
    """Independently reconstruct every node, support and member identity."""
    result = case.result
    nodes = []
    for level in range(grid.storeys + 1):
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays + 1):
                nodes.append(
                    (
                        _node_tag(grid, level, row, col),
                        level,
                        (col * grid.bay_x_m, row * grid.bay_y_m, level * grid.storey_height_m),
                    )
                )
    if tuple((node.tag, node.storey, node.position_m) for node in result.nodes) != tuple(nodes):
        raise ValueError("Surface-frame node topology differs from its grid")
    supports = tuple((tag, point) for tag, level, point in nodes if level == 0)
    if tuple((support.node, support.position_m) for support in result.supports) != supports:
        raise ValueError("Surface-frame support topology differs from its grid")
    if any(
        any(value != 0 for value in node.displacement) for node in result.nodes if not node.storey
    ):
        raise ValueError("Fixed support nodes must have zero displacement and rotation")
    members = []
    for level in range(1, grid.storeys + 1):
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays + 1):
                members.append(
                    (
                        "column",
                        _node_tag(grid, level - 1, row, col),
                        _node_tag(grid, level, row, col),
                        grid.storey_height_m,
                    )
                )
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays):
                members.append(
                    (
                        "x_beam",
                        _node_tag(grid, level, row, col),
                        _node_tag(grid, level, row, col + 1),
                        grid.bay_x_m,
                    )
                )
        for row in range(grid.y_bays):
            for col in range(grid.x_bays + 1):
                members.append(
                    (
                        "y_beam",
                        _node_tag(grid, level, row, col),
                        _node_tag(grid, level, row + 1, col),
                        grid.bay_y_m,
                    )
                )
    actual = tuple((m.kind, m.node_i, m.node_j, m.length_m) for m in result.members)
    if actual != tuple(members) or tuple(m.tag for m in result.members) != tuple(
        range(1, len(members) + 1)
    ):
        raise ValueError("Surface-frame member topology differs from its grid")


def _applied_vectors(inputs: SurfaceFrameInput) -> tuple[tuple[float, ...], ...]:
    """Reconstruct each beam's force and moment about global origin from its pattern."""
    grid = inputs.grid
    locations = beam_locations(grid)
    pattern = surface_beam_pattern(inputs)
    vectors = []
    for (tag, kind, _level, row, col), load in zip(locations, pattern, strict=True):
        if tag != load.member_tag:
            raise ValueError("Surface-frame beam identity differs")
        if kind == "x_beam":
            x, y, length = (col + 0.5) * grid.bay_x_m, row * grid.bay_y_m, grid.bay_x_m
        else:
            x, y, length = col * grid.bay_x_m, (row + 0.5) * grid.bay_y_m, grid.bay_y_m
        force_z = -load.down_kn_m * length
        vectors.append((0.0, 0.0, force_z, y * force_z, -x * force_z, 0.0))
    return tuple(vectors)


def verify_surface_case(inputs: SurfaceFrameInput, case: GridFrameRun) -> None:
    """Recheck source/mapping, geometry, applied loads and six support balances."""
    result, grid = case.result, inputs.grid
    if (
        not isinstance(result, GridFrameBeamPatternResult)
        or result.inputs != inputs.pattern_input()
    ):
        raise ValueError("Solved case does not contain the selected surface segment pattern")
    _verify_topology(grid, case)
    vectors = _applied_vectors(inputs)
    expected = tuple(math.fsum(vector[i] for vector in vectors) for i in range(6))
    surface = inputs.surface_run.result.inputs
    pressures = surface.dead_kn_m2 if inputs.component == "DEAD" else surface.imposed_kn_m2
    area = grid.x_bays * grid.bay_x_m * grid.y_bays * grid.bay_y_m
    total = math.fsum(pressure * area for pressure in pressures)
    panel_resultant = (
        0.0,
        0.0,
        -total,
        -total * grid.y_bays * grid.bay_y_m / 2,
        total * grid.x_bays * grid.bay_x_m / 2,
        0.0,
    )
    for actual, mapped, panel in zip(
        result.applied_resultant, expected, panel_resultant, strict=True
    ):
        if not math.isclose(mapped, panel, rel_tol=1e-10, abs_tol=2e-7) or not math.isclose(
            actual, mapped, rel_tol=1e-9, abs_tol=2e-7
        ):
            raise ValueError("Surface-frame applied resultant does not match the panel loads")
    support_vectors = []
    for support in result.supports:
        fx, fy, fz, mx, my, mz = support.reaction
        x, y, z = support.position_m
        support_vectors.append(
            (fx, fy, fz, mx + y * fz - z * fy, my + z * fx - x * fz, mz + x * fy - y * fx)
        )
    for index, check in enumerate(result.equilibrium):
        terms = [vector[index] for vector in (*vectors, *support_vectors)]
        magnitude = math.fsum(abs(value) for value in terms)
        residual = math.fsum(terms)
        tolerance = max(_BALANCE_ABS, _BALANCE_REL * magnitude)
        rounding = 1e-10 + 1e-12 * magnitude
        if (
            check.units != ("kN" if index < 3 else "kN·m")
            or not math.isclose(check.tolerance, tolerance, rel_tol=1e-9, abs_tol=1e-12)
            or abs(residual) > tolerance + rounding
            or abs(residual - check.residual) > rounding
        ):
            raise ValueError("Surface-frame support equilibrium does not match the applied loads")


def solve_surface_frame(
    inputs: SurfaceFrameInput, progress: Callable[[str], None]
) -> SurfaceFrameRun:
    """Solve and verify one selected pattern; refuse partial or inconsistent outputs."""
    from struct_ai.arms.grid_frame import solve_grid_frame

    progress("Mapping the selected unfactored surface component to every frame beam")
    case = solve_grid_frame(inputs.pattern_input(), progress)
    progress("Checking surface mapping, topology and six support-equilibrium components")
    try:
        result = SurfaceFrameResult(
            kind="EXPERIMENTAL_SURFACE_LOAD_FRAME",
            analysis_revision="regular-elastic-grid-surface-load-v1",
            building_design_available=False,
            verified_code_compliance=False,
            seismic_weight_calculated=False,
            surface_applied_to_frame=True,
            inputs=inputs,
            case=case,
        )
    except (ValueError, KeyError) as error:
        raise SolverFailure(
            f"Surface-frame verification failed; no result published: {error}",
            clause="SURFACE-FRAME PATTERN (software check, not a design code)",
            value=str(error),
            limit="matching source, beam pattern, topology and equilibrium",
        ) from error
    return SurfaceFrameRun(result=result, result_hash=content_hash(result))
