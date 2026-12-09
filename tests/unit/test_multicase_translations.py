"""Hand-calculated relative-translation tests; not a structural-code drift check."""

from __future__ import annotations

import copy
from types import SimpleNamespace as NS

import pytest

from struct_ai.arms import frame_multicase_translations as translations


def _fixture(monkeypatch):
    # Two storeys, four aligned column lines. Values below are synthetic metres;
    # they are deliberately not the output of any solver or production formula.
    points = ((0.0, 0.0), (4.0, 0.0), (0.0, 5.0), (4.0, 5.0))
    nodes = [
        NS(tag=level * 4 + i + 1, storey=level, position_m=(*point, level * 3.0))
        for level in range(3)
        for i, point in enumerate(points)
    ]
    columns = [
        NS(
            kind="column",
            tag=level * 10 + i + 1,
            node_i=(level - 1) * 4 + i + 1,
            node_j=level * 4 + i + 1,
            length_m=3.0,
        )
        for level in range(1, 3)
        for i in range(4)
    ]
    frame = NS(
        inputs=NS(storeys=2, x_bays=1, y_bays=1, storey_height_m=3.0), nodes=nodes, members=columns
    )
    monkeypatch.setattr(translations, "source_frame", lambda _source: NS(result=frame))

    def response(name, level1, level2):
        values = [(0.0, 0.0)] * 4 + level1 + level2
        return NS(
            name=name,
            nodes=[
                NS(node=i + 1, displacement=(*value, 0, 0, 0, 0)) for i, value in enumerate(values)
            ],
        )

    a = response(
        "A",
        [(0.012, -0.018), (0.030, 0.002), (-0.021, 0.004), (0.030, -0.005)],
        [(0.040, -0.024), (0.025, -0.010), (-0.018, 0.004), (0.030, 0.010)],
    )
    b = response(
        "B",
        [(-0.030, 0.003), (-0.010, -0.020), (0.005, 0.018), (0.010, 0.018)],
        [(-0.050, 0.008), (-0.020, -0.025), (0.011, 0.008), (0.014, 0.020)],
    )
    checked = NS(
        result_hash="source-result-hash",
        result=NS(inputs=NS(sources=[NS(source=object())]), combinations=[a, b]),
    )
    return checked, frame


def test_hand_calculated_differences_ratios_concurrent_companions_and_ties(monkeypatch):
    checked, _frame = _fixture(monkeypatch)
    result = translations.calculate_relative_translations(checked)
    assert result.source_result_hash == "source-result-hash"
    assert len(result.records) == 16
    assert len(result.extrema) == 4
    first = result.records[0]
    assert (
        first.combination,
        first.storey,
        first.column_tag,
        first.lower_node,
        first.upper_node,
    ) == ("A", 1, 11, 1, 5)
    assert (first.dx_m, first.dy_m, first.dx_over_height, first.dy_over_height) == pytest.approx(
        (0.012, -0.018, 0.004, -0.006)
    )
    # The second-storey value is a difference between levels 2 and 1, not roof displacement.
    upper = result.records[4]
    assert (upper.storey, upper.lower_node, upper.upper_node) == (2, 5, 9)
    assert (upper.dx_m, upper.dy_m, upper.dx_over_height, upper.dy_over_height) == pytest.approx(
        (0.028, -0.006, 0.028 / 3, -0.002)
    )
    x1, y1, x2, y2 = result.extrema
    assert [(x.storey, x.direction) for x in result.extrema] == [
        (1, "X"),
        (1, "Y"),
        (2, "X"),
        (2, "Y"),
    ]
    assert (x1.minimum.combination, x1.minimum.upper_node, x1.minimum.dx_m) == ("B", 5, -0.030)
    # A and B tie in absolute X. Within A two columns also tie: first column wins.
    assert (x1.maximum.combination, x1.maximum.upper_node, x1.maximum.dx_m) == ("A", 6, 0.030)
    assert x1.absolute_maximum == x1.maximum
    assert x1.maximum.dy_m == 0.002  # Companion is from the same record, not Y's maximum.
    assert (y1.minimum.combination, y1.minimum.upper_node, y1.minimum.dy_m) == ("B", 6, -0.020)
    assert (y1.maximum.combination, y1.maximum.upper_node, y1.maximum.dy_m) == ("B", 7, 0.018)
    assert y1.absolute_maximum == y1.minimum
    assert (x2.maximum.combination, x2.maximum.lower_node, x2.maximum.upper_node) == ("A", 5, 9)
    assert x2.maximum.dx_m == pytest.approx(0.028)
    assert y2.maximum.dy_m == pytest.approx(0.015)


def test_zero_ties_preserve_first_combination_and_column_order(monkeypatch):
    checked, _frame = _fixture(monkeypatch)
    for response in checked.result.combinations:
        for node in response.nodes:
            node.displacement = (0.0,) * 6
    result = translations.calculate_relative_translations(checked)
    for extreme in result.extrema:
        assert extreme.minimum == extreme.maximum == extreme.absolute_maximum
        assert extreme.minimum.combination == "A"
        assert extreme.minimum.column_tag == (11 if extreme.storey == 1 else 21)
        assert extreme.minimum.dx_m == extreme.minimum.dy_m == 0


@pytest.mark.parametrize(
    "change", ["missing_node", "duplicate_node", "nonfinite", "duplicate_combo"]
)
def test_incomplete_or_nonfinite_responses_are_rejected(monkeypatch, change):
    checked, _frame = _fixture(monkeypatch)
    if change == "missing_node":
        checked.result.combinations[0].nodes.pop()
    elif change == "duplicate_node":
        checked.result.combinations[0].nodes[-1].node = 1
    elif change == "nonfinite":
        checked.result.combinations[0].nodes[-1].displacement = (float("inf"), 0, 0, 0, 0, 0)
    else:
        checked.result.combinations[1].name = "A"
    with pytest.raises(ValueError):
        translations.calculate_relative_translations(checked)


@pytest.mark.parametrize("change", ["unaligned", "skipped_storey", "height", "duplicate_column"])
def test_bad_column_pairings_are_rejected(monkeypatch, change):
    checked, frame = _fixture(monkeypatch)
    if change == "unaligned":
        frame.members[0].node_j = 6
    elif change == "skipped_storey":
        frame.members[0].node_j = 9
    elif change == "height":
        frame.members[0].length_m = 2.0
    else:
        frame.members[1] = copy.copy(frame.members[0])
    with pytest.raises(ValueError):
        translations.calculate_relative_translations(checked)
