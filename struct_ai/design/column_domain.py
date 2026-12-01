"""An explicit conservative convex restriction, NOT a code factor or a convex hull.

For each chord of the sampled positive branch M(P), require M <= a*P+b.
The intersection of these inward half-planes (and their signed mirrors) is convex.
Its right boundary is the minimum of affine functions, hence concave. It cannot
exceed any supplied sample at that sample's axial load. Final assessment separately
limits this bound by the DIRECT strain-compatible root at the actual Pu; sampled
chords alone can never increase a calculated capacity. Units: kN and kN m.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import pairwise

from struct_ai.design.column_models import InteractionCoordinate
from struct_ai.exceptions import SolverFailure


@dataclass(frozen=True)
class ConvexDomain:
    """Lower envelope of affine moment bounds; all coefficients are derived. Units: SI."""

    lines: tuple[tuple[float, float], ...]
    axial_lower_kn: float
    axial_upper_kn: float
    positive_vertices: tuple[InteractionCoordinate, ...]

    def bound(self, compression_kn: float) -> float:
        """Return the unmodified half-plane bound; callers must reject nonpositive capacity."""
        return min(slope * compression_kn + intercept for slope, intercept in self.lines)

    def display_coordinates(self, intervals: int = 160) -> tuple[InteractionCoordinate, ...]:
        """Sample genuine convex vertices; joining any subset stays INSIDE the convex polygon."""
        vertices = self.positive_vertices
        indices = sorted({int(i * (len(vertices) - 1) / intervals) for i in range(intervals + 1)})
        positive = [vertices[i] for i in indices]
        negative = [
            InteractionCoordinate(axial_force_kn=p.axial_force_kn, moment_kn_m=-p.moment_kn_m)
            for p in reversed(positive[:-1])
        ]
        return tuple((*positive, *negative))


def conservative_domain(positive_branch: tuple[InteractionCoordinate, ...]) -> ConvexDomain:
    """Build a lower affine envelope using slope-sorted intersections, never an outer hull."""
    if (
        len(positive_branch) < 3
        or positive_branch[0].moment_kn_m != 0
        or positive_branch[-1].moment_kn_m != 0
        or any(p.moment_kn_m <= 0 for p in positive_branch[1:-1])
    ):
        raise SolverFailure(
            "A positive branch with zero-moment endpoints is required.",
            clause="M3 CONVEX DOMAIN",
            value=len(positive_branch),
            limit="two zero-moment axial endpoints and positive interior moments",
        )
    lines = []
    for a, b in pairwise(positive_branch):
        dp = b.axial_force_kn - a.axial_force_kn
        if dp <= 0:
            raise SolverFailure(
                "Conservative domain requires strictly ordered axial samples.",
                clause="M3 CONVEX DOMAIN CONSTRUCTION (not an IS-code provision)",
                value=dp,
                limit="positive axial step",
            )
        slope = (b.moment_kn_m - a.moment_kn_m) / dp
        intercept = a.moment_kn_m - slope * a.axial_force_kn
        if not math.isfinite(slope + intercept):
            raise SolverFailure(
                "Nonfinite conservative domain edge.",
                clause="M3 CONVEX DOMAIN",
                value=(slope, intercept),
                limit="finite affine bound",
            )
        lines.append((slope, intercept))
    lower, upper = positive_branch[0].axial_force_kn, positive_branch[-1].axial_force_kn
    for slope, intercept in lines:
        if slope > 0:
            lower = max(lower, -intercept / slope)
        elif slope < 0:
            upper = min(upper, -intercept / slope)
        elif intercept <= 0:
            raise SolverFailure(
                "Empty conservative column domain.",
                clause="M3 CONVEX DOMAIN",
                value=intercept,
                limit="positive horizontal moment bound",
            )
    if not lower < 0 < upper:
        raise SolverFailure(
            "Conservative column domain does not include pure bending.",
            clause="M3 CONVEX DOMAIN",
            value=(lower, upper),
            limit="negative lower and positive upper axial intercepts",
        )
    # At -infinity the greatest slope governs the LOWER envelope. Equal slopes
    # keep the smaller intercept. Later crossings must progress from left to right.
    unique: dict[float, float] = {}
    for slope, intercept in lines:
        unique[slope] = min(unique.get(slope, intercept), intercept)
    active: list[tuple[float, float, float]] = []
    for slope, intercept in sorted(unique.items(), reverse=True):
        start = -math.inf
        while active:
            old_slope, old_intercept, old_start = active[-1]
            start = (intercept - old_intercept) / (old_slope - slope)
            if start > old_start:
                break
            active.pop()
        if not active:
            start = -math.inf
        active.append((slope, intercept, start))
    vertices = [InteractionCoordinate(axial_force_kn=lower, moment_kn_m=0.0)]
    for _slope, _intercept, start in active:
        if lower < start < upper:
            bound = min(a * start + b for a, b in lines)
            if bound <= 0:
                raise SolverFailure(
                    "Nonpositive interior conservative bound.",
                    clause="M3 CONVEX DOMAIN",
                    value=bound,
                    limit="positive interior moment",
                )
            vertices.append(InteractionCoordinate(axial_force_kn=start, moment_kn_m=bound))
    vertices.append(InteractionCoordinate(axial_force_kn=upper, moment_kn_m=0.0))
    return ConvexDomain(tuple(lines), lower, upper, tuple(vertices))


def minimum_turn(points: tuple[InteractionCoordinate, ...]) -> float:
    """Signed sine of turn; grid length must not hide narrow nonconvex regions. Units: 1."""
    if len(points) < 5 or points[0] != points[-1]:
        raise SolverFailure(
            "Curve turning test requires an explicitly closed polygon.",
            clause="M3 CURVE GEOMETRY",
            value=len(points),
            limit="closed nondegenerate polygon",
        )
    p_scale = max(p.axial_force_kn for p in points) - min(p.axial_force_kn for p in points)
    m_scale = max(abs(p.moment_kn_m) for p in points)
    if p_scale <= 0 or m_scale <= 0:
        raise SolverFailure(
            "Curve turning test received a degenerate axial or moment scale.",
            clause="M3 CURVE GEOMETRY",
            value=(p_scale, m_scale),
            limit="positive axis scales",
        )
    turns = []
    # Include the closure join as well as all interior vertices.
    loop = (*points, points[1])
    for a, b, c in zip(loop, loop[1:], loop[2:], strict=False):
        ax, ay = (
            (b.moment_kn_m - a.moment_kn_m) / m_scale,
            (b.axial_force_kn - a.axial_force_kn) / p_scale,
        )
        bx, by = (
            (c.moment_kn_m - b.moment_kn_m) / m_scale,
            (c.axial_force_kn - b.axial_force_kn) / p_scale,
        )
        norm = math.hypot(ax, ay) * math.hypot(bx, by)
        if norm > 0:
            turns.append((ax * by - ay * bx) / norm)
    if not turns:
        raise SolverFailure(
            "Degenerate column curve.",
            clause="M3 CURVE GEOMETRY",
            value=len(points),
            limit="nondegenerate signed curve",
        )
    return min(turns)
