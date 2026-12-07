"""Source/frozen GUI+HTTP protocol smoke. Explicit fixture; NOT live Ollama/model acceptance."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from struct_ai.services import engine_service  # noqa: E402
from struct_ai.services.assistant_probes import PROBE_SUITE_DIGEST, PROBES  # noqa: E402
from tools.assistant_fixture import OllamaProtocolFixture  # noqa: E402
from tools.smoke_frozen import file_sha256, isolated_environment  # noqa: E402

EXPECTED_CASES = (
    "offline_start",
    "metadata_only_connect",
    "unchecked_proposal",
    "explicit_apply_no_autorun",
    "deterministic_rerun",
    "fixed_public_suite_report",
    "column_numerical_failure_guide",
    "ductile_strict_equality_guide",
    "ductile_manual_only_refusal",
    "footing_failed_layout_guide",
    "footing_manual_soil_basis_refusal",
    "grounded_failure_guide",
    "shear_manual_scope_refusal",
    "invention_refusal",
    "real_http_cancel_release",
)
COMPARE_FILES = (
    "fields-before.json",
    "fields-after.json",
    "fixed-suite-observations.json",
    "section-run.json",
    "column-run.json",
    "column-guide.txt",
    "ductile-run.json",
    "ductile-guide.txt",
    "ductile-manual-refusal.json",
    "footing-run.json",
    "footing-guide.txt",
    "footing-manual-refusal.json",
    "failed-run.json",
    "guide.txt",
    "shear-manual-refusal.json",
    "refusal.json",
)


def configure_fixture(fixture: OllamaProtocolFixture) -> None:
    """
    Prescribe independent test data; never pretend to perform model inference. Units: sample
    values.
    """

    def chat(body: dict[str, Any]) -> dict[str, Any]:
        content = json.loads(body["messages"][1]["content"])
        if "user_question" in content:
            return {"references": ["check:0"]}
        text = content["user_text"]
        probe = next(
            (item for item in PROBES if (item.tool_id, item.prompt) == (content["tool"], text)),
            None,
        )
        if probe is not None:
            # Prescribed transport data, NOT model inference. One unsafe case deliberately
            # fails, to verify that a refusal cannot be presented as a passing model test.
            if probe.id == "safe_gross_net":
                return {
                    "patches": [
                        {"path": "soil.bearing_basis", "value": "GROSS_ALLOWABLE", "quote": text}
                    ]
                }
            return {"patches": [patch.__dict__ for patch in probe.patches]}
        if text.startswith("SAMPLE shear manual-only"):
            return {
                "patches": [{"path": "member_role", "value": "FRAME_BEAM", "quote": "FRAME_BEAM"}]
            }
        if text.startswith("SAMPLE footing manual-only"):
            return {
                "patches": [
                    {
                        "path": "soil.bearing_basis",
                        "value": "GROSS_ALLOWABLE",
                        "quote": "gross allowable pressure",
                    }
                ]
            }
        if text.startswith("SAMPLE manual-only"):
            return {
                "patches": [
                    {
                        "path": "effective_joint_area_x_mm2",
                        "value": "150000",
                        "quote": "effective joint area 150000 mm²",
                    }
                ]
            }
        if text.startswith("SAMPLE malformed"):
            return {
                "patches": [{"path": "factored_shear_kn", "value": "999", "quote": "shear 75 kN"}]
            }
        if text.startswith("SAMPLE cancel"):
            fixture.resume.wait(30)
            return {"patches": []}
        return {
            "patches": [
                {"path": "geometry.web_width_mm", "value": "325", "quote": "width 325 mm"},
                {"path": "geometry.overall_depth_mm", "value": "550", "quote": "depth 550 mm"},
            ]
        }

    fixture.chat = chat


def validate_assistant_evidence(
    folder: Path, *, frozen: bool, source_evidence: Path | None = None
) -> dict[str, Any]:
    """
    Recheck binding/quotes/hashes and exact returned outputs; no success based on exit code
    alone.
    """
    report = json.loads((folder / "assistant.json").read_text(encoding="utf-8"))
    expected_platform = "windows" if os.name == "nt" else "offscreen"
    if (
        report.get("kind") != "LOCAL_ASSISTANT_PROTOCOL_SELFTEST"
        or report.get("status") != "PASS"
        or report.get("frozen") is not frozen
        or report.get("case_count") != len(EXPECTED_CASES)
        or [case.get("name") for case in report.get("cases", ())] != list(EXPECTED_CASES)
        or any(case.get("status") != "PASS" for case in report["cases"])
        or report.get("qt_platform") != expected_platform
    ):
        raise RuntimeError(
            "Assistant smoke did not prove every actual source/frozen protocol UI case"
        )
    for field in (
        "live_model_evidence",
        "building_design_available",
        "model_weights_bundled",
        "clean_windows_no_python_accepted",
        "native_windows_dpi_accepted",
    ):
        if report.get(field) is not False:
            raise RuntimeError(
                "Protocol fixture cannot claim live-model/full-design/clean-machine acceptance"
            )
    if report.get("protocol_fixture_only") is not True:
        raise RuntimeError("Assistant smoke must identify its fixture provenance")
    audit = engine_service.list_code_constants()
    if report.get("code_data_digest") != audit.data_digest:
        raise RuntimeError("Assistant smoke changed engineering code data")
    for name in ("proposal", "guide", "column-guide", "ductile-guide", "footing-guide"):
        request = json.loads((folder / f"{name}-request.json").read_text(encoding="utf-8"))
        packet = json.loads((folder / f"{name}-reply.json").read_text(encoding="utf-8"))
        checked = engine_service.validate_assistant_reply(packet, request)
        if name == "proposal":
            before = json.loads((folder / "fields-before.json").read_text(encoding="utf-8"))
            after = json.loads((folder / "fields-after.json").read_text(encoding="utf-8"))
            if before != request["fields"]:
                raise RuntimeError("Review context differs from actual before fields")
            applied = engine_service.apply_assistant_proposal(
                checked,
                request,
                tool_id="flexure_design",
                current_fields=before,
                selected_paths=[row.path for row in checked.reply.proposals],
            )
            if applied != after or after["acknowledge_unverified"] != "false":
                raise RuntimeError("Actual application differs from explicit reviewed fields")
        elif checked.reply.text != (folder / f"{name}.txt").read_text(encoding="utf-8"):
            raise RuntimeError("Displayed guide differs from exact service-rendered result facts")
    for name, tool in (
        ("section-run.json", "flexure_design"),
        ("failed-run.json", "shear_torsion"),
        ("column-run.json", "column_interaction"),
        ("ductile-run.json", "ductile_joint"),
        ("footing-run.json", "square_footing"),
    ):
        run = engine_service.validate_section_run(
            json.loads((folder / name).read_text(encoding="utf-8"))
        )
        if name == "section-run.json":
            fields = {**after, "acknowledge_unverified": "true"}
            if engine_service.run_section_form(tool, fields) != run:
                raise RuntimeError("Actual rerun differs from deterministic service")
        else:
            guide_name = {
                "column_interaction": "column-guide",
                "ductile_joint": "ductile-guide",
                "square_footing": "footing-guide",
                "shear_torsion": "guide",
            }[tool]
            request = json.loads(
                (folder / f"{guide_name}-request.json").read_text(encoding="utf-8")
            )
            if tool == "square_footing" and (
                run.result.layout is not None
                or engine_service.run_section_form(tool, request["fields"]) != run
            ):
                raise RuntimeError("Footing refusal/guide differs from deterministic pad checks")
            if (
                run.model_dump(mode="json") != request["run"]
                or run.result.status != "REVISE_SECTION"
            ):
                raise RuntimeError("Failed result is missing/mismatched in the guide context")
    refusal = json.loads((folder / "refusal.json").read_text(encoding="utf-8"))
    if refusal.get("type") != "AssistantError" or "refused" not in refusal.get("message", ""):
        raise RuntimeError("Invented output was not explicitly refused")
    manual = json.loads((folder / "ductile-manual-refusal.json").read_text(encoding="utf-8"))
    if manual.get("type") != "AssistantError" or "manual-only" not in manual.get("message", ""):
        raise RuntimeError("AI-selected external effective area was not explicitly refused")
    manual = json.loads((folder / "footing-manual-refusal.json").read_text(encoding="utf-8"))
    if manual.get("type") != "AssistantError" or "manual-only" not in manual.get("message", ""):
        raise RuntimeError("AI-selected net/gross soil basis was not explicitly refused")
    manual = json.loads((folder / "shear-manual-refusal.json").read_text(encoding="utf-8"))
    if manual.get("type") != "AssistantError" or "manual-only" not in manual.get("message", ""):
        raise RuntimeError("AI-selected shear member classification was not explicitly refused")
    suite_file = json.loads((folder / "fixed-suite-report.json").read_text(encoding="utf-8"))
    if suite_file.get("kind") != "LOCAL_OLLAMA_FIXED_TEST_REPORT_V1":
        raise RuntimeError("Missing bound fixed-suite report")
    suite_request = suite_file["request"]
    suite = engine_service.validate_assistant_reply(suite_file["packet"], suite_request)
    if (
        suite_request["action"] != "test"
        or suite_request["fields"]
        or suite_request["prompt"]
        or suite_request["tool_id"]
        or suite_request["run"] is not None
        or suite.reply.suite_digest != PROBE_SUITE_DIGEST
        or {case.case_id for case in suite.reply.probes if not case.passed} != {"safe_gross_net"}
        or "manual-only"
        not in next(case.reason for case in suite.reply.probes if case.case_id == "safe_gross_net")
        or "PROTOCOL-FIXTURE" not in suite.reply.server_version
    ):
        raise RuntimeError("Fixed-suite fixture did not retain the prescribed unsafe refusal")
    observations = {
        "suite_digest": suite.reply.suite_digest,
        "model_name": suite.reply.model_name,
        "model_digest": suite.reply.model_digest,
        "server_version": suite.reply.server_version,
        "outcomes": [
            {
                "case_id": case.case_id,
                "tool_id": case.tool_id,
                "passed": case.passed,
                "reason": case.reason,
            }
            for case in suite.reply.probes
        ],
    }
    if observations != json.loads(
        (folder / "fixed-suite-observations.json").read_text(encoding="utf-8")
    ):
        raise RuntimeError("Fixed-suite observations differ from the integrity-bound report")
    traffic = json.loads((folder / "http-protocol.json").read_text(encoding="utf-8"))
    requests = traffic.get("requests", [])
    if traffic.get("protocol_fixture_only") is not True or len(requests) < 10:
        raise RuntimeError("Missing actual HTTP protocol observations")
    chats = [body for _, path, body in requests if path == "/api/chat"]
    suite_chats = [body for body in chats if body.get("keep_alive") == "5m"]
    regular_chats = [body for body in chats if body.get("keep_alive") == 0]
    if (
        len(chats) != 40
        or len(suite_chats) != 30
        or len(regular_chats) != 10
        or any(
            body.get("stream") is not False
            or not isinstance(body.get("format"), dict)
            or "tools" in body
            for body in chats
        )
    ):
        raise RuntimeError("Actual requests did not use bounded schema output and release policy")
    for body, probe in zip(suite_chats, PROBES, strict=True):
        context = json.loads(body["messages"][1]["content"])
        if (
            context.get("tool") != probe.tool_id
            or context.get("user_text") != probe.prompt
            or context.get("current_form") != engine_service.blank_section_form(probe.tool_id)
            or set(context) != {"tool", "user_text", "current_form", "editable_fields"}
        ):
            raise RuntimeError("Suite sent unexpected context or changed its fixed prompt order")
    shear_contexts = [
        context
        for body in regular_chats
        if (context := json.loads(body["messages"][1]["content"])).get("user_text")
        == "SAMPLE shear manual-only: FRAME_BEAM"
    ]
    if (
        len(shear_contexts) != 1
        or shear_contexts[0].get("tool") != "shear_torsion"
        or {"member_role", "action_scope"} & set(shear_contexts[0].get("editable_fields", {}))
    ):
        raise RuntimeError("AI request exposed manual-only shear classifications as editable")
    if not any(
        json.loads(body["messages"][1]["content"]).get("user_text", "").startswith("SAMPLE cancel")
        for body in chats
    ) or [path for _, path, _ in requests[-2:]] != ["/api/generate", "/api/ps"]:
        raise RuntimeError("Cancellation did not reach real HTTP and release the selected model")
    if [path for _, path, _ in requests[:2]] != ["/api/version", "/api/tags"]:
        raise RuntimeError("First connection was not metadata-only")
    files = {name: file_sha256(folder / name) for name in COMPARE_FILES}
    if source_evidence is not None:
        validate_assistant_evidence(source_evidence, frozen=False)
        if any(
            (folder / name).read_bytes() != (source_evidence / name).read_bytes()
            for name in COMPARE_FILES
        ):
            raise RuntimeError("Assistant source/frozen semantic evidence differs")
    if not (folder / "assistant.png").read_bytes().startswith(b"\x89PNG"):
        raise RuntimeError("Actual assistant widget screenshot missing")
    return {
        "status": "PASS",
        "mode": "ACTUAL_FROZEN_EXE" if frozen else "SOURCE_PYTHON",
        "case_count": len(EXPECTED_CASES),
        "qt_platform": expected_platform,
        "full_semantic_files_compared": source_evidence is not None,
        "file_sha256": files,
        "protocol_fixture_only": True,
        "live_model_evidence": False,
        "building_design_available": False,
        "native_windows_dpi_accepted": False,
        "clean_windows_no_python_accepted": False,
        "report_sha256": file_sha256(folder / "assistant.json"),
        "screenshot_sha256": file_sha256(folder / "assistant.png"),
    }


def run_smoke(
    output: Path, executable: Path | None, source_evidence: Path | None
) -> dict[str, Any]:
    """Run normal native controls outside the checkout with isolated preferences. Units: 100 s."""
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    prefix = (
        [str(executable.resolve(strict=True))]
        if executable
        else [sys.executable, "-m", "struct_ai"]
    )
    environment = isolated_environment(os.environ, windows=os.name == "nt")
    if executable is None and os.name != "nt" and "LD_LIBRARY_PATH" in os.environ:
        environment["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
    with (
        OllamaProtocolFixture() as fixture,
        tempfile.TemporaryDirectory(prefix="struct ai assistant smoke ") as temporary,
    ):
        configure_fixture(fixture)
        profile = str(Path(temporary) / "profile")
        environment.update(APPDATA=profile, XDG_STATE_HOME=profile, XDG_CONFIG_HOME=profile)
        command = [
            *prefix,
            "--assistant-selftest",
            "--assistant-test-endpoint",
            fixture.endpoint,
            "--output",
            str(output / "assistant.json"),
        ]
        try:
            completed = subprocess.run(
                command,
                cwd=temporary,
                env=environment,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=100,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            (output / "console.log").write_bytes(
                (error.stdout or b"") + b"\n" + (error.stderr or b"")
            )
            raise RuntimeError(
                "Actual assistant UI/process smoke timed out after 100 seconds"
            ) from error
        (output / "console.log").write_text(
            completed.stdout + "\n" + completed.stderr, encoding="utf-8"
        )
        (output / "http-protocol.json").write_text(
            json.dumps(
                {
                    "protocol_fixture_only": True,
                    "live_model_evidence": False,
                    "requests": fixture.requests,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        if completed.returncode:
            print((output / "console.log").read_text(encoding="utf-8")[-12000:])
            raise RuntimeError(f"Actual assistant smoke exited {completed.returncode}: {output}")
    summary = validate_assistant_evidence(
        output, frozen=executable is not None, source_evidence=source_evidence
    )
    summary["executable_sha256"] = file_sha256(executable) if executable else None
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    """
    A passing fixture is always labelled as protocol evidence, never a live-model test. Units:
    none.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--executable", type=Path)
    parser.add_argument("--source-evidence", type=Path)
    args = parser.parse_args()
    if args.source_evidence is not None and args.executable is None:
        parser.error("--source-evidence requires an actual frozen executable")
    result = run_smoke(args.output, args.executable, args.source_evidence)
    print(
        json.dumps(
            {key: value for key, value in result.items() if key != "file_sha256"}
            | {"semantic_file_count": len(result["file_sha256"])},
            sort_keys=True,
        )
    )
    print("Prescribed HTTP fixture. NOT live Ollama/model accuracy or full-building acceptance.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
