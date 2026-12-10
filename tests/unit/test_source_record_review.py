"""Public transcription and missing-route checks, not professional code verification."""

import pytest

from struct_ai.codes.registry import CodeRegistry
from struct_ai.exceptions import MissingCodeValue
from tests.source_review_oracle import public_reference


@pytest.fixture(scope="module")
def records():
    return {r.identifier: r.data for r in CodeRegistry.load().records}


def test_independent_inventory_has_every_record_exactly_once(records):
    reference = public_reference()
    assert len(reference) == 257
    assert set(reference).issubset(records)
    assert sum(r.value is None for r in reference.values()) == 7
    # The seismic additions have independent numerical and source tests; they are not
    # retroactively included in the historical 257-record comparison.
    assert len(records) == 286
    assert not any(key.startswith("is875.") for key in records)
    assert sum(key.startswith("is1893_2016.") for key in records) == 28
    prior_seismic = {
        "is456_2000.combination.gravity_dead_imposed",
        "is1893_2016.weight.floor.intensity_boundary",
        "is1893_2016.weight.floor.low_fraction",
        "is1893_2016.weight.floor.high_fraction",
        "is1893_2016.weight.roof.imposed_fraction",
        "is1893_2016.weight.partition.minimum_pressure",
        "is1893_2016.combination.eq_with_imposed",
        "is1893_2016.combination.eq_without_imposed",
        "is1893_2016.combination.stabilizing_dead",
        "is1893_2016.combination.secondary_direction",
    }
    spectrum = {
        "is1893_2016.spectrum.design_half_factor",
        "is1893_2016.spectrum.plateau",
        "is1893_2016.spectrum.response_ramp_end",
        "is1893_2016.spectrum.response_ramp_intercept",
        "is1893_2016.spectrum.response_ramp_slope",
        "is1893_2016.spectrum.inverse_end",
        *(
            f"is1893_2016.spectrum.soil_{soil}.{part}"
            for soil in ("i", "ii", "iii")
            for part in ("plateau_end", "inverse_numerator", "long_period")
        ),
        *(f"is1893_2016.zone.{zone}" for zone in ("ii", "iii", "iv", "v")),
    }
    assert len(spectrum) == 19
    assert set(records) - set(reference) == prior_seismic | spectrum


@pytest.mark.parametrize("identifier,expected", public_reference().items(), ids=lambda x: str(x))
def test_each_public_transcription_value_unit_and_clause(records, identifier, expected):
    actual = records[identifier]
    assert actual.value == expected.value
    assert actual.units == expected.units
    assert expected.clause_anchor in actual.clause
    assert (
        "IS 13920:2016" if identifier.startswith("is13920") else "IS 456:2000"
    ) in actual.code_edition
    assert actual.source and actual.verification_note and expected.evidence
    assert not actual.verified and actual.verified_by is None
    if actual.value is None:
        assert "TODO_VERIFY" in actual.verification_note
        registry = CodeRegistry.load()
        with pytest.raises(MissingCodeValue):
            registry.require(identifier, registry.new_tracker(), expected_units=expected.units)
