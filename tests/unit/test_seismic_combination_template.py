"""Independent sign/factor sets for a bounded draft, not complete project combinations."""

from __future__ import annotations

import copy
import itertools
import json

import pytest

from struct_ai.codes.registry import CodeRegistry
from struct_ai.exceptions import InputOutOfRange, MissingCodeValue
from struct_ai.loads.seismic_combinations import (
    CombinationTemplateInput,
    generate_combination_template,
)
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service


def vector_set(mode):
    """Oracle deliberately uses product of independent sign vectors and scalar factorizations."""
    if mode == "SINGLE":
        earthquakes = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    else:
        dimensions = 3 if mode == "THREE_100_30_30" else 2
        earthquakes = []
        for principal in range(dimensions):
            for signs in itertools.product((-1, 1), repeat=dimensions):
                earthquakes.append(
                    tuple(s * (1 if i == principal else 0.3) for i, s in enumerate(signs))
                )
    out = {(1.5, 1.5, *(0 for _ in earthquakes[0]))}
    for dead, live, multiplier in ((1.2, 1.2, 1.2), (1.5, 0, 1.5), (0.9, 0, 1.5)):
        for earthquake in earthquakes:
            out.add(
                tuple(round(x, 10) for x in (dead, live, *(multiplier * v for v in earthquake)))
            )
    return out


@pytest.mark.parametrize(
    ("mode", "count", "used"),
    [("SINGLE", 13, 4), ("HORIZONTAL_100_30", 25, 5), ("THREE_100_30_30", 73, 5)],
)
def test_all_direction_primary_and_sign_permutations(mode, count, used):
    names = ["DL", "LL", "EQX", "EQY"] + (["EQZ"] if mode.startswith("THREE") else [])
    run = service.generate_seismic_combination_template(mode, names, True)
    result = run.result
    assert len(result.rows) == count
    actual = {tuple(round(x, 10) for x in row.factors) for row in result.rows}
    assert len(actual) == count and actual == vector_set(mode)
    assert result.code_usage.warning == f"UNVERIFIED CODE CONSTANTS USED: {used}"
    assert not result.complete_combinations_available and not result.verified_code_compliance
    assert not result.building_design_available
    assert [r.name for r in result.rows] == [f"DRAFT_{i:02d}" for i in range(1, count + 1)]
    text = service.seismic_combination_template_report(run)
    assert "INCOMPLETE SET" in text and "not embedded" in text
    assert "Z-primary" in text and "accidental torsion" in text
    if mode == "THREE_100_30_30":
        z_primary = [row for row in result.rows if abs(row.factors[4]) in (1.2, 1.5)]
        assert len(z_primary) == 24  # Three gravity groups x eight independent sign choices.
        assert any(row.factors[2:] == pytest.approx((-0.45, 0.45, -1.5)) for row in z_primary)


def test_single_direction_matches_existing_iitgn_template_as_a_set():
    names = ["EQY", "LL", "DL", "EQX"]
    run = service.generate_seismic_combination_template("SINGLE", names, True)
    actual = {tuple(round(x, 10) for x in row.factors) for row in run.result.rows}
    historical = {
        tuple(round(x, 10) for x in row["factors"])
        for row in service.illustrative_multicase_iitgn(names)
    }
    assert actual == historical


def test_source_column_order_is_respected():
    ordered = service.generate_seismic_combination_template(
        "HORIZONTAL_100_30", ["DL", "LL", "EQX", "EQY"], True
    )
    rotated = service.generate_seismic_combination_template(
        "HORIZONTAL_100_30", ["EQY", "DL", "EQX", "LL"], True
    )
    for left, right in zip(ordered.result.rows, rotated.result.rows, strict=True):
        assert right.factors == (left.factors[3], left.factors[0], left.factors[2], left.factors[1])


@pytest.mark.parametrize(
    ("mode", "names", "confirmation"),
    [
        ("", ["DL", "LL", "EQX", "EQY"], True),
        ("SINGLE", ["DL", "LL", "EQX", "EQY"], False),
        ("SINGLE", ["DL", "LL", "EQX", "EQY"], 1),
        ("SINGLE", ["DL", "LL", "EQX", "EQX"], True),
        ("SINGLE", ["DL", "LL", "EQX"], True),
        ("HORIZONTAL_100_30", ["DL", "LL", "EQX", "EQY", "EQZ"], True),
        ("THREE_100_30_30", ["DL", "LL", "EQX", "EQY"], True),
        ("THREE_100_30_30", ["DL", "LL", "EQX", "EQY", "eqz"], True),
    ],
)
def test_wrong_mode_names_and_implicit_confirmation_refused(mode, names, confirmation):
    with pytest.raises(InputOutOfRange):
        service.generate_seismic_combination_template(mode, names, confirmation)


def test_missing_data_and_rehashed_forgery_refused(catalogue_root, tmp_path):
    data = CombinationTemplateInput.model_validate_json(
        json.dumps(
            {"mode": "SINGLE", "source_names": ["DL", "LL", "EQX", "EQY"], "scope_confirmed": True}
        )
    )
    with pytest.raises(MissingCodeValue):
        generate_combination_template(data, CodeRegistry.load(catalogue_root))
    run = service.generate_seismic_combination_template(
        "THREE_100_30_30", ["DL", "LL", "EQX", "EQY", "EQZ"], True
    )
    raw = run.model_dump(mode="json")
    for mutate in (
        lambda d: d["result"]["rows"][1]["factors"].__setitem__(2, 0),
        lambda d: d["result"]["code_usage"]["constants"].pop(),
        lambda d: d["result"].__setitem__("complete_combinations_available", True),
        lambda d: d["result"]["inputs"].__setitem__("mode", "SINGLE"),
    ):
        forged = copy.deepcopy(raw)
        mutate(forged)
        forged["result_hash"] = content_hash(forged["result"])
        with pytest.raises(InputOutOfRange):
            service.validate_seismic_combination_template(forged)
    output, text = tmp_path / "plan.template.json", tmp_path / "plan.txt"
    service.save_seismic_combination_template(output, run)
    service.save_seismic_combination_template_report(text, run)
    assert (
        service.validate_seismic_combination_template(json.loads(output.read_text(encoding="utf8")))
        == run
    )
    assert text.read_text(encoding="utf8") == service.seismic_combination_template_report(run)
    with pytest.raises(FileExistsError):
        service.save_seismic_combination_template(output, run)
    with pytest.raises(FileExistsError):
        service.save_seismic_combination_template_report(text, run)


def test_new_unverified_records_have_separate_explicit_source_anchors():
    registry = CodeRegistry.load()
    expected = {
        "is456_2000.combination.gravity_dead_imposed": (1.5, "1", "Table 18"),
        "is1893_2016.weight.floor.intensity_boundary": (3.0, "kN/m²", "Table 10"),
        "is1893_2016.weight.floor.low_fraction": (0.25, "1", "Table 10"),
        "is1893_2016.weight.floor.high_fraction": (0.5, "1", "Table 10"),
        "is1893_2016.weight.roof.imposed_fraction": (0.0, "1", "7.3.2"),
        "is1893_2016.weight.partition.minimum_pressure": (0.5, "kN/m²", "7.3.6"),
        "is1893_2016.combination.eq_with_imposed": (1.2, "1", "6.3.2.2"),
        "is1893_2016.combination.eq_without_imposed": (1.5, "1", "6.3.2.2"),
        "is1893_2016.combination.stabilizing_dead": (0.9, "1", "6.3.2.2"),
        "is1893_2016.combination.secondary_direction": (0.3, "1", "6.3.4.1"),
    }
    entries = {r.identifier: r.data for r in registry.records}
    assert all(identifier in entries for identifier in expected)
    for identifier, (number, units, clause) in expected.items():
        entry = entries[identifier]
        assert (entry.value, entry.units) == (number, units)
        assert clause in entry.clause
        assert not entry.verified and entry.verified_by is None
        assert "archive" in entry.source and "PUBLIC SOURCE DRAFT" in entry.code_edition
