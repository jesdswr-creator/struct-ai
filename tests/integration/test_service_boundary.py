import subprocess
import sys

import pytest

from struct_ai.design.footing import design_footing
from struct_ai.design.slab import design_slab
from struct_ai.design.staircase import design_staircase
from struct_ai.services import engine_service


def test_capabilities_never_claim_building_design():
    status = engine_service.get_engine_status()
    assert not status.building_design_available
    assert "not implemented" in status.message
    assert status.draft_uls_load_effect_combinations_available
    assert "native one-location form" in status.message
    assert status.draft_beam_flexure_available
    assert status.ollama_integration_available
    assert not status.whole_building_assistant_available
    assert not status.model_weights_bundled
    assert engine_service.list_code_constants().records
    assert all(not r.data.verified for r in engine_service.list_code_constants().records)


@pytest.mark.parametrize(
    "building_request", [None, {}, {"storeys": 7}, {"structural_system": "flat slab"}]
)
def test_every_building_request_is_refused_while_unimplemented(building_request):
    with pytest.raises(NotImplementedError, match="No design") as refusal:
        engine_service.design_building(building_request)
    assert "experimental mechanics are not building design" in str(refusal.value)


@pytest.mark.parametrize("function", [design_slab, design_footing, design_staircase])
def test_out_of_v1_design_stubs_never_return_fake_numbers(function):
    with pytest.raises(NotImplementedError, match="outside v1"):
        function()


def test_importing_service_does_not_import_heavy_or_llm_dependencies():
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; from struct_ai.services import engine_service; "
            "assert not any(n.startswith(('openseespy', 'PySide6', 'ollama', 'torch')) "
            "for n in sys.modules); assert not engine_service.get_engine_status()"
            ".building_design_available",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )
    assert completed.returncode == 0, completed.stderr


def test_deterministic_section_does_not_import_assistant_or_network_adapter():
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "\n".join(
                (
                    "import sys",
                    "from struct_ai.services import engine_service as s",
                    "f = s.load_section_sample('flexure_design', 'SAMPLE_beam_rectangular')",
                    "f['acknowledge_unverified'] = 'true'",
                    "run = s.run_section_form('flexure_design', f)",
                    "assert run.result_hash",
                    "assert not any(n.startswith(('struct_ai.services.ollama_client', "
                    "'struct_ai.services.section_assistant', 'struct_ai.services.assistant_jobs', "
                    "'PySide6', 'torch', 'ollama')) for n in sys.modules)",
                )
            ),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )
    assert completed.returncode == 0, completed.stderr


def test_column_pipeline_remains_deterministic_without_qt_solver_or_ai_imports():
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "\n".join(
                (
                    "import sys",
                    "from struct_ai.services import engine_service as s",
                    "f = s.load_section_sample('column_interaction', 'SAMPLE_column_biaxial')",
                    "a = s.run_section_form('column_interaction', f)",
                    "b = s.run_section_form('column_interaction', f)",
                    "assert a == b",
                    "assert not any(n.startswith(('struct_ai.services.section_assistant', "
                    "'struct_ai.services.ollama_client', 'PySide6', 'openseespy', 'torch')) "
                    "for n in sys.modules)",
                )
            ),
        ],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
