"""Synthetic mixed-load cross-check against an independently assembled 3D stiffness model."""

from __future__ import annotations

import copy
import math

import pytest

from struct_ai.arms.frame_multicase import source_frame
from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.frame_3d_reference import independent_grid
from tests.frame_fixture import frame_input


@pytest.fixture(scope="module")
def mixed_run():
    grid = frame_input(storeys=2, storey_height_m=3.1, bay_x_m=3.8, bay_y_m=4.7)
    gravity = service.run_grid_frame(
        grid | {"x_beam_down_kn_m": 7.0, "y_beam_down_kn_m": 3.0, "joint_fz_kn": -8.0}
    )
    x = service.run_prescribed_lateral(
        {
            "grid": grid,
            "direction": "X",
            "signed_total_force_kn": 91.0,
            "eccentricity_m": 0.45,
            "height_exponent": 1.5,
            "storey_weights_kn": [130.0, 95.0],
        }
    )
    y = service.run_prescribed_lateral(
        {
            "grid": grid,
            "direction": "Y",
            "signed_total_force_kn": 72.0,
            "eccentricity_m": -0.6,
            "height_exponent": 2.0,
            "storey_weights_kn": [130.0, 95.0],
        }
    )
    sources = [
        {"name": name, "source": source.model_dump(mode="json")}
        for name, source in (("GRAV", gravity), ("SIDE_X", x), ("SIDE_Y", y))
    ]
    return service.run_multicase_frame(
        {
            "basis_reference": "Synthetic factors; not a seismic or service design set",
            "sources": sources,
            "combinations": [
                {"name": "C1", "factors": [1.0, 1.0, -0.3]},
                {"name": "C2", "factors": [0.0, -1.0, 0.3]},
                {"name": "C3", "factors": [0.5, 0.3, 1.0]},
            ],
            "scope_confirmed": True,
        }
    )


def test_every_combined_joint_difference_matches_independent_3d_stiffness(mixed_run):
    data = mixed_run.result.inputs
    source_results = [source_frame(source.source).result for source in data.sources]
    base = source_results[0]
    positions = {node.tag: node.position_m for node in base.nodes}
    derived = service.multicase_relative_translations(mixed_run)
    assert derived.source_result_hash == mixed_run.result_hash
    assert len(derived.records) == 3 * 2 * 4
    expected_values = {}
    fields = ("x_beam_down_kn_m", "y_beam_down_kn_m", "joint_fx_kn", "joint_fy_kn", "joint_fz_kn")
    for specification in data.combinations:
        factors = specification.factors
        # Assemble the *loads*, then independently solve a fresh stiffness system. This does
        # not subtract production displacement vectors or use the production frame generator.
        direct = base.inputs.model_dump()
        for field in fields:
            direct[field] = math.fsum(
                f * getattr(source.inputs, field)
                for f, source in zip(factors, source_results, strict=True)
            )
        count = direct["storeys"] * (direct["x_bays"] + 1) * (direct["y_bays"] + 1)
        direct["joint_extra_by_node_kn"] = [
            tuple(
                math.fsum(
                    factor
                    * getattr(source.inputs, "joint_extra_by_node_kn", [(0.0, 0.0, 0.0)] * count)[
                        i
                    ][axis]
                    for factor, source in zip(factors, source_results, strict=True)
                )
                for axis in range(3)
            )
            for i in range(count)
        ]
        coordinates, displacement, _reactions, _actions = independent_grid(direct)
        lookup = {point: i for i, point in enumerate(coordinates)}
        for record in derived.records:
            if record.combination != specification.name:
                continue
            lower = lookup[positions[record.lower_node]]
            upper = lookup[positions[record.upper_node]]
            dx = displacement[6 * upper] - displacement[6 * lower]
            dy = displacement[6 * upper + 1] - displacement[6 * lower + 1]
            expected_values[(record.combination, record.column_tag)] = (dx, dy)
            assert (record.dx_m, record.dy_m) == pytest.approx((dx, dy), rel=1e-8, abs=1e-11)
            assert (record.dx_over_height, record.dy_over_height) == pytest.approx(
                (dx / 3.1, dy / 3.1), rel=1e-8, abs=1e-11
            )
            assert record.height_m == 3.1
    # Check independent minima, maxima, absolute magnitudes AND the concurrent companion.
    for extreme in derived.extrema:
        index = 0 if extreme.direction == "X" else 1
        candidates = [r for r in derived.records if r.storey == extreme.storey]
        values = [expected_values[(r.combination, r.column_tag)][index] for r in candidates]
        for picked, expected in ((extreme.minimum, min(values)), (extreme.maximum, max(values))):
            pair = expected_values[(picked.combination, picked.column_tag)]
            assert (picked.dx_m, picked.dy_m) == pytest.approx(pair, rel=1e-8, abs=1e-11)
            assert pair[index] == pytest.approx(expected, rel=1e-8, abs=1e-11)
        picked = extreme.absolute_maximum
        pair = expected_values[(picked.combination, picked.column_tag)]
        assert abs(pair[index]) == pytest.approx(max(map(abs, values)), rel=1e-8, abs=1e-11)
        assert (picked.dx_m, picked.dy_m) == pytest.approx(pair, rel=1e-8, abs=1e-11)


def test_translation_report_is_complete_bounded_new_only_and_rejects_forgery(mixed_run, tmp_path):
    text = service.multicase_translation_report(mixed_run)
    assert "NOT CODE DRIFT CHECKS" in text
    assert "NOT SEISMIC ANALYSIS" in text and "no code drift check has been performed" in text
    assert "NEVER combine them" in text and "SAME column" in text
    assert "thresholds or pass/fail" in text
    assert mixed_run.result_hash in text
    for source in mixed_run.result.inputs.sources:
        assert source.name in text and source.source.result_hash in text
    for name in ("C1", "C2", "C3"):
        assert name in text
    assert text.count("  Storey ") == 24
    output = tmp_path / "translations.txt"
    digest = service.save_multicase_translation_report(output, mixed_run)
    assert len(digest) == 64 and output.read_text(encoding="utf-8") == text
    with pytest.raises(FileExistsError):
        service.save_multicase_translation_report(output, mixed_run)
    assert output.read_text(encoding="utf-8") == text

    forged = copy.deepcopy(mixed_run.model_dump(mode="json"))
    forged["result"]["combinations"][0]["nodes"][-1]["displacement"][0] += 0.1
    forged["result_hash"] = content_hash(forged["result"])
    for operation in (
        service.multicase_relative_translations,
        service.multicase_translation_report,
    ):
        with pytest.raises(InputOutOfRange):
            operation(forged)
        with pytest.raises(InputOutOfRange):
            operation(None)
