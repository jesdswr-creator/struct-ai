"""Headless/frozen entry point; lazy GUI import and service-only engine access. Units: source."""

from __future__ import annotations

import argparse
import logging
import multiprocessing
import sys
import traceback
from pathlib import Path

from struct_ai.exceptions import EngineeringError
from struct_ai.services import engine_service


def main(argv: list[str] | None = None) -> int:
    """Run native section desktop or explicit diagnostic/section commands. Units: source."""
    multiprocessing.freeze_support()
    parser = argparse.ArgumentParser(
        description="struct_ai — native draft section desktop, NOT complete building design"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--selftest", action="store_true", help="Data/native solver/determinism selftest"
    )
    mode.add_argument(
        "--gui-selftest", action="store_true", help="Real diagnostic GUI/worker/resource smoke test"
    )
    mode.add_argument(
        "--desktop-selftest",
        action="store_true",
        help="Actual section forms, workers and file flows",
    )
    mode.add_argument(
        "--assistant-selftest",
        action="store_true",
        help="Actual assistant UI/HTTP protocol-fixture smoke; NOT live-model accuracy",
    )
    parser.add_argument(
        "--assistant-test-endpoint",
        help="Explicit loopback protocol fixture endpoint; only for --assistant-selftest",
    )
    mode.add_argument(
        "--frame-selftest",
        action="store_true",
        help="Actual experimental 3D frame UI/process/file smoke; not building design",
    )
    mode.add_argument(
        "--pdf-intake-selftest",
        action="store_true",
        help="Actual synthetic PDF intake UI/process/fixture smoke; not building design",
    )
    parser.add_argument("--pdf-test-pdf", type=Path, help="Exact synthetic fixture PDF only")
    parser.add_argument("--pdf-test-endpoint", help="Loopback protocol fixture for PDF selftest")
    mode.add_argument(
        "--diagnostics", action="store_true", help="Print local version/capability data"
    )
    mode.add_argument(
        "--beam-flexure", type=Path, help="Explicit M1 input JSON (draft, not a building)"
    )
    mode.add_argument(
        "--beam-checks", type=Path, help="Explicit M2 component input JSON (partial checks)"
    )
    mode.add_argument(
        "--column-interaction", type=Path, help="Explicit M3 short-column input JSON (section only)"
    )
    mode.add_argument(
        "--ductile-checks",
        type=Path,
        help="Explicit supplied M4 component JSON (not complete member/building design)",
    )
    mode.add_argument(
        "--footing",
        type=Path,
        help="Explicit dry-soil axial square-pad JSON (not complete foundation design)",
    )
    mode.add_argument(
        "--footing-transfer",
        type=Path,
        help="Explicit straight continued-column-bar transfer JSON (not complete connection)",
    )
    parser.add_argument("--output", type=Path, help="Evidence/result JSON path")
    parser.add_argument("--report", type=Path, help="New section Markdown report path")
    parser.add_argument("--error-output", type=Path, help="New section failure JSON path")
    arguments = parser.parse_args(argv)
    if arguments.assistant_test_endpoint is not None and not arguments.assistant_selftest:
        parser.error("--assistant-test-endpoint is only for the explicit protocol selftest")
    if (arguments.pdf_test_pdf is not None or arguments.pdf_test_endpoint is not None) and not (
        arguments.pdf_intake_selftest
    ):
        parser.error("--pdf-test-pdf and --pdf-test-endpoint are only for the PDF selftest")
    if arguments.assistant_selftest and not (
        arguments.assistant_test_endpoint and arguments.output
    ):
        parser.error("--assistant-selftest requires --assistant-test-endpoint and a new --output")
    if arguments.pdf_intake_selftest and not (
        arguments.pdf_test_pdf and arguments.pdf_test_endpoint and arguments.output
    ):
        parser.error("--pdf-intake-selftest requires a synthetic PDF, fixture endpoint and output")
    if (arguments.report or arguments.error_output) and not (
        arguments.beam_flexure
        or arguments.beam_checks
        or arguments.column_interaction
        or arguments.ductile_checks
        or arguments.footing
        or arguments.footing_transfer
    ):
        parser.error("--report and --error-output require a section command")
    if (
        arguments.desktop_selftest
        or arguments.assistant_selftest
        or arguments.pdf_intake_selftest
        or arguments.frame_selftest
    ):
        if arguments.output is None:
            parser.error("UI selftests require --output in a NEW evidence directory")
        destination = arguments.output
        if destination.exists() or destination.is_symlink():
            parser.error("UI selftest output must be new; existing evidence is never replaced")
        if destination.parent.exists() and (
            not destination.parent.is_dir() or any(destination.parent.iterdir())
        ):
            parser.error("UI selftests require a NEW, empty evidence directory")
    try:
        if arguments.assistant_selftest or arguments.pdf_intake_selftest:
            # Validate scope before creating Qt widgets or attempting a connection.
            endpoint = (
                arguments.assistant_test_endpoint
                if arguments.assistant_selftest
                else arguments.pdf_test_endpoint
            )
            engine_service.make_assistant_request("connect", endpoint)
        log_folder = engine_service.initialise_logging()
        if (
            arguments.beam_flexure
            or arguments.beam_checks
            or arguments.column_interaction
            or arguments.ductile_checks
            or arguments.footing
            or arguments.footing_transfer
        ):
            from struct_ai.cli import (
                beam_checks,
                beam_flexure,
                column_interaction,
                ductile_checks,
                footing,
                footing_transfer,
            )

            input_path = (
                arguments.beam_flexure
                or arguments.beam_checks
                or arguments.column_interaction
                or arguments.ductile_checks
                or arguments.footing
                or arguments.footing_transfer
            )
            command = [str(input_path)]
            for flag, path in (
                ("--output", arguments.output),
                ("--report", arguments.report),
                ("--error-output", arguments.error_output),
            ):
                if path is not None:
                    command.extend((flag, str(path)))
            entry = (
                beam_flexure.main
                if arguments.beam_flexure
                else beam_checks.main
                if arguments.beam_checks
                else column_interaction.main
                if arguments.column_interaction
                else ductile_checks.main
                if arguments.ductile_checks
                else footing.main
                if arguments.footing
                else footing_transfer.main
            )
            return entry(command)
        output = arguments.output or log_folder / "selftest-result.json"
        if arguments.selftest:
            report = engine_service.run_packaging_selftest()
            engine_service.write_diagnostic_evidence(output, report)
            if sys.stdout is not None:
                print(f"M0b diagnostic selftest PASS (not building design): {output}")
            return 0
        if arguments.gui_selftest:
            from struct_ai.gui.smoke import run_gui_selftest

            return run_gui_selftest(output)
        if arguments.desktop_selftest:
            from struct_ai.gui.desktop_smoke import run_desktop_selftest

            return run_desktop_selftest(arguments.output)
        if arguments.assistant_selftest:
            from struct_ai.gui.assistant_smoke import run_assistant_selftest

            return run_assistant_selftest(arguments.output, arguments.assistant_test_endpoint)
        if arguments.frame_selftest:
            from struct_ai.gui.frame_smoke import run_frame_selftest

            return run_frame_selftest(arguments.output)
        if arguments.pdf_intake_selftest:
            from struct_ai.gui.pdf_intake_smoke import run_pdf_intake_selftest

            return run_pdf_intake_selftest(
                arguments.output, arguments.pdf_test_pdf, arguments.pdf_test_endpoint
            )
        if arguments.diagnostics:
            text = engine_service.get_diagnostics_text()
            if arguments.output:
                engine_service.write_diagnostic_evidence(arguments.output, {"diagnostics": text})
            if sys.stdout is not None:
                print(text)
            return 0
        if arguments.output:
            parser.error("--output requires a selftest, section command or --diagnostics")
        from struct_ai.gui.app import main as gui_main

        return gui_main()
    except Exception as error:
        details = (
            error.as_dict()
            if isinstance(error, EngineeringError)
            else {
                "type": type(error).__name__,
                "message": str(error),
                "clause": "APPLICATION / PACKAGING (not an IS-code clause)",
                "value": type(error).__name__,
                "limit": "working dependencies, resources and output/log directories",
            }
        )
        technical = traceback.format_exc()
        logging.getLogger("struct_ai").error("%s\n%s", details, technical)
        if sys.stderr is not None:
            print(technical, file=sys.stderr)
        if arguments.output and not (
            (
                arguments.desktop_selftest
                or arguments.assistant_selftest
                or arguments.pdf_intake_selftest
            )
            and (arguments.output.exists() or arguments.output.is_symlink())
        ):
            # Never overwrite UI evidence on a later failure, including a file race.
            # An output permission error is also fatal, never replaced with success.
            failure = {
                "kind": "LOCAL_ASSISTANT_PROTOCOL_SELFTEST_FAILURE"
                if arguments.assistant_selftest
                else "SYNTHETIC_PDF_INTAKE_SELFTEST_FAILURE"
                if arguments.pdf_intake_selftest
                else "M0B_SELFTEST_FAILURE",
                "status": "FAIL",
                "error": details,
                "technical_details": technical,
            }
            if arguments.assistant_selftest:
                failure.update(
                    {
                        "protocol_fixture_only": True,
                        "live_model_evidence": False,
                        "building_design_available": False,
                        "message": (
                            "This protocol-fixture selftest must NOT query a live model; "
                            "no live-model evidence is claimed."
                        ),
                    }
                )
            engine_service.write_diagnostic_evidence(arguments.output, failure)
        return 2
