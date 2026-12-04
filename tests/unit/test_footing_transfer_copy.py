"""An explicit candidate-to-draft copy is never a design or acknowledgement."""

import copy

import pytest

from struct_ai.exceptions import InputOutOfRange, ScopeRefusal
from struct_ai.services import engine_service as service


def pad(fields=None):
    fields = fields or service.load_section_sample("square_footing", "SAMPLE_square_footing")
    return service.run_section_form("square_footing", fields)


def test_copy_only_returned_candidate_and_explicit_source_facts_never_acknowledgements():
    run = pad()
    assert run.result.status == "DRAFT_FOOTING_SUBCHECKS_PASS"
    expected = {
        "column.width_x_mm": "400.0",
        "column.depth_y_mm": "400.0",
        "column.factored_compression_kn": "2250.0",
        "column.reaction_reference": run.result.inputs.column.reaction_reference,
        "pad.concrete_grade": "M20",
        "pad.square_width_mm": "2600.0",
        "pad.thickness_mm": "610.0",
        "pad.bottom_cover_mm": "50.0",
    }
    copied = service.transfer_draft_from_footing(run)
    assert {key: value for key, value in copied.items() if value} == expected
    assert set(copied) == set(service.blank_section_form("footing_transfer"))
    assert not copied["acknowledge_unverified"]
    assert not copied["straight_continuous_axial_scope_confirmed"]
    assert not copied["column.concrete_grade"]
    assert all(not copied[key] for key in copied if key.startswith("bars."))
    assert not copied["external_drawing_reference"]
    with pytest.raises(InputOutOfRange):
        service.validate_section_form("footing_transfer", copied)
    assert service.transfer_draft_from_footing(run.model_dump(mode="json")) == copied


def test_copy_refuses_failed_wrong_kind_and_tampered_pad():
    fields = service.load_section_sample("square_footing", "SAMPLE_square_footing")
    fields["provision.available_square_width_mm"] = "2500"
    failed = pad(fields)
    assert failed.result.status == "REVISE_SECTION" and failed.result.layout is None
    with pytest.raises(ScopeRefusal, match="passing pad"):
        service.transfer_draft_from_footing(failed)
    beam_fields = service.load_section_sample("flexure_design", "SAMPLE_beam_rectangular")
    beam = service.run_section_form("flexure_design", beam_fields)
    with pytest.raises(ScopeRefusal):
        service.transfer_draft_from_footing(beam)
    tampered = copy.deepcopy(pad().model_dump(mode="json"))
    tampered["result"]["layout"]["square_width_mm"] = 9999
    with pytest.raises(InputOutOfRange):
        service.transfer_draft_from_footing(tampered)
