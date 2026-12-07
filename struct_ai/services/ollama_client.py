"""Loopback-only Ollama HTTP; no SDK, proxy, redirect, shell or model imports. Units: bytes/s."""

from __future__ import annotations

import http.client
import json
import re
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

from struct_ai.services.assistant_models import (
    MAX_JSON_BYTES,
    RECOMMENDED_MODEL,
    VISION_CANDIDATE_MODEL,
    AssistantError,
    LocalModel,
    refusal,
    strict_object,
)

# Operational resource policy, NOT engineering constants or measured RAM guarantees.
MAX_MODEL_BYTES = 2_400_000_000
MAX_PARAMETERS = 3_500_000_000
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}\Z")
DIGEST = re.compile(r"[a-f0-9]{64}\Z")
PATHS = frozenset(
    {"/api/version", "/api/tags", "/api/show", "/api/chat", "/api/generate", "/api/ps", "/api/pull"}
)


def local_endpoint(value: str) -> str:
    """Allow literal local HTTP only; normalize localhost without DNS. Units: TCP port."""
    try:
        if not isinstance(value, str) or value != value.strip() or any(ord(c) < 33 for c in value):
            raise ValueError("endpoint text")
        url = urlsplit(value)
        if (
            url.scheme != "http"
            or url.hostname not in ("127.0.0.1", "localhost", "::1")
            or url.username is not None
            or url.password is not None
            or url.path not in ("", "/")
            or url.query
            or url.fragment
            or url.port is None
            or not 1 <= url.port <= 65535
        ):
            raise ValueError("endpoint scope")
        host = "[::1]" if url.hostname == "::1" else "127.0.0.1"
        # Reject misleading spelling / encoded hostnames / empty delimiters.
        original_host = "[::1]" if url.hostname == "::1" else url.hostname
        if url.netloc != f"{original_host}:{url.port}":
            raise ValueError("endpoint authority")
        return f"http://{host}:{url.port}"
    except (ValueError, TypeError, AttributeError):
        raise refusal(
            "Use a local Ollama address such as http://127.0.0.1:11434.",
            "invalid endpoint",
            "explicit loopback HTTP host and port; no paths, credentials or proxy",
        ) from None


def model_name(value: str) -> str:
    """Reject paths/control characters and explicit cloud tags. Units: none."""
    if (
        not isinstance(value, str)
        or not MODEL_NAME.fullmatch(value)
        or ".." in value
        or "cloud" in value.lower()
        or "://" in value
    ):
        raise refusal(
            "Choose a locally installed model, not a cloud model or path.",
            "invalid model name",
            "a bounded local Ollama model identifier",
        )
    return value


class OllamaClient:
    """One request-scoped client with a deadline and no persistent session. Units: s/B."""

    def __init__(self, endpoint: str, *, budget_s: float = 160.0) -> None:
        """No network connection is made until a method is explicitly invoked. Units: s."""
        url = urlsplit(local_endpoint(endpoint))
        self.host, self.port = url.hostname, url.port
        self.deadline = time.monotonic() + budget_s

    def _remaining(self, maximum: float) -> float:
        remaining = min(maximum, self.deadline - time.monotonic())
        if remaining <= 0:
            raise refusal(
                "Ollama request timed out. Forms remain available.",
                "deadline",
                "a completed bounded request; retry or use forms",
            )
        return remaining

    def _open(
        self, method: str, path: str, body: dict[str, Any] | None, wait_s: float
    ) -> tuple[http.client.HTTPConnection, http.client.HTTPResponse]:
        if path not in PATHS or method not in ("GET", "POST"):
            raise refusal(
                "Unsupported assistant HTTP operation.", "path/method", "fixed API routes"
            )
        data = None if body is None else json.dumps(body, allow_nan=False).encode("utf-8")
        if data is not None and len(data) > MAX_JSON_BYTES:
            raise refusal(
                "Assistant context is too large; reduce the request.",
                len(data),
                f"at most {MAX_JSON_BYTES} request bytes",
            )
        connection = http.client.HTTPConnection(self.host, self.port, timeout=self._remaining(3.0))
        response = None
        try:
            # HTTPConnection ignores HTTP_PROXY/ALL_PROXY and does not follow redirects.
            connection.connect()
            connection.sock.settimeout(self._remaining(wait_s))
            connection.request(
                method,
                path,
                body=data,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, application/x-ndjson",
                    "Accept-Encoding": "identity",
                    "Connection": "close",
                },
            )
            response = connection.getresponse()
            if response.status != 200:
                message = (
                    (
                        "Ollama could not find this model. Refresh the model list or download "
                        "the recommended model."
                    )
                    if response.status == 404
                    else (
                        "Ollama refused the request. Check the local server; no output was applied."
                    )
                )
                raise refusal(
                    message,
                    {"http_status": response.status, "route": path},
                    "HTTP 200 from the explicit loopback endpoint; redirects are refused",
                )
            if response.getheader("Content-Encoding", "identity") != "identity":
                raise refusal(
                    "Compressed Ollama responses are not supported.", "encoding", "identity"
                )
            if response.getheader("Content-Type", "").split(";", 1)[0].strip() not in (
                "application/json",
                "application/x-ndjson",
            ):
                raise refusal(
                    "Ollama returned an unexpected response format.", "content type", "JSON"
                )
            return connection, response
        except Exception:
            if response is not None:
                response.close()
            connection.close()
            raise

    def json(
        self, method: str, path: str, body: dict[str, Any] | None = None, *, wait_s: float = 5.0
    ) -> dict[str, Any]:
        """Read one capped JSON object; never expose raw server errors as advice. Units: B/s."""
        connection = response = None
        try:
            connection, response = self._open(method, path, body, wait_s)
            length = response.getheader("Content-Length")
            if length is not None and (not length.isdecimal() or int(length) > MAX_JSON_BYTES):
                raise refusal(
                    "Ollama response exceeds the transport bound.",
                    "content length",
                    f"at most {MAX_JSON_BYTES} bytes",
                )
            chunks: list[bytes] = []
            total = 0
            while True:
                self._remaining(wait_s)
                if connection.sock is not None:
                    connection.sock.settimeout(self._remaining(wait_s))
                chunk = response.read1(min(8192, MAX_JSON_BYTES + 1 - total))
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_JSON_BYTES:
                    raise refusal("Ollama response is too large.", total, str(MAX_JSON_BYTES))
                chunks.append(chunk)
            if length is not None and total != int(length):
                raise refusal(
                    "Ollama response was interrupted.", "incomplete body", "complete JSON"
                )
            result = strict_object(b"".join(chunks).decode("utf-8"))
            if "error" in result:
                raise refusal(
                    "Ollama reported a server error. Check its UI/logs and retry.",
                    "server error",
                    "a successful local response",
                )
            return result
        except AssistantError:
            raise
        except (OSError, http.client.HTTPException, UnicodeError, ValueError) as error:
            raise refusal(
                "Ollama is unavailable or the request was interrupted. Start Ollama and Retry; "
                "all section forms work without AI.",
                type(error).__name__,
                "reachable local Ollama server and complete bounded response",
            ) from None
        finally:
            if response is not None:
                response.close()
            if connection is not None:
                connection.close()

    def catalogue(self) -> tuple[str, tuple[LocalModel, ...]]:
        """Inspect installed models without loading a model. Units: model bytes/parameters."""
        version = self.json("GET", "/api/version").get("version")
        models = self.json("GET", "/api/tags").get("models")
        if (
            not isinstance(version, str)
            or not 1 <= len(version) <= 200
            or not isinstance(models, list)
            or len(models) > 200
        ):
            raise refusal(
                "Invalid Ollama version/model catalogue.", "catalogue shape", "bounded metadata"
            )
        result = []
        names: set[str] = set()
        for item in models:
            if not isinstance(item, dict):
                raise refusal("Invalid local model record.", "record", "model metadata")
            name, digest, size = item.get("name"), item.get("digest"), item.get("size")
            details = item.get("details")
            if (
                not isinstance(name, str)
                or not MODEL_NAME.fullmatch(name)
                or name in names
                or not isinstance(digest, str)
                or not DIGEST.fullmatch(digest)
                or type(size) is not int
                or size < 0
                or not isinstance(details, dict)
            ):
                raise refusal(
                    "Invalid or ambiguous local model metadata.",
                    "model record",
                    "name/digest/size/details",
                )
            names.add(name)
            parameters = details.get("parameter_size", "")
            quantization = details.get("quantization_level", "")
            if (
                not isinstance(parameters, str)
                or not isinstance(quantization, str)
                or max(len(parameters), len(quantization)) > 200
            ):
                raise refusal(
                    "Invalid local model resource metadata.", "details", "bounded strings"
                )
            match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)([MB])", parameters)
            count = float(match[1]) * (1e6 if match[2] == "M" else 1e9) if match else 0
            local = (
                "cloud" not in name.lower()
                and not item.get("remote_model")
                and not item.get("remote_host")
                and details.get("format") == "gguf"
            )
            usable = (
                local
                and 0 < size <= MAX_MODEL_BYTES
                and 0 < count <= MAX_PARAMETERS
                and quantization in ("Q4_K_M", "Q4_K_S", "Q4_0", "Q4_1")
            )
            result.append(
                LocalModel(
                    name=name,
                    digest=digest,
                    size_bytes=size,
                    parameter_size=parameters,
                    quantization=quantization,
                    usable=usable,
                    reason="Local Q4 model within software bounds; RAM/accuracy not certified"
                    if usable
                    else (
                        "Requires local GGUF Q4, at most 3.5B parameters and 2.4 GB on disk; "
                        "cloud refused"
                    ),
                )
            )
        return version, tuple(result)

    def selected(
        self, name: str, digest: str, *, require_vision: bool = False
    ) -> tuple[str, LocalModel]:
        """
        Recheck the selected digest and local-only metadata immediately before inference. Units:
        B.
        """
        model_name(name)
        version, models = self.catalogue()
        found = next((item for item in models if item.name == name), None)
        if found is None or not found.usable or found.digest != digest:
            raise refusal(
                (
                    "The selected model is missing, changed or outside the local resource "
                    "policy. Refresh models."
                ),
                "model selection/digest",
                "same installed usable model and exact displayed digest",
            )
        shown = self.json("POST", "/api/show", {"model": name})
        if shown.get("remote_model") or shown.get("remote_host"):
            raise refusal(
                "Remote/cloud-backed models are not permitted.",
                "remote model",
                "local GGUF weights",
            )
        capabilities = shown.get("capabilities")
        if capabilities is not None and (
            not isinstance(capabilities, list) or "completion" not in capabilities
        ):
            raise refusal(
                "This model does not advertise text completion.",
                "capabilities",
                "local completion model",
            )
        if require_vision and (not isinstance(capabilities, list) or "vision" not in capabilities):
            raise refusal(
                "The selected model does not advertise vision. "
                "Choose an installed local vision model.",
                "vision capability",
                "explicitly selected local model advertising vision",
            )
        return version, found

    def release(self, name: str) -> None:
        """
        Request unload and verify the selected name is absent; no global server shutdown. Units:
        none.
        """
        model_name(name)
        response = self.json(
            "POST", "/api/generate", {"model": name, "stream": False, "keep_alive": 0}, wait_s=3.0
        )
        running = self.json("GET", "/api/ps", wait_s=3.0).get("models")
        if (
            response.get("done") is not True
            or not isinstance(running, list)
            or any(
                not isinstance(item, dict) or name in (item.get("name"), item.get("model"))
                for item in running
            )
        ):
            raise refusal(
                "Ollama did not confirm model release. Stop it in Ollama if necessary.",
                "release not confirmed",
                "selected model absent from /api/ps",
            )

    def pull(self, progress: Callable[[str], None], model: str = RECOMMENDED_MODEL) -> None:
        """Download only an explicitly approved fixed candidate. Units: bytes/s."""
        if model not in (RECOMMENDED_MODEL, VISION_CANDIDATE_MODEL):
            raise refusal("Unsupported model download.", "model", "one of the fixed candidates")
        connection = response = None
        try:
            connection, response = self._open(
                "POST", "/api/pull", {"model": model, "stream": True}, 20.0
            )
            lines, success, previous = 0, False, None
            while True:
                self._remaining(30.0)
                if connection.sock is not None:
                    connection.sock.settimeout(self._remaining(30.0))
                raw = response.readline(16_385)
                if not raw:
                    break
                lines += 1
                if len(raw) > 16_384 or lines > 100_000 or success:
                    raise refusal(
                        "Invalid model download stream.",
                        "stream bounds",
                        "bounded complete progress",
                    )
                item = strict_object(raw.decode("utf-8"))
                status = item.get("status")
                if "error" in item or not isinstance(status, str) or len(status) > 200:
                    raise refusal(
                        "Ollama model download failed. Check Ollama and available disk space.",
                        "pull error",
                        "successful download; partial files are owned by Ollama",
                    )
                total, completed = item.get("total"), item.get("completed")
                if "total" in item or "completed" in item:
                    if (
                        type(total) is not int
                        or not 0 <= total <= MAX_MODEL_BYTES
                        or (
                            "completed" in item
                            and (type(completed) is not int or not 0 <= completed <= total)
                        )
                    ):
                        raise refusal(
                            "Download progress exceeds the configured model bounds.",
                            "download size",
                            f"at most {MAX_MODEL_BYTES} bytes per layer",
                        )
                    if "completed" not in item:
                        # Ollama omits this until its first bytes arrive. Do not invent a count.
                        message = (
                            f"Preparing layer: {total:,} bytes; completed count not yet reported"
                        )
                        bucket = "preparing"
                    else:
                        message = f"Downloading approved model: {completed:,} / {total:,} bytes"
                        bucket = (completed * 100 // total) if total else 0
                else:
                    message = "Ollama: " + status
                    bucket = status
                if bucket != previous:
                    progress(message)
                    previous = bucket
                success = status == "success"
            if not success:
                raise refusal(
                    "Model download ended without success; retry in Ollama or use forms.",
                    "incomplete download",
                    "explicit successful terminal event",
                )
        except AssistantError:
            raise
        except (OSError, http.client.HTTPException, UnicodeError, ValueError) as error:
            raise refusal(
                "Model download was interrupted. Forms remain available.",
                type(error).__name__,
                "a completed local Ollama download",
            ) from None
        finally:
            if response is not None:
                response.close()
            if connection is not None:
                connection.close()
