"""Service/forms/files for manual-input seismic-force arithmetic, not seismic analysis."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from struct_ai.exceptions import InputOutOfRange
from struct_ai.loads.seismic_arithmetic import (
    SeismicArithmeticInput,
    SeismicArithmeticRun,
    calculate_seismic_arithmetic,
)
from struct_ai.services.section_workspace import _decode_object, _write_new, read_text

SEISMIC_FILE_BYTES = 250_000
_LEVEL_LIST_KEYS = frozenset({"heights_m", "seismic_weights_kn"})
FORM_KEYS = frozenset(
    {
        "source_reference",
        "zone_factor_z",
        "importance_factor_i",
        "response_factor_r",
        "spectrum_x",
        "spectrum_y",
        "minimum_horizontal_coefficient",
        "heights_m",
        "seismic_weights_kn",
    }
)


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="SEISMIC FORCE ARITHMETIC (software contract, not a code provision)",
        value=value,
        limit="complete finite explicit values, ordered weights/heights and scope confirmation",
    )


def validate_input(value: Any) -> SeismicArithmeticInput:
    try:
        if isinstance(value, SeismicArithmeticInput):
            value = value.model_dump(mode="json", warnings="error")
        return SeismicArithmeticInput.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise _error(
            "Seismic arithmetic inputs are incomplete or outside software bounds.", str(error)
        ) from error


def parse_fields(fields: dict[str, str], confirmed: bool) -> SeismicArithmeticInput:
    if not isinstance(fields, dict) or set(fields) != FORM_KEYS:
        raise _error("Enter all and only the current seismic arithmetic fields.", repr(fields))
    try:
        if any(
            not isinstance(text, str)
            or not text.strip()
            or len(text)
            > (500 if key == "source_reference" else 320 if key in _LEVEL_LIST_KEYS else 160)
            for key, text in fields.items()
        ):
            raise ValueError("Every field requires bounded explicit text")
        payload: dict[str, Any] = {"source_reference": fields["source_reference"].strip()}
        for key in FORM_KEYS - {"source_reference", "heights_m", "seismic_weights_kn"}:
            payload[key] = float(fields[key].strip())
        for key in ("heights_m", "seismic_weights_kn"):
            items = fields[key].split(",")
            if not 1 <= len(items) <= 8 or any(not item.strip() for item in items):
                raise ValueError("Enter one to eight comma-separated values in each level list")
            payload[key] = [float(item.strip()) for item in items]
        payload["scope_confirmed"] = confirmed
    except (ValueError, TypeError, OverflowError) as error:
        raise _error("Enter explicit finite coefficients and level lists.", str(error)) from error
    return validate_input(payload)


def format_fields(value: Any) -> dict[str, str]:
    data = validate_input(value)
    return {
        "source_reference": data.source_reference,
        "zone_factor_z": str(data.zone_factor_z),
        "importance_factor_i": str(data.importance_factor_i),
        "response_factor_r": str(data.response_factor_r),
        "spectrum_x": str(data.spectrum_x),
        "spectrum_y": str(data.spectrum_y),
        "minimum_horizontal_coefficient": str(data.minimum_horizontal_coefficient),
        "heights_m": ", ".join(map(str, data.heights_m)),
        "seismic_weights_kn": ", ".join(map(str, data.seismic_weights_kn)),
    }


def run(value: Any) -> SeismicArithmeticRun:
    try:
        return calculate_seismic_arithmetic(validate_input(value))
    except (ValidationError, ValueError, ArithmeticError) as error:
        raise _error("Seismic arithmetic failed; no result was published.", str(error)) from error


def validate_run(value: Any) -> SeismicArithmeticRun:
    try:
        if isinstance(value, SeismicArithmeticRun):
            value = value.model_dump(mode="json", warnings="error")
        return SeismicArithmeticRun.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise _error(
            "Invalid or altered seismic arithmetic result; not accepted.", str(error)
        ) from error


def save_result(path: Path, value: Any) -> str:
    checked = validate_run(value)
    return _write_new(path, checked.model_dump_json(indent=2) + "\n", max_bytes=SEISMIC_FILE_BYTES)


def open_inputs(path: Path) -> dict[str, str]:
    decoded = _decode_object(
        read_text(path, max_bytes=SEISMIC_FILE_BYTES), max_bytes=SEISMIC_FILE_BYTES
    )
    return format_fields(validate_run(decoded).result.inputs)


def report(value: Any) -> str:
    checked = validate_run(value)
    r, data = checked.result, checked.result.inputs
    lines = [
        "EXPERIMENTAL HORIZONTAL SEISMIC-FORCE ARITHMETIC — NOT SEISMIC ANALYSIS",
        "NOT APPLIED TO THE FRAME · NOT A BUILDING DESIGN · NO CODE COMPLIANCE CLAIM",
        "The user supplied ALL coefficients, the minimum and seismic weights. The application",
        "does not choose or verify code, edition, amendments, site, method, mass, "
        "period or spectrum.",
        "Check applicability, minimum base shear, all effects and sources with a licensed "
        "engineer.",
        "No diaphragm, accidental torsion, vertical action, dynamic analysis, drift, member design",
        "or code combinations are provided. Values are not safe to use as a building design.",
        f"User source / design-basis note: {data.source_reference}",
        f"Z={data.zone_factor_z:.12g}; I={data.importance_factor_i:.12g}; "
        f"R={data.response_factor_r:.12g}; "
        f"user minimum Ah={data.minimum_horizontal_coefficient:.12g}",
        "Ah,raw=(Z/2)(I/R)(Sa/g); Ah,used=max(Ah,raw, user minimum); V=Ah,used * ΣW.",
        "Level force V*W_i*h_i²/Σ(W_j*h_j²); storey shear is cumulative from that level to roof.",
        "For negative direction reverse ALL signs; this is not a separate torsion/vertical case.",
        "Displayed values are rounded; JSON retains full precision. Units: kN, m and kN·m.",
    ]
    for axis in (r.x, r.y):
        lines += [
            "",
            f"DIRECTION {axis.direction}: Sa/g={axis.spectral_ordinate:.12g}; "
            f"Ah,raw={axis.calculated_coefficient:.12g}; Ah,used={axis.used_coefficient:.12g}",
            f"Total W={axis.total_seismic_weight_kn:.12g} kN; "
            f"+V={axis.positive_base_shear_kn:.12g} kN; "
            f"+base overturning={axis.positive_base_overturning_kn_m:.12g} kN·m",
            "Level | height m | supplied W kN | fraction | +force kN | +storey shear kN",
        ]
        for level in axis.levels:
            lines.append(
                f"{level.level} | {level.height_m:.12g} | {level.weight_kn:.12g} | "
                f"{level.distribution_fraction:.12g} | {level.positive_force_kn:.12g} | "
                f"{level.positive_storey_shear_kn:.12g}"
            )
    lines += [
        "",
        "DRAFT: independently review all inputs and missing effects; not for construction.",
        f"Result SHA-256: {checked.result_hash} (change detector, not a signature)",
    ]
    return "\n".join(lines) + "\n"


def save_report(path: Path, value: Any) -> str:
    return _write_new(path, report(value), max_bytes=SEISMIC_FILE_BYTES)
