"""Physical-axis mapping for a limited selected-cut section-form handoff."""

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.services import engine_service as service
from tests.frame_fixture import frame_input


def single(data):
    source = service.run_grid_frame(data)
    return service.run_multicase_frame(
        {
            "basis_reference": "Synthetic mapping test only",
            "sources": [{"name": "A", "source": source.model_dump(mode="json")}],
            "combinations": [{"name": "C", "factors": [1.0]}],
            "scope_confirmed": True,
        }
    )


def test_column_action_mapping_retains_one_concurrent_cut_and_no_other_inputs():
    run = single(frame_input(joint_fz_kn=-10, joint_fx_kn=3, joint_fy_kn=5))
    draft = service.prepare_multicase_section_action_draft(run, "C", 1, 1.2)
    fx, _fy, _fz, _mx, my, mz = draft["local_cut_actions"]
    assert draft["tool_id"] == "column_interaction"
    assert float(draft["fields"]["factored_compression_kn"]) == -fx
    assert float(draft["fields"]["factored_moment_x_kn_m"]) == -mz
    assert float(draft["fields"]["factored_moment_y_kn_m"]) == -my
    assert set(draft["fields"]) == {
        "calculation_label",
        "factored_compression_kn",
        "factored_moment_x_kn_m",
        "factored_moment_y_kn_m",
    }
    assert run.result_hash[:16] in draft["fields"]["calculation_label"]


def test_column_section_axis_signs_follow_compressive_force_at_positive_faces():
    # An actual compression N on the +global Z face at x>0,y>0 produces
    # global (Mx,My)=(-N*y,+N*x). The frame column local axes are x=+Z,y=-Y,z=+X.
    # Thus local (Fx,My,Mz)=(-N,-N*x,-N*y). The section convention is
    # +Mx compresses +y and +My compresses +x: (-Mz,-My)=(N*y,N*x).
    n, x, y = 100.0, 0.2, 0.3
    local_fx, local_my, local_mz = -n, -n * x, -n * y
    assert -local_fx == n
    assert -local_mz == n * y
    assert -local_my == n * x


def test_exact_pure_beam_cut_maps_top_compression_and_tiny_coupling_is_not_rounded(monkeypatch):
    from struct_ai.services import frame_multicase

    run = single(frame_input(x_beam_down_kn_m=10))
    # Isolate the axis conversion from the actual frame solver: a negative local My
    # acts as top compression on the +x cut. In real frames even small coupling is refused.
    monkeypatch.setattr(frame_multicase, "member_cut", lambda *_args: (0, 5, -12, 0, -100, 0))
    draft = service.prepare_multicase_section_action_draft(run, "C", 5, 2.0)
    assert draft["tool_id"] == "flexure_assessment"
    assert float(draft["fields"]["factored_moment_kn_m"]) == 100
    assert float(draft["fields"]["axial_force_kn"]) == 0
    monkeypatch.setattr(frame_multicase, "member_cut", lambda *_args: (1e-15, 5, -12, 0, -100, 0))
    with pytest.raises(InputOutOfRange, match="cannot represent"):
        service.prepare_multicase_section_action_draft(run, "C", 5, 2.0)
    monkeypatch.setattr(frame_multicase, "member_cut", lambda *_args: (0, 5, -12, 0, 0, 0))
    with pytest.raises(InputOutOfRange, match="numerical domain"):
        service.prepare_multicase_section_action_draft(run, "C", 5, 2.0)


def test_tension_column_and_coupled_beam_are_refused_without_rounding():
    tension = single(frame_input(joint_fz_kn=10))
    with pytest.raises(InputOutOfRange, match="tension"):
        service.prepare_multicase_section_action_draft(tension, "C", 1, 0.0)
    gravity = single(frame_input(x_beam_down_kn_m=10, y_beam_down_kn_m=15))
    with pytest.raises(InputOutOfRange, match="cannot represent"):
        service.prepare_multicase_section_action_draft(gravity, "C", 5, 2.0)
    with pytest.raises(InputOutOfRange):
        service.prepare_multicase_section_action_draft(gravity, "C", 1, -0.01)
