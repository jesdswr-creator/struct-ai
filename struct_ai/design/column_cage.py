"""Declared symmetric cage geometry only: no sizing or code detailing. Units: mm."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from struct_ai.design.column_models import (
        AlternatingColumnCage,
        ColumnCage,
        ColumnGeometry,
    )


@dataclass(frozen=True, order=True)
class CagePoint:
    """A physical bar centre and declared diameter, before area calculation. Units: mm."""

    x_mm: float
    y_mm: float
    diameter_mm: float


def perimeter_points(
    geometry: ColumnGeometry, cage: ColumnCage | AlternatingColumnCage
) -> tuple[CagePoint, ...]:
    """Count corners once; odd mixed-face counts preserve BOTH reflection symmetries. Units: mm.

    Each face starts at a primary-diameter corner. Even indices retain that diameter;
    odd indices use the explicitly declared alternate diameter. There is no equivalent
    diameter, inferred placement, cumulative coordinate drift or reinforcement selection.
    """
    x = geometry.width_x_mm / 2 - cage.centroid_from_x_face_mm
    y = geometry.depth_y_mm / 2 - cage.centroid_from_y_face_mm

    def diameter(index: int) -> float:
        if cage.arrangement == "SYMMETRIC_ALTERNATING_PERIMETER" and index % 2:
            return cage.alternate_bar_diameter_mm
        return cage.bar_diameter_mm

    points = [
        CagePoint(
            x * (2 * i - cage.bars_per_width_face + 1) / (cage.bars_per_width_face - 1),
            yy,
            diameter(i),
        )
        for yy in (-y, y)
        for i in range(cage.bars_per_width_face)
    ]
    points.extend(
        CagePoint(
            xx,
            y * (2 * i - cage.bars_per_depth_face + 1) / (cage.bars_per_depth_face - 1),
            diameter(i),
        )
        for xx in (-x, x)
        for i in range(1, cage.bars_per_depth_face - 1)
    )
    return tuple(sorted(points))
