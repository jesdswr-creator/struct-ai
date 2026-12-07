"""Readable mechanics evidence for the experimental frame, not a design report."""

from __future__ import annotations

from typing import Any

from struct_ai.arms.frame_models import GridFrameResultV2
from struct_ai.services.frame_files import validate_run


def _numbers(values: Any) -> str:
    return ", ".join(f"{value:.10g}" for value in values)


def frame_report(value: Any) -> str:
    run = validate_run(value)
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
                "Each component's min/max is for this one explicit uniform-load case only.",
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
