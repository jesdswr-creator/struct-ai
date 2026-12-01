"""Optional file route for the SAME desktop component services; not full M4. Units: payload."""

from __future__ import annotations

from struct_ai.cli.section_files import run_file_cli
from struct_ai.services import engine_service


def main(argv: list[str] | None = None) -> int:
    """No parallel maths, code data or input repair outside the sole service boundary."""
    return run_file_cli(
        argv,
        description="UNVERIFIED supplied ductile component subchecks, NOT complete design.",
        calculate=engine_service.run_ductile_checks_json,
        render=engine_service.ductile_checks_report,
    )


if __name__ == "__main__":
    raise SystemExit(main())
