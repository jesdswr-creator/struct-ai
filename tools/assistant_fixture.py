"""Explicit HTTP PROTOCOL FIXTURE, not Ollama or a language model. Units: test bytes/seconds.

Used by integration tests and the source/frozen smoke runner only. Never normal application
startup. Replies are prescribed test data; a green fixture run is NOT live-model evidence.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MODEL = "qwen2.5:1.5b-instruct-q4_K_M"
MODEL_DIGEST = "a" * 64


def model_record() -> dict[str, Any]:
    """Return clearly synthetic local model metadata; no weights exist here. Units: bytes."""
    return {
        "name": MODEL,
        "model": MODEL,
        "size": 986_000_000,
        "digest": MODEL_DIGEST,
        "details": {"format": "gguf", "parameter_size": "1.5B", "quantization_level": "Q4_K_M"},
    }


class OllamaProtocolFixture:
    """
    Real loopback HTTP with prescribed responses, independent of production validation. Units:
    s.
    """

    def __init__(self) -> None:
        """
        Listen on an ephemeral loopback port; no external network or automatic inference. Units:
        port.
        """
        self.requests: list[tuple[str, str, Any]] = []
        self.models = [model_record()]
        self.show = {"capabilities": ["completion"], "details": self.models[0]["details"]}
        self.reply: dict[str, Any] = {"patches": []}
        self.chat: Callable[[dict[str, Any]], Any] | None = None
        self.overrides: dict[str, tuple[int, dict[str, str], bytes]] = {}
        self.running: list[dict[str, Any]] = []
        self.chat_started = threading.Event()
        self.hold_chat = False
        self.resume = threading.Event()
        self.release_started = threading.Event()
        self.slow_release_headers = False
        self.resume_release = threading.Event()
        self.pull_lines = [
            {"status": "pulling test layer", "total": 100, "completed": 50},
            {"status": "success"},
        ]
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, _format: str, *_args: Any) -> None:
                pass  # Test-only HTTP access logs contain no useful independent evidence.

            def do_GET(self) -> None:
                self.respond("GET")

            def do_POST(self) -> None:
                self.respond("POST")

            def respond(self, method: str) -> None:
                count = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(count)) if count else None
                fixture.requests.append((method, self.path, body))
                status, headers = 200, {"Content-Type": "application/json"}
                if self.path in fixture.overrides:
                    status, headers, data = fixture.overrides[self.path]
                else:
                    if self.path == "/api/version":
                        value = {"version": "PROTOCOL-FIXTURE-NOT-A-LIVE-MODEL"}
                    elif self.path == "/api/tags":
                        value = {"models": fixture.models}
                    elif self.path == "/api/show":
                        value = fixture.show
                    elif self.path == "/api/ps":
                        value = {"models": fixture.running}
                    elif self.path == "/api/generate":
                        fixture.release_started.set()
                        value = {"done": True, "done_reason": "unload", "model": MODEL}
                    elif self.path == "/api/chat":
                        fixture.chat_started.set()
                        if fixture.hold_chat:
                            fixture.resume.wait(30)
                        reply = fixture.chat(body) if fixture.chat is not None else fixture.reply
                        value = {
                            "model": body["model"],
                            "done": True,
                            "done_reason": "stop",
                            "message": {"role": "assistant", "content": json.dumps(reply)},
                        }
                    elif self.path == "/api/pull":
                        value = None
                        headers = {"Content-Type": "application/x-ndjson"}
                    else:
                        status, value = 404, {"error": "unknown fixture route"}
                    data = (
                        b"".join((json.dumps(item) + "\n").encode() for item in fixture.pull_lines)
                        if self.path == "/api/pull"
                        else json.dumps(value).encode()
                    )
                try:
                    if self.path == "/api/generate" and fixture.slow_release_headers:
                        # Each byte arrives inside the socket timeout, but the header never
                        # finishes. Only a real wall-clock/process bound stops this case.
                        self.wfile.write(b"HTTP/1.1 200 OK\r\nX-Protocol-Fixture: ")
                        self.wfile.flush()
                        while not fixture.resume_release.wait(0.02):
                            self.wfile.write(b"x")
                            self.wfile.flush()
                        return
                    self.send_response(status)
                    for key, value in headers.items():
                        self.send_header(key, value)
                    if "Content-Length" not in headers:
                        self.send_header("Content-Length", str(len(data)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    # Cancellation tests deliberately close a real client socket.
                    return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.endpoint = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.02},
            daemon=True,
            name="Ollama protocol fixture (NOT a model)",
        )

    def __enter__(self) -> OllamaProtocolFixture:
        self.thread.start()
        return self

    def __exit__(self, *_args: Any) -> None:
        self.resume.set()
        self.resume_release.set()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        if self.thread.is_alive():
            raise RuntimeError("Protocol fixture did not stop")
