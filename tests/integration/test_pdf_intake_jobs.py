import time

from struct_ai.services import engine_service as service
from struct_ai.services.pdf_intake_jobs import PDFIntakeJob
from tests.pdf_layout_fixtures import sample_pdf
from tools.assistant_fixture import MODEL, MODEL_DIGEST, OllamaProtocolFixture


def collect(job, timeout=20):
    end = time.monotonic() + timeout
    events = []
    while not job.finished and time.monotonic() < end:
        events.extend(job.poll())
        time.sleep(0.01)
    assert job.finished
    return events


def test_spawned_pdf_render_and_sanitized_failure(tmp_path):
    path = tmp_path / "private-name.pdf"
    path.write_bytes(sample_pdf())
    job = service.start_pdf_intake_job("inspect", path=path, page_number=1)
    try:
        events = collect(job)
        result = next(event.run for event in events if event.kind == "result")
        assert "C1 400 x 400 mm" in result.page.extracted_text
        assert not job.needs_release
    finally:
        job.close()
    path.write_text("not a pdf")
    job = service.start_pdf_intake_job("inspect", path=path, page_number=1)
    try:
        events = collect(job)
        failure = next(event for event in events if event.kind == "error")
        assert "private-name" not in str(failure.error)
        assert "private-name" not in failure.technical_details
        assert not any(event.kind == "result" for event in events)
    finally:
        job.close()


def test_spawned_vision_and_cancel_requires_release(tmp_path):
    path = tmp_path / "drawing.pdf"
    path.write_bytes(sample_pdf())
    page = service.inspect_layout_pdf(path, 1)
    with OllamaProtocolFixture() as server:
        server.show["capabilities"] = ["completion", "vision"]
        server.reply = {"observations": [], "uncertainties": []}
        request = service.make_layout_vision_request(
            server.endpoint, MODEL, MODEL_DIGEST, page, True
        )
        job = service.start_pdf_intake_job("vision", request=request)
        try:
            events = collect(job)
            packet = next(event.run for event in events if event.kind == "result")
            assert service.validate_layout_review(packet, request) == packet
            assert not job.needs_release
        finally:
            job.close()
        server.hold_chat = True
        server.chat_started.clear()
        job = service.start_pdf_intake_job("vision", request=request)
        try:
            assert server.chat_started.wait(10)
            job.cancel()
            events = collect(job)
            assert not any(event.kind == "result" for event in events)
            assert job.needs_release
            service.release_assistant_model(server.endpoint, MODEL)
            assert server.requests[-1][1] == "/api/ps"
        finally:
            job.close()


def test_deadline_and_crash_never_publish(tmp_path):
    path = tmp_path / "drawing.pdf"
    path.write_bytes(sample_pdf())
    job = PDFIntakeJob("inspect", path=path)
    job._deadline = time.monotonic() - 1
    events = job.poll()
    assert job.finished and events[0].kind == "error"
    assert not any(event.kind == "result" for event in events)
    job = PDFIntakeJob("inspect", path=path)
    try:
        job._process.kill()
        events = collect(job)
        assert any(event.kind == "error" for event in events)
        assert not any(event.kind == "result" for event in events)
    finally:
        job.close()
