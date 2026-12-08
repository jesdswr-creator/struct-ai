"""Manual linear load combination for the bounded experimental frame. Units: kN, m.

The combined case is solved independently and checked against the two source solutions.
Neither user-supplied factors nor the modelling assumptions establish code compliance.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from struct_ai.arms.frame_combination_models import (
    GridFrameCombinationInput,
    GridFrameCombinationResult,
    GridFrameCombinationRun,
)
from struct_ai.arms.frame_models import GridFrameResultV2, GridFrameRun
from struct_ai.arms.frame_pair_models import GridFramePairRun
from struct_ai.exceptions import SolverFailure
from struct_ai.serialization import content_hash

# Numerical solver checks, NOT code tolerances or design utilisation limits.
_RELATIVE_TOLERANCE = 1e-7
_DISPLACEMENT_ABSOLUTE_TOLERANCE = 1e-11
_ACTION_ABSOLUTE_TOLERANCE = 2e-7


def _vector_check(
    name: str,
    a: Sequence[float],
    b: Sequence[float],
    combined: Sequence[float],
    fa: float,
    fb: float,
    absolute_tolerance: float,
) -> None:
    """Allow roundoff proportional to both weighted terms even when they cancel."""
    if len(a) != len(b) or len(a) != len(combined):
        raise ValueError(f"{name}: response vector lengths differ")
    for index, (first, second, actual) in enumerate(zip(a, b, combined, strict=True)):
        weighted_a, weighted_b = fa * first, fb * second
        expected = math.fsum((weighted_a, weighted_b))
        tolerance = absolute_tolerance + _RELATIVE_TOLERANCE * (abs(weighted_a) + abs(weighted_b))
        if not all(math.isfinite(value) for value in (actual, expected, tolerance)) or (
            abs(actual - expected) > tolerance
        ):
            raise ValueError(f"{name}[{index}] does not match factored case responses")


def verify_combination(
    inputs: GridFrameCombinationInput, pair: GridFramePairRun, combined: GridFrameRun
) -> None:
    """Check topology, metadata and every response against pointwise superposition.

    Member extrema are never added: the combined case's cut/extent validation is performed
    by GridFrameResultV2 using its own load and member end actions.
    """
    a, b, c = pair.result.case_a.result, pair.result.case_b.result, combined.result
    if not all(isinstance(case, GridFrameResultV2) for case in (a, b, c)):
        raise ValueError("All cases must include validated single-case station results")
    if pair.result.inputs != inputs.pair or c.inputs != inputs.combined_input():
        raise ValueError("Case inputs do not match the specified factors and loads")
    metadata = lambda result: (  # noqa: E731
        result.engine_version,
        result.solver_version,
        result.solver_package_version,
        result.code_usage,
        result.beam,
        result.column,
    )
    if metadata(a) != metadata(b) or metadata(a) != metadata(c):
        raise ValueError("Combination cases must use the same solver and section properties")
    if not (len(a.nodes) == len(b.nodes) == len(c.nodes)):
        raise ValueError("Combination node counts differ")
    if not (len(a.supports) == len(b.supports) == len(c.supports)):
        raise ValueError("Combination support counts differ")
    if not (len(a.members) == len(b.members) == len(c.members)):
        raise ValueError("Combination member counts differ")
    fa, fb = inputs.factor_a, inputs.factor_b
    for first, second, third in zip(a.nodes, b.nodes, c.nodes, strict=True):
        identity = lambda node: (node.tag, node.storey, node.position_m)  # noqa: E731
        if identity(first) != identity(second) or identity(first) != identity(third):
            raise ValueError("Combination node topology differs")
        _vector_check(
            f"Node {first.tag} displacement",
            first.displacement,
            second.displacement,
            third.displacement,
            fa,
            fb,
            _DISPLACEMENT_ABSOLUTE_TOLERANCE,
        )
    for first, second, third in zip(a.supports, b.supports, c.supports, strict=True):
        identity = lambda support: (support.node, support.position_m)  # noqa: E731
        if identity(first) != identity(second) or identity(first) != identity(third):
            raise ValueError("Combination support topology differs")
        _vector_check(
            f"Support {first.node} reaction",
            first.reaction,
            second.reaction,
            third.reaction,
            fa,
            fb,
            _ACTION_ABSOLUTE_TOLERANCE,
        )
    for first, second, third in zip(a.members, b.members, c.members, strict=True):
        identity = lambda member: (  # noqa: E731
            member.tag,
            member.kind,
            member.node_i,
            member.node_j,
            member.length_m,
        )
        if identity(first) != identity(second) or identity(first) != identity(third):
            raise ValueError("Combination member topology differs")
        _vector_check(
            f"Member {first.tag} end actions",
            first.local_end_actions,
            second.local_end_actions,
            third.local_end_actions,
            fa,
            fb,
            _ACTION_ABSOLUTE_TOLERANCE,
        )
    _vector_check(
        "Global applied resultant",
        a.applied_resultant,
        b.applied_resultant,
        c.applied_resultant,
        fa,
        fb,
        _ACTION_ABSOLUTE_TOLERANCE,
    )


def solve_grid_frame_combination(
    inputs: GridFrameCombinationInput, progress: Callable[[str], None]
) -> GridFrameCombinationRun:
    """Solve both cases and their factored loads; publish nothing on any failure."""
    from struct_ai.arms.frame_pair import solve_grid_frame_pair
    from struct_ai.arms.grid_frame import solve_grid_frame

    pair = solve_grid_frame_pair(inputs.pair, progress)
    progress("Solving the explicitly factored combined loads on the same grid")
    combined = solve_grid_frame(
        inputs.combined_input(), lambda message: progress(f"Combination: {message}")
    )
    progress("Checking each response against signed linear superposition")
    try:
        verify_combination(inputs, pair, combined)
        result = GridFrameCombinationResult(
            kind="EXPERIMENTAL_GRID_FRAME_COMBINATION",
            analysis_revision="regular-elastic-grid-manual-combination-v1",
            building_design_available=False,
            verified_code_compliance=False,
            inputs=inputs,
            pair=pair,
            combined=combined,
        )
    except ValueError as error:
        raise SolverFailure(
            f"Manual combination verification failed; no result published: {error}",
            clause="EXPERIMENTAL LINEAR SUPERPOSITION (software check, not a code clause)",
            value=str(error),
            limit="matching topology and finite responses within numerical tolerances",
        ) from error
    return GridFrameCombinationRun(result=result, result_hash=content_hash(result))
