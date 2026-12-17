"""Independent arithmetic regression only; not proof of seismic method applicability."""

import copy
import math

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services import seismic_arithmetic as seismic


def data(**changes):
    # Bentley's public calculation, supplied directly; Zone V does not establish static eligibility.
    return {
        "source_reference": "Bentley verification example; synthetic test only",
        "zone_factor_z": 0.36,
        "importance_factor_i": 1.2,
        "response_factor_r": 5.0,
        "spectrum_x": 2.5,
        "spectrum_y": 2.5,
        "minimum_horizontal_coefficient": 0.024,
        "heights_m": [3.0, 6.0, 9.0],
        "seismic_weights_kn": [100.0, 100.0, 100.0],
        "scope_confirmed": True,
    } | changes


def test_bentley_published_scalar_arithmetic_and_floor_order():
    run = service.run_seismic_arithmetic(data())
    assert not run.result.seismic_analysis_available
    assert not run.result.verified_code_compliance
    assert not run.result.applied_to_frame
    for axis in (run.result.x, run.result.y):
        assert axis.calculated_coefficient == pytest.approx(0.108)
        assert axis.used_coefficient == pytest.approx(0.108)
        assert axis.total_seismic_weight_kn == 300
        assert axis.positive_base_shear_kn == pytest.approx(32.4)
        assert [f.distribution_fraction for f in axis.levels] == pytest.approx(
            [1 / 14, 4 / 14, 9 / 14]
        )
        assert [f.positive_force_kn for f in axis.levels] == pytest.approx(
            [32.4 / 14, 32.4 * 4 / 14, 32.4 * 9 / 14]
        )
        assert [f.positive_storey_shear_kn for f in axis.levels] == pytest.approx(
            [32.4, 32.4 * 13 / 14, 32.4 * 9 / 14]
        )
        assert axis.positive_base_overturning_kn_m == pytest.approx(32.4 * 108 / 14)
    report = service.seismic_arithmetic_report(run)
    assert "NOT SEISMIC ANALYSIS" in report
    assert "NOT APPLIED TO THE FRAME" in report
    assert "For negative direction reverse ALL signs" in report
    assert "minimum" in report


def test_separate_directions_user_minimum_and_zero_intermediate_weight():
    run = service.run_seismic_arithmetic(
        data(
            spectrum_x=1.0,
            spectrum_y=2.5,
            minimum_horizontal_coefficient=0.08,
            seismic_weights_kn=[100.0, 0.0, 200.0],
        )
    )
    x, y = run.result.x, run.result.y
    assert x.calculated_coefficient == pytest.approx(0.0432)
    assert x.used_coefficient == 0.08
    assert x.positive_base_shear_kn == pytest.approx(24.0)
    assert y.positive_base_shear_kn == pytest.approx(32.4)
    assert x.levels[1].positive_force_kn == 0
    assert x.levels[1].positive_storey_shear_kn == pytest.approx(x.levels[2].positive_force_kn)
    assert math.fsum(i.positive_force_kn for i in x.levels) == pytest.approx(24)


@pytest.mark.parametrize(
    "changes",
    [
        {"scope_confirmed": False},
        {"scope_confirmed": 1},
        {"source_reference": "  "},
        {"source_reference": "x" * 501},
        {"zone_factor_z": 0.0},
        {"response_factor_r": -1.0},
        {"spectrum_y": float("nan")},
        {"minimum_horizontal_coefficient": -0.01},
        {"heights_m": [3.0, 3.0, 9.0]},
        {"heights_m": [6.0, 3.0, 9.0]},
        {"heights_m": [0.0, 3.0, 9.0]},
        {"heights_m": [3.0, 6.0]},
        {"seismic_weights_kn": [0.0, 0.0, 0.0]},
        {"seismic_weights_kn": [1.0, -1.0, 2.0]},
        {"heights_m": [float(i) for i in range(1, 10)], "seismic_weights_kn": [1.0] * 9},
    ],
)
def test_invalid_inputs_fail_without_partial_result(changes):
    with pytest.raises(InputOutOfRange):
        service.run_seismic_arithmetic(data(**changes))


def test_form_roundtrip_no_implicit_zero_or_boolean_alias():
    fields = seismic.format_fields(data())
    assert service.parse_seismic_arithmetic_fields(fields, True) == seismic.validate_input(data())
    with pytest.raises(InputOutOfRange):
        service.parse_seismic_arithmetic_fields(
            fields | {"minimum_horizontal_coefficient": ""}, True
        )
    with pytest.raises(InputOutOfRange):
        service.parse_seismic_arithmetic_fields(fields | {"heights_m": "3,,9"}, True)
    with pytest.raises(InputOutOfRange):
        service.parse_seismic_arithmetic_fields(fields, False)
    with pytest.raises(InputOutOfRange):
        service.parse_seismic_arithmetic_fields(fields | {"extra": "1"}, True)


def test_rehashed_tampering_refused_and_new_only_roundtrip(tmp_path):
    run = service.run_seismic_arithmetic(data())
    original = run.model_dump(mode="json")
    for mutation in (
        lambda d: d["result"]["x"].__setitem__("positive_base_shear_kn", 1.0),
        lambda d: d["result"]["y"]["levels"][0].__setitem__("positive_storey_shear_kn", 1.0),
        lambda d: d["result"].__setitem__("applied_to_frame", True),
        lambda d: d["result"]["inputs"].__setitem__("scope_confirmed", False),
    ):
        forged = copy.deepcopy(original)
        mutation(forged)
        forged["result_hash"] = content_hash(forged["result"])
        with pytest.raises(InputOutOfRange):
            service.validate_seismic_arithmetic_run(forged)
    path, text = tmp_path / "arithmetic.seismic.json", tmp_path / "arithmetic.txt"
    service.save_seismic_arithmetic_result(path, run)
    assert service.open_seismic_arithmetic_inputs(path) == seismic.format_fields(data())
    service.save_seismic_arithmetic_report(text, run)
    assert text.read_text(encoding="utf8") == service.seismic_arithmetic_report(run)
    with pytest.raises(FileExistsError):
        service.save_seismic_arithmetic_result(path, run)
    with pytest.raises(FileExistsError):
        service.save_seismic_arithmetic_report(text, run)


def test_all_eight_full_precision_level_strings_roundtrip_and_keep_bounded_parser():
    values = data(
        heights_m=[i * 0.03 + 0.00123456789012345 for i in range(1, 9)],
        seismic_weights_kn=[i * 1.1234567890123456e-5 for i in range(1, 9)],
    )
    fields = seismic.format_fields(values)
    assert len(fields["heights_m"]) > 160 and len(fields["heights_m"]) <= 320
    assert len(fields["seismic_weights_kn"]) > 160 and len(fields["seismic_weights_kn"]) <= 320
    assert service.parse_seismic_arithmetic_fields(fields, True) == seismic.validate_input(values)
    with pytest.raises(InputOutOfRange):
        service.parse_seismic_arithmetic_fields(fields | {"heights_m": "1" * 321}, True)
    with pytest.raises(InputOutOfRange):
        service.parse_seismic_arithmetic_fields(fields | {"zone_factor_z": "1" * 161}, True)
