"""Two separately solved frame cases and non-concurrent extrema. Units: kN, m.

This comparison is not a code load combination, building design or construction result.
"""

from __future__ import annotations

from collections.abc import Callable

from struct_ai.arms.frame_models import MemberStations
from struct_ai.arms.frame_pair_models import (
    FrameEnvelopeComponent,
    FrameEnvelopePoint,
    FrameMemberEnvelope,
    GridFramePairInput,
    GridFramePairResult,
    GridFramePairRun,
)
from struct_ai.serialization import content_hash


def calculate_pair_envelopes(
    case_a: tuple[MemberStations, ...], case_b: tuple[MemberStations, ...]
) -> tuple[FrameMemberEnvelope, ...]:
    """Compare each single-case member extremum over its full centreline. Exact ties go to A."""
    if len(case_a) != len(case_b) or not case_a:
        raise ValueError("Both cases must have the same nonempty member station list")
    groups = []
    for a, b in zip(case_a, case_b, strict=True):
        if (a.member_tag, a.length_m) != (b.member_tag, b.length_m):
            raise ValueError("Case member station identities or lengths differ")
        if len(a.component_extrema) != 6 or len(b.component_extrema) != 6:
            raise ValueError("Each case requires six component extrema")
        components = []
        for x, y in zip(a.component_extrema, b.component_extrema, strict=True):
            if (x.component, x.units) != (y.component, y.units):
                raise ValueError("Case component identities or units differ")
            low = (
                FrameEnvelopePoint(value=x.minimum, x_m=x.minimum_x_m, case="A")
                if x.minimum <= y.minimum
                else FrameEnvelopePoint(value=y.minimum, x_m=y.minimum_x_m, case="B")
            )
            high = (
                FrameEnvelopePoint(value=x.maximum, x_m=x.maximum_x_m, case="A")
                if x.maximum >= y.maximum
                else FrameEnvelopePoint(value=y.maximum, x_m=y.maximum_x_m, case="B")
            )
            components.append(
                FrameEnvelopeComponent(
                    component=x.component, units=x.units, minimum=low, maximum=high
                )
            )
        groups.append(
            FrameMemberEnvelope(
                member_tag=a.member_tag, length_m=a.length_m, components=tuple(components)
            )
        )
    return tuple(groups)


def solve_grid_frame_pair(
    inputs: GridFramePairInput, progress: Callable[[str], None]
) -> GridFramePairRun:
    """Run both cases separately; an exception in either prevents any pair result."""
    from struct_ai.arms.grid_frame import solve_grid_frame

    progress("Solving explicit frame case A")
    case_a = solve_grid_frame(inputs.case_a, lambda message: progress(f"Case A: {message}"))
    progress("Solving explicit frame case B")
    case_b = solve_grid_frame(inputs.case_b_input(), lambda message: progress(f"Case B: {message}"))
    progress("Comparing non-concurrent member component extrema")
    envelopes = calculate_pair_envelopes(
        case_a.result.member_stations, case_b.result.member_stations
    )
    result = GridFramePairResult(
        kind="EXPERIMENTAL_GRID_FRAME_PAIR",
        analysis_revision="regular-elastic-grid-two-case-v1",
        building_design_available=False,
        verified_code_compliance=False,
        inputs=inputs,
        case_a=case_a,
        case_b=case_b,
        member_envelopes=envelopes,
    )
    return GridFramePairRun(result=result, result_hash=content_hash(result))
