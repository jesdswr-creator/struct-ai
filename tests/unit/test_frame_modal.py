"""Modal mechanics only: hand identities, independent stiffness and refusal tests."""

from __future__ import annotations

import copy
import math

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input
from tests.frame_modal_reference import eigenvalues, flexibility, jacobi_eigenvalues
from tests.modal_fixture import modal_input


def test_jacobi_reference_on_hand_two_degree_matrix():
    assert jacobi_eigenvalues([[2.0, 1.0], [1.0, 2.0]]) == pytest.approx([1.0, 3.0])


@pytest.mark.parametrize("case", ["offset", "centred", "repeated"])
def test_eigenvalues_and_every_shape_against_independent_flexibility(case):
    grid = frame_input(storeys=2)
    data = modal_input(2, grid=grid)
    if case == "centred":
        for floor in data["modal_floors"]:
            floor["centre_x_m"], floor["centre_y_m"] = 2.0, 2.5
    elif case == "repeated":
        grid = frame_input(storeys=2, bay_y_m=4.0, column_y_mm=400.0)
        data = modal_input(2, grid=grid)
        for floor in data["modal_floors"]:
            floor.update(
                mass_kn_s2_per_m=100.0,
                polar_mass_kn_m_s2=1000.0,
                centre_x_m=2.0,
                centre_y_m=2.0,
                beam_inertia_factor=1.0,
                column_inertia_factor=1.0,
            )
    run = service.run_modal_frame(data)
    matrix, coords, full_columns = flexibility(data)
    expected_eigenvalues, masses = eigenvalues(data, matrix)
    assert [mode.eigenvalue_per_s2 for mode in run.result.modes] == pytest.approx(
        expected_eigenvalues, rel=3e-8, abs=1e-8
    )
    assert len(run.result.modes) == 6
    assert run.result.cumulative_effective_mass_ratio_x == pytest.approx(1, abs=1e-8)
    assert run.result.cumulative_effective_mass_ratio_y == pytest.approx(1, abs=1e-8)
    for mode in run.result.modes:
        assert mode.period_s == pytest.approx(2 * math.pi / math.sqrt(mode.eigenvalue_per_s2))
        floor_shape = [v for floor in mode.floor_shapes for v in (floor.ux, floor.uy, floor.rz)]
        inertia = [mass * value for mass, value in zip(masses, floor_shape, strict=True)]
        # F M phi = phi/lambda, at every mass-centre DOF, using the independently
        # assembled stiffness/flexibility rather than the production verifier.
        for index, row in enumerate(matrix):
            response = sum(value * force for value, force in zip(row, inertia, strict=True))
            assert mode.eigenvalue_per_s2 * response == pytest.approx(
                floor_shape[index], rel=3e-8, abs=2e-10
            )
        for node in mode.node_shapes:
            index = coords.index(node.position_m)
            for dof in range(6):
                displacement = sum(
                    full_columns[col][6 * index + dof] * force for col, force in enumerate(inertia)
                )
                assert mode.eigenvalue_per_s2 * displacement == pytest.approx(
                    node.shape[dof], rel=3e-8, abs=2e-10
                )
    if case == "repeated":
        modes = run.result.modes
        # Repeated modes may rotate arbitrarily. Their pairwise total participation
        # is invariant; no single eigenvector direction is treated as canonical.
        pairs = [(modes[1], modes[2]), (modes[4], modes[5])]
        for left, right in pairs:
            assert left.eigenvalue_per_s2 == pytest.approx(right.eigenvalue_per_s2, rel=1e-10)
            assert sum(m.effective_mass_ratio_x for m in (left, right)) == pytest.approx(
                sum(m.effective_mass_ratio_y for m in (left, right)), abs=1e-9
            )
    if case == "offset":
        assert any(abs(f.rz) > 1e-5 for m in run.result.modes for f in m.floor_shapes)
    report = service.grid_frame_report(run)
    for text in (
        "NOT SEISMIC CODE ANALYSIS",
        "NOT A BUILDING DESIGN",
        "NOT physical displacements",
        "repeated-eigenvalue",
        "cannot be transferred",
        run.result_hash,
    ):
        assert text in report
    assert service.validate_grid_frame_run(run) == run


@pytest.mark.parametrize("lower_mass,lower_polar", [(0.01, 1e9), (1e6, 0.01)])
def test_high_contrast_mass_boundaries_against_independent_flexibility(lower_mass, lower_polar):
    # Deliberately extreme numerical tests, NOT realistic mass distributions or code limits.
    data = modal_input(2)
    for index, floor in enumerate(data["modal_floors"]):
        floor.update(
            mass_kn_s2_per_m=lower_mass if not index else 1e4 / lower_mass,
            polar_mass_kn_m_s2=lower_polar if not index else 1e7 / lower_polar,
            beam_inertia_factor=0.01 if not index else 1.0,
            column_inertia_factor=1.0 if not index else 0.01,
        )
    run = service.run_modal_frame(data)
    matrix, _coords, _full_columns = flexibility(data)
    expected, _masses = eigenvalues(data, matrix)
    assert [mode.eigenvalue_per_s2 for mode in run.result.modes] == pytest.approx(
        expected, rel=3e-8, abs=1e-12
    )
    assert [mode.period_s for mode in run.result.modes] == pytest.approx(
        [2 * math.pi / math.sqrt(value) for value in expected], rel=3e-8
    )
    assert service.validate_grid_frame_run(run) == run


def test_mass_scaling_changes_periods_but_not_modal_mass_ratios():
    data = modal_input(2)
    first = service.run_modal_frame(data).result
    heavier = copy.deepcopy(data)
    for floor in heavier["modal_floors"]:
        floor["mass_kn_s2_per_m"] *= 4
        floor["polar_mass_kn_m_s2"] *= 4
    second = service.run_modal_frame(heavier).result
    for a, b in zip(first.modes, second.modes, strict=True):
        assert b.eigenvalue_per_s2 == pytest.approx(a.eigenvalue_per_s2 / 4, rel=2e-8)
        assert b.period_s == pytest.approx(2 * a.period_s, rel=2e-8)
        assert b.effective_mass_ratio_x == pytest.approx(a.effective_mass_ratio_x, abs=2e-9)
        assert b.effective_mass_ratio_y == pytest.approx(a.effective_mass_ratio_y, abs=2e-9)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.update(scope_confirmed=False),
        lambda d: d.update(scope_confirmed=1),
        lambda d: d.update(extra=1),
        lambda d: d["grid"].update(joint_fx_kn=1e-18),
        lambda d: d["modal_floors"].pop(),
        lambda d: d["modal_floors"][0].update(mass_kn_s2_per_m=0),
        lambda d: d["modal_floors"][0].update(mass_kn_s2_per_m=math.nan),
        lambda d: d["modal_floors"][0].update(polar_mass_kn_m_s2=0),
        lambda d: d["modal_floors"][0].update(centre_x_m=4.000001),
        lambda d: d["modal_floors"][0].update(centre_y_m=-0.1),
        lambda d: d["modal_floors"][0].update(beam_inertia_factor=0),
        lambda d: d["modal_floors"][0].update(column_inertia_factor=math.inf),
        lambda d: d["modal_floors"][0].update(unexpected=0),
    ],
)
def test_invalid_or_unconfirmed_inputs_refuse(mutate):
    data = modal_input(2)
    mutate(data)
    with pytest.raises(InputOutOfRange):
        service.validate_modal_frame_input(data)


def _rehash(payload):
    payload["result_hash"] = content_hash(payload["result"])
    return payload


@pytest.mark.parametrize(
    "change",
    [
        "eigenvalue",
        "period",
        "floor_shape",
        "node_shape",
        "fixed_node",
        "participation",
        "ratio",
        "total",
        "centre",
        "factor",
        "missing_mode",
        "duplicate_mode",
        "flag",
        "geometry",
        "overflow_shape",
        "overflow_free_translation",
        "overflow_free_rotation",
    ],
)
def test_rehashed_tampering_is_refused(change):
    payload = service.run_modal_frame(modal_input(2)).model_dump(mode="json")
    result = payload["result"]
    mode = result["modes"][0]
    if change == "eigenvalue":
        mode["eigenvalue_per_s2"] *= 1.1
        mode["frequency_hz"] = math.sqrt(mode["eigenvalue_per_s2"]) / (2 * math.pi)
        mode["period_s"] = 1 / mode["frequency_hz"]
    elif change == "period":
        mode["period_s"] *= 1.1
    elif change == "floor_shape":
        mode["floor_shapes"][0]["rz"] += 0.1
    elif change == "node_shape":
        mode["node_shapes"][4]["shape"][2] += 0.01
    elif change == "fixed_node":
        mode["node_shapes"][0]["shape"][1] = 0.01
    elif change == "participation":
        mode["participation_x"] += 1
    elif change == "ratio":
        mode["effective_mass_ratio_x"] += 0.1
    elif change == "total":
        result["total_mass_kn_s2_per_m"] *= 1.1
    elif change == "centre":
        result["inputs"]["modal_floors"][0]["centre_x_m"] += 0.2
    elif change == "factor":
        result["inputs"]["modal_floors"][0]["beam_inertia_factor"] = 0.9
    elif change == "missing_mode":
        result["modes"].pop()
    elif change == "duplicate_mode":
        result["modes"][1] = copy.deepcopy(mode)
        result["modes"][1]["number"] = 2
    elif change == "flag":
        result["response_spectrum_available"] = True
    elif change == "geometry":
        mode["node_shapes"][1]["position_m"][0] += 1
    elif change == "overflow_shape":
        mode["floor_shapes"][0]["ux"] = 1e308
        mode["node_shapes"][4]["shape"][0] = 1e308
    elif change == "overflow_free_translation":
        mode["node_shapes"][4]["shape"][2] = 1e308
    elif change == "overflow_free_rotation":
        mode["node_shapes"][4]["shape"][3] = 1e308
    with pytest.raises(InputOutOfRange):
        service.validate_grid_frame_run(_rehash(payload))


def test_modal_modes_cannot_be_mixed_into_static_combinations_or_building_design(tmp_path):
    run = service.run_modal_frame(modal_input(1))
    path = tmp_path / "modal.frame.json"
    service.save_grid_frame_result(path, run)
    with pytest.raises(InputOutOfRange):
        service.open_multicase_source(path)
    with pytest.raises(InputOutOfRange):
        service.validate_multicase_frame_input(
            {
                "basis_reference": "Synthetic modal source is not a signed static case",
                "sources": [{"name": "MODE", "source": run.model_dump(mode="json")}],
                "combinations": [{"name": "C", "factors": [1.0]}],
                "scope_confirmed": True,
            }
        )
    with pytest.raises(NotImplementedError, match="not implemented"):
        service.design_building(run)


def test_explicit_form_and_input_only_persistence(tmp_path):
    data = modal_input(2)
    grid_fields = {
        key: str(value) for key, value in data["grid"].items() if key != "scope_confirmed"
    }
    fields = {
        key: ", ".join(str(floor[key]) for floor in data["modal_floors"])
        for key in data["modal_floors"][0]
    }
    checked = service.parse_modal_frame_fields(grid_fields, fields, True)
    assert checked == service.validate_modal_frame_input(data)
    for bad in (
        fields | {"mass_kn_s2_per_m": ""},
        fields | {"mass_kn_s2_per_m": "100"},
        fields | {"mass_kn_s2_per_m": "100, NaN"},
        fields | {"mass_kn_s2_per_m": "100, 100,"},
        fields | {"unknown": "1"},
    ):
        with pytest.raises(InputOutOfRange):
            service.parse_modal_frame_fields(grid_fields, bad, True)
    with pytest.raises(InputOutOfRange):
        service.parse_modal_frame_fields(grid_fields, fields, False)
    run = service.run_modal_frame(checked)
    path = tmp_path / "modal.frame.json"
    service.save_grid_frame_result(path, run)
    with pytest.raises(FileExistsError):
        service.save_grid_frame_result(path, run)
    restored = service.open_grid_frame_inputs(path)
    assert restored == checked
    assert service.grid_frame_modal_fields_for_open(restored) == fields
    assert service.grid_frame_lateral_fields_for_open(restored) is None
    assert service.grid_frame_fields_for_open(restored) == (
        service.grid_frame_fields_from_input(checked.grid),
        None,
    )
