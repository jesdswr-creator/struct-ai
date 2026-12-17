"""Real spawned prescribed-lateral jobs and bounded maximum-grid persistence."""

from struct_ai.serialization import canonical_json
from struct_ai.services import engine_service as service
from struct_ai.services.frame_files import FRAME_FILE_BYTES
from struct_ai.services.process_jobs import DEFAULT_MESSAGE_BYTES
from tests.frame_fixture import frame_input
from tests.frame_process_reference import direct_frame_job
from tests.integration.test_diagnostic_jobs import collect


def _inputs(**grid_changes):
    return {
        "grid": frame_input(storeys=3, joint_fz_kn=-10, **grid_changes),
        "direction": "X",
        "signed_total_force_kn": 140.0,
        "eccentricity_m": 0.5,
        "height_exponent": 2.0,
        "storey_weights_kn": [100.0, 100.0, 100.0],
    }


def test_actual_worker_matches_direct_service_and_cancel_is_atomic():
    inputs = _inputs()
    events = collect(service.start_grid_frame_job(inputs))
    errors = [event.error for event in events if event.kind == "error"]
    assert not errors, errors
    assert any("lateral" in event.message.lower() for event in events if event.kind == "progress")
    results = [event.run for event in events if event.kind == "result"]
    direct = collect(direct_frame_job(inputs))
    assert len(results) == 1 and results == [
        event.run for event in direct if event.kind == "result"
    ]
    cancelled = service.start_grid_frame_job(inputs)
    cancelled.cancel()
    assert [event.kind for event in collect(cancelled)] == ["cancelled"]
    assert cancelled.poll() == []


def test_maximum_grid_stays_bounded_and_reopens(tmp_path):
    inputs = {
        "grid": frame_input(
            x_bays=3,
            y_bays=3,
            storeys=4,
            bay_x_m=10.12345678912345,
            bay_y_m=11.23456789123456,
            storey_height_m=5.12345678912345,
            beam_width_mm=365.1234567891234,
            beam_depth_mm=756.789123456789,
            column_x_mm=624.5678912345678,
            column_y_mm=835.1234567890123,
            elastic_modulus_mpa=45000.1234567891,
            poisson_ratio=0.123456789012345,
            x_beam_down_kn_m=981.1234567891234,
            y_beam_down_kn_m=-997.1234567891234,
            joint_fx_kn=100.123456789123,
            joint_fy_kn=-200.123456789123,
            joint_fz_kn=-9876.123456789123,
        ),
        "direction": "Y",
        "signed_total_force_kn": -50000.123456789,
        "eccentricity_m": 0.8123456789,
        "height_exponent": 2.123456789,
        "storey_weights_kn": [4.123456789, 600.234567891, 200.345678912, 800.456789123],
    }
    events = collect(service.start_grid_frame_job(inputs))
    errors = [event.error for event in events if event.kind == "error"]
    assert not errors, errors
    (run,) = [event.run for event in events if event.kind == "result"]
    assert len(run.result.case.result.members) == 160
    assert len(run.result.storey_translations) == 64
    message = canonical_json({"kind": "result", "run": run.model_dump(mode="json")}).encode()
    assert len(message) < DEFAULT_MESSAGE_BYTES
    path = tmp_path / "max-lateral.frame.json"
    service.save_grid_frame_result(path, run)
    assert path.stat().st_size < FRAME_FILE_BYTES
    assert service.open_grid_frame_inputs(path) == run.result.inputs
