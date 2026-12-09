"""Relative joint translations for explicit combinations of the experimental frame.

These are first-order elastic response differences, not seismic/code drift checks. The
caller must validate the multi-case run; no factors, amplification or limits are inferred.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from operator import attrgetter
from typing import Literal

from struct_ai.arms.frame_multicase import source_frame
from struct_ai.arms.frame_multicase_models import MultiFrameRun


@dataclass(frozen=True, slots=True)
class RelativeJointTranslation:
    """One concurrent horizontal difference at the two ends of a column. Units: m, 1."""

    combination: str
    storey: int
    column_tag: int
    lower_node: int
    upper_node: int
    position_xy_m: tuple[float, float]
    height_m: float
    dx_m: float
    dy_m: float
    dx_over_height: float
    dy_over_height: float


@dataclass(frozen=True, slots=True)
class TranslationExtrema:
    """One direction's independently governing records for a single storey.

    Each record also retains its *concurrent* other horizontal component. An exact
    tie is resolved by the first entered combination, then by the frame's column order.
    """

    storey: int
    direction: Literal["X", "Y"]
    minimum: RelativeJointTranslation
    maximum: RelativeJointTranslation
    absolute_maximum: RelativeJointTranslation


@dataclass(frozen=True, slots=True)
class RelativeTranslationResults:
    """Derived, not separately persisted; the source multi-case hash identifies the basis."""

    source_result_hash: str
    records: tuple[RelativeJointTranslation, ...]
    extrema: tuple[TranslationExtrema, ...]


def calculate_relative_translations(checked: MultiFrameRun) -> RelativeTranslationResults:
    """Derive all aligned joint differences after the caller has validated ``checked``.

    Columns, node positions, height and signed, simultaneous displacements all come from
    the same checked grid/result. Maximum and minimum are independent scalar extrema, not
    a combination of independently selected X and Y components.
    """
    result = checked.result
    frame = source_frame(result.inputs.sources[0].source).result
    grid = frame.inputs
    nodes = {node.tag: node for node in frame.nodes}
    if len(nodes) != len(frame.nodes):
        raise ValueError("Duplicate reference node in translation extraction")
    columns = [member for member in frame.members if member.kind == "column"]
    expected_count = grid.storeys * (grid.x_bays + 1) * (grid.y_bays + 1)
    if len(columns) != expected_count:
        raise ValueError("A complete set of column lines is required for translation extraction")

    # Pair by actual column connectivity, not by sorting or matching independently selected
    # response vectors. Validate the pairing defensively even though the run is checked.
    pairs = []
    identities = set()
    for column in columns:
        lower, upper = nodes[column.node_i], nodes[column.node_j]
        h = grid.storey_height_m
        if (
            lower.position_m[:2] != upper.position_m[:2]
            or upper.storey != lower.storey + 1
            or not 1 <= upper.storey <= grid.storeys
            or not math.isclose(upper.position_m[2] - lower.position_m[2], h, rel_tol=1e-12)
            or not math.isclose(column.length_m, h, rel_tol=1e-12)
        ):
            raise ValueError("Column endpoints are not vertically aligned adjacent grid storeys")
        identity = (upper.storey, *upper.position_m[:2])
        if identity in identities:
            raise ValueError("Duplicate column line in translation extraction")
        identities.add(identity)
        pairs.append((column, lower, upper))

    records: list[RelativeJointTranslation] = []
    seen_combinations: set[str] = set()
    for response in result.combinations:
        if response.name in seen_combinations:
            raise ValueError("Duplicate combination in translation extraction")
        seen_combinations.add(response.name)
        displacements = {node.node: node.displacement for node in response.nodes}
        if len(displacements) != len(response.nodes) or displacements.keys() != nodes.keys():
            raise ValueError("Combined displacement nodes do not match the reference frame")
        for column, lower, upper in pairs:
            dx = displacements[upper.tag][0] - displacements[lower.tag][0]
            dy = displacements[upper.tag][1] - displacements[lower.tag][1]
            rx, ry = dx / grid.storey_height_m, dy / grid.storey_height_m
            if not all(math.isfinite(value) for value in (dx, dy, rx, ry)):
                raise ValueError("Relative joint translation is not finite")
            records.append(
                RelativeJointTranslation(
                    combination=response.name,
                    storey=upper.storey,
                    column_tag=column.tag,
                    lower_node=lower.tag,
                    upper_node=upper.tag,
                    position_xy_m=upper.position_m[:2],
                    height_m=grid.storey_height_m,
                    dx_m=dx,
                    dy_m=dy,
                    dx_over_height=rx,
                    dy_over_height=ry,
                )
            )

    if not seen_combinations:
        raise ValueError("At least one combined response is required")
    extrema: list[TranslationExtrema] = []
    for storey in range(1, grid.storeys + 1):
        level = [item for item in records if item.storey == storey]
        if len(level) != len(seen_combinations) * (grid.x_bays + 1) * (grid.y_bays + 1):
            raise ValueError("Incomplete storey translation data")
        for direction in ("X", "Y"):
            component = attrgetter("dx_m" if direction == "X" else "dy_m")
            extrema.append(
                TranslationExtrema(
                    storey=storey,
                    direction=direction,
                    minimum=min(level, key=component),
                    maximum=max(level, key=component),
                    absolute_maximum=max(level, key=lambda item: abs(component(item))),
                )
            )
    return RelativeTranslationResults(
        source_result_hash=checked.result_hash, records=tuple(records), extrema=tuple(extrema)
    )
