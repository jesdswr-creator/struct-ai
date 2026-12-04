"""File transport for the same native square-pad service, not an alternate design engine."""

from __future__ import annotations

from struct_ai.cli.section_files import run_file_cli
from struct_ai.services import engine_service


def main(argv: list[str] | None = None) -> int:
    """No maths, defaults, coefficients or input repair outside engine_service. Units: payload."""
    return run_file_cli(
        argv,
        description="UNVERIFIED axial square-pad subchecks, NOT complete foundation design.",
        calculate=engine_service.run_footing_json,
        render=engine_service.footing_report,
    )


if __name__ == "__main__":
    raise SystemExit(main())
