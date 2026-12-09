"""Traceable directional-factor templates, not a complete building combination set."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from struct_ai.codes.registry import CodeRegistry
from struct_ai.exceptions import InputOutOfRange
from struct_ai.loads.seismic_combinations import (
    CombinationTemplateInput,
    CombinationTemplateRun,
    generate_combination_template,
)
from struct_ai.resources import resource_path
from struct_ai.services.section_workspace import _write_new

TEMPLATE_FILE_BYTES = 250_000


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="DRAFT DIRECTIONAL COMBINATION TEMPLATE (bounded software contract)",
        value=value,
        limit="one explicitly selected mode, correctly named source columns and scope confirmation",
    )


def generate(
    mode: str, source_names: list[str] | tuple[str, ...], confirmed: bool
) -> CombinationTemplateRun:
    try:
        data = CombinationTemplateInput.model_validate_json(
            json.dumps(
                {"mode": mode, "source_names": source_names, "scope_confirmed": confirmed},
                allow_nan=False,
            )
        )
        return generate_combination_template(data, CodeRegistry.load(resource_path("codes")))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise _error(
            "Cannot generate a directional template for these inputs.", str(error)
        ) from error


def validate_run(value: Any) -> CombinationTemplateRun:
    try:
        if isinstance(value, CombinationTemplateRun):
            value = value.model_dump(mode="json", warnings="error")
        return CombinationTemplateRun.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError, ArithmeticError) as error:
        raise _error(
            "Invalid or altered directional template; not accepted.", str(error)
        ) from error


def visible_rows(value: Any) -> list[list[str]]:
    run = validate_run(value)
    return [[row.name, *(str(factor) for factor in row.factors)] for row in run.result.rows]


def report(value: Any) -> str:
    checked = validate_run(value)
    result = checked.result
    lines = [
        "DRAFT RC DIRECTIONAL GRAVITY + EARTHQUAKE FACTORS — INCOMPLETE SET",
        "NOT A SEISMIC ANALYSIS · NOT A MEMBER OR BUILDING DESIGN · NOT FOR CONSTRUCTION",
        result.code_usage.warning or "No unverified code constants recorded.",
        f"Selected mode: {result.inputs.mode}; "
        f"source columns: {', '.join(result.inputs.source_names)}",
        "This is one scenario using independent signed LINEAR source responses only. Source names",
        "do not establish the content, independence, valid correlation or suitability of cases.",
        "No wind, other gravity/live patterns, accidental torsion variants, vertical-action",
        "generation, service/stability combinations, special loads or completeness are checked.",
        "A response-spectrum/modal peak is not automatically a concurrent signed response vector.",
        "For three directions the general 100:30:30 rule's X-, Y- and Z-primary sign permutations",
        "are included; the printed factored-expression list appears to omit Z-primary entries.",
        "The applicable controlled edition, amendments, project conditions and all other required",
        "cases and seismic/detailing checks must be established independently by an engineer.",
        "",
        "Factors in source-column order (gravity + this selected seismic scenario only):",
    ]
    for row in result.rows:
        lines.append(f"{row.name}: " + ", ".join(f"{v:.12g}" for v in row.factors))
    lines += ["", "CONSUMED UNVERIFIED DRAFT RECORDS:"]
    for record in result.code_usage.constants:
        entry = record.data
        lines.append(
            f"{record.identifier} = {entry.value} {entry.units} | {entry.clause} | "
            f"verified={str(entry.verified).lower()} | {entry.source}"
        )
    lines += [
        f"Code-data SHA-256: {result.code_usage.data_digest}",
        f"Template SHA-256: {checked.result_hash} (change detector, not a signature)",
        "Copied factor rows are editable. Save this plan separately; it is not embedded in a",
        "multi-case result and does not prove the saved factors remained unchanged.",
    ]
    return "\n".join(lines) + "\n"


def save_result(path: Path, value: Any) -> str:
    checked = validate_run(value)
    return _write_new(path, checked.model_dump_json(indent=2) + "\n", max_bytes=TEMPLATE_FILE_BYTES)


def save_report(path: Path, value: Any) -> str:
    return _write_new(path, report(value), max_bytes=TEMPLATE_FILE_BYTES)
