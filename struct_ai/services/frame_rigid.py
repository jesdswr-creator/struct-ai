"""Forms and readable evidence for the separate rigid-floor mechanics experiment."""

from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from struct_ai.arms.frame_rigid_models import RigidFrameInput, RigidFrameRun
from struct_ai.exceptions import InputOutOfRange


def _error(message: str, value: Any) -> InputOutOfRange:
    return InputOutOfRange(
        message,
        clause="RIGID-FLOOR FRAME (software contract, not a code provision)",
        value=value,
        limit="matching explicit arithmetic and zero-load grid, manual scenario and confirmation",
    )


def validate_input(value: Any) -> RigidFrameInput:
    try:
        if isinstance(value, RigidFrameInput):
            value = value.model_dump(mode="json", warnings="error")
        return RigidFrameInput.model_validate_json(json.dumps(value, allow_nan=False))
    except (ValidationError, ValueError, TypeError, RecursionError) as error:
        raise _error(
            "Rigid-floor input is incomplete or inconsistent; nothing was run.", str(error)
        ) from error


def parse_fields(
    grid_fields: dict[str, str], arithmetic: Any, fields: dict[str, str], confirmed: bool
) -> RigidFrameInput:
    from struct_ai.services import engine_service

    keys = {"direction", "sign", "offset_m", "beam_inertia_factor", "column_inertia_factor"}
    if not isinstance(fields, dict) or set(fields) != keys:
        raise _error("Enter all and only the rigid-floor scenario fields.", repr(fields))
    try:
        if any(not isinstance(v, str) or not v.strip() or len(v) > 80 for v in fields.values()):
            raise ValueError("Every scenario field needs bounded explicit text")
        if fields["sign"].strip() not in ("1", "-1"):
            raise ValueError("Sign must be chosen explicitly as +1 or -1")
        source = engine_service.validate_seismic_arithmetic_run(arithmetic)
        grid = engine_service.parse_grid_frame_fields(grid_fields, confirmed)
        payload = {
            "grid": grid.model_dump(mode="json"),
            "arithmetic": source.model_dump(mode="json"),
            "direction": fields["direction"].strip(),
            "sign": int(fields["sign"].strip()),
            "offset_m": float(fields["offset_m"].strip()),
            "beam_inertia_factor": float(fields["beam_inertia_factor"].strip()),
            "column_inertia_factor": float(fields["column_inertia_factor"].strip()),
            "scope_confirmed": confirmed,
        }
        return validate_input(payload)
    except (ValueError, TypeError, OverflowError) as error:
        raise _error("Enter explicit finite rigid-floor scenario values.", str(error)) from error


def fields_for_open(value: Any) -> tuple[Any, dict[str, str]] | None:
    """Restore the source snapshot and editable scenario, never a solved response."""
    if not isinstance(value, RigidFrameInput) and not (
        isinstance(value, dict) and "arithmetic" in value and "grid" in value
    ):
        return None
    data = validate_input(value)
    return data.arithmetic, {
        "direction": data.direction,
        "sign": str(data.sign),
        "offset_m": str(data.offset_m),
        "beam_inertia_factor": str(data.beam_inertia_factor),
        "column_inertia_factor": str(data.column_inertia_factor),
    }


def report(run: RigidFrameRun) -> str:
    r, data, grid = run.result, run.result.inputs, run.result.inputs.grid
    nums = lambda values: ", ".join(f"{v:.10g}" for v in values)  # noqa: E731
    source = data.arithmetic.result
    lines = [
        "EXPERIMENTAL RIGID-DIAPHRAGM RESPONSE TO ONE ARITHMETIC CASE",
        "NOT SEISMIC CODE ANALYSIS / NOT A BUILDING DESIGN / NOT FOR CONSTRUCTION",
        f"Result SHA-256: {run.result_hash}",
        f"Analysis revision: {r.analysis_revision}",
        f"Engine {r.engine_version}; OpenSees {r.solver_version}; "
        f"package {r.solver_package_version}",
        f"Attached arithmetic SHA-256: {data.arithmetic.result_hash}",
        f"Arithmetic basis/source (user supplied, not verified): {source.inputs.source_reference}",
        "The source uses user-supplied factors, ordinates, minimum, weights and heights. "
        "No code, period, spectrum, mass-centre or method eligibility was selected or checked. "
        "No code constants are consumed by this mechanics case.",
        "One signed X or Y case only; no self-weight, gravity, wind, vertical earthquake, "
        "dynamic or project-complete combinations, amplification, drift or member design.",
        "All floors are assumed rigid in plane; nodes retain independent vertical displacement "
        "and rotations about X/Y. Masters are at geometric floor centres.",
        "A user-entered offset from the geometric centre is NOT an established code torsional "
        "eccentricity. Both signs and all required eccentricity scenarios are NOT generated.",
        "The same user factor multiplies both local bending inertias of every beam or every "
        "column; gross area, torsion and shear modulus are unchanged. Applicability is unchecked.",
        "Fixed bases, regular grid, prismatic Euler-Bernoulli frame, linear static mechanics; "
        "no walls, P-delta, foundations, cracking analysis or diaphragm flexibility.",
        "Equilibrium and internal consistency are software checks, not engineering approval.",
        "",
        f"Grid: {grid.x_bays} X bays x {grid.y_bays} Y bays; {grid.storeys} storeys; "
        f"bay {grid.bay_x_m:.10g} x {grid.bay_y_m:.10g} m; height {grid.storey_height_m:.10g} m",
        f"Direction {data.direction}; sign {data.sign:+d}; manual offset {data.offset_m:.10g} m "
        "(+Y for X force; +X for Y force)",
        f"Beam inertia factor {data.beam_inertia_factor:.10g}; "
        f"column inertia factor {data.column_inertia_factor:.10g}",
        "Effective properties: A m²; Iy, Iz, J m⁴; E and G kN/m²",
        *[
            f"{name}: A={s.area_m2:.10g}, Iy={s.iy_m4:.10g}, Iz={s.iz_m4:.10g}, "
            f"J={s.torsion_j_m4:.10g}, E={s.elastic_modulus_kn_m2:.10g}, "
            f"G={s.shear_modulus_kn_m2:.10g}"
            for name, s in (("Beam", r.beam), ("Column", r.column))
        ],
        "",
        "LEVEL MASTER LOADS: Fx/Fy (kN), Mz (kN·m) about geometric centre",
        *[
            f"Level {f.storey}, z={f.height_m:.10g} m: {nums((f.fx_kn, f.fy_kn, f.mz_kn_m))}"
            for f in r.floor_forces
        ],
        "MASTER MOTIONS: Ux/Uy (m), Rz (rad)",
        *[f"Level {f.storey}: {nums((f.ux_m, f.uy_m, f.rz_rad))}" for f in r.floor_motions],
        "",
        "GLOBAL APPLIED RESULTANT ABOUT ORIGIN: Fx/Fy/Fz (kN), Mx/My/Mz (kN·m)",
        nums(r.applied_resultant),
        "GLOBAL EQUILIBRIUM RESIDUALS (software check only)",
        *[
            f"{c.component}: {c.residual:.10g} {c.units}; tolerance {c.tolerance:.10g} {c.units}"
            for c in r.equilibrium
        ],
        "",
        "NODE POSITION (m) / DISPLACEMENT: Ux/Uy/Uz (m), Rx/Ry/Rz (rad)",
        *[
            f"Node {n.tag}, level {n.storey}, xyz=({nums(n.position_m)}): {nums(n.displacement)}"
            for n in r.nodes
        ],
        "",
        "FIXED SUPPORT REACTION: Fx/Fy/Fz (kN), Mx/My/Mz (kN·m), global",
        *[f"Node {s.node}: {nums(s.reaction)}" for s in r.supports],
        "",
        "MEMBER END ACTIONS: local Fx/Fy/Fz (kN), Mx/My/Mz (kN·m), i then j",
        "x-beam axes (+X,+Y,+Z), y-beam (+Y,-X,+Z), column (+Z,-Y,+X).",
        *[
            f"Member {m.tag} {m.kind}, {m.node_i}→{m.node_j}, L={m.length_m:.10g} m: "
            f"{nums(m.local_end_actions)}"
            for m in r.members
        ],
        "",
        "ONE-CASE SECTION CUTS: local +x face, Fx/Fy/Fz (kN), Mx/My/Mz (kN·m)",
    ]
    for member in r.member_stations:
        for cut in member.stations:
            lines.append(
                f"Member {member.member_tag}, x={cut.x_m:.10g} m: {nums(cut.local_cut_actions)}"
            )
    lines += [
        "",
        "RELATIVE TRANSLATIONS (NOT CODE DRIFT CHECKS): dx/dy m; dx/h, dy/h",
        *[
            f"Level {d.storey}, nodes {d.lower_node}→{d.upper_node}: "
            f"{nums((d.dx_m, d.dy_m, d.dx_over_height, d.dy_over_height))}"
            for d in r.storey_translations
        ],
        "",
        "JSON contains full unrounded arithmetic and frame evidence. Hashes are not signatures.",
    ]
    return "\n".join(lines) + "\n"
