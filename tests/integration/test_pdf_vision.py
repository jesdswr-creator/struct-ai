import json

import pytest

from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError
from tests.pdf_layout_fixtures import sample_pdf
from tools.assistant_fixture import MODEL, MODEL_DIGEST, OllamaProtocolFixture


@pytest.fixture
def page(tmp_path):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(sample_pdf())
    return service.inspect_layout_pdf(path, 1)


@pytest.fixture
def server():
    with OllamaProtocolFixture() as fixture:
        fixture.show["capabilities"] = ["completion", "vision"]
        fixture.reply = {
            "observations": [
                {"category": "column_label", "text": "C1", "location": "upper left"},
                {"category": "dimension_text", "text": "9000 mm", "location": "bottom"},
            ],
            "uncertainties": ["Drawing scale is unknown."],
        }
        yield fixture


def request(server, page, consent=True):
    return service.make_layout_vision_request(server.endpoint, MODEL, MODEL_DIGEST, page, consent)


def test_consent_local_model_bound_observations_and_release(server, page):
    req = request(server, page)
    assert server.requests == []  # no implicit I/O
    packet = service.review_layout_pdf(req)
    assert service.validate_layout_review(packet, req) == packet
    assert [p.exact_text_layer_match for p in packet.review.observations] == [True, False]
    assert not packet.review.model_assertions_verified
    assert not packet.review.building_design_available
    assert [route for _, route, _ in server.requests][-2:] == ["/api/generate", "/api/ps"]
    chats = [body for _, route, body in server.requests if route == "/api/chat"]
    assert len(chats) == 1
    body = chats[0]
    assert body["stream"] is False and body["keep_alive"] == 0 and "tools" not in body
    assert body["messages"][1]["images"] == [page.page.image_jpeg_b64]
    context = json.loads(body["messages"][1]["content"])
    assert context["page"] == 1 and "C1" in context["text_layer_excerpt"]
    assert set(context) == {"page", "text_layer_excerpt"}
    altered = packet.model_dump(mode="json")
    altered["review"]["observations"][0]["exact_text_layer_match"] = False
    altered["review_hash"] = content_hash(altered["review"])
    with pytest.raises(AssistantError):
        service.validate_layout_review(altered, req)


def test_consent_is_strict_and_remote_endpoint_is_refused_without_network(server, page):
    for consent in (False, 1, "true", None):
        with pytest.raises(AssistantError):
            request(server, page, consent)
    with pytest.raises(AssistantError):
        service.make_layout_vision_request(
            "http://example.com:11434", MODEL, MODEL_DIGEST, page, True
        )
    assert not server.requests


@pytest.mark.parametrize("alter", ["text_only", "changed_digest", "remote", "size", "missing"])
def test_model_must_be_local_vision_with_unchanged_digest(server, page, alter):
    req = request(server, page)
    if alter == "text_only":
        server.show["capabilities"] = ["completion"]
    elif alter == "changed_digest":
        server.models[0]["digest"] = "b" * 64
    elif alter == "remote":
        server.show["remote_host"] = "https://example.invalid"
    elif alter == "size":
        server.models[0]["size"] = 9_000_000_000
    else:
        server.models.clear()
    with pytest.raises(AssistantError):
        service.review_layout_pdf(req)
    assert not any(route == "/api/chat" for _, route, _ in server.requests)


@pytest.mark.parametrize(
    "reply",
    [
        {"observations": [], "uncertainties": [], "design": "approved"},
        {
            "observations": [{"category": "design", "text": "safe", "location": ""}],
            "uncertainties": [],
        },
        {
            "observations": [{"category": "column_label", "text": "x" * 301, "location": ""}],
            "uncertainties": [],
        },
        {"observations": [], "uncertainties": [], "tool_calls": [{"name": "design_building"}]},
    ],
)
def test_untrusted_schema_refused_and_model_released(server, page, reply):
    server.reply = reply
    with pytest.raises(AssistantError):
        service.review_layout_pdf(request(server, page))
    assert [route for _, route, _ in server.requests][-2:] == ["/api/generate", "/api/ps"]


def test_changed_model_and_unconfirmed_release_block_observations(server, page):
    def change(_body):
        server.models[0]["digest"] = "b" * 64
        return server.reply

    server.chat = change
    with pytest.raises(AssistantError, match="changed"):
        service.review_layout_pdf(request(server, page))
    assert server.requests[-1][1] == "/api/ps"
    server.chat = None
    server.models[0]["digest"] = MODEL_DIGEST
    server.running = [{"name": MODEL}]
    with pytest.raises(AssistantError, match="release"):
        service.review_layout_pdf(request(server, page))


def test_model_envelope_and_duplicate_json_are_rejected(server, page):
    payload = {
        "model": MODEL,
        "done": True,
        "done_reason": "stop",
        "message": {
            "role": "assistant",
            "content": '{"observations": [], "observations": [], "uncertainties": []}',
        },
    }
    server.overrides["/api/chat"] = (
        200,
        {"Content-Type": "application/json"},
        json.dumps(payload).encode(),
    )
    with pytest.raises(AssistantError):
        service.review_layout_pdf(request(server, page))
    assert server.requests[-1][1] == "/api/ps"


def test_raw_vision_service_and_job_reject_coerced_consent_without_io(server, page):
    """The public raw-request boundaries, not just the request constructor, reject coercion."""
    valid = request(server, page).model_dump(mode="json")
    for consent in (False, 1, "true", None):
        bad = {**valid, "consent": consent}
        with pytest.raises(AssistantError):
            service.review_layout_pdf(bad)
        with pytest.raises(AssistantError):
            service.start_pdf_intake_job("vision", request=bad)
    assert server.requests == []


@pytest.mark.parametrize("fail_at", ["Sending", "Releasing"])
def test_broken_progress_callback_never_skips_model_release(server, page, fail_at):
    req = request(server, page)

    def progress(message):
        if message.startswith(fail_at):
            raise RuntimeError("progress consumer disconnected")

    with pytest.raises(RuntimeError, match="progress consumer"):
        service.review_layout_pdf(req, progress=progress)
    assert [route for _, route, _ in server.requests][-2:] == ["/api/generate", "/api/ps"]
    assert any(route == "/api/chat" for _, route, _ in server.requests) == (fail_at == "Releasing")


def test_progress_and_release_double_failure_preserves_both_error_types(server, page):
    req = request(server, page)
    server.running = [{"name": MODEL}]

    def progress(message):
        if message.startswith("Releasing"):
            raise RuntimeError("progress consumer disconnected")

    with pytest.raises(AssistantError, match="release") as caught:
        service.review_layout_pdf(req, progress=progress)
    assert caught.value.value == {
        "primary_error": "RuntimeError",
        "release_error": "AssistantError",
    }
    assert server.requests[-1][1] == "/api/ps"
