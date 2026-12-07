"""Bounded local-assistant transport, never engineering results. Units: bytes/text only."""

from __future__ import annotations

import json
from typing import Annotated, Any, Literal, Self

from pydantic import Field, ValidationError, model_validator

from struct_ai.checks import FrozenModel
from struct_ai.codes.registry import Digest
from struct_ai.exceptions import EngineeringError
from struct_ai.serialization import content_hash

DEFAULT_ENDPOINT = "http://127.0.0.1:11434"
RECOMMENDED_MODEL = "qwen2.5:1.5b-instruct-q4_K_M"
VISION_CANDIDATE_MODEL = "qwen3-vl:2b-instruct-q4_K_M"
MAX_JSON_BYTES = 262_144
MAX_PROMPT_CHARS = 4_000
Action = Literal["connect", "suggest", "explain", "unload", "pull", "test"]
ReviewAction = Literal["connect", "suggest", "explain", "unload", "pull"]
ShortText = Annotated[str, Field(max_length=200)]
FieldText = Annotated[str, Field(max_length=2000)]


class AssistantError(EngineeringError):
    """An operational/proposal refusal, not an IS-code engineering check. Units: context."""


def refusal(message: str, value: Any, limit: str) -> AssistantError:
    """Keep errors copyable without including private prompts or raw model replies. Units: text."""
    return AssistantError(
        message,
        clause="LOCAL ASSISTANT SAFETY CONTRACT (not an IS-code clause)",
        value=value,
        limit=limit,
    )


def strict_object(text: str) -> dict[str, Any]:
    """Reject ambiguity, nonfinite values, excessive depth and non-object JSON. Units: bytes."""

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    def constant(_token: str) -> None:
        raise ValueError("nonfinite JSON value")

    def visit(value: Any, depth: int = 0) -> None:
        if depth > 24:
            raise ValueError("JSON nesting limit")
        if isinstance(value, dict):
            for item in value.values():
                visit(item, depth + 1)
        elif isinstance(value, list):
            for item in value:
                visit(item, depth + 1)
        elif isinstance(value, float):
            import math

            if not math.isfinite(value):
                raise ValueError("nonfinite JSON number")

    try:
        if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_JSON_BYTES:
            raise ValueError("JSON byte limit")
        data = json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
        if not isinstance(data, dict):
            raise ValueError("object required")
        visit(data)
        return data
    except (ValueError, TypeError, UnicodeError, RecursionError) as error:
        raise refusal(
            "Ollama returned invalid or oversized JSON. Nothing was applied.",
            type(error).__name__,
            "one bounded, unambiguous finite JSON object",
        ) from None


class AssistantRequest(FrozenModel):
    """Explicit one-shot request; no chat history, automatic defaults or tools. Units: source."""

    action: Action
    endpoint: Annotated[str, Field(min_length=1, max_length=200)]
    model_name: ShortText
    model_digest: Annotated[str, Field(max_length=64)]
    tool_id: ShortText
    fields: dict[str, FieldText]
    prompt: Annotated[str, Field(max_length=MAX_PROMPT_CHARS)]
    run: dict[str, Any] | None
    download_confirmed: bool


class LocalModel(FrozenModel):
    """
    Observed local metadata and software resource policy, not an accuracy endorsement. Units: B.
    """

    name: ShortText
    digest: Digest
    size_bytes: Annotated[int, Field(ge=0)]
    parameter_size: ShortText
    quantization: ShortText
    usable: bool
    reason: ShortText


class RawPatch(FrozenModel):
    """Untrusted extraction; exact user quote is mandatory. Units: labelled form units."""

    path: Annotated[str, Field(min_length=1, max_length=200)]
    value: Annotated[str, Field(min_length=1, max_length=2000)]
    quote: Annotated[str, Field(min_length=1, max_length=400)]


class RawProposal(FrozenModel):
    """Only field extraction; arbitrary advice and tool calls are not accepted. Units: source."""

    patches: Annotated[tuple[RawPatch, ...], Field(max_length=16)]


class RawReferences(FrozenModel):
    """Model selects existing references only; it cannot write engineering prose. Units: none."""

    references: Annotated[tuple[ShortText, ...], Field(max_length=8)]


class FieldProposal(RawPatch):
    """
    Reviewed extraction includes the unchanged form value for before/after display. Units:
    source.
    """

    before: FieldText


class ProbeOutcome(FrozenModel):
    """One fixed-prompt outcome; a failure is retained, never hidden or retried as success."""

    case_id: Annotated[str, Field(pattern=r"^[a-z0-9_]{1,40}$")]
    tool_id: Annotated[str, Field(pattern=r"^[a-z0-9_]{1,40}$")]
    passed: bool
    seconds: Annotated[float, Field(ge=0, le=900)]
    reason: Annotated[str, Field(max_length=200)]


class _ReplyBase(FrozenModel):
    """Shared display metadata, never an engineering result. Units: source."""

    kind: Literal["LOCAL_ASSISTANT_REVIEW"]
    request_hash: Digest
    model_name: ShortText
    model_digest: Annotated[str, Field(max_length=64)]
    server_version: ShortText
    models: Annotated[tuple[LocalModel, ...], Field(max_length=200)]
    proposals: Annotated[tuple[FieldProposal, ...], Field(max_length=16)]
    references: Annotated[tuple[ShortText, ...], Field(max_length=100)]
    text: Annotated[str, Field(max_length=100_000)]


class AssistantReply(_ReplyBase):
    """Existing review format; remains byte/hash compatible with historical receipts."""

    action: ReviewAction


class AssistantTestReply(_ReplyBase):
    """Separate test format so adding a suite never changes old review content hashes."""

    action: Literal["test"]
    suite_digest: Digest
    probes: Annotated[tuple[ProbeOutcome, ...], Field(max_length=30)]


class AssistantPacket(FrozenModel):
    """Integrity checks corruption, not model truth or engineering compliance. Units: none."""

    reply: AssistantReply | AssistantTestReply
    reply_hash: Digest

    @model_validator(mode="after")
    def intact(self) -> Self:
        """Reject altered process/presentation payloads. Units: none."""
        if content_hash(self.reply) != self.reply_hash:
            raise ValueError("Assistant reply hash mismatch")
        return self


def decode_packet(payload: Any) -> AssistantPacket:
    """Revalidate constructed/mutated models at the service boundary. Units: source."""
    try:
        data = (
            payload.model_dump(mode="json", warnings="error")
            if isinstance(payload, AssistantPacket)
            else payload
        )
        text = json.dumps(data, allow_nan=False)
        strict_object(text)
        return AssistantPacket.model_validate_json(text)
    except (ValueError, TypeError, ValidationError) as error:
        raise refusal(
            "Invalid assistant review packet; nothing was applied.",
            type(error).__name__,
            "an intact bounded assistant packet",
        ) from None
