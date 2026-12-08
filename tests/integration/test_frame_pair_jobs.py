"""Real spawned two-case work, transport bounds and all-or-nothing cancellation."""

from __future__ import annotations

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import canonical_json
from struct_ai.services import engine_service as service
from struct_ai.services.frame_files import FRAME_FILE_BYTES
from struct_ai.services.frame_jobs import FRAME_PAIR_MESSAGE_BYTES
from struct_ai.services.section_workspace import MAX_FILE_BYTES, _write_new, read_text
from tests.frame_fixture import frame_input, frame_pair_input
from tests.frame_process_reference import direct_frame_job
from tests.integration.test_diagnostic_jobs import collect


def test_real_pair_job_matches_direct_service_in_another_process():
    inputs = frame_pair_input(x_beam_down_kn_m=-5, joint_fx_kn=-9, joint_fz_kn=14)
    events = collect(service.start_grid_frame_job(inputs))
    assert not [event for event in events if event.kind == "error"]
    assert any("Case A" in e.message for e in events if e.kind == "progress")
    assert any("Case B" in e.message for e in events if e.kind == "progress")
    results = [event.run for event in events if event.kind == "result"]
    assert len(results) == 1
    direct = collect(direct_frame_job(inputs))
    assert not [event for event in direct if event.kind == "error"]
    assert results == [event.run for event in direct if event.kind == "result"]


def test_pair_cancellation_yields_no_partial_result_then_next_run_works():
    job = service.start_grid_frame_job(frame_pair_input(joint_fx_kn=9))
    job.cancel()
    events = collect(job)
    assert [event.kind for event in events] == ["cancelled"]
    assert job.poll() == []
    again = collect(service.start_grid_frame_job(frame_pair_input(joint_fx_kn=-9)))
    assert len([event for event in again if event.kind == "result"]) == 1
    assert not [event for event in again if event.kind == "error"]


def test_maximum_two_case_pair_crosses_worker_and_reopens(tmp_path):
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
    # Different magnitudes, including very small scientific-notation values, make
    # the serialized float strings longer than a simple opposite-sign duplicate.
    inputs = {
        "case_a": a,
        "case_b": {
            "x_beam_down_kn_m": 1e-180,
            "y_beam_down_kn_m": -2.345678912345678e-180,
            "joint_fx_kn": 3.456789123456789e-180,
            "joint_fy_kn": -4.56789123456789e-180,
            "joint_fz_kn": 5.67891234567891e-180,
        },
    }
    events = collect(service.start_grid_frame_job(inputs))
    assert not [event for event in events if event.kind == "error"]
    results = [event.run for event in events if event.kind == "result"]
    assert len(results) == 1
    run = results[0]
    assert len(run.result.member_envelopes) == 160
    assert len(run.result.case_a.result.members) == len(run.result.case_b.result.members) == 160
    data = canonical_json({"kind": "result", "run": run.model_dump(mode="json")}).encode()
    assert len(data) < FRAME_PAIR_MESSAGE_BYTES * 2 // 3
    path = tmp_path / "maximum-pair.frame.json"
    service.save_grid_frame_result(path, run)
    assert path.stat().st_size < FRAME_FILE_BYTES * 2 // 3
    assert service.open_grid_frame_inputs(path) == run.result.inputs


def test_frame_file_headroom_does_not_relax_section_bounds(tmp_path):
    run = service.run_grid_frame_pair(frame_pair_input(joint_fx_kn=9))
    path = tmp_path / "padded.frame.json"
    service.save_grid_frame_result(path, run)
    original = path.read_bytes()
    path.write_bytes(original + b" " * (MAX_FILE_BYTES + 1 - len(original)))
    assert service.open_grid_frame_inputs(path) == run.result.inputs
    with pytest.raises(InputOutOfRange, match="too large"):
        read_text(path)  # Other section workspaces keep their historical limit.

    path.write_bytes(original + b" " * (FRAME_FILE_BYTES + 1 - len(original)))
    with pytest.raises(InputOutOfRange, match="too large"):
        service.open_grid_frame_inputs(path)
    output = tmp_path / "oversized.txt"
    with pytest.raises(InputOutOfRange, match="file limit"):
        _write_new(output, "x" * (FRAME_FILE_BYTES + 1), max_bytes=FRAME_FILE_BYTES)
    assert not output.exists()
