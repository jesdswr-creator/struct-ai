"""Display the service-returned transfer trace; no load sharing or engineering recalculation."""

from __future__ import annotations

from struct_ai.design.footing_transfer_models import FootingTransferRun
from struct_ai.design.notices import AMENDMENT_SCOPE_NOTICE, ENGINEERING_REVIEW_NOTICE
from struct_ai.reporting.beam_checks import _cell


def render_transfer_report(run: FootingTransferRun) -> str:
    """Returned quantities/checks/metadata only. Units: copied from the checked payload."""
    r = run.result
    lines = ["# DRAFT — column-to-pad bearing and continued-bar subchecks", ""]
    lines.extend(f"> **{_cell(w)}**" for w in r.warnings)
    lines.extend(
        (
            "",
            f"**{_cell(r.summary)}**",
            "",
            f"**Calculation:** {_cell(r.inputs.calculation_label)}",
            f"**Status:** `{r.status}` — NOT COMPLETE CONNECTION/FOUNDATION DESIGN.",
            f"**Engine / method:** `{r.engine_version}` / `{r.analysis_revision}`",
            f"**Result SHA-256:** `{run.result_hash}`",
            f"**Code-data SHA-256:** `{r.code_usage.data_digest}`",
            "",
            "## Scope and required external drawing checks",
            "",
        )
    )
    lines.extend(f"- {_cell(item)}" for item in r.limitations)
    lines.extend(
        (
            "",
            "## Explicit inputs — no inferred project facts",
            "",
            "```json",
            r.inputs.model_dump_json(indent=2),
            "```",
            "",
            "## Returned quantities",
            "",
            "| Quantity | Value | Units | Basis |",
            "|---|---:|---|---|",
        )
    )
    for q in r.quantities:
        lines.append(f"| {_cell(q.name)} | {q.value:.17g} | {_cell(q.units)} | {_cell(q.basis)} |")
    lines.extend(
        (
            "",
            "## Returned checks",
            "",
            "Minima use required/provided. Literal demand <= capacity determines each check; "
            "rounding does not change its verdict. A material force bound does not waive "
            "anchorage.",
            "",
            "| Check | Outcome | Demand | Capacity | Ratio | Units | Clause |",
            "|---|---|---:|---:|---:|---|---|",
        )
    )
    for c in r.checks:
        lines.append(
            f"| {_cell(c.name)} | {'PASS' if c.ok else 'FAIL'} | {c.demand:.17g} | "
            f"{c.capacity:.17g} | {c.ratio:.17g} | {_cell(c.units)} | {_cell(c.clause)} |"
        )
    lines.extend(
        (
            "",
            "## Actual-use unverified code-data trace",
            "",
            "| Identifier | Value | Units | Verified | Edition | Clause | Source / review note |",
            "|---|---:|---|---|---|---|---|",
        )
    )
    for record in r.code_usage.constants:
        d = record.data
        lines.append(
            f"| `{record.identifier}` | {d.value} | {_cell(d.units)} | {d.verified} | "
            f"{_cell(d.code_edition)} | {_cell(d.clause)} | "
            f"{_cell(d.source)}; {_cell(d.verification_note)} |"
        )
    lines.extend(("", f"**{ENGINEERING_REVIEW_NOTICE}**", ""))
    if AMENDMENT_SCOPE_NOTICE not in r.warnings:
        lines.insert(2, f"> **{_cell(AMENDMENT_SCOPE_NOTICE)}**")
    return "\n".join(lines)
