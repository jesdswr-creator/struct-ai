"""Experimental 3D linear elastic rectangular-grid solver. Units: kN, m, radians.

Not a building design or code check. Geometry, material and all loads are explicit.
The OpenSees domain is process-global and shared with the existing 2D diagnostic.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from importlib.metadata import version
from typing import Any

from struct_ai import __version__
from struct_ai.arms.domain_lock import DOMAIN_LOCK
from struct_ai.arms.frame_models import (
    BalanceComponent,
    FrameMember,
    FrameNode,
    FrameSupport,
    GridFrameBeamPatternInput,
    GridFrameBeamPatternResult,
    GridFrameInput,
    GridFrameResultV2,
    GridFrameRun,
    GridFrameStoreyInput,
    GridFrameStoreyResult,
    SectionProperties,
)
from struct_ai.arms.frame_stations import calculate_member_stations
from struct_ai.codes.registry import CodeRegistry
from struct_ai.exceptions import SolverFailure
from struct_ai.serialization import content_hash

# 100 odd terms, from n=1 to 199; a numerical truncation, NOT a code factor.
_TORSION_TERMS = 100
_EQUILIBRIUM_RELATIVE_TOLERANCE = 1e-7
_EQUILIBRIUM_ABSOLUTE_TOLERANCE = 1e-7


def rectangular_torsion_j(side_1_m: float, side_2_m: float) -> float:
    """St-Venant torsion for a solid rectangle, truncated odd Fourier series. Units: m⁴."""
    if not all(math.isfinite(side) and side > 0 for side in (side_1_m, side_2_m)):
        raise ValueError("Rectangle sides must be positive and finite")
    a, b = max(side_1_m, side_2_m), min(side_1_m, side_2_m)
    odd_sum = math.fsum(
        math.tanh(n * math.pi * a / (2 * b)) / n**5 for n in range(1, 2 * _TORSION_TERMS, 2)
    )
    return a * b**3 / 3 * (1 - 192 * b / (math.pi**5 * a) * odd_sum)


def _sections(data: GridFrameInput) -> tuple[SectionProperties, SectionProperties]:
    """Gross rectangles; beam local z is vertical, column local z is global X. Units: SI."""
    beam_w, beam_d = data.beam_width_mm / 1000, data.beam_depth_mm / 1000
    cx, cy = data.column_x_mm / 1000, data.column_y_mm / 1000
    e = data.elastic_modulus_mpa * 1000  # 1 MPa = 1000 kN/m²
    g = e / (2 * (1 + data.poisson_ratio))
    beam = SectionProperties(
        area_m2=beam_w * beam_d,
        iy_m4=beam_w * beam_d**3 / 12,
        iz_m4=beam_d * beam_w**3 / 12,
        torsion_j_m4=rectangular_torsion_j(beam_w, beam_d),
        elastic_modulus_kn_m2=e,
        shear_modulus_kn_m2=g,
    )
    column = SectionProperties(
        area_m2=cx * cy,
        iy_m4=cy * cx**3 / 12,
        iz_m4=cx * cy**3 / 12,
        torsion_j_m4=rectangular_torsion_j(cx, cy),
        elastic_modulus_kn_m2=e,
        shear_modulus_kn_m2=g,
    )
    return beam, column


def _node_tag(data: GridFrameInput, level: int, row: int, col: int) -> int:
    return 1 + (level * (data.y_bays + 1) + row) * (data.x_bays + 1) + col


def _add_element(
    ops: Any, tag: int, i: int, j: int, section: SectionProperties, transformation: int
) -> None:
    ops.element(
        "elasticBeamColumn",
        tag,
        i,
        j,
        section.area_m2,
        section.elastic_modulus_kn_m2,
        section.shear_modulus_kn_m2,
        section.torsion_j_m4,
        section.iy_m4,
        section.iz_m4,
        transformation,
    )


def _moment_at_origin(position: tuple[float, float, float], force: tuple[float, float, float]):
    x, y, z = position
    fx, fy, fz = force
    return y * fz - z * fy, z * fx - x * fz, x * fy - y * fx


def _six(values: Any, source: str) -> tuple[float, float, float, float, float, float]:
    values = tuple(float(value) for value in values)
    if len(values) != 6 or not all(math.isfinite(value) for value in values):
        raise SolverFailure(
            f"OpenSees returned invalid {source}; no result published.",
            clause="SOLVER FINITE OUTPUT (software check)",
            value=values,
            limit="six finite values",
        )
    return values  # type: ignore[return-value]


def _balance(applied: list[tuple[float, ...]], supports: tuple[FrameSupport, ...]):
    """Independent global equilibrium from explicit loads plus reported reactions."""
    columns: list[list[float]] = [[] for _ in range(6)]
    for vector in applied:
        for index, value in enumerate(vector):
            columns[index].append(value)
    applied_resultant = tuple(math.fsum(column) for column in columns)
    for support in supports:
        fx, fy, fz, mx, my, mz = support.reaction
        rxm, rym, rzm = _moment_at_origin(support.position_m, (fx, fy, fz))
        for index, value in enumerate((fx, fy, fz, mx + rxm, my + rym, mz + rzm)):
            columns[index].append(value)
    names = ("Fx", "Fy", "Fz", "Mx", "My", "Mz")
    checks = []
    for index, (name, column) in enumerate(zip(names, columns, strict=True)):
        residual = math.fsum(column)
        tolerance = max(
            _EQUILIBRIUM_ABSOLUTE_TOLERANCE,
            _EQUILIBRIUM_RELATIVE_TOLERANCE * math.fsum(abs(value) for value in column),
        )
        if not math.isfinite(residual) or not math.isfinite(tolerance) or abs(residual) > tolerance:
            raise SolverFailure(
                f"Global {name} equilibrium failed; no result published.",
                clause="EXPERIMENTAL FRAME EQUILIBRIUM (software check, not a code clause)",
                value=residual,
                limit=tolerance,
            )
        checks.append(
            BalanceComponent(
                component=name,
                residual=residual,
                tolerance=tolerance,
                units="kN" if index < 3 else "kN·m",
            )
        )
    return applied_resultant, tuple(checks)


def solve_grid_frame(inputs: GridFrameInput, progress: Callable[[str], None]) -> GridFrameRun:
    """Run a single bounded static case. A successful result is not a design. Units: SI."""
    if not DOMAIN_LOCK.acquire(blocking=False):
        raise SolverFailure(
            "OpenSees is already running in this process; use an isolated service job.",
            clause="OPENSEES PROCESS-GLOBAL DOMAIN (software constraint)",
            value="concurrent call",
            limit="one OpenSees domain per process",
        )
    try:
        try:
            import openseespy.opensees as ops
        except (ImportError, RuntimeError, OSError) as error:
            raise SolverFailure(
                f"OpenSeesPy could not load its native library: {error}",
                clause="OPENSEES RUNTIME (software constraint)",
                value=type(error).__name__,
                limit="working pinned OpenSeesPy package and native libraries",
            ) from error
        try:
            return _solve(ops, inputs, progress)
        except SolverFailure:
            raise
        except Exception as error:
            raise SolverFailure(
                f"Experimental frame analysis failed: {type(error).__name__}: {error}",
                clause="EXPERIMENTAL FRAME SOLVER (software constraint)",
                value=type(error).__name__,
                limit="successful finite balanced linear analysis",
            ) from error
        finally:
            ops.wipe()
    finally:
        DOMAIN_LOCK.release()


def _solve(ops: Any, data: GridFrameInput, progress: Callable[[str], None]) -> GridFrameRun:
    progress("Building regular 3D centreline frame")
    ops.wipe()
    ops.model("basic", "-ndm", 3, "-ndf", 6)
    # Beams: local z=global +Z. Columns: local z=global +X, local y=global -Y.
    ops.geomTransf("Linear", 1, 1.0, 0.0, 0.0)
    ops.geomTransf("Linear", 2, 0.0, 0.0, 1.0)
    beam, column = _sections(data)
    positions: dict[int, tuple[int, tuple[float, float, float]]] = {}
    for level in range(data.storeys + 1):
        for row in range(data.y_bays + 1):
            for col in range(data.x_bays + 1):
                node = _node_tag(data, level, row, col)
                point = (col * data.bay_x_m, row * data.bay_y_m, level * data.storey_height_m)
                positions[node] = level, point
                ops.node(node, *point)
                if level == 0:
                    ops.fix(node, 1, 1, 1, 1, 1, 1)

    # Each stored tuple is tag, kind, end tags, length and applied downward line load.
    entries: list[tuple[int, str, int, int, float, float]] = []
    beam_pattern = (
        {load.member_tag: load.down_kn_m for load in data.beam_line_loads}
        if isinstance(data, GridFrameBeamPatternInput)
        else None
    )
    tag = 0
    for level in range(1, data.storeys + 1):
        for row in range(data.y_bays + 1):
            for col in range(data.x_bays + 1):
                tag += 1
                i, j = _node_tag(data, level - 1, row, col), _node_tag(data, level, row, col)
                _add_element(ops, tag, i, j, column, 1)
                entries.append((tag, "column", i, j, data.storey_height_m, 0.0))
        for row in range(data.y_bays + 1):
            for col in range(data.x_bays):
                tag += 1
                i, j = _node_tag(data, level, row, col), _node_tag(data, level, row, col + 1)
                _add_element(ops, tag, i, j, beam, 2)
                load = beam_pattern[tag] if beam_pattern is not None else data.x_beam_down_kn_m
                entries.append((tag, "x_beam", i, j, data.bay_x_m, load))
        for row in range(data.y_bays):
            for col in range(data.x_bays + 1):
                tag += 1
                i, j = _node_tag(data, level, row, col), _node_tag(data, level, row + 1, col)
                _add_element(ops, tag, i, j, beam, 2)
                load = beam_pattern[tag] if beam_pattern is not None else data.y_beam_down_kn_m
                entries.append((tag, "y_beam", i, j, data.bay_y_m, load))

    progress("Applying the explicit joint and beam load case")
    ops.timeSeries("Linear", 1)
    ops.pattern("Plain", 1, 1)
    applied: list[tuple[float, ...]] = []
    base_force = (data.joint_fx_kn, data.joint_fy_kn, data.joint_fz_kn)
    for node, (level, point) in positions.items():
        if level:
            joint_force = (
                tuple(
                    math.fsum((base, extra))
                    for base, extra in zip(
                        base_force,
                        data.joint_extra_by_node_kn[
                            node - (data.x_bays + 1) * (data.y_bays + 1) - 1
                        ],
                        strict=True,
                    )
                )
                if isinstance(data, GridFrameStoreyInput)
                else base_force
            )
            ops.load(node, *joint_force, 0.0, 0.0, 0.0)
            applied.append((*joint_force, *_moment_at_origin(point, joint_force)))
    for tag, kind, i, j, length, line_load in entries:
        if kind == "column":
            continue
        # For both horizontal beam orientations local z is global +Z.
        ops.eleLoad("-ele", tag, "-type", "-beamUniform", 0.0, -line_load, 0.0)
        point = tuple((a + b) / 2 for a, b in zip(positions[i][1], positions[j][1], strict=True))
        resultant = (0.0, 0.0, -line_load * length)
        applied.append((*resultant, *_moment_at_origin(point, resultant)))
    ops.constraints("Plain")
    ops.numberer("Plain")
    ops.system("BandGeneral")
    ops.algorithm("Linear")
    ops.integrator("LoadControl", 1.0)
    ops.analysis("Static")
    progress("Solving linear static frame")
    status = ops.analyze(1)
    if status != 0:
        raise SolverFailure(
            "OpenSees could not solve the frame; no result published.",
            clause="OPENSEES analyze(1) return contract (software constraint)",
            value=status,
            limit=0,
        )
    ops.reactions()
    nodes = tuple(
        FrameNode(
            tag=tag,
            storey=level,
            position_m=point,
            displacement=_six(ops.nodeDisp(tag), "displacement"),
        )
        for tag, (level, point) in positions.items()
    )
    supports = tuple(
        FrameSupport(node=tag, position_m=point, reaction=_six(ops.nodeReaction(tag), "reaction"))
        for tag, (level, point) in positions.items()
        if level == 0
    )
    members = []
    for tag, kind, i, j, length, _load in entries:
        action = tuple(float(value) for value in ops.eleResponse(tag, "localForce"))
        if len(action) != 12 or not all(math.isfinite(value) for value in action):
            raise SolverFailure(
                f"Invalid local end actions for member {tag}; no result published.",
                clause="SOLVER FINITE OUTPUT (software check)",
                value=action,
                limit="12 finite local member-end forces/moments",
            )
        members.append(
            FrameMember(
                tag=tag,
                kind=kind,
                node_i=i,
                node_j=j,
                length_m=length,
                local_end_actions=action,
            )
        )
    progress("Checking global force and moment equilibrium")
    resultant, equilibrium = _balance(applied, supports)
    progress("Recovering single-case member station cuts and checking both ends")
    member_stations = calculate_member_stations(data, tuple(members))
    storey_pattern = isinstance(data, GridFrameStoreyInput)
    segment_pattern = isinstance(data, GridFrameBeamPatternInput)
    result_type = (
        GridFrameStoreyResult
        if storey_pattern
        else GridFrameBeamPatternResult
        if segment_pattern
        else GridFrameResultV2
    )
    result = result_type(
        kind="EXPERIMENTAL_GRID_FRAME",
        analysis_revision=(
            "regular-elastic-grid-storey-load-v1"
            if storey_pattern
            else "regular-elastic-grid-beam-pattern-v1"
            if segment_pattern
            else "regular-elastic-grid-v2"
        ),
        building_design_available=False,
        verified_code_compliance=False,
        engine_version=__version__,
        solver_version=str(ops.version()),
        solver_package_version=version("openseespy"),
        inputs=data,
        beam=beam,
        column=column,
        nodes=nodes,
        supports=supports,
        members=tuple(members),
        member_stations=member_stations,
        applied_resultant=resultant,
        equilibrium=equilibrium,
        code_usage=CodeRegistry.load().new_tracker().snapshot(),
        limitations=(
            "EXPERIMENTAL linear static mechanics only. Not a building design or code check.",
            "Uniform grid, fixed bases and rigid centreline joints; no diaphragm or offsets.",
            "Only the explicitly entered case is analysed; no self-weight is automatically added.",
            (
                "Prescribed storey forces are not code-generated earthquake forces. No mass, "
                "dynamic analysis or code drift checks."
                if storey_pattern
                else (
                    "One explicit unfactored surface component is applied by beam segment. "
                    "No other loads, combinations, seismic weight, wind or drift checks."
                    if segment_pattern
                    else (
                        "No slab loads, walls, soil, combinations, wind, earthquake, "
                        "mass or drift checks."
                    )
                )
            ),
            "No P-delta, cracking, shear deformation, dynamics, detailing or foundation analysis.",
            "Station cuts and extrema represent ONE case only, not load-combination envelopes.",
            "Equilibrium is a numerical check, not proof that inputs or assumptions are suitable.",
        ),
    )
    return GridFrameRun(result=result, result_hash=content_hash(result))
