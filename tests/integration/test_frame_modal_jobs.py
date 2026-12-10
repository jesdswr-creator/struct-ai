"""Spawned modal jobs, cancellation and bounded evidence; no design acceptance."""

from struct_ai.serialization import canonical_json
from struct_ai.services import engine_service as service
from struct_ai.services.frame_files import FRAME_FILE_BYTES
from struct_ai.services.process_jobs import DEFAULT_MESSAGE_BYTES
from tests.frame_fixture import frame_input
from tests.frame_process_reference import direct_frame_job
from tests.integration.test_diagnostic_jobs import collect
from tests.modal_fixture import modal_input


def test_spawned_modal_matches_direct_and_cancellation_is_atomic():
    data = modal_input(2)
    events = collect(service.start_grid_frame_job(data))
    errors = [event.error for event in events if event.kind == "error"]
    assert not errors, errors
    assert any(
        "modal" in event.message.lower() or "mode" in event.message.lower()
        for event in events
        if event.kind == "progress"
    )
    results = [event.run for event in events if event.kind == "result"]
    direct = collect(direct_frame_job(data))
    assert len(results) == 1 and results == [
        event.run for event in direct if event.kind == "result"
    ]
    cancelled = service.start_grid_frame_job(data)
    cancelled.cancel()
    assert [event.kind for event in collect(cancelled)] == ["cancelled"]
    assert cancelled.poll() == []


def test_maximum_grid_transport_and_input_only_reopen(tmp_path):
    grid = frame_input(
        x_bays=3,
        y_bays=3,
        storeys=4,
        bay_x_m=10.123456789,
        bay_y_m=11.234567891,
        beam_width_mm=365.123456,
        beam_depth_mm=756.789123,
        column_x_mm=624.56789,
        column_y_mm=835.123456,
        elastic_modulus_mpa=45000.1234,
    )
    data = modal_input(4, grid=grid)
    events = collect(service.start_grid_frame_job(data))
    errors = [event.error for event in events if event.kind == "error"]
    assert not errors, errors
    (run,) = [event.run for event in events if event.kind == "result"]
    assert len(run.result.modes) == 12
    assert all(len(mode.node_shapes) == 80 for mode in run.result.modes)
    message = canonical_json({"kind": "result", "run": run.model_dump(mode="json")}).encode()
    assert len(message) < DEFAULT_MESSAGE_BYTES
    path = tmp_path / "max-modal.frame.json"
    service.save_grid_frame_result(path, run)
    assert path.stat().st_size < FRAME_FILE_BYTES
    assert service.open_grid_frame_inputs(path) == run.result.inputs
