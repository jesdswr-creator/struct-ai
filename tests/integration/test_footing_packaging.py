"""Actual installed/app entry points and frozen-verifier contracts, with no skipped environments."""

import json
import os
import subprocess
import sys
import sysconfig
from pathlib import Path

import pytest

from struct_ai.services import engine_service as service
from tests.footing_reference import axial_pad
from tools.smoke_frozen import isolated_environment
from tools.smoke_sections import validate_payload


@pytest.mark.parametrize("entry", ["installed", "app"])
@pytest.mark.parametrize(
    "case,expected_exit,error_type",
    [
        ("sample", 0, None),
        ("site", 1, None),
        ("punching", 1, None),
        ("current_code", 2, "MissingCodeValue"),
        ("scope", 2, "ScopeRefusal"),
        ("missing", 2, "InputOutOfRange"),
    ],
)
def test_real_footing_entry_matches_service_and_does_not_overwrite(
    tmp_path, entry, case, expected_exit, error_type
):
    script = Path(sysconfig.get_path("scripts")) / (
        "struct-ai-footing.exe" if os.name == "nt" else "struct-ai-footing"
    )
    assert script.is_file(), "Install the project; this no-skip gate exercises real entry points"
    request = axial_pad()
    if case == "site":
        request["provision"]["available_square_width_mm"] = 2500.0
    elif case == "punching":
        request["column"]["factored_compression_kn"] = 5000.0
    elif case == "current_code":
        request["source_basis"] = "CURRENT_AMENDED_CODE"
    elif case == "scope":
        request["axial_only_dry_isolated_scope_confirmed"] = False
    elif case == "missing":
        del request["soil"]["allowable_bearing_pressure_kpa"]
    cwd = tmp_path / "unrelated native footing input"
    cwd.mkdir()
    source, result, trace, failure = (
        cwd / name for name in ("input.json", "result.json", "trace.md", "error.json")
    )
    source.write_text(json.dumps(request), encoding="utf-8")
    command = (
        [str(script)] if entry == "installed" else [sys.executable, "-m", "struct_ai", "--footing"]
    ) + [
        str(source),
        "--output",
        str(result),
        "--report",
        str(trace),
        "--error-output",
        str(failure),
    ]
    environment = isolated_environment(os.environ, windows=os.name == "nt")
    environment.update(
        PYTHONUTF8="1", APPDATA=str(cwd / "state"), XDG_STATE_HOME=str(cwd / "state")
    )
    completed = subprocess.run(
        command, cwd=cwd, env=environment, capture_output=True, timeout=30, check=False
    )
    assert completed.returncode == expected_exit, completed.stderr.decode("utf-8", errors="replace")
    if expected_exit in (0, 1):
        expected = service.calculate_footing(request)
        payload = json.loads(result.read_text(encoding="utf-8"))
        text = trace.read_text(encoding="utf-8")
        assert payload == expected.model_dump(mode="json") and text == service.footing_report(
            expected
        )
        validate_payload(payload, expected_exit, text)
        assert not failure.exists()
    else:
        assert not result.exists() and not trace.exists()
        assert json.loads(failure.read_text(encoding="utf-8"))["error"]["type"] == error_type
    protected = {p: p.read_bytes() for p in (source, result, trace, failure) if p.exists()}
    repeat = subprocess.run(
        command, cwd=cwd, env=environment, capture_output=True, timeout=30, check=False
    )
    assert repeat.returncode == 2
    assert all(p.read_bytes() == old for p, old in protected.items())


def test_footing_public_pipeline_does_not_import_qt_solver_ai_or_network_adapter():
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "\n".join(
                (
                    "import sys",
                    "from struct_ai.services import engine_service as s",
                    "f=s.load_section_sample('square_footing', 'SAMPLE_square_footing')",
                    "a=s.run_section_form('square_footing', f)",
                    "assert a == s.run_section_form('square_footing', f)",
                    "assert not any(n.startswith(('PySide6', 'openseespy', 'torch', 'ollama', "
                    "'struct_ai.services.section_assistant', 'struct_ai.services.ollama_client')) "
                    "for n in sys.modules)",
                )
            ),
        ],
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
