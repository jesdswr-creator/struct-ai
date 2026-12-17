"""Concurrent linear superposition of separately solved experimental frame cases.

Only the mathematical mechanics of the current fixed-base, gross-section grid is
covered. Supplied cases and factors do not establish code loading or member design.
Units: kN, m, radians.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from struct_ai.arms.frame_lateral_models import PrescribedLateralRun
from struct_ai.arms.frame_models import (
    BalanceComponent,
    FrameMember,
    GridFrameResultV2,
    GridFrameRun,
)
from struct_ai.arms.frame_multicase_models import (
    CombinedFrameResponse,
    CombinedMember,
    CombinedNode,
    CombinedSupport,
    FrameSource,
    MultiFrameInput,
    MultiFrameResult,
    MultiFrameRun,
    NamedFrameSource,
)
from struct_ai.arms.frame_stations import _cut_actions
from struct_ai.arms.frame_surface import _verify_topology
from struct_ai.arms.frame_surface_models import SurfaceFrameRun
from struct_ai.exceptions import SolverFailure
from struct_ai.serialization import content_hash

_GRID_FIELDS = (
    "x_bays",
    "y_bays",
    "storeys",
    "bay_x_m",
    "bay_y_m",
    "storey_height_m",
    "beam_width_mm",
    "beam_depth_mm",
    "column_x_mm",
    "column_y_mm",
    "elastic_modulus_mpa",
    "poisson_ratio",
)
_COMPONENTS = ("Fx", "Fy", "Fz", "Mx", "My", "Mz")
_REL = 1e-7
_ACTION_ABS = 2e-7
_DISPLACEMENT_ABS = 1e-11


def source_frame(source: FrameSource) -> GridFrameRun:
    """Only complete single-case sources are valid; pairs/combinations are not cases."""
    if isinstance(source, PrescribedLateralRun | SurfaceFrameRun):
        return source.result.case
    if (
        isinstance(source, GridFrameRun)
        and source.result.analysis_revision == "regular-elastic-grid-v2"
    ):
        return source
    raise ValueError("Use a complete single frame, prescribed-lateral, or surface-frame result")


def _close_vector(name: str, a: Sequence[float], b: Sequence[float], absolute: float) -> None:
    if len(a) != len(b):
        raise ValueError(f"{name}: vector lengths differ")
    for index, (first, second) in enumerate(zip(a, b, strict=True)):
        tolerance = absolute + _REL * max(abs(first), abs(second))
        if (
            not all(math.isfinite(v) for v in (first, second, tolerance))
            or abs(first - second) > tolerance
        ):
            raise ValueError(f"{name}[{index}] differs from the independently replayed source")


def _moment(
    position: tuple[float, float, float], force: tuple[float, float, float]
) -> tuple[float, float, float]:
    x, y, z = position
    fx, fy, fz = force
    return y * fz - z * fy, z * fx - x * fz, x * fy - y * fx


def _uniform_vectors(frame: GridFrameRun) -> list[tuple[float, ...]]:
    """Reconstruct the explicit source loads about the global origin."""
    data = frame.result.inputs
    vectors = []
    for level in range(1, data.storeys + 1):
        z = level * data.storey_height_m
        for row in range(data.y_bays + 1):
            for col in range(data.x_bays + 1):
                point = (col * data.bay_x_m, row * data.bay_y_m, z)
                force = (data.joint_fx_kn, data.joint_fy_kn, data.joint_fz_kn)
                vectors.append((*force, *_moment(point, force)))
        for row in range(data.y_bays + 1):
            for col in range(data.x_bays):
                point = ((col + 0.5) * data.bay_x_m, row * data.bay_y_m, z)
                force = (0.0, 0.0, -data.x_beam_down_kn_m * data.bay_x_m)
                vectors.append((*force, *_moment(point, force)))
        for row in range(data.y_bays):
            for col in range(data.x_bays + 1):
                point = (col * data.bay_x_m, (row + 0.5) * data.bay_y_m, z)
                force = (0.0, 0.0, -data.y_beam_down_kn_m * data.bay_y_m)
                vectors.append((*force, *_moment(point, force)))
    return vectors


def _check_uniform_source(frame: GridFrameRun) -> None:
    """Check original single-case load/resultant/support balance, even after a rehash."""
    from struct_ai.arms.grid_frame import _balance

    result = frame.result
    vectors = _uniform_vectors(frame)
    actual, equilibrium = _balance(vectors, result.supports)
    _close_vector("Original applied resultant", result.applied_resultant, actual, 2e-7)
    if tuple(c.component for c in equilibrium) != tuple(c.component for c in result.equilibrium):
        raise ValueError("Source equilibrium components differ")
    for stored, calculated in zip(result.equilibrium, equilibrium, strict=True):
        if (
            stored.units != calculated.units
            or not math.isclose(stored.tolerance, calculated.tolerance, rel_tol=1e-9, abs_tol=1e-12)
            or not math.isclose(stored.residual, calculated.residual, rel_tol=1e-9, abs_tol=1e-9)
        ):
            raise ValueError(
                "Source stored equilibrium does not match its explicit loads and supports"
            )


def validate_compatible_sources(sources: Sequence[NamedFrameSource]) -> None:
    """Reconstruct topology, properties and global balance, then compare model identity."""
    from struct_ai.arms.grid_frame import _sections

    if not sources:
        raise ValueError("At least one source case is required")
    frames = [source_frame(item.source) for item in sources]
    if len({frame.result_hash for frame in frames}) != len(frames):
        raise ValueError("The same single-case snapshot cannot be entered more than once")
    base = frames[0].result
    if not isinstance(base, GridFrameResultV2):
        raise ValueError("Sources need single-case member station data")
    geometry = tuple(getattr(base.inputs, name) for name in _GRID_FIELDS)
    metadata = (
        base.engine_version,
        base.solver_version,
        base.solver_package_version,
        base.code_usage.constants,
    )
    for entry, frame in zip(sources, frames, strict=True):
        result = frame.result
        if not isinstance(result, GridFrameResultV2):
            raise ValueError("Sources need single-case member station data")
        if tuple(getattr(result.inputs, name) for name in _GRID_FIELDS) != geometry:
            raise ValueError(f"Source {entry.name}: frame geometry or material differs")
        if (
            result.engine_version,
            result.solver_version,
            result.solver_package_version,
            result.code_usage.constants,
        ) != metadata:
            raise ValueError(f"Source {entry.name}: engine, solver or code-use basis differs")
        _verify_topology(result.inputs, frame)
        expected_beam, expected_column = _sections(result.inputs)
        for label, actual, expected in (
            ("beam", result.beam, expected_beam),
            ("column", result.column, expected_column),
        ):
            for field in type(expected).model_fields:
                a, b = getattr(actual, field), getattr(expected, field)
                if not math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-14):
                    raise ValueError(f"Source {entry.name}: {label} section properties differ")
        if isinstance(entry.source, GridFrameRun):
            _check_uniform_source(frame)
        # The two complete outer models independently validate their pattern, topology,
        # applied loads and six support balances in their own consistency validators.


def verify_source_replay(stored: GridFrameRun, replayed: GridFrameRun) -> None:
    """Compare every solver response after solving the explicit source inputs again."""
    a, b = stored.result, replayed.result
    if a.inputs != b.inputs:
        raise ValueError("Replayed source inputs differ")
    # GridFrameResult requires zero consumed code values. A catalogue expansion changes
    # the inventory digest, but cannot affect this code-free mechanics solve. Preserve each
    # source's recorded digest while requiring matching engines and empty actual-use sets.
    if (a.engine_version, a.solver_version, a.solver_package_version, a.code_usage.constants) != (
        b.engine_version,
        b.solver_version,
        b.solver_package_version,
        b.code_usage.constants,
    ):
        raise ValueError("Replayed source engine or solver basis differs")
    for left, right in zip(a.nodes, b.nodes, strict=True):
        if (left.tag, left.storey, left.position_m) != (right.tag, right.storey, right.position_m):
            raise ValueError("Replayed source node topology differs")
        _close_vector(f"Node {left.tag}", left.displacement, right.displacement, _DISPLACEMENT_ABS)
    for left, right in zip(a.supports, b.supports, strict=True):
        if (left.node, left.position_m) != (right.node, right.position_m):
            raise ValueError("Replayed source support topology differs")
        _close_vector(f"Support {left.node}", left.reaction, right.reaction, _ACTION_ABS)
    for left, right in zip(a.members, b.members, strict=True):
        if (left.tag, left.kind, left.node_i, left.node_j, left.length_m) != (
            right.tag,
            right.kind,
            right.node_i,
            right.node_j,
            right.length_m,
        ):
            raise ValueError("Replayed source member topology differs")
        _close_vector(
            f"Member {left.tag}", left.local_end_actions, right.local_end_actions, _ACTION_ABS
        )
    _close_vector("Applied resultant", a.applied_resultant, b.applied_resultant, _ACTION_ABS)


def _factored(vectors: Sequence[Sequence[float]], factors: Sequence[float]) -> tuple[float, ...]:
    if not vectors or len(vectors) != len(factors) or len({len(vector) for vector in vectors}) != 1:
        raise ValueError("Factor/vector dimensions differ")
    result = tuple(
        math.fsum(factor * vector[index] for factor, vector in zip(factors, vectors, strict=True))
        for index in range(len(vectors[0]))
    )
    if not all(math.isfinite(value) for value in result):
        raise ValueError("Non-finite factored response")
    return result


def _combined_balance(
    source_results: Sequence[GridFrameResultV2],
    factors: Sequence[float],
    supports: tuple[CombinedSupport, ...],
) -> tuple[BalanceComponent, ...]:
    """Sum independently factored global applied resultants and combined support reactions."""
    vectors = [
        tuple(factor * value for value in result.applied_resultant)
        for factor, result in zip(factors, source_results, strict=True)
    ]
    for combined, original in zip(supports, source_results[0].supports, strict=True):
        if combined.node != original.node:
            raise ValueError("Combined support identity differs")
        fx, fy, fz, mx, my, mz = combined.reaction
        cross = _moment(original.position_m, (fx, fy, fz))
        vectors.append((fx, fy, fz, mx + cross[0], my + cross[1], mz + cross[2]))
    checks = []
    for index, name in enumerate(_COMPONENTS):
        terms = [vector[index] for vector in vectors]
        residual = math.fsum(terms)
        tolerance = max(1e-7, 1e-7 * math.fsum(abs(term) for term in terms))
        if not math.isfinite(residual) or not math.isfinite(tolerance) or abs(residual) > tolerance:
            raise ValueError(f"Combination global {name} equilibrium failed")
        checks.append(
            BalanceComponent(
                component=name,
                residual=residual,
                tolerance=tolerance,
                units="kN" if index < 3 else "kN·m",
            )
        )
    return tuple(checks)


def combine_responses(inputs: MultiFrameInput) -> tuple[CombinedFrameResponse, ...]:
    """Sum each response component for each row; never add individual extrema."""
    frames = [source_frame(source.source) for source in inputs.sources]
    results = [frame.result for frame in frames]
    if not all(isinstance(result, GridFrameResultV2) for result in results):
        raise ValueError("Source station results are required")
    base = results[0]
    combined = []
    for specification in inputs.combinations:
        factors = specification.factors
        nodes = tuple(
            CombinedNode(
                node=node.tag,
                displacement=_factored(
                    [result.nodes[index].displacement for result in results], factors
                ),
            )
            for index, node in enumerate(base.nodes)
        )
        supports = tuple(
            CombinedSupport(
                node=support.node,
                reaction=_factored(
                    [result.supports[index].reaction for result in results], factors
                ),
            )
            for index, support in enumerate(base.supports)
        )
        members = tuple(
            CombinedMember(
                member_tag=member.tag,
                local_end_actions=_factored(
                    [result.members[index].local_end_actions for result in results], factors
                ),
                local_z_load_kn_m=math.fsum(
                    factor * result.member_stations[index].local_z_load_kn_m
                    for factor, result in zip(factors, results, strict=True)
                ),
            )
            for index, member in enumerate(base.members)
        )
        combined.append(
            CombinedFrameResponse(
                name=specification.name,
                applied_resultant=_factored(
                    [result.applied_resultant for result in results], factors
                ),
                nodes=nodes,
                supports=supports,
                members=members,
                equilibrium=_combined_balance(results, factors, supports),
            )
        )
    return tuple(combined)


def solve_multi_frame(inputs: MultiFrameInput, progress: Callable[[str], None]) -> MultiFrameRun:
    """Replay every source in this worker, then publish signed pointwise combinations."""
    from struct_ai.arms.grid_frame import solve_grid_frame

    try:
        for number, entry in enumerate(inputs.sources, 1):
            progress(f"Replaying source {number}/{len(inputs.sources)}: {entry.name}")
            stored = source_frame(entry.source)
            replayed = solve_grid_frame(stored.result.inputs, lambda _message: None)
            verify_source_replay(stored, replayed)
        progress("Combining concurrent nodal, support and member responses")
        result = MultiFrameResult(
            kind="EXPERIMENTAL_MULTICASE_FRAME_COMBINATIONS",
            analysis_revision="regular-elastic-grid-multicase-v1",
            building_design_available=False,
            verified_code_compliance=False,
            seismic_analysis_available=False,
            complete_combinations_available=False,
            member_design_available=False,
            inputs=inputs,
            combinations=combine_responses(inputs),
        )
    except (ValueError, ArithmeticError) as error:
        raise SolverFailure(
            f"Multi-case verification failed; no result published: {error}",
            clause="EXPERIMENTAL MULTICASE SUPERPOSITION (software check, not a code clause)",
            value=str(error),
            limit="compatible intact source cases, clean replay and balanced concurrent responses",
        ) from error
    return MultiFrameRun(result=result, result_hash=content_hash(result))


def member_cut(
    run: MultiFrameRun, combination_name: str, member_tag: int, x_m: float
) -> tuple[float, ...]:
    """Six simultaneous positive-face local cut actions at one exact centreline position."""
    if isinstance(member_tag, bool) or not isinstance(member_tag, int):
        raise ValueError("Member tag must be an integer")
    if isinstance(x_m, bool) or not isinstance(x_m, int | float) or not math.isfinite(x_m):
        raise ValueError("Enter a finite position from the member i-end")
    result = run.result
    base = source_frame(result.inputs.sources[0].source).result
    index = next((i for i, member in enumerate(base.members) if member.tag == member_tag), None)
    if index is None:
        raise ValueError("Member tag is not present in this frame")
    member = base.members[index]
    if not 0 <= x_m <= member.length_m:
        raise ValueError("Cut position must lie within the member centreline length")
    combo_index = next(
        (i for i, case in enumerate(result.combinations) if case.name == combination_name), None
    )
    if combo_index is None:
        raise ValueError("Combination name is not present in this result")
    response = result.combinations[combo_index].members[index]
    combined_member = FrameMember(
        tag=member.tag,
        kind=member.kind,
        node_i=member.node_i,
        node_j=member.node_j,
        length_m=member.length_m,
        local_end_actions=response.local_end_actions,
    )
    actual = _cut_actions(combined_member, float(x_m), response.local_z_load_kn_m)
    factors = result.inputs.combinations[combo_index].factors
    source_cuts = []
    for entry in result.inputs.sources:
        source = source_frame(entry.source).result
        source_cuts.append(
            _cut_actions(
                source.members[index], float(x_m), source.member_stations[index].local_z_load_kn_m
            )
        )
    expected = _factored(source_cuts, factors)
    _close_vector("Concurrent member cut", actual, expected, _ACTION_ABS)
    return actual


def member_extrema(run: MultiFrameRun, member_tag: int) -> tuple[dict[str, object], ...]:
    """Each scalar extreme retains its own combination, location and complete concurrent cut."""
    base = source_frame(run.result.inputs.sources[0].source).result
    index = next((i for i, member in enumerate(base.members) if member.tag == member_tag), None)
    if index is None:
        raise ValueError("Member tag is not present in this frame")
    member = base.members[index]
    candidates: list[tuple[str, float, tuple[float, ...]]] = []
    for response in run.result.combinations:
        action = response.members[index]
        locations = {0.0, member.length_m}
        if action.local_z_load_kn_m != 0:
            root = -action.local_end_actions[2] / action.local_z_load_kn_m
            if math.isfinite(root) and 0 < root < member.length_m:
                locations.add(root)
        for x_m in sorted(locations):
            candidates.append((response.name, x_m, member_cut(run, response.name, member_tag, x_m)))
    extrema = []
    for component_index, component in enumerate(_COMPONENTS):
        low = min(candidates, key=lambda item: item[2][component_index])
        high = max(candidates, key=lambda item: item[2][component_index])
        extrema.append({"component": component, "minimum": low, "maximum": high})
    return tuple(extrema)
