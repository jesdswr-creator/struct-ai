"""Real isolated frame processes, saved evidence, and surface-pattern refusal paths."""

from __future__ import annotations

import copy
import json

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import canonical_json, content_hash
from struct_ai.services import engine_service as service
from tests.frame_process_reference import direct_frame_job
from tests.integration.test_diagnostic_jobs import collect
from tests.unit.test_surface_frame_pattern import request


def spawned(data):
    events = collect(service.start_grid_frame_job(data))
    assert not [e for e in events if e.kind == "error"]
    runs = [e.run for e in events if e.kind == "result"]
    assert len(runs) == 1
    return runs[0]


@pytest.mark.parametrize("span", ["X", "Y"])
@pytest.mark.parametrize("component", ["DEAD", "IMPOSED"])
def test_actual_spawned_solver_preserves_every_selected_beam_and_global_load(span, component):
    data = request(x=2, y=2, levels=2, span=span, dead=[6, 4], imposed=[2, 1], component=component)
    run = spawned(data)
    assert run.result.analysis_revision == "regular-elastic-grid-surface-load-v1"
    assert run.result.surface_applied_to_frame is True
    assert not run.result.building_design_available
    assert not run.result.verified_code_compliance
    assert not run.result.seismic_weight_calculated
    case = run.result.case.result
    assert case.analysis_revision == "regular-elastic-grid-beam-pattern-v1"
    force = 80 * (10 if component == "DEAD" else 3)
    assert case.applied_resultant == pytest.approx((0, 0, -force, -5 * force, 4 * force, 0))
    loads = {load.member_tag: load.down_kn_m for load in case.inputs.beam_line_loads}
    for member, group in zip(case.members, case.member_stations, strict=True):
        assert member.tag == group.member_tag
        assert group.local_z_load_kn_m == -(loads[member.tag] if member.kind != "column" else 0)
    assert all(abs(check.residual) <= check.tolerance for check in case.equilibrium)
    report = service.grid_frame_report(run)
    assert f"{component} ONLY" in report
    assert "other component is omitted" in report
    assert "No beam/column self-weight" in report
    assert "EXPLICIT SEGMENT LOADS" in report
    assert service.validate_grid_frame_run(run) == run


def test_worker_matches_independent_direct_service_process_and_can_cancel():
    data = request(span="Y", component="IMPOSED")
    actual = spawned(data)
    direct = collect(direct_frame_job(data))
    assert [event.kind for event in direct] == ["result"]
    assert direct[0].run == actual
    job = service.start_grid_frame_job(data)
    job.cancel()
    assert [event.kind for event in collect(job)] == ["cancelled"]
    assert job.poll() == []
    assert spawned(data) == actual


def test_maximum_grid_fits_worker_and_new_only_evidence(tmp_path):
    data = request(x=3, y=3, levels=4, span="Y", dead=[6, 4, 2, 1], imposed=[1, 2, 0, 0])
    run = spawned(data)
    case = run.result.case.result
    assert len(case.members) == 160
    assert len(case.inputs.beam_line_loads) == 96
    assert (
        len(canonical_json({"kind": "result", "run": run.model_dump(mode="json")}).encode())
        < 1_000_000
    )
    path, text = tmp_path / "pattern.frame.json", tmp_path / "pattern.txt"
    service.save_grid_frame_result(path, run)
    service.save_grid_frame_report(text, run)
    assert service.open_grid_frame_inputs(path) == run.result.inputs
    assert path.stat().st_size < 4_000_000
    assert text.read_text(encoding="utf-8") == service.grid_frame_report(run)
    with pytest.raises(FileExistsError):
        service.save_grid_frame_result(path, run)
    inner = tmp_path / "inner.frame.json"
    service.save_grid_frame_result(inner, run.result.case)
    with pytest.raises(InputOutOfRange, match="complete surface-frame"):
        service.open_grid_frame_inputs(inner)


def rehash(data):
    data["result"]["case"]["result_hash"] = content_hash(data["result"]["case"]["result"])
    data["result_hash"] = content_hash(data["result"])
    return data


def test_rehashed_forgery_of_loads_topology_balance_and_scope_refuses(tmp_path):
    run = spawned(request())
    original = run.model_dump(mode="json")
    mutations = (
        lambda d: d["result"]["case"]["result"]["inputs"]["beam_line_loads"][0].__setitem__(
            "down_kn_m", 10
        ),
        lambda d: d["result"]["case"]["result"]["applied_resultant"].__setitem__(2, -1),
        lambda d: d["result"]["case"]["result"]["supports"][0]["reaction"].__setitem__(2, 10),
        lambda d: d["result"]["case"]["result"]["equilibrium"][2].__setitem__("tolerance", 1e9),
        lambda d: d["result"]["case"]["result"]["members"][0].__setitem__("node_i", 2),
        lambda d: d["result"].__setitem__("building_design_available", 0),
        lambda d: d["result"].__setitem__("surface_applied_to_frame", 1),
    )
    for number, mutate in enumerate(mutations):
        altered = copy.deepcopy(original)
        mutate(altered)
        rehash(altered)
        with pytest.raises(InputOutOfRange, match="Invalid or altered"):
            service.validate_grid_frame_run(altered)
        path = tmp_path / f"bad-{number}.frame.json"
        path.write_text(json.dumps(altered), encoding="utf-8")
        with pytest.raises(InputOutOfRange):
            service.open_grid_frame_inputs(path)


def test_rehashed_source_takedown_forgery_cannot_enter_frame_result():
    run = spawned(request())
    data = run.model_dump(mode="json")
    source = data["result"]["inputs"]["surface_run"]
    source["result"]["levels"][0]["beams"][0]["dead_kn_m"] = 44
    source["result_hash"] = content_hash(source["result"])
    data["result_hash"] = content_hash(data["result"])
    with pytest.raises(InputOutOfRange, match="Invalid or altered"):
        service.validate_grid_frame_run(data)
