"""Synthetic concurrent combinations: source replay, direct solves and refusal paths."""

from __future__ import annotations

import copy
import math

import pytest

from struct_ai.arms.frame_multicase import member_cut, member_extrema, source_frame
from struct_ai.exceptions import InputOutOfRange, SolverFailure
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services import frame_multicase
from tests.frame_fixture import frame_input
from tests.integration.test_diagnostic_jobs import collect


@pytest.fixture(scope="module")
def sources():
    requests = [
        frame_input(x_beam_down_kn_m=10, y_beam_down_kn_m=15, joint_fz_kn=-4),
        frame_input(x_beam_down_kn_m=3, y_beam_down_kn_m=1.5),
        frame_input(joint_fx_kn=2.5),
        frame_input(joint_fy_kn=3.75),
    ]
    names = ["DL", "LL", "EQX", "EQY"]
    return [
        {"name": name, "source": service.run_grid_frame(data).model_dump(mode="json")}
        for name, data in zip(names, requests, strict=True)
    ]


def request(sources, combinations=None):
    return {
        "basis_reference": "Synthetic illustrative data; not an adopted design basis",
        "sources": copy.deepcopy(sources),
        "combinations": combinations
        or service.illustrative_multicase_iitgn([s["name"] for s in sources]),
        "scope_confirmed": True,
    }


def test_iitgn_13_example_exact_factors_order_and_exclusions():
    rows = service.illustrative_multicase_iitgn(["DL", "LL", "EQX", "EQY"])
    assert [r["factors"] for r in rows] == [
        [1.5, 1.5, 0.0, 0.0],
        [1.2, 1.2, 1.2, 0.0],
        [1.2, 1.2, -1.2, 0.0],
        [1.2, 1.2, 0.0, 1.2],
        [1.2, 1.2, 0.0, -1.2],
        [1.5, 0.0, 1.5, 0.0],
        [1.5, 0.0, -1.5, 0.0],
        [1.5, 0.0, 0.0, 1.5],
        [1.5, 0.0, 0.0, -1.5],
        [0.9, 0.0, 1.5, 0.0],
        [0.9, 0.0, -1.5, 0.0],
        [0.9, 0.0, 0.0, 1.5],
        [0.9, 0.0, 0.0, -1.5],
    ]
    rearranged = service.illustrative_multicase_iitgn(["EQY", "LL", "DL", "EQX"])
    assert rearranged[1]["factors"] == [0.0, 1.2, 1.2, 1.2]
    for names in (
        ["DL", "LL", "EQX"],
        ["DL", "LL", "EQX", "EQY", "WIND"],
        ["DL", "LL", "EQX", "EQX"],
    ):
        with pytest.raises(InputOutOfRange):
            service.illustrative_multicase_iitgn(names)


def test_all_13_combinations_match_direct_solver_at_same_stations(sources):
    payload = request(sources)
    run = service.run_multicase_frame(payload)
    assert len(run.result.combinations) == 13
    assert not run.result.complete_combinations_available
    assert not run.result.member_design_available
    assert not run.result.seismic_analysis_available
    load_fields = (
        "x_beam_down_kn_m",
        "y_beam_down_kn_m",
        "joint_fx_kn",
        "joint_fy_kn",
        "joint_fz_kn",
    )
    baseline = sources[0]["source"]["result"]["inputs"]
    for row, combined in zip(payload["combinations"], run.result.combinations, strict=True):
        loads = {
            key: math.fsum(
                f * case["source"]["result"]["inputs"][key]
                for f, case in zip(row["factors"], sources, strict=True)
            )
            for key in load_fields
        }
        direct = service.run_grid_frame(baseline | loads).result
        assert combined.applied_resultant == pytest.approx(direct.applied_resultant, abs=1e-7)
        for got, ref in zip(combined.nodes, direct.nodes, strict=True):
            assert got.node == ref.tag
            assert got.displacement == pytest.approx(ref.displacement, abs=1e-10)
        for got, ref in zip(combined.supports, direct.supports, strict=True):
            assert got.node == ref.node
            assert got.reaction == pytest.approx(ref.reaction, abs=1e-7)
        for got, ref, group in zip(
            combined.members, direct.members, direct.member_stations, strict=True
        ):
            assert got.member_tag == ref.tag
            assert got.local_end_actions == pytest.approx(ref.local_end_actions, abs=1e-7)
            assert got.local_z_load_kn_m == pytest.approx(group.local_z_load_kn_m)
            for station in group.stations:
                assert member_cut(run, row["name"], ref.tag, station.x_m) == pytest.approx(
                    station.local_cut_actions, abs=1e-7
                )
        assert all(abs(c.residual) <= c.tolerance for c in combined.equilibrium)
    assert service.validate_multicase_frame_run(run) == run


def test_user_defined_orthogonal_row_preserves_six_simultaneous_actions(sources):
    payload = request(sources, [{"name": "CUSTOM", "factors": [1.2, 1.2, 1.2, -0.36]}])
    run = service.run_multicase_frame(payload)
    cut = member_cut(run, "CUSTOM", 5, 1.37)
    assert len(cut) == 6
    # Formula independently evaluates each source at the exact SAME location.
    source_cuts = []
    for source in run.result.inputs.sources:
        frame = source_frame(source.source).result
        member = next(m for m in frame.members if m.tag == 5)
        group = next(g for g in frame.member_stations if g.member_tag == 5)
        fx, fy, fz, mx, my, mz = member.local_end_actions[:6]
        q, x = group.local_z_load_kn_m, 1.37
        source_cuts.append((-fx, -fy, -fz - q * x, -mx, -my - fz * x - q * x * x / 2, -mz + fy * x))
    for index in range(6):
        expected = sum(
            f * c[index] for f, c in zip([1.2, 1.2, 1.2, -0.36], source_cuts, strict=True)
        )
        assert cut[index] == pytest.approx(expected, abs=1e-9)
    report = service.multicase_member_report(run, 5, 1.37)
    assert "NOT MEMBER DESIGN" in report and "CUSTOM" in report
    assert "All six entries in each line are concurrent" in report
    assert "NEVER join unrelated extrema" in report
    extrema = member_extrema(run, 5)
    assert len(extrema) == 6
    for extreme in extrema:
        for key in ("minimum", "maximum"):
            combo, x, actions = extreme[key]
            assert actions == pytest.approx(member_cut(run, combo, 5, x))
    for bad_tag, bad_x in ((0, 0), (5, -1), (5, 4.01), (5, float("nan")), (True, 1)):
        with pytest.raises((InputOutOfRange, ValueError)):
            service.multicase_member_report(run, bad_tag, bad_x)


def test_rehashed_response_forgery_and_wrong_scope_refused(sources):
    run = service.run_multicase_frame(
        request(sources, [{"name": "C", "factors": [1.0, 1.0, 1.0, 1.0]}])
    )
    for mutate in (
        lambda d: d["result"]["combinations"][0]["members"][0]["local_end_actions"].__setitem__(
            0, 10.0
        ),
        lambda d: d["result"]["combinations"][0]["supports"][0]["reaction"].__setitem__(0, 10.0),
        lambda d: d["result"]["inputs"]["combinations"][0]["factors"].__setitem__(0, 1.1),
        lambda d: d["result"].__setitem__("verified_code_compliance", True),
    ):
        forged = run.model_dump(mode="json")
        mutate(forged)
        forged["result_hash"] = content_hash(forged["result"])
        with pytest.raises(InputOutOfRange):
            service.validate_multicase_frame_run(forged)


def test_rehashed_source_displacement_is_caught_by_actual_replay(sources):
    payload = request(sources, [{"name": "C", "factors": [1.0, 0.0, 0.0, 0.0]}])
    forged = payload["sources"][0]["source"]
    forged["result"]["nodes"][-1]["displacement"][0] += 0.01
    forged["result_hash"] = content_hash(forged["result"])
    # The altered value can be internally well-formed; replay against the model must reject it.
    service.validate_multicase_frame_input(payload)
    with pytest.raises(SolverFailure, match="replayed source"):
        service.run_multicase_frame(payload)


@pytest.fixture(scope="module")
def patterned_sources():
    grid = frame_input()
    surface = service.run_surface_load_takedown(
        {
            "x_bays": 1,
            "y_bays": 1,
            "storeys": 1,
            "bay_x_m": grid["bay_x_m"],
            "bay_y_m": grid["bay_y_m"],
            "span_direction": "X",
            "dead_kn_m2": [6.0],
            "imposed_kn_m2": [2.0],
            "scope_confirmed": True,
        }
    )
    surface_frame = service.run_surface_frame(
        {"grid": grid, "surface_run": surface.model_dump(mode="json"), "component": "DEAD"}
    )
    lateral = service.run_prescribed_lateral(
        {
            "grid": grid,
            "direction": "X",
            "signed_total_force_kn": 30,
            "eccentricity_m": 0.7,
            "height_exponent": 2.0,
            "storey_weights_kn": [100.0],
        }
    )
    return [
        {"name": name, "source": source.model_dump(mode="json")}
        for name, source in (("SURF", surface_frame), ("SIDE", lateral))
    ]


def test_mixed_patterned_sources_replay_unchanged_in_spawned_worker(patterned_sources, tmp_path):
    data = request(patterned_sources, [{"name": "MIXED", "factors": [1.2, -0.8]}])
    direct = service.run_multicase_frame(data)
    events = collect(service.start_multicase_frame_job(data))
    assert not [event for event in events if event.kind == "error"]
    assert next(event.run for event in events if event.kind == "result") == direct
    for entry in direct.result.inputs.sources:
        path = tmp_path / (entry.name + ".frame.json")
        service.save_grid_frame_result(path, entry.source)
        assert service.open_multicase_source(path) == entry.source
    assert len(member_cut(direct, "MIXED", 5, 2.0)) == 6


@pytest.mark.parametrize("source_index", [0, 1], ids=["surface", "prescribed-lateral"])
def test_rehashed_patterned_source_node_forgery_is_refused_by_replay(
    patterned_sources, source_index
):
    selected = copy.deepcopy(patterned_sources[source_index])
    outer = selected["source"]
    case = outer["result"]["case"]
    # Vertical displacement is not part of the lateral-only translation summary, and
    # changing it leaves topology, actions and both six-force balances untouched.
    case["result"]["nodes"][-1]["displacement"][2] += 0.01
    case["result_hash"] = content_hash(case["result"])
    outer["result_hash"] = content_hash(outer["result"])
    data = request([selected], [{"name": "C", "factors": [1.0]}])
    service.validate_multicase_frame_input(data)
    with pytest.raises(SolverFailure, match="replayed source"):
        service.run_multicase_frame(data)


def test_input_validation_and_manual_table_refuse_implicit_data(sources):
    valid = request(sources, [{"name": "C", "factors": [1.0, 0.0, 0.0, 0.0]}])
    variants = [
        valid | {"scope_confirmed": False},
        valid | {"scope_confirmed": 1},
        valid | {"basis_reference": " "},
        valid | {"sources": [sources[0], sources[0]]},
        valid | {"combinations": [{"name": "C", "factors": [0.0, 0.0, 0.0, 0.0]}]},
        valid | {"combinations": [{"name": "C", "factors": [1.0, 0.0, 0.0]}]},
        valid | {"combinations": [{"name": "C", "factors": [float("nan"), 0.0, 0.0, 0.0]}]},
        valid | {"combinations": [{"name": "C", "factors": [11.0, 0.0, 0.0, 0.0]}]},
        valid | {"combinations": [{"name": "C", "factors": [1.0, 0.0, 0.0, 0.0]}] * 2},
    ]
    for invalid in variants:
        with pytest.raises(InputOutOfRange):
            service.validate_multicase_frame_input(invalid)
    with pytest.raises(InputOutOfRange, match="explicit"):
        service.parse_multicase_frame_fields("test", sources, [["C", "1", "", "0", "0"]], True)
    parsed = service.parse_multicase_frame_fields(
        "test", sources, [["C", "1", "0", "0", "0"]], True
    )
    assert parsed.combinations[0].factors == (1, 0, 0, 0)
    mismatched = copy.deepcopy(sources)
    other = service.run_grid_frame(frame_input(bay_x_m=4.5, joint_fx_kn=3))
    mismatched[-1]["source"] = other.model_dump(mode="json")
    with pytest.raises(InputOutOfRange, match="incompatible"):
        service.validate_multicase_frame_input(request(mismatched))


def test_new_only_files_source_snapshot_and_spawned_worker(sources, tmp_path):
    data = request(sources, [{"name": "C", "factors": [1.0, 0.5, -1.0, 0.3]}])
    events = collect(service.start_multicase_frame_job(data))
    assert not [e for e in events if e.kind == "error"]
    run = next(e.run for e in events if e.kind == "result")
    path, report, member = (
        tmp_path / "set.combinations.json",
        tmp_path / "report.txt",
        tmp_path / "member.txt",
    )
    service.save_multicase_frame_result(path, run)
    assert service.open_multicase_frame_inputs(path) == run.result.inputs
    service.save_multicase_frame_report(report, run)
    service.save_multicase_member_report(member, run, 5, 2.0)
    assert "100:30" in report.read_text(encoding="utf8")
    assert "SELECTED x" in member.read_text(encoding="utf8")
    for target, action in (
        (path, service.save_multicase_frame_result),
        (report, service.save_multicase_frame_report),
    ):
        with pytest.raises(FileExistsError):
            action(target, run)
    source_file = tmp_path / "source.frame.json"
    service.save_grid_frame_result(source_file, sources[0]["source"])
    assert (
        service.open_multicase_source(source_file).result_hash
        == sources[0]["source"]["result_hash"]
    )
    assert path.stat().st_size < frame_multicase.MULTICASE_FILE_BYTES
    job = service.start_multicase_frame_job(data)
    job.cancel()
    assert [e.kind for e in collect(job)] == ["cancelled"]


def test_old_and_new_catalogue_digests_do_not_invalidate_code_free_frame_replay(sources):
    # Earlier snapshots consumed no constants; inventory-only changes must not strand them.
    mixed = copy.deepcopy(sources)
    previous_digest = "9001a92a524dec780312f22560185a5295aae7b20f20f4bb2e2e3aa55c47e604"
    for entry in mixed[:2]:
        source = entry["source"]
        assert not source["result"]["code_usage"]["constants"]
        source["result"]["code_usage"]["data_digest"] = previous_digest
        source["result_hash"] = content_hash(source["result"])
    run = service.run_multicase_frame(request(mixed))
    assert len(run.result.combinations) == 13
    assert run.result.inputs.sources[0].source.result.code_usage.data_digest == previous_digest
    assert run.result.inputs.sources[2].source.result.code_usage.data_digest != previous_digest
