"""Real isolated rigid-floor jobs, lifecycle and maximum software bounds."""

from struct_ai.serialization import canonical_json
from struct_ai.services import engine_service as service
from struct_ai.services.frame_files import FRAME_FILE_BYTES
from struct_ai.services.process_jobs import DEFAULT_MESSAGE_BYTES
from tests.frame_fixture import frame_input
from tests.frame_process_reference import direct_frame_job
from tests.integration.test_diagnostic_jobs import collect
from tests.rigid_fixture import arithmetic_input, rigid_input


def test_spawned_result_matches_direct_and_cancel_is_atomic():
    data = rigid_input(2, direction="Y", sign=-1, offset_m=0.6)
    events = collect(service.start_grid_frame_job(data))
    errors = [event.error for event in events if event.kind == "error"]
    assert not errors, errors
    assert any("rigid" in event.message.lower() for event in events if event.kind == "progress")
    results = [event.run for event in events if event.kind == "result"]
    direct = collect(direct_frame_job(data))
    assert len(results) == 1 and results == [
        event.run for event in direct if event.kind == "result"
    ]
    cancelled = service.start_grid_frame_job(data)
    cancelled.cancel()
    assert [event.kind for event in collect(cancelled)] == ["cancelled"]
    assert cancelled.poll() == []


def test_maximum_grid_transport_and_file_round_trip(tmp_path):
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
    data = rigid_input(
        4,
        grid=grid,
        arithmetic=arithmetic_input(4, seismic_weights_kn=[1010, 702, 503, 804]),
        direction="Y",
        sign=-1,
        offset_m=0.81234567,
        beam_inertia_factor=0.27123456,
        column_inertia_factor=0.69123456,
    )
    events = collect(service.start_grid_frame_job(data))
    errors = [event.error for event in events if event.kind == "error"]
    assert not errors, errors
    (run,) = [event.run for event in events if event.kind == "result"]
    assert len(run.result.members) == 160
    assert len(run.result.floor_motions) == 4
    assert len(run.result.storey_translations) == 64
    message = canonical_json({"kind": "result", "run": run.model_dump(mode="json")}).encode()
    assert len(message) < DEFAULT_MESSAGE_BYTES
    path = tmp_path / "max-rigid.frame.json"
    service.save_grid_frame_result(path, run)
    assert path.stat().st_size < FRAME_FILE_BYTES
    assert service.open_grid_frame_inputs(path) == run.result.inputs
