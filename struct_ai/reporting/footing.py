"""Display service-returned pad subchecks, trials and limitations; no report-side engineering."""

from __future__ import annotations

from struct_ai.design.footing_models import FootingRun
from struct_ai.design.notices import AMENDMENT_SCOPE_NOTICE, ENGINEERING_REVIEW_NOTICE
from struct_ai.reporting.beam_checks import _cell


def render_footing_report(run: FootingRun) -> str:
    """Render only a revalidated service run. Units: values copied from returned payload."""
    r = run.result
    lines = ["# DRAFT — square footing subchecks", ""]
    lines.extend(f"> **{_cell(w)}**" for w in r.warnings)
    lines.extend(
        (
            "",
            f"**{_cell(r.summary)}**",
            "",
            f"**Calculation:** {_cell(r.inputs.calculation_label)}",
            f"**Status:** `{r.status}` — NOT COMPLETE FOUNDATION DESIGN or code compliance.",
            f"**Engine / method:** `{r.engine_version}` / `{r.analysis_revision}`",
            f"**Result SHA-256:** `{run.result_hash}`",
            f"**Code-data SHA-256:** `{r.code_usage.data_digest}`",
            "",
            "## Scope and still-required engineering — read before any PASS",
            "",
        )
    )
    lines.extend(f"- {_cell(item)}" for item in r.limitations)
    if r.unperformed_checks:
        lines.extend(("", "## Calculations blocked by this revision", ""))
        lines.extend(f"- {_cell(item)}" for item in r.unperformed_checks)
    lines.extend(
        (
            "",
            "## Explicit external inputs and physical choices",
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
            "## Checks — no passing tolerance",
            "",
            "Required minima are demand; actual provisions are capacity. The literal demand <= "
            "capacity comparison determines each result. Rounding never changes the verdict.",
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
            "## Bottom-bar search — each actual candidate retained",
            "",
            "Trial acceptance is only the bar-dependent subchecks, not overall footing acceptance. "
            "The main check table retains the last trial. All trial checks are preserved in JSON. "
            "A failed overall result publishes no successful bottom-steel layout.",
            "",
            "| Bars EACH way | Area EACH way (mm²) | Centres (mm) | Neutral axis (mm) "
            "| Trial subchecks | Failed checks |",
            "|---:|---:|---:|---:|---|---|",
        )
    )
    for t in r.bar_trials:
        lines.append(
            f"| {t.bars_each_direction} | {t.provided_area_each_direction_mm2:.17g} | "
            f"{t.centre_spacing_mm:.17g} | {t.neutral_axis_mm:.17g} | "
            f"{'PASS' if t.accepted_for_subchecks else 'FAIL'} | "
            f"{_cell('; '.join(c.name for c in t.checks if not c.ok))} |"
        )
    lines.extend(
        (
            "",
            "## Actual-use unverified code-data trace",
            "",
            "The entire selected Table-19 column/axis is consumed to check ordered interpolation. "
            "The global digest also identifies unused records; it is not a compliance certificate.",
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
