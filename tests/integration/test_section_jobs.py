import subprocess
import sys

import pytest

from struct_ai.services import engine_service as service
from tests.integration.test_diagnostic_jobs import collect


@pytest.mark.parametrize("tool", service.list_section_tools(), ids=lambda tool: tool.id)
def test_actual_spawned_section_job_matches_direct_pipeline(tool):
    sample = service.list_section_samples(tool.id)[0]
    fields = service.load_section_sample(tool.id, sample.id)
    events = collect(service.start_section_job(tool.id, fields))
    terminal = [event for event in events if event.kind != "progress"]
    assert len(terminal) == 1
    assert terminal[0].kind == "result"
    assert terminal[0].run == service.run_section_form(tool.id, fields)
    assert len([event for event in events if event.kind == "progress"]) == 3


def test_real_section_validation_failure_is_structured_and_contains_no_partial_result():
    fields = service.load_section_sample("development_length", "SAMPLE_beam_development_length")
    fields["bar_diameter_mm"] = "not a number"
    events = collect(service.start_section_job("development_length", fields))
    terminal = [event for event in events if event.kind != "progress"]
    assert [event.kind for event in terminal] == ["error"]
    assert terminal[0].error["type"] == "InputOutOfRange"
    assert all(key in terminal[0].error for key in ("clause", "value", "limit"))
    assert "Traceback" in terminal[0].technical_details


def test_section_cancel_and_actual_child_death_are_distinct():
    fields = service.load_section_sample("flexure_design", "SAMPLE_beam_rectangular")
    job = service.start_section_job("flexure_design", fields)
    job.cancel()
    assert [event.kind for event in collect(job)] == ["cancelled"]
    job = service.start_section_job("flexure_design", fields)
    job._process.terminate()
    terminal = [event for event in collect(job) if event.kind != "progress"]
    assert [event.kind for event in terminal] == ["error"]
    assert terminal[0].error["type"] == "WorkerExited"
    assert service.run_section_form("flexure_design", fields).result.checks


def test_desktop_service_path_never_loads_qt_solver_or_llm():
    command = """
import sys
from struct_ai.services import engine_service as service
for tool in service.list_section_tools():
    sample = service.list_section_samples(tool.id)[0]
    fields = service.load_section_sample(tool.id, sample.id)
    run = service.run_section_form(tool.id, fields)
    assert service.section_report(run)
for key in sys.modules:
    assert not key.startswith(("PySide6", "openseespy", "ollama", "torch", "numpy"))
"""
    result = subprocess.run(
        [sys.executable, "-c", command], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
