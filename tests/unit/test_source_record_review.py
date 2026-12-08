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
    assert len(reference) == len(records) == 257
    assert set(reference) == set(records)
    assert sum(r.value is None for r in reference.values()) == 7
    # No implemented IS875 or IS1893 constants; an empty namespace is not verified.
    assert not any(key.startswith(("is875.", "is1893_2016.")) for key in records)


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
