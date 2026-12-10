"""Readable mechanics evidence for the experimental frame, not a design report."""

from __future__ import annotations

from typing import Any

from struct_ai.arms.frame_combination_models import GridFrameCombinationRun
from struct_ai.arms.frame_lateral_models import PrescribedLateralRun
from struct_ai.arms.frame_modal_models import ModalFrameRun
from struct_ai.arms.frame_models import GridFrameResultV2
from struct_ai.arms.frame_pair_models import GridFramePairRun
from struct_ai.arms.frame_rigid_models import RigidFrameRun
from struct_ai.arms.frame_surface_models import SurfaceFrameRun
from struct_ai.services.frame_files import validate_run


def _numbers(values: Any) -> str:
    return ", ".join(f"{value:.10g}" for value in values)


def frame_report(value: Any) -> str:
    run = validate_run(value)
    if isinstance(run, ModalFrameRun):
        from struct_ai.services.frame_modal import report

        return report(run)
    if isinstance(run, RigidFrameRun):
        from struct_ai.services.frame_rigid import report

        return report(run)
    if isinstance(run, SurfaceFrameRun):
        return _surface_frame_report(run)
    if isinstance(run, GridFrameCombinationRun):
        return _combination_report(run)
    if isinstance(run, PrescribedLateralRun):
        return _lateral_report(run)
    if isinstance(run, GridFramePairRun):
        return _pair_report(run)
    r = run.result
    lines = [
        "EXPERIMENTAL REGULAR GRID · LINEAR STATIC FRAME",
        "NOT A BUILDING DESIGN / NOT A CODE COMPLIANCE CHECK / NOT FOR CONSTRUCTION",
        f"Result SHA-256: {run.result_hash}",
        f"Engine {r.engine_version}; OpenSees {r.solver_version}; "
        f"package {r.solver_package_version}",
        f"Analysis revision: {r.analysis_revision}",
        "",
        "ASSUMPTIONS / LIMITATIONS",
        *[f"- {item}" for item in r.limitations],
        "- All bases fixed; prismatic gross rectangular sections; Euler-Bernoulli members.",
        "- Uniform load positive downward; nodal actions are signed global X/Y/Z.",
        "- No codes consumed; elastic modulus and Poisson ratio are entered, not inferred.",
        "- Read the JSON for complete unrounded data; text uses 10 significant digits.",
        "",
        "EXPLICIT INPUTS (field names carry units)",
        *[f"{key}: {val}" for key, val in r.inputs.model_dump().items()],
        "",
        "GROSS PROPERTIES (A m²; Iy, Iz, J m⁴; E and G kN/m²)",
        *[
            f"{name}: A={s.area_m2:.10g}, Iy={s.iy_m4:.10g}, Iz={s.iz_m4:.10g}, "
            f"J={s.torsion_j_m4:.10g}, E={s.elastic_modulus_kn_m2:.10g}, "
            f"G={s.shear_modulus_kn_m2:.10g}"
            for name, s in (("Beam", r.beam), ("Column", r.column))
        ],
        "",
        "GLOBAL APPLIED RESULTANT ABOUT ORIGIN: Fx, Fy, Fz (kN), Mx, My, Mz (kN·m)",
        _numbers(r.applied_resultant),
        "",
        "GLOBAL EQUILIBRIUM RESIDUALS ABOUT ORIGIN (software check, not a safety check)",
        *[
            f"{c.component}: {c.residual:.10g} {c.units}; tolerance {c.tolerance:.10g} {c.units}"
            for c in r.equilibrium
        ],
        "",
        "NODE POSITION (m) / DISPLACEMENT: Ux, Uy, Uz (m); Rx, Ry, Rz (rad)",
        *[
            f"Node {n.tag}, storey {n.storey}, xyz=({_numbers(n.position_m)}): "
            f"{_numbers(n.displacement)}"
            for n in r.nodes
        ],
        "",
        "FIXED SUPPORT REACTION: Fx, Fy, Fz (kN); Mx, My, Mz (kN·m), global",
        *[
            f"Node {s.node}, xyz=({_numbers(s.position_m)}): {_numbers(s.reaction)}"
            for s in r.supports
        ],
        "",
        "MEMBER END ACTIONS: Fx, Fy, Fz (kN); Mx, My, Mz (kN·m) at i then j, local axes",
        "Member x runs i→j; x-beam axes (+X,+Y,+Z); y-beam axes (+Y,-X,+Z);",
        "column axes (+Z,-Y,+X). End action sign is the local solver end-force convention,",
        (
            "not a section cut. Single-case cuts and extrema are listed separately below."
            if isinstance(r, GridFrameResultV2)
            else (
                "not a section-station diagram. "
                "Midspan/station forces and envelopes are not provided."
            )
        ),
        *[
            f"Member {m.tag} {m.kind}, {m.node_i}→{m.node_j}, L={m.length_m:.10g} m: "
            f"{_numbers(m.local_end_actions)}"
            for m in r.members
        ],
        "",
    ]
    if isinstance(r, GridFrameResultV2):
        lines.extend(
            [
                "SINGLE-CASE LOCAL SECTION CUTS AND COMPONENT EXTREMA · NOT DESIGN ENVELOPES",
                "Actions are on the +local-x face of the left segment: Fx, Fy, Fz (kN);",
                "Mx, My, Mz (kN·m). x is measured in m from member i along the centreline.",
                "Cuts include endpoints, quarters and any interior zero-local-z-shear point.",
                (
                    "Each component's min/max is for this one per-beam uniform-load case only."
                    if r.analysis_revision == "regular-elastic-grid-beam-pattern-v1"
                    else "Each component's min/max is for this one explicit uniform-load case only."
                ),
                "These centreline sections are not column-face design sections or combinations.",
            ]
        )
        for group in r.member_stations:
            lines.append(
                f"Member {group.member_tag}, L={group.length_m:.10g} m, "
                f"local qz={group.local_z_load_kn_m:.10g} kN/m:"
            )
            lines.extend(
                f"  x={station.x_m:.10g} m: {_numbers(station.local_cut_actions)}"
                for station in group.stations
            )
            lines.extend(
                f"  {item.component}: min={item.minimum:.10g} {item.units} "
                f"at x={item.minimum_x_m:.10g} m; "
                f"max={item.maximum:.10g} {item.units} at x={item.maximum_x_m:.10g} m"
                for item in group.component_extrema
            )
        lines.append("")
    return "\n".join(lines)


def _surface_frame_report(run: SurfaceFrameRun) -> str:
    """Show the attached source, selected component and every mapped beam load."""
    from struct_ai.arms.frame_surface import beam_locations

    result, inputs = run.result, run.result.inputs
    source = inputs.surface_run.result.inputs
    lines = [
        "EXPERIMENTAL ONE-WAY SURFACE PATTERN · LINEAR STATIC FRAME",
        "NOT A SLAB DESIGN / NOT A BUILDING DESIGN / NOT FOR CONSTRUCTION",
        f"Surface-frame result SHA-256: {run.result_hash}",
        f"Source take-down SHA-256: {inputs.surface_run.result_hash}",
        f"Selected UNFACTORED component: {inputs.component} ONLY; "
        f"panel span: {source.span_direction}",
        f"Dead pressures, bottom to roof (kN/m²): {_numbers(source.dead_kn_m2)}",
        f"Imposed pressures, bottom to roof (kN/m²): {_numbers(source.imposed_kn_m2)}",
        "This case applies only the selected component; the other component is omitted.",
        "No beam/column self-weight, walls, other loads, code combinations, seismic weight, "
        "seismic analysis or member design is supplied.",
        "An attached snapshot is not updated when the separate take-down form changes.",
        "The one-way simply supported slab idealisation and full loaded plan must be reviewed; "
        "this is not a slab analysis or validation of an actual load path.",
        "",
        "EXPLICIT SEGMENT LOADS · kN/m DOWNWARD · ROW/COLUMN ZERO-BASED",
    ]
    for (tag, kind, level, row, col), load in zip(
        beam_locations(inputs.grid), result.case.result.inputs.beam_line_loads, strict=True
    ):
        lines.append(
            f"Level {level}, member {tag}, {kind}, row {row}, column {col}: "
            f"{load.down_kn_m:.10g} kN/m"
        )
    lines.extend(
        [
            "",
            "================ COMPLETE SOLVED FRAME EVIDENCE ================",
            frame_report(result.case),
        ]
    )
    return "\n".join(lines)


def _lateral_report(run: PrescribedLateralRun) -> str:
    """Explain the manually prescribed pattern and unamplified nodal observations."""
    r, inputs = run.result, run.result.inputs
    lines = [
        "EXPERIMENTAL PRESCRIBED LATERAL-FORCE FRAME",
        "NOT SEISMIC CODE ANALYSIS / NOT A BUILDING DESIGN / NOT FOR CONSTRUCTION",
        f"Lateral result SHA-256: {run.result_hash}",
        f"Analysis revision: {r.analysis_revision}",
        f"User-supplied direction: {inputs.direction}; "
        f"signed total force: {inputs.signed_total_force_kn:.10g} kN; "
        f"manual offset: {inputs.eccentricity_m:.10g} m; "
        f"chosen height exponent: {inputs.height_exponent:.10g}",
        "Assumed distribution: floor force = total force * (weight * height^exponent) "
        "/ sum(weight * height^exponent).",
        "At each floor, a chosen linear joint-force pattern reproduces the total force and "
        "its moment about the grid centre. Positive offset is +Y for X force and +X for Y force.",
        "This is one arbitrary force distribution, not rigid-diaphragm analysis or code "
        "accidental torsion. It is added to the base case loads.",
        "No hazard, mass, spectrum, seismic code method, code eccentricity, "
        "rigid diaphragm or required load combinations are calculated.",
        "This prescribed pattern is NOT evidence of adequate seismic loading or building safety.",
        "",
        "ASSUMED FLOOR FORCE DISTRIBUTION (signed force kN; height m)",
    ]
    for floor in r.storey_forces:
        lines.append(
            f"Storey {floor.storey}: h={floor.height_m:.10g}, W={floor.weight_kn:.10g}, "
            f"fraction={floor.fraction:.10g}, force={floor.lateral_force_kn:.10g} kN; "
            f"moment about grid centre Mz={floor.moment_about_grid_center_kn_m:.10g} kN·m"
        )
        lines.extend(
            f"  Node {joint.node}, xy=({_numbers(joint.position_xy_m)}): "
            f"extra Fx/Fy/Fz=({_numbers(joint.force_kn)}) kN"
            for joint in floor.joints
        )
    lines.extend(
        [
            "",
            "RELATIVE NODE TRANSLATIONS / STOREY HEIGHT · NOT CODE DRIFT CHECKS",
            "Unamplified elastic differences at each column line; "
            "dx/dy in m, ratios dimensionless.",
        ]
    )
    for drift in r.storey_translations:
        lines.append(
            f"Storey {drift.storey}, nodes {drift.lower_node}->{drift.upper_node}, "
            f"xy=({_numbers(drift.position_xy_m)}): "
            f"dx={drift.dx_m:.10g}, dy={drift.dy_m:.10g}; "
            f"dx/h={drift.dx_over_height:.10g}, dy/h={drift.dy_over_height:.10g}"
        )
    lines.extend(
        [
            "",
            "================ FULL SOLVED FRAME EVIDENCE ================",
            frame_report(r.case),
        ]
    )
    return "\n".join(lines)


def _combination_report(run: GridFrameCombinationRun) -> str:
    """Show the complete concurrent solved case, not sums of component extrema."""
    result = run.result
    return "\n".join(
        [
            "EXPERIMENTAL MANUALLY FACTORED COMBINATION · LINEAR STATIC FRAME",
            "NOT A BUILDING DESIGN / NOT A CODE COMPLIANCE CHECK / NOT FOR CONSTRUCTION",
            f"Combination SHA-256: {run.result_hash}",
            f"Analysis revision: {result.analysis_revision}",
            f"Explicit factors: A = {result.inputs.factor_a:.10g}; "
            f"B = {result.inputs.factor_b:.10g}",
            "Combined loads = factor A * case A loads + factor B * case B loads.",
            "Factors are user-specified; no code combinations or required cases are generated.",
            "The resulting load pattern was solved independently, then checked pointwise "
            "against linear superposition.",
            "Each six-component cut shown in the combined case is concurrent at that location.",
            "The individual minima and maxima may occur at different locations and are NOT "
            "a concurrent vector.",
            "No seismic method, design actions, member design, diaphragm or code compliance "
            "is established.",
            "",
            "================ COMBINED LOADS: COMPLETE SOLVED EVIDENCE ================",
            frame_report(result.combined),
            "================ SOURCE CASES: COMPLETE PAIR EVIDENCE ================",
            frame_report(result.pair),
        ]
    )


def _pair_report(run: GridFramePairRun) -> str:
    """Explain component-wise, non-concurrent comparison before both full case reports."""
    result = run.result
    lines = [
        "EXPERIMENTAL TWO-CASE REGULAR GRID · LINEAR STATIC FRAME",
        "NOT A BUILDING DESIGN / NOT A CODE COMPLIANCE CHECK / NOT FOR CONSTRUCTION",
        f"Pair result SHA-256: {run.result_hash}",
        f"Analysis revision: {result.analysis_revision}",
        "",
        "Two separately solved explicit load patterns share one grid/material/section model.",
        "No self-weight, load factors or code-defined combinations are automatically added.",
        "No wind/seismic method, diaphragm, P-delta, member design or detailing is supplied.",
        "",
        "TWO-CASE COMPONENT EXTREMA ALONG MEMBER CENTRELINES · NOT DESIGN ENVELOPES",
        "For each component, min/max is over the entire member length and the two cases.",
        "Different components may control in different cases or at different locations.",
        "They are NOT a simultaneous force vector or a code load-combination envelope.",
        "Do not transfer these extrema directly to a member or building design.",
        "Exact ties choose case A. Units: Fx/Fy/Fz kN; Mx/My/Mz kN·m; x m from end i.",
    ]
    for member in result.member_envelopes:
        lines.append(f"Member {member.member_tag}, L={member.length_m:.10g} m:")
        for component in member.components:
            low, high = component.minimum, component.maximum
            lines.append(
                f"  {component.component}: min={low.value:.10g} {component.units} "
                f"(case {low.case}, x={low.x_m:.10g} m); "
                f"max={high.value:.10g} {component.units} "
                f"(case {high.case}, x={high.x_m:.10g} m)"
            )
    lines.extend(
        [
            "",
            "================ CASE A: COMPLETE SINGLE-CASE EVIDENCE ================",
            frame_report(result.case_a),
            "================ CASE B: COMPLETE SINGLE-CASE EVIDENCE ================",
            frame_report(result.case_b),
        ]
    )
    return "\n".join(lines)
