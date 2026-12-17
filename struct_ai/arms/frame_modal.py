"""Bounded rigid-floor eigenmodes, with explicit mass and independent residual checks.

The solver is a mechanics experiment, not response-spectrum or seismic-code analysis.
The 3D frame is fixed-base, elastic and regular. Units: kN, m, s and radians.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from importlib.metadata import version
from typing import Any

from struct_ai import __version__
from struct_ai.arms.domain_lock import DOMAIN_LOCK
from struct_ai.arms.frame_modal_models import (
    FrameMode,
    ModalFloorShape,
    ModalFrameInput,
    ModalFrameResult,
    ModalFrameRun,
    ModalNodeShape,
    finite_close,
)
from struct_ai.arms.frame_models import Float6, GridFrameInput, SectionProperties
from struct_ai.arms.frame_rigid import _AXES
from struct_ai.arms.grid_frame import _add_element, _node_tag, _sections, _six
from struct_ai.exceptions import SolverFailure
from struct_ai.serialization import content_hash

# These are numerical verification tolerances, never code or design limits.
_RESIDUAL_ABS = 2e-6
_RESIDUAL_REL = 3e-7
_MASS_ORTHOGONALITY_TOL = 2e-6
_REPEATED_EIGEN_REL = 1e-8


def _sum(values: Iterable[float]) -> float:
    """Finite arithmetic is mandatory even for rehashed hostile evidence."""
    terms = tuple(values)
    if not all(math.isfinite(term) for term in terms):
        raise ValueError("A modal verification term is not finite")
    try:
        result = math.fsum(terms)
    except OverflowError as error:
        raise ValueError("A modal verification sum is not finite") from error
    if not math.isfinite(result):
        raise ValueError("A modal verification sum is not finite")
    return result


def _geometry(grid: GridFrameInput) -> tuple[tuple[int, int, tuple[float, float, float]], ...]:
    return tuple(
        (
            _node_tag(grid, level, row, col),
            level,
            (col * grid.bay_x_m, row * grid.bay_y_m, level * grid.storey_height_m),
        )
        for level in range(grid.storeys + 1)
        for row in range(grid.y_bays + 1)
        for col in range(grid.x_bays + 1)
    )


def _members(grid: GridFrameInput) -> tuple[tuple[int, str, int, int, int, float], ...]:
    """Tag, kind, level, end nodes and length, independently reconstructed for checks."""
    entries: list[tuple[int, str, int, int, int, float]] = []
    for level in range(1, grid.storeys + 1):
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays + 1):
                entries.append(
                    (
                        len(entries) + 1,
                        "column",
                        level,
                        _node_tag(grid, level - 1, row, col),
                        _node_tag(grid, level, row, col),
                        grid.storey_height_m,
                    )
                )
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays):
                entries.append(
                    (
                        len(entries) + 1,
                        "x_beam",
                        level,
                        _node_tag(grid, level, row, col),
                        _node_tag(grid, level, row, col + 1),
                        grid.bay_x_m,
                    )
                )
        for row in range(grid.y_bays):
            for col in range(grid.x_bays + 1):
                entries.append(
                    (
                        len(entries) + 1,
                        "y_beam",
                        level,
                        _node_tag(grid, level, row, col),
                        _node_tag(grid, level, row + 1, col),
                        grid.bay_y_m,
                    )
                )
    return tuple(entries)


def _scaled_section(section: SectionProperties, factor: float) -> SectionProperties:
    return SectionProperties.model_validate(
        section.model_dump() | {"iy_m4": section.iy_m4 * factor, "iz_m4": section.iz_m4 * factor}
    )


def _sections_by_level(data: ModalFrameInput) -> tuple[tuple[SectionProperties, ...], ...]:
    beam, column = _sections(data.grid)
    return tuple(
        (
            _scaled_section(beam, floor.beam_inertia_factor),
            _scaled_section(column, floor.column_inertia_factor),
        )
        for floor in data.modal_floors
    )


def _mass_dot(
    data: ModalFrameInput, first: tuple[Float6, ...], second: tuple[Float6, ...]
) -> float:
    if len(first) != len(data.modal_floors) or len(second) != len(data.modal_floors):
        raise ValueError("A mode needs one mass-centre shape per floor")
    return _sum(
        term
        for floor, a, b in zip(data.modal_floors, first, second, strict=True)
        for term in (
            floor.mass_kn_s2_per_m * a[0] * b[0],
            floor.mass_kn_s2_per_m * a[1] * b[1],
            floor.polar_mass_kn_m_s2 * a[5] * b[5],
        )
    )


def _scale_shapes(shapes: tuple[Float6, ...], scale: float) -> tuple[Float6, ...]:
    if not math.isfinite(scale):
        raise ValueError("A modal normalisation factor is not finite")
    return tuple(tuple(value * scale for value in shape) for shape in shapes)  # type: ignore[return-value]


def _subtract_shapes(
    first: tuple[Float6, ...], second: tuple[Float6, ...], factor: float
) -> tuple[Float6, ...]:
    return tuple(
        tuple(a - factor * b for a, b in zip(left, right, strict=True))
        for left, right in zip(first, second, strict=True)
    )  # type: ignore[return-value]


def _normalise_modes(
    data: ModalFrameInput,
    raw: list[tuple[float, tuple[Float6, ...], tuple[Float6, ...]]],
) -> list[tuple[float, tuple[Float6, ...], tuple[Float6, ...]]]:
    """Orthonormalise repeated eigenspaces; arbitrary individual orientation remains.

    LAPACK's generalised solver can return nonorthogonal vectors for a repeated
    eigenvalue. Only vectors in a numerically repeated group are mixed; the later
    independent eigen-residual check rejects a mixture that is not a valid mode.
    """
    normalised: list[tuple[float, tuple[Float6, ...], tuple[Float6, ...]]] = []
    for eigenvalue, floors, nodes in raw:
        if not math.isfinite(eigenvalue) or not 0 < eigenvalue <= 1e14:
            raise ValueError("A finite positive eigenvalue within software bounds is required")
        for previous_value, previous_floors, previous_nodes in normalised:
            if abs(eigenvalue - previous_value) <= _REPEATED_EIGEN_REL * max(
                eigenvalue, previous_value
            ):
                dot = _mass_dot(data, floors, previous_floors)
                floors = _subtract_shapes(floors, previous_floors, dot)
                nodes = _subtract_shapes(nodes, previous_nodes, dot)
        norm2 = _mass_dot(data, floors, floors)
        if norm2 <= 1e-20:
            raise ValueError("Modal mass is zero or the repeated eigenvectors are dependent")
        scale = 1 / math.sqrt(norm2)
        floors, nodes = _scale_shapes(floors, scale), _scale_shapes(nodes, scale)
        weighted = [
            value
            for mass, shape in zip(data.modal_floors, floors, strict=True)
            for value in (
                math.sqrt(mass.mass_kn_s2_per_m) * shape[0],
                math.sqrt(mass.mass_kn_s2_per_m) * shape[1],
                math.sqrt(mass.polar_mass_kn_m_s2) * shape[5],
            )
        ]
        if not all(math.isfinite(value) for value in weighted):
            raise ValueError("Modal shape is not finite")
        if max(weighted, key=abs) < 0:
            floors, nodes = _scale_shapes(floors, -1), _scale_shapes(nodes, -1)
        normalised.append((eigenvalue, floors, nodes))
    return normalised


def _mode(
    data: ModalFrameInput,
    number: int,
    eigenvalue: float,
    floors: tuple[Float6, ...],
    nodes: tuple[Float6, ...],
) -> FrameMode:
    geometry = _geometry(data.grid)
    if len(nodes) != len(geometry):
        raise ValueError("A node shape is required for every grid node")
    total = _sum(f.mass_kn_s2_per_m for f in data.modal_floors)
    gx = _sum(
        f.mass_kn_s2_per_m * shape[0] for f, shape in zip(data.modal_floors, floors, strict=True)
    )
    gy = _sum(
        f.mass_kn_s2_per_m * shape[1] for f, shape in zip(data.modal_floors, floors, strict=True)
    )
    frequency = math.sqrt(eigenvalue) / (2 * math.pi)
    return FrameMode(
        number=number,
        eigenvalue_per_s2=eigenvalue,
        frequency_hz=frequency,
        period_s=1 / frequency,
        floor_shapes=tuple(
            ModalFloorShape(storey=level, ux=shape[0], uy=shape[1], rz=shape[5])
            for level, shape in enumerate(floors, start=1)
        ),
        node_shapes=tuple(
            ModalNodeShape(tag=tag, storey=level, position_m=position, shape=shape)
            for (tag, level, position), shape in zip(geometry, nodes, strict=True)
        ),
        participation_x=gx,
        participation_y=gy,
        effective_mass_x_kn_s2_per_m=gx * gx,
        effective_mass_y_kn_s2_per_m=gy * gy,
        effective_mass_ratio_x=gx * gx / total,
        effective_mass_ratio_y=gy * gy / total,
    )


def _local_actions(
    kind: str, length: float, section: SectionProperties, a: Float6, b: Float6
) -> tuple[float, ...]:
    """Rebuild K_e phi from explicit element geometry and shapes, without solver forces."""
    axes = _AXES[kind]
    local: list[float] = []
    for shape in (a, b):
        for block in (0, 3):
            local.extend(_sum(axis[k] * shape[block + k] for k in range(3)) for axis in axes)
    result = [0.0] * 12

    def pair(i: int, j: int, stiffness: float) -> None:
        force = stiffness * (local[i] - local[j])
        result[i] += force
        result[j] -= force

    def bending(ids: tuple[int, int, int, int], inertia: float, sign: int) -> None:
        e = section.elastic_modulus_kn_m2
        c1 = 12 * e * inertia / length**3
        c2 = sign * 6 * e * inertia / length**2
        c3, c4 = 4 * e * inertia / length, 2 * e * inertia / length
        matrix = ((c1, c2, -c1, c2), (c2, c3, -c2, c4), (-c1, -c2, c1, -c2), (c2, c4, -c2, c3))
        for row, index in enumerate(ids):
            result[index] += _sum(matrix[row][col] * local[j] for col, j in enumerate(ids))

    pair(0, 6, section.elastic_modulus_kn_m2 * section.area_m2 / length)
    pair(3, 9, section.shear_modulus_kn_m2 * section.torsion_j_m4 / length)
    bending((1, 5, 7, 11), section.iz_m4, 1)
    bending((2, 4, 8, 10), section.iy_m4, -1)
    if not all(math.isfinite(value) for value in result):
        raise ValueError("Modal element actions are not finite")
    return tuple(result)


def _check_equilibrium(mode: FrameMode, data: ModalFrameInput) -> None:
    """Check K phi = lambda M phi at free and floor-generalised DOFs."""
    nodes = {node.tag: node for node in mode.node_shapes}
    sums: dict[int, list[list[float]]] = {tag: [[] for _ in range(6)] for tag in nodes}
    sections = _sections_by_level(data)
    for _tag, kind, level, i, j, length in _members(data.grid):
        section = sections[level - 1][1 if kind == "column" else 0]
        local = _local_actions(kind, length, section, nodes[i].shape, nodes[j].shape)
        axes = _AXES[kind]
        for end, node in enumerate((i, j)):
            for block in (0, 3):
                for axis in range(3):
                    sums[node][block + axis].append(
                        _sum(axes[k][axis] * local[end * 6 + block + k] for k in range(3))
                    )

    def check(terms: list[float], expected: float, name: str) -> None:
        residual = _sum((*terms, -expected))
        magnitude = _sum(abs(v) for v in (*terms, expected))
        tolerance = _RESIDUAL_ABS + _RESIDUAL_REL * magnitude
        if not math.isfinite(tolerance) or abs(residual) > tolerance:
            raise ValueError(f"Modal {name} fails eigen-equilibrium")

    for floor, shape in zip(data.modal_floors, mode.floor_shapes, strict=True):
        floor_nodes = [node for node in mode.node_shapes if node.storey == shape.storey]
        for node in floor_nodes:
            for dof in (2, 3, 4):
                check(sums[node.tag][dof], 0.0, f"node {node.tag} DOF {dof}")
        fx = [v for node in floor_nodes for v in sums[node.tag][0]]
        fy = [v for node in floor_nodes for v in sums[node.tag][1]]
        mz = [
            term
            for node in floor_nodes
            for term in (
                *sums[node.tag][5],
                *((node.position_m[0] - floor.centre_x_m) * v for v in sums[node.tag][1]),
                *((floor.centre_y_m - node.position_m[1]) * v for v in sums[node.tag][0]),
            )
        ]
        eigenvalue = mode.eigenvalue_per_s2
        check(fx, eigenvalue * floor.mass_kn_s2_per_m * shape.ux, f"floor {shape.storey} X")
        check(fy, eigenvalue * floor.mass_kn_s2_per_m * shape.uy, f"floor {shape.storey} Y")
        check(mz, eigenvalue * floor.polar_mass_kn_m_s2 * shape.rz, f"floor {shape.storey} Rz")


def verify_result(result: ModalFrameResult) -> None:
    """Reconstruct topology, constraints, eigen-equilibrium and mass participation."""
    data, grid = result.inputs, result.inputs.grid
    geometry = _geometry(grid)
    if len(result.modes) != 3 * grid.storeys:
        raise ValueError("All three in-plane modes per floor are required")
    total = _sum(f.mass_kn_s2_per_m for f in data.modal_floors)
    if not finite_close(result.total_mass_kn_s2_per_m, total):
        raise ValueError("Total mass does not match the explicit floor masses")
    previous = 0.0
    saved_shapes: list[tuple[Float6, ...]] = []
    for index, mode in enumerate(result.modes, start=1):
        if mode.number != index or mode.eigenvalue_per_s2 < previous:
            raise ValueError("Modal numbers and eigenvalues must be in ascending order")
        previous = mode.eigenvalue_per_s2
        frequency = math.sqrt(mode.eigenvalue_per_s2) / (2 * math.pi)
        if not finite_close(mode.frequency_hz, frequency) or not finite_close(
            mode.period_s, 1 / frequency
        ):
            raise ValueError("Modal period or frequency does not match the eigenvalue")
        if tuple((n.tag, n.storey, n.position_m) for n in mode.node_shapes) != geometry:
            raise ValueError("Modal node identities or geometry do not match the grid")
        if tuple(f.storey for f in mode.floor_shapes) != tuple(range(1, grid.storeys + 1)):
            raise ValueError("One ordered mode shape is required for every floor")
        shapes: tuple[Float6, ...] = tuple(
            (shape.ux, shape.uy, 0.0, 0.0, 0.0, shape.rz) for shape in mode.floor_shapes
        )
        if abs(_mass_dot(data, shapes, shapes) - 1) > _MASS_ORTHOGONALITY_TOL:
            raise ValueError("Mode is not mass normalised")
        for earlier in saved_shapes:
            if abs(_mass_dot(data, shapes, earlier)) > _MASS_ORTHOGONALITY_TOL:
                raise ValueError("Modes are not mass orthogonal")
        saved_shapes.append(shapes)
        for node in mode.node_shapes:
            if not node.storey:
                if any(value != 0 for value in node.shape):
                    raise ValueError("Fixed supports must have zero modal shape")
                continue
            floor = data.modal_floors[node.storey - 1]
            master = mode.floor_shapes[node.storey - 1]
            x, y, _ = node.position_m
            expected = (
                master.ux - (y - floor.centre_y_m) * master.rz,
                master.uy + (x - floor.centre_x_m) * master.rz,
                master.rz,
            )
            if not all(
                finite_close(actual, target, rel=1e-8, absolute=1e-10)
                for actual, target in zip(
                    (node.shape[0], node.shape[1], node.shape[5]), expected, strict=True
                )
            ):
                raise ValueError(f"Node {node.tag} violates the rigid-floor modal constraint")
        gx = _sum(
            f.mass_kn_s2_per_m * s.ux
            for f, s in zip(data.modal_floors, mode.floor_shapes, strict=True)
        )
        gy = _sum(
            f.mass_kn_s2_per_m * s.uy
            for f, s in zip(data.modal_floors, mode.floor_shapes, strict=True)
        )
        expected = (gx, gy, gx * gx, gy * gy, gx * gx / total, gy * gy / total)
        actual = (
            mode.participation_x,
            mode.participation_y,
            mode.effective_mass_x_kn_s2_per_m,
            mode.effective_mass_y_kn_s2_per_m,
            mode.effective_mass_ratio_x,
            mode.effective_mass_ratio_y,
        )
        if not all(
            finite_close(a, b, rel=1e-8, absolute=1e-10)
            for a, b in zip(actual, expected, strict=True)
        ):
            raise ValueError("Modal participation does not match its mass-normalised shape")
        _check_equilibrium(mode, data)
    sum_x = _sum(mode.effective_mass_ratio_x for mode in result.modes)
    sum_y = _sum(mode.effective_mass_ratio_y for mode in result.modes)
    if (
        not finite_close(result.cumulative_effective_mass_ratio_x, sum_x)
        or not finite_close(result.cumulative_effective_mass_ratio_y, sum_y)
        or abs(sum_x - 1) > _MASS_ORTHOGONALITY_TOL
        or abs(sum_y - 1) > _MASS_ORTHOGONALITY_TOL
    ):
        raise ValueError("Complete in-plane modes do not conserve the X/Y effective mass")


def solve_modal_frame(data: ModalFrameInput, progress: Callable[[str], None]) -> ModalFrameRun:
    """Use a private OpenSees domain and publish only independently checked modes."""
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
                f"Modal mechanics failed; no result published: {error}",
                clause="RIGID-FLOOR MODAL EXPERIMENT (software constraint)",
                value=type(error).__name__,
                limit="complete, positive, finite, orthonormal and eigen-balanced modes",
            ) from error
        finally:
            ops.wipe()
    finally:
        DOMAIN_LOCK.release()


def _solve(ops: Any, data: ModalFrameInput, progress: Callable[[str], None]) -> ModalFrameRun:
    grid = data.grid
    progress("Building a separate rigid-floor frame with explicit mass centres")
    ops.wipe()
    ops.model("basic", "-ndm", 3, "-ndf", 6)
    ops.geomTransf("Linear", 1, 1.0, 0.0, 0.0)
    ops.geomTransf("Linear", 2, 0.0, 0.0, 1.0)
    geometry = _geometry(grid)
    for tag, level, position in geometry:
        ops.node(tag, *position)
        if not level:
            ops.fix(tag, 1, 1, 1, 1, 1, 1)
    for level, floor in enumerate(data.modal_floors, start=1):
        master = 1000 + level
        ops.node(master, floor.centre_x_m, floor.centre_y_m, level * grid.storey_height_m)
        ops.fix(master, 0, 0, 1, 1, 1, 0)
        slaves = [
            _node_tag(grid, level, row, col)
            for row in range(grid.y_bays + 1)
            for col in range(grid.x_bays + 1)
        ]
        ops.rigidDiaphragm(3, master, *slaves)
        ops.mass(
            master,
            floor.mass_kn_s2_per_m,
            floor.mass_kn_s2_per_m,
            0.0,
            0.0,
            0.0,
            floor.polar_mass_kn_m_s2,
        )
    sections = _sections_by_level(data)
    for tag, kind, level, i, j, _length in _members(grid):
        section = sections[level - 1][1 if kind == "column" else 0]
        _add_element(ops, tag, i, j, section, 1 if kind == "column" else 2)
    ops.constraints("Transformation")
    ops.numberer("Plain")
    ops.system("BandGeneral")
    ops.algorithm("Linear")
    ops.integrator("LoadControl", 1.0)
    ops.analysis("Static")
    progress("Solving all finite in-plane modes of the supplied mass model")
    eigenvalues = tuple(float(value) for value in ops.eigen("-fullGenLapack", 3 * grid.storeys))
    if len(eigenvalues) != 3 * grid.storeys:
        raise ValueError("OpenSees did not return every requested in-plane mode")
    raw = []
    for number, eigenvalue in enumerate(eigenvalues, start=1):
        floors = tuple(
            _six(ops.nodeEigenvector(1000 + level, number), "floor modal shape")
            for level in range(1, grid.storeys + 1)
        )
        nodes = tuple(
            _six(ops.nodeEigenvector(tag, number), "node modal shape")
            for tag, _level, _position in geometry
        )
        raw.append((eigenvalue, floors, nodes))
    progress("Checking eigen-equilibrium, mass orthogonality and participation")
    normalised = _normalise_modes(data, raw)
    modes = tuple(
        _mode(data, number, eigenvalue, floors, nodes)
        for number, (eigenvalue, floors, nodes) in enumerate(normalised, start=1)
    )
    result = ModalFrameResult(
        kind="EXPERIMENTAL_RIGID_FLOOR_MODES",
        analysis_revision="regular-elastic-rigid-floor-modal-v1",
        building_design_available=False,
        verified_code_compliance=False,
        seismic_code_analysis_available=False,
        response_spectrum_available=False,
        engine_version=__version__,
        solver_version=str(ops.version()),
        solver_package_version=version("openseespy"),
        inputs=data,
        modes=modes,
        total_mass_kn_s2_per_m=_sum(f.mass_kn_s2_per_m for f in data.modal_floors),
        cumulative_effective_mass_ratio_x=_sum(mode.effective_mass_ratio_x for mode in modes),
        cumulative_effective_mass_ratio_y=_sum(mode.effective_mass_ratio_y for mode in modes),
    )
    return ModalFrameRun(result=result, result_hash=content_hash(result))
