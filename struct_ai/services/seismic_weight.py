"""Native-form, draft seismic-weight calculation and separate new-only evidence files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from struct_ai.codes.registry import CodeRegistry
from struct_ai.exceptions import InputOutOfRange
from struct_ai.loads.seismic_weight import (
    SeismicWeightInput,
    SeismicWeightRun,
    calculate_seismic_weight,
)
from struct_ai.resources import resource_path
from struct_ai.services.section_workspace import _decode_object, _write_new, read_text

WEIGHT_FILE_BYTES = 250_000  # File bound, not a code limit.
_LEVEL_KEYS = (
    "height_m",
    "area_m2",
    "allocated_dead_kn",
    "imposed_kn_m2",
    "fixed_equipment_kn",
    "partition_kn_m2",
)


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="DRAFT SEISMIC WEIGHT (bounded software contract)",
        value=value,
        limit="explicit apportioned weights, one to eight levels and scope confirmation",
    )


def validate_input(value: Any) -> SeismicWeightInput:
    try:
        if isinstance(value, SeismicWeightInput):
            value = value.model_dump(mode="json", warnings="error")
        return SeismicWeightInput.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise _error(
            "Seismic weight inputs are incomplete or outside software bounds.", str(error)
        ) from error


def parse_fields(reference: str, rows: list[list[str]], confirmed: bool) -> SeismicWeightInput:
    if not isinstance(reference, str) or not reference.strip() or len(reference) > 500:
        raise _error("Enter the source and allocation reference.", reference)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 8:
        raise _error("Enter one to eight levels, with the roof last.", repr(rows))
    try:
        levels = []
        for row in rows:
            if not isinstance(row, list) or len(row) != len(_LEVEL_KEYS):
                raise ValueError("Every level requires six explicit values")
            if any(not isinstance(v, str) or not v.strip() or len(v) > 80 for v in row):
                raise ValueError("Every cell requires an explicit number, including zero")
            levels.append(dict(zip(_LEVEL_KEYS, (float(v.strip()) for v in row), strict=True)))
        return validate_input(
            {"source_reference": reference.strip(), "levels": levels, "scope_confirmed": confirmed}
        )
    except (ValueError, TypeError, OverflowError) as error:
        raise _error("Enter finite numbers in every level cell.", str(error)) from error


def format_fields(value: Any) -> tuple[str, list[list[str]]]:
    data = validate_input(value)
    return data.source_reference, [
        [str(getattr(level, key)) for key in _LEVEL_KEYS] for level in data.levels
    ]


def run(value: Any) -> SeismicWeightRun:
    data = validate_input(value)
    registry = CodeRegistry.load(resource_path("codes"))
    try:
        return calculate_seismic_weight(data, registry)
    except (ValidationError, ValueError, ArithmeticError) as error:
        raise _error("Seismic weight failed; no result was published.", str(error)) from error


def validate_run(value: Any) -> SeismicWeightRun:
    try:
        if isinstance(value, SeismicWeightRun):
            value = value.model_dump(mode="json", warnings="error")
        return SeismicWeightRun.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError, ArithmeticError) as error:
        raise _error(
            "Invalid or altered seismic-weight result; not accepted.", str(error)
        ) from error


def report(value: Any) -> str:
    checked = validate_run(value)
    result = checked.result
    inputs = result.inputs
    lines = [
        "DRAFT SEISMIC WEIGHT FROM USER-ALLOCATED LOADS — NOT A SEISMIC ANALYSIS",
        "NOT APPLIED TO FRAME · NOT BUILDING DESIGN · NOT FOR CONSTRUCTION",
        result.code_usage.warning or "No unverified code constants recorded.",
        "Public-source IS 1893:2016 draft; controlled edition, amendments, adoption and",
        "engineering applicability must be independently reviewed. Weights are user allocated.",
        "The last level is the roof. Floor live load uses its uniform imposed pressure class;",
        "roof imposed load is omitted; separately supplied permanent equipment is unreduced.",
        "Nonzero partitions use the greater of the supplied pressure and the draft minimum.",
        "Enter any higher applicable IS 875 minimum in that supplied pressure. Zero declares",
        "NO partitions. Dead loads must already include allocated walls/columns and exclude",
        "the separately entered equipment and partitions. Independence is not checked.",
        "Snow, sand, impacts, special equipment and exceptional imposed-load routes are excluded.",
        "Review allocation, site, occupancy, loading, mass and omitted effects independently.",
        f"Allocation / source note: {inputs.source_reference}",
        "Units: height m, area m², pressures kN/m², weights kN; full precision in JSON.",
        "Level | kind | height | area | dead | imposed pressure | fraction | included live | "
        "fixed equipment | entered partition | used partition | partition weight | total",
    ]
    for data, level in zip(inputs.levels, result.levels, strict=True):
        lines.append(
            f"{level.level} | {level.kind} | {data.height_m:.12g} | {data.area_m2:.12g} | "
            f"{data.allocated_dead_kn:.12g} | {data.imposed_kn_m2:.12g} | "
            f"{level.imposed_fraction:.12g} | {level.included_imposed_kn:.12g} | "
            f"{data.fixed_equipment_kn:.12g} | {data.partition_kn_m2:.12g} | "
            f"{level.used_partition_pressure_kn_m2:.12g} | {level.included_partition_kn:.12g} | "
            f"{level.seismic_weight_kn:.12g}"
        )
    lines += [
        f"Total seismic weight: {result.total_seismic_weight_kn:.12g} kN",
        "",
        "CONSUMED DRAFT RECORDS (all must be independently reviewed):",
    ]
    for record in result.code_usage.constants:
        entry = record.data
        lines.append(
            f"{record.identifier} = {entry.value} {entry.units} | {entry.clause} | "
            f"verified={str(entry.verified).lower()} | {entry.source}"
        )
    lines += [
        f"Code-data SHA-256: {result.code_usage.data_digest}",
        f"Result SHA-256: {checked.result_hash} (change detector, not a signature)",
    ]
    return "\n".join(lines) + "\n"


def save_result(path: Path, value: Any) -> str:
    checked = validate_run(value)
    return _write_new(path, checked.model_dump_json(indent=2) + "\n", max_bytes=WEIGHT_FILE_BYTES)


def open_inputs(path: Path) -> tuple[str, list[list[str]]]:
    decoded = _decode_object(
        read_text(path, max_bytes=WEIGHT_FILE_BYTES), max_bytes=WEIGHT_FILE_BYTES
    )
    return format_fields(validate_run(decoded).result.inputs)


def save_report(path: Path, value: Any) -> str:
    return _write_new(path, report(value), max_bytes=WEIGHT_FILE_BYTES)
