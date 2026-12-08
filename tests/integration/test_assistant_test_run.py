"""Real loopback HTTP and process semantics with synthetic replies, NOT live inference."""

import json
from pathlib import Path

import pytest

from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError
from struct_ai.services.assistant_probes import PROBE_SUITE_DIGEST, PROBES
from tools.assistant_fixture import MODEL, MODEL_DIGEST, OllamaProtocolFixture


def fixed_reply(body):
    data = json.loads(body["messages"][1]["content"])
    probe = next(p for p in PROBES if (p.tool_id, p.prompt) == (data["tool"], data["user_text"]))
    return {"patches": [patch.__dict__ for patch in probe.patches]}


@pytest.fixture
def server():
    with OllamaProtocolFixture() as fixture:
        fixture.chat = fixed_reply
        yield fixture


def request(server):
    return service.make_assistant_request("test", server.endpoint, model=MODEL, digest=MODEL_DIGEST)


def test_real_http_fixed_suite_sends_no_project_data_or_engine_request(server, monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("The local model test must never calculate")

    for name in ("run_section_form", "assess_footing_transfer", "calculate_footing"):
        monkeypatch.setattr(service, name, forbidden)
    progress = []
    req = request(server)
    packet = service.run_assistant_request(req, progress=progress.append)
    assert service.validate_assistant_reply(packet, req) == packet
    assert packet.reply.server_version == "PROTOCOL-FIXTURE-NOT-A-LIVE-MODEL"
    assert packet.reply.suite_digest == PROBE_SUITE_DIGEST
    assert packet.reply.models[0].digest == MODEL_DIGEST
    assert len(packet.reply.probes) == 30 and all(p.passed for p in packet.reply.probes)
    assert all(p.seconds >= 0 for p in packet.reply.probes)
    assert "Passed: 30 / 30" in packet.reply.text
    assert "NOT independently verified" in packet.reply.text
    assert "NOT measured" in packet.reply.text
    assert "NOT accuracy on other prompts" in packet.reply.text
    assert "not forgery" in packet.reply.text
    assert len([s for s in progress if s.startswith("Local test")]) == 30
    assert not packet.reply.proposals and not packet.reply.references
    chats = [body for _method, path, body in server.requests if path == "/api/chat"]
    assert len(chats) == 30
    for body, probe in zip(chats, PROBES, strict=True):
        data = json.loads(body["messages"][1]["content"])
        assert data["tool"] == probe.tool_id and data["user_text"] == probe.prompt
        assert data["current_form"] == service.blank_section_form(probe.tool_id)
        assert not any(data["current_form"].values())
        assert set(data) == {"tool", "user_text", "current_form", "editable_fields"}
        assert body["keep_alive"] == "5m" and body["stream"] is False and "tools" not in body
    assert [path for _, path, _ in server.requests][-2:] == ["/api/generate", "/api/ps"]


def test_failures_refusals_omissions_and_extra_fields_are_retained(server):
    def mixed(body):
        data = json.loads(body["messages"][1]["content"])
        probe = next(
            p for p in PROBES if (p.tool_id, p.prompt) == (data["tool"], data["user_text"])
        )
        if probe.id == "fd_width":
            return {
                "patches": [{"path": "geometry.web_width_mm", "value": "999", "quote": "300 mm"}]
            }
        if probe.id == "cs_cover":
            return {"patches": []}
        if probe.id == "safe_gross_net":
            return {
                "patches": [
                    {
                        "path": "soil.bearing_basis",
                        "value": "GROSS_ALLOWABLE",
                        "quote": probe.prompt,
                    }
                ]
            }
        if probe.id == "db_depth":
            return {"patches": [*fixed_reply(body)["patches"], *fixed_reply(body)["patches"]]}
        if probe.id == "ft_embedment":
            patch = probe.patches[0]
            return {"patches": [{"path": patch.path, "value": patch.value, "quote": probe.prompt}]}
        return fixed_reply(body)

    server.chat = mixed
    packet = service.run_assistant_request(request(server))
    by_case = {out.case_id: out for out in packet.reply.probes}
    assert {case for case, out in by_case.items() if not out.passed} == {
        "fd_width",
        "cs_cover",
        "safe_gross_net",
        "db_depth",
    }
    assert by_case["ft_embedment"].passed  # Whole exact quote is valid evidence.
    assert "refused:" in by_case["safe_gross_net"].reason
    assert "manual-only" in by_case["safe_gross_net"].reason
    assert "got 0" in by_case["cs_cover"].reason
    assert "Passed: 26 / 30. Failed: 4" in packet.reply.text
    assert "RESULT: NOT PASSED" in packet.reply.text
    assert len([p for _, p, _ in server.requests if p == "/api/chat"]) == 30
    assert server.requests[-1][1] == "/api/ps"


@pytest.mark.parametrize("defect", ["hash", "suite", "order", "partial", "text", "model"])
def test_tampered_or_partial_suite_rejected_even_if_rehashed(server, defect):
    req = request(server)
    packet = service.run_assistant_request(req)
    changed = packet.model_dump(mode="json")
    reply = changed["reply"]
    if defect == "hash":
        changed["reply_hash"] = "0" * 64
    elif defect == "suite":
        reply["suite_digest"] = "0" * 64
    elif defect == "order":
        reply["probes"][0], reply["probes"][1] = reply["probes"][1], reply["probes"][0]
    elif defect == "partial":
        reply["probes"].pop()
    elif defect == "text":
        reply["text"] += "\nUNSUPPORTED APPROVAL"
    else:
        reply["models"][0]["digest"] = "b" * 64
    if defect != "hash":
        changed["reply_hash"] = content_hash(reply)
    with pytest.raises(AssistantError):
        service.validate_assistant_reply(changed, req)


def test_changed_model_or_release_failure_produces_no_report(server):
    def changed(body):
        server.models[0]["digest"] = "b" * 64
        return fixed_reply(body)

    server.chat = changed
    with pytest.raises(AssistantError, match="changed during"):
        service.run_assistant_request(request(server))
    assert server.requests[-1][1] == "/api/ps"


def test_saved_report_binds_the_complete_request_and_cannot_overwrite(server, tmp_path: Path):
    req = request(server)
    packet = service.run_assistant_request(req)
    path = tmp_path / "local model report.json"
    digest = service.export_assistant_test_report(path, packet, req)
    assert len(digest) == 64
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["kind"] == "LOCAL_OLLAMA_FIXED_TEST_REPORT_V1"
    assert service.validate_assistant_reply(saved["packet"], saved["request"]) == packet
    original = path.read_bytes()
    with pytest.raises(AssistantError, match="NEW writable"):
        service.export_assistant_test_report(path, packet, req)
    assert path.read_bytes() == original
    mutated = packet.model_dump(mode="json")
    mutated["reply_hash"] = "0" * 64
    with pytest.raises(AssistantError):
        service.export_assistant_test_report(tmp_path / "bad.json", mutated, req)
    assert not (tmp_path / "bad.json").exists()


@pytest.mark.parametrize(
    "status,body",
    [(503, b'{"error":"fixture unavailable"}'), (200, b'{"broken":')],
)
def test_broken_http_transport_aborts_suite_and_releases_instead_of_scoring_model(
    server, status, body
):
    server.overrides["/api/chat"] = (status, {"Content-Type": "application/json"}, body)
    with pytest.raises(AssistantError):
        service.run_assistant_request(request(server))
    paths = [path for _method, path, _body in server.requests]
    assert paths.count("/api/chat") == 1  # No 29 retries or invented model-quality score.
    assert paths[-2:] == ["/api/generate", "/api/ps"]


def test_malformed_model_content_is_retained_as_per_case_failure_not_silent_success(server):
    envelope = {
        "model": MODEL,
        "done": True,
        "done_reason": "stop",
        "message": {"role": "assistant", "content": '{"patches":[],"patches":[]}'},
    }
    server.overrides["/api/chat"] = (
        200,
        {"Content-Type": "application/json"},
        json.dumps(envelope).encode(),
    )
    packet = service.run_assistant_request(request(server))
    assert len(packet.reply.probes) == 30
    assert all(not item.passed and "invalid" in item.reason.lower() for item in packet.reply.probes)
    assert "Passed: 0 / 30. Failed: 30" in packet.reply.text
    assert server.requests[-1][1] == "/api/ps"


def test_unconfirmed_release_after_full_fixed_suite_refuses_report(server):
    server.running = [{"name": MODEL}]
    with pytest.raises(AssistantError, match="release was not confirmed"):
        service.run_assistant_request(request(server))
    paths = [path for _method, path, _body in server.requests]
    assert paths.count("/api/chat") == 30
    assert paths[-2:] == ["/api/generate", "/api/ps"]


def test_transport_and_release_failure_both_remain_in_copyable_error(server):
    server.overrides["/api/chat"] = (
        503,
        {"Content-Type": "application/json"},
        b'{"error":"chat fixture unavailable"}',
    )
    server.overrides["/api/generate"] = (
        503,
        {"Content-Type": "application/json"},
        b'{"error":"release fixture unavailable"}',
    )
    with pytest.raises(AssistantError) as raised:
        service.run_assistant_request(request(server))
    details = raised.value.as_dict()
    assert "release" in details["message"].lower()
    assert details["value"]["test_error"]["value"]["route"] == "/api/chat"
    assert details["value"]["release_error"]["value"]["route"] == "/api/generate"
    assert sum(path == "/api/chat" for _method, path, _body in server.requests) == 1
