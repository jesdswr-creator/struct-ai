"""Small dependency-free checks for the explicitly requested EXE-only delivery contract."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_one_windows_workflow_and_one_runtime_artifact_not_evidence_or_capture_matrix():
    workflows = sorted((ROOT / ".github/workflows").glob("*.yml"))
    assert [p.name for p in workflows] == ["build.yml"]
    text = workflows[0].read_text(encoding="utf-8")
    assert text.count("actions/upload-artifact@") == 1
    assert "path: dist/struct_ai/" in text
    assert "name: struct-ai-windows-x64\n" in text
    assert "if: github.event_name != 'pull_request'" in text
    assert "retention-days: 7" in text and "if-no-files-found: error" in text
    assert "cancel-in-progress: true" in text
    assert text.count("paths-ignore: ['docs/**', 'README.md', 'MILESTONE_REPORT.md']") == 2
    for removed in (
        "ci-evidence",
        "windows-draft-evidence",
        "make_screenshots.py",
        "make_desktop_screenshots.py",
        "make_ductile_screenshots.py",
        "publish_draft_binary",
        "if: always()",
        "continue-on-error",
        "RUN-SAMPLE-SECTIONS.cmd",
    ):
        assert removed not in text


def test_real_quality_and_frozen_parity_remain_required_before_publication():
    text = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
    stages = (
        "-m pip install -r requirements.lock",
        "-m pip install --no-deps --no-build-isolation -e .",
        "-m pip check",
        "--name frame-worker",
        "--name frame-stations",
        "--name frame-pair",
        "--name frame-combination",
        "--name frame-lateral",
        "--name surface-takedown",
        "--name surface-frame",
        "--name shear-scope",
        "tools/check.py",
        "tools/verify_eq26.py",
        "--name source-selftest",
        "--name source-sections",
        "--name source-desktop",
        "--name source-assistant",
        "--name source-frame",
        "--name source-pdf",
        "-m PyInstaller",
        "--name frozen-selftest",
        "--name frozen-sections",
        "--name frozen-desktop",
        "--name frozen-assistant",
        "--name frozen-frame",
        "--name frozen-pdf",
        "tools/package_manifest.py",
        "actions/upload-artifact@",
    )
    offsets = [text.index(stage) for stage in stages]
    assert offsets == sorted(offsets)
    assert text.count("--source-evidence") == 5
    assert "tests/unit/test_frame_pair.py" in text
    assert "tests/integration/test_frame_pair_jobs.py" in text
    assert "tests/unit/test_frame_combination.py" in text
    assert "tests/integration/test_frame_combination_jobs.py" in text
    assert "test_manual_combination_form_lifecycle_and_concurrent_report" in text
    assert "tests/unit/test_frame_lateral.py" in text
    assert "tests/integration/test_frame_lateral_jobs.py" in text
    assert "test_prescribed_lateral_ui_hand_result_and_round_trip" in text
    assert "tests/unit/test_surface_load_takedown.py" in text
    assert "tests/integration/test_surface_load_files.py" in text
    assert "tests/gui/test_surface_load_ui.py" in text
    assert "tests/unit/test_surface_frame_pattern.py" in text
    assert "tests/integration/test_surface_frame_jobs.py" in text
    assert "tests/integration/test_surface_frame_evidence.py" in text
    assert "tests/gui/test_surface_frame_ui.py" in text
    assert "test_two_case_form_requires_explicit_loads_and_reopens_only_inputs" in text
    assert "test_two_case_guidance_and_labels_fit_minimum_window" in text
    assert "test_two_case_toggle_or_edit_discards_result_and_cancel_publishes_nothing" in text
    assert (
        "tests/gui/test_desktop.py::test_shear_scope_choices_are_readable_at_minimum_window_width"
        in text
    )
    assert "--source-report .artifacts/source-selftest.json" in text
    assert "python-version: '3.12.10'" in text
    assert "persist-credentials: false" in text
    readme = (ROOT / "packaging/README-DRAFT.md").read_text(encoding="utf-8")
    assert "_internal" in readme and "not a standalone one-file" in readme
    assert "UNVERIFIED" in readme and "internal-use" in readme
    assert "NOT COMPLETE" in readme.upper()
