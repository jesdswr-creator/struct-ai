"""Service, forms and bounded files for explicit one-way surface-load arithmetic."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from struct_ai.exceptions import InputOutOfRange
from struct_ai.loads.surface import BALANCE_ABS_TOL, BALANCE_REL_TOL, calculate_surface_loads
from struct_ai.loads.surface_models import SurfaceLoadInput, SurfaceLoadRun
from struct_ai.services.section_workspace import _decode_object, _write_new, read_text

SURFACE_FILE_BYTES = 250_000
FORM_KEYS = frozenset(
    {
        "x_bays",
        "y_bays",
        "storeys",
        "bay_x_m",
        "bay_y_m",
        "span_direction",
        "dead_kn_m2",
        "imposed_kn_m2",
    }
)


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="ONE-WAY SURFACE LOAD TAKE-DOWN (software contract, not an IS-code rule)",
        value=value,
        limit="explicit finite grid, direction, per-level pressures and scope confirmation",
    )


def validate_input(value: Any) -> SurfaceLoadInput:
    """Revalidate even model instances; accept JSON arrays but not nonfinite values."""
    try:
        if isinstance(value, SurfaceLoadInput):
            value = value.model_dump(mode="json", warnings="error")
        return SurfaceLoadInput.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise _error(
            "Surface-load inputs are incomplete or outside software limits.", str(error)
        ) from error


def parse_fields(fields: dict[str, str], confirmed: bool) -> SurfaceLoadInput:
    """Parse only explicit form text; pressure lists are ordered from bottom to roof."""
    if not isinstance(fields, dict) or set(fields) != FORM_KEYS:
        raise _error("Enter all and only the current surface-load fields.", repr(fields))
    try:
        if any(
            not isinstance(text, str) or not text.strip() or len(text) > 160
            for text in fields.values()
        ):
            raise ValueError("Every field must contain bounded explicit text")
        payload: dict[str, Any] = {
            key: int(fields[key].strip()) for key in ("x_bays", "y_bays", "storeys")
        }
        payload |= {key: float(fields[key].strip()) for key in ("bay_x_m", "bay_y_m")}
        payload["span_direction"] = fields["span_direction"].strip()
        for key in ("dead_kn_m2", "imposed_kn_m2"):
            parts = fields[key].split(",")
            if not 1 <= len(parts) <= 4 or any(not part.strip() for part in parts):
                raise ValueError("One to four explicit comma-separated pressures are required")
            payload[key] = [float(part.strip()) for part in parts]
        payload["scope_confirmed"] = confirmed
    except (ValueError, TypeError, OverflowError) as error:
        raise _error(
            "Enter explicit numbers and comma-separated level pressures.", str(error)
        ) from error
    return validate_input(payload)


def format_fields(value: Any) -> dict[str, str]:
    """Return editable input text only; the caller must clear confirmation on reopen."""
    data = validate_input(value)
    return {
        "x_bays": str(data.x_bays),
        "y_bays": str(data.y_bays),
        "storeys": str(data.storeys),
        "bay_x_m": str(data.bay_x_m),
        "bay_y_m": str(data.bay_y_m),
        "span_direction": data.span_direction,
        "dead_kn_m2": ", ".join(str(p) for p in data.dead_kn_m2),
        "imposed_kn_m2": ", ".join(str(p) for p in data.imposed_kn_m2),
    }


def run(value: Any) -> SurfaceLoadRun:
    """Calculate an explicitly confirmed take-down without importing a solver."""
    try:
        return calculate_surface_loads(validate_input(value))
    except ValueError as error:
        raise _error(
            "Surface-load arithmetic failed; no result was published.", str(error)
        ) from error


def validate_run(value: Any) -> SurfaceLoadRun:
    """Recompute outputs and hash rather than trusting an already-constructed model."""
    try:
        if isinstance(value, SurfaceLoadRun):
            value = value.model_dump(mode="json", warnings="error")
        return SurfaceLoadRun.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise _error("Invalid or altered surface-load result; not accepted.", str(error)) from error


def save_result(path: Path, value: Any) -> str:
    checked = validate_run(value)
    return _write_new(path, checked.model_dump_json(indent=2) + "\n", max_bytes=SURFACE_FILE_BYTES)


def open_inputs(path: Path) -> dict[str, str]:
    """Expose only editable text after checking evidence; never return old confirmation."""
    try:
        decoded = _decode_object(
            read_text(path, max_bytes=SURFACE_FILE_BYTES), max_bytes=SURFACE_FILE_BYTES
        )
        return format_fields(validate_run(decoded).result.inputs)
    except InputOutOfRange as error:
        raise _error(
            "Cannot open this bounded, intact surface-load result.", error.as_dict()
        ) from error


def report(value: Any) -> str:
    """Render all supported beam segments and load balances; displayed values are rounded."""
    run = validate_run(value)
    data = run.result.inputs
    lines = [
        "EXPERIMENTAL ONE-WAY SURFACE LOAD TAKE-DOWN — NOT A BUILDING DESIGN",
        "NOT APPLIED TO FRAME · NOT A SEISMIC WEIGHT · NO CODE COMBINATIONS",
        "Each panel is idealised as simply supported along its chosen span. Check real load path.",
        "Beam/column weight and wall loads are not calculated; treat them separately.",
        "Openings, cantilevers, irregular loads and continuity are not represented.",
        "Supply intended panel pressure components; nothing is added. Avoid double counting.",
        "Centreline-to-centreline plan is fully loaded; loads are separate and unfactored.",
        f"Grid: {data.x_bays} by {data.y_bays} bays; {data.bay_x_m:g} by {data.bay_y_m:g} m; "
        f"{data.storeys} levels. Panel span: {data.span_direction}.",
        "Downward line loads are kN/m; coordinates and tributary widths are m.",
        "X/Y first moments are positive sums of downward force times x/y, not frame moments.",
        "Displayed values are rounded; the JSON retains full numerical values.",
        "",
    ]
    for level in run.result.levels:
        lines.append(
            f"LEVEL {level.level}: area {level.area_m2:.6g} m²; "
            f"dead {level.dead_kn_m2:.6g} and imposed {level.imposed_kn_m2:.6g} kN/m²"
        )
        for name, pressure, actual in (
            (
                "Dead",
                level.dead_kn_m2,
                (
                    level.dead_total_kn,
                    level.dead_first_moment_x_kn_m,
                    level.dead_first_moment_y_kn_m,
                ),
            ),
            (
                "Imposed",
                level.imposed_kn_m2,
                (
                    level.imposed_total_kn,
                    level.imposed_first_moment_x_kn_m,
                    level.imposed_first_moment_y_kn_m,
                ),
            ),
        ):
            force = pressure * level.area_m2
            expected = (
                force,
                force * (data.x_bays * data.bay_x_m) / 2,
                force * (data.y_bays * data.bay_y_m) / 2,
            )
            lines.append(
                f"{name} balance: beam sum / uniform surface resultant; residual and bound"
            )
            for quantity, unit, beam_sum, surface in zip(
                ("Force", "X first moment", "Y first moment"),
                ("kN", "kN·m", "kN·m"),
                actual,
                expected,
                strict=True,
            ):
                tolerance = max(BALANCE_ABS_TOL, BALANCE_REL_TOL * max(abs(beam_sum), abs(surface)))
                lines.append(
                    f"  {quantity}: {beam_sum:.6g} / {surface:.6g} {unit}; "
                    f"residual {beam_sum - surface:.6g}; limit {tolerance:.6g}"
                )
        lines.append("Receiving beam segments (row, column; grid indices start at zero):")
        for beam in level.beams:
            lines.append(
                f"  {beam.direction} ({beam.row}, {beam.column}) {beam.support_line}: "
                f"({beam.start_xy_m[0]:.6g}, {beam.start_xy_m[1]:.6g}) → "
                f"({beam.end_xy_m[0]:.6g}, {beam.end_xy_m[1]:.6g}); "
                f"width {beam.tributary_width_m:.6g}; "
                f"dead {beam.dead_kn_m:.6g}; imposed {beam.imposed_kn_m:.6g}"
            )
        lines.append("")
    lines += [
        "Arithmetic equilibrium does not establish the actual slab behaviour or load sufficiency.",
        "The current frame cannot receive this variable beam/level pattern automatically.",
        "DRAFT: independently review the inputs, assumptions and results with a licensed engineer.",
        f"Result SHA-256: {run.result_hash} (change detector, not a signature)",
    ]
    return "\n".join(lines) + "\n"


def save_report(path: Path, value: Any) -> str:
    return _write_new(path, report(value), max_bytes=SURFACE_FILE_BYTES)
