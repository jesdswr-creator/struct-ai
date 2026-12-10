"""Native-form and evidence services for isolated draft horizontal spectrum arithmetic."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from struct_ai.codes.registry import CodeRegistry
from struct_ai.exceptions import InputOutOfRange, ScopeRefusal
from struct_ai.loads.seismic_spectrum import (
    HorizontalSpectrumInput,
    HorizontalSpectrumRun,
    calculate_horizontal_spectrum,
)
from struct_ai.resources import resource_path
from struct_ai.services.section_workspace import _decode_object, _write_new, read_text

SPECTRUM_FILE_BYTES = 250_000  # Resource bound, not a code limit.
FORM_KEYS = frozenset(
    {
        "source_reference",
        "method",
        "soil",
        "zone",
        "importance_factor_i",
        "response_factor_r",
        "period_x_s",
        "period_y_s",
    }
)
_NUMERIC_KEYS = frozenset({"importance_factor_i", "response_factor_r", "period_x_s", "period_y_s"})


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="DRAFT HORIZONTAL SPECTRUM (bounded software contract)",
        value=value,
        limit="explicit basis, method, soil, zone, I, R, two periods and scope confirmation",
    )


def validate_input(value: Any) -> HorizontalSpectrumInput:
    try:
        if isinstance(value, HorizontalSpectrumInput):
            value = value.model_dump(mode="json", warnings="error")
        return HorizontalSpectrumInput.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise _error(
            "Spectrum inputs are incomplete or outside software bounds.", str(error)
        ) from error


def parse_fields(fields: dict[str, str], confirmed: bool) -> HorizontalSpectrumInput:
    if not isinstance(fields, dict) or set(fields) != FORM_KEYS:
        raise _error("Enter all and only the explicit spectrum fields.", repr(fields))
    try:
        if any(
            not isinstance(value, str)
            or not value.strip()
            or len(value) > (500 if key == "source_reference" else 80)
            for key, value in fields.items()
        ):
            raise ValueError("Each field needs bounded explicit text")
        payload: dict[str, Any] = {key: value.strip() for key, value in fields.items()}
        for key in _NUMERIC_KEYS:
            payload[key] = float(payload[key])
        payload["scope_confirmed"] = confirmed
        return validate_input(payload)
    except (ValueError, TypeError, OverflowError) as error:
        raise _error(
            "Enter finite decimal numbers and explicit spectrum selections.", str(error)
        ) from error


def format_fields(value: Any) -> dict[str, str]:
    data = validate_input(value)
    return {key: str(getattr(data, key)) for key in FORM_KEYS}


def run(value: Any) -> HorizontalSpectrumRun:
    data = validate_input(value)
    registry = CodeRegistry.load(resource_path("codes"))
    try:
        return calculate_horizontal_spectrum(data, registry)
    except (ValidationError, ValueError, ArithmeticError) as error:
        raise _error("Spectrum calculation failed; no result was published.", str(error)) from error


def validate_run(value: Any) -> HorizontalSpectrumRun:
    try:
        if isinstance(value, HorizontalSpectrumRun):
            value = value.model_dump(mode="json", warnings="error")
        return HorizontalSpectrumRun.model_validate_json(json.dumps(value, allow_nan=False))
    except (
        ValidationError,
        ValueError,
        TypeError,
        RecursionError,
        ArithmeticError,
        ScopeRefusal,
    ) as error:
        raise _error("Invalid or altered spectrum result; not accepted.", str(error)) from error


def report(value: Any) -> str:
    checked = validate_run(value)
    result, inputs = checked.result, checked.result.inputs
    lines = [
        "DRAFT IS 1893:2016 HORIZONTAL SPECTRUM ORDINATES — NOT SEISMIC ANALYSIS",
        "NOT BUILDING DESIGN · NOT APPLIED TO FRAME · NOT FOR CONSTRUCTION",
        result.code_usage.warning or "No unverified code constants recorded.",
        "Five percent damping, normalised horizontal spectrum only. The selected zone, soil,",
        "I, R, periods and method are user-supplied; eligibility and site are NOT assessed.",
        "The displayed Ah is raw. NO minimum base shear, tall-building checks, site-specific",
        "spectra, foundation-embedment modification, vertical shaking, torsion, modal combination,",
        "dynamic scaling, code drift, forces, load combinations or member design are provided.",
        "The printed formula excludes equality at its breakpoints: this tool refuses those inputs.",
        "Some printed adjacent formulae differ at a breakpoint due to rounding; no smoothing",
        "or inferred equality is used. Project adoption and engineering review remain essential.",
        f"Source / basis note: {inputs.source_reference}",
        f"Method: {inputs.method}; soil type: {inputs.soil}; seismic zone: {inputs.zone}",
        f"Z={result.zone_factor_z:.12g}; I={inputs.importance_factor_i:.12g}; "
        f"R={inputs.response_factor_r:.12g}",
        "Direction | period (s) | branch | Sa/g | raw Ah (NO minimum applied)",
    ]
    for axis in (result.x, result.y):
        lines.append(
            f"{axis.direction} | {axis.period_s:.12g} | {axis.branch} | "
            f"{axis.sa_over_g:.12g} | {axis.raw_horizontal_coefficient:.12g}"
        )
    lines.extend(["", "CONSUMED DRAFT RECORDS (all require independent review):"])
    for record in result.code_usage.constants:
        entry = record.data
        lines.append(
            f"{record.identifier} = {entry.value} {entry.units} | {entry.clause} | "
            f"verified={str(entry.verified).lower()} | {entry.source}"
        )
    lines.extend(
        [
            f"Code-data SHA-256: {result.code_usage.data_digest}",
            f"Result SHA-256: {checked.result_hash} (change detector, not a signature)",
        ]
    )
    return "\n".join(lines) + "\n"


def save_result(path: Path, value: Any) -> str:
    checked = validate_run(value)
    return _write_new(path, checked.model_dump_json(indent=2) + "\n", max_bytes=SPECTRUM_FILE_BYTES)


def open_inputs(path: Path) -> dict[str, str]:
    decoded = _decode_object(
        read_text(path, max_bytes=SPECTRUM_FILE_BYTES), max_bytes=SPECTRUM_FILE_BYTES
    )
    return format_fields(validate_run(decoded).result.inputs)


def save_report(path: Path, value: Any) -> str:
    return _write_new(path, report(value), max_bytes=SPECTRUM_FILE_BYTES)
