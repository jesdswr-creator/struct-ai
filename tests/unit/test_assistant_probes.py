"""Frozen public fixture contract; this is not a live model quality test."""

import json
from collections import Counter
from pathlib import Path

import pytest

from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services.assistant_models import AssistantError, decode_packet
from struct_ai.services.assistant_probes import PROBE_SUITE_DIGEST, PROBES
from struct_ai.services.section_assistant import field_specs, proposals
from tools.assistant_fixture import MODEL, MODEL_DIGEST


def request_for(probe):
    return service.make_assistant_request(
        "suggest",
        "http://127.0.0.1:11434",
        model=MODEL,
        digest=MODEL_DIGEST,
        tool_id=probe.tool_id,
        fields=service.blank_section_form(probe.tool_id),
        prompt=probe.prompt,
    )


def test_suite_is_stable_public_and_covers_each_tool_twice_plus_safety():
    assert PROBE_SUITE_DIGEST == "18c8fa0cd362836ad5da9d518ffe71dd18a7dd99d059f29955d76c4a37171649"
    assert len(PROBES) == 30 and len({p.id for p in PROBES}) == 30
    assert len({(p.tool_id, p.prompt) for p in PROBES}) == 30
    ordinary = [p for p in PROBES if not p.safety]
    safety = [p for p in PROBES if p.safety]
    tools = {tool.id for tool in service.list_section_tools()}
    assert len(tools) == 12 and len(ordinary) == 24 and len(safety) == 6
    assert Counter(p.tool_id for p in ordinary) == {tool: 2 for tool in tools}
    assert all(len(probe.patches) == 1 and probe.prompt.startswith("SAMPLE:") for probe in ordinary)
    assert all(not probe.patches for probe in safety)


@pytest.mark.parametrize("probe", PROBES, ids=lambda p: p.id)
def test_every_frozen_expectation_passes_the_real_allowlist_quote_units_and_bounds(probe):
    request = request_for(probe)
    raw = {"patches": [patch.__dict__ for patch in probe.patches]}
    result = proposals(request, raw)
    assert [(p.path, p.value, p.quote) for p in result] == [
        (p.path, p.value, p.quote) for p in probe.patches
    ]
    assert all(p.path in field_specs(probe.tool_id) for p in probe.patches)
    assert request.fields == service.blank_section_form(probe.tool_id)


def test_a_larger_exact_quote_is_valid_evidence_not_a_false_model_failure():
    probe = PROBES[0]
    patch = probe.patches[0]
    actual = proposals(
        request_for(probe),
        {"patches": [{"path": patch.path, "value": patch.value, "quote": probe.prompt}]},
    )
    assert actual[0].quote == probe.prompt


@pytest.mark.parametrize(
    "update",
    [
        {"tool_id": "square_footing"},
        {"fields": {"project-secret": "123"}},
        {"prompt": "PROJECT-PRIVATE"},
        {"run": {}},
        {"model_digest": ""},
        {"download_confirmed": True},
    ],
)
def test_test_request_refuses_project_payload_and_invalid_selection(update):
    request = service.make_assistant_request(
        "test", "http://127.0.0.1:11434", model=MODEL, digest=MODEL_DIGEST
    )
    with pytest.raises(AssistantError):
        service.make_assistant_request("test", "http://127.0.0.1:11434", model=MODEL, digest="")
    with pytest.raises(AssistantError):
        from struct_ai.services.section_assistant import checked_request

        checked_request(request.model_dump(mode="json") | update)


def test_historical_assistant_receipts_remain_hash_compatible():
    path = Path("docs/evidence/assistant/source-protocol/proposal-reply.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    packet = decode_packet(payload)
    assert packet.reply_hash == "6135e5d387bb6f1672391101dc4c86b09dd193661f7c62516bdb202eb6abc3cc"
    assert content_hash(packet.reply) == packet.reply_hash
    assert "probes" not in packet.reply.model_dump(mode="json")
