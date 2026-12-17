"""Prescribed lateral-force response of a regular elastic frame. Units: kN, m.

The total force, storey weights, direction and exponent are user supplied. This is not
an IS 1893 procedure, mass model, spectrum analysis, or building-design verification.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from struct_ai.arms.frame_lateral_models import (
    PrescribedJointForce,
    PrescribedLateralInput,
    PrescribedLateralResult,
    PrescribedLateralRun,
    PrescribedStoreyForce,
    StoreyTranslation,
)
from struct_ai.arms.frame_models import GridFrameRun, GridFrameStoreyResult
from struct_ai.exceptions import SolverFailure
from struct_ai.serialization import content_hash

# Frozen numerical tolerances for this result revision, not structural-design limits.
_EQUILIBRIUM_ABSOLUTE_TOLERANCE = 1e-7
_EQUILIBRIUM_RELATIVE_TOLERANCE = 1e-7


def distribute_lateral_force(inputs: PrescribedLateralInput) -> tuple[PrescribedStoreyForce, ...]:
    """Apply the explicitly selected weighted-height pattern; no code factors are inferred."""
    grid = inputs.grid
    levels = [grid.storey_height_m * level for level in range(1, grid.storeys + 1)]
    if len(inputs.storey_weights_kn) != len(levels):
        raise ValueError("One storey weight per level is required")
    terms = [
        weight * height**inputs.height_exponent
        for weight, height in zip(inputs.storey_weights_kn, levels, strict=True)
    ]
    total = math.fsum(terms)
    if not math.isfinite(total) or total <= 0:
        raise ValueError("The weighted height sum must be finite and positive")
    coordinates = [
        (row, col, col * grid.bay_x_m, row * grid.bay_y_m)
        for row in range(grid.y_bays + 1)
        for col in range(grid.x_bays + 1)
    ]
    center = (
        grid.y_bays * grid.bay_y_m / 2
        if inputs.direction == "X"
        else grid.x_bays * grid.bay_x_m / 2
    )
    offsets = [(y if inputs.direction == "X" else x) - center for _, _, x, y in coordinates]
    denominator = math.fsum(offset * offset for offset in offsets)
    if denominator <= 0 or not math.isfinite(denominator):
        raise ValueError("The perpendicular joint coordinate distribution is degenerate")
    floors = []
    for index, (height, weight, term) in enumerate(
        zip(levels, inputs.storey_weights_kn, terms, strict=True), start=1
    ):
        fraction = term / total
        force = inputs.signed_total_force_kn * fraction
        joints = []
        for (row, col, x, y), offset in zip(coordinates, offsets, strict=True):
            # Chosen linear distribution, not the unique response of a rigid diaphragm.
            each = force / len(coordinates) + force * inputs.eccentricity_m * offset / denominator
            vector = (each, 0.0, 0.0) if inputs.direction == "X" else (0.0, each, 0.0)
            joints.append(
                PrescribedJointForce(
                    node=_node_tag(inputs, index, row, col),
                    position_xy_m=(x, y),
                    force_kn=vector,
                )
            )
        moment = force * inputs.eccentricity_m * (-1 if inputs.direction == "X" else 1)
        actual_force = math.fsum(
            joint.force_kn[0 if inputs.direction == "X" else 1] for joint in joints
        )
        actual_moment = math.fsum(
            offset
            * joint.force_kn[0 if inputs.direction == "X" else 1]
            * (-1 if inputs.direction == "X" else 1)
            for joint, offset in zip(joints, offsets, strict=True)
        )
        if not math.isclose(actual_force, force, rel_tol=1e-12, abs_tol=1e-9) or not math.isclose(
            actual_moment, moment, rel_tol=1e-12, abs_tol=1e-9
        ):
            raise ValueError("Chosen nodal forces do not recover the prescribed force and moment")
        floors.append(
            PrescribedStoreyForce(
                storey=index,
                height_m=height,
                weight_kn=weight,
                fraction=fraction,
                lateral_force_kn=force,
                moment_about_grid_center_kn_m=moment,
                joints=tuple(joints),
            )
        )
    if not math.isclose(
        math.fsum(floor.lateral_force_kn for floor in floors),
        inputs.signed_total_force_kn,
        rel_tol=1e-12,
        abs_tol=1e-10,
    ):
        raise ValueError("Storey forces do not sum to the prescribed total force")
    return tuple(floors)


def _node_tag(inputs: PrescribedLateralInput, level: int, row: int, col: int) -> int:
    grid = inputs.grid
    return 1 + (level * (grid.y_bays + 1) + row) * (grid.x_bays + 1) + col


def calculate_storey_translations(
    inputs: PrescribedLateralInput, case: GridFrameRun
) -> tuple[StoreyTranslation, ...]:
    """Unamplified relative nodal translations and height ratios, not a code drift check."""
    grid = inputs.grid
    nodes = {node.tag: node for node in case.result.nodes}
    drifts = []
    for level in range(1, grid.storeys + 1):
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays + 1):
                lower = nodes[_node_tag(inputs, level - 1, row, col)]
                upper = nodes[_node_tag(inputs, level, row, col)]
                dx = upper.displacement[0] - lower.displacement[0]
                dy = upper.displacement[1] - lower.displacement[1]
                drifts.append(
                    StoreyTranslation(
                        storey=level,
                        lower_node=lower.tag,
                        upper_node=upper.tag,
                        position_xy_m=(col * grid.bay_x_m, row * grid.bay_y_m),
                        dx_m=dx,
                        dy_m=dy,
                        dx_over_height=dx / grid.storey_height_m,
                        dy_over_height=dy / grid.storey_height_m,
                    )
                )
    return tuple(drifts)


def _moment(position: tuple[float, float, float], force: tuple[float, float, float]):
    x, y, z = position
    fx, fy, fz = force
    return y * fz - z * fy, z * fx - x * fz, x * fy - y * fx


def _expected_applied_vectors(inputs: PrescribedLateralInput) -> tuple[tuple[float, ...], ...]:
    """Reconstruct individual explicit joint and full-beam actions about the origin."""
    grid = inputs.grid
    floors = distribute_lateral_force(inputs)
    vectors = []
    base = (grid.joint_fx_kn, grid.joint_fy_kn, grid.joint_fz_kn)
    for floor in floors:
        z = floor.height_m
        for joint in floor.joints:
            force = tuple(math.fsum((a, b)) for a, b in zip(base, joint.force_kn, strict=True))
            position = (*joint.position_xy_m, z)
            vectors.append((*force, *_moment(position, force)))
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays):
                position = ((col + 0.5) * grid.bay_x_m, row * grid.bay_y_m, z)
                force_x_beam = (0.0, 0.0, -grid.x_beam_down_kn_m * grid.bay_x_m)
                vectors.append((*force_x_beam, *_moment(position, force_x_beam)))
        for row in range(grid.y_bays):
            for col in range(grid.x_bays + 1):
                position = (col * grid.bay_x_m, (row + 0.5) * grid.bay_y_m, z)
                force_y_beam = (0.0, 0.0, -grid.y_beam_down_kn_m * grid.bay_y_m)
                vectors.append((*force_y_beam, *_moment(position, force_y_beam)))
    return tuple(vectors)


def verify_lateral_case(inputs: PrescribedLateralInput, case: GridFrameRun) -> None:
    """Recheck load identity, topology, applied resultant and support equilibrium."""
    r, grid = case.result, inputs.grid
    if not isinstance(r, GridFrameStoreyResult) or r.inputs != inputs.storey_input():
        raise ValueError("Solved case does not contain the specified per-storey additions")
    expected_nodes = []
    for level in range(grid.storeys + 1):
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays + 1):
                expected_nodes.append(
                    (
                        _node_tag(inputs, level, row, col),
                        level,
                        (col * grid.bay_x_m, row * grid.bay_y_m, level * grid.storey_height_m),
                    )
                )
    if tuple((node.tag, node.storey, node.position_m) for node in r.nodes) != tuple(expected_nodes):
        raise ValueError("Prescribed lateral frame node topology differs")
    expected_supports = tuple((tag, point) for tag, level, point in expected_nodes if level == 0)
    if tuple((support.node, support.position_m) for support in r.supports) != expected_supports:
        raise ValueError("Prescribed lateral frame supports differ")
    if any(any(value != 0 for value in node.displacement) for node in r.nodes if node.storey == 0):
        raise ValueError("Fixed support nodes must have zero displacement and rotation")
    expected_members = []
    for level in range(1, grid.storeys + 1):
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays + 1):
                expected_members.append(
                    (
                        "column",
                        _node_tag(inputs, level - 1, row, col),
                        _node_tag(inputs, level, row, col),
                        grid.storey_height_m,
                    )
                )
        for row in range(grid.y_bays + 1):
            for col in range(grid.x_bays):
                expected_members.append(
                    (
                        "x_beam",
                        _node_tag(inputs, level, row, col),
                        _node_tag(inputs, level, row, col + 1),
                        grid.bay_x_m,
                    )
                )
        for row in range(grid.y_bays):
            for col in range(grid.x_bays + 1):
                expected_members.append(
                    (
                        "y_beam",
                        _node_tag(inputs, level, row, col),
                        _node_tag(inputs, level, row + 1, col),
                        grid.bay_y_m,
                    )
                )
    actual_members = tuple(
        (member.kind, member.node_i, member.node_j, member.length_m) for member in r.members
    )
    if actual_members != tuple(expected_members) or tuple(m.tag for m in r.members) != tuple(
        range(1, len(expected_members) + 1)
    ):
        raise ValueError("Prescribed lateral frame member topology differs")
    applied_vectors = _expected_applied_vectors(inputs)
    expected = tuple(math.fsum(vector[i] for vector in applied_vectors) for i in range(6))
    for actual, expected_component in zip(r.applied_resultant, expected, strict=True):
        if not math.isclose(actual, expected_component, rel_tol=1e-9, abs_tol=2e-7):
            raise ValueError("Applied resultant does not match the prescribed loads")
    support_vectors = []
    for support in r.supports:
        force = support.reaction[:3]
        moment = _moment(support.position_m, force)
        support_vectors.append(
            (*force, *(math.fsum((moment[i], support.reaction[i + 3])) for i in range(3)))
        )
    for index, check in enumerate(r.equilibrium):
        # Recreate the tolerance from individual applied actions, not the stored tolerance or
        # the potentially cancelling applied resultant. Both reported numbers must agree.
        terms = [vector[index] for vector in (*applied_vectors, *support_vectors)]
        magnitude_sum = math.fsum(abs(item) for item in terms)
        residual = math.fsum(terms)
        tolerance = max(
            _EQUILIBRIUM_ABSOLUTE_TOLERANCE,
            _EQUILIBRIUM_RELATIVE_TOLERANCE * magnitude_sum,
        )
        rounding = 1e-10 + 1e-12 * magnitude_sum
        if (
            check.units != ("kN" if index < 3 else "kN·m")
            or not math.isclose(check.tolerance, tolerance, rel_tol=1e-9, abs_tol=1e-12)
            or abs(residual) > tolerance + rounding
            or abs(residual - check.residual) > rounding
        ):
            raise ValueError("Global support equilibrium does not match the prescribed loads")


def solve_prescribed_lateral(
    inputs: PrescribedLateralInput, progress: Callable[[str], None]
) -> PrescribedLateralRun:
    """Solve one fully prescribed pattern; errors never publish a partial response."""
    from struct_ai.arms.grid_frame import solve_grid_frame

    progress("Distributing the user-supplied lateral force by the selected height pattern")
    forces = distribute_lateral_force(inputs)
    case = solve_grid_frame(inputs.storey_input(), progress)
    progress("Checking applied loads, equilibrium and unamplified relative translations")
    try:
        verify_lateral_case(inputs, case)
        translations = calculate_storey_translations(inputs, case)
        result = PrescribedLateralResult(
            kind="EXPERIMENTAL_PRESCRIBED_LATERAL_FRAME",
            analysis_revision="regular-elastic-grid-prescribed-lateral-v1",
            building_design_available=False,
            verified_code_compliance=False,
            seismic_code_analysis_available=False,
            inputs=inputs,
            storey_forces=forces,
            case=case,
            storey_translations=translations,
        )
    except (ValueError, KeyError) as error:
        raise SolverFailure(
            f"Prescribed lateral verification failed; no result published: {error}",
            clause="PRESCRIBED LATERAL FRAME (software check, not seismic-code analysis)",
            value=str(error),
            limit="matching load, topology, equilibrium and storey translations",
        ) from error
    return PrescribedLateralRun(result=result, result_hash=content_hash(result))
