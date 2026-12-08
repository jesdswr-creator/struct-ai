"""Independent bounded mechanics, input, isolation, integrity and refusal tests."""

from __future__ import annotations

import json
import math

import pytest

from struct_ai.arms.domain_lock import DOMAIN_LOCK
from struct_ai.arms.grid_frame import rectangular_torsion_j
from struct_ai.exceptions import InputOutOfRange, SolverFailure
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input
from tests.frame_reference import portal


@pytest.mark.parametrize("name", list(frame_input()))
def test_every_field_is_required(name):
    data = frame_input()
    del data[name]
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_input(data)


@pytest.mark.parametrize("bad", [False, 1, "true", None])
def test_scope_confirmation_must_be_explicit_true(bad):
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_input(frame_input(scope_confirmed=bad))


@pytest.mark.parametrize(
    "field,value",
    [
        ("x_bays", 0),
        ("x_bays", 4),
        ("y_bays", 4),
        ("storeys", 5),
        ("bay_x_m", 0.5),
        ("bay_y_m", 13),
        ("storey_height_m", 1),
        ("beam_width_mm", 99),
        ("beam_depth_mm", 1900),
        ("column_x_mm", 1900),
        ("elastic_modulus_mpa", 0),
        ("poisson_ratio", -0.1),
        ("poisson_ratio", 0.5),
        ("joint_fz_kn", float("nan")),
        ("joint_fx_kn", float("inf")),
        ("joint_fy_kn", 10001),
        ("x_beam_down_kn_m", -1001),
        ("storeys", 1.5),
        ("x_bays", True),
    ],
)
def test_invalid_inputs_refuse(field, value):
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_input(frame_input(**{field: value}))


@pytest.mark.parametrize(
    "overrides",
    [
        {"bay_x_m": 1.0, "column_x_mm": 1000.0},
        {"bay_y_m": 1.0, "column_y_mm": 1000.0},
        {"storey_height_m": 2.0, "beam_depth_mm": 2000.0},
        {"bay_x_m": 1.0, "beam_width_mm": 1000.0},
    ],
)
def test_overlapping_centreline_geometry_refuses(overrides):
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_input(frame_input(**overrides))


def test_form_never_invents_missing_zero_or_scope():
    data = frame_input()
    fields = {key: str(value) for key, value in data.items() if key != "scope_confirmed"}
    assert service.parse_grid_frame_fields(fields, True) == service.validate_grid_frame_input(data)
    with pytest.raises(InputOutOfRange):
        service.parse_grid_frame_fields(fields | {"joint_fx_kn": ""}, True)
    with pytest.raises(InputOutOfRange):
        service.parse_grid_frame_fields(fields, False)
    with pytest.raises(InputOutOfRange):
        service.parse_grid_frame_fields(fields | {"x_bays": "1.0"}, True)
    with pytest.raises(InputOutOfRange):
        service.parse_grid_frame_fields(fields | {"joint_fx_kn": "NaN"}, True)
    with pytest.raises(InputOutOfRange):
        service.parse_grid_frame_fields(fields | {"extra": "0"}, True)


def test_solid_rectangle_torsion_series_square_and_thin_rectangle():
    # Classical exact-series square J/a⁴; thin limit J/(a*b³/3) approaches 1.
    assert rectangular_torsion_j(1.0, 1.0) == pytest.approx(0.14057701496, rel=2e-9)
    assert rectangular_torsion_j(4.0, 0.01) / (4.0 * 0.01**3 / 3) == pytest.approx(
        0.9984243778, rel=1e-8
    )
    assert rectangular_torsion_j(0.3, 0.5) == rectangular_torsion_j(0.5, 0.3)
    for bad in (0.0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            rectangular_torsion_j(bad, 0.3)


@pytest.mark.parametrize("levels", [1, 2, 4])
@pytest.mark.parametrize("p", [-100.0, 35.0])
def test_uniform_vertical_joint_forces_match_hand_axial_solution(levels, p):
    data = frame_input(storeys=levels, joint_fz_kn=p)
    run = service.run_grid_frame(data)
    r = run.result
    ea = 25000 * 1000 * 0.4 * 0.5  # kN/m² * m²
    h = 3.0
    for node in r.nodes:
        expected = p * h / ea * sum(levels - k for k in range(node.storey))
        assert node.displacement[2] == pytest.approx(expected, abs=1e-13)
        assert node.displacement[0] == pytest.approx(0.0, abs=1e-13)
        assert node.displacement[1] == pytest.approx(0.0, abs=1e-13)
    assert all(s.reaction[2] == pytest.approx(-levels * p, abs=1e-8) for s in r.supports)
    assert r.applied_resultant[2] == pytest.approx(4 * levels * p)
    assert not r.code_usage.constants
    assert not r.building_design_available and not r.verified_code_compliance


@pytest.mark.parametrize("direction", ["x", "y"])
@pytest.mark.parametrize(
    "horizontal,vertical,downward", [(18.0, -45.0, 12.0), (-13.0, 10.0, -6.0), (0.0, 0.0, 15.0)]
)
def test_independent_2d_portal_matches_3d_displacements_reactions_and_end_forces(
    direction, horizontal, vertical, downward
):
    """Two identical parallel portals; independent stiffness reference includes fixed-end loads."""
    data = frame_input(
        joint_fx_kn=horizontal if direction == "x" else 0,
        joint_fy_kn=horizontal if direction == "y" else 0,
        joint_fz_kn=vertical,
        x_beam_down_kn_m=downward if direction == "x" else 0,
        y_beam_down_kn_m=downward if direction == "y" else 0,
    )
    result = service.run_grid_frame(data).result
    # Independent calculations, not derived from production-section properties.
    length = data[f"bay_{direction}_m"]
    beam_a = 0.3 * 0.5
    beam_i = 0.3 * 0.5**3 / 12
    col_a = 0.4 * 0.5
    col_i = (0.5 * 0.4**3 / 12) if direction == "x" else (0.4 * 0.5**3 / 12)
    disp, reactions, beam_force = portal(
        length, 3, 25_000_000, beam_a, beam_i, col_a, col_i, horizontal, vertical, downward
    )
    plane_nodes = [n for n in result.nodes if n.position_m[1 if direction == "x" else 0] == 0]
    plane_nodes.sort(key=lambda n: (n.storey, n.position_m[0 if direction == "x" else 1]))
    for n, node in enumerate(plane_nodes):
        # In X-Z the positive 2D rotation is -global Y; in Y-Z it is +global X.
        actual = (
            node.displacement[0 if direction == "x" else 1],
            node.displacement[2],
            -node.displacement[4] if direction == "x" else node.displacement[3],
        )
        assert actual == pytest.approx(disp[n * 3 : n * 3 + 3], rel=2e-9, abs=1e-12)
    supports = [s for s in result.supports if s.position_m[1 if direction == "x" else 0] == 0]
    supports.sort(key=lambda s: s.position_m[0 if direction == "x" else 1])
    for n, support in enumerate(supports):
        actual = (
            support.reaction[0 if direction == "x" else 1],
            support.reaction[2],
            -support.reaction[4] if direction == "x" else support.reaction[3],
        )
        assert actual == pytest.approx(reactions[n * 3 : n * 3 + 3], rel=2e-9, abs=1e-9)
    beam = next(
        m
        for m in result.members
        if m.kind == f"{direction}_beam" and m.node_i == plane_nodes[2].tag
    )
    f = beam.local_end_actions
    assert (f[0], f[2], -f[4], f[6], f[8], -f[10]) == pytest.approx(beam_force, rel=2e-9, abs=1e-8)


def test_signed_3d_case_equilibrium_linearity_and_stiffness_scaling():
    data = frame_input(
        x_bays=2,
        y_bays=2,
        storeys=2,
        x_beam_down_kn_m=12,
        y_beam_down_kn_m=7,
        joint_fx_kn=3,
        joint_fy_kn=-2,
        joint_fz_kn=-5,
    )
    r = service.run_grid_frame(data).result
    neg = service.run_grid_frame(
        data
        | {
            k: -data[k]
            for k in (
                "x_beam_down_kn_m",
                "y_beam_down_kn_m",
                "joint_fx_kn",
                "joint_fy_kn",
                "joint_fz_kn",
            )
        }
    ).result
    twice_e = service.run_grid_frame(
        data | {"elastic_modulus_mpa": 2 * data["elastic_modulus_mpa"]}
    ).result
    nx, ny, levels = 3, 3, 2
    total_vertical = levels * (nx * ny * -5 - 2 * ny * 4 * 12 - 2 * nx * 5 * 7)
    assert r.applied_resultant[:3] == pytest.approx(
        (nx * ny * levels * 3, nx * ny * levels * -2, total_vertical)
    )
    for check in r.equilibrium:
        assert abs(check.residual) <= check.tolerance
    for a, b, c in zip(r.nodes, neg.nodes, twice_e.nodes, strict=True):
        assert b.displacement == pytest.approx(tuple(-x for x in a.displacement), abs=1e-12)
        assert c.displacement == pytest.approx(tuple(x / 2 for x in a.displacement), abs=1e-12)
    for a, b, c in zip(r.members, neg.members, twice_e.members, strict=True):
        assert b.local_end_actions == pytest.approx(
            tuple(-x for x in a.local_end_actions), abs=1e-8
        )
        assert c.local_end_actions == pytest.approx(a.local_end_actions, abs=1e-8)
    assert len(r.nodes) == 27 and len(r.members) == 42


def test_maximum_size_result_stays_below_worker_transport_limit():
    run = service.run_grid_frame(frame_input(x_bays=3, y_bays=3, storeys=4, joint_fz_kn=-10))
    assert len(run.result.nodes) == 80
    assert len(run.result.members) == 160
    assert len(run.model_dump_json().encode()) < 1_000_000


def test_busy_domain_refuses_without_destroying_other_model():
    assert DOMAIN_LOCK.acquire(blocking=False)
    try:
        with pytest.raises(SolverFailure, match="already running"):
            service.run_grid_frame(frame_input())
    finally:
        DOMAIN_LOCK.release()


def test_solver_failure_wipes_domain_and_subsequent_run_succeeds(monkeypatch):
    import openseespy.opensees as ops

    with monkeypatch.context() as patch:
        patch.setattr(ops, "analyze", lambda _steps: -1)
        with pytest.raises(SolverFailure, match="could not solve"):
            service.run_grid_frame(frame_input())
        assert ops.getNodeTags() == []
    assert service.run_grid_frame(frame_input()).result.nodes


@pytest.mark.parametrize(
    "method,output",
    [
        ("nodeDisp", [float("nan")] * 6),
        ("eleResponse", [float("nan")] * 12),
        ("nodeReaction", [0.0] * 6),
    ],
)
def test_nonfinite_or_imbalanced_solver_outputs_refuse(monkeypatch, method, output):
    import openseespy.opensees as ops

    monkeypatch.setattr(ops, method, lambda *_args: output)
    with pytest.raises(SolverFailure):
        service.run_grid_frame(frame_input(joint_fz_kn=-10))
    assert ops.getNodeTags() == []


def test_result_files_reopen_only_inputs_tampering_and_overwrite_refuse(tmp_path):
    run = service.run_grid_frame(frame_input(x_beam_down_kn_m=5, joint_fz_kn=-10))
    out = tmp_path / "case.frame.json"
    report = tmp_path / "case.txt"
    digest = service.save_grid_frame_result(out, run)
    assert len(digest) == 64
    assert service.open_grid_frame_inputs(out) == run.result.inputs
    assert service.validate_grid_frame_run(json.loads(out.read_text())) == run
    assert "NOT A BUILDING DESIGN" in service.grid_frame_report(run)
    service.save_grid_frame_report(report, run)
    assert report.read_text(encoding="utf-8") == service.grid_frame_report(run)
    before = out.read_bytes()
    with pytest.raises(FileExistsError):
        service.save_grid_frame_result(out, run)
    assert out.read_bytes() == before
    changed = json.loads(before)
    changed["result"]["inputs"]["joint_fz_kn"] = 123
    out.write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(InputOutOfRange, match="altered"):
        service.open_grid_frame_inputs(out)
    out.write_text('{"result":{},"result":{}}', encoding="utf-8")
    with pytest.raises(InputOutOfRange):
        service.open_grid_frame_inputs(out)


def test_hash_determinism_and_whole_building_remains_fail_closed():
    first = service.run_grid_frame(frame_input(joint_fx_kn=5))
    second = service.run_grid_frame(frame_input(joint_fx_kn=5))
    assert first.result_hash == second.result_hash
    assert math.isfinite(first.result.nodes[-1].displacement[0])
    with pytest.raises(NotImplementedError):
        service.design_building(None)
