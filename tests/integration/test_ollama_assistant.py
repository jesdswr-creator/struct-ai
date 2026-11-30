import json
import multiprocessing
import time

import pytest

from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError
from struct_ai.services.ollama_client import OllamaClient
from tools.assistant_fixture import MODEL, MODEL_DIGEST, OllamaProtocolFixture


@pytest.fixture
def ollama_protocol():
    with OllamaProtocolFixture() as server:
        yield server


def make_request(server, action="suggest"):
    return service.make_assistant_request(
        action,
        server.endpoint,
        model=MODEL,
        digest=MODEL_DIGEST,
        tool_id="flexure_design",
        fields=service.blank_section_form("flexure_design"),
        prompt="Width 300 mm",
    )


def test_connect_is_metadata_only_and_proxy_environment_ignored(ollama_protocol, monkeypatch):
    server = ollama_protocol
    monkeypatch.setenv("HTTP_PROXY", "http://unreachable.invalid:1")
    monkeypatch.setenv("ALL_PROXY", "http://unreachable.invalid:2")
    request = service.make_assistant_request("connect", server.endpoint)
    assert server.requests == []
    packet = service.run_assistant_request(request)
    assert packet.reply.models[0].digest == MODEL_DIGEST
    assert packet.reply.models[0].usable
    assert "PROTOCOL-FIXTURE" in packet.reply.server_version
    assert [item[1] for item in server.requests] == ["/api/version", "/api/tags"]
    assert service.validate_assistant_reply(packet, request) == packet


def test_full_real_http_request_schema_review_and_release(ollama_protocol):
    server = ollama_protocol
    server.reply = {
        "patches": [{"path": "geometry.web_width_mm", "value": "300", "quote": "Width 300 mm"}]
    }
    request = make_request(server)
    stages = []
    packet = service.run_assistant_request(request, progress=stages.append)
    assert packet.reply.proposals[0].value == "300" and stages
    assert service.validate_assistant_reply(packet, request) == packet
    body = next(body for _method, path, body in server.requests if path == "/api/chat")
    assert body["keep_alive"] == 0 and body["stream"] is False
    assert body["format"]["additionalProperties"] is False
    assert body["format"]["$defs"]["RawPatch"]["additionalProperties"] is False
    assert (
        "acknowledge_unverified"
        not in body["format"]["$defs"]["RawPatch"]["properties"]["path"]["enum"]
    )
    assert [path for _, path, _ in server.requests][-2:] == ["/api/generate", "/api/ps"]
    assert all(value == "" for value in request.fields.values())


@pytest.mark.parametrize("status", [301, 302, 307, 401, 404, 500, 503])
def test_server_errors_redirects_never_followed(ollama_protocol, status):
    server = ollama_protocol
    server.overrides["/api/version"] = (
        status,
        {"Content-Type": "application/json", "Location": "https://example.com/steal"},
        b"{}",
    )
    with pytest.raises(AssistantError) as error:
        service.run_assistant_request(service.make_assistant_request("connect", server.endpoint))
    assert error.value.value["http_status"] == status
    assert len(server.requests) == 1


@pytest.mark.parametrize(
    "headers,body",
    [
        ({"Content-Type": "text/html"}, b"<html>not Ollama</html>"),
        ({"Content-Type": "application/json", "Content-Encoding": "gzip"}, b"{}"),
        ({"Content-Type": "application/json", "Content-Length": "99999999"}, b"{}"),
        ({"Content-Type": "application/json", "Content-Length": "20"}, b"{}"),
        ({"Content-Type": "application/json"}, b'{"version":"a","version":"b"}'),
        ({"Content-Type": "application/json"}, b"\xff"),
        ({"Content-Type": "application/json"}, b'{"version":"' + b"x" * 262_144 + b'"}'),
    ],
    ids=[
        "html",
        "compressed",
        "declared_size",
        "truncated",
        "duplicates",
        "invalid_utf8",
        "actual_size",
    ],
)
def test_untrusted_transport_bodies_are_bounded_and_refused(ollama_protocol, headers, body):
    server = ollama_protocol
    server.overrides["/api/version"] = (200, headers, body)
    with pytest.raises(AssistantError):
        service.run_assistant_request(service.make_assistant_request("connect", server.endpoint))


@pytest.mark.parametrize(
    "alter", ["large", "cloud", "parameters", "quantization", "remote", "digest"]
)
def test_model_metadata_policy_prevents_loading_unsafe_or_changed_selection(ollama_protocol, alter):
    server = ollama_protocol
    record = server.models[0]
    if alter == "large":
        record["size"] = 5_000_000_000
    elif alter == "cloud":
        record["name"] = "qwen-cloud"
    elif alter == "parameters":
        record["details"]["parameter_size"] = "8B"
    elif alter == "quantization":
        record["details"]["quantization_level"] = "F16"
    elif alter == "remote":
        server.show["remote_host"] = "https://cloud.example"
    else:
        record["digest"] = "b" * 64
    with pytest.raises(AssistantError):
        service.run_assistant_request(make_request(server))
    assert not any(path == "/api/chat" for _, path, _ in server.requests)


def test_digest_change_during_generation_invalidates_reply_and_releases(ollama_protocol):
    server = ollama_protocol

    def response(_body):
        server.models[0]["digest"] = "b" * 64
        return {"patches": []}

    server.chat = response
    with pytest.raises(AssistantError, match="changed during"):
        service.run_assistant_request(make_request(server))
    assert server.requests[-1][1] == "/api/ps"


@pytest.mark.parametrize(
    "response",
    [
        {"patches": [{"path": "geometry.web_width_mm", "value": "999", "quote": "Width 300 mm"}]},
        {"patches": [], "approval": "safe"},
        {"tool_calls": [{"name": "design_building"}]},
    ],
)
def test_malicious_reply_cannot_write_or_calculate_and_always_releases(ollama_protocol, response):
    server = ollama_protocol
    server.reply = response
    with pytest.raises(AssistantError):
        service.run_assistant_request(make_request(server))
    assert server.requests[-2][1] == "/api/generate"
    assert server.requests[-1][1] == "/api/ps"


@pytest.mark.parametrize("change", ["length", "model", "done", "tool_calls", "raw_json"])
def test_chat_envelope_integrity(ollama_protocol, change):
    server = ollama_protocol
    payload = {
        "model": MODEL,
        "done": True,
        "done_reason": "stop",
        "message": {"role": "assistant", "content": '{"patches":[]}'},
    }
    if change == "length":
        payload["done_reason"] = "length"
    elif change == "model":
        payload["model"] = "another-model"
    elif change == "done":
        payload["done"] = False
    elif change == "tool_calls":
        payload["message"]["tool_calls"] = [{"function": "run"}]
    else:
        payload["message"]["content"] = '{"patches":[],"patches":[]}'
    server.overrides["/api/chat"] = (
        200,
        {"Content-Type": "application/json"},
        json.dumps(payload).encode(),
    )
    with pytest.raises(AssistantError):
        service.run_assistant_request(make_request(server))
    assert server.requests[-1][1] == "/api/ps"


def test_unconfirmed_release_blocks_reply_not_a_silent_success(ollama_protocol):
    server = ollama_protocol
    server.running = [{"name": MODEL}]
    with pytest.raises(AssistantError, match="did not confirm"):
        service.run_assistant_request(make_request(server))


def test_download_requires_explicit_consent_fixed_model_and_complete_success(ollama_protocol):
    server = ollama_protocol
    with pytest.raises(AssistantError):
        service.make_assistant_request("pull", server.endpoint, model=MODEL)
    with pytest.raises(AssistantError):
        service.make_assistant_request(
            "pull", server.endpoint, model="random:70b", download_confirmed=True
        )
    assert not server.requests
    request = service.make_assistant_request(
        "pull", server.endpoint, model=MODEL, download_confirmed=True
    )
    progress = []
    packet = service.run_assistant_request(request, progress=progress.append)
    assert packet.reply.models[0].usable
    assert any("50 / 100" in stage for stage in progress)
    assert server.requests[0][2] == {"model": MODEL, "stream": True}
    assert not any(path == "/api/chat" for _, path, _ in server.requests)
    server.pull_lines = [{"status": "pulling test layer", "completed": 50, "total": 100}]
    with pytest.raises(AssistantError, match="without success"):
        service.run_assistant_request(request)


@pytest.mark.parametrize(
    "lines",
    [
        [{"status": "pulling", "completed": -1, "total": 100}],
        [{"status": "pulling", "completed": 1, "total": 3_000_000_000}],
        [{"error": "secret server text"}],
        [{"status": "success"}, {"status": "another"}],
        [{"status": "s" * 17000}],
    ],
)
def test_invalid_download_stream_is_not_success(ollama_protocol, lines):
    server = ollama_protocol
    server.pull_lines = lines
    request = service.make_assistant_request(
        "pull", server.endpoint, model=MODEL, download_confirmed=True
    )
    with pytest.raises(AssistantError):
        service.run_assistant_request(request)


def collect(job, *, timeout=15):
    end = time.monotonic() + timeout
    events = []
    while not job.finished and time.monotonic() < end:
        events.extend(job.poll())
        if not job.finished:
            time.sleep(0.01)
    assert job.finished, "Real spawned job must terminate within the test deadline"
    return events


def test_real_spawned_assistant_process_returns_bound_packet(ollama_protocol):
    server = ollama_protocol
    request = make_request(server)
    job = service.start_assistant_job(request)
    try:
        events = collect(job)
        assert [event.kind for event in events].count("result") == 1
        assert not any(event.kind == "error" for event in events)
        packet = next(event.run for event in events if event.kind == "result")
        assert service.validate_assistant_reply(packet, request) == packet
        assert not job.needs_release
        assert server.requests[-1][1] == "/api/ps"
    finally:
        job.close()


def test_real_blocked_http_job_cancel_reaps_child_and_publishes_nothing(ollama_protocol):
    server = ollama_protocol
    server.hold_chat = True
    job = service.start_assistant_job(make_request(server))
    try:
        assert server.chat_started.wait(10)
        job.cancel()
        events = collect(job, timeout=5)
        assert [event.kind for event in events] == ["cancelled"]
        assert job.needs_release
        server.resume.set()
        service.release_assistant_model(server.endpoint, MODEL)
        assert server.requests[-1][1] == "/api/ps"
    finally:
        job.close()


def test_socket_deadline_does_not_freeze_on_nonresponding_model(ollama_protocol):
    server = ollama_protocol
    server.hold_chat = True
    client = OllamaClient(server.endpoint, budget_s=0.1)
    started = time.monotonic()
    with pytest.raises(AssistantError):
        client.json("POST", "/api/chat", {"model": MODEL}, wait_s=0.1)
    assert time.monotonic() - started < 2


def test_job_errors_do_not_echo_private_prompt_or_raw_model_advice(ollama_protocol):
    server = ollama_protocol
    server.reply = {"private": "CANARY-PRIVATE-UNSAFE-ADVICE"}
    request = make_request(server).model_copy(update={"prompt": "CANARY-PRIVATE-PROMPT"})
    job = service.start_assistant_job(request)
    try:
        events = collect(job)
        failures = [event for event in events if event.kind == "error"]
        assert len(failures) == 1
        assert "CANARY-PRIVATE" not in str(failures)
    finally:
        job.close()


def test_documented_pull_initial_layer_can_omit_completed_count(ollama_protocol):
    server = ollama_protocol
    server.pull_lines.insert(0, {"status": "pulling layer", "total": 100})
    stages = []
    request = service.make_assistant_request(
        "pull", server.endpoint, model=MODEL, download_confirmed=True
    )
    service.run_assistant_request(request, progress=stages.append)
    assert any("completed count not yet reported" in stage for stage in stages)


def test_cleanup_has_a_real_wall_clock_bound_even_with_dripping_http_headers(ollama_protocol):
    server = ollama_protocol
    server.slow_release_headers = True
    before = {process.pid for process in multiprocessing.active_children()}
    started = time.monotonic()
    with pytest.raises(AssistantError, match="release timed out"):
        service.release_assistant_model(server.endpoint, MODEL)
    assert server.release_started.is_set()
    assert time.monotonic() - started < 6.0
    assert {process.pid for process in multiprocessing.active_children()} <= before
    assert [path for _, path, _ in server.requests] == ["/api/generate"]
