"""Display returned M4 component checks/trace only; never report-side engineering."""

from __future__ import annotations

from struct_ai.design.ductile_models import DuctileRun
from struct_ai.design.notices import AMENDMENT_SCOPE_NOTICE, ENGINEERING_REVIEW_NOTICE


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render_ductile_report(run: DuctileRun) -> str:
    """The service revalidates contracts/hashes before this renderer. Units: returned fields."""
    r = run.result
    lines = ["# DRAFT — ductile component subchecks", ""]
    lines.extend(f"> **{_cell(w)}**" for w in r.warnings)
    lines.extend(
        (
            "",
            f"**Calculation:** {_cell(r.inputs.calculation_label)}",
            f"**Operation:** `{r.inputs.operation}`",
            f"**Status:** `{r.status}` — supplied subchecks ONLY, "
            "NOT complete M4 or code compliance.",
            f"**Engine / method:** `{r.engine_version}` / `{r.analysis_revision}`",
            f"**Result SHA-256:** `{run.result_hash}`",
            f"**Code-data SHA-256:** `{r.code_usage.data_digest}`",
            "",
            "## Scope and EXTERNAL evidence — read before any PASS",
            "",
        )
    )
    lines.extend(f"- {_cell(item)}" for item in r.limitations)
    lines.extend(
        (
            "",
            "## Explicit input (not a building model)",
            "",
            "```json",
            r.inputs.model_dump_json(indent=2),
            "```",
            "",
            "## Returned trace",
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
            "## Checks — explicit strictness, no passing tolerance",
            "",
            "Required minima are demand; provided amounts are capacity. LE means demand <= "
            "capacity; LT means demand < capacity. **An LT check FAILS at equality even with "
            "ratio 1.** No comparison is changed by display rounding. A failed SCWB check is "
            "not silently converted to a gravity-column exemption.",
            "",
            "| Check | Outcome | Demand | Comparison | Capacity / provided "
            "| Ratio | Units | Clause |",
            "|---|---|---:|---|---:|---:|---|---|",
        )
    )
    for c in r.checks:
        lines.append(
            f"| {_cell(c.name)} | {'PASS' if c.ok else 'FAIL'} | {c.demand:.17g} | "
            f"{c.comparison} | {c.capacity:.17g} | {c.ratio:.17g} | "
            f"{_cell(c.units)} | {_cell(c.clause)} |"
        )
    lines.extend(
        (
            "",
            "## Actual-use unverified code-data trace",
            "",
            "Only consumed records are counted in the mandatory warning. The global digest also "
            "identifies unused catalogue records; a newer catalogue can change it without "
            "changing the engineering quantities of an older tool. "
            "Historical results stay historical.",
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
