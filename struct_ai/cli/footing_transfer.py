"""File transport for the same continued-bar transfer service, never a second engine."""

from __future__ import annotations

from struct_ai.cli.section_files import run_file_cli
from struct_ai.services import engine_service


def main(argv: list[str] | None = None) -> int:
    """Delegate parsing/calculation/reporting to the sole service boundary. Units: payload."""
    return run_file_cli(
        argv,
        description=(
            "UNVERIFIED straight continued-bar axial transfer subchecks, NOT complete connection, "
            "dowel/splice or foundation design."
        ),
        calculate=engine_service.run_footing_transfer_json,
        render=engine_service.footing_transfer_report,
    )


if __name__ == "__main__":
    raise SystemExit(main())
