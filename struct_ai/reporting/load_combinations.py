"""Human-readable trace for draft load-effect combinations. No engineering recalculation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from struct_ai.design.load_combination_models import LoadCombinationRun
from struct_ai.exceptions import InputOutOfRange
from struct_ai.serialization import canonical_json


def validate_load_combination_run(
    value: LoadCombinationRun | Mapping[str, Any],
) -> LoadCombinationRun:
    """Revalidate the complete result contract and hash before display/export."""
    if not isinstance(value, LoadCombinationRun | Mapping):
        raise InputOutOfRange(
            "A load-combination report requires a completed result from the service.",
            clause="M5 LOAD-COMBINATION REPORT INPUT (software contract)",
            value=type(value).__name__,
            limit="LoadCombinationRun with matching result hash and reproduced effects",
        )
    payload: Any = (
        value.model_dump(mode="json", warnings="error")
        if isinstance(value, LoadCombinationRun)
        else dict(value)
    )
    try:
        return LoadCombinationRun.model_validate_json(canonical_json(payload))
    except (ValidationError, TypeError, ValueError) as error:
        raise InputOutOfRange(
            "Load-combination result is invalid or changed; no report was rendered.",
            clause="M5 LOAD-COMBINATION REPORT INPUT (software contract)",
            value=payload,
            limit=str(error),
        ) from error


def render_load_combination_report(value: LoadCombinationRun | Mapping[str, Any]) -> str:
    """Render exact factors, external effects, source metadata and all limitations."""
    run = validate_load_combination_run(value)
    result = run.result
    lines = [
        "DRAFT ULS LOAD-EFFECT COMBINATIONS · PUBLIC-SOURCE FACTORS UNVERIFIED",
        "NOT A BUILDING ANALYSIS / NOT CODE-COMPLIANCE APPROVAL / NOT FOR CONSTRUCTION",
        f"Calculation: {result.inputs.calculation_label}",
        f"Run SHA-256 (change detector, not signature): {run.result_hash}",
        f"Code data SHA-256: {result.code_usage.data_digest}",
        "Action basis: characteristic, unfactored externally supplied response effects.",
        "Global XYZ force/moment signs are preserved; this report performs no analysis.",
        "",
        "SUPPLIED CASES",
    ]
    for case in result.inputs.cases:
        lines.append(
            f"{case.case_id}: {case.action_kind} / {case.direction}; "
            f"{len(case.effects)} response location(s)"
        )
        for effect in case.effects:
            vector = effect.actions
            lines.append(
                f"  {effect.location_id}: Fx={vector.fx_kn:.10g} kN, "
                f"Fy={vector.fy_kn:.10g} kN, Fz={vector.fz_kn:.10g} kN, "
                f"Mx={vector.mx_kn_m:.10g} kN·m, My={vector.my_kn_m:.10g} kN·m, "
                f"Mz={vector.mz_kn_m:.10g} kN·m"
            )
    lines.extend(("", "GENERATED DRAFT COMBINATIONS"))
    for combination in result.combinations:
        terms = " + ".join(
            f"{term.factor:.10g} * {term.case_id} [{term.factor_record_id}]"
            for term in combination.terms
        )
        lines.append(f"{combination.combination_id}: {terms}")
        for effect in combination.effects:
            vector = effect.actions
            lines.append(
                f"  {effect.location_id}: Fx={vector.fx_kn:.10g} kN, "
                f"Fy={vector.fy_kn:.10g} kN, Fz={vector.fz_kn:.10g} kN, "
                f"Mx={vector.mx_kn_m:.10g} kN·m, My={vector.my_kn_m:.10g} kN·m, "
                f"Mz={vector.mz_kn_m:.10g} kN·m"
            )
    lines.extend(("", "ACTUALLY CONSUMED SOURCE RECORDS"))
    for record in result.code_usage.constants:
        data = record.data
        value_text = "MISSING" if data.value is None else f"{data.value:.10g} {data.units}"
        lines.extend(
            (
                f"{record.identifier}: {value_text} · {data.clause}",
                f"  Edition: {data.code_edition}",
                f"  Source: {data.source}",
                f"  Verification: {data.verification_note}",
            )
        )
    lines.append("")
    if result.warnings:
        lines.append("WARNINGS")
        lines.extend(f"- {warning}" for warning in result.warnings)
        lines.append("")
    lines.append("MANDATORY LIMITATIONS")
    lines.extend(f"- {limitation}" for limitation in result.limitations)
    return "\n".join(lines)
