"""Explicit M3 short-column section CLI; no engineering outside the service. Units: suffixes."""

from __future__ import annotations

from struct_ai.cli.section_files import run_file_cli
from struct_ai.services import engine_service


def main(argv: list[str] | None = None) -> int:
    """Use the same validation, numerical checks and trace as the native UI. Units: payload."""
    return run_file_cli(
        argv,
        description="UNVERIFIED short-column assessment, NOT complete member/building design.",
        calculate=engine_service.run_column_json,
        render=engine_service.column_report,
    )


if __name__ == "__main__":
    raise SystemExit(main())
