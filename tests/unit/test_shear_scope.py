"""The ordinary-beam teaching check must not silently stand in for other shear scopes."""

import json

import pytest

from struct_ai.codes.registry import CodeRegistry
from struct_ai.design.beam_check_models import LegacyBeamShearTorsionInput
from struct_ai.design.beam_checks import calculate_beam_checks
from struct_ai.exceptions import InputOutOfRange, ScopeRefusal
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError
from struct_ai.services.section_assistant import field_guide, field_specs, proposals
from tests.component_reference import cover_request, shear_request, torsion_request
from tools.assistant_fixture import MODEL, MODEL_DIGEST


@pytest.mark.parametrize(
    "role",
    ["FRAME_BEAM", "SOLID_SLAB_OR_SLAB_STRIP", "SHEAR_WALL_COUPLING_BEAM", "OTHER_OR_UNKNOWN"],
)
@pytest.mark.parametrize("actions", ["NON_SEISMIC_ONLY", "INCLUDES_EARTHQUAKE", "UNKNOWN"])
def test_only_explicit_frame_beam_and_non_earthquake_actions_can_run(role, actions):
    request = shear_request() | {"member_role": role, "action_scope": actions}
    if role == "FRAME_BEAM" and actions == "NON_SEISMIC_ONLY":
        run = service.assess_beam_checks(request)
        assert run.result.analysis_revision == "beam-shear-scope-draft-v2"
        assert run.result.inputs.member_role == role
        assert run.result.inputs.action_scope == actions
        assert "NOT independently verified" in " ".join(run.result.limitations)
        assert "still require seismic/system detailing" in " ".join(run.result.limitations)
        assert "earthquake actions" in service.beam_checks_report(run)
    else:
        with pytest.raises(ScopeRefusal) as caught:
            service.assess_beam_checks(request)
        assert caught.value.value == {"member_role": role, "action_scope": actions}
        assert "no shear result was produced" in str(caught.value)


@pytest.mark.parametrize("factory", [shear_request, torsion_request])
@pytest.mark.parametrize("field", ["member_role", "action_scope"])
@pytest.mark.parametrize("bad", [None, "", True, "UNLISTED"])
def test_absent_or_invalid_declarations_are_not_defaulted_or_coerced(factory, field, bad):
    request = factory()
    del request[field]
    with pytest.raises(InputOutOfRange):
        service.assess_beam_checks(request)
    request[field] = bad
    with pytest.raises(InputOutOfRange):
        service.assess_beam_checks(request)


def test_legacy_model_is_history_only_even_with_direct_calculation_call():
    payload = shear_request()
    del payload["member_role"]
    del payload["action_scope"]
    historical = LegacyBeamShearTorsionInput.model_validate(payload)
    with pytest.raises(InputOutOfRange):
        service.assess_beam_checks(historical)
    with pytest.raises(TypeError, match="Unsupported component request"):
        calculate_beam_checks(historical, CodeRegistry.load())
    with pytest.raises(InputOutOfRange):
        service.run_beam_checks_json(json.dumps(payload))


@pytest.mark.parametrize("alteration", ["role", "actions", "missing", "wrong_revision"])
def test_scope_and_revision_remain_bound_even_if_payload_is_rehashed(alteration):
    raw = service.assess_beam_checks(shear_request()).model_dump(mode="json")
    if alteration == "role":
        raw["result"]["inputs"]["member_role"] = "SOLID_SLAB_OR_SLAB_STRIP"
    elif alteration == "actions":
        raw["result"]["inputs"]["action_scope"] = "INCLUDES_EARTHQUAKE"
    elif alteration == "missing":
        del raw["result"]["inputs"]["member_role"]
    else:
        raw["result"]["analysis_revision"] = "beam-checks-draft-v1"
    raw["result_hash"] = content_hash(raw["result"])
    with pytest.raises(InputOutOfRange):
        service.validate_section_run(raw)


def test_other_component_operations_retain_their_original_revision():
    assert (
        service.assess_beam_checks(cover_request()).result.analysis_revision
        == "beam-checks-draft-v1"
    )


@pytest.mark.parametrize(
    "field,value", [("member_role", "FRAME_BEAM"), ("action_scope", "NON_SEISMIC_ONLY")]
)
def test_ai_cannot_set_the_new_classifications_even_if_the_user_quotes_them(field, value):
    assert field not in field_specs("shear_torsion")
    assert "manual-only" in field_guide("shear_torsion")
    request = service.make_assistant_request(
        "suggest",
        "http://127.0.0.1:11434",
        model=MODEL,
        digest=MODEL_DIGEST,
        tool_id="shear_torsion",
        fields=service.blank_section_form("shear_torsion"),
        prompt=value,
    )
    with pytest.raises(AssistantError, match="manual-only"):
        proposals(request, {"patches": [{"path": field, "value": value, "quote": value}]})
