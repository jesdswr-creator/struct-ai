"""Surface evidence is bounded, reconstructable and never overwrites existing files."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

import pytest

from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import content_hash
from struct_ai.services import engine_service as service
from struct_ai.services.surface_loads import SURFACE_FILE_BYTES


def example():
    return {
        "x_bays": 2,
        "y_bays": 2,
        "storeys": 2,
        "bay_x_m": 4.0,
        "bay_y_m": 5.0,
        "span_direction": "X",
        "dead_kn_m2": [6.0, 4.0],
        "imposed_kn_m2": [2.0, 1.0],
        "scope_confirmed": True,
    }


def test_new_only_save_report_and_checked_reopen(tmp_path):
    run = service.run_surface_load_takedown(example())
    result_file = tmp_path / "surface with spaces.surface.json"
    report_file = tmp_path / "surface.txt"
    digest = service.save_surface_load_result(result_file, run)
    assert digest == hashlib.sha256(result_file.read_bytes()).hexdigest()
    fields = service.open_surface_load_inputs(result_file)
    assert fields == service.surface_load_fields_from_input(run.result.inputs)
    assert "scope_confirmed" not in fields
    with pytest.raises(InputOutOfRange):
        service.run_surface_load_takedown(fields)
    assert service.parse_surface_load_fields(fields, True) == run.result.inputs
    assert (
        service.validate_surface_load_run(json.loads(result_file.read_text(encoding="utf-8")))
        == run
    )
    service.save_surface_load_report(report_file, run)
    assert report_file.read_text(encoding="utf-8") == service.surface_load_report(run)
    for path, action in (
        (result_file, service.save_surface_load_result),
        (report_file, service.save_surface_load_report),
    ):
        original = path.read_bytes()
        with pytest.raises(FileExistsError):
            action(path, run)
        assert path.read_bytes() == original


def test_maximum_grid_result_and_report_fit_persistence_bounds(tmp_path):
    data = example() | {
        "x_bays": 3,
        "y_bays": 3,
        "storeys": 4,
        "bay_x_m": 12,
        "bay_y_m": 12,
        "dead_kn_m2": [100] * 4,
        "imposed_kn_m2": [100] * 4,
    }
    run = service.run_surface_load_takedown(data)
    assert all(len(level.beams) == 12 for level in run.result.levels)
    result_file, report_file = tmp_path / "max.json", tmp_path / "max.txt"
    service.save_surface_load_result(result_file, run)
    service.save_surface_load_report(report_file, run)
    assert result_file.stat().st_size < SURFACE_FILE_BYTES
    assert report_file.stat().st_size < SURFACE_FILE_BYTES
    assert service.open_surface_load_inputs(result_file) == service.surface_load_fields_from_input(
        run.result.inputs
    )


def test_bad_result_never_creates_file_or_reports(tmp_path):
    run = service.run_surface_load_takedown(example())
    malformed = run.model_copy(update={"result_hash": "0" * 64})
    with pytest.raises(InputOutOfRange):
        service.save_surface_load_result(tmp_path / "bad.json", malformed)
    with pytest.raises(InputOutOfRange):
        service.save_surface_load_report(tmp_path / "bad.txt", malformed)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "content",
    [
        '{"result":{},"result":{},"result_hash":"' + "0" * 64 + '"}',
        '{"result": NaN}',
        "[1,2,3]",
        '{"result":',
        '"text"',
    ],
)
def test_malformed_and_ambiguous_files_are_refused(tmp_path, content):
    path = tmp_path / "bad.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(InputOutOfRange):
        service.open_surface_load_inputs(path)


def test_oversized_non_utf8_or_directory_are_refused(tmp_path):
    path = tmp_path / "huge.json"
    path.write_bytes(b" " * (SURFACE_FILE_BYTES + 1))
    with pytest.raises(InputOutOfRange):
        service.open_surface_load_inputs(path)
    path.write_bytes(b"\xff\xfe")
    with pytest.raises(InputOutOfRange):
        service.open_surface_load_inputs(path)
    with pytest.raises(InputOutOfRange):
        service.open_surface_load_inputs(tmp_path)


def test_corrupt_and_rehashed_output_or_unknown_fields_are_refused(tmp_path):
    data = service.run_surface_load_takedown(example()).model_dump(mode="json")
    path = tmp_path / "changed.json"
    mutations = (
        lambda r: r.update(result_hash="0" * 64),
        lambda r: r["result"]["levels"][0]["beams"][0].update(dead_kn_m=999),
        lambda r: r["result"]["levels"][0].update(area_m2=999),
        lambda r: r["result"]["inputs"]["dead_kn_m2"].__setitem__(0, 7.0),
        lambda r: r["result"]["inputs"].update(span_direction="Y"),
        lambda r: r["result"].update(unsupported=True),
        lambda r: r["result"].update(frame_loads_applied=True),
        lambda r: r["result"].update(building_design_available=0),
    )
    for i, mutate in enumerate(mutations):
        changed = json.loads(json.dumps(data))
        mutate(changed)
        if i:
            changed["result_hash"] = content_hash(changed["result"])
        path.write_text(json.dumps(changed), encoding="utf-8")
        with pytest.raises(InputOutOfRange):
            service.open_surface_load_inputs(path)


def test_existing_link_is_not_overwritten(tmp_path):
    run = service.run_surface_load_takedown(example())
    target = tmp_path / "target"
    target.write_text("keep", encoding="utf-8")
    link = tmp_path / "link.json"
    if os.name == "nt":
        os.link(target, link)  # Windows runners may lack symbolic-link privileges.
    else:
        link.symlink_to(target)
        assert link.is_symlink()
    with pytest.raises(FileExistsError):
        service.save_surface_load_result(link, run)
    assert target.read_text(encoding="utf-8") == "keep"


def test_service_does_not_import_or_apply_solver_assistant_or_qt():
    script = "\n".join(
        (
            "import sys",
            "from struct_ai.services import engine_service as s",
            f"data = {example()!r}",
            "a = s.run_surface_load_takedown(data)",
            "b = s.run_surface_load_takedown(data)",
            "assert a == b and not a.result.frame_loads_applied",
            "assert not any(n.startswith(('openseespy', 'struct_ai.arms.grid_frame', "
            "'struct_ai.services.frame_jobs', 'struct_ai.services.section_assistant', "
            "'PySide6', 'ollama', 'torch')) for n in sys.modules)",
            "try:",
            "    s.design_building(data)",
            "except NotImplementedError:",
            "    pass",
            "else:",
            "    raise AssertionError('Building design must refuse')",
        )
    )
    completed = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, timeout=20, check=False
    )
    assert completed.returncode == 0, completed.stderr
