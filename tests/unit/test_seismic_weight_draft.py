"""Independent weight arithmetic and refusal checks, not seismic-method validation."""

from __future__ import annotations

import copy
import json
import math

import pytest

from struct_ai.codes.registry import CodeRegistry
from struct_ai.exceptions import InputOutOfRange, MissingCodeValue
from struct_ai.loads.seismic_weight import calculate_seismic_weight
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services import seismic_weight


def level(height, dead, live, area=300.0, equipment=0.0, partitions=0.0):
    return {
        "height_m": height,
        "area_m2": area,
        "allocated_dead_kn": dead,
        "imposed_kn_m2": live,
        "fixed_equipment_kn": equipment,
        "partition_kn_m2": partitions,
    }


def iitgn_example():
    # EQ03 example 1: independent published arithmetic, not static-method eligibility.
    return {
        "source_reference": "IITGN-WB EQ03 example 1, arithmetic only",
        "levels": [
            level(4.2, 3600, 4),
            level(7.4, 3600, 4),
            level(10.6, 3600, 4),
            level(13.8, 3000, 1.5),
        ],
        "scope_confirmed": True,
    }


def test_published_iitgn_weight_arithmetic_and_actual_use():
    run = service.run_seismic_weight(iitgn_example())
    result = run.result
    assert [row.seismic_weight_kn for row in result.levels] == [4200, 4200, 4200, 3000]
    assert [row.included_imposed_kn for row in result.levels] == [600, 600, 600, 0]
    assert result.total_seismic_weight_kn == 15600
    assert result.code_usage.warning == "UNVERIFIED CODE CONSTANTS USED: 3"
    assert {row.identifier for row in result.code_usage.constants} == {
        "is1893_2016.weight.floor.intensity_boundary",
        "is1893_2016.weight.floor.high_fraction",
        "is1893_2016.weight.roof.imposed_fraction",
    }
    assert not result.seismic_analysis_available and not result.applied_to_frame
    assert not result.verified_code_compliance and not result.building_design_available
    text = service.seismic_weight_report(run)
    assert "NOT A SEISMIC ANALYSIS" in text and "UNVERIFIED CODE CONSTANTS USED: 3" in text
    assert "Allocation / source note:" in text and result.code_usage.data_digest in text
    assert "higher applicable IS 875 minimum" in text


def test_boundary_partitions_fixed_equipment_and_last_roof():
    data = {
        "source_reference": "Synthetic boundary example",
        "levels": [
            level(3, 100, 3, area=10, equipment=11, partitions=0.2),
            level(6, 120, math.nextafter(3.0, math.inf), area=10, equipment=2, partitions=0.8),
            level(9, 80, 99, area=10, equipment=22, partitions=0),
        ],
        "scope_confirmed": True,
    }
    result = service.run_seismic_weight(data).result
    low, high, roof = result.levels
    assert (low.kind, high.kind, roof.kind) == ("FLOOR", "FLOOR", "ROOF")
    assert (low.imposed_fraction, high.imposed_fraction, roof.imposed_fraction) == (0.25, 0.5, 0)
    assert (low.used_partition_pressure_kn_m2, high.used_partition_pressure_kn_m2) == (0.5, 0.8)
    assert low.seismic_weight_kn == pytest.approx(100 + 7.5 + 11 + 5)
    assert high.seismic_weight_kn == pytest.approx(120 + 15 + 2 + 8)
    assert roof.seismic_weight_kn == 102  # Equipment stays at 100%; ordinary roof live is zero.
    assert result.total_seismic_weight_kn == pytest.approx(370.5)
    assert result.code_usage.warning == "UNVERIFIED CODE CONSTANTS USED: 5"
    assert all(not row.data.verified for row in result.code_usage.constants)


def test_single_roof_has_no_invented_floor_fraction():
    data = {
        "source_reference": "Synthetic roof-only",
        "levels": [level(3, 100, 10, equipment=20)],
        "scope_confirmed": True,
    }
    result = service.run_seismic_weight(data).result
    assert result.total_seismic_weight_kn == 120
    assert result.code_usage.warning == "UNVERIFIED CODE CONSTANTS USED: 1"
    assert result.code_usage.constants[0].identifier.endswith("roof.imposed_fraction")


@pytest.mark.parametrize(
    "change",
    [
        {"scope_confirmed": False},
        {"scope_confirmed": 1},
        {"source_reference": " "},
        {"source_reference": "x" * 501},
        {"levels": []},
        {"levels": [level(3, 1, 2)] * 9},
        {"levels": [level(3, 1, 2), level(3, 1, 2)]},
        {"levels": [level(3, 1, 2), level(2, 1, 2)]},
        {"levels": [level(0, 1, 2)]},
        {"levels": [level(31, 1, 2)]},
        {"levels": [level(3, -1, 2)]},
        {"levels": [level(3, 1, -2)]},
        {"levels": [level(3, 1, 2, area=0)]},
        {"levels": [level(3, 1, 2, equipment=-0.1)]},
        {"levels": [level(3, 1, 2, partitions=-0.1)]},
        {"levels": [level(3, 1, float("nan"))]},
        {"levels": [level(3, 1, float("inf"))]},
        {"levels": [level(3, 0, 1, equipment=0)]},  # Roof live alone creates no seismic weight.
    ],
)
def test_invalid_and_unsupported_inputs_refused(change):
    with pytest.raises(InputOutOfRange):
        service.run_seismic_weight(iitgn_example() | change)


def test_form_requires_all_explicit_cells_and_roundtrips():
    reference, rows = service.seismic_weight_fields_from_input(iitgn_example())
    parsed = service.parse_seismic_weight_fields(reference, rows, True)
    assert parsed == seismic_weight.validate_input(iitgn_example())
    for invalid_rows in ([], [["1"] * 5], [["1", "2", "", "4", "5", "6"]], [["nan"] * 6]):
        with pytest.raises(InputOutOfRange):
            service.parse_seismic_weight_fields(reference, invalid_rows, True)
    with pytest.raises(InputOutOfRange):
        service.parse_seismic_weight_fields(reference, rows, False)


def test_missing_code_data_fails_without_inventing_values(catalogue_root):
    inputs = seismic_weight.validate_input(iitgn_example())
    with pytest.raises(MissingCodeValue):
        calculate_seismic_weight(inputs, CodeRegistry.load(catalogue_root))


def test_rehashed_tampering_and_file_roundtrip_are_checked(tmp_path):
    run = service.run_seismic_weight(iitgn_example())
    original = run.model_dump(mode="json")
    for mutate in (
        lambda d: d["result"]["levels"][0].__setitem__("seismic_weight_kn", 1),
        lambda d: d["result"].__setitem__("total_seismic_weight_kn", 100),
        lambda d: d["result"].__setitem__("seismic_analysis_available", True),
        lambda d: d["result"]["inputs"].__setitem__("scope_confirmed", False),
        lambda d: d["result"]["code_usage"]["constants"].pop(),
    ):
        forged = copy.deepcopy(original)
        mutate(forged)
        forged["result_hash"] = content_hash(forged["result"])
        with pytest.raises(InputOutOfRange):
            service.validate_seismic_weight_run(forged)
    path, report = tmp_path / "example.weight.json", tmp_path / "example.txt"
    service.save_seismic_weight_result(path, run)
    service.save_seismic_weight_report(report, run)
    assert service.open_seismic_weight_inputs(path) == service.seismic_weight_fields_from_input(
        iitgn_example()
    )
    assert json.loads(path.read_text(encoding="utf8"))["result_hash"] == run.result_hash
    assert report.read_text(encoding="utf8") == service.seismic_weight_report(run)
    with pytest.raises(FileExistsError):
        service.save_seismic_weight_result(path, run)
    with pytest.raises(FileExistsError):
        service.save_seismic_weight_report(report, run)
