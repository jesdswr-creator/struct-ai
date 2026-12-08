"""Real spawned 3D frame processes and cancellation; no mocked solver results."""

from struct_ai.serialization import canonical_json
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input
from tests.frame_process_reference import direct_frame_job
from tests.integration.test_diagnostic_jobs import collect, fields


def test_real_spawned_frame_matches_direct_and_reports_progress():
    inputs = frame_input(x_beam_down_kn_m=9, joint_fx_kn=12, joint_fz_kn=-23)
    events = collect(service.start_grid_frame_job(inputs))
    assert len([event for event in events if event.kind == "progress"]) >= 3
    assert not [event for event in events if event.kind == "error"]
    actual = [event.run for event in events if event.kind == "result"]
    assert len(actual) == 1
    # The direct public service runs in a second fresh process, not in the Qt/pytest parent.
    direct_events = collect(direct_frame_job(inputs))
    assert not [event for event in direct_events if event.kind == "error"]
    direct = [event.run for event in direct_events if event.kind == "result"]
    assert direct == actual


def test_cancellation_reaps_frame_child_and_later_run_succeeds():
    job = service.start_grid_frame_job(frame_input())
    job.cancel()
    events = collect(job)
    assert [event.kind for event in events] == ["cancelled"]
    assert job.poll() == []
    next_events = collect(service.start_grid_frame_job(frame_input(joint_fx_kn=7)))
    assert len([event for event in next_events if event.kind == "result"]) == 1


def test_frame_and_2d_diagnostic_use_isolated_domains():
    frame = service.start_grid_frame_job(frame_input(joint_fz_kn=-31))
    diagnostic = service.start_diagnostic_job(fields())
    frame_events = collect(frame)
    diagnostic_events = collect(diagnostic)
    result = next(event.run for event in frame_events if event.kind == "result")
    assert result.result.applied_resultant[2] == -124
    assert len([event for event in diagnostic_events if event.kind == "result"]) == 1


def test_maximum_grid_stations_cross_real_process_and_reopen(tmp_path):
    inputs = frame_input(
        x_bays=3,
        y_bays=3,
        storeys=4,
        x_beam_down_kn_m=1000,
        y_beam_down_kn_m=-1000,
        joint_fx_kn=10000,
        joint_fy_kn=-10000,
        joint_fz_kn=-10000,
    )
    events = collect(service.start_grid_frame_job(inputs))
    assert not [event for event in events if event.kind == "error"]
    results = [event.run for event in events if event.kind == "result"]
    assert len(results) == 1
    run = results[0]
    assert len(run.result.members) == len(run.result.member_stations) == 160
    assert all(len(group.stations) >= 5 for group in run.result.member_stations)
    assert len(canonical_json({"kind": "result", "run": run.model_dump(mode="json")}).encode()) < (
        1_000_000
    )
    path = tmp_path / "maximum.frame.json"
    service.save_grid_frame_result(path, run)
    assert path.stat().st_size < 2_000_000
    assert service.open_grid_frame_inputs(path) == run.result.inputs


def test_unexpected_child_death_remains_error_not_partial_success():
    job = service.start_grid_frame_job(frame_input())
    job._process.terminate()
    events = collect(job)
    terminal = [event for event in events if event.kind != "progress"]
    assert len(terminal) == 1
    assert terminal[0].kind == "error"
    assert terminal[0].error["type"] == "WorkerExited"
