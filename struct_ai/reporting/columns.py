"""Render only returned column values; no reporting-side engineering. Units: payload."""

from __future__ import annotations

from struct_ai.design.column_models import ColumnAssessmentRun
from struct_ai.design.notices import AMENDMENT_SCOPE_NOTICE, ENGINEERING_REVIEW_NOTICE


def _cell(value: object) -> str:
    """Keep untrusted labels inert in Markdown tables. Units: unchanged."""
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render_column_report(run: ColumnAssessmentRun) -> str:
    """Detailed calculation/provenance trace from a service-revalidated run. Units: source."""
    result = run.result
    lines = ["# DRAFT — rectangular column P-M / biaxial assessment", ""]
    lines.extend(f"> **{_cell(w)}**" for w in result.warnings)
    lines.extend(
        (
            "",
            f"**Calculation:** {_cell(result.inputs.calculation_label)}",
            f"**Status:** `{result.status}` — section subchecks ONLY; not complete "
            f"member approval.",
            f"**Engine / revision:** `{result.engine_version}` / `{result.analysis_revision}`",
            f"**Explicit calculation method:** `{result.inputs.method}`",
            f"**Result SHA-256:** `{run.result_hash}`",
            f"**Code-data SHA-256:** `{result.code_usage.data_digest}`",
            "",
            "## Explicit inputs and sign convention",
            "",
            "Compression is positive. Width is local x; depth is local y. Positive Mx compresses "
            "the +y face; positive My compresses the +x face. This is not yet a "
            "frame-axis mapping.",
            "",
            "```json",
            result.inputs.model_dump_json(indent=2),
            "```",
            "",
            "## Declared cage — returned discrete bars",
            "",
            "The input identifies uniform or alternating diameters. Alternating cages place the "
            "primary diameter at each corner and even-index face position; odd positions use "
            "the alternate diameter. These are supplied positions, not automatic bar selection "
            "or a detailing-adequacy check. Coordinates and areas below are returned by the "
            "engine; bar numbering matches the equilibrium tables.",
            "",
            "| Bar | x (mm) | y (mm) | Area (mm²) |",
            "|---|---:|---:|---:|",
        )
    )
    for i, bar in enumerate(result.bars, 1):
        lines.append(f"| {i} | {bar.x_mm:.15g} | {bar.y_mm:.15g} | {bar.area_mm2:.15g} |")
    lines.extend(
        (
            "",
            "## Returned trace",
            "",
            "| Quantity | Value | Units | Basis |",
            "|---|---:|---|---|",
        )
    )
    for q in result.quantities:
        lines.append(f"| {_cell(q.name)} | {q.value:.15g} | {_cell(q.units)} | {_cell(q.basis)} |")
    lines.extend(("", "## Same-axial-load equilibrium solutions", ""))
    for capacity in (result.x_capacity, result.y_capacity):
        s = capacity.state
        lines.extend(
            (
                f"### {s.axis} axis",
                "",
                f"- Strain regime: `{s.regime}`; D/x: {s.depth_over_neutral_axis:.15g}.",
                f"- Neutral axis: {s.neutral_axis_mm!r} mm (null means uniform compression).",
                f"- High/low edge strains: {s.compression_edge_strain:.15g} / "
                f"{s.opposite_edge_strain:.15g}.",
                f"- Concrete force: {s.concrete_force_n:.15g} N; first moment: "
                f"{s.concrete_first_moment_n_mm:.15g} N·mm.",
                f"- Net steel force (steel minus displaced concrete): "
                f"{s.steel_net_force_n:.15g} N.",
                f"- Returned axial force: {s.axial_force_kn:.15g} kN; raw axial-root capacity: "
                f"{s.moment_kn_m:.15g} kN·m.",
                f"- Explicit conservative-domain bound: "
                f"{capacity.conservative_domain_bound_kn_m!r} kN·m (null in direct mode).",
                f"- USED capacity: {capacity.used_moment_capacity_kn_m:.15g} kN·m; "
                f"explicit reduction from raw root: {capacity.conservative_reduction_kn_m:.15g} "
                "kN·m. The used value cannot exceed the raw axial root.",
                f"- Axial residual: {capacity.axial_residual_n:.15g} N; numerical root "
                f"tolerance: {capacity.axial_numerical_tolerance_n:.15g} N.",
                f"- Moment bracket width: {capacity.moment_bracket_width_kn_m:.15g} kN·m; "
                f"iterations: {capacity.root_iterations}.",
                "",
                "| Bar | Depth from compression face (mm) | Strain | Steel stress "
                "(N/mm²) | Displaced concrete (N/mm²) | Net force (N) |",
                "|---|---:|---:|---:|---:|---:|",
            )
        )
        for i, bar in enumerate(s.bars, 1):
            lines.append(
                f"| {i} | {bar.depth_from_compression_face_mm:.15g} | {bar.strain:.15g} | "
                f"{bar.steel_stress_n_mm2:.15g} | "
                f"{bar.displaced_concrete_stress_n_mm2:.15g} | {bar.net_force_n:.15g} |"
            )
    lines.extend(
        (
            "",
            "## Actual and minimum-eccentricity cases",
            "",
            "Both one-axis-at-a-time cases retain the companion actual moment. Signs are preserved "
            "in inputs; the declared symmetric cage makes the load-contour test "
            "depend on magnitudes.",
            "",
            "| Case | Mx (kN·m) | My (kN·m) | X term | Y term | Sum |",
            "|---|---:|---:|---:|---:|---:|",
        )
    )
    for case in result.load_cases:
        lines.append(
            f"| {_cell(case.name)} | {case.moment_x_kn_m:.15g} | {case.moment_y_kn_m:.15g} | "
            f"{case.x_term:.15g} | {case.y_term:.15g} | {case.utilisation:.15g} |"
        )
    lines.extend(
        (
            "",
            "## Checks — no passing tolerance",
            "",
            "| Check | Outcome | Demand | Capacity / provided | Ratio | Units | Clause |",
            "|---|---|---:|---:|---:|---|---|",
        )
    )
    for check in result.checks:
        lines.append(
            f"| {_cell(check.name)} | {'PASS' if check.ok else 'FAIL'} | {check.demand:.15g} | "
            f"{check.capacity:.15g} | {check.ratio:.15g} | {_cell(check.units)} | "
            f"{_cell(check.clause)} |"
        )
    lines.extend(("", "## Signed interaction-curve diagnostics", ""))
    for curve in result.curves:
        lines.append(
            f"- {curve.axis}: closed={curve.signed_curve_closed}; axial "
            f"ordering={curve.axial_ordered}; "
            f"raw sampled convexity={curve.sampled_convex}; minimum signed-sine "
            f"turn={curve.minimum_normalised_turn:.15g}; "
            f"verification positive-branch points={curve.verification_point_count}; "
            f"roundoff threshold={curve.convexity_roundoff_tolerance:.15g}; "
            f"raw pure bending={curve.pure_bending_capacity.state.moment_kn_m:.15g} kN·m. "
            f"Conservative domain convex={curve.conservative_domain_convex}; "
            f"minimum signed-sine turn={curve.conservative_domain_minimum_turn:.15g}; "
            f"full signed vertices={curve.conservative_vertex_count}; "
            f"axial limits=({curve.conservative_axial_lower_kn:.15g}, "
            f"{curve.conservative_axial_upper_kn:.15g}) kN."
        )
    lines.append(
        "Raw display coordinates, a reduced-vertex inner-domain plot and actual-Pu strain states "
        "are in the result JSON. Verification uses a denser grid and both sides of material "
        "transitions. The explicit conservative mode intersects inward half-planes; it is NOT an "
        "IS-code factor or a convex hull. Its bound is always limited by the direct root at the "
        "actual Pu. The plotted polygon alone must not be used to approve another load case."
    )
    lines.extend(("", "## Limitations and human review", ""))
    lines.extend(f"- {_cell(item)}" for item in result.limitations)
    lines.extend(
        (
            "",
            "## Actual-use code-data provenance",
            "",
            "| Identifier | Value | Units | Verified | Clause | Edition | Source / note |",
            "|---|---:|---|---|---|---|---|",
        )
    )
    for record in result.code_usage.constants:
        d = record.data
        lines.append(
            f"| `{record.identifier}` | {d.value} | {_cell(d.units)} | {d.verified} | "
            f"{_cell(d.clause)} | {_cell(d.code_edition)} | {_cell(d.source)}; "
            f"{_cell(d.verification_note)} |"
        )
    lines.extend(("", f"**{ENGINEERING_REVIEW_NOTICE}**", ""))
    if AMENDMENT_SCOPE_NOTICE not in result.warnings:
        lines.insert(2, f"> **{_cell(AMENDMENT_SCOPE_NOTICE)}**")
    return "\n".join(lines)
