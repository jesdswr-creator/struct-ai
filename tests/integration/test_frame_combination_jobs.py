"""Actual combination worker, cancellation and bounded maximum-grid persistence."""

from __future__ import annotations

from struct_ai.serialization import canonical_json
from struct_ai.services import engine_service as service
from struct_ai.services.frame_files import FRAME_FILE_BYTES
from struct_ai.services.frame_jobs import FRAME_PAIR_MESSAGE_BYTES
from tests.frame_fixture import frame_input, frame_pair_input
from tests.frame_process_reference import direct_frame_job
from tests.integration.test_diagnostic_jobs import collect


def test_combination_worker_equals_independent_process_and_cancel_is_atomic():
    inputs = {
        "pair": frame_pair_input(x_beam_down_kn_m=-5, joint_fx_kn=-9, joint_fz_kn=14),
        "factor_a": 1.2,
        "factor_b": -0.5,
    }
    job = service.start_grid_frame_job(inputs)
    events = collect(job)
    assert not [event for event in events if event.kind == "error"]
    assert any("superposition" in event.message for event in events if event.kind == "progress")
    results = [event.run for event in events if event.kind == "result"]
    direct = collect(direct_frame_job(inputs))
    assert len(results) == 1 and results == [
        event.run for event in direct if event.kind == "result"
    ]
    cancelled = service.start_grid_frame_job(inputs)
    cancelled.cancel()
    assert [event.kind for event in collect(cancelled)] == ["cancelled"]
    assert cancelled.poll() == []


def test_maximum_grid_combination_transport_and_file_round_trip(tmp_path):
    a = frame_input(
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
        joint_fx_kn=9899.123456789123,
        joint_fy_kn=-9998.123456789123,
        joint_fz_kn=-9876.123456789123,
    )
    inputs = {
        "pair": {
            "case_a": a,
            "case_b": {
                "x_beam_down_kn_m": 1e-180,
                "y_beam_down_kn_m": -2.345678912345678e-180,
                "joint_fx_kn": 3.456789123456789e-180,
                "joint_fy_kn": -4.56789123456789e-180,
                "joint_fz_kn": 5.67891234567891e-180,
            },
        },
        "factor_a": 0.75,
        "factor_b": -0.25,
    }
    events = collect(service.start_grid_frame_job(inputs))
    errors = [event.error for event in events if event.kind == "error"]
    assert not errors, errors
    (run,) = [event.run for event in events if event.kind == "result"]
    assert len(run.result.combined.result.members) == 160
    encoded = canonical_json({"kind": "result", "run": run.model_dump(mode="json")}).encode()
    assert len(encoded) < FRAME_PAIR_MESSAGE_BYTES
    path = tmp_path / "maximum-combination.frame.json"
    service.save_grid_frame_result(path, run)
    assert path.stat().st_size < FRAME_FILE_BYTES
    assert service.open_grid_frame_inputs(path) == run.result.inputs
