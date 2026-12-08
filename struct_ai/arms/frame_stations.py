"""Single-case member section cuts derived from local end actions. Units: kN, m.

These are static mechanics for the restricted grid experiment, not code load
combinations, a building design, or construction forces. Positive section actions
act on the +local-x face of the left segment; at end i they oppose solver end
forces, and at end j they match them. Beam local-z load is uniform; columns are
unloaded along their length.
"""

from __future__ import annotations

import math

from struct_ai.arms.frame_models import (
    FrameComponentExtrema,
    FrameMember,
    FrameStation,
    GridFrameBeamPatternInput,
    GridFrameInput,
    MemberStations,
)
from struct_ai.exceptions import SolverFailure

_COMPONENTS = ("Fx", "Fy", "Fz", "Mx", "My", "Mz")
_RELATIVE_TOLERANCE = 1e-8
_ABSOLUTE_TOLERANCE = 1e-7


def _cut_actions(member: FrameMember, x_m: float, qz_kn_m: float) -> tuple[float, ...]:
    """Equilibrate the segment i..x; qz is signed in member local z. Units: kN, m."""
    fx, fy, fz, mx, my, mz = member.local_end_actions[:6]
    return (
        -fx,
        -fy,
        -fz - qz_kn_m * x_m,
        -mx,
        -my - fz * x_m - qz_kn_m * x_m**2 / 2,
        -mz + fy * x_m,
    )


def _fail(member: FrameMember, reason: str, value: object) -> SolverFailure:
    return SolverFailure(
        f"Member {member.tag} section stations failed: {reason}; no result published.",
        clause="EXPERIMENTAL FRAME MEMBER STATICS (software check, not a code clause)",
        value=value,
        limit="finite section cuts consistent with both local member ends",
    )


def calculate_member_stations(
    inputs: GridFrameInput, members: tuple[FrameMember, ...]
) -> tuple[MemberStations, ...]:
    """Return extrema for ONE case with a uniform load along each individual beam."""
    groups = []
    pattern = (
        {load.member_tag: load.down_kn_m for load in inputs.beam_line_loads}
        if isinstance(inputs, GridFrameBeamPatternInput)
        else None
    )
    for member in members:
        length = member.length_m
        if not math.isfinite(length) or length <= 0:
            raise _fail(member, "invalid member length", length)
        expected_length = (
            inputs.bay_x_m
            if member.kind == "x_beam"
            else inputs.bay_y_m
            if member.kind == "y_beam"
            else inputs.storey_height_m
        )
        if length != expected_length:
            raise _fail(
                member,
                "member length does not match the input grid",
                {"length_m": length, "expected_m": expected_length},
            )
        if pattern is not None and member.kind != "column":
            if member.tag not in pattern:
                raise _fail(member, "beam missing from the explicit pattern", member.tag)
            downward = pattern[member.tag]
        else:
            downward = (
                inputs.x_beam_down_kn_m
                if member.kind == "x_beam"
                else inputs.y_beam_down_kn_m
                if member.kind == "y_beam"
                else 0.0
            )
        qz = -downward
        end = _cut_actions(member, length, qz)
        expected = member.local_end_actions[6:]
        if not all(math.isfinite(value) for value in (*end, *expected)):
            raise _fail(member, "nonfinite end action", end)
        if not all(
            math.isclose(a, b, rel_tol=_RELATIVE_TOLERANCE, abs_tol=_ABSOLUTE_TOLERANCE)
            for a, b in zip(end, expected, strict=True)
        ):
            raise _fail(member, "end action equilibrium mismatch", {"cut": end, "end_j": expected})

        locations = {length * fraction for fraction in (0.0, 0.25, 0.5, 0.75, 1.0)}
        if qz != 0:
            # d(My)/dx = Vz = -Fz_i - qz*x. No other component has an interior extremum.
            root = -member.local_end_actions[2] / qz
            if math.isfinite(root) and 0.0 < root < length:
                locations.add(root)
        stations = []
        for x in sorted(locations):
            values = _cut_actions(member, x, qz)
            if not all(math.isfinite(value) for value in values):
                raise _fail(member, "nonfinite section cut", {"x_m": x, "actions": values})
            stations.append(FrameStation(x_m=x, local_cut_actions=values))
        extrema = []
        for index, component in enumerate(_COMPONENTS):
            minimum = min(stations, key=lambda station: station.local_cut_actions[index])
            maximum = max(stations, key=lambda station: station.local_cut_actions[index])
            extrema.append(
                FrameComponentExtrema(
                    component=component,
                    units="kN" if index < 3 else "kN·m",
                    minimum=minimum.local_cut_actions[index],
                    minimum_x_m=minimum.x_m,
                    maximum=maximum.local_cut_actions[index],
                    maximum_x_m=maximum.x_m,
                )
            )
        groups.append(
            MemberStations(
                member_tag=member.tag,
                length_m=length,
                local_z_load_kn_m=qz,
                stations=tuple(stations),
                component_extrema=tuple(extrema),
            )
        )
    return tuple(groups)
