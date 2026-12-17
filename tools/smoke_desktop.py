"""Run the real section desktop outside the checkout and compare source/frozen files. Units: s."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from struct_ai.serialization import content_hash  # noqa: E402
from struct_ai.services import engine_service  # noqa: E402
from tools.smoke_frozen import file_sha256, isolated_environment  # noqa: E402
from tools.smoke_sections import validate_payload  # noqa: E402


def validate_desktop_evidence(
    folder: Path, *, frozen: bool, source_evidence: Path | None = None
) -> dict[str, Any]:
    """Refuse altered results; compare every exported input/result/report. Units: none."""
    report = json.loads((folder / "desktop.json").read_text(encoding="utf-8"))
    if (
        report.get("kind") != "SECTION_DESKTOP_SELFTEST"
        or report.get("status") != "PASS"
        or report.get("frozen") is not frozen
        or report.get("case_count") != 50
        or len(report.get("cases", [])) != 50
    ):
        raise RuntimeError("Desktop did not prove all fifty actual source/frozen UI cases")
    expected_platform = "windows" if os.name == "nt" else "offscreen"
    if report.get("qt_platform") != expected_platform:
        raise RuntimeError(f"Desktop did not exercise the required {expected_platform} Qt plugin")
    names = [case["name"] for case in report["cases"]]
    if len(set(names)) != len(names) or any(not re.fullmatch(r"[A-Za-z0-9_-]+", n) for n in names):
        raise RuntimeError("Duplicate or invalid desktop evidence case names")
    if not {
        "beam_confinement_area_failure",
        "beam_confinement_length_failure",
        "beam_confinement_missing_h",
        "SAMPLE_square_footing",
        "SAMPLE_footing_transfer",
        "transfer_anchor_failure",
        "transfer_scope_refusal",
        "footing_net_allowable",
        "footing_site_failure",
        "footing_punching_failure",
        "footing_scope_refusal",
        "footing_current_code",
        "footing_cancel",
        "footing_reopen",
        "shear_scope_slab",
        "shear_scope_coupling",
        "shear_scope_earthquake",
    } <= set(names):
        raise RuntimeError("Missing required confinement, footing or shear-scope UI cases")
    tools = {case["tool_id"] for case in report["cases"]}
    if tools != {
        "flexure_design",
        "flexure_assessment",
        "shear_torsion",
        "development_length",
        "cover_spacing",
        "deflection_limits",
        "column_interaction",
        "ductile_beam",
        "ductile_column",
        "ductile_joint",
        "square_footing",
        "footing_transfer",
    }:
        raise RuntimeError("Desktop evidence did not exercise all twelve implemented tools")
    if report.get("pages") != [
        "Calculate",
        "Checks",
        "Outputs",
        "Project",
        "Model",
        "Loads & seismic",
        "Analysis",
        "Settings",
    ] or report.get("themes_exercised") != ["light", "dark"]:
        raise RuntimeError("Desktop navigation/theme evidence is incomplete")
    for name in (
        "initial_empty_and_calculate_first_exercised",
        "pdf_intake_toggle_exercised",
        "edit_invalidation_exercised",
        "source_service_equality_checked",
        "eq26_reference_report_exercised",
        "eq26_reference_chooser_exercised",
        "mixed_cage_cases_exercised",
        "ductile_component_cases_exercised",
        "strict_comparator_equality_failure_exercised",
        "guided_inputs_exercised",
        "service_returned_result_overview_and_scope_exercised",
        "pad_to_transfer_copy_exercised",
    ):
        if report.get(name) is not True:
            raise RuntimeError(f"Missing actual desktop evidence: {name}")
    for name in (
        "complete_ductile_design_available",
        "complete_foundation_design_available",
        "building_design_available",
        "verified_code_compliance",
        "assistant_protocol_exercised",
        "live_model_evidence",
        "clean_windows_no_python_accepted",
        "native_windows_dpi_accepted",
    ):
        if report.get(name) is not False:
            raise RuntimeError(f"Desktop smoke makes an unsupported capability claim: {name}")
    if report.get("ollama_integration_available") is not True:
        raise RuntimeError("Desktop capability metadata must include the optional integration")
    counts = {"result": 0, "revise": 0, "refusal": 0, "cancel": 0, "reopen": 0}
    reference_guide = folder / "eq26-reference.md"
    reference_hash = file_sha256(reference_guide)
    if report.get("eq26_reference_report_sha256") != reference_hash:
        raise RuntimeError("Desktop EQ26 reference viewer evidence hash mismatch")
    if (
        source_evidence is not None
        and reference_guide.read_bytes() != (source_evidence / "eq26-reference.md").read_bytes()
    ):
        raise RuntimeError("Source/frozen desktop EQ26 reference evidence differs")
    copy_path = folder / "pad-transfer-copy.json"
    copied = json.loads(copy_path.read_text(encoding="utf-8"))
    source_pad = json.loads(
        (folder / "cases/SAMPLE_square_footing/result.json").read_text(encoding="utf-8")
    )
    if copied.get("source_result_hash") != source_pad.get("result_hash") or copied.get(
        "fields"
    ) != engine_service.transfer_draft_from_footing(source_pad):
        raise RuntimeError("Pad-to-transfer copy differs from the verified source candidate")
    if (
        source_evidence is not None
        and copy_path.read_bytes() != (source_evidence / copy_path.name).read_bytes()
    ):
        raise RuntimeError("Source/frozen desktop pad-copy evidence differs")
    files: dict[str, str] = {
        reference_guide.name: reference_hash,
        copy_path.name: file_sha256(copy_path),
    }
    for case in report["cases"]:
        kind = case["expected"]
        if kind not in counts:
            raise RuntimeError("Unknown desktop test outcome")
        counts[kind] += 1
        directory = folder / "cases" / case["name"]
        workspace = json.loads((directory / "workspace.section.json").read_text(encoding="utf-8"))
        if workspace["document_hash"] != content_hash(workspace["workspace"]):
            raise RuntimeError("Desktop workspace integrity hash mismatch")
        if kind in ("result", "revise", "reopen"):
            payload = json.loads((directory / "result.json").read_text(encoding="utf-8"))
            text = (directory / "trace.md").read_text(encoding="utf-8")
            validate_payload(payload, 1 if kind == "revise" else 0, text)
            if (
                payload["result_hash"] != case["result_hash"]
                or payload["result"]["status"] != case["status"]
            ):
                raise RuntimeError("Desktop metadata does not match the exported result")
            inputs = json.loads((directory / "input.json").read_text(encoding="utf-8"))
            if inputs != payload["result"]["inputs"]:
                raise RuntimeError("Desktop exported input differs from the checked result")
            if workspace["workspace"]["last_run"] != payload:
                raise RuntimeError("Saved desktop history differs from the current exported result")
            filenames = ("input.json", "result.json", "trace.md", "workspace.section.json")
        else:
            if (directory / "result.json").exists() or workspace["workspace"][
                "last_run"
            ] is not None:
                raise RuntimeError("Cancelled/refused desktop case produced or saved a result")
            if kind == "refusal":
                error = json.loads((directory / "error.json").read_text(encoding="utf-8"))
                expected_error = (
                    "ScopeRefusal"
                    if case["name"]
                    in (
                        "column_slender_refusal",
                        "ductile_unconfirmed_capacity",
                        "footing_scope_refusal",
                        "transfer_scope_refusal",
                        "shear_scope_slab",
                        "shear_scope_coupling",
                        "shear_scope_earthquake",
                    )
                    else "MissingCodeValue"
                )
                if case.get("error_type") != expected_error or error["type"] != expected_error:
                    raise RuntimeError("Desktop scope/missing-data error mismatch")
                shear_edits = {
                    "shear_scope_slab": ("member_role", "SOLID_SLAB_OR_SLAB_STRIP"),
                    "shear_scope_coupling": ("member_role", "SHEAR_WALL_COUPLING_BEAM"),
                    "shear_scope_earthquake": ("action_scope", "INCLUDES_EARTHQUAKE"),
                }
                if case["name"] in shear_edits:
                    field, value = shear_edits[case["name"]]
                    if workspace["workspace"]["fields"].get(field) != value:
                        raise RuntimeError("Desktop scope-refusal draft lost its selected field")
            elif case.get("cancelled_without_result") is not True:
                raise RuntimeError("Desktop real cancellation evidence missing")
            filenames = (
                ("workspace.section.json", "error.json")
                if kind == "refusal"
                else ("workspace.section.json",)
            )
        for name in filenames:
            path = directory / name
            files[path.relative_to(folder).as_posix()] = file_sha256(path)
            if source_evidence is not None:
                baseline = source_evidence / "cases" / case["name"] / name
                if path.read_bytes() != baseline.read_bytes():
                    raise RuntimeError(
                        f"Source/frozen desktop evidence differs: {case['name']}/{name}"
                    )
    if counts != {"result": 18, "revise": 13, "refusal": 13, "cancel": 3, "reopen": 3}:
        raise RuntimeError("Desktop smoke did not cover its declared case types")
    return {
        "kind": "SECTION_DESKTOP_SMOKE",
        "status": "PASS",
        "mode": "FROZEN_EXECUTABLE" if frozen else "SOURCE_PYTHON",
        "qt_platform": report["qt_platform"],
        "case_count": 50,
        "counts": counts,
        "full_source_export_files_compared": source_evidence is not None,
        "file_sha256": files,
        "report_sha256": file_sha256(folder / "desktop.json"),
        "screenshot_sha256": file_sha256(folder / "desktop.png"),
        "clean_windows_no_python_accepted": False,
        "native_windows_dpi_accepted": False,
        "building_design_available": False,
    }


def run_smoke(
    output: Path, executable: Path | None, source_evidence: Path | None
) -> dict[str, Any]:
    """Execute actual UI actions with isolated preferences and real services. Units: 150 s."""
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    prefix = (
        [str(executable.resolve(strict=True))]
        if executable
        else [sys.executable, "-m", "struct_ai"]
    )
    environment = isolated_environment(os.environ, windows=os.name == "nt")
    if executable is None and os.name != "nt" and "LD_LIBRARY_PATH" in os.environ:
        # Source Linux can require locally installed Qt prerequisites. Frozen verification
        # NEVER inherits this path; its runtime must contain its declared dependencies.
        environment["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
    with tempfile.TemporaryDirectory(prefix="struct ai desktop smoke ") as temporary:
        state = Path(temporary) / "profile"
        environment.update(
            APPDATA=str(state), XDG_STATE_HOME=str(state), XDG_CONFIG_HOME=str(state)
        )
        command = [*prefix, "--desktop-selftest", "--output", str(output / "desktop.json")]
        try:
            completed = subprocess.run(
                command,
                cwd=temporary,
                env=environment,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=150,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            (output / "console.log").write_bytes(
                (error.stdout or b"") + b"\n" + (error.stderr or b"")
            )
            raise RuntimeError("Actual desktop smoke timed out after 150 seconds") from error
        finally:
            for app_log in sorted(state.rglob("*.log")):
                shutil.copyfile(app_log, output / ("app-" + app_log.name))
        (output / "console.log").write_text(
            completed.stdout + "\n" + completed.stderr, encoding="utf-8"
        )
        if completed.returncode != 0:
            for log in output.glob("*.log"):
                print(log.read_text(encoding="utf-8", errors="replace")[-12000:])
            raise RuntimeError(f"Actual desktop smoke exited {completed.returncode}: {output}")
    summary = validate_desktop_evidence(
        output, frozen=executable is not None, source_evidence=source_evidence
    )
    summary["executable_sha256"] = file_sha256(executable) if executable else None
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    """Run the same public desktop entry point in source and actual frozen builds. Units: none."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--executable", type=Path)
    parser.add_argument("--source-evidence", type=Path)
    args = parser.parse_args()
    if args.source_evidence is not None and args.executable is None:
        parser.error("--source-evidence is for an actual frozen executable")
    result = run_smoke(args.output, args.executable, args.source_evidence)
    print(
        json.dumps(
            {key: value for key, value in result.items() if key != "file_sha256"}
            | {"export_file_count": len(result["file_sha256"])},
            sort_keys=True,
        )
    )
    print("Not clean-machine acceptance, full building design or native DPI certification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
