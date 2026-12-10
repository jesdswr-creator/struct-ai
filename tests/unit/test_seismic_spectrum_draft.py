"""Independent arithmetic, source anchors and refusal checks; not an engineering approval."""

from __future__ import annotations

import copy
import json
import math
from fractions import Fraction

import pytest

from struct_ai.codes.registry import CodeRegistry
from struct_ai.exceptions import InputOutOfRange, MissingCodeValue, ScopeRefusal
from struct_ai.loads.seismic_spectrum import calculate_horizontal_spectrum
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services import seismic_spectrum


def spectrum(**changes):
    return {
        "source_reference": "Synthetic test; not a project or adoption record",
        "method": "RESPONSE_SPECTRUM",
        "soil": "II",
        "zone": "V",
        "importance_factor_i": 1.2,
        "response_factor_r": 5.0,
        "period_x_s": 0.05,
        "period_y_s": 1.0,
        "scope_confirmed": True,
    } | changes


# Independently maintained expected data, sourced from the supplied scan, page 11 (formulae)
# and page 12 (zone table), NOT imported from the implementation or its catalogue.
SOURCE_RECORDS = {
    "spectrum.design_half_factor": (0.5, "1"),
    "spectrum.plateau": (2.5, "1"),
    "spectrum.response_ramp_end": (0.1, "s"),
    "spectrum.response_ramp_intercept": (1.0, "1"),
    "spectrum.response_ramp_slope": (15.0, "1/s"),
    "spectrum.inverse_end": (4.0, "s"),
    "spectrum.soil_i.plateau_end": (0.4, "s"),
    "spectrum.soil_i.inverse_numerator": (1.0, "s"),
    "spectrum.soil_i.long_period": (0.25, "1"),
    "spectrum.soil_ii.plateau_end": (0.55, "s"),
    "spectrum.soil_ii.inverse_numerator": (1.36, "s"),
    "spectrum.soil_ii.long_period": (0.34, "1"),
    "spectrum.soil_iii.plateau_end": (0.67, "s"),
    "spectrum.soil_iii.inverse_numerator": (1.67, "s"),
    "spectrum.soil_iii.long_period": (0.42, "1"),
    "zone.ii": (0.10, "1"),
    "zone.iii": (0.16, "1"),
    "zone.iv": (0.24, "1"),
    "zone.v": (0.36, "1"),
}


def test_scanned_values_units_and_unverified_provenance_are_independent():
    records = {item.identifier: item.data for item in CodeRegistry.load().records}
    for key, (value, units) in SOURCE_RECORDS.items():
        record = records["is1893_2016." + key]
        assert record.value == value and record.units == units
        assert "6.4.2" in record.clause
        assert not record.verified and record.verified_by is None
        assert "b46eca6d221d3dd8" in record.source


def test_hand_fraction_arithmetic_and_exact_unverified_use():
    result = service.run_horizontal_spectrum(spectrum()).result
    assert result.x.branch == "RAMP" and result.y.branch == "INVERSE_PERIOD"
    # Explicit rational calculation, not the production function or lookup.
    expected_x = Fraction(36, 100) * Fraction(1, 2) * Fraction(6, 5) / 5 * Fraction(7, 4)
    expected_y = Fraction(36, 100) * Fraction(1, 2) * Fraction(6, 5) / 5 * Fraction(136, 100)
    assert result.x.sa_over_g == pytest.approx(1.75)
    assert result.y.sa_over_g == pytest.approx(1.36)
    assert result.x.raw_horizontal_coefficient == pytest.approx(float(expected_x))
    assert result.y.raw_horizontal_coefficient == pytest.approx(float(expected_y))
    assert result.zone_factor_z == 0.36
    assert {row.identifier for row in result.code_usage.constants} == {
        "is1893_2016.zone.v",
        "is1893_2016.spectrum.design_half_factor",
        "is1893_2016.spectrum.soil_ii.plateau_end",
        "is1893_2016.spectrum.inverse_end",
        "is1893_2016.spectrum.response_ramp_end",
        "is1893_2016.spectrum.response_ramp_intercept",
        "is1893_2016.spectrum.response_ramp_slope",
        "is1893_2016.spectrum.soil_ii.inverse_numerator",
    }
    assert result.code_usage.warning == "UNVERIFIED CODE CONSTANTS USED: 8"
    assert not any(
        (
            result.seismic_analysis_available,
            result.minimum_shear_applied,
            result.applied_to_frame,
            result.building_design_available,
            result.verified_code_compliance,
        )
    )
    text = service.horizontal_spectrum_report(service.run_horizontal_spectrum(spectrum()))
    assert "NO minimum base shear" in text and "NOT SEISMIC ANALYSIS" in text
    assert "NO minimum applied" in text and result.code_usage.data_digest in text


@pytest.mark.parametrize("method", ["EQUIVALENT_STATIC", "RESPONSE_SPECTRUM"])
@pytest.mark.parametrize(
    "soil,shoulder,numerator,tail",
    [("I", 0.4, 1.0, 0.25), ("II", 0.55, 1.36, 0.34), ("III", 0.67, 1.67, 0.42)],
)
def test_each_soil_both_methods_all_open_branches(method, soil, shoulder, numerator, tail):
    def axis(period):
        return service.run_horizontal_spectrum(
            spectrum(method=method, soil=soil, period_x_s=period, period_y_s=period)
        ).result.x

    short = axis(0.05)
    assert short.branch == ("PLATEAU" if method == "EQUIVALENT_STATIC" else "RAMP")
    assert short.sa_over_g == pytest.approx(2.5 if method == "EQUIVALENT_STATIC" else 1.75)
    assert axis(math.nextafter(shoulder, -math.inf)).sa_over_g == pytest.approx(2.5)
    assert axis(math.nextafter(shoulder, math.inf)).sa_over_g == pytest.approx(
        numerator / math.nextafter(shoulder, math.inf)
    )
    assert axis(1.0).sa_over_g == pytest.approx(numerator)
    assert axis(math.nextafter(4.0, -math.inf)).sa_over_g == pytest.approx(
        numerator / math.nextafter(4.0, -math.inf)
    )
    assert axis(math.nextafter(4.0, math.inf)).sa_over_g == pytest.approx(tail)
    assert axis(8.0).sa_over_g == pytest.approx(tail)
    for period in (shoulder, 4.0):
        with pytest.raises(ScopeRefusal, match="boundary"):
            axis(period)


def test_ramp_breakpoint_and_published_rounding_discontinuities_are_not_smoothed():
    def at(soil, period, method="RESPONSE_SPECTRUM"):
        return service.run_horizontal_spectrum(
            spectrum(soil=soil, method=method, period_x_s=period, period_y_s=1.0)
        ).result.x

    with pytest.raises(ScopeRefusal, match="boundary"):
        at("I", 0.1)
    assert at("I", math.nextafter(0.1, 0)).branch == "RAMP"
    assert at("I", math.nextafter(0.1, 1)).branch == "PLATEAU"
    assert at("I", 0.1, "EQUIVALENT_STATIC").sa_over_g == 2.5  # no static ramp
    # The printed medium/soft formulas are not exactly continuous; preserve both sides.
    assert at("II", math.nextafter(0.55, 0)).sa_over_g == 2.5
    assert at("II", math.nextafter(0.55, 1)).sa_over_g < 2.48
    assert at("III", math.nextafter(4, 0)).sa_over_g < 0.418
    assert at("III", math.nextafter(4, 5)).sa_over_g == 0.42


@pytest.mark.parametrize("zone,z", [("II", 0.1), ("III", 0.16), ("IV", 0.24), ("V", 0.36)])
def test_every_zone_and_intensity_scaling(zone, z):
    result = service.run_horizontal_spectrum(
        spectrum(zone=zone, method="EQUIVALENT_STATIC", period_x_s=0.05, period_y_s=0.2)
    ).result
    assert result.zone_factor_z == z
    assert result.x.sa_over_g == result.y.sa_over_g == 2.5
    assert result.x.raw_horizontal_coefficient == pytest.approx(z * 0.5 * 1.2 / 5 * 2.5)
    assert not any("ramp" in r.identifier for r in result.code_usage.constants)


@pytest.mark.parametrize(
    "change",
    [
        {"scope_confirmed": False},
        {"scope_confirmed": 1},
        {"source_reference": " "},
        {"source_reference": "x" * 501},
        {"method": "AUTOMATIC"},
        {"soil": "UNKNOWN"},
        {"zone": "I"},
        {"importance_factor_i": 0},
        {"response_factor_r": -1},
        {"response_factor_r": 21},
        {"period_x_s": 0},
        {"period_y_s": 101},
        {"period_x_s": float("nan")},
        {"period_y_s": float("inf")},
        {"period_y_s": True},
        {"unexpected": 5},
    ],
)
def test_invalid_scope_or_inputs_refuse(change):
    with pytest.raises(InputOutOfRange):
        service.run_horizontal_spectrum(spectrum(**change))


def test_user_must_supply_both_periods_and_all_explicit_fields():
    data = spectrum()
    for key in data:
        incomplete = dict(data)
        del incomplete[key]
        with pytest.raises(InputOutOfRange):
            service.run_horizontal_spectrum(incomplete)
    fields = service.horizontal_spectrum_fields_from_input(data)
    assert service.parse_horizontal_spectrum_fields(
        fields, True
    ) == seismic_spectrum.validate_input(data)
    for invalid in (
        {},
        fields | {"soil": ""},
        fields | {"period_x_s": "nan"},
        fields | {"extra": "x"},
    ):
        with pytest.raises(InputOutOfRange):
            service.parse_horizontal_spectrum_fields(invalid, True)
    with pytest.raises(InputOutOfRange):
        service.parse_horizontal_spectrum_fields(fields, False)


def test_missing_code_records_fail_without_inventing_values(catalogue_root):
    inputs = seismic_spectrum.validate_input(spectrum())
    with pytest.raises(MissingCodeValue):
        calculate_horizontal_spectrum(inputs, CodeRegistry.load(catalogue_root))


def test_rehashed_tampering_and_new_only_files(tmp_path):
    run = service.run_horizontal_spectrum(spectrum())
    original = run.model_dump(mode="json")
    for mutate in (
        lambda d: d["result"]["x"].__setitem__("sa_over_g", 9),
        lambda d: d["result"]["y"].__setitem__("branch", "PLATEAU"),
        lambda d: d["result"]["inputs"].__setitem__("period_y_s", 0.55),
        lambda d: d["result"].__setitem__("minimum_shear_applied", True),
        lambda d: d["result"]["inputs"].__setitem__("scope_confirmed", False),
        lambda d: d["result"]["code_usage"]["constants"].pop(),
    ):
        forged = copy.deepcopy(original)
        mutate(forged)
        forged["result_hash"] = content_hash(forged["result"])
        with pytest.raises(InputOutOfRange):
            service.validate_horizontal_spectrum_run(forged)
    path, report = tmp_path / "test.spectrum.json", tmp_path / "report.txt"
    service.save_horizontal_spectrum_result(path, run)
    service.save_horizontal_spectrum_report(report, run)
    assert service.open_horizontal_spectrum_inputs(
        path
    ) == service.horizontal_spectrum_fields_from_input(spectrum())
    assert json.loads(path.read_text(encoding="utf8"))["result_hash"] == run.result_hash
    assert report.read_text(encoding="utf8") == service.horizontal_spectrum_report(run)
    with pytest.raises(FileExistsError):
        service.save_horizontal_spectrum_result(path, run)
    with pytest.raises(FileExistsError):
        service.save_horizontal_spectrum_report(report, run)
