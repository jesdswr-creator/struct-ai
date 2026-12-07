import pytest

from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import VISION_CANDIDATE_MODEL, AssistantError
from tools.assistant_fixture import MODEL_DIGEST, OllamaProtocolFixture


def test_fixed_optional_vision_pull_requires_consent_and_checks_capability():
    with OllamaProtocolFixture() as server:
        server.models[0]["name"] = VISION_CANDIDATE_MODEL
        server.models[0]["model"] = VISION_CANDIDATE_MODEL
        server.show["capabilities"] = ["completion", "vision"]
        with pytest.raises(AssistantError):
            service.make_assistant_request("pull", server.endpoint, model=VISION_CANDIDATE_MODEL)
        with pytest.raises(AssistantError):
            service.make_assistant_request(
                "pull", server.endpoint, model="another-model", download_confirmed=True
            )
        assert server.requests == []
        request = service.make_assistant_request(
            "pull", server.endpoint, model=VISION_CANDIDATE_MODEL, download_confirmed=True
        )
        result = service.run_assistant_request(request)
        assert result.reply.models[0].digest == MODEL_DIGEST
        assert server.requests[0][2] == {"model": VISION_CANDIDATE_MODEL, "stream": True}
        assert not any(route == "/api/chat" for _, route, _ in server.requests)
        assert service.validate_assistant_reply(result, request) == result
        server.show["capabilities"] = ["completion"]
        with pytest.raises(AssistantError, match="vision"):
            service.run_assistant_request(request)


def test_vision_candidate_with_out_of_policy_metadata_is_not_accepted():
    with OllamaProtocolFixture() as server:
        server.models[0]["name"] = VISION_CANDIDATE_MODEL
        server.models[0]["size"] = 3_000_000_000
        request = service.make_assistant_request(
            "pull", server.endpoint, model=VISION_CANDIDATE_MODEL, download_confirmed=True
        )
        with pytest.raises(AssistantError, match="metadata"):
            service.run_assistant_request(request)
