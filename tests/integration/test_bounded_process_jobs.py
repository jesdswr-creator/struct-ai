"""Real spawned workers: timeout, provisional results, crashes, cancellation and cleanup."""

from __future__ import annotations

import json
import os
import struct
import time
from multiprocessing.connection import Connection
from threading import Event

import pytest
from pydantic import BaseModel

from struct_ai.serialization import canonical_json
from struct_ai.services.process_jobs import (
    DEFAULT_MESSAGE_BYTES,
    MAX_MESSAGE_BYTES,
    ProcessJob,
    ServiceEvent,
    _BoundedPipeReader,
    _rebuild_windows_sender,
    _WindowsSpawnSender,
)


class _Reply(BaseModel):
    value: int


def _send(sender: Connection, message: dict) -> None:
    sender.send_bytes(canonical_json(message).encode("utf-8"))


def _send_then_wait(_request: str, sender: Connection) -> None:
    _send(sender, {"kind": "progress", "message": "child started"})
    _send(sender, {"kind": "result", "run": {"value": 42}})
    time.sleep(60)


def _never_respond(_request: str, _sender: Connection) -> None:
    time.sleep(60)


def _send_partial_and_wait(_request: str, sender: Connection) -> None:
    if os.name == "posix":
        # A readable Unix pipe is not necessarily a complete Connection message.
        os.write(sender.fileno(), struct.pack("!i", 10_000) + b"{")
    else:
        # Windows named pipes preserve message boundaries; send malformed JSON instead.
        sender.send_bytes(b"{")
    time.sleep(60)


def _flood_progress(_request: str, sender: Connection) -> None:
    for _ in range(100_000):
        _send(sender, {"kind": "progress", "message": "still working"})
    time.sleep(60)


def _send_and_exit(_request: str, sender: Connection) -> None:
    _send(sender, {"kind": "progress", "message": "child started"})
    _send(sender, {"kind": "result", "run": {"value": 42}})
    sender.close()


def _send_large_progress(request: str, sender: Connection) -> None:
    size = json.loads(request)["size"]
    _send(sender, {"kind": "progress", "message": "x" * size})
    _send(sender, {"kind": "result", "run": {"value": 42}})
    sender.close()


def _send_and_crash(_request: str, sender: Connection) -> None:
    _send(sender, {"kind": "result", "run": {"value": 42}})
    sender.close()
    os._exit(17)  # Only in the spawned test child: simulate a post-result native crash.


def _send_after_terminal(_request: str, sender: Connection) -> None:
    _send(sender, {"kind": "result", "run": {"value": 42}})
    _send(sender, {"kind": "progress", "message": "invalid late message"})
    sender.close()


def _job(target, *, timeout_seconds=15.0):
    return ProcessJob(
        {},
        target=target,
        decode_run=_Reply.model_validate,
        name="bounded test worker",
        timeout_seconds=timeout_seconds,
    )


def _drain_until(job, predicate, *, limit=12.0):
    events: list[ServiceEvent] = []
    deadline = time.monotonic() + limit
    while not predicate() and time.monotonic() < deadline:
        events.extend(job.poll())
        if not predicate():
            time.sleep(0.005)
    assert predicate(), "Spawned test worker failed to reach the expected state"
    return events


def test_bounded_success_is_delivered_only_after_clean_exit():
    job = _job(_send_and_exit)
    events: list[ServiceEvent] = []
    deadline = time.monotonic() + 12
    try:
        while not job.finished and time.monotonic() < deadline:
            emitted = job.poll()
            if any(event.kind == "result" for event in emitted):
                assert job.finished and job._exitcode == 0
            events.extend(emitted)
            if not job.finished:
                time.sleep(0.005)
        assert job.finished
        assert [event.kind for event in events] == ["progress", "result"]
        assert events[-1].run == _Reply(value=42)
        assert job.poll() == []
    finally:
        job.close()


def test_wall_clock_timeout_kills_unresponsive_worker():
    job = _job(_never_respond, timeout_seconds=0.25)
    try:
        events = _drain_until(job, lambda: job.finished)
        assert [event.kind for event in events] == ["error"]
        assert events[0].error["type"] == "WorkerTimeout"
        assert job._exitcode is not None
        assert job.poll() == []
    finally:
        job.close()


def test_partial_or_invalid_message_cannot_block_the_deadline():
    started = time.monotonic()
    job = _job(_send_partial_and_wait, timeout_seconds=1.0)
    try:
        events = _drain_until(job, lambda: job.finished)
        assert [event.kind for event in events] == ["error"]
        if os.name == "posix":
            assert events[0].error["type"] == "WorkerTimeout"
        else:
            assert events[0].error["type"] in {"WorkerTimeout", "JSONDecodeError"}
        assert time.monotonic() - started < 8
        assert job._reader is not None and job._reader.done.is_set()
    finally:
        job.close()


def test_full_progress_queue_does_not_prevent_timeout_cleanup():
    job = _job(_flood_progress)
    try:
        assert job._reader is not None
        deadline = time.monotonic() + 12
        while job._reader._messages.qsize() < 16 and time.monotonic() < deadline:
            time.sleep(0.005)
        assert job._reader._messages.qsize() == 16
        job._wall_deadline_at = time.monotonic() - 0.001
        events = job.poll()
        assert [event.kind for event in events] == ["error"]
        assert events[0].error["type"] == "WorkerTimeout"
        assert job.finished and job._reader.done.is_set()
    finally:
        job.close()


def test_result_sent_before_hung_exit_times_out_without_publication():
    job = _job(_send_then_wait)
    try:
        events = _drain_until(job, lambda: job._pending_terminal is not None)
        assert [event.kind for event in events] == ["progress"]
        assert not job.finished and job._process.is_alive()
        # Advance the deadline after observing the real child/result; no long sleeps in CI.
        job._wall_deadline_at = time.monotonic() - 0.001
        events.extend(job.poll())
        assert job.finished and job._exitcode is not None
        assert [event.kind for event in events] == ["progress", "error"]
        assert events[-1].error["type"] == "WorkerTimeout"
        assert "No result" in events[-1].error["message"]
        assert job.poll() == []
    finally:
        job.close()


def test_cancel_after_terminal_was_received_discards_it_and_reaps_child():
    job = _job(_send_then_wait)
    try:
        events = _drain_until(job, lambda: job._pending_terminal is not None)
        assert not any(event.kind == "result" for event in events)
        job.cancel()
        events.extend(_drain_until(job, lambda: job.finished))
        assert job._exitcode is not None
        assert [event.kind for event in events] == ["progress", "cancelled"]
        assert job.poll() == []
    finally:
        job.close()


def test_post_result_child_crash_is_failure_not_success():
    job = _job(_send_and_crash)
    try:
        events = _drain_until(job, lambda: job.finished)
        assert [event.kind for event in events] == ["error"]
        assert events[0].error["type"] == "WorkerExited"
        assert events[0].error["value"] == 17
        assert job._exitcode == 17
    finally:
        job.close()


def test_communication_integrity_error_supersedes_pending_result():
    job = _job(_send_after_terminal)
    try:
        events = _drain_until(job, lambda: job.finished)
        assert [event.kind for event in events] == ["error"]
        assert "communication failed" in events[0].error["message"].lower()
        assert "Unexpected event after terminal" in events[0].technical_details
    finally:
        job.close()


def test_abnormal_exit_does_not_wait_for_a_missing_reader_eof():
    job = _job(_never_respond)
    try:
        job._process.terminate()
        job._process.join(timeout=10)
        assert not job._process.is_alive()
        assert job._reader is not None
        assert job._reader.done.wait(5)
        # Simulate an EOF notification that never arrives, as may happen when
        # Windows child startup terminates before the pipe handle is claimed.
        job._reader.done = Event()
        events = job.poll()
        assert job.finished
        assert [event.kind for event in events] == ["error"]
        assert events[0].error["type"] == "WorkerExited"
        assert events[0].error["value"] != 0
        assert job.poll() == []
    finally:
        job.close()


def test_idle_bounded_reader_can_stop_without_pipe_eof():
    class IdleConnection:
        entered = Event()

        def poll(self, timeout):
            self.entered.set()
            Event().wait(timeout)
            return False

        def recv_bytes(self, maxlength):
            raise AssertionError("No data should be read")

    connection = IdleConnection()
    reader = _BoundedPipeReader(connection)
    assert connection.entered.wait(1)
    assert reader.stop()
    assert reader.done.is_set()


def test_windows_spawn_writer_is_duplicated_into_the_child(monkeypatch):
    from struct_ai.services import process_jobs

    class Sender:
        def fileno(self):
            return 21

    class Popen:
        def duplicate_for_child(self, handle):
            assert handle == 21
            return 37

    wrapper = _WindowsSpawnSender(Sender())
    monkeypatch.setattr(process_jobs.mp.context, "get_spawning_popen", lambda: Popen())
    assert wrapper.__reduce__() == (_rebuild_windows_sender, (37,))
    monkeypatch.setattr(process_jobs.mp.context, "get_spawning_popen", lambda: None)
    with pytest.raises(RuntimeError, match="only be reduced during process spawn"):
        wrapper.__reduce__()


def test_repeated_real_early_child_death_does_not_publish_results():
    for _ in range(6):
        job = _job(_never_respond)
        try:
            job._process.terminate()
            events = _drain_until(job, lambda job=job: job.finished)
            assert [event.kind for event in events] == ["error"]
            assert events[0].error["type"] == "WorkerExited"
            assert job._reader is not None and job._reader.done.is_set()
        finally:
            job.close()


@pytest.mark.parametrize("bad", [0, -1, float("nan"), float("inf"), True, "5"])
def test_invalid_deadlines_fail_before_spawning(bad):
    with pytest.raises(ValueError, match="positive finite"):
        _job(_send_and_exit, timeout_seconds=bad)


@pytest.mark.parametrize("bad", [0, -1, True, 1.5, "100", MAX_MESSAGE_BYTES + 1])
def test_invalid_message_limit_fails_before_spawning(bad):
    with pytest.raises(ValueError, match="message limit"):
        ProcessJob(
            {},
            target=_send_and_exit,
            decode_run=_Reply.model_validate,
            name="invalid-message-limit test",
            max_message_bytes=bad,
        )


@pytest.mark.parametrize("bounded", [False, True])
@pytest.mark.parametrize(
    "message_size,limit,succeeds",
    [
        (DEFAULT_MESSAGE_BYTES + 100, DEFAULT_MESSAGE_BYTES, False),
        (DEFAULT_MESSAGE_BYTES + 100, MAX_MESSAGE_BYTES, True),
        (MAX_MESSAGE_BYTES + 100, MAX_MESSAGE_BYTES, False),
    ],
)
def test_message_limit_applies_to_both_pipe_readers(bounded, message_size, limit, succeeds):
    job = ProcessJob(
        {"size": message_size},
        target=_send_large_progress,
        decode_run=_Reply.model_validate,
        name="message-limit test",
        timeout_seconds=15.0 if bounded else None,
        max_message_bytes=limit,
    )
    try:
        events = _drain_until(job, lambda: job.finished)
        if succeeds:
            assert [event.kind for event in events] == ["progress", "result"]
            assert len(events[0].message) == message_size
            assert events[-1].run == _Reply(value=42)
        else:
            assert any(event.kind == "error" for event in events)
            assert not any(event.kind == "result" for event in events)
    finally:
        job.close()
