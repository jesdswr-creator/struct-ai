"""Rigid in-plane diaphragm response to one explicitly supplied arithmetic case.

This is a separate linear-mechanics experiment. It does NOT select an earthquake
method or establish code eligibility, eccentricities, scenarios, or member design.
Units: kN, m, radians. Loads act at each geometric centre plus a manual offset.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from importlib.metadata import version
from types import SimpleNamespace
from typing import Any

from struct_ai import __version__
from struct_ai.arms.domain_lock import DOMAIN_LOCK
from struct_ai.arms.frame_lateral_models import StoreyTranslation
from struct_ai.arms.frame_models import FrameMember, FrameNode, FrameSupport, SectionProperties
from struct_ai.arms.frame_rigid_models import (
    RigidFloorForce,
    RigidFloorMotion,
    RigidFrameInput,
    RigidFrameResult,
    RigidFrameRun,
)
from struct_ai.arms.frame_stations import calculate_member_stations
from struct_ai.arms.grid_frame import _add_element, _balance, _node_tag, _sections, _six
from struct_ai.exceptions import SolverFailure
from struct_ai.serialization import content_hash

# Local axes are explicitly frozen for this separate result revision.
_AXES = {
    "column": ((0, 0, 1), (0, -1, 0), (1, 0, 0)),
    "x_beam": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "y_beam": ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
}


def effective_sections(data: RigidFrameInput) -> tuple[SectionProperties, SectionProperties]:
    """Multiply both bending inertias only; no code factors are selected here."""
    beam, column = _sections(data.grid)
    return tuple(
        SectionProperties.model_validate(
            section.model_dump()
            | {"iy_m4": section.iy_m4 * factor, "iz_m4": section.iz_m4 * factor}
        )
        for section, factor in (
            (beam, data.beam_inertia_factor),
            (column, data.column_inertia_factor),
        )
    )  # type: ignore[return-value]


def floor_forces(data: RigidFrameInput) -> tuple[RigidFloorForce, ...]:
    """Resolve the signed level forces and manual lever arm into master loads."""
    axis = data.arithmetic.result.x if data.direction == "X" else data.arithmetic.result.y
    floors = []
    for level in axis.levels:
        signed = data.sign * level.positive_force_kn
        fx, fy = (signed, 0.0) if data.direction == "X" else (0.0, signed)
        # X force at +Y produces negative Mz; Y force at +X produces positive Mz.
        mz = (fy - fx) * data.offset_m
        floors.append(
            RigidFloorForce(
                storey=level.level,
                height_m=level.level * data.grid.storey_height_m,
                fx_kn=fx,
                fy_kn=fy,
                mz_kn_m=mz,
            )
        )
    return tuple(floors)


def applied_vectors(data: RigidFrameInput) -> list[tuple[float, ...]]:
    """Express every applied master load about the global origin."""
    cx = data.grid.x_bays * data.grid.bay_x_m / 2
    cy = data.grid.y_bays * data.grid.bay_y_m / 2
    return [
        (
            f.fx_kn,
            f.fy_kn,
            0.0,
            -f.height_m * f.fy_kn,
            f.height_m * f.fx_kn,
            cx * f.fy_kn - cy * f.fx_kn + f.mz_kn_m,
        )
        for f in floor_forces(data)
    ]


def translations(
    data: RigidFrameInput, nodes: tuple[FrameNode, ...]
) -> tuple[StoreyTranslation, ...]:
    """Relative nodal translations, not amplified or compared to any drift limit."""
    grid = data.grid
    by_tag = {node.tag: node for node in nodes}
    result = []
    for level in range(1, grid.storeys + 1):
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays + 1):
                low = by_tag[_node_tag(grid, level - 1, row, col)]
                high = by_tag[_node_tag(grid, level, row, col)]
                dx = high.displacement[0] - low.displacement[0]
                dy = high.displacement[1] - low.displacement[1]
                result.append(
                    StoreyTranslation(
                        storey=level,
                        lower_node=low.tag,
                        upper_node=high.tag,
                        position_xy_m=(col * grid.bay_x_m, row * grid.bay_y_m),
                        dx_m=dx,
                        dy_m=dy,
                        dx_over_height=dx / grid.storey_height_m,
                        dy_over_height=dy / grid.storey_height_m,
                    )
                )
    return tuple(result)


def _check_element_response(
    member: FrameMember, nodes: dict[int, FrameNode], section: SectionProperties
) -> None:
    """Check the zero-member-load 3D elastic constitutive law from stored displacements."""
    axes = _AXES[member.kind]
    d: list[float] = []
    for node_tag in (member.node_i, member.node_j):
        disp = nodes[node_tag].displacement
        for block in (0, 3):
            d.extend(math.fsum(axis[k] * disp[block + k] for k in range(3)) for axis in axes)
    stiffness = [[0.0] * 12 for _ in range(12)]
    length = member.length_m

    def pair(i: int, j: int, value: float) -> None:
        stiffness[i][i] += value
        stiffness[i][j] -= value
        stiffness[j][i] -= value
        stiffness[j][j] += value

    def bending(ids: tuple[int, int, int, int], inertia: float, sign: int) -> None:
        e = section.elastic_modulus_kn_m2
        a, b = 12 * e * inertia / length**3, sign * 6 * e * inertia / length**2
        c, f = 4 * e * inertia / length, 2 * e * inertia / length
        block = ((a, b, -a, b), (b, c, -b, f), (-a, -b, a, -b), (b, f, -b, c))
        for row, i in enumerate(ids):
            for col, j in enumerate(ids):
                stiffness[i][j] += block[row][col]

    pair(0, 6, section.elastic_modulus_kn_m2 * section.area_m2 / length)
    pair(3, 9, section.shear_modulus_kn_m2 * section.torsion_j_m4 / length)
    bending((1, 5, 7, 11), section.iz_m4, 1)
    bending((2, 4, 8, 10), section.iy_m4, -1)
    for actual, row in zip(member.local_end_actions, stiffness, strict=True):
        terms = [k * u for k, u in zip(row, d, strict=True)]
        if not all(math.isfinite(term) for term in terms):
            raise ValueError(f"Member {member.tag} constitutive terms are not finite")
        expected = math.fsum(terms)
        tolerance = 2e-6 + 1e-7 * abs(expected) + 1e-11 * math.fsum(abs(t) for t in terms)
        if (
            not all(math.isfinite(value) for value in (expected, tolerance))
            or abs(actual - expected) > tolerance
        ):
            raise ValueError(f"Member {member.tag} actions do not match stored displacements")


def _check_joint_equilibrium(result: RigidFrameResult) -> None:
    """Check free DOFs, floor generalized equilibrium and base reactions independently."""
    nodes = {node.tag: node for node in result.nodes}
    sums: dict[int, list[list[float]]] = {tag: [[] for _ in range(6)] for tag in nodes}
    for member in result.members:
        axes = _AXES[member.kind]
        for end, node in enumerate((member.node_i, member.node_j)):
            local = member.local_end_actions[end * 6 : end * 6 + 6]
            for block in (0, 3):
                for global_axis in range(3):
                    sums[node][block + global_axis].append(
                        math.fsum(axes[i][global_axis] * local[block + i] for i in range(3))
                    )

    def check(terms: list[float], expected: float, name: str) -> None:
        residual = math.fsum([*terms, -expected])
        tolerance = 2e-6 + 1e-7 * math.fsum(abs(v) for v in (*terms, expected))
        if abs(residual) > tolerance:
            raise ValueError(f"{name} does not satisfy nodal equilibrium")

    for support in result.supports:
        for idx, expected in enumerate(support.reaction):
            check(sums[support.node][idx], expected, f"Support {support.node} DOF {idx}")
    grid = result.inputs.grid
    cx, cy = grid.x_bays * grid.bay_x_m / 2, grid.y_bays * grid.bay_y_m / 2
    for floor in result.floor_forces:
        floor_nodes = [node for node in result.nodes if node.storey == floor.storey]
        for node in floor_nodes:
            for idx in (2, 3, 4):  # vertical translation and rotations about X/Y remain free
                check(sums[node.tag][idx], 0.0, f"Node {node.tag} DOF {idx}")
        fx = [v for node in floor_nodes for v in sums[node.tag][0]]
        fy = [v for node in floor_nodes for v in sums[node.tag][1]]
        mz = [
            term
            for node in floor_nodes
            for term in (
                *sums[node.tag][5],
                *((node.position_m[0] - cx) * v for v in sums[node.tag][1]),
                *((cy - node.position_m[1]) * v for v in sums[node.tag][0]),
            )
        ]
        check(fx, floor.fx_kn, f"Floor {floor.storey} Fx")
        check(fy, floor.fy_kn, f"Floor {floor.storey} Fy")
        check(mz, floor.mz_kn_m, f"Floor {floor.storey} Mz")


def verify_result(result: RigidFrameResult) -> None:
    """Check load mapping, rigid constraints, topology, statics and constitutive response."""
    from struct_ai.arms.frame_surface import _verify_topology

    data, grid = result.inputs, result.inputs.grid
    if result.floor_forces != floor_forces(data):
        raise ValueError("Floor forces do not match the attached arithmetic and manual scenario")
    if (result.beam, result.column) != effective_sections(data):
        raise ValueError("Stored effective section properties do not match the selected factors")
    _verify_topology(grid, SimpleNamespace(result=result))  # type: ignore[arg-type]
    if tuple(floor.storey for floor in result.floor_motions) != tuple(range(1, grid.storeys + 1)):
        raise ValueError("One ordered master motion per storey is required")
    motions = {floor.storey: floor for floor in result.floor_motions}
    cx, cy = grid.x_bays * grid.bay_x_m / 2, grid.y_bays * grid.bay_y_m / 2
    for node in result.nodes:
        if not node.storey:
            continue
        master = motions[node.storey]
        x, y, _ = node.position_m
        expected = (
            master.ux_m - (y - cy) * master.rz_rad,
            master.uy_m + (x - cx) * master.rz_rad,
            master.rz_rad,
        )
        actual = (node.displacement[0], node.displacement[1], node.displacement[5])
        if any(
            not math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-11)
            for a, b in zip(actual, expected, strict=True)
        ):
            raise ValueError(f"Node {node.tag} does not satisfy rigid in-plane floor motion")
    if result.storey_translations != translations(data, result.nodes):
        raise ValueError("Stored relative translations do not match the frame nodes")
    try:
        stations = calculate_member_stations(grid, result.members)
    except (SolverFailure, ArithmeticError) as error:
        raise ValueError("Stored member end actions do not balance") from error
    if result.member_stations != stations:
        raise ValueError("Stored member cuts do not match the member actions")
    by_tag = {node.tag: node for node in result.nodes}
    for member in result.members:
        _check_element_response(
            member, by_tag, result.column if member.kind == "column" else result.beam
        )
    _check_joint_equilibrium(result)
    try:
        resultant, equilibrium = _balance(applied_vectors(data), result.supports)
    except SolverFailure as error:
        raise ValueError("Support reactions do not balance the applied floor loads") from error
    if result.applied_resultant != resultant or result.equilibrium != equilibrium:
        raise ValueError("Stored applied resultant or equilibrium evidence differs")


def solve_rigid_frame(data: RigidFrameInput, progress: Callable[[str], None]) -> RigidFrameRun:
    """Use one private OpenSees domain; publish only a verified, balanced result."""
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
            return _solve(ops, data, progress)
        except SolverFailure:
            raise
        except Exception as error:
            raise SolverFailure(
                f"Rigid-floor mechanics failed; no result published: {error}",
                clause="RIGID DIAPHRAGM EXPERIMENT (software constraint)",
                value=type(error).__name__,
                limit="complete, finite, balanced, internally consistent linear response",
            ) from error
        finally:
            ops.wipe()
    finally:
        DOMAIN_LOCK.release()


def _solve(ops: Any, data: RigidFrameInput, progress: Callable[[str], None]) -> RigidFrameRun:
    grid = data.grid
    progress("Building a separate rigid-floor, effective-inertia frame")
    ops.wipe()
    ops.model("basic", "-ndm", 3, "-ndf", 6)
    ops.geomTransf("Linear", 1, 1.0, 0.0, 0.0)
    ops.geomTransf("Linear", 2, 0.0, 0.0, 1.0)
    beam, column = effective_sections(data)
    positions: dict[int, tuple[int, tuple[float, float, float]]] = {}
    for level in range(grid.storeys + 1):
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays + 1):
                tag = _node_tag(grid, level, row, col)
                point = (col * grid.bay_x_m, row * grid.bay_y_m, level * grid.storey_height_m)
                positions[tag] = (level, point)
                ops.node(tag, *point)
                if not level:
                    ops.fix(tag, 1, 1, 1, 1, 1, 1)
    cx, cy = grid.x_bays * grid.bay_x_m / 2, grid.y_bays * grid.bay_y_m / 2
    for level in range(1, grid.storeys + 1):
        master = 1000 + level  # disjoint from <= 80 physical grid-node tags
        ops.node(master, cx, cy, level * grid.storey_height_m)
        ops.fix(master, 0, 0, 1, 1, 1, 0)
        slaves = [
            _node_tag(grid, level, row, col)
            for row in range(grid.y_bays + 1)
            for col in range(grid.x_bays + 1)
        ]
        ops.rigidDiaphragm(3, master, *slaves)
    entries: list[tuple[int, str, int, int, float]] = []
    tag = 0
    for level in range(1, grid.storeys + 1):
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays + 1):
                tag += 1
                i, j = _node_tag(grid, level - 1, row, col), _node_tag(grid, level, row, col)
                _add_element(ops, tag, i, j, column, 1)
                entries.append((tag, "column", i, j, grid.storey_height_m))
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays):
                tag += 1
                i, j = _node_tag(grid, level, row, col), _node_tag(grid, level, row, col + 1)
                _add_element(ops, tag, i, j, beam, 2)
                entries.append((tag, "x_beam", i, j, grid.bay_x_m))
        for row in range(grid.y_bays):
            for col in range(grid.x_bays + 1):
                tag += 1
                i, j = _node_tag(grid, level, row, col), _node_tag(grid, level, row + 1, col)
                _add_element(ops, tag, i, j, beam, 2)
                entries.append((tag, "y_beam", i, j, grid.bay_y_m))
    progress("Applying the attached arithmetic as one signed, manually offset case")
    loads = floor_forces(data)
    ops.timeSeries("Linear", 1)
    ops.pattern("Plain", 1, 1)
    for floor in loads:
        ops.load(1000 + floor.storey, floor.fx_kn, floor.fy_kn, 0.0, 0.0, 0.0, floor.mz_kn_m)
    # A rigid diaphragm's constraint matrix contains position-dependent offsets.
    # Plain constraints do not correctly enforce that matrix; use Transformation.
    ops.constraints("Transformation")
    ops.numberer("Plain")
    ops.system("BandGeneral")
    ops.algorithm("Linear")
    ops.integrator("LoadControl", 1.0)
    ops.analysis("Static")
    progress("Solving the isolated rigid-floor linear case")
    status = ops.analyze(1)
    if status != 0:
        raise ValueError(f"OpenSees analyze(1) returned {status}")
    ops.reactions()
    motions = []
    for level in range(1, grid.storeys + 1):
        motion = _six(ops.nodeDisp(1000 + level), "floor master displacement")
        motions.append(
            RigidFloorMotion(storey=level, ux_m=motion[0], uy_m=motion[1], rz_rad=motion[5])
        )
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
        if not level
    )
    members = []
    for tag, kind, i, j, length in entries:
        action = tuple(float(value) for value in ops.eleResponse(tag, "localForce"))
        if len(action) != 12 or not all(math.isfinite(value) for value in action):
            raise ValueError(f"Invalid local member actions for {tag}")
        members.append(
            FrameMember(
                tag=tag, kind=kind, node_i=i, node_j=j, length_m=length, local_end_actions=action
            )
        )
    progress("Checking diaphragm motion, element response and six-component equilibrium")
    resultant, equilibrium = _balance(applied_vectors(data), supports)
    result = RigidFrameResult(
        kind="EXPERIMENTAL_RIGID_DIAPHRAGM_FRAME",
        analysis_revision="regular-elastic-rigid-diaphragm-arithmetic-v1",
        building_design_available=False,
        verified_code_compliance=False,
        seismic_code_analysis_available=False,
        engine_version=__version__,
        solver_version=str(ops.version()),
        solver_package_version=version("openseespy"),
        inputs=data,
        beam=beam,
        column=column,
        floor_forces=loads,
        floor_motions=tuple(motions),
        nodes=nodes,
        supports=supports,
        members=tuple(members),
        member_stations=calculate_member_stations(grid, tuple(members)),
        storey_translations=translations(data, nodes),
        applied_resultant=resultant,
        equilibrium=equilibrium,
    )
    return RigidFrameRun(result=result, result_hash=content_hash(result))
