"""Shared real-process transport for service jobs; no engineering or Qt. Units: payload-specific."""

from __future__ import annotations

import json
import math
import multiprocessing as mp
import os
import time
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from multiprocessing.connection import Connection
from queue import Empty, Full, Queue
from threading import Event, Thread
from typing import Any, Literal

from pydantic import BaseModel

from struct_ai.serialization import canonical_json

# Bound each message for all worker types. Larger frame pairs opt in explicitly;
# other workers keep the historical limit. Values are transport bounds, not engineering limits.
DEFAULT_MESSAGE_BYTES = 1_000_000
MAX_MESSAGE_BYTES = 2_000_000


@dataclass(frozen=True)
class ServiceEvent:
    """Service-owned event presented verbatim by GUI/CLI clients. Units: payload-specific."""

    kind: Literal["progress", "result", "error", "cancelled"]
    message: str = ""
    run: BaseModel | None = None
    error: dict[str, Any] | None = None
    technical_details: str = ""


def _rebuild_windows_sender(handle: int) -> Connection:
    """Rebuild a handle already duplicated into this child during Windows spawn."""
    from multiprocessing.connection import PipeConnection

    return PipeConnection(handle, readable=False, writable=True)


class _WindowsSpawnSender:
    """Place the writer in the child, not a parent-owned handle awaiting a steal.

    CPython's regular Windows PipeConnection reducer leaves a duplicated handle
    in the parent until the child unpickles it. Early child termination can leak
    that handle and prevent EOF indefinitely. The spawn Popen already knows how
    to duplicate a handle directly into its child, so the OS closes it if that
    child dies before unpickling. This wrapper is used only during Windows spawn.
    """

    def __init__(self, sender: Connection) -> None:
        self._sender = sender

    def __reduce__(self) -> tuple[Any, tuple[int]]:
        popen = mp.context.get_spawning_popen()
        if popen is None:
            raise RuntimeError("Windows frame sender may only be reduced during process spawn")
        return _rebuild_windows_sender, (popen.duplicate_for_child(self._sender.fileno()),)


class _BoundedPipeReader:
    """Keep a partial pipe message from blocking a deadline supervisor."""

    def __init__(
        self, receiver: Connection, max_message_bytes: int = DEFAULT_MESSAGE_BYTES
    ) -> None:
        self._receiver = receiver
        self._max_message_bytes = max_message_bytes
        self._messages: Queue[bytes | Exception] = Queue(maxsize=16)
        self._stop = Event()
        self.done = Event()
        self._thread = Thread(target=self._read, name="struct_ai bounded pipe reader", daemon=True)
        self._thread.start()

    def _put(self, item: bytes | Exception) -> None:
        while not self._stop.is_set():
            try:
                self._messages.put(item, timeout=0.05)
                return
            except Full:
                pass

    def _read(self) -> None:
        try:
            while not self._stop.is_set():
                try:
                    # A Windows spawn can be killed before claiming its duplicated
                    # write handle. Polling lets stop() interrupt the no-data case,
                    # even when that stray handle prevents an EOF notification.
                    if not self._receiver.poll(0.05):
                        continue
                    message = self._receiver.recv_bytes(maxlength=self._max_message_bytes)
                except EOFError:
                    break
                except BrokenPipeError as error:
                    # Windows named-pipe closure may appear as WinError 109.
                    if getattr(error, "winerror", None) != 109:
                        self._put(error)
                    break
                except Exception as error:
                    self._put(error)
                    break
                self._put(message)
        finally:
            self.done.set()

    def take(self) -> bytes | Exception | None:
        try:
            return self._messages.get_nowait()
        except Empty:
            return None

    def empty(self) -> bool:
        return self._messages.empty()

    def stop(self) -> bool:
        """The process must be reaped or terminated first, to release a blocked read."""
        self._stop.set()
        self._thread.join(timeout=1.0)
        return not self._thread.is_alive()


class ProcessJob:
    """Isolated JSON transport; optional deadline requires exit before result publication."""

    def __init__(
        self,
        payload: dict[str, Any],
        *,
        target: Callable[[str, Connection], None],
        decode_run: Callable[[Any], BaseModel],
        name: str,
        timeout_seconds: float | None = None,
        max_message_bytes: int = DEFAULT_MESSAGE_BYTES,
    ) -> None:
        """Start a spawned process with bounded messages and optional deadline. Units: s, bytes."""
        if type(max_message_bytes) is not int or not 1 <= max_message_bytes <= MAX_MESSAGE_BYTES:
            raise ValueError(f"Worker message limit must be an integer in 1..{MAX_MESSAGE_BYTES}")
        self._max_message_bytes = max_message_bytes
        if timeout_seconds is not None and (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, int | float)
            or not math.isfinite(timeout_seconds)
            or timeout_seconds <= 0
        ):
            raise ValueError("Worker timeout must be a positive finite number of seconds")
        # A bounded job cannot publish a result until its child has exited successfully;
        # otherwise a timeout or native crash after send could leave an apparent success.
        self._timeout_seconds = timeout_seconds
        self._wall_deadline_at = (
            time.monotonic() + timeout_seconds if timeout_seconds is not None else None
        )
        self._pending_terminal: ServiceEvent | None = None
        self._communication_failed = False
        self._exitcode: int | None = None
        request_json = canonical_json(payload)
        context = mp.get_context("spawn")
        self._receiver, sender = context.Pipe(duplex=False)
        self._decode_run = decode_run
        child_sender = (
            _WindowsSpawnSender(sender)
            if os.name == "nt" and timeout_seconds is not None
            else sender
        )
        self._process = context.Process(
            target=target,
            args=(request_json, child_sender),
            name=name,
            daemon=True,
        )
        self._terminal = False
        self._closed = False
        self._pipe_eof = False
        self._cancelled_at: float | None = None
        self._reader: _BoundedPipeReader | None = None
        try:
            self._process.start()
            if timeout_seconds is not None:
                self._reader = _BoundedPipeReader(self._receiver, max_message_bytes)
        except Exception:
            if self._process.pid is not None:
                if self._process.is_alive():
                    self._process.terminate()
                    self._process.join(timeout=1.0)
                if self._process.is_alive():
                    self._process.kill()
                    self._process.join(timeout=1.0)
                if not self._process.is_alive():
                    self._process.close()
            self._receiver.close()
            raise
        finally:
            sender.close()

    @property
    def finished(self) -> bool:
        """True after the terminal event and child cleanup. Units: none."""
        return self._closed

    def cancel(self) -> None:
        """Request termination without waiting on the GUI thread. Units: none."""
        if (
            self._closed
            or self._cancelled_at is not None
            or (self._terminal and self._wall_deadline_at is None)
        ):
            return
        # For a bounded job a received terminal message is still provisional until exit.
        self._pending_terminal = None
        self._cancelled_at = time.monotonic()
        if self._process.is_alive():
            self._process.terminate()

    def _finish(self) -> None:
        """Reap an already-exited process and close descriptors. Units: none."""
        self._process.join(timeout=0)
        self._exitcode = self._process.exitcode
        if self._reader is not None and not self._reader.stop():
            self._receiver.close()
            if not self._reader.stop():
                raise RuntimeError("The bounded service pipe reader did not stop")
        self._process.close()
        self._receiver.close()
        self._closed = True

    def poll(self) -> list[ServiceEvent]:
        """Drain ready events; reject corrupt/missing terminal messages. Units: payload-specific."""
        if self._closed:
            return []
        if self._cancelled_at is not None:
            if self._process.is_alive():
                if time.monotonic() - self._cancelled_at > 1.0:
                    self._process.kill()
                return []
            self._terminal = True
            self._finish()
            return [ServiceEvent(kind="cancelled", message="Cancelled. No result was published.")]
        if self._wall_deadline_at is not None and time.monotonic() >= self._wall_deadline_at:
            # The GUI polls on a supervisor thread; terminate/reap there, not on the UI thread.
            self._pending_terminal = None
            self.close()
            return [
                ServiceEvent(
                    kind="error",
                    error={
                        "type": "WorkerTimeout",
                        "message": "Service process timed out. No result was published.",
                        "clause": "WORKER DEADLINE (software constraint)",
                        "value": self._timeout_seconds,
                        "limit": "a complete result and clean process exit before the deadline",
                    },
                )
            ]
        # Snapshot liveness BEFORE reading to avoid racing a final send+exit between
        # an empty pipe poll and the liveness check. The next timer tick reaps it.
        child_was_alive = self._process.is_alive()
        if self._reader is not None and not child_was_alive and self._process.exitcode != 0:
            # Never wait for EOF from an already-failed child. In particular, a
            # Windows spawn can die before stealing a duplicated writer handle.
            # No queued or previously received result is publishable in this case.
            exitcode = self._process.exitcode
            failure = self._pending_terminal if self._communication_failed else None
            self._pending_terminal = None
            self._terminal = True
            self._finish()
            if failure is not None:
                return [failure]
            return [
                ServiceEvent(
                    kind="error",
                    error={
                        "type": "WorkerExited",
                        "message": "Service process did not exit cleanly. No result was published.",
                        "clause": "WORKER LIFECYCLE (software constraint)",
                        "value": exitcode,
                        "limit": "exit code 0 and a complete verified result",
                    },
                )
            ]
        events: list[ServiceEvent] = []
        try:
            drained = 0
            while not self._pipe_eof and (self._reader is None or drained < 32):
                if self._reader is not None:
                    message = self._reader.take()
                    if message is None:
                        break
                    if isinstance(message, Exception):
                        raise message
                else:
                    try:
                        if not self._receiver.poll():
                            break
                        message = self._receiver.recv_bytes(maxlength=self._max_message_bytes)
                    except EOFError:
                        self._pipe_eof = True
                        break
                    except BrokenPipeError as error:
                        # Windows PeekNamedPipe can report ERROR_BROKEN_PIPE (109)
                        # on normal peer closure; other errors still fail.
                        if getattr(error, "winerror", None) != 109:
                            raise
                        self._pipe_eof = True
                        break
                drained += 1
                payload = json.loads(message)
                kind = payload["kind"]
                if self._terminal:
                    raise ValueError("Unexpected event after terminal worker message")
                if kind == "progress":
                    events.append(ServiceEvent(kind="progress", message=payload["message"]))
                elif kind == "result":
                    run = self._decode_run(payload["run"])
                    self._terminal = True
                    events.append(ServiceEvent(kind="result", run=run))
                elif kind == "error":
                    self._terminal = True
                    events.append(
                        ServiceEvent(
                            kind="error",
                            error=payload["error"],
                            technical_details=payload["technical_details"],
                        )
                    )
                else:
                    raise ValueError(f"Unknown worker event: {kind}")
        except Exception as error:
            self._terminal = True
            self._communication_failed = True
            if self._process.is_alive():
                self._process.terminate()
            events.append(
                ServiceEvent(
                    kind="error",
                    error={
                        "type": type(error).__name__,
                        "message": f"Worker communication failed: {error}",
                        "clause": "WORKER MESSAGE INTEGRITY (software constraint)",
                        "value": type(error).__name__,
                        "limit": "valid complete JSON event and result hash",
                    },
                    technical_details=traceback.format_exc(),
                )
            )
        # A bounded reader may still be draining the final bytes after process exit.
        reader_drained = self._reader is None or (
            self._reader.done.is_set() and self._reader.empty()
        )
        if not child_was_alive and reader_drained:
            if not self._terminal:
                self._terminal = True
                events.append(
                    ServiceEvent(
                        kind="error",
                        error={
                            "type": "WorkerExited",
                            "message": (
                                "Service process exited without a result. Nothing published."
                            ),
                            "clause": "WORKER LIFECYCLE (software constraint)",
                            "value": self._process.exitcode,
                            "limit": "a verified result or an explicit engineering error",
                        },
                    )
                )
            self._finish()
        if self._wall_deadline_at is None:
            return events

        # Progress is safe to show immediately. A terminal event remains provisional
        # until the process has been reaped, including native-library shutdown.
        ready: list[ServiceEvent] = []
        for event in events:
            if event.kind == "progress":
                ready.append(event)
            else:
                # A later integrity error supersedes a previously received result.
                self._pending_terminal = event
        if self._closed:
            terminal = self._pending_terminal
            self._pending_terminal = None
            if terminal is None or (terminal.kind == "result" and self._exitcode != 0):
                terminal = ServiceEvent(
                    kind="error",
                    error={
                        "type": "WorkerExited",
                        "message": "Service process did not exit cleanly. No result was published.",
                        "clause": "WORKER LIFECYCLE (software constraint)",
                        "value": self._exitcode,
                        "limit": "exit code 0 and a complete verified result",
                    },
                )
            ready.append(terminal)
        return ready

    def close(self) -> None:
        """Bounded shutdown for application exit, not the normal UI cancel path. Units: s."""
        if self._closed:
            return
        self._pending_terminal = None
        if self._process.is_alive():
            self._process.terminate()
            self._process.join(timeout=1.0)
        if self._process.is_alive():
            self._process.kill()
            self._process.join(timeout=1.0)
        if self._process.is_alive():
            raise RuntimeError("The service process could not be terminated")
        self._finish()
